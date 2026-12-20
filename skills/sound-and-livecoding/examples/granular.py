#!/usr/bin/env python3
"""Granular synthesis: build sound out of thousands of short enveloped grains, and granulate a sampled sound to
stretch it in time without changing pitch (or shift pitch without changing time).

From the sources: Gabor (1947) proposed that sound can be built from elementary grains carrying both time and
frequency information; Xenakis made grains with tape (Analogique A-B, 1959); Roads ran granular synthesis on a
computer in 1974; Truax made it real time in 1986. Grains last about 1 to 100 ms (Wikipedia), typically 10 to
30 ms at several hundred to several thousand grains per second (Truax); a short linear attack and decay stops
clicks, and steeper attacks or shorter grains widen the bandwidth. Variants: quasi-synchronous (equal grains at
a steady rate, heard as amplitude modulation), asynchronous (grains scattered at random), pitch-synchronous.
Because grains sound the same reversed, granulating a recording lets it slow down without dropping in pitch.

numpy + Pillow + the standard library.

  python3 granular.py --out granular.png --wav cloud.wav

No code copied; written fresh from the descriptions above.
"""
import argparse
import math
import os
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

SR = 22050
BG = (14, 15, 20)


def env(n, kind="hann", ramp=0):
    """Grain envelope of n samples: hann, rect, or trapezoid with `ramp`-sample linear attack and decay."""
    if kind == "hann":
        return 0.5 - 0.5 * np.cos(2 * math.pi * (np.arange(n) + 0.5) / n)
    e = np.ones(n)
    if kind == "trap" and ramp:
        r = (np.arange(ramp) + 0.5) / ramp
        e[:ramp] = r
        e[-ramp:] = r[::-1]
    return e


