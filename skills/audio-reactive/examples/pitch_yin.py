#!/usr/bin/env python3
"""Pitch tracking with YIN, for visuals that follow the melody: hue from pitch class, height from octave, a
voicing flag that tells a sung note from a breath or a drum hit. Writes a per-frame CSV in the same spirit as
features.py (time, f0, MIDI note, voiced, aperiodicity, hue) so a renderer can read it frame by frame.

From de Cheveigne and Kawahara, "YIN, a fundamental frequency estimator for speech and music" (JASA 111(4), 2002):
1 autocorrelation r_t(tau); 2 difference d_t(tau) = sum_j (x_j - x_{j+tau})^2 = r_t(0) + r_{t+tau}(0) - 2 r_t(tau);
3 cumulative mean normalised difference d'(tau) = d(tau) / ((1/tau) sum_{j<=tau} d(j)), d'(0) = 1; 4 absolute
threshold 0.1: take the smallest tau whose dip goes below it, else the global minimum; 5 parabolic interpolation,
taking the abscissa from the raw d (d' is slightly biased); 6 best local estimate (not done here). The paper's
gross error (> 20% off) falls 10.0 -> 1.95 -> 1.69 -> 0.78 -> 0.77 -> 0.50% over the steps on its speech databases,
with a 25 ms window and a 40 Hz floor; the window must cover the longest expected period.

Findings recorded by the checks (ours, on synthetic voices): when no dip reaches 0.1 (noisy frames) the paper's
global-minimum fallback lands on a subharmonic; taking the first dip within 0.1 of the global minimum instead keeps
the error under 1% at 5-15 dB SNR. The minimum of d' doubles as an aperiodicity measure for voicing.

numpy + Pillow + the standard library.

  python3 pitch_yin.py --out pitch_yin.png --csv pitch.csv --wav melody.wav

No code copied; written fresh from the equations above.
"""
import argparse
import colorsys
import csv
import math
import os
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

SR = 44100
FMIN, FMAX = 60.0, 1000.0
TMAX = int(SR / FMIN)          # longest period searched (735 samples)
TMIN = int(SR / FMAX)          # shortest (44 samples)
W = 1024                       # integration window, longer than TMAX as the paper asks
BG = (14, 15, 20)


# ---------- YIN ----------

def difference(frame, W=W, tmax=TMAX):
    """Step 2 via FFT: d(tau) = E(0..W) + E(tau..tau+W) - 2 sum x_j x_{j+tau}, tau = 0..tmax."""
    x = np.asarray(frame, float)[: W + tmax]
    e = np.concatenate([[0.0], np.cumsum(x * x)])
    L = 1 << int(math.ceil(math.log2(2 * W + tmax)))
    c = np.fft.irfft(np.conj(np.fft.rfft(x[:W], L)) * np.fft.rfft(x, L), L)[: tmax + 1]
    t = np.arange(tmax + 1)
    return np.maximum(e[W] + (e[t + W] - e[t]) - 2 * c, 0.0)


def difference_direct(frame, W=W, tmax=TMAX):
    x = np.asarray(frame, float)
    return np.array([np.sum((x[:W] - x[t:t + W]) ** 2) for t in range(tmax + 1)])


def cmnd(d):
    """Step 3."""
    out = np.ones_like(d)
    t = np.arange(1, len(d))
    cs = np.cumsum(d[1:])
    out[1:] = d[1:] * t / np.where(cs > 0, cs, 1.0)
    return out


def first_dip(dp, th, tmin=TMIN):
    """Smallest tau whose value is below th, walked down to the bottom of that dip."""
    below = np.nonzero(dp[tmin:] < th)[0]
    if len(below) == 0:
        return None
    t = tmin + int(below[0])
    while t + 1 < len(dp) and dp[t + 1] < dp[t]:
        t += 1
    return t


def parabola(v, t):
    if t <= 0 or t >= len(v) - 1:
        return float(t)
    a, b, c = v[t - 1], v[t], v[t + 1]
    den = a - 2 * b + c
    return float(t) if den <= 0 else t + 0.5 * (a - c) / den


def yin(frame, threshold=0.1, fallback="relative", interp="d"):
    """Returns (period in samples, aperiodicity d'(T)). fallback 'paper' = global minimum,
    'relative' = first dip within threshold of the global minimum (ours)."""
    d = difference(frame)
    dp = cmnd(d)
    t = first_dip(dp, threshold)
    if t is None:
        g = TMIN + int(np.argmin(dp[TMIN:]))
        t = g if fallback == "paper" else first_dip(dp, dp[g] + threshold)
    ap = float(dp[t])
    if interp == "none":
        return float(t), ap
    return parabola(d if interp == "d" else dp, t), ap


