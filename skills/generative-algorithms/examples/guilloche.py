#!/usr/bin/env python3
"""Guilloché: banknote rosettes, geometric-lathe roulettes, rose-engine cams and wavy line engines.

Guilloché is the fine, machine-engraved line pattern on watch dials, certificates and banknotes. The
machines (rose engine, straight-line engine, geometric lathe) move a cutter against the work through
cams and gear trains, so the lines are sums and products of sinusoids. Four ways to draw it:

  1. Band rosette (the banknote look): two "envelope" curves in polar form,
       r_in(t)  = R_in  + a_in  sin(f_in t)
       r_out(t) = R_out + a_out sin(f_out t + p)
     and a family of N curves woven between them,
       r_i(t) = r_in(t) + (r_out(t) - r_in(t)) * (1 + sin(m t + 2 pi i / N)) / 2.
     Every curve stays inside the band and touches both edges; any two cross exactly 2m times per turn;
     the family's mean radius is the middle of the band at every angle. Stack bands whose edges match
     to build a full rosette.
  2. Geometric lathe (several wheels): z(t) = sum_k a_k exp(i n_k t). With integer n_k the curve closes
     after one turn and has rotational symmetry of order gcd of the differences n_k - n_1.
  3. Rose engine: the work turns while a cam ("rosette") with k lobes pushes it in and out,
     r(t) = R + A cam(k t); after each pass the cutter steps in ("pumping") and the phase may advance,
     which gives the classic watch-dial basket weave.
  4. Straight-line engine: y_j(x) = j d + A sin(2 pi x / L + j dphi). Neighbouring lines come closest at
     d - 2 A |sin(dphi / 2)|, so that is the safe spacing for a pen or a burin.

The fine lines are an anti-copy feature: sampling them on a grid of almost the same pitch (a scanner or
a halftone screen) makes a coarse moiré beat at the difference frequency.

  python3 guilloche.py --out guilloche.png
  python3 guilloche.py --svg rosette.svg --size 1000          # one banknote rosette as SVG polylines
  python3 guilloche.py --selftest                              # 11 checks

Written from Wikipedia's "Guilloché", MathWorld's "Guilloche Pattern", Ed Pegg Jr's MAA column "Math
Games: Guilloché Patterns" and Keith Peters' "Coding Curves 12: Guilloche Patterns" (bit-101.com);
no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
TAU = 2 * math.pi


# ---------------------------------------------------------------- 1 band rosette
def envelope(t, R, a=0.0, f=0, p=0.0):
    return R + a * np.sin(f * t + p)


def band_family(t, inner, outer, m, N, phase=0.0):
    """N curves between two envelopes; returns radii, shape (N, len(t))."""
    ri = envelope(t, *inner)
    ro = envelope(t, *outer)
    i = np.arange(N)[:, None]
    w = 0.5 * (1 + np.sin(m * t[None, :] + TAU * i / N + phase))
    return ri[None, :] + (ro - ri)[None, :] * w


def polar(t, r, centre=0j):
    return centre + r * np.exp(1j * t)


# a banknote rosette: three bands that share their edges
ROSETTE = [
    # (inner (R, a, f, p), outer (R, a, f, p), m, N)
    ((0.10, 0.00, 0, 0.0), (0.38, 0.05, 12, 0.0), 12, 8),
    ((0.38, 0.05, 12, 0.0), (0.70, 0.07, 18, 0.5), 18, 12),
    ((0.70, 0.07, 18, 0.5), (0.96, 0.02, 36, 0.0), 36, 16),
]


def rosette_paths(samples=4000, bands=ROSETTE):
    t = np.linspace(0, TAU, samples, endpoint=False)
    paths = []
    for inner, outer, m, N in bands:
        R = band_family(t, inner, outer, m, N)
        for r in R:
            paths.append(polar(t, r))
    return paths


# ---------------------------------------------------------------- 2 geometric lathe
def lathe(t, wheels):
    """wheels: list of (amplitude, integer or rational frequency, phase)."""
    z = np.zeros_like(t, dtype=complex)
    for a, n, p in wheels:
        z += a * np.exp(1j * (n * t + p))
    return z


LATHE = [(0.62, 1, 0.0), (0.22, -11, 0.0), (0.13, 13, 0.3)]


def lathe_family(samples=6000, copies=12, wheels=LATHE):
    """Copies with the small wheels advanced in phase: the engraver's 'phasing'."""
    t = np.linspace(0, TAU, samples, endpoint=False)
    out = []
    for c in range(copies):
        w = [(a, n, p + (TAU * c / copies if j else 0.0)) for j, (a, n, p) in enumerate(wheels)]
        out.append(lathe(t, w))
    return out


