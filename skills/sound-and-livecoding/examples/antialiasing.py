#!/usr/bin/env python3
"""Aliasing in synthesis and distortion: a naive sawtooth or a hard clipper makes harmonics above Nyquist that
fold back as inharmonic tones. Two cheap fixes: PolyBLEP oscillators and antiderivative antialiasing (ADAA).

PolyBLEP, from Valimaki, Pekonen and Nam, "Perceptually informed synthesis of bandlimited classical waveforms
using integrated polynomial interpolation" (JASA 131(1), 2012): integrate a linear (first-order Lagrange /
B-spline) interpolator, subtract the unit step and add the residual, scaled by the step height, to the one sample
before and the one sample after each jump, at fractional delay d = p(n) / (f0 / fs). The paper reports this
two-sample version alias-free (masking model, 44.1 kHz) up to about 2.1 kHz and higher orders far beyond.

ADAA, from Parker, Zavalishin and Le Bivic, "Reducing the aliasing of nonlinear waveshaping using continuous-time
convolution" (DAFx 2016) and Jatin Chowdhury's CCRMA notebook on it: first order
y[n] = (F1(x[n]) - F1(x[n-1])) / (x[n] - x[n-1]) with F1' = f, falling back to f((x[n] + x[n-1]) / 2) when the
inputs are close; second order with F2'' = f; hard-clip and tanh antiderivatives; about half a sample of delay.

Findings recorded by the checks (ours): the two-sample PolyBLEP saw is exactly the ideal saw filtered by a
two-sample triangle, so every harmonic is scaled by sinc^2(f / fs) and nothing else; in the linear region ADAA is
a 2-tap (first order) or 3-tap (second order) average, i.e. 0.5 or 1 sample of delay and a gentle treble droop;
the x[n] = x[n-2] fallback for second order is our derivation: 2 (F1(a)(a - b) - F2(a) + F2(b)) / (a - b)^2.

numpy + Pillow + the standard library.

  python3 antialiasing.py --out antialiasing.png --wav antialiasing.wav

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

SR = 48000
N = 1 << 16
BG = (14, 15, 20)


# ---------- PolyBLEP oscillators ----------

def blep(p, dt):
    """Residual of a unit upward step at phase 0 for samples with phase p (0..1) and phase step dt.
    Sample just after the jump (d = p/dt < 1): -(1 - d)^2 / 2. Sample just before (e = (1-p)/dt < 1): (1 - e)^2 / 2."""
    r = np.zeros_like(p)
    a = p < dt
    d = p[a] / dt[a]
    r[a] = -0.5 * (1 - d) ** 2
    b = p > 1 - dt
    e = (1 - p[b]) / dt[b]
    r[b] = 0.5 * (1 - e) ** 2
    return r


def phases(freq, n=None):
    """Phase 0..1 and step for a (possibly per-sample) frequency in Hz."""
    if np.isscalar(freq):
        freq = np.full(n, float(freq))
    dt = freq / SR
    p = np.concatenate([[0.0], np.cumsum(dt)[:-1]]) % 1.0
    return p, dt


def saw(p, dt, bl=True):
    y = 2 * p - 1
    return y + (-2) * blep(p, dt) if bl else y


def square(p, dt, bl=True):
    y = np.where(p < 0.5, 1.0, -1.0)
    if bl:
        y = y + 2 * blep(p, dt) - 2 * blep((p + 0.5) % 1.0, dt)
    return y


def exact_phase(k):
    """Phase of a periodic tone with exactly k cycles in N samples (so its harmonics land on FFT bins)."""
    n = np.arange(N, dtype=np.int64)
    return ((n * k) % N) / N, np.full(N, k / N)


def tri_filtered_saw(n_idx, k):
    """Independent reference: the continuous saw 2p - 1 convolved with the 2-sample triangle, exact per sample.
    Breaks the integral at the kernel's corners and at the jump; each piece is a quadratic, so 3-point Gauss is exact."""
    P = N / k
    gx, gw = np.polynomial.legendre.leggauss(3)
    out = []
    for n in n_idx:
        brk = [-1.0, 0.0, 1.0]
        m = math.floor((n + 1) / P)
        while m * P > n - 1:
            tj = n - m * P
            if -1 < tj < 1:
                brk.append(tj)
            m -= 1
        brk = sorted(set(brk))
        acc = 0.0
        for a, b in zip(brk[:-1], brk[1:]):
            tau = 0.5 * (b - a) * gx + 0.5 * (a + b)
            ph = ((n - tau) / P) % 1.0
            acc += 0.5 * (b - a) * float(np.sum(gw * (2 * ph - 1) * (1 - np.abs(tau))))
        out.append(acc)
    return np.array(out)