def step_estimate(frame, step):
    """Integer-lag estimates for steps 1-4 of the paper (step 4 with its global-minimum fallback)."""
    x = np.asarray(frame, float)
    if step == 1:
        L = 1 << int(math.ceil(math.log2(2 * W + TMAX)))
        r = np.fft.irfft(np.conj(np.fft.rfft(x[:W], L)) * np.fft.rfft(x[: W + TMAX], L), L)[: TMAX + 1]
        return TMIN + int(np.argmax(r[TMIN:]))
    d = difference(x)
    if step == 2:
        return TMIN + int(np.argmin(d[TMIN:]))
    dp = cmnd(d)
    if step == 3:
        return TMIN + int(np.argmin(dp[TMIN:]))
    return int(round(yin(x, fallback="paper", interp="none")[0]))


def track(x, fps=30, voicing=0.25, fallback="relative"):
    """One estimate per video frame; the analysis window starts at the frame time."""
    n = int(len(x) / SR * fps)
    pad = np.concatenate([x, np.zeros(W + TMAX)])
    rows = []
    for k in range(n):
        s = int(round(k * SR / fps))
        fr = pad[s: s + W + TMAX]
        if np.dot(fr[:W], fr[:W]) < 1e-8 * W:
            rows.append((k / fps, float("nan"), 1.0))
            continue
        T, ap = yin(fr, fallback=fallback)
        rows.append((k / fps, SR / T if ap < voicing else float("nan"), ap))
    return rows


def midi(f):
    return 69 + 12 * math.log2(f / 440.0)


def hue_of(f):
    """Pitch class -> hue: C = 0, a semitone = 1/12 of the wheel (a common mapping, not a standard)."""
    return (midi(f) % 12) / 12.0


# ---------- test signals ----------

def voice(f0, n, rng, snr=None, vib=0.0, weak_fund=False, harmonics=None):
    t = np.arange(n) / SR
    f = f0 * (1 + vib * np.sin(2 * np.pi * 5.5 * t + rng.uniform(0, 2 * np.pi)))
    ph = 2 * np.pi * np.cumsum(f) / SR
    form = rng.uniform(300, 3000)
    y = np.zeros(n)
    hs = harmonics or range(1, int(5000 / f0) + 1)
    for h in hs:
        a = rng.uniform(0.3, 1) / h ** rng.uniform(0.5, 1.5) * (1 + 3 * math.exp(-((h * f0 - form) / 300) ** 2))
        if h == 1 and weak_fund:
            a *= 0.1
        y += a * np.sin(h * ph + rng.uniform(0, 2 * np.pi))
    if snr is not None:
        y += rng.standard_normal(n) * np.std(y) * 10 ** (-snr / 20)
    return y


def melody(seed=4):
    """A sung-like phrase: pentatonic notes with glides, vibrato, two breaths (noise) and a rest. Returns signal and
    the true f0 per sample (nan where unvoiced)."""
    rng = np.random.default_rng(seed)
    notes = [57, 60, 62, 64, 67, None, 69, 67, 64, "breath", 62, 60, 72, 69, "breath", 64, 57]
    dur = 0.32
    n = int(dur * SR)
    sig, f0s = [], []
    prev = None
    for m in notes:
        if m is None or m == "breath":
            s = np.zeros(n)
            if m == "breath":
                s = rng.standard_normal(n) * 0.15 * np.hanning(n)
            sig.append(s)
            f0s.append(np.full(n, np.nan))
            prev = None
            continue
        target = 440 * 2 ** ((m - 69) / 12)
        start = target if prev is None else prev
        glide = np.minimum(np.arange(n) / (0.06 * SR), 1)
        base = start * (target / start) ** glide
        t = np.arange(n) / SR
        f = base * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(t / 0.1, 1))
        ph = 2 * np.pi * np.cumsum(f) / SR
        y = sum((1 / h) * (1 + 2 * math.exp(-((h * target - 900) / 400) ** 2)) * np.sin(h * ph) for h in range(1, 12) if h * target < 8000)
        env = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.02 * SR))
        sig.append(y * env * 0.3)
        f0s.append(f)
        prev = target
    x = np.concatenate(sig)
    x = x + np.random.default_rng(seed + 1).standard_normal(len(x)) * 0.003
    return x, np.concatenate(f0s)


# ---------- output ----------