def grain(freq, dur, kind="hann", ramp=0, phase=0.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    return env(n, kind, ramp) * np.sin(2 * math.pi * freq * t + phase)


def spectrum(x, nfft=1 << 16):
    sp = np.abs(np.fft.rfft(x, nfft))
    return np.fft.rfftfreq(nfft, 1 / SR), sp


def width_db(x, f0, db=-3.0):
    """Full width of the spectral peak around f0 at `db` below its top."""
    fr, sp = spectrum(x)
    k = int(np.argmin(np.abs(fr - f0)))
    lvl = sp[k] * 10 ** (db / 20)
    lo = k
    while sp[lo] > lvl:
        lo -= 1
    hi = k
    while sp[hi] > lvl:
        hi += 1
    def cross(a, b):
        return fr[a] + (lvl - sp[a]) / (sp[b] - sp[a]) * (fr[b] - fr[a])
    return cross(hi - 1, hi) - cross(lo, lo + 1)


def cloud(seconds, density, fmin, fmax, dur=0.02, seed=1):
    """Asynchronous cloud: Poisson onsets at `density` grains/s, log-uniform frequencies, random phases."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    out = np.zeros(n + int(0.2 * SR))
    t = 0.0
    onsets = []
    while True:
        t += rng.exponential(1 / density(t) if callable(density) else 1 / density)
        if t >= seconds:
            break
        onsets.append(t)
        f = math.exp(rng.uniform(math.log(fmin), math.log(fmax)))
        g = grain(f, dur, phase=rng.uniform(0, 2 * math.pi))
        i = int(t * SR)
        out[i:i + len(g)] += g
    return out[:n], np.array(onsets)


def granulate(src, stretch=1.0, pitch=1.0, dur=0.05, overlap=2, spray=0.0, seed=0):
    """Overlap-add Hann grains, `overlap` per output instant (hop = grain / overlap). Output grain k starts at
    k*hop and reads the source from k*hop/stretch (plus a random offset of up to +-spray seconds), resampled by
    `pitch` with linear interpolation. Hann windows at hop = grain/overlap sum to overlap/2, divided out."""
    rng = np.random.default_rng(seed)
    n = int(round(dur * SR))
    hop = n // overlap
    w = env(n)
    out_len = int(len(src) * stretch)
    out = np.zeros(out_len + n)
    last = len(src) - 2 - (n - 1) * pitch
    k = 0
    while k * hop < out_len:
        pos = min(max(k * hop / stretch + rng.uniform(-spray, spray) * SR, 0.0), last)
        idx = pos + np.arange(n) * pitch
        i0 = idx.astype(int)
        fr = idx - i0
        out[k * hop:k * hop + n] += w * (src[i0] * (1 - fr) + src[i0 + 1] * fr)
        k += 1
    return out[:out_len] / (overlap / 2)


def centroid(x, lo, hi, n=4096):
    """Power-weighted mean frequency between lo and hi of the frame-averaged spectrum. For random-phase grains
    the expected spectrum is the grain's own, symmetric about its frequency, so this finds the pitch even where
    the peak wanders with the random phases."""
    win = np.hanning(n)
    P = np.mean([np.abs(np.fft.rfft(x[i:i + n] * win)) ** 2 for i in range(0, len(x) - n, n // 2)], 0)
    fr = np.fft.rfftfreq(n, 1 / SR)
    m = (fr > lo) & (fr < hi)
    return float((fr[m] * P[m]).sum() / P[m].sum())


def welch_peak(x, lo, hi, n=4096):
    """Peak of the frame-averaged power spectrum (frames of n, half overlap), parabolic refinement."""
    win = np.hanning(n)
    P = np.mean([np.abs(np.fft.rfft(x[i:i + n] * win, 4 * n)) ** 2 for i in range(0, len(x) - n, n // 2)], 0)
    fr = np.fft.rfftfreq(4 * n, 1 / SR)
    m = (fr > lo) & (fr < hi)
    k = int(np.argmax(np.where(m, P, 0)))
    a, b, c = np.log(P[k - 1:k + 2])
    return fr[k] + 0.5 * (a - c) / (a - 2 * b + c) * (fr[1] - fr[0])


def pitch_of(x, lo=50, hi=2000):
    """Frequency of the strongest spectral peak, refined by parabolic interpolation of log magnitude."""
    x = x * np.hanning(len(x))
    nfft = 1 << 18
    sp = np.abs(np.fft.rfft(x, nfft))
    fr = np.fft.rfftfreq(nfft, 1 / SR)
    m = (fr > lo) & (fr < hi)
    k = int(np.argmax(np.where(m, sp, 0)))
    a, b, c = np.log(sp[k - 1:k + 2] + 1e-30)
    return fr[k] + 0.5 * (a - c) / (a - 2 * b + c) * (fr[1] - fr[0])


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


def spectrogram(x, n=1024, hop=96, fmax=4000):
    win = np.hanning(n)
    S = np.array([np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    S = S[fr <= fmax][::-1]
    db = 20 * np.log10(S / S.max() + 1e-9)
    return np.clip((db + 60) / 60, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def source_phrase(seconds=1.0):
    """A test 'recording': 440 Hz held, a glide up to 660 Hz, then 330 Hz held, each with a 3rd harmonic."""
    t = np.arange(int(seconds * SR)) / seconds / SR
    f = np.where(t < 0.35, 440, np.where(t < 0.65, 440 + 220 * (t - 0.35) / 0.3, 330))
    ph = 2 * math.pi * np.cumsum(f) / SR
    return np.sin(ph) + 0.3 * np.sin(3 * ph)


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Granular synthesis: thousands of short enveloped grains; granulation stretches time without changing pitch",
            fill=(200, 200, 210))

    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    cols = [(240, 180, 90), (150, 220, 140), (120, 200, 240), (200, 130, 230)]
    for d, col in zip((0.005, 0.01, 0.02, 0.04), cols):
        fr, sp = spectrum(grain(1000, d))
        m = (fr > 500) & (fr < 1500)
        db = np.clip(20 * np.log10(sp[m] / sp[m].max() + 1e-9), -60, 0)
        xs = ox + (fr[m] - 500) / 1000 * (size - 1)
        ys = 44 - db / 60 * (size - 8)
        dr.line(list(zip(xs, ys)), fill=col, width=1)
    dr.text((ox, 284), "grain spectra: 5, 10, 20, 40 ms", fill=(180, 180, 190))

    c, _ = cloud(4.0, lambda t: 50 + 450 * t, 200, 3000, dur=0.03, seed=3)
    im.paste(to_img(spectrogram(c), (240, 180, 90), size), (265, 40))
    dr.text((265, 284), "async cloud, 50 -> 1850 grains/s", fill=(180, 180, 190))

    src = source_phrase(1.0)
    st = granulate(src, stretch=3.0, overlap=4, spray=0.01, seed=4)
    both = np.concatenate([src, np.zeros(SR // 4), st])
    im.paste(to_img(spectrogram(both, fmax=2200), (150, 220, 140), size), (510, 40))
    dr.text((510, 284), "1 s source, then stretched x3", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    for row, (rate, col) in enumerate(((20, (120, 200, 240)), (60, (200, 130, 230)), (150, (230, 110, 100)))):
        x = quasi_sync(1000, rate, 0.012, 1.0)
        fr, sp = spectrum(x * np.hanning(len(x)))
        m = (fr > 400) & (fr < 1600)
        sp = sp[m] / sp[m].max()
        base = 40 + (row + 1) * size / 3 - 6
        for f, a in zip(fr[m][::4], sp[::4]):
            if a > 0.01:
                xx = ox + 4 + (f - 400) / 1200 * (size - 8)
                dr.line([(xx, base), (xx, base - a * (size / 3 - 14))], fill=col)
    dr.text((ox, 284), "quasi-sync 1 kHz grains at 20, 60, 150/s", fill=(180, 180, 190))
    im.save(out)
    return im


def quasi_sync(freq, rate, dur, seconds):
    """Equal grains at a steady rate, each restarting the sine (no phase continuity)."""
    n = int(seconds * SR)
    out = np.zeros(n + SR)
    g = grain(freq, dur)
    for k in range(int(seconds * rate)):
        i = int(round(k * SR / rate))
        out[i:i + len(g)] += g
    return out[:n]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="granular.png")
    ap.add_argument("--wav", help="also write a 6 s cloud and a stretched phrase here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    ws = {d: width_db(grain(1000, d), 1000) for d in (0.005, 0.01, 0.02, 0.04)}
    prod = [ws[d] * d for d in ws]
    check(max(prod) / min(prod) < 1.02 and abs(np.mean(prod) - 1.44) < 0.03,
          "Gabor's trade-off: halving a Hann grain doubles its bandwidth; -3 dB width x duration = "
          + ", ".join(f"{p:.3f}" for p in prod) + " (Hann window: 1.44 bins)")

    def spread(x):
        fr, sp = spectrum(x)
        p = sp ** 2
        return float(p[np.abs(fr - 1000) > 300].sum() / p.sum())
    n = int(0.02 * SR)
    sh, s5, s1, sr_ = (spread(grain(1000, 0.02)), spread(grain(1000, 0.02, "trap", int(0.005 * SR))),
                       spread(grain(1000, 0.02, "trap", int(0.001 * SR))), spread(grain(1000, 0.02, "rect")))
    check(sh < s5 < s1 < sr_, f"steeper attacks splash wider (Truax): power beyond 300 Hz of the 1 kHz line, 20 ms grains: "
          f"Hann {sh:.1e} < 5 ms ramps {s5:.1e} < 1 ms ramps {s1:.1e} < rectangle {sr_:.1e}")

    x = quasi_sync(1000, 50, 0.012, 2.0)
    fr, sp = spectrum(x * np.hanning(len(x)))
    def peak_near(f):
        m = np.abs(fr - f) < 15
        return fr[m][np.argmax(sp[m])]
    lines = [peak_near(1000 + k * 50) - (1000 + k * 50) for k in (-2, -1, 0, 1, 2)]
    mid = sp[np.abs(fr - 1025) < 3].max() / sp[np.abs(fr - 1000) < 3].max()
    check(max(abs(v) for v in lines) < 0.5 and mid < 0.05,
          f"quasi-synchronous grains at 50/s = amplitude modulation: a periodic train, lines at multiples of 50 Hz around 1 kHz (off by at most {max(abs(v) for v in lines):.2f} Hz), "
          f"nothing between ({mid:.3f} of a line)")

    h = int(0.05 * SR) // 2
    ola = np.zeros(40 * h + 2 * h)
    w = env(2 * h)
    for k in range(40):
        ola[k * h:k * h + 2 * h] += w
    ripple = float(np.abs(ola[2 * h:38 * h] - 1).max())
    check(ripple < 1e-12, f"Hann grains at 50% overlap sum to exactly 1 (ripple {ripple:.1e}), so granulation adds no tremolo")

    src = np.sin(2 * math.pi * 440 * np.arange(SR) / SR)
    naive = granulate(src, stretch=4.0)
    H = int(round(0.05 * SR)) // 2
    pred = 440 / 4 + round((440 - 440 / 4) * H / SR) * SR / H
    got = welch_peak(naive[SR // 2:3 * SR], 300, 600)
    check(abs(got - pred) < 0.5, f"naive x4 stretch of a 440 Hz tone (grains every {H} samples, no spray) lands on "
          f"{got:.2f} Hz: lines at f/s + m fs/hop, nearest {pred:.2f} (our derivation), so it is out of tune")

    st = granulate(src, stretch=4.0, overlap=4, spray=0.02, seed=2)
    pitch_st = centroid(st[SR // 4:int(3.75 * SR)], 340, 540)
    check(len(st) == 4 * SR and abs(pitch_st / 440 - 1) < 0.005,
          f"with random read offsets (spray +-20 ms, 4 grains overlapping) x4 stretch: {len(st) / SR:.2f} s long, "
          f"spectral centre {pitch_st:.2f} Hz (source 440)")

    src4 = np.sin(2 * math.pi * 440 * np.arange(4 * SR) / SR)
    ps = granulate(src4, stretch=1.0, pitch=1.5, overlap=4, spray=0.02, seed=3)
    pitch_ps = centroid(ps[SR // 4:int(3.75 * SR)], 560, 760)
    check(abs(len(ps) - 4 * SR) < 2 and abs(pitch_ps / 660 - 1) < 0.005,
          f"pitch shift x1.5 at the same length (grains read 1.5x faster): {pitch_ps:.2f} Hz (target 660)")

    phr = source_phrase(1.0)
    st3 = granulate(phr, stretch=3.0, overlap=4, spray=0.01, seed=4)
    errs = []
    for (t0, t1), f0 in (((0.05, 0.3), 440), ((0.7, 0.95), 330)):
        for h in (1, 3):
            c_src = centroid(phr[int(t0 * SR):int(t1 * SR)], h * f0 * 0.8, h * f0 * 1.2, n=2048)
            c_st = centroid(st3[int(3 * t0 * SR):int(3 * t1 * SR)], h * f0 * 0.8, h * f0 * 1.2, n=2048)
            errs.append(abs(c_st / c_src - 1))
    check(max(errs) < 0.005, f"x3 stretch of a phrase keeps the held 440 and 330 Hz notes and their 3rd harmonics in place "
          f"(worst {max(errs) * 100:.2f}%)")

    rms = {}
    counts = {}
    for d in (100, 400, 1600):
        c, on = cloud(8.0, d, 300, 3000, dur=0.02, seed=7)
        rms[d] = float(np.sqrt(np.mean(c[SR:7 * SR] ** 2)))
        per_s = np.histogram(on, bins=np.arange(0, 8.01, 0.25))[0]
        counts[d] = (per_s.mean() * 4, per_s.var() / per_s.mean())
    r1, r2 = rms[400] / rms[100], rms[1600] / rms[400]
    dens_ok = all(abs(counts[d][0] / d - 1) < 0.08 and 0.5 < counts[d][1] < 1.6 for d in counts)
    check(dens_ok and abs(r1 - 2) < 0.2 and abs(r2 - 2) < 0.2,
          f"asynchronous clouds: Poisson onsets ({', '.join(f'{counts[d][0]:.0f}/s var/mean {counts[d][1]:.2f}' for d in counts)}); "
          f"random-phase grains add in power, x4 density -> x{r1:.2f}, x{r2:.2f} RMS (sqrt 4 = 2)")

    g = grain(800, 0.02, "trap", int(0.003 * SR), phase=0.4) * np.linspace(1, 0.3, int(0.02 * SR))
    _, s_f = spectrum(g)
    _, s_r = spectrum(g[::-1])
    check(np.abs(s_f - s_r).max() < 1e-9 * s_f.max(), "a reversed grain has the same magnitude spectrum (why grains sound the same backwards)")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "g.wav")
    c6, _ = cloud(6.0, lambda t: 40 + 300 * t, 150, 4000, dur=0.03, seed=5)
    y = write_wav(wp, np.concatenate([c6, np.zeros(SR // 2), granulate(source_phrase(1.0), stretch=3.0, overlap=4, spray=0.01, seed=4)]))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(y) and np.abs(back - y).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of a 6 s cloud and a x3 stretched phrase: {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
