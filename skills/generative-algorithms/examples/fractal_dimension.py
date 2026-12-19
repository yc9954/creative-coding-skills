#!/usr/bin/env python3
"""Classic self-similar fractals and how to measure their dimension by box counting.

Box counting (Wikipedia, "Minkowski-Bouligand dimension"): lay a grid of boxes of side e over the set,
count the boxes N(e) that touch it, and watch how N grows as e shrinks; the dimension is the limit of
log N / log(1/e). A smooth curve gives 1 and a filled region 2. For self-similar sets made of N copies
scaled by 1/s it equals log N / log s, and Wikipedia's "List of fractals by Hausdorff dimension" gives
Cantor set 0.6309, Koch curve 1.2619, Sierpinski triangle 1.5850, Sierpinski carpet 1.8928, Vicsek 1.4649,
Menger sponge 2.7268, quadratic Koch type 2 (Minkowski sausage) 1.5000.

This file builds those sets as exact rasters or polylines, counts boxes (in 1D, 2D and 3D), fits the
slope on a log-log plot (our practical step; the page gives only the limit), and shows where the fit goes
wrong: boxes smaller than the drawing's pixels pull every curve toward dimension 1.

  python3 fractal_dimension.py --out fractal_dimension.png
  python3 fractal_dimension.py --koch 6 --single koch.png
  python3 fractal_dimension.py --selftest           # 11 checks

Written from those two Wikipedia pages; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- exact rasters
def cantor(level):
    a = np.ones(1, bool)
    for _ in range(level):
        z = np.zeros_like(a)
        a = np.concatenate([a, z, a])
    return a


def carpet(level, pattern):
    """Replace each cell by a 3x3 block where `pattern` is 1 (carpet: all but centre; Vicsek: cross)."""
    P = np.array(pattern, bool)
    a = np.ones((1, 1), bool)
    for _ in range(level):
        a = np.kron(P, a)
    return a


CARPET = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
VICSEK = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]


def menger(level):
    P = np.ones((3, 3, 3), bool)
    for i in range(3):
        for j in range(3):
            for k in range(3):
                if [i, j, k].count(1) >= 2:
                    P[i, j, k] = False
    a = np.ones((1, 1, 1), bool)
    for _ in range(level):
        a = np.kron(P, a)
    return a


def pascal_mod2(rows):
    """Row n, column k is C(n, k) mod 2 (k <= n), built by additions mod 2."""
    T = np.zeros((rows, rows), bool)
    T[0, 0] = True
    for n in range(1, rows):
        T[n, 0] = True
        T[n, 1:n + 1] = T[n - 1, :n] ^ T[n - 1, 1:n + 1]
    return T


# ---------------------------------------------------------------- curves
def koch_curve(level, a=(0.0, 0.0), b=(1.0, 0.0)):
    pts = [np.array(a), np.array(b)]
    rot = np.array([[0.5, -math.sqrt(3) / 2], [math.sqrt(3) / 2, 0.5]])
    for _ in range(level):
        new = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            d = (q - p) / 3
            new += [p + d, p + d + rot @ d, p + 2 * d, q]
        pts = new
    return np.array(pts)


def koch_snowflake(level):
    A, B, C = np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([0.5, math.sqrt(3) / 2])
    sides = [koch_curve(level, A, C), koch_curve(level, C, B), koch_curve(level, B, A)]  # bumps point outward
    return np.concatenate([sides[0][:-1], sides[1][:-1], sides[2]])


def minkowski_sausage(level):
    """Quadratic Koch type 2: each segment becomes 8 segments of 1/4."""
    pts = [np.array([0.0, 0.0]), np.array([1.0, 0.0])]
    steps = [(1, 0), (0, 1), (1, 0), (0, -1), (0, -1), (1, 0), (0, 1), (1, 0)]
    for _ in range(level):
        new = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            d = (q - p) / 4
            n = np.array([-d[1], d[0]])
            cur = p.copy()
            for sx, sy in steps:
                cur = cur + sx * d + sy * n
                new.append(cur.copy())
        pts = new
    return np.array(pts)


def rasterise_polyline(P, res, origin=None, span=None):
    """Mark every grid cell (res x res) that the polyline passes through. By default the bounding box is
    fitted; pass origin and span to keep the construction's own grid aligned with the boxes."""
    lo = P.min(0) if origin is None else np.asarray(origin, float)
    span = (P.max(0) - lo).max() if span is None else span
    Q = (P - lo) / span * (res - 1e-9)
    img = np.zeros((res, res), bool)
    for a, b in zip(Q, Q[1:]):
        n = int(max(abs(b - a).max() * 3, 1)) + 1
        t = np.linspace(0, 1, n)[:, None]
        c = np.floor(a + t * (b - a)).astype(int)
        img[c[:, 1], c[:, 0]] = True
    return img


