#!/usr/bin/env python3
"""Drawing with circles: Fourier epicycles for any closed path, and the spirograph as a two-circle case.

A closed path sampled at N points is a list of complex numbers z_n = x_n + i y_n. Its discrete Fourier
transform gives one rotating arm (an epicycle) per coefficient:

    c_k = (1/N) sum_n z_n exp(-2 pi i k n / N)          (k = 0 .. N-1)
    z(t) = sum_k c_k exp(i f_k t),   t in [0, 2 pi)      f_k = k if k <= N/2 else k - N  (signed frequency)

|c_k| is the arm's length (radius), arg c_k its starting angle, f_k how many turns it makes per loop.
Chaining the arms tip to tail and following the last tip redraws the path. c_0 does not turn: it is the
centre of mass of the samples. Drawing the arms largest first (as the Coding Train challenge #130 does) gives
the nicest picture, and keeping only the K largest arms is also the best K-arm fit at the samples (Parseval).

Gotchas this file measures:
  - use the SIGNED frequency. With f_k = k (0..N-1) the arms still pass through every sample, but between
    samples they whirl around; with f_k = k - N for the upper half the path is smooth.
  - resample the drawing evenly by arc length first. Mouse samples bunch up where the hand slowed down, and
    the DFT treats every sample as equal time, so with few arms the fast stretches get cut off.
  - corners and jumps ring (Gibbs): the overshoot stays about 9% of the jump however many arms you add.
    Lanczos sigma factors damp it.
  - separate x and y DFTs (the challenge's first version, real signals) need 2N arms for what N complex
    arms draw; their coefficients come in conjugate pairs.

Spirograph (hypotrochoid, small wheel r rolling inside ring R, pen at distance d from the wheel's centre):
    z(theta) = (R - r) e^{i theta} + d e^{-i (R - r)/r theta}
i.e. exactly two epicycles. With R/r = p/q in lowest terms the curve closes after q turns of theta (q loops of
the wheel around the ring); its DFT has exactly two arms, at +q and -(p - q) turns per loop. R = 2r gives an ellipse with semi-axes r + d and r - d.

  python3 fourier_epicycles.py --out fourier_epicycles.png
  python3 fourier_epicycles.py --selftest            # 12 checks
"""
import argparse
import math
import sys
import numpy as np
from PIL import Image, ImageDraw

TAU = 2 * math.pi

# ---------------------------------------------------------------- core


def dft(z):
    """Naive O(N^2) DFT scaled by 1/N (what you would write in p5.js). Returns c_0 .. c_{N-1}."""
    z = np.asarray(z, complex)
    N = len(z)
    n = np.arange(N)
    W = np.exp(-2j * np.pi * np.outer(n, n) / N)
    return W @ z / N


def signed_freq(k, N):
    return k if k <= N // 2 else k - N


def epicycles(c, signed=True):
    """List of (freq, amp, phase), largest arm first."""
    N = len(c)
    arms = [(signed_freq(k, N) if signed else k, abs(c[k]), float(np.angle(c[k]))) for k in range(N)]
    arms.sort(key=lambda a: -a[1])
    return arms


def chain(arms, t):
    """Arm joints at time t (array of complex, joints[0] = 0, joints[-1] = the pen)."""
    steps = [a * np.exp(1j * (f * t + ph)) for f, a, ph in arms]
    return np.concatenate([[0j], np.cumsum(steps)])


def evaluate(arms, ts):
    ts = np.asarray(ts, float)
    out = np.zeros(ts.shape, complex)
    for f, a, ph in arms:
        out += a * np.exp(1j * (f * ts + ph))
    return out


def resample_arclength(pts, N):
    """N points evenly spaced along the closed polyline pts (complex)."""
    p = np.asarray(pts, complex)
    q = np.concatenate([p, p[:1]])
    seg = np.abs(np.diff(q))
    s = np.concatenate([[0], np.cumsum(seg)])
    target = np.arange(N) * s[-1] / N
    i = np.clip(np.searchsorted(s, target, side="right") - 1, 0, len(seg) - 1)
    u = (target - s[i]) / np.where(seg[i] > 0, seg[i], 1)
    return q[i] + u * (q[i + 1] - q[i])


def dist_to_polyline(pts, poly):
    """Max over pts of the distance to the closed polyline poly (complex)."""
    a = np.asarray(poly, complex)
    b = np.roll(a, -1)
    d = b - a
    best = np.full(len(pts), np.inf)
    for p0, dd in zip(a, d):
        u = np.clip(np.real((pts - p0) * np.conj(dd)) / max(abs(dd) ** 2, 1e-30), 0, 1)
        best = np.minimum(best, np.abs(pts - (p0 + u * dd)))
    return float(best.max())


