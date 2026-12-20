#!/usr/bin/env python3
"""Subtractive synthesis with the Moog ladder filter: four one-pole low-passes in a row with the output fed back
to the input. Feedback k makes a resonant peak at the cutoff; push it far enough and the filter sings by itself.

From Levien ("A matrix approach to the Moog ladder filter", 2013): the linear ladder is
dy0/dt = w (x - k y3 - y0), dy_i/dt = w (y_{i-1} - y_i), with -12 dB at the cutoff when k = 0; it can be run
exactly enough by raising the Euler step matrix to a power of two (the input held over each sample). From
Huovilainen (DAFx 2004): each stage is y(n) = y(n-1) + g (x(n) - y(n-1)) with g = 1 - exp(-2 pi Fc / Fs), each
analog stage gives 45 degrees at cutoff (180 in all), the unit delay in the digital feedback adds phase and
mistunes the resonance, a tuning table can fix it, and tanh in each stage (the transistor law) needs oversampling.

Our derivations, checked below: H(s) = G^4 / (1 + k G^4) with G = w / (s + w), so the DC gain is 1 / (1 + k), and
G(jw)^4 = -1/4 means the filter oscillates at k = 4, at the cutoff.

numpy + Pillow + the standard library.

  python3 moog_ladder.py --out moog_ladder.png --wav ladder.wav

No code copied; written fresh from the equations above.
"""
import argparse
import math
import os
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

SR = 44100
BG = (14, 15, 20)


def levien_matrix(fc, k, fs=SR, n=10):
    """5x5 per-sample transition of [y0 y1 y2 y3 x] from 2^n Euler steps of the linear ladder."""
    w = 2 * math.pi * fc
    A = np.zeros((5, 5))
    A[0, 0], A[0, 3], A[0, 4] = -w, -w * k, w
    for i in (1, 2, 3):
        A[i, i - 1], A[i, i] = w, -w
    M = np.eye(5) + A / (fs * 2 ** n)
    for _ in range(n):
        M = M @ M
    return M


def run_matrix(x, fc, k, fs=SR):
    M = levien_matrix(fc, k, fs)
    s = np.zeros(5)
    out = np.empty(len(x))
    for i, v in enumerate(x):
        s[4] = v
        s = M @ s
        out[i] = s[3]
    return out


def matrix_response(fc, k, freqs, fs=SR):
    """Frequency response of the sampled system (input held, output sampled) from its state-space form."""
    M = levien_matrix(fc, k, fs)
    Ad, Bd = M[:4, :4], M[:4, 4]
    out = []
    for f in freqs:
        z = np.exp(2j * math.pi * f / fs)
        X = np.linalg.solve(z * np.eye(4) - Ad, Bd)
        out.append(z * X[3])
    return np.array(out)


def analog(fc, k, f):
    G = 1 / (1 + 1j * np.asarray(f) / fc)
    return G ** 4 / (1 + k * G ** 4)


def ladder_digital(x, g, k, nonlinear=False, drive=1.0):
    """Huovilainen's stage y += g (x - y) four times, feedback from the previous output sample (unit delay).
    nonlinear: tanh on each stage input and state (the linear limit is the same filter)."""
    y = np.zeros(4)
    out = np.empty(len(x))
    prev = 0.0
    th = math.tanh
    for i, v in enumerate(x):
        u = drive * v - k * prev
        if nonlinear:
            y[0] += g * (th(u) - th(y[0]))
            y[1] += g * (th(y[0]) - th(y[1]))
            y[2] += g * (th(y[1]) - th(y[2]))
            y[3] += g * (th(y[2]) - th(y[3]))
        else:
            y[0] += g * (u - y[0])
            y[1] += g * (y[0] - y[1])
            y[2] += g * (y[1] - y[2])
            y[3] += g * (y[2] - y[3])
        prev = y[3]
        out[i] = y[3]
    return out


def loop_phase(g, f, fs=SR):
    """Phase (radians, unwrapped sign) of the digital loop G_d(z)^4 z^-1 at frequency f."""
    z = np.exp(2j * math.pi * f / fs)
    Gd = g * z / (z - (1 - g))
    return 4 * np.angle(Gd) - 2 * math.pi * f / fs, abs(Gd) ** 4