def symmetry_order(z, max_order=60, tol=1e-9):
    """Largest s such that rotating the closed curve by 2 pi / s maps it onto itself (point-set test).
    Sample the curve with a count divisible by the orders you test, so rotated samples land on samples."""
    best = 1
    zs = z[:: max(1, len(z) // 1500)]
    for s in range(2, max_order + 1):
        rz = zs * np.exp(1j * TAU / s)
        d = np.abs(rz[:, None] - z[None, :]).min(1)
        if d.max() < tol:
            best = s
    return best


# ---------------------------------------------------------------- 3 rose engine
def cam(u, shape="sine"):
    if shape == "sine":
        return np.sin(u)
    if shape == "triangle":
        return 2 / math.pi * np.arcsin(np.sin(u))
    if shape == "scallop":
        return 1 - 2 * np.abs(np.sin(u / 2))
    raise ValueError(shape)


def rose_engine(samples=4000, passes=40, R0=0.95, step=0.021, A=0.035, k=24, dphase=None, shape="sine"):
    """Passes of a rose-engine cutter: radius steps in each pass, cam phase advances by dphase."""
    t = np.linspace(0, TAU, samples, endpoint=False)
    if dphase is None:
        dphase = math.pi / 2
    out = []
    for j in range(passes):
        r = R0 - j * step + A * cam(k * t + j * dphase, shape)
        if (r <= 0).any():
            break
        out.append(polar(t, r))
    return out


# ---------------------------------------------------------------- 4 straight-line engine
def line_engine(x, n_lines, d, A, L, dphi):
    j = np.arange(n_lines)[:, None]
    return j * d + A * np.sin(TAU * x[None, :] / L + j * dphi)


# ---------------------------------------------------------------- moiré
def sample_peak(period_lines, pitch, n=4096):
    """Sample a cosine line pattern of the given period at a grid of the given pitch; return the
    frequency (cycles per unit length) of the strongest non-zero component of the samples."""
    x = np.arange(n) * pitch
    f = 0.5 + 0.5 * np.cos(TAU * x / period_lines)
    F = np.abs(np.fft.rfft(f - f.mean()))
    k = int(np.argmax(F[1:])) + 1
    return k / (n * pitch)


def alias(freq, fs):
    """Frequency seen after sampling at rate fs (folded into [0, fs / 2])."""
    a = freq % fs
    return min(a, fs - a)


# ---------------------------------------------------------------- drawing
def draw_paths(paths, size, colour, width=1.0, ss=3, scale=None, centre=None, closed=True, bg=BG):
    S = size * ss
    im = Image.new("RGB", (S, S), bg)
    dr = ImageDraw.Draw(im)
    sc = (scale or 0.48) * S
    cx, cy = (S / 2, S / 2) if centre is None else centre
    for z in paths:
        pts = np.stack([cx + z.real * sc, cy - z.imag * sc], 1)
        if closed:
            pts = np.vstack([pts, pts[:1]])
        dr.line([tuple(p) for p in pts], fill=colour, width=max(1, int(round(width * ss))))
    return im.resize((size, size), Image.LANCZOS)


def write_svg(paths, path, size=1000, stroke="#1d5a3c"):
    half = size / 2
    sc = 0.48 * size
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">',
             f'<rect width="{size}" height="{size}" fill="white"/>']
    for z in paths:
        pts = " ".join(f"{half + p.real * sc:.2f},{half - p.imag * sc:.2f}" for p in z)
        lines.append(f'<polygon points="{pts}" fill="none" stroke="{stroke}" stroke-width="0.35"/>')
    lines.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return len(paths)


def render(out, samples=3000):
    W, H, P = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Guilloche", fill=(200, 200, 210))
    panels = []
    panels.append(draw_paths(rosette_paths(samples), P, (120, 200, 150), width=0.45))
    panels.append(draw_paths(lathe_family(samples * 2), P, (230, 190, 110), width=0.45))
    panels.append(draw_paths(rose_engine(samples, shape="sine"), P, (150, 180, 240), width=0.5))
    # straight-line engine
    x = np.linspace(0, 1, samples)
    Y = line_engine(x, 46, 0.022, 0.03, 0.25, 0.22)
    paths = [((x - 0.5) * 1.9) + 1j * ((y - Y.max() / 2) * 1.9) for y in Y]
    panels.append(draw_paths(paths, P, (220, 150, 190), width=0.5, closed=False))
    labels = ("banknote rosette: 3 bands, 36 curves", "geometric lathe: 3 wheels, phased",
              "rose engine: 24-lobe cam, pumped", "straight-line engine: wavy lines")
    for i, (p, s) in enumerate(zip(panels, labels)):
        xx = 20 + i * 245
        im.paste(p, (xx, 40))
        dr.text((xx, 284), s, fill=(200, 200, 210))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def crossings(a, b, eps=1e-12):
    """Sign changes of a - b around a closed curve, ignoring rounding noise at the crossings."""
    d = a - b
    s = np.sign(np.where(np.abs(d) < eps, 0.0, d))
    nz = np.flatnonzero(s)
    s = s[nz]
    return int(np.sum(s != np.roll(s, 1)))


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    t = np.linspace(0, TAU, 20000, endpoint=False)

    # 1 band containment and touching both edges
    worst_out, worst_touch = 0.0, 0.0
    for inner, outer, m, N in ROSETTE:
        R = band_family(t, inner, outer, m, N)
        ri, ro = envelope(t, *inner), envelope(t, *outer)
        worst_out = max(worst_out, float((ri - R).max()), float((R - ro).max()))
        worst_touch = max(worst_touch, float(np.abs(R - ri).min(1).max()), float(np.abs(R - ro).min(1).max()))
    check("band curves stay between the envelopes and touch both", worst_out <= 1e-12 and worst_touch < 1e-4,
          f"furthest outside {worst_out:.1e}; every curve comes within {worst_touch:.1e} of each edge")

    # 2 family mean is the middle of the band
    inner, outer, m, N = ROSETTE[1]
    R = band_family(t, inner, outer, m, N)
    mid = 0.5 * (envelope(t, *inner) + envelope(t, *outer))
    err = float(np.abs(R.mean(0) - mid).max())
    check("the family's mean radius is the middle of the band at every angle", err < 1e-12,
          f"max error {err:.1e} over {N} curves (the N phase-shifted sines sum to 0)")

    # 3 crossings: 2m per pair per turn
    counts = set()
    for i in range(N):
        for j in range(i + 1, N):
            counts.add(crossings(R[i], R[j]))
    check("any two curves of a band cross exactly 2m times per turn", counts == {2 * m},
          f"m = {m}: {N * (N - 1) // 2} pairs, crossing counts {sorted(counts)}")

    # 4 closure and symmetry of the band rosette
    fold = math.gcd(*[f for b in ROSETTE for f in (b[0][2], b[1][2], b[2])] )
    paths = rosette_paths(2520)
    b0 = ROSETTE[0]
    g1 = math.gcd(math.gcd(b0[0][2], b0[1][2]), b0[2])
    s1 = symmetry_order(paths[0], 40)  # one curve of the first band
    first = np.cumsum([0] + [b[3] for b in ROSETTE])[:-1]
    zall = np.concatenate([paths[i] for i in first])  # one curve from each band
    s3 = symmetry_order(zall, 40)
    check("rosette symmetry equals the gcd of its frequencies", s1 == g1 and s3 == fold,
          f"one curve of band 1: order {s1} (gcd {g1}); one curve from each band: order {s3} (gcd {fold})")

    # 5 geometric lathe: closes after one turn, symmetry = gcd of differences
    tt = np.linspace(0, TAU, 6001)
    zz = lathe(tt, LATHE)
    close = abs(zz[-1] - zz[0])
    orders = []
    for wheels in (LATHE, [(0.6, 1, 0), (0.3, -5, 0)], [(0.5, 2, 0), (0.3, 9, 0), (0.15, -12, 0)]):
        ns = [n for _, n, _ in wheels]
        g = 0
        for n in ns[1:]:
            g = math.gcd(g, n - ns[0])
        zw = lathe(np.linspace(0, TAU, 5880, endpoint=False), wheels)
        orders.append((symmetry_order(zw, 40), g))
    check("lathe curve closes after one turn; symmetry order = gcd(n_k - n_1)", close < 1e-12 and all(a == b for a, b in orders),
          f"closure gap {close:.1e}; (measured, gcd) {orders}")

    # 6 rational wheel: closes after q turns, not before
    wheels = [(0.6, 1, 0), (0.3, 7 / 3, 0)]
    gaps = []
    for turns in (1, 2, 3):
        a = lathe(np.array([0.0, TAU * turns]), wheels)
        gaps.append(float(abs(a[1] - a[0])))
    check("a wheel at p/q turns closes after q turns", gaps[0] > 0.1 and gaps[1] > 0.1 and gaps[2] < 1e-12,
          "gap after 1, 2, 3 turns: " + ", ".join(f"{g:.2e}" for g in gaps) + " for n = 7/3")

    # 7 rose engine: k lobes per pass, passes never cross when step > 2 A |sin(dphase / 2)|
    passes = rose_engine(8000, passes=30, k=24, A=0.035, step=0.021, dphase=math.pi / 2)
    r = np.abs(np.array(passes))
    lobes = int(np.sum((r[0] > np.roll(r[0], 1)) & (r[0] > np.roll(r[0], -1))))
    gap = float((r[:-1] - r[1:]).min())
    predicted = 0.021 - 2 * 0.035 * abs(math.sin(math.pi / 4))
    tight = rose_engine(8000, passes=30, k=24, A=0.035, step=0.021, dphase=math.pi)
    rt = np.abs(np.array(tight))
    cross = int(np.sum(rt[:-1] - rt[1:] < 0) > 0)
    check("rose engine: k lobes; neighbouring passes keep step - 2A|sin(dphase/2)| apart", lobes == 24 and abs(gap - predicted) < 1e-6,
          f"{lobes} lobes; min gap {gap:.6f} vs predicted {predicted:.6f} (negative: passes cross); "
          f"half-turn phasing crosses: {bool(cross)}")

    # 8 straight-line engine spacing
    x = np.linspace(0, 1, 20001)
    worst = 0.0
    for d, A, dphi in ((0.02, 0.03, 0.22), (0.02, 0.05, 0.6), (0.03, 0.01, 2.0)):
        Y = line_engine(x, 30, d, A, 0.25, dphi)
        mg = float(np.diff(Y, axis=0).min())
        worst = max(worst, abs(mg - (d - 2 * A * abs(math.sin(dphi / 2)))))
    check("straight-line engine: closest approach d - 2A|sin(dphi/2)|", worst < 1e-6,
          f"worst error {worst:.1e} on 3 settings")

    # 9 moiré: sampling fine lines near their own pitch gives the beat frequency
    rows = []
    ok = True
    for period, pitch in ((1.0, 1.05), (1.0, 0.97), (0.5, 0.52), (0.3, 0.29)):
        got = sample_peak(period, pitch)
        want = alias(1 / period, 1 / pitch)
        ok &= abs(got - want) < 1.5 / (4096 * pitch)
        rows.append(f"{period}/{pitch}: {got:.4f} vs {want:.4f}")
    check("moiré: fine lines sampled near their pitch beat at the difference frequency", ok,
          "; ".join(rows) + " cycles per unit (beat period = 1 / |1/p - 1/s|)")

    # 10 SVG export
    n = write_svg(rosette_paths(800), f"{tmp}/guilloche.svg", 800)
    txt = open(f"{tmp}/guilloche.svg").read()
    check("SVG has one closed polygon per curve", txt.count("<polygon") == n == sum(b[3] for b in ROSETTE),
          f"{n} polygons, {len(txt) // 1024} KB")

    # 11 render
    a = render(f"{tmp}/gu_a.png", 1500)
    b = render(f"{tmp}/gu_b.png", 1500)
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="guilloche.png")
    ap.add_argument("--svg", help="write the banknote rosette as SVG")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--samples", type=int, default=3000)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.svg:
        n = write_svg(rosette_paths(a.samples), a.svg, a.size)
        print(f"wrote {a.svg} ({n} curves)")
        return
    render(a.out, a.samples)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