def hausdorff(a, b):
    """Symmetric Hausdorff distance between two point sets (complex)."""
    d = np.abs(np.asarray(a)[:, None] - np.asarray(b)[None, :])
    return float(max(d.min(1).max(), d.min(0).max()))


def star(points=5, r_out=1.0, r_in=0.42, rot=-math.pi / 2):
    ang = rot + np.arange(2 * points) * math.pi / points
    rad = np.where(np.arange(2 * points) % 2 == 0, r_out, r_in)
    return rad * np.exp(1j * ang)


def hypotrochoid(R, r, d, theta):
    """Classic spirograph formula."""
    x = (R - r) * np.cos(theta) + d * np.cos((R - r) / r * theta)
    y = (R - r) * np.sin(theta) - d * np.sin((R - r) / r * theta)
    return x + 1j * y


def hypo_arms(R, r, d):
    return [(1.0, R - r, 0.0), (-(R - r) / r, d, 0.0)]


def square_partial(t, terms, sigma=False):
    """Square wave (+1 on (0, pi), -1 on (pi, 2pi)) from its first `terms` odd harmonics."""
    t = np.asarray(t, float)
    M = 2 * terms - 1
    s = np.zeros_like(t)
    for j in range(terms):
        k = 2 * j + 1
        w = np.sinc(k / (M + 1)) if sigma else 1.0
        s += w * 4 / math.pi * np.sin(k * t) / k
    return s


def si(x, steps=20000):
    """Sine integral Si(x) by the midpoint rule."""
    u = (np.arange(steps) + 0.5) * x / steps
    return float(np.sum(np.sin(u) / u) * x / steps)


# ---------------------------------------------------------------- render

BG = (14, 15, 20)


def _xy(z, cx, cy, s):
    return [(cx + s * w.real, cy + s * w.imag) for w in np.atleast_1d(z)]