def write_wav(path, x):
    y = np.clip(x / np.abs(x).max() * 0.9, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.round(y * 32767).astype("<i2").tobytes())
    return y


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        q = np.frombuffer(w.readframes(w.getnframes()), "<i2")
    return q.astype(float) / 32767, sr


def write_csv(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time", "f0_hz", "midi", "voiced", "aperiodicity", "hue"])
        for t, f, ap in rows:
            v = not math.isnan(f)
            w.writerow([f"{t:.4f}", f"{f:.3f}" if v else "", f"{midi(f):.3f}" if v else "", int(v), f"{ap:.4f}",
                        f"{hue_of(f):.4f}" if v else ""])


def rgb_hue(h, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h, 0.65, v)
    return int(r * 255), int(g * 255), int(b * 255)


def render(out, rows, truth_rows, err_table, size=230):
    W_, H_ = 1000, 340
    im = Image.new("RGB", (W_, H_), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "YIN pitch tracking: difference -> normalised dip -> first dip under 0.1; hue = pitch class, for melody-driven visuals",
            fill=(200, 200, 210))

    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    rng = np.random.default_rng(11)
    fr = voice(330.0, W + TMAX, rng, snr=25, vib=0.01)
    d = difference(fr)
    dp = cmnd(d)
    X = lambda t: ox + 4 + t / TMAX * (size - 8)
    Y = lambda v: 44 + (1 - min(v, 1.6) / 1.6) * (size - 8)
    dr.line([(X(t), Y(1.6 * d[t] / d.max())) for t in range(TMAX + 1)], fill=(90, 90, 110))
    dr.line([(X(t), Y(dp[t])) for t in range(TMAX + 1)], fill=(150, 200, 240), width=2)
    dr.line([(X(0), Y(0.1)), (X(TMAX), Y(0.1))], fill=(240, 190, 90))
    T, _ = yin(fr)
    dr.line([(X(T), 40), (X(T), 40 + size - 1)], fill=(150, 220, 140))
    dr.text((ox, 284), "d (grey), d' (blue), 0.1 line, pick (green)", fill=(180, 180, 190))

    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    tmax = rows[-1][0]
    X = lambda t: ox + 4 + t / tmax * (size - 8)
    Y = lambda m: 40 + size - 4 - (m - 52) / 24 * (size - 8)
    for (t, f), (_, ft) in zip([(r[0], r[1]) for r in rows], truth_rows):
        if not math.isnan(ft):
            dr.rectangle([X(t) - 1, Y(midi(ft)) - 1, X(t) + 1, Y(midi(ft)) + 1], fill=(80, 80, 95))
    for t, f, ap in rows:
        if not math.isnan(f):
            c = rgb_hue(hue_of(f))
            dr.ellipse([X(t) - 2, Y(midi(f)) - 2, X(t) + 2, Y(midi(f)) + 2], fill=c)
    dr.text((ox, 284), "melody at 30 fps: truth grey, YIN coloured", fill=(180, 180, 190))

    ox = 510
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    labels = list(err_table.keys())
    bw = (size - 20) / len(labels)
    for i, lab in enumerate(labels):
        for j, (val, col) in enumerate(zip(err_table[lab], ((150, 220, 140), (240, 190, 90), (230, 110, 100)))):
            x0 = ox + 10 + i * bw + j * bw / 3.4
            h = min(val, 40) / 40 * (size - 30)
            dr.rectangle([x0, 40 + size - 6 - h, x0 + bw / 3.6, 40 + size - 6], fill=col)
        dr.text((ox + 10 + i * bw + 2, 46), lab, fill=(170, 170, 180))
    dr.text((ox, 284), "gross error %, SNR 25-40/15-25/5-15 dB", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    cx, cy = ox + size / 2, 40 + size / 2
    for k in range(12):
        a = -math.pi / 2 + k / 12 * 2 * math.pi
        dr.line([(cx, cy), (cx + 105 * math.cos(a), cy + 105 * math.sin(a))], fill=(34, 36, 44))
        dr.text((cx + 110 * math.cos(a) - 4, cy + 110 * math.sin(a) - 6), "C D EF G A B"[k] if k in (0, 2, 4, 5, 7, 9, 11) else "", fill=(120, 120, 130))
    for t, f, ap in rows:
        if math.isnan(f):
            continue
        m = midi(f)
        a = -math.pi / 2 + (m % 12) / 12 * 2 * math.pi
        r = 20 + (m - 52) / 24 * 80
        s = 2 + 4 * (1 - min(ap / 0.25, 1))
        dr.ellipse([cx + r * math.cos(a) - s, cy + r * math.sin(a) - s, cx + r * math.cos(a) + s, cy + r * math.sin(a) + s],
                   fill=rgb_hue(hue_of(f)))
    dr.text((ox, 284), "pitch wheel: angle class, radius octave", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="pitch_yin.png")
    ap.add_argument("--csv", help="write the per-frame pitch features of the test melody here")
    ap.add_argument("--wav", help="write the test melody here")
    ap.add_argument("--fps", type=int, default=30)
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    rng = np.random.default_rng(1)
    fr = rng.standard_normal(W + TMAX)
    d_fft, d_dir = difference(fr), difference_direct(fr)
    x = fr
    r = lambda s, tau: float(np.dot(x[s:s + W], x[s + tau:s + tau + W]))
    ident = max(abs(d_dir[tau] - (r(0, 0) + r(tau, 0) - 2 * r(0, tau))) for tau in (0, 1, 50, 300, TMAX))
    rel = float(np.abs(d_fft - d_dir).max() / d_dir.max())
    check(rel < 1e-12 and ident < 1e-9, f"difference function: sum (x_j - x_j+tau)^2 = r_t(0) + r_t+tau(0) - 2 r_t(tau) ({ident:.0e}), "
          f"and the FFT form matches the direct sum ({rel:.0e} relative) at all {TMAX + 1} lags")

    P = 200
    per = np.tile(rng.standard_normal(P), (W + TMAX) // P + 2)[: W + TMAX]
    dp = cmnd(difference(per))
    t1 = first_dip(dp, 0.1)
    check(dp[0] == 1 and dp[P] < 1e-12 and dp[2 * P] < 1e-12 and t1 == P,
          f"d' starts at 1 and is {dp[P]:.0e} at the period of an exactly periodic signal; all multiples are equally deep "
          f"({dp[2 * P]:.0e} at 2T), and the first dip under 0.1 picks T = {t1}, not a multiple")

    e_int, e_d, e_dp = [], [], []
    for f0 in np.exp(rng.uniform(math.log(80), math.log(1000), 200)):
        fr = voice(f0, W + TMAX, rng)
        for lst, mode in ((e_int, "none"), (e_d, "d"), (e_dp, "dprime")):
            lst.append(abs(1200 * math.log2(SR / yin(fr, interp=mode)[0] / f0)))
    check(max(e_d) < 1.0 and max(e_d) < max(e_dp) < max(e_int),
          f"200 clean harmonic tones 80 Hz-1 kHz: worst error {max(e_int):.1f} cents with integer lags, {max(e_dp):.2f} with a parabola on d', "
          f"{max(e_d):.3f} with a parabola on d (the paper's choice: d' is biased); median {np.median(e_d):.4f} cents")

    bands = ((25, 40), (15, 25), (5, 15))
    names = ["1 ACF", "2 diff", "3 d'", "4 0.1", "ours"]
    table = {nm: [] for nm in names}
    M = 200
    for lo, hi in bands:
        rb = np.random.default_rng(5)
        cnt = {nm: 0 for nm in names}
        for _ in range(M):
            f0 = math.exp(rb.uniform(math.log(70), math.log(700)))
            fr = voice(f0, W + TMAX, rb, snr=rb.uniform(lo, hi), vib=rb.uniform(0, 0.02), weak_fund=rb.random() < 0.3)
            for s, nm in zip((1, 2, 3, 4), names):
                cnt[nm] += abs(SR / step_estimate(fr, s) / f0 - 1) > 0.2
            cnt["ours"] += abs(SR / yin(fr)[0] / f0 - 1) > 0.2
        for nm in names:
            table[nm].append(100 * cnt[nm] / M)
    check(all(v > 15 for nm in names[:3] for v in table[nm]) and max(table["4 0.1"][:2]) <= 1.5 and table["4 0.1"][2] > 10
          and max(table["ours"]) <= 1.5,
          f"gross error (> 20% off) over {M} random voices per SNR band 25-40 / 15-25 / 5-15 dB (vibrato up to 2%, 30% weak fundamentals): "
          + "; ".join(f"{nm} " + " / ".join(f"{v:.1f}" for v in table[nm]) for nm in names)
          + "%. The paper's fallback to the global minimum is what fails at low SNR (no dip reaches 0.1, the deepest one is a subharmonic); "
          "the first dip within 0.1 of the minimum fixes it (our variant)")

    rm = np.random.default_rng(3)
    fr = voice(220.0, W + TMAX, rm, harmonics=range(2, 7))
    f_yin = SR / yin(fr)[0]
    spec = np.abs(np.fft.rfft(fr * np.hanning(len(fr)), 1 << 14))
    f_peak = np.fft.rfftfreq(1 << 14, 1 / SR)[np.argmax(spec)]
    check(abs(f_yin - 220) < 0.05 and f_peak > 400, f"missing fundamental (harmonics 2-6 of 220 Hz only): YIN hears {f_yin:.3f} Hz, "
          f"the strongest spectral peak is at {f_peak:.0f} Hz")

    rv = np.random.default_rng(8)
    noise_ap = [yin(rv.standard_normal(W + TMAX))[1] for _ in range(30)]
    brown = [yin(np.cumsum(rv.standard_normal(W + TMAX)))[1] for _ in range(30)]
    tone_ap = [yin(voice(f, W + TMAX, rv, snr=20))[1] for f in np.exp(rv.uniform(math.log(80), math.log(700), 30))]
    check(min(noise_ap) > 0.5 and max(tone_ap) < 0.1 and min(brown) > 0.25,
          f"voicing from the dip depth: white noise d'(T) {min(noise_ap):.2f}-{max(noise_ap):.2f}, voices at 20 dB SNR "
          f"{min(tone_ap):.3f}-{max(tone_ap):.3f}, so a 0.25 cut separates them; random-walk noise gives {min(brown):.3f}-{max(brown):.3f} "
          "(also above the cut, but closer: low-pass noise looks partly periodic at short lags)")

    x, f0s = melody()
    rows = track(x, a.fps)
    truth = []
    for t, f, apv in rows:
        s = int(round(t * SR))
        seg = f0s[s: s + W]
        ok_ = len(seg) == W and not np.isnan(seg).any()
        truth.append((t, float(np.median(seg)) if ok_ else float("nan")))
    tv = np.array([not math.isnan(f) for _, f in truth])
    ev = np.array([not math.isnan(r[1]) for r in rows])
    both = tv & ev
    cents = np.array([abs(1200 * math.log2(rows[i][1] / truth[i][1])) for i in np.nonzero(both)[0]])
    notes_ok = np.mean([round(midi(rows[i][1])) == round(midi(truth[i][1])) for i in np.nonzero(both)[0]])
    prec, rec = both.sum() / ev.sum(), both.sum() / tv.sum()
    check(prec > 0.95 and rec > 0.9 and np.median(cents) < 10 and notes_ok > 0.9,
          f"sung-like melody with glides, vibrato, breaths and a rest, {len(rows)} frames at {a.fps} fps: voiced precision {prec:.3f}, "
          f"recall {rec:.3f}; median error {np.median(cents):.1f} cents (95th percentile {np.percentile(cents, 95):.0f}, "
          f"vibrato and glides inside the window); nearest note right on {100 * notes_ok:.1f}% of frames")

    tmp = tempfile.mkdtemp()
    cp = a.csv or os.path.join(tmp, "p.csv")
    write_csv(cp, rows)
    with open(cp) as fh:
        back = list(csv.DictReader(fh))
    dur = len(x) / SR
    times_ok = all(abs(float(b["time"]) - i / a.fps) < 1e-4 for i, b in enumerate(back))
    hues = [float(b["hue"]) for b in back if b["voiced"] == "1"]
    check(len(back) == int(dur * a.fps) and times_ok and all(0 <= h < 1 for h in hues) and sum(b["voiced"] == "1" for b in back) == ev.sum(),
          f"CSV for a renderer: {len(back)} rows = {dur:.2f} s x {a.fps} fps, columns time/f0_hz/midi/voiced/aperiodicity/hue, "
          f"{len(hues)} voiced rows with hue in [0, 1)")

    wp = a.wav or os.path.join(tmp, "m.wav")
    yv = write_wav(wp, x)
    bw, sr = read_wav(wp)
    rows2 = track(bw, a.fps)
    same = sum((math.isnan(p[1]) and math.isnan(q[1])) or (not math.isnan(p[1]) and not math.isnan(q[1]) and abs(1200 * math.log2(p[1] / q[1])) < 2)
               for p, q in zip(rows, rows2))
    check(sr == SR and np.abs(bw - yv).max() <= 0.5 / 32767 + 1e-12 and same >= len(rows) - 2,
          f"16-bit WAV round trip of the melody; tracking the WAV agrees with the float signal on {same}/{len(rows)} frames (within 2 cents)")

    A = np.asarray(render(a.out, rows, truth, table), float)
    B = np.asarray(render(os.path.join(tmp, "b.png"), rows, truth, table), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
