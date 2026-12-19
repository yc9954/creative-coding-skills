#!/usr/bin/env python3
"""Frieze groups: the 7 ways a border pattern can repeat along a strip.

A frieze repeats along one direction. On top of that translation it may have a horizontal mirror (along the
strip), vertical mirrors (across it), glide reflections (mirror along the strip, then slide) and half-turns.
There are exactly 7 combinations (Wikipedia, "Frieze group"); Conway named them after footprints:

  IUC    orbifold  nickname        horizontal mirror  vertical mirrors  glide  half-turn
  p1     oo oo     hop             no                 no                no     no
  p11g   oo x      step            no                 no                yes    no
  p1m1   *oo oo    sidle           no                 yes               no     no
  p2     22oo      spinning hop    no                 no                no     yes
  p2mg   2*oo      spinning sidle  no                 yes               yes    yes
  p11m   oo*       jump            yes                no                yes    no
  p2mm   *22oo     spinning jump   yes                yes               yes    yes

(oo stands for the infinity sign.) Same recipe as wallpaper.py: write each operation as (x, y) -> A (x, y) + t
with t a fraction of the period along the strip, close the generators with t taken mod 1, then either place
a motif (here a footprint) at every image of one copy, or average any strip-periodic function over the
operations. The table's "glide" counts any reflection in the strip's axis followed by a slide, so a mirror
plus a whole-period step counts too.

  python3 frieze.py --out frieze.png
  python3 frieze.py --group p2mg --single sidle.png --width 1200
  python3 frieze.py --selftest                      # 9 checks

Written from Wikipedia's "Frieze group" page; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
I2 = np.eye(2, dtype=int)
MH = np.array([[1, 0], [0, -1]])   # mirror in the strip's axis (y -> -y)
MV = np.array([[-1, 0], [0, 1]])   # mirror across the strip (x -> -x)


def op(A, tx=0.0):
    return (np.array(A, int), float(tx))


GROUPS = {
    # name: (orbifold, nickname, generators)
    "p1": ("oo oo", "hop", [op(I2)]),
    "p11g": ("oo x", "step", [op(MH, 0.5)]),
    "p1m1": ("*oo oo", "sidle", [op(MV)]),
    "p2": ("22oo", "spinning hop", [op(-I2)]),
    "p2mg": ("2*oo", "spinning sidle", [op(MV), op(MH, 0.5)]),
    "p11m": ("oo*", "jump", [op(MH)]),
    "p2mm": ("*22oo", "spinning jump", [op(MH), op(MV)]),
}


def compose(g, h):
    """(g o h)(x) = A_g (A_h x + t_h) + t_g, translations along x only."""
    A = g[0] @ h[0]
    t = g[0][0, 0] * h[1] + g[1]
    return (A, t)


def closure(gens):
    els = [op(I2)]
    frontier = list(els)
    while frontier:
        new = []
        for a in frontier:
            for g in gens:
                c = compose(g, a)
                c = (c[0], round(c[1] % 1.0, 9) % 1.0)
                if not any(np.array_equal(c[0], e[0]) and abs(c[1] - e[1]) < 1e-9 for e in els):
                    els.append(c)
                    new.append(c)
        frontier = new
    return els


def group_ops(name):
    return closure(GROUPS[name][2])


# ---------------------------------------------------------------- symmetric strip functions
def random_strip(seed, kmax=4, bumps=5):
    rng = np.random.default_rng(seed)
    K = np.arange(1, kmax + 1)
    centres = rng.uniform(-0.4, 0.4, bumps)
    widths = rng.uniform(0.08, 0.2, bumps)
    coef = (rng.normal(size=(kmax, bumps)) + 1j * rng.normal(size=(kmax, bumps))) / K[:, None]
    return K, centres, widths, coef


def strip_f(x, y, w):
    K, c, s, coef = w
    phi = np.exp(-((y[..., None] - c) / s) ** 2)               # (..., bumps)
    wave = np.exp(2j * math.pi * x[..., None] * K)             # (..., kmax)
    return np.real(np.einsum("...k,kb,...b->...", wave, coef, phi))


def evaluate(name, x, y, w):
    out = np.zeros(np.broadcast(x, y).shape)
    ops = group_ops(name)
    for A, t in ops:
        xx = A[0, 0] * x + A[0, 1] * y + t
        yy = A[1, 0] * x + A[1, 1] * y
        out = out + strip_f(xx, yy, w)
    return out / len(ops)


# ---------------------------------------------------------------- motif (footprint)
def footprint():
    """An asymmetric footprint in strip units (period 1, strip y in [-0.5, 0.5]), placed off both axes."""
    sole = [(0.10 + 0.07 * math.cos(a) + 0.02 * math.sin(2 * a), 0.20 + 0.16 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    toes = []
    for k, (dx, dy, r) in enumerate([(0.15, 0.40, 0.025), (0.11, 0.42, 0.02), (0.075, 0.41, 0.017), (0.045, 0.385, 0.014)]):
        toes.append([(dx + r * math.cos(a), dy + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)])
    return [sole] + toes


def place(name, motif, periods):
    polys = []
    for A, t in group_ops(name):
        for n in range(-1, periods + 1):
            for poly in motif:
                P = np.array(poly)
                Q = P @ A.T.astype(float) + np.array([t + n, 0.0])
                polys.append(Q)
    return polys


def raster(polys, period_px, periods, height_px):
    """Exact point-in-polygon at pixel centres (even-odd), so mirrored pixels are mirrored exactly."""
    W = period_px * periods
    xs = (np.arange(W) + 0.5) / period_px
    ys = 0.5 - (np.arange(height_px) + 0.5) / height_px
    X, Y = np.meshgrid(xs, ys)
    inside = np.zeros(X.shape, bool)
    for P in polys:
        if P[:, 0].max() < -0.01 or P[:, 0].min() > periods + 0.01:
            continue
        x0, y0 = P[:, 0], P[:, 1]
        x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
        acc = np.zeros(X.shape, bool)
        for a, b, c, d in zip(x0, y0, x1, y1):
            cond = (b > Y) != (d > Y)
            xint = a + (Y - b) * (c - a) / np.where(d - b == 0, 1e-30, d - b)
            acc ^= cond & (X < xint)
        inside |= acc
    return inside


# ---------------------------------------------------------------- render
def frieze_image(name, width, height, seed=0, period_px=None):
    period_px = period_px or height
    periods = int(math.ceil(width / period_px))
    xs = (np.arange(periods * period_px) + 0.5) / period_px
    ys = 0.5 - (np.arange(height) + 0.5) / height
    X, Y = np.meshgrid(xs, ys)
    F = evaluate(name, X, Y, random_strip(seed))
    F = (F - F.mean()) / (F.std() + 1e-12)
    t = 0.5 + 0.5 * np.tanh(0.8 * F)
    base = np.stack([0.20 + 0.25 * t, 0.22 + 0.30 * t, 0.32 + 0.35 * t], -1)
    feet = raster(place(name, footprint(), periods), period_px, periods, height)
    img = np.where(feet[..., None], np.array([0.96, 0.78, 0.45]), base)
    return Image.fromarray((img[:, :width] * 255).astype(np.uint8))


def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 10), "The 7 frieze groups (IUC, Conway's name)", fill=(200, 200, 210))
    for i, name in enumerate(GROUPS):
        y = 32 + i * 43
        dr.text((20, y + 12), f"{name}", fill=(220, 220, 230))
        dr.text((62, y + 12), GROUPS[name][1], fill=(150, 150, 165))
        im.paste(frieze_image(name, 830, 38, seed + i, period_px=76), (150, y))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def same_op(g, h):
    return np.array_equal(g[0], h[0]) and abs(((g[1] - h[1]) + 0.5) % 1.0 - 0.5) < 1e-9


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 sizes
    sizes = {n: len(group_ops(n)) for n in GROUPS}
    expect = {"p1": 1, "p11g": 2, "p1m1": 2, "p2": 2, "p2mg": 4, "p11m": 2, "p2mm": 4}
    check("each group closes with the expected operations per period", sizes == expect,
          ", ".join(f"{n} {v}" for n, v in sizes.items()))

    # 2 table of symmetries
    table = {"p1": (0, 0, 0, 0), "p11g": (0, 0, 1, 0), "p1m1": (0, 1, 0, 0), "p2": (0, 0, 0, 1),
             "p2mg": (0, 1, 1, 1), "p11m": (1, 0, 1, 0), "p2mm": (1, 1, 1, 1)}
    bad = []
    for n in GROUPS:
        ops = group_ops(n)
        hm = any(np.array_equal(A, MH) and abs(t) < 1e-9 for A, t in ops)
        vm = any(np.array_equal(A, MV) for A, t in ops)  # x -> -x + t is a mirror at x = t / 2
        gl = any(np.array_equal(A, MH) for A, t in ops) and n not in ("p1", "p1m1", "p2")
        ht = any(np.array_equal(A, -I2) for A, t in ops)
        if (int(hm), int(vm), int(gl), int(ht)) != table[n]:
            bad.append(n)
    check("horizontal mirror, vertical mirrors, glide and half-turn as in Wikipedia's table", not bad,
          "all 7 rows match" if not bad else f"mismatched {bad}")

    # 3 invariance
    rng = np.random.default_rng(0)
    x = rng.uniform(-1, 2, 600)
    y = rng.uniform(-0.5, 0.5, 600)
    w = random_strip(3)
    worst = 0.0
    for n in GROUPS:
        a = evaluate(n, x, y, w)
        for A, t in group_ops(n) + [op(I2, 1.0)]:
            b = evaluate(n, A[0, 0] * x + A[0, 1] * y + t, A[1, 0] * x + A[1, 1] * y, w)
            worst = max(worst, float(np.abs(a - b).max()))
    check("each strip function is unchanged by its group and by one period", worst < 1e-10,
          f"largest change {worst:.1e} over 7 groups, 600 points")

    # 4 no extra symmetry
    cand = []
    for n in GROUPS:
        for g in group_ops(n):
            if not any(same_op(g, c) for c in cand):
                cand.append(g)
    mism = 0
    for n in GROUPS:
        own = group_ops(n)
        a = evaluate(n, x, y, w)
        for g in cand:
            b = evaluate(n, g[0][0, 0] * x + g[1], g[0][1, 1] * y, w)
            inv = float(np.abs(a - b).max()) < 1e-9
            if inv != any(same_op(g, h) for h in own):
                mism += 1
    check("no group's pattern has symmetry beyond its own", mism == 0,
          f"{len(cand)} candidate operations x 7 groups, {mism} mismatches")

    # 5 distinct
    sigs = {frozenset((tuple(A.ravel()), round(t, 6)) for A, t in group_ops(n)) for n in GROUPS}
    check("the 7 operation sets are all different", len(sigs) == 7, f"{len(sigs)} distinct sets")

    # 6 subgroups
    def contains(big, small):
        return all(any(same_op(g, h) for h in group_ops(big)) for g in group_ops(small))
    inc = {"p2mm": ["p1", "p11m", "p1m1", "p2"], "p2mg": ["p1", "p11g", "p1m1"]}
    ok = all(contains(b, s) for b, ss in inc.items() for s in ss) and not contains("p11m", "p11g")
    # spinning sidle's half-turns sit halfway between its vertical mirrors (x -> -x + t is a mirror at t / 2)
    mir = sorted(round(float(t / 2) % 0.5, 6) for A, t in group_ops("p2mg") if np.array_equal(A, MV))
    turn = sorted(round(float(t / 2) % 0.5, 6) for A, t in group_ops("p2mg") if np.array_equal(A, -I2))
    ok &= mir == [0.0] and turn == [0.25]
    check("spinning jump contains jump, sidle and spinning hop; spinning sidle contains step and sidle, its half-turns between mirrors",
          ok, f"mirrors at x = {mir} + k/2, half-turn centres at x = {turn} + k/2")

    # 7 footprints: the rendered strip is invariant pixel for pixel
    per, H = 64, 64
    rows = []
    ok = True
    for n in GROUPS:
        img = raster(place(n, footprint(), 4), per, 4, H)
        tests = {"period": np.array_equal(img, np.roll(img, per, 1))}
        for A, t in group_ops(n):
            sh = int(round(t * per))
            m = img
            if A[1, 1] == -1:
                m = m[::-1, :]
            if A[0, 0] == -1:
                m = np.roll(m[:, ::-1], 0, 1)
            m = np.roll(m, sh, 1)
            tests[f"{A.ravel().tolist()}+{t}"] = np.array_equal(m, img)
        ok &= all(tests.values())
        rows.append(f"{n} {sum(tests.values())}/{len(tests)}")
    check("footprint friezes are exactly symmetric pixel for pixel", ok, ", ".join(rows))

    # 8 footprint count per period equals the group size (Conway's footprints)
    counts = {n: len(place(n, footprint(), 1)) // (len(footprint()) * 3) for n in GROUPS}
    check("footprints per period = operations per period (hop 1, jump 2, spinning jump 4)", counts == expect,
          ", ".join(f"{GROUPS[n][1]} {c}" for n, c in counts.items()))

    # 9 render
    a = render(f"{tmp}/fr_a.png")
    b = render(f"{tmp}/fr_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="frieze.png")
    ap.add_argument("--group", default="p2mg", choices=list(GROUPS))
    ap.add_argument("--single", help="write one frieze here")
    ap.add_argument("--width", type=int, default=1200)
    ap.add_argument("--height", type=int, default=120)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        frieze_image(a.group, a.width, a.height, a.seed, period_px=2 * a.height).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