def alias_stats(y, k, fmax=None):
    """Exact bins: harmonics of k cycles per N sit on bins m k; aliases (folded) can never land there for odd k.
    Returns total alias / harmonic power (dB), loudest alias / fundamental (dB, only below fmax if given), spectrum."""
    X = np.fft.rfft(y) / N
    P = np.abs(X) ** 2
    P[0] = 0
    hb = np.arange(k, N // 2 + 1, k)
    harm = P[hb].sum()
    mask = np.ones_like(P, bool)
    mask[hb] = False
    mask[0] = False
    alias = P[mask].sum()
    sel = mask if fmax is None else mask & (np.arange(len(P)) * SR / N < fmax)
    worst = P[sel].max()
    return 10 * math.log10(alias / harm), 10 * math.log10(worst / P[k]), X


# ---------- ADAA ----------

def clip(x):
    return np.clip(x, -1.0, 1.0)


def clip_F1(x):
    ax = np.abs(x)
    return np.where(ax <= 1, 0.5 * x * x, ax - 0.5)


def clip_F2(x):
    ax = np.abs(x)
    return np.where(ax <= 1, x ** 3 / 6, (0.5 * x * x + 1 / 6) * np.sign(x) - 0.5 * x)


def tanh_F1(x):
    ax = np.abs(x)
    return ax + np.log1p(np.exp(-2 * ax)) - math.log(2)


def adaa1(x, f, F1, tol=1e-6, periodic=True):
    x1 = np.roll(x, 1) if periodic else np.concatenate([[x[0]], x[:-1]])
    dx = x - x1
    near = np.abs(dx) < tol
    safe = np.where(near, 1.0, dx)
    return np.where(near, f(0.5 * (x + x1)), (F1(x) - F1(x1)) / safe)


def adaa2(x, f, F1, F2, tol=1e-6, tol2=1e-3, periodic=True):
    if periodic:
        x1, x2 = np.roll(x, 1), np.roll(x, 2)
    else:
        x1 = np.concatenate([[x[0]], x[:-1]])
        x2 = np.concatenate([[x[0]], x1[:-1]])

    def D(a, b):
        d = a - b
        near = np.abs(d) < tol
        return np.where(near, F1(0.5 * (a + b)), (F2(a) - F2(b)) / np.where(near, 1.0, d))

    d02 = x - x2
    main = 2 * (D(x, x1) - D(x1, x2)) / np.where(np.abs(d02) < tol2, 1.0, d02)
    a = 0.5 * (x + x2)
    dab = a - x1
    nb = np.abs(dab) < tol2
    fb = np.where(nb, f(0.5 * (a + x1)),
                  2 * (F1(a) * dab - F2(a) + F2(x1)) / np.where(nb, 1.0, dab) ** 2)
    return np.where(np.abs(d02) < tol2, fb, main)


def oversampled(fn_cont, k, factor):
    """Run fn on the input evaluated at factor x N points, then brick-wall back to N (an ideal resampler)."""
    t = np.arange(N * factor) / (N * factor)
    y = fn_cont(t)
    X = np.fft.rfft(y)[: N // 2 + 1] / factor
    X[-1] = X[-1].real
    return np.fft.irfft(X, N)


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


def odd_k(f):
    k = int(round(f * N / SR))
    return k if k % 2 else k + 1


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Aliasing: naive (red) vs PolyBLEP saw and ADAA clipper (green); folded partials are the inharmonic grass",
            fill=(200, 200, 210))
    red, grn, org = (230, 110, 100), (150, 220, 140), (240, 190, 90)

    def spec_panel(ox, specs, k, title):
        """Grey sticks: the harmonics (of the last spectrum). Coloured lines: the loudest alias per pixel column."""
        dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
        yy = lambda db: 44 + (0 - np.clip(db, -120, 0)) / 120 * (size - 8)
        xx = lambda b: ox + 4 + b / (N // 2) * (size - 9)
        hb = np.arange(k, N // 2 + 1, k)
        hdb = 20 * np.log10(np.abs(specs[-1][0][hb]) * 2 + 1e-12)
        for b, v in zip(hb, hdb):
            dr.line([(xx(b), 40 + size - 4), (xx(b), yy(v))], fill=(120, 120, 135), width=2)
        for X, col in specs:
            db = 20 * np.log10(np.abs(X) * 2 + 1e-12)
            db[hb] = -200
            db[0] = -200
            cols = np.array_split(db, size - 8)
            dr.line([(ox + 4 + i, yy(c.max())) for i, c in enumerate(cols)], fill=col, width=2)
        dr.text((ox, 284), title, fill=(180, 180, 190))

    k = odd_k(2489)
    p, dt = exact_phase(k)
    spec_panel(20, [(alias_stats(saw(p, dt, False), k)[2], red), (alias_stats(saw(p, dt), k)[2], grn)], k,
               "saw 2.49 kHz: harmonics (grey), alias floor")

    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    k2 = odd_k(3100)
    p, dt = exact_phase(k2)
    j0 = int(np.argmax(p[1:] < p[:-1])) + 1
    idx = np.arange(j0 - 8, j0 + 9)
    fine = np.linspace(idx[0], idx[-1], 400)
    ref = tri_filtered_saw(fine, k2)
    X = lambda v: ox + 8 + (v - idx[0]) / (idx[-1] - idx[0]) * (size - 16)
    Y = lambda v: 40 + size / 2 - v * (size / 2 - 14)
    dr.line([(X(a), Y(b)) for a, b in zip(fine, ref)], fill=(110, 110, 130))
    for i in idx:
        for v, col, dx in ((saw(p, dt, False)[i], red, -2), (saw(p, dt)[i], grn, 2)):
            dr.ellipse([X(i) + dx - 3, Y(v) - 3, X(i) + dx + 3, Y(v) + 3], fill=col)
    dr.text((ox, 284), "samples at a jump; grey = saw * triangle", fill=(180, 180, 190))

    ox = 510
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    fs_ = np.geomspace(100, 4000, 28)
    for bl, col in ((False, red), (True, grn)):
        pts = []
        for f in fs_:
            kk = odd_k(f)
            pp, dd = exact_phase(kk)
            w = alias_stats(saw(pp, dd, bl), kk, 5000)[1]
            pts.append((ox + 4 + math.log(f / 100) / math.log(40) * (size - 8), 44 + (-np.clip(w, -120, 0)) / 120 * (size - 8)))
        dr.line(pts, fill=col, width=2)
    dr.text((ox, 284), "saw alias under 5 kHz, dB vs f0 0.1-4 kHz", fill=(180, 180, 190))

    kc = odd_k(1244.5)
    x = 3 * np.sin(2 * np.pi * kc * np.arange(N) / N)
    spec_panel(755, [(alias_stats(clip(x), kc)[2], red), (alias_stats(adaa1(x, clip, clip_F1), kc)[2], org),
                     (alias_stats(adaa2(x, clip, clip_F1, clip_F2), kc)[2], grn)], kc,
               "clip x3 1.24 kHz: plain, ADAA1 (amber), ADAA2")
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="antialiasing.png")
    ap.add_argument("--wav", help="also write naive then PolyBLEP saw sweeps, and plain then ADAA hard clipping, here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    # 1. residual shape: the two-sample BLEP is the integrated triangle minus the step
    d = np.random.default_rng(0).random(2000)
    g = lambda t: np.where(t < -1, 0, np.where(t < 0, 0.5 * (1 + t) ** 2, np.where(t < 1, 1 - 0.5 * (1 - t) ** 2, 1)))
    after = -0.5 * (1 - d) ** 2
    before = 0.5 * d ** 2
    e1 = float(np.abs(after - (g(d) - 1)).max())
    e2 = float(np.abs(before - g(d - 1)).max())
    r0 = -0.5 * (1 - np.array([0.0, 1.0])) ** 2
    check(e1 < 1e-15 and e2 < 1e-15 and r0[0] == -0.5 and r0[1] == 0.0,
          f"BLEP residuals are the integrated 2-sample triangle minus the unit step (after: -(1-d)^2/2, before: d^2/2; error {max(e1, e2):.0e}); "
          "the sample on the jump takes the midpoint and the residual is 0 one full sample away (the after-sample form d^2/2 + d - 1/2 that we read in the paper's extracted text "
          "would be 1 there, so we use the continuous form)")

    # 2. PolyBLEP saw = ideal saw convolved with the triangle, sample by sample
    k = odd_k(2489)
    p, dt = exact_phase(k)
    ys = saw(p, dt)
    pick = np.concatenate([np.arange(0, 60), np.random.default_rng(1).integers(0, N, 200)])
    ref = tri_filtered_saw(pick, k)
    err = float(np.abs(ys[pick] - ref).max())
    check(err < 1e-10, f"the PolyBLEP saw at {k * SR / N:.2f} Hz equals the continuous saw filtered by the 2-sample triangle at every tested sample "
          f"(260 samples, Gauss quadrature reference, max error {err:.0e})")

    # 3. so its harmonics are exactly the ideal ones times sinc^2(f/fs)
    X = np.fft.rfft(ys) / N
    m = np.arange(1, (N // 2) // k + 1)
    want = 1j / (np.pi * m) * np.sinc(m * k / N) ** 2
    herr = float(np.abs(X[m * k] - want).max() / (1 / np.pi))
    droop = 20 * math.log10(np.sinc(9 * k / N) ** 2)
    check(herr < 1e-9, f"its harmonic m is i/(pi m) * sinc^2(m f0/fs) to {herr:.0e} of the fundamental: an amplitude droop "
          f"(harmonic 9 at {9 * k * SR / N / 1000:.1f} kHz is {droop:.2f} dB), and all aliasing is the triangle's sidelobes")

    # 4. aliasing: naive vs PolyBLEP saw and square
    rows = []
    for f in (440, 1244.5, 2489, 4978):
        kk = odd_k(f)
        pp, dd = exact_phase(kk)
        rows.append((kk * SR / N, [alias_stats(fn(pp, dd, bl), kk, 5000)[1] for fn in (saw, square) for bl in (False, True)],
                     [alias_stats(saw(pp, dd, bl), kk)[1] for bl in (False, True)]))
    low = [r[1][0] - r[1][1] for r in rows] + [r[1][2] - r[1][3] for r in rows]
    top = [r[2][0] - r[2][1] for r in rows]
    check(min(low) > 35 and max(top) < 10,
          "loudest alias below 5 kHz relative to the fundamental, naive -> PolyBLEP: "
          + "; ".join(f"{r[0]:.0f} Hz saw {r[1][0]:.1f} -> {r[1][1]:.1f} dB, square {r[1][2]:.1f} -> {r[1][3]:.1f}" for r in rows)
          + f" ({min(low):.0f}-{max(low):.0f} dB better). Near Nyquist it only gains {min(top):.1f}-{max(top):.1f} dB "
          "(the triangle's response there is sinc^2(1/2) = -7.8 dB), which is why the paper's masking model counts")

    # 5. square keeps its odd-only spectrum
    kk = odd_k(1000)
    pp, dd = exact_phase(kk)
    Xq = np.fft.rfft(square(pp, dd)) / N
    ev = np.abs(Xq[2 * kk: N // 2 + 1: 2 * kk]).max()
    od = abs(Xq[kk])
    check(ev / od < 1e-12, f"PolyBLEP square (both edges corrected) keeps even harmonics at {ev / od:.0e} of the fundamental")

    # 6. antiderivatives
    rng = np.random.default_rng(2)
    xa, xb = rng.uniform(-3, 3, 300), rng.uniform(-3, 3, 300)
    gx, gw = np.polynomial.legendre.leggauss(40)
    q1 = q2 = qt = 0.0
    for u, v in zip(xa, xb):
        pts = sorted({u, v, *[c for c in (-1.0, 1.0) if min(u, v) < c < max(u, v)]})
        I1 = I2 = It = 0.0
        for s0, s1 in zip(pts[:-1], pts[1:]):
            z = 0.5 * (s1 - s0) * gx + 0.5 * (s0 + s1)
            w = 0.5 * (s1 - s0) * gw
            I1 += float(np.sum(w * clip(z)))
            I2 += float(np.sum(w * clip_F1(z)))
            It += float(np.sum(w * np.tanh(z)))
        lo, hi = min(u, v), max(u, v)
        q1 = max(q1, abs(I1 - (clip_F1(hi) - clip_F1(lo))))
        q2 = max(q2, abs(I2 - (clip_F2(hi) - clip_F2(lo))))
        qt = max(qt, abs(It - (tanh_F1(hi) - tanh_F1(lo))))
    big = float(tanh_F1(np.array([400.0]))[0] - (400 - math.log(2)))
    check(max(q1, q2, qt) < 1e-12 and abs(big) < 1e-12,
          f"antiderivatives checked by quadrature on 300 random spans: hard clip F1 {q1:.0e}, F2 {q2:.0e}, tanh F1 = log cosh {qt:.0e}; "
          "the |x| + log1p(e^-2|x|) - log 2 form does not overflow at x = 400")

    # 7. linear region: ADAA is a short average (delay + droop)
    xs = np.clip(rng.standard_normal(5000) * 0.3, -0.9, 0.9)
    l1 = float(np.abs(adaa1(xs, clip, clip_F1) - 0.5 * (xs + np.roll(xs, 1))).max())
    l2 = float(np.abs(adaa2(xs, clip, clip_F1, clip_F2) - (xs + np.roll(xs, 1) + np.roll(xs, 2)) / 3).max())
    kd = odd_k(3000)
    xd = 0.8 * np.sin(2 * np.pi * kd * np.arange(N) / N)
    Xa = np.fft.rfft(adaa1(xd, clip, clip_F1))[kd] / np.fft.rfft(xd)[kd]
    lag = -np.angle(Xa) / (2 * np.pi * kd / N)
    check(l1 < 1e-12 and l2 < 1e-9 and abs(lag - 0.5) < 1e-9 and abs(abs(Xa) - math.cos(math.pi * kd / N)) < 1e-12,
          f"below the clip level ADAA1 is (x[n] + x[n-1]) / 2 ({l1:.0e}) and ADAA2 is (x[n] + x[n-1] + x[n-2]) / 3 ({l2:.0e}): "
          f"at 3 kHz ADAA1 lags {lag:.3f} samples with gain {abs(Xa):.4f} = cos(pi f/fs); compensate the delay inside feedback loops")

    # 8. hard clip aliasing
    kc = odd_k(1244.5)
    tc = np.arange(N) / N
    xc = 3 * np.sin(2 * np.pi * kc * tc)
    res = {
        "plain": alias_stats(clip(xc), kc)[:2],
        "ADAA1": alias_stats(adaa1(xc, clip, clip_F1), kc)[:2],
        "ADAA2": alias_stats(adaa2(xc, clip, clip_F1, clip_F2), kc)[:2],
        "4x oversampled": alias_stats(oversampled(lambda t: clip(3 * np.sin(2 * np.pi * kc * t)), kc, 4), kc)[:2],
    }
    x2 = 3 * np.sin(2 * np.pi * kc * np.arange(2 * N) / (2 * N))
    y2 = adaa1(x2, clip, clip_F1)
    Y2 = np.fft.rfft(y2)[: N // 2 + 1] / 2
    Y2[-1] = Y2[-1].real
    res["ADAA1 + 2x"] = alias_stats(np.fft.irfft(Y2, N), kc)[:2]
    check(res["ADAA1"][0] < res["plain"][0] - 6 and res["ADAA2"][0] < res["ADAA1"][0] - 3 and res["ADAA1 + 2x"][0] < res["ADAA1"][0] - 6,
          f"hard clip of a 3x sine at {kc * SR / N:.1f} Hz, total alias power / harmonic power (loudest alias): "
          + ", ".join(f"{name} {v[0]:.1f} dB ({v[1]:.1f})" for name, v in res.items()))

    # 9. tanh drive
    kt = odd_k(2489)
    xt = 10 * np.sin(2 * np.pi * kt * tc)
    tp = alias_stats(np.tanh(xt), kt)[:2]
    ta = alias_stats(adaa1(xt, np.tanh, tanh_F1), kt)[:2]
    check(ta[0] < tp[0] - 5, f"tanh drive x10 at {kt * SR / N:.1f} Hz: alias power {tp[0]:.1f} -> {ta[0]:.1f} dB with ADAA1 (loudest {tp[1]:.1f} -> {ta[1]:.1f})")

    # 10. WAV
    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "a.wav")
    n = 3 * SR
    fsw = 200 * 40 ** (np.arange(n) / n)
    pp, dd = phases(fsw)
    tt = np.arange(SR) / SR
    xin = 5 * np.sin(2 * np.pi * 1760 * tt)
    parts = [0.5 * saw(pp, dd, False), np.zeros(SR // 4), 0.5 * saw(pp, dd), np.zeros(SR // 4),
             0.5 * clip(xin), np.zeros(SR // 4), 0.5 * adaa2(xin, clip, clip_F1, clip_F2, periodic=False)]
    yv = write_wav(wp, np.concatenate(parts))
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(yv) and np.abs(back - yv).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip: naive then PolyBLEP saw sweeps 200 Hz-8 kHz, then plain then ADAA2 clipping at 1760 Hz ({len(back)} samples)")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