def shoelace(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


# ---------------------------------------------------------------- box counting
def box_count(a, k):
    """Number of k x k (x k) boxes, aligned to the grid origin, that contain a True cell."""
    s = [math.ceil(n / k) * k for n in a.shape]
    pad = np.zeros(s, bool)
    pad[tuple(slice(0, n) for n in a.shape)] = a
    shape = []
    for n in s:
        shape += [n // k, k]
    v = pad.reshape(shape)
    axes = tuple(range(1, 2 * a.ndim, 2))
    return int(v.any(axis=axes).sum())


def fit_dimension(a, sizes):
    N = [box_count(a, k) for k in sizes]
    side = max(a.shape)
    x = np.log([side / k for k in sizes])
    y = np.log(N)
    slope = np.polyfit(x, y, 1)[0]
    return float(slope), N


def similarity(N, s):
    return math.log(N) / math.log(s)


# ---------------------------------------------------------------- render
def draw_mask(a, size, col):
    img = np.zeros(a.shape + (3,), np.uint8) + np.array(BG, np.uint8)
    img[a] = col
    return Image.fromarray(img).resize((size, size), Image.NEAREST)


def render(out):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Fractal dimension by box counting: count boxes N at each size, slope of log N vs log(1/e)", fill=(200, 200, 210))
    # 1 Koch snowflake
    big = Image.new("RGB", (460, 460), BG)
    bd = ImageDraw.Draw(big)
    P = koch_snowflake(5)
    c = P.mean(0)
    Q = (P - c) * 360 * np.array([1, -1]) + 230
    bd.line([tuple(p) for p in Q], fill=(120, 200, 210), width=2)
    im.paste(big.resize((230, 230), Image.LANCZOS), (20, 40))
    dr.text((20, 284), "Koch snowflake  1.2619", fill=(180, 180, 190))
    # 2 carpet, 3 Vicsek
    im.paste(draw_mask(carpet(5, CARPET), 230, (235, 190, 110)), (265, 40))
    dr.text((265, 284), "Sierpinski carpet  1.8928", fill=(180, 180, 190))
    im.paste(draw_mask(carpet(5, VICSEK), 230, (200, 150, 230)), (510, 40))
    dr.text((510, 284), "Vicsek fractal  1.4649", fill=(180, 180, 190))
    # 4 log-log plot
    x0, y0, w, h = 765, 50, 210, 210
    dr.rectangle([x0, y0, x0 + w, y0 + h], outline=(70, 72, 85))
    series = [("carpet", carpet(6, CARPET), (235, 190, 110)), ("Vicsek", carpet(6, VICSEK), (200, 150, 230)),
              ("Koch", rasterise_polyline(koch_curve(7), 729), (120, 200, 210)), ("Cantor dust", carpet(6, [[1, 0, 1], [0, 0, 0], [1, 0, 1]]), (235, 120, 95))]
    sizes = [3 ** j for j in range(1, 6)]
    for _, a, col in series:
        _, N = fit_dimension(a, sizes)
        xs = [math.log(729 / k) for k in sizes]
        ys = [math.log(n) for n in N]
        pts = [(x0 + 10 + (xv - 0.9) / 5.2 * (w - 20), y0 + h - 10 - yv / 12.5 * (h - 20)) for xv, yv in zip(xs, ys)]
        dr.line(pts, fill=col, width=2)
        for p in pts:
            dr.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=col)
    for i, (name, _, col) in enumerate(series):
        dr.text((x0 + 8, y0 + 6 + 13 * i), name, fill=col)
    dr.text((765, 284), "log N vs log(1/e): slope = dimension", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    page = {"Cantor set": (2, 3, 0.6309), "Koch curve": (4, 3, 1.2619), "Sierpinski triangle": (3, 2, 1.5850),
            "Sierpinski carpet": (8, 3, 1.8928), "Vicsek fractal": (5, 3, 1.4649), "Menger sponge": (20, 3, 2.7268),
            "quadratic Koch type 2": (8, 4, 1.5000)}
    ok = all(abs(similarity(N, s) - v) < 1e-4 for N, s, v in page.values())
    check("log N / log s reproduces the page's dimensions (4 decimals; the page truncates Vicsek's 1.46497 to 1.4649)", ok,
          ", ".join(f"{k} log {N}/log {s} = {similarity(N, s):.4f}" for k, (N, s, v) in page.items()))

    exact = {}
    for name, a, n in [("Cantor", cantor(9), 2), ("carpet", carpet(6, CARPET), 8), ("Vicsek", carpet(6, VICSEK), 5)]:
        counts = [box_count(a, 3 ** j) for j in range(0, 7 if a.ndim == 2 else 10)]
        L = len(counts) - 1
        exact[name] = counts == [n ** (L - j) for j in range(L + 1)]
    check("boxes aligned with the construction count exactly N^k (Cantor 2^k, carpet 8^k, Vicsek 5^k)", all(exact.values()),
          ", ".join(f"{k} {'exact' if v else 'off'}" for k, v in exact.items()))

    M = menger(4)
    mc = [box_count(M, 3 ** j) for j in range(5)]
    d_m, _ = fit_dimension(M, [3 ** j for j in range(5)])
    check("Menger sponge in 3D: boxes 20^k, fitted slope 2.7268 (page)", mc == [20 ** (4 - j) for j in range(5)] and abs(d_m - 2.7268) < 1e-4,
          f"counts {mc}, slope {d_m:.4f}")

    t = np.linspace(0, 2 * math.pi, 20000)
    circ = np.stack([0.5 + 0.45 * np.cos(t), 0.5 + 0.45 * np.sin(t)], 1)
    ring = rasterise_polyline(circ, 1024)
    yy, xx = np.mgrid[0:1024, 0:1024]
    disc = (xx - 512) ** 2 + (yy - 512) ** 2 < 460 ** 2
    sz = [2, 4, 8, 16]
    d_ring, _ = fit_dimension(ring, sz)
    d_disc, _ = fit_dimension(disc, sz)
    check("sanity check from the page: a smooth curve counts as 1, a filled region as 2", abs(d_ring - 1) < 0.05 and abs(d_disc - 2) < 0.05,
          f"circle {d_ring:.3f}, disc {d_disc:.3f}")

    kc = rasterise_polyline(koch_curve(8), 6561)
    d_k, N_k = fit_dimension(kc, [3 ** j for j in range(1, 5)])
    check("rasterised Koch curve measures about 1.2619 when boxes are larger than its pixels", abs(d_k - 1.2619) < 0.05,
          f"fitted {d_k:.4f} over boxes 3 .. 81 px on a 6561 px drawing; with boxes up to 243 it rises to 1.29 (our measurement)")

    d_fine, _ = fit_dimension(kc, [1, 2, 3])
    check("fitting at the pixel scale drags the slope toward 1 (the drawing is only a curve of pixels)", d_fine < d_k - 0.1,
          f"boxes 1 .. 3 px: {d_fine:.3f} vs {d_k:.3f} at mid scales (our measurement)")

    cp = carpet(6, CARPET)
    d_mis, _ = fit_dimension(cp, [2, 4, 8, 16, 32, 64])
    check("misaligned boxes (powers of 2 on a base-3 carpet) still estimate 1.8928 roughly", abs(d_mis - 1.8928) < 0.06,
          f"fitted {d_mis:.4f} (our measurement)")

    T = pascal_mod2(256)
    lucas = np.array([[(k <= n) and ((k & ~n) == 0) for k in range(256)] for n in range(256)])
    counts = [int(T[:2 ** m].sum()) for m in range(1, 9)]
    check("Pascal's triangle mod 2 is the Sierpinski triangle (page): odd entries in 2^m rows = 3^m",
          np.array_equal(T, lucas) and counts == [3 ** m for m in range(1, 9)],
          f"matches C(n, k) odd iff k & ~n = 0 (Lucas, our check); counts {counts[:5]} ...")

    lens = [np.linalg.norm(np.diff(koch_curve(n), axis=0), axis=1).sum() for n in range(6)]
    ratios = [b / a for a, b in zip(lens, lens[1:])]
    tri = math.sqrt(3) / 4
    areas = [shoelace(koch_snowflake(n)) / tri for n in range(10)]
    check("Koch: each step multiplies length by 4/3 while the snowflake's area stays below 8/5 of the triangle",
          all(abs(r - 4 / 3) < 1e-12 for r in ratios) and abs(areas[-1] - 1.6) < 1e-3 and all(a < 1.6 for a in areas) and all(np.diff(areas) > 0),
          f"area ratios {areas[0]:.3f} -> {areas[-1]:.5f} (8/5 is our derivation; the snowflake page was not opened)")

    msp = minkowski_sausage(5)
    sizes = [16, 64, 256]                     # 4 to 64 times the 4 px finest segment
    loose = fit_dimension(rasterise_polyline(msp, 4096), sizes)[0]
    aligned = fit_dimension(rasterise_polyline(msp, 4096, origin=(0, -0.5), span=1.0), sizes)[0]
    finest = fit_dimension(rasterise_polyline(msp, 4096, origin=(0, -0.5), span=1.0), [4, 16, 64])[0]
    check("Minkowski sausage (quadratic Koch type 2) measures 1.5 (page) once boxes line up with its grid and skip the finest level",
          abs(aligned - 1.5) < 0.02 and abs(loose - 1.5) > abs(aligned - 1.5) and finest < aligned - 0.03,
          f"aligned origin {aligned:.4f}, bounding-box origin {loose:.4f}, aligned but starting at the 4 px segments {finest:.4f} (our measurement)")

    a = render(f"{tmp}/fd_a.png")
    b = render(f"{tmp}/fd_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="fractal_dimension.png")
    ap.add_argument("--koch", type=int, default=5)
    ap.add_argument("--single", help="write one Koch snowflake here")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        im = Image.new("RGB", (900, 900), BG)
        P = koch_snowflake(a.koch)
        Q = (P - P.mean(0)) * 700 * np.array([1, -1]) + 450
        ImageDraw.Draw(im).line([tuple(p) for p in Q], fill=(120, 200, 210), width=2)
        im.save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