def render(out, seed=7):
    rng = np.random.default_rng(seed)
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)

    # panel 1: a star drawn by epicycles, chain shown at 70% of the loop
    N = 128
    z = resample_arclength(star(), N)
    arms = epicycles(dft(z))[:40]
    ts = np.linspace(0, TAU, 900)
    path = evaluate(arms, ts)
    cx, cy, s = 170, 175, 115
    upto = int(0.7 * len(ts))
    dr.line(_xy(path[:upto], cx, cy, s), fill=(255, 196, 92), width=2)
    joints = chain(arms, ts[upto])
    for (f, a, ph), j0 in zip(arms, joints[:-1]):
        if a * s > 1.2:
            p = _xy(j0, cx, cy, s)[0]
            rr = a * s
            dr.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], outline=(70, 90, 130))
    dr.line(_xy(joints, cx, cy, s), fill=(150, 200, 255), width=1)
    dr.text((20, 12), "40 arms, largest first", fill=(210, 210, 220))

    # panel 2: the same star with 2 / 3 / 5 / 60 arms
    cx, cy, s = 470, 175, 120
    dr.line(_xy(np.concatenate([star(), star()[:1]]), cx, cy, s), fill=(60, 62, 72), width=1)
    allarms = epicycles(dft(z))
    for K, col in [(2, (120, 120, 255)), (3, (90, 200, 255)), (5, (110, 230, 150)), (60, (255, 120, 120))]:
        p = evaluate(allarms[:K], ts)
        dr.line(_xy(np.concatenate([p, p[:1]]), cx, cy, s), fill=col, width=2)
    dr.text((350, 12), "2 / 3 / 5 / 60 arms", fill=(210, 210, 220))

    # panel 3: spirographs (two arms each), parameters from the seed
    cells = [(700, 95), (820, 95), (940, 95), (700, 250), (820, 250), (940, 250)]
    for cxy, hue in zip(cells, range(6)):
        p = int(rng.integers(5, 13))
        q = int(rng.integers(2, p))
        while math.gcd(p, q) != 1:
            q = int(rng.integers(2, p))
        R, r = 1.0, q / p
        d = float(rng.uniform(0.3, 1.0)) * r
        th = np.linspace(0, TAU * q, 1500)
        zz = hypotrochoid(R, r, d, th)
        zz /= np.abs(zz).max()
        col = tuple(int(150 + 100 * math.sin(hue * 1.1 + k * 2.1)) for k in range(3))
        dr.line(_xy(zz, cxy[0], cxy[1], 52), fill=col, width=1)
    dr.text((660, 12), "spirographs = two arms", fill=(210, 210, 220))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(1)
    N = 128
    z = resample_arclength(star(), N)
    c = dft(z)

    # 1 naive DFT = numpy FFT / N
    e = float(np.abs(c - np.fft.fft(z) / N).max())
    check("naive DFT equals numpy FFT / N", e < 1e-12, f"max diff {e:.1e}")

    # 2 all N arms pass through every sample; frame step dt = 2pi/N closes the loop
    arms = epicycles(c)
    tn = np.arange(N) * TAU / N
    e = float(np.abs(evaluate(arms, tn) - z).max())
    back = abs(evaluate(arms, [TAU])[0] - z[0])
    check("all N arms redraw the samples, t = 2pi returns to the start", e < 1e-9 and back < 1e-9,
          f"max error {e:.1e}, start gap {back:.1e}")

    # 3 signed vs unsigned frequencies: both exact at samples, unsigned whirls in between
    un = epicycles(c, signed=False)
    tm = tn + np.pi / N
    dev_s = dist_to_polyline(evaluate(arms, tm), star())
    dev_u = dist_to_polyline(evaluate(un, tm), star())
    e_u = float(np.abs(evaluate(un, tn) - z).max())
    check("signed frequency: smooth between samples, unsigned whirls", e_u < 1e-9 and dev_u > 20 * dev_s,
          f"both exact at samples (unsigned {e_u:.1e}); midpoint distance from the star "
          f"{dev_s:.3f} signed vs {dev_u:.3f} unsigned (star radius 1)")

    # 4 c_0 is the centroid; Parseval: truncation error = dropped energy; largest-first beats lowest-frequency-first
    by_amp = epicycles(c)
    by_freq = sorted(epicycles(c), key=lambda a: abs(a[0]))
    ok = abs(c[0] - z.mean()) < 1e-12
    worst = 0.0
    better = True
    for K in range(1, N):
        err = float(np.mean(np.abs(z - evaluate(by_amp[:K], tn)) ** 2))
        dropped = sum(a * a for _, a, _ in by_amp[K:])
        worst = max(worst, abs(err - dropped))
        errf = float(np.mean(np.abs(z - evaluate(by_freq[:K], tn)) ** 2))
        better &= err <= errf + 1e-12
    e10 = float(np.mean(np.abs(z - evaluate(by_amp[:10], tn)) ** 2))
    f10 = float(np.mean(np.abs(z - evaluate(by_freq[:10], tn)) ** 2))
    check("c0 = centroid; error = dropped energy; largest-first is the best K-arm fit",
          ok and worst < 1e-12 and better, f"Parseval gap {worst:.1e}; 10 arms: mean sq. error {e10:.4f} "
          f"largest-first vs {f10:.4f} lowest-frequency-first")

    # 5 moving, turning, re-starting and reversing the drawing
    a0 = np.abs(c)
    th = 0.7
    ct = dft(z + (0.3 - 0.2j))
    cr = dft(z * np.exp(1j * th))
    m = 17
    cs = dft(np.roll(z, -m))
    k = np.arange(N)
    cv = dft(np.concatenate([z[:1], z[:0:-1]]))
    ok = (abs(ct[0] - c[0] - (0.3 - 0.2j)) < 1e-12 and np.abs(ct[1:] - c[1:]).max() < 1e-12
          and np.abs(cr - c * np.exp(1j * th)).max() < 1e-12
          and np.abs(cs - c * np.exp(2j * np.pi * k * m / N)).max() < 1e-12
          and np.abs(np.abs(cs) - a0).max() < 1e-12
          and np.abs(cv - c[(-k) % N]).max() < 1e-12)
    check("move -> only c0, turn -> all phases, restart -> phase ramp, reverse -> k to -k", ok,
          "arm lengths unchanged by moving the start point or turning the drawing")

    # 6 separate x/y real DFTs (Coding Train v1) = same samples with 2N arms, conjugate pairs
    cx, cy = dft(z.real), dft(z.imag)
    xa, ya = epicycles(cx), epicycles(cy)
    x_back = evaluate(xa, tn).real
    y_back = evaluate(ya, tn).real
    e = max(float(np.abs(x_back - z.real).max()), float(np.abs(y_back - z.imag).max()))
    conj = float(np.abs(cx[1:] - np.conj(cx[1:][::-1])).max())
    nz_xy = int(np.sum(np.abs(cx) > 1e-9) + np.sum(np.abs(cy) > 1e-9))
    nz_c = int(np.sum(np.abs(c) > 1e-9))
    check("x/y real DFTs redraw the path with conjugate-pair arms", e < 1e-9 and conj < 1e-12 and nz_xy > nz_c,
          f"max error {e:.1e}; c_(N-k) = conj c_k to {conj:.0e}; non-zero arms {nz_xy} (x and y) vs {nz_c} (complex)")

    # 7 resample by arc length: a drawing with bunched-up mouse samples
    dense = resample_arclength(star(), 4000)
    sp = np.linspace(0, 1, 4000, endpoint=False)
    speed = 1 + 6 * (np.sin(5 * TAU * sp) > 0.6)          # slow strokes in some stretches
    idx = np.unique(np.searchsorted(np.cumsum(speed) / speed.sum(), np.linspace(0, 1, N, endpoint=False)))
    idx = np.clip(idx, 0, 3999)
    mouse = dense[idx]
    K = 16
    fine = np.linspace(0, TAU, 2000, endpoint=False)
    drawn = resample_arclength(mouse, 1500)                 # what the hand drew, as a dense polyline
    r_raw = evaluate(epicycles(dft(mouse))[:K], fine)
    r_even = evaluate(epicycles(dft(resample_arclength(mouse, len(mouse))))[:K], fine)
    raw, even = hausdorff(r_raw, drawn), hausdorff(r_even, drawn)
    sp_raw = np.abs(np.diff(r_raw))
    sp_even = np.abs(np.diff(r_even))
    q_raw, q_even = sp_raw.max() / sp_raw.mean(), sp_even.max() / sp_even.mean()
    check("arc-length resampling before the DFT", even < 0.7 * raw and q_even < 1.5 < q_raw,
          f"{len(mouse)} samples bunched where the hand slowed; with {K} arms the drawing is off by {raw:.3f} raw "
          f"vs {even:.3f} resampled (Hausdorff to the drawn line); pen speed max/mean {q_raw:.2f} vs {q_even:.2f}")

    # 8 Gibbs: overshoot stays ~9% of the jump; the peak moves in; sigma factors damp it
    peak_theory = 2 / math.pi * si(math.pi)
    tt = np.linspace(1e-5, math.pi / 2, 200001)
    peaks, where = [], []
    for terms in (25, 100, 400):
        s = square_partial(tt, terms)
        i = int(np.argmax(s))
        peaks.append(float(s[i]))
        where.append(float(tt[i]))
    sig = float(square_partial(tt, 100, sigma=True).max())
    ok = (all(abs(p - peak_theory) < 2e-3 for p in peaks) and where[0] > where[1] > where[2]
          and abs(where[2] - math.pi / 800) < 1e-4 and sig < 1.03)
    check("Gibbs overshoot does not shrink with more arms; sigma damps it", ok,
          f"peak {peaks[0]:.4f}/{peaks[1]:.4f}/{peaks[2]:.4f} for 25/100/400 terms vs (2/pi)Si(pi) = "
          f"{peak_theory:.4f} ({(peak_theory - 1) / 2:.1%} of the jump); first peak at {where[2]:.5f} = pi/(M+1) "
          f"{math.pi / 800:.5f}; Lanczos sigma peak {sig:.4f}")

    # 9 spirograph = two arms; closes after q turns, not before
    ok = True
    info = []
    for p, q, dd in [(5, 3, 0.4), (7, 2, 0.25), (8, 3, 0.3)]:
        R, r = 1.0, q / p
        th = np.linspace(0, TAU * q, 3001)
        e = float(np.abs(hypotrochoid(R, r, dd, th) - evaluate(hypo_arms(R, r, dd), th)).max())
        first = [j for j in range(1, q + 1) if abs(hypotrochoid(R, r, dd, TAU * j) - hypotrochoid(R, r, dd, 0)) < 1e-9]
        ok &= e < 1e-12 and first == [q]
        info.append(f"{p}/{q} closes at turn {first[0]}")
    check("spirograph formula = two epicycles, closes after q turns", bool(ok), "; ".join(info))

    # 10 DFT of a sampled spirograph finds exactly its two arms
    p, q, dd = 7, 3, 0.3
    R, r = 1.0, q / p
    Ns = 256
    zs = hypotrochoid(R, r, dd, np.arange(Ns) * TAU * q / Ns)
    cs = dft(zs)
    big = sorted((signed_freq(k, Ns), round(float(abs(cs[k])), 6)) for k in range(Ns) if abs(cs[k]) > 1e-9)
    want = sorted([(q, round(R - r, 6)), (-(p - q), round(dd, 6))])
    check("DFT of a sampled 7/3 spirograph = two arms at +q and -(p-q)", big == want,
          f"found {big}, expected {want}")

    # 11 R = 2r gives an ellipse with semi-axes r + d and r - d
    r, dd = 0.5, 0.2
    ze = hypotrochoid(2 * r, r, dd, np.linspace(0, TAU, 2001))
    a_, b_ = float(np.abs(ze.real).max()), float(np.abs(ze.imag).max())
    on = float(np.abs((ze.real / (r + dd)) ** 2 + (ze.imag / (r - dd)) ** 2 - 1).max())
    check("R = 2r spirograph is an ellipse", abs(a_ - (r + dd)) < 1e-9 and abs(b_ - (r - dd)) < 1e-6 and on < 1e-9,
          f"semi-axes {a_:.4f} x {b_:.4f} (want {r + dd} x {r - dd}), off the ellipse by {on:.0e}")

    # 12 render twice: same pixels, not blank
    a = render(f"{tmp}/fe_a.png")
    b = render(f"{tmp}/fe_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="fourier_epicycles.png")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