def predicted_resonance(g, fs=SR):
    """Frequency where the digital loop turns 180 degrees, and the k that makes it oscillate there."""
    lo, hi = 1.0, fs / 2 - 1
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        ph, _ = loop_phase(g, mid, fs)
        lo, hi = (mid, hi) if ph > -math.pi else (lo, mid)
    f = 0.5 * (lo + hi)
    return f, 1 / loop_phase(g, f, fs)[1]


def tuned_g(fc, fs=SR):
    """Tuning table entry: the g whose loop turns 180 degrees exactly at fc."""
    lo, hi = 1e-6, 0.999
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        f, _ = predicted_resonance(mid, fs)
        lo, hi = (mid, hi) if f < fc else (lo, mid)
    return 0.5 * (lo + hi)


def ring_freq(y, fs=SR):
    tail = y[len(y) // 3:]
    nfft = 1 << 20
    sp = np.abs(np.fft.rfft(tail * np.hanning(len(tail)), nfft))
    fr = np.fft.rfftfreq(nfft, 1 / fs)
    k = int(np.argmax(sp[1:])) + 1
    a, b, c = np.log(sp[k - 1:k + 2])
    return fr[k] + 0.5 * (a - c) / (a - 2 * b + c) * (fr[1] - fr[0])


def saw(f0, n, fs=SR):
    """Band-limited sawtooth from its Fourier series."""
    t = np.arange(n) / fs
    out = np.zeros(n)
    for h in range(1, int(fs / 2 // f0) + 1):
        out += (-1) ** (h + 1) * np.sin(2 * math.pi * h * f0 * t) / h
    return 2 / math.pi * out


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


def spectrogram(x, n=2048, hop=256, fmax=6000):
    win = np.hanning(n)
    S = np.array([np.abs(np.fft.rfft(x[i:i + n] * win)) for i in range(0, len(x) - n, hop)]).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    S = S[fr <= fmax][::-1]
    db = 20 * np.log10(S / S.max() + 1e-9)
    return np.clip((db + 70) / 70, 0, 1)


def to_img(v, colour, size):
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS)


def sweep_voice(seconds=3.0, k=3.6):
    """110 Hz saw through the tuned digital ladder, cutoff sweeping 200 Hz -> 5 kHz -> 200 Hz (exponential)."""
    n = int(seconds * SR)
    x = saw(110, n)
    u = np.arange(n) / n
    fc = 200 * 25 ** (1 - np.abs(2 * u - 1))
    gtab_f = np.geomspace(100, 8000, 64)
    gtab = np.array([tuned_g(f) for f in gtab_f])
    g = np.interp(np.log(fc), np.log(gtab_f), gtab)
    y = np.zeros(4)
    out = np.empty(n)
    prev = 0.0
    for i in range(n):
        u_ = x[i] - k * prev
        gi = g[i]
        y[0] += gi * (u_ - y[0])
        y[1] += gi * (y[0] - y[1])
        y[2] += gi * (y[1] - y[2])
        y[3] += gi * (y[2] - y[3])
        prev = y[3]
        out[i] = y[3]
    return out, fc


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Moog ladder: four one-poles with feedback k; resonance at the cutoff, self-oscillation at k = 4",
            fill=(200, 200, 210))
    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    f = np.geomspace(50, 20000, 300)
    cols = [(120, 200, 240), (150, 220, 140), (240, 180, 90), (230, 110, 100), (200, 130, 230)]
    fx = lambda v: ox + 4 + math.log(v / 50) / math.log(400) * (size - 8)
    fy = lambda db: 44 + (24 - np.clip(db, -60, 24)) / 84 * (size - 8)
    for k, col in zip((0, 1, 2, 3, 3.8), cols):
        db = 20 * np.log10(np.abs(analog(1000, k, f)))
        dr.line([(fx(a), fy(b)) for a, b in zip(f, db)], fill=col, width=2)
        m = 20 * np.log10(np.abs(matrix_response(1000, k, f[::25])))
        for a, b in zip(f[::25], m):
            dr.ellipse([fx(a) - 2, fy(b) - 2, fx(a) + 2, fy(b) + 2], outline=(255, 255, 255))
    dr.text((ox, 284), "Fc 1 kHz, k = 0..3.8; dots = matrix run", fill=(180, 180, 190))

    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    imp = np.zeros(int(0.03 * SR))
    imp[0] = 1.0
    for row, (k, col) in enumerate(((3.8, (120, 200, 240)), (4.2, (230, 110, 100)))):
        y = run_matrix(imp, 1000, k)
        y = y / np.abs(y).max()
        mid = 40 + size / 4 + row * size / 2
        xs = np.linspace(ox + 4, ox + size - 4, len(y))
        dr.line(list(zip(xs, mid - y * (size / 4 - 10))), fill=col)
    dr.text((ox, 284), "impulse: k 3.8 rings down, 4.2 grows", fill=(180, 180, 190))

    v, _ = sweep_voice()
    im.paste(to_img(spectrogram(v), (240, 180, 90), size), (510, 40))
    dr.text((510, 284), "110 Hz saw, k 3.6, cutoff 200-5k-200", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    g = tuned_g(440)
    kc = predicted_resonance(g)[1]
    kick = np.zeros(int(0.06 * SR))
    kick[0] = 0.5
    for k, col in ((1.3 * kc, (200, 130, 230)), (1.1 * kc, (150, 220, 140))):
        y = ladder_digital(kick, g, k, nonlinear=True)[-int(0.02 * SR):]
        xs = np.linspace(ox + 4, ox + size - 4, len(y))
        dr.line(list(zip(xs, 40 + size / 2 - y * (size / 2 - 12) / 1.2)), fill=col, width=2)
    dr.text((ox, 284), "tanh ladder self-oscillating, k 1.1x and 1.3x", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="moog_ladder.png")
    ap.add_argument("--wav", help="also write the filter sweep and a self-oscillating note here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    f = np.geomspace(20, SR / 8, 60)
    worst = 0.0
    for k in (0, 2, 3.5):
        m = np.abs(matrix_response(1000, k, f))
        an = np.abs(analog(1000, k, f)) * np.sinc(f / SR)
        worst = max(worst, float(np.abs(20 * np.log10(m / an)).max()))
    check(worst < 0.05, f"Levien's matrix run (2^10 Euler steps per sample) matches H = G^4 / (1 + k G^4) times the hold's sinc droop within {worst:.3f} dB up to Fs/8 for k = 0, 2, 3.5")

    at = 20 * math.log10(abs(analog(1000, 0, 1000)))
    mt = 20 * math.log10(abs(matrix_response(1000, 0, [1000])[0]))
    check(abs(at + 12.04) < 0.01 and abs(mt + 12.04) < 0.05, f"k = 0: {mt:.2f} dB at the cutoff (Levien: -12 dB; four stages of -3.01 dB)")

    s = 20 * math.log10(abs(matrix_response(500, 0, [8000])[0]) / abs(matrix_response(500, 0, [4000])[0]))
    check(-24.5 < s < -22.5, f"four poles roll off {s:.2f} dB per octave well above the cutoff (8 vs 4 kHz with Fc 500 Hz; ideal -24)")

    dc = [abs(matrix_response(1000, k, [5])[0]) for k in (0, 1, 3)]
    check(all(abs(d - 1 / (1 + k)) < 1e-3 for d, k in zip(dc, (0, 1, 3))),
          "resonance costs bass: DC gain " + ", ".join(f"{d:.4f}" for d in dc) + " for k = 0, 1, 3 (1/(1+k), our derivation)")

    imp = np.zeros(int(0.25 * SR))
    imp[0] = 1.0
    def growth(k):
        y = run_matrix(imp, 1000, k)
        e1 = np.abs(y[int(0.05 * SR):int(0.1 * SR)]).max()
        e2 = np.abs(y[int(0.2 * SR):int(0.25 * SR)]).max()
        return e2 / e1, y
    g39, _ = growth(3.9)
    g41, y41 = growth(4.1)
    fr41 = ring_freq(y41)
    check(g39 < 1 < g41 and abs(fr41 / 1000 - 1) < 0.01,
          f"k = 4 is the edge: the impulse response shrinks x{g39:.3f} at k = 3.9 and grows x{g41:.3f} at 4.1 over 0.15 s, ringing at {fr41:.1f} Hz (Fc 1000)")

    rows = []
    for fc in (500, 2000, 5000):
        g = 1 - math.exp(-2 * math.pi * fc / SR)
        f_pred, kc = predicted_resonance(g)
        y = ladder_digital(imp[:int(0.5 * SR)] if len(imp) >= int(0.5 * SR) else np.r_[imp, np.zeros(int(0.25 * SR))], g, 0.995 * kc)
        rows.append((fc, f_pred, ring_freq(y), kc))
    pred_ok = all(abs(r[2] / r[1] - 1) < 0.002 for r in rows)
    mistune = [r[1] / r[0] - 1 for r in rows]
    check(pred_ok and 0 < mistune[0] < mistune[1] < mistune[2] and all(r[3] > 4 for r in rows),
          "untuned, Huovilainen's stages with g = 1 - exp(-2 pi Fc/Fs) and a unit-delay feedback ring sharp, worse as Fc rises, and need k > 4: "
          + ", ".join(f"{r[0]} Hz -> {r[2]:.0f} Hz (needs k {r[3]:.2f})" for r in rows)
          + "; loop-phase prediction matches the ring within 0.2% (our derivation)")

    errs = []
    for fc in (500, 2000, 5000, 8000):
        g = tuned_g(fc)
        _, kc = predicted_resonance(g)
        y = ladder_digital(np.r_[1.0, np.zeros(int(0.5 * SR))], g, 0.995 * kc)
        errs.append(abs(ring_freq(y) / fc - 1))
    check(max(errs) < 0.002, f"a tuning table (solve g so the loop turns 180 degrees at Fc) puts the resonance on Fc for 500 Hz..8 kHz within {max(errs) * 100:.3f}%")

    g = tuned_g(440)
    kc = predicted_resonance(g)[1]
    kick = np.zeros(int(1.0 * SR))
    kick[0] = 0.5
    lin = ladder_digital(kick, g, 1.2 * kc)
    nl = ladder_digital(kick, g, 1.2 * kc, nonlinear=True)
    amp_nl = (np.abs(nl[int(0.5 * SR):int(0.75 * SR)]).max(), np.abs(nl[int(0.75 * SR):]).max())
    f_nl = ring_freq(nl[int(0.5 * SR):])
    check(np.abs(lin).max() > 1e3 and abs(amp_nl[1] / amp_nl[0] - 1) < 0.01 and amp_nl[1] < 1.5 and abs(f_nl / 440 - 1) < 0.05,
          f"past the edge (k = 1.2 x critical) the linear ladder blows up (peak {np.abs(lin).max():.1e}); with tanh stages it settles to a "
          f"steady {amp_nl[1]:.3f}-amplitude sine at {f_nl:.1f} Hz, {(1 - f_nl / 440) * 100:.1f}% flat of the 440 Hz tuning (our measurement)")

    def h3(drive):
        x = np.sin(2 * math.pi * 220 * np.arange(SR // 2) / SR)
        y = ladder_digital(x, tuned_g(3000), 0.0, nonlinear=True, drive=drive)[SR // 4:]
        sp = np.abs(np.fft.rfft(y * np.hanning(len(y))))
        fr = np.fft.rfftfreq(len(y), 1 / SR)
        p = lambda fq: sp[np.abs(fr - fq) < 3].max()
        return p(660) / p(220)
    soft, hard = h3(0.1), h3(3.0)
    check(soft < 1e-3 and hard > 0.05, f"drive adds odd harmonics (the 'warmth'): 3rd/1st of a 220 Hz sine through the tanh ladder {soft:.1e} at drive 0.1, {hard:.3f} at drive 3")

    v, fc = sweep_voice()
    n = 2048
    cents = []
    for i in range(0, len(v) - n, 1024):
        sp = np.abs(np.fft.rfft(v[i:i + n] * np.hanning(n)))
        fr = np.fft.rfftfreq(n, 1 / SR)
        cents.append(math.log(float((fr * sp).sum() / sp.sum())))
    track = np.log(fc[np.arange(0, len(v) - n, 1024) + n // 2])
    r = float(np.corrcoef(cents, track)[0, 1])
    check(r > 0.95, f"subtractive voice: the saw's brightness follows the cutoff sweep (log centroid vs log cutoff r = {r:.3f})")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "l.wav")
    sing = ladder_digital(np.r_[0.5, np.zeros(SR)], tuned_g(440), 1.2 * predicted_resonance(tuned_g(440))[1], nonlinear=True)
    y = write_wav(wp, np.concatenate([v / np.abs(v).max(), np.zeros(SR // 4), sing / np.abs(sing).max()]))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(y) and np.abs(back - y).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of the sweep and a self-oscillating 440 Hz note: {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
