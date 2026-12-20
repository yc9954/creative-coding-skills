#!/usr/bin/env python3
"""Modal synthesis: a struck object rings as a sum of exponentially decaying sines, one per vibration mode. The
mode frequencies come from the object's shape, the strike position sets how hard each mode is hit, and each mode
is one two-pole resonator driven by the strike.

From Perry Cook's "Modal Synthesis" slides (CCRMA): an excitation drives resonant filters; free-free bars have
modes 1.0, 2.765, 5.404, 8.933 times the fundamental; plates and drums are inharmonic (round = Bessel), with
center and edge strikes sounding different. The Csound manual's modal ratio table (compiled by John Bower,
contributed by Scott Lindroth) lists a uniform aluminum bar as 1, 2.756, 5.423, 8.988, 13.448, 18.680, a uniform
wooden bar, a xylophone (1, 3.932, 9.538 ...), tabla, bowls and a wine glass. Wikipedia's circular membrane page
says the modes are Bessel functions of order m times cos(m theta), with frequencies tied to Bessel roots (its
formulas did not render, so the numbers here are computed).

Our derivations, checked below: a free-free Euler-Bernoulli bar has modes where cos(x) cosh(x) = 1, so the
ratios are (x_n / x_1)^2 = 1, 2.7565, 5.4039, 8.9330, 13.3443, 18.6380 - Cook's 2.765 looks like a transposed
2.756, and the Csound aluminum bar's upper ratios sit 0.3-0.7% above the ideal beam. A membrane's ratios are
Bessel roots over 2.4048 (1, 1.594, 2.136, 2.296, ...); a strike at the center excites only the m = 0 modes.

numpy + Pillow + the standard library (Bessel functions from Bessel's integral).

  python3 modal.py --out modal.png --wav modal.wav

No code copied; written fresh.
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
CSOUND_ALU_BAR = [1, 2.756, 5.423, 8.988, 13.448, 18.680]
CSOUND_XYLO = [1, 3.932, 9.538, 16.688, 24.566, 31.147]
COOK_BAR = [1.0, 2.765, 5.404, 8.933]


def bisect(f, a, b, it=200):
    fa = f(a)
    for _ in range(it):
        m = 0.5 * (a + b)
        fm = f(m)
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return 0.5 * (a + b)


def free_free_roots(n=6):
    """Roots of cos(x) cosh(x) = 1 (x > 0), written as cos(x) - 1/cosh(x) = 0 to stay well scaled."""
    g = lambda x: math.cos(x) - 1 / math.cosh(x)
    out = []
    k = 1
    while len(out) < n:
        lo, hi = (k + 0.5) * math.pi - 0.6, (k + 0.5) * math.pi + 0.6
        if g(lo) * g(hi) < 0:
            out.append(bisect(g, lo, hi))
        k += 1
    return np.array(out)


def bar_shape(beta, x):
    """Free-free mode shape for beta L = beta on x in [0, 1] (our derivation)."""
    s = (math.cosh(beta) - math.cos(beta)) / (math.sinh(beta) - math.sin(beta))
    return np.cosh(beta * x) + np.cos(beta * x) - s * (np.sinh(beta * x) + np.sin(beta * x))


def bessel_j(m, x, k=2048):
    tau = (np.arange(k) + 0.5) * math.pi / k
    return np.cos(m * tau - np.multiply.outer(np.atleast_1d(x), np.sin(tau))).mean(-1)


def bessel_zeros(m, count):
    xs = np.linspace(0.5, 20, 4000)
    v = bessel_j(m, xs)
    out = []
    for i in np.where(np.sign(v[:-1]) != np.sign(v[1:]))[0]:
        out.append(bisect(lambda q: float(bessel_j(m, q)[0]), xs[i], xs[i + 1], 60))
        if len(out) == count:
            break
    return out


def membrane_modes(mmax=3, nmax=3):
    modes = []
    for m in range(mmax + 1):
        for n, z in enumerate(bessel_zeros(m, nmax), 1):
            modes.append((m, n, z))
    modes.sort(key=lambda t: t[2])
    return modes


def resonator(x, f, tau, fs=SR):
    """Two-pole resonator whose impulse response is exactly exp(-t/tau) sin(2 pi f t) (impulse-invariant,
    our derivation): y[n] = r sin(w) x[n-1] + 2 r cos(w) y[n-1] - r^2 y[n-2], r = exp(-1/(tau fs))."""
    w = 2 * math.pi * f / fs
    r = math.exp(-1 / (tau * fs))
    a1, a2, b1 = 2 * r * math.cos(w), -r * r, r * math.sin(w)
    y = np.zeros(len(x))
    y1 = y2 = x1 = 0.0
    for n, xn in enumerate(x.tolist()):
        yn = b1 * x1 + a1 * y1 + a2 * y2
        y[n] = yn
        y2, y1, x1 = y1, yn, xn
    return y


def modal_note(freqs, amps, taus, seconds, fs=SR, vectorised=True):
    """Sum of decaying sines. vectorised=True evaluates the closed form; False runs the resonator bank on an
    impulse (same signal)."""
    n = int(seconds * fs)
    t = np.arange(n) / fs
    if vectorised:
        out = np.zeros(n)
        for f, a, tau in zip(freqs, amps, taus):
            if f < fs / 2:
                out += a * np.exp(-t / tau) * np.sin(2 * math.pi * f * t)
        return out
    imp = np.zeros(n)
    imp[0] = 1.0
    return sum(a * resonator(imp, f, tau, fs) for f, a, tau in zip(freqs, amps, taus) if f < fs / 2)


def bar_note(f1, strike=0.2, seconds=2.0, ratios=None, tau1=0.9):
    x = free_free_roots(6)
    ratios = (x / x[0]) ** 2 if ratios is None else np.asarray(ratios)
    amps = np.array([bar_shape(b, strike) for b in x]) / ratios
    taus = tau1 / ratios ** 0.7
    return modal_note(f1 * ratios, amps, taus, seconds)


def drum_note(f1, r_strike=0.0, theta=0.3, seconds=1.5):
    modes = membrane_modes(3, 3)
    z01 = modes[0][2]
    freqs, amps, taus = [], [], []
    for m, n, z in modes:
        w = float(bessel_j(m, z * r_strike)[0]) * math.cos(m * theta)
        freqs.append(f1 * z / z01)
        amps.append(w / (z / z01))
        taus.append(0.5 / (z / z01))
    return modal_note(freqs, amps, taus, seconds)


def amp_at(x, f, fs=SR, tol=3):
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    fr = np.fft.rfftfreq(len(x), 1 / fs)
    return float(sp[np.abs(fr - f) < tol].max())


def peak_freqs(x, count, lo=20, hi=20000, fs=SR):
    nfft = 1 << 20
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), nfft))
    fr = np.fft.rfftfreq(nfft, 1 / fs)
    idx = np.where((fr > lo) & (fr < hi))[0]
    loc = idx[(sp[idx] > sp[idx - 1]) & (sp[idx] >= sp[idx + 1])]
    picked = []
    for k in loc[np.argsort(sp[loc])[::-1]]:
        if all(abs(fr[k] - fr[j]) > 30 for j in picked):
            picked.append(k)
        if len(picked) == count:
            break
    out = []
    for k in picked:
        a, b, c = np.log(sp[k - 1:k + 2])
        out.append(fr[k] + 0.5 * (a - c) / (a - 2 * b + c) * (fr[1] - fr[0]))
    return np.sort(out)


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


def phrase():
    notes = [(0.0, "bar", 392), (0.35, "bar", 523.25), (0.7, "drum", 110), (1.0, "bar", 659.25),
             (1.35, "drum", 110), (1.5, "bar", 783.99), (2.0, "drum", 82)]
    out = np.zeros(int(4.0 * SR))
    for t0, kind, f in notes:
        x = bar_note(f) if kind == "bar" else 0.7 * drum_note(f, r_strike=0.35 if f > 100 else 0.0)
        i = int(t0 * SR)
        out[i:i + len(x)] += x[:len(out) - i]
    return out


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Modal synthesis: decaying sines at a bar's and a drum's mode frequencies, weighted by where it is struck",
            fill=(200, 200, 210))
    ox = 20
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    xs = np.linspace(0, 1, 300)
    roots = free_free_roots(4)
    cols = [(240, 180, 90), (150, 220, 140), (120, 200, 240), (200, 130, 230)]
    for k, (b, col) in enumerate(zip(roots, cols)):
        y = bar_shape(b, xs)
        y = y / np.abs(y).max()
        mid = 40 + size / 8 + k * size / 4
        dr.line([(ox + 6 + u * (size - 12), mid - v * (size / 8 - 6)) for u, v in zip(xs, y)], fill=col, width=2)
    dr.text((ox, 284), "free-free bar modes 1-4", fill=(180, 180, 190))

    ox = 265
    modes = membrane_modes(3, 3)[:4]
    half = size // 2
    g = np.linspace(-1, 1, half)
    X, Y = np.meshgrid(g, -g)
    R, T = np.hypot(X, Y), np.arctan2(Y, X)
    for k, (m, n, z) in enumerate(modes):
        u = bessel_j(m, (z * np.clip(R, 0, 1)).ravel()).reshape(R.shape) * np.cos(m * T)
        u = u / np.abs(u[R <= 1]).max()
        rgb = np.zeros((half, half, 3)) + np.array(BG)
        pos, neg = np.clip(u, 0, 1), np.clip(-u, 0, 1)
        rgb = rgb * (1 - np.maximum(pos, neg))[..., None] + pos[..., None] * np.array([240, 180, 90]) + neg[..., None] * np.array([120, 200, 240])
        rgb[R > 1] = BG
        im.paste(Image.fromarray(rgb.astype(np.uint8)), (ox + (k % 2) * half, 40 + (k // 2) * half))
    dr.text((ox, 284), "drum modes (0,1) (1,1) (2,1) (0,2)", fill=(180, 180, 190))

    im.paste(to_img(spectrogram(phrase()), (240, 180, 90), size), (510, 40))
    dr.text((510, 284), "bars and drums, 4 s", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    for row, (r_s, col) in enumerate(((0.0, (150, 220, 140)), (0.6, (200, 130, 230)))):
        x = drum_note(200, r_strike=r_s)
        sp = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        fr = np.fft.rfftfreq(len(x), 1 / SR)
        m = fr < 900
        sp = sp[m] / sp[m].max()
        base = 40 + (row + 1) * size / 2 - 8
        dr.line([(ox + 4 + f_ / 900 * (size - 8), base - a * (size / 2 - 16)) for f_, a in zip(fr[m][::3], sp[::3])], fill=col)
    dr.text((ox, 284), "drum spectra: center vs r = 0.6 strike", fill=(180, 180, 190))
    im.save(out)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="modal.png")
    ap.add_argument("--wav", help="also write the bar-and-drum phrase here")
    a = ap.parse_args()
    bad = 0
    total = 0

    def check(ok, msg):
        nonlocal bad, total
        total += 1
        print(("OK   " if ok else "FAIL ") + msg)
        bad += not ok

    x = free_free_roots(6)
    ratios = (x / x[0]) ** 2
    cook = np.array(COOK_BAR)
    alu = np.array(CSOUND_ALU_BAR)
    check(abs(x[0] - 4.7300) < 1e-4 and np.abs(ratios[2:4] - cook[2:4]).max() < 5e-4 and abs(ratios[1] - 2.756) < 1e-3
          and abs(cook[1] - ratios[1]) > 5e-3,
          "free-free bar (cos x cosh x = 1): x = " + ", ".join(f"{v:.4f}" for v in x[:4]) + "; ratios "
          + ", ".join(f"{v:.4f}" for v in ratios) + f"; Cook's 5.404 and 8.933 match, his 2.765 does not ({ratios[1]:.4f}; Csound has 2.756)")

    dev = (alu[2:] / ratios[2:6] - 1) * 100
    check(np.all(dev > 0.2) and np.all(dev < 0.8),
          "Csound's 'uniform aluminum bar' 5.423, 8.988, 13.448, 18.680 sit " + ", ".join(f"{v:.2f}%" for v in dev)
          + " above the ideal beam (our comparison; a measured bar or a thicker-beam model)")

    worst = 0.0
    for b in x[:4]:
        sg = (math.cosh(b) - math.cos(b)) / (math.sinh(b) - math.sin(b))
        sc = np.abs(bar_shape(b, np.linspace(0, 1, 400))).max()
        for q in (0.0, 1.0):
            d2 = math.cosh(b * q) - math.cos(b * q) - sg * (math.sinh(b * q) - math.sin(b * q))
            d3 = math.sinh(b * q) + math.sin(b * q) - sg * (math.cosh(b * q) - math.cos(b * q))
            worst = max(worst, abs(d2) / sc, abs(d3) / sc)
    check(worst < 1e-8, f"the mode shapes cosh + cos - s (sinh + sin) have free ends (no bending moment or shear): "
          f"y'' and y''' (over beta^2, beta^3) vanish at both ends to {worst:.0e} of the shape's size, given cos x cosh x = 1 (our derivation)")

    mid = [abs(float(bar_shape(b, 0.5))) / np.abs(bar_shape(b, np.linspace(0, 1, 400))).max() for b in x[:4]]
    nm = bar_note(440, strike=0.5, seconds=1.5)
    rr = [amp_at(nm, 440 * r) for r in ratios[:3]]
    check(mid[1] < 1e-9 and mid[3] < 1e-9 and rr[1] / rr[0] < 1e-4 and rr[2] / rr[0] > 1e-2,
          f"a strike at the middle misses modes 2 and 4 (their shapes cross zero there, {mid[1]:.0e}): mode 2 at {440 * ratios[1]:.0f} Hz comes out "
          f"{rr[1] / rr[0]:.1e} of mode 1, mode 3 {rr[2] / rr[0]:.2f}")

    imp = np.zeros(4000)
    imp[0] = 1.0
    y = resonator(imp, 523.25, 0.05)
    t = np.arange(4000) / SR
    ref = np.exp(-t / 0.05) * np.sin(2 * math.pi * 523.25 * t)
    e = float(np.abs(y - ref).max())
    v1 = bar_note(330, seconds=0.5)
    xr = free_free_roots(6)
    rat = (xr / xr[0]) ** 2
    amps = np.array([bar_shape(b, 0.2) for b in xr]) / rat
    v2 = modal_note(330 * rat, amps, 0.9 / rat ** 0.7, 0.5, vectorised=False)
    e2 = float(np.abs(v1 - v2).max())
    check(e < 1e-12 and e2 < 1e-9, f"one two-pole resonator per mode: impulse response = exp(-t/tau) sin(2 pi f t) sample for sample ({e:.0e}); "
          f"the resonator bank equals the closed-form sum ({e2:.0e})")

    pk = peak_freqs(bar_note(220, strike=0.13, seconds=2.0), 6)
    want = 220 * ratios
    check(np.abs(pk / want - 1).max() < 5e-4, "the synthesised bar's spectral peaks sit on 220 Hz x the ratios: "
          + ", ".join(f"{v:.1f}" for v in pk) + " Hz")

    modes = membrane_modes(3, 3)
    z01 = modes[0][2]
    mr = [(m, n, z / z01) for m, n, z in modes]
    want_r = [1.0, 1.594, 2.136, 2.296, 2.653, 2.918]
    check(abs(z01 - 2.404826) < 1e-5 and all(abs(r[2] - w) < 1e-3 for r, w in zip(mr, want_r)),
          "circular membrane modes (m, n) by Bessel root / 2.4048: " + ", ".join(f"({m},{n}) {r:.3f}" for m, n, r in mr[:7])
          + " - inharmonic, as Cook says (our computation)")

    c = drum_note(200, r_strike=0.0)
    e_ = drum_note(200, r_strike=0.6)
    m0 = [200 * r for m, n, r in mr if m == 0][:3]
    mx = [200 * r for m, n, r in mr if m > 0][:4]
    c0 = max(amp_at(c, f) for f in m0)
    cx = max(amp_at(c, f) for f in mx)
    ex = max(amp_at(e_, f) for f in mx)
    check(cx / c0 < 1e-4 and ex / max(amp_at(e_, f) for f in m0) > 0.1,
          f"a center strike rings only the m = 0 modes (others {cx / c0:.0e} of them; J_m(0) = 0 for m > 0); off center at r = 0.6 they reach "
          f"{ex / max(amp_at(e_, f) for f in m0):.2f} - Cook's center vs edge strike")

    xy = modal_note(500 * np.array(CSOUND_XYLO), [1, 0.4, 0.2, 0.1, 0.05, 0.03], [0.6, 0.25, 0.1, 0.05, 0.03, 0.02], 1.0)
    pk = peak_freqs(xy, 4)
    check(np.abs(pk / (500 * np.array(CSOUND_XYLO[:4])) - 1).max() < 5e-4 and CSOUND_XYLO[1] / ratios[1] > 1.4,
          f"Csound's xylophone ratios (1, 3.932, 9.538, 16.688) render as listed; its second mode is {CSOUND_XYLO[1] / ratios[1]:.2f}x a uniform bar's, "
          "close to two octaves (3.932 vs 4; our comparison)")

    tmp = tempfile.mkdtemp()
    wp = a.wav or os.path.join(tmp, "m.wav")
    yv = write_wav(wp, phrase())
    back, sr = read_wav(wp)
    check(sr == SR and len(back) == len(yv) and np.abs(back - yv).max() <= 0.5 / 32767 + 1e-12,
          f"16-bit WAV round trip of a 4 s bar-and-drum phrase: {len(back)} samples")

    A = np.asarray(render(a.out), float)
    B = np.asarray(render(os.path.join(tmp, "b.png")), float)
    sd = float(A.mean(-1).std())
    check(np.array_equal(A, B) and sd > 10, f"render is deterministic and not blank (stddev {sd:.1f})")
    print(f"{total - bad}/{total} checks passed; wrote {a.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
