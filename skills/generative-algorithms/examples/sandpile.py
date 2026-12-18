#!/usr/bin/env python3
"""Abelian sandpiles: chip-firing on a grid, the fractal pile and the identity picture.

Every cell of a grid holds grains. A cell with 4 or more grains topples: it loses 4 and each of its four
neighbours gains 1. Grains pushed off the edge fall into a sink and are gone. Keep toppling until every
cell holds 0..3 (a stable configuration). Two famous pictures come out of this one rule:

  - drop N grains on one cell and stabilise: a pile with fourfold symmetry and nested, fractal-looking
    patches (colour each of the four heights differently);
  - the identity of the sandpile group of an n x m grid: a stable configuration e with e (+) c = c for
    every recurrent c, where (+) means "add cell by cell, then stabilise".

Facts this file uses and checks (Meester, Redig and Znamenski, "The Abelian sandpile; a mathematical
introduction", arXiv cond-mat/0301481; the Sage sandpile tutorial on math.ucdavis.edu):

  - abelian property: the final configuration and the number of times each cell topples (the odometer)
    do not depend on the order of topplings. So we may topple every unstable cell floor(h/4) times at
    once with numpy, which is legal because the cell holds at least 4 floor(h/4) grains.
  - final = start - Laplacian @ odometer, cell by cell, with the sink cells left out of the Laplacian.
  - recurrent configurations (the ones a randomly driven pile keeps returning to) form a group of order
    det(reduced Laplacian), which by the matrix-tree theorem is the number of spanning trees.
  - Dhar's burning test: add to each cell the number of its edges that go to the sink (2 at corners,
    1 on sides, 0 inside) and stabilise. The configuration is recurrent exactly when it comes back
    unchanged; then every cell toppled exactly once.
  - identity: x = stab(6 everywhere) is recurrent; 6 - x is at least 3 everywhere (so its stabilisation
    is recurrent) and differs from 0 by Laplacian @ odometer (so it is the group's zero). Our reading of
    the group facts above; the tutorial only says Sage's S.identity() computes it.

  python3 sandpile.py --out sandpile.png
  python3 sandpile.py --selftest            # 11 checks

Written from those two sources; no code copied.
"""
import argparse
import itertools
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
PALETTE = np.array([(20, 24, 44), (40, 110, 160), (230, 180, 70), (220, 70, 90)], np.uint8)


def stabilize(h):
    """Topple until stable. Returns (final heights, odometer, rounds). Edges drain into the sink."""
    h = np.asarray(h, np.int64).copy()
    od = np.zeros_like(h)
    rounds = 0
    while True:
        t = h >> 2
        if not t.any():
            return h, od, rounds
        rounds += 1
        h -= 4 * t
        od += t
        h[1:] += t[:-1]
        h[:-1] += t[1:]
        h[:, 1:] += t[:, :-1]
        h[:, :-1] += t[:, 1:]


def stabilize_serial(h, rng):
    """One toppling at a time, cells picked in a random order (slow; for checking the abelian property)."""
    h = np.asarray(h, np.int64).copy()
    od = np.zeros_like(h)
    n, m = h.shape
    while True:
        cells = np.argwhere(h >= 4)
        if len(cells) == 0:
            return h, od
        i, j = cells[rng.integers(len(cells))]
        h[i, j] -= 4
        od[i, j] += 1
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < n and 0 <= b < m:
                h[a, b] += 1


def laplacian_apply(od):
    """Reduced Laplacian of the grid applied to an odometer: 4*od minus the sum of neighbours."""
    out = 4 * od
    out[1:] -= od[:-1]
    out[:-1] -= od[1:]
    out[:, 1:] -= od[:, :-1]
    out[:, :-1] -= od[:, 1:]
    return out


def reduced_laplacian(n, m):
    idx = np.arange(n * m).reshape(n, m)
    L = 4 * np.eye(n * m)
    for i in range(n):
        for j in range(m):
            for a, b in ((i + 1, j), (i, j + 1)):
                if a < n and b < m:
                    L[idx[i, j], idx[a, b]] = L[idx[a, b], idx[i, j]] = -1
    return L


def sink_edges(n, m):
    """How many of each cell's 4 edges leave the grid (the burning configuration)."""
    b = np.zeros((n, m), np.int64)
    b[0] += 1
    b[-1] += 1
    b[:, 0] += 1
    b[:, -1] += 1
    return b


def is_recurrent(c):
    f, od, _ = stabilize(c + sink_edges(*c.shape))
    return bool(np.array_equal(f, c)), od


def add(a, b):
    return stabilize(a + b)[0]


def identity(n, m):
    x = stabilize(np.full((n, m), 6))[0]
    return stabilize(6 - x)[0]


def pile(N, pad=6):
    """N grains on the centre cell of a grid big enough that nothing reaches the sink."""
    r = int(np.sqrt(N / (2.0 * np.pi))) + pad   # mean height is about 2.1, so radius ~ sqrt(N / (2.1 pi))
    n = 2 * r + 1
    h = np.zeros((n, n), np.int64)
    h[r, r] = N
    f, od, rounds = stabilize(h)
    assert f[0].sum() == f[-1].sum() == f[:, 0].sum() == f[:, -1].sum() == 0, "grid too small"
    return f, od


def outline(f):
    """Cells inside the pile: everything except the empty cells connected to the grid edge."""
    out = np.zeros(f.shape, bool)
    out[0] = out[-1] = True
    out[:, 0] = out[:, -1] = True
    out &= f == 0
    while True:
        g = out.copy()
        g[1:] |= out[:-1]
        g[:-1] |= out[1:]
        g[:, 1:] |= out[:, :-1]
        g[:, :-1] |= out[:, 1:]
        g &= f == 0
        if np.array_equal(g, out):
            return ~out
        out = g


def colour(h, scale):
    img = PALETTE[np.clip(h, 0, 3)]
    return Image.fromarray(img).resize((h.shape[1] * scale, h.shape[0] * scale), Image.NEAREST)


def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    S = 300
    # panel 1: 2^16 grains on one cell
    f, od = pile(2 ** 16)
    p1 = colour(f, 2).resize((S, S), Image.NEAREST)
    # panel 2: identity of a 100 x 100 grid
    p2 = colour(identity(100, 100), 3)
    p2 = p2.resize((S, S), Image.NEAREST)
    # panel 3: a random recurrent configuration, then 3000 grains dropped on random cells (one avalanche each)
    rng = np.random.default_rng(seed)
    c = stabilize(3 + rng.integers(0, 4, (75, 75)))[0]
    for _ in range(3000):
        i, j = rng.integers(0, 75, 2)
        c[i, j] += 1
        c = stabilize(c)[0]
    # shade by how often each cell toppled in one more large avalanche started from the middle
    c[37, 37] += 4
    _, od3, _ = stabilize(c)
    p3 = np.asarray(colour(c, 4).resize((S, S), Image.NEAREST)).copy()
    mask = np.kron(od3 > 0, np.ones((4, 4), bool))[:S, :S]
    p3[mask] = (0.55 * p3[mask] + 0.45 * 255).astype(np.uint8)
    for k, p in enumerate((p1, p2, Image.fromarray(p3))):
        im.paste(p, (20 + k * 330, 20))
    labels = ("65536 grains on one cell", "identity of the 100x100 grid", "driven pile + one avalanche")
    for k, s in enumerate(labels):
        d.text((20 + k * 330, 324), s, fill=(200, 200, 210))
    im.save(out)
    return im


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(1)

    # 1 abelian property: three random serial orders give the batch answer, odometer included
    h0 = rng.integers(0, 9, (12, 12))
    fb, ob, rounds = stabilize(h0)
    same = all(np.array_equal(fb, f) and np.array_equal(ob, o)
               for f, o in (stabilize_serial(h0, np.random.default_rng(s)) for s in range(3)))
    check("order of topplings does not matter", same,
          f"3 random serial orders = batch result; {int(ob.sum())} topplings, batch took {rounds} rounds")

    # 2 grain count and odometer equation
    lost = int(h0.sum() - fb.sum())
    edge_lost = int((ob * sink_edges(12, 12)).sum())
    eq = np.array_equal(fb, h0 - laplacian_apply(ob))
    check("final = start - L @ odometer; lost grains = edge topplings", eq and lost == edge_lost and fb.max() <= 3,
          f"{lost} grains fell into the sink")

    # 3 recurrent count on 2x2 and 2x3 grids = det of reduced Laplacian
    out = []
    for n, m in ((2, 2), (2, 3)):
        cnt = sum(is_recurrent(np.array(v).reshape(n, m))[0] for v in itertools.product(range(4), repeat=n * m))
        out.append((cnt, round(np.linalg.det(reduced_laplacian(n, m)))))
    check("recurrent configurations counted = det(reduced Laplacian)", all(a == b for a, b in out),
          f"2x2: {out[0][0]} of 256 = det {out[0][1]}; 2x3: {out[1][0]} of 4096 = det {out[1][1]}")

    # 4 burning test agrees with the definition stab(c_max + a)
    reach = {tuple(add(np.full((2, 2), 3), np.array(v).reshape(2, 2)).ravel())
             for v in itertools.product(range(4), repeat=4)}
    burn = {v for v in itertools.product(range(4), repeat=4) if is_recurrent(np.array(v).reshape(2, 2))[0]}
    _, odb = is_recurrent(np.full((5, 7), 3))
    check("burning test = 'reachable from the full pile'; every cell fires once", reach == burn and (odb == 1).all(),
          f"both give {len(burn)} configurations; 0 is not recurrent: {not is_recurrent(np.zeros((2, 2), int))[0]}")

    # 5 identity: e (+) e = e, e (+) c = c for random recurrent c, and e is not all zeros
    e = identity(20, 30)
    ok = np.array_equal(add(e, e), e) and is_recurrent(e)[0]
    for s in range(5):
        c = add(np.full((20, 30), 3), np.random.default_rng(s).integers(0, 4, (20, 30)))
        ok &= np.array_equal(add(e, c), c)
    check("identity of the 20x30 grid acts as zero", ok,
          f"mean height {e.mean():.2f}; zeros {int((e == 0).sum())} of 600")

    # 6 inverse: Z = 6 - stab(6) is >= 3 everywhere and is zero in the group, so -c = stab(e + Z - c)
    Z = 6 - stabilize(np.full((20, 30), 6))[0]
    ok, inv_ok = True, True
    for s_ in range(5):
        c = add(np.full((20, 30), 3), np.random.default_rng(10 + s_).integers(0, 4, (20, 30)))
        inv = add(e, Z - c)
        inv_ok &= np.array_equal(add(c, inv), e) and is_recurrent(inv)[0]
    sign, logdet = np.linalg.slogdet(reduced_laplacian(20, 30))
    check("every recurrent element has an inverse", inv_ok and Z.min() >= 3,
          f"5 of 5 checked; the group of the 20x30 grid has about 10^{logdet / np.log(10):.0f} elements")

    # 7 the single pile is stable, D4-symmetric, and grows like sqrt(N)
    diam, sym = [], True
    for p in range(10, 16, 2):
        f, _ = pile(2 ** p)
        sym &= all(np.array_equal(f, g) for g in (f[::-1], f[:, ::-1], f.T))
        rows = np.nonzero(f.any(1))[0]
        diam.append(rows[-1] - rows[0] + 1)
    slope = np.polyfit(np.log([2 ** p for p in range(10, 16, 2)]), np.log(diam), 1)[0]
    check("one-cell pile: fourfold mirror symmetric, diameter ~ N^0.5", sym and 0.45 < slope < 0.55,
          f"diameters {diam} for N = 2^10, 2^12, 2^14; fitted exponent {slope:.3f}")

    # 8 nothing reaches the sink, so all N grains stay; count the cells inside the pile's outline
    f, od = pile(2 ** 14)
    inside = outline(f)
    per = 2 ** 14 / inside.sum()
    check("no grain lost from the big pile; about 2.2 grains per cell inside its outline",
          f.sum() == 2 ** 14 and 2.0 < per < 2.35,
          f"{int(f.sum())} grains in {int(inside.sum())} cells ({per:.3f} each, {int((f[inside] == 0).sum())} empty "
          f"cells inside); centre toppled {int(od.max())} times")

    # 9 driven pile: a long random drive ends recurrent, with mean height near 2.125 (17/8 on the infinite lattice)
    n = 48
    c = np.zeros((n, n), np.int64)
    sizes = []
    for _ in range(12000):
        i, j = rng.integers(0, n, 2)
        c[i, j] += 1
        c, od, _ = stabilize(c)
        sizes.append(int(od.sum()))
    sizes = np.array(sizes[6000:])
    big = (sizes >= 100).mean()
    check("random drive reaches the recurrent class; heavy-tailed avalanches", is_recurrent(c)[0] and
          2.0 < c.mean() < 2.25 and sizes.max() > 1000 and (sizes == 0).mean() > 0.3,
          f"mean height {c.mean():.3f}; {100 * (sizes == 0).mean():.0f}% of grains topple nothing, "
          f"{100 * big:.1f}% topple 100+ times, largest {sizes.max()}")

    # 10 adding 4 grains everywhere then removing is a group identity move: c + L(1) = c + sink_edges
    c = add(np.full((9, 9), 3), rng.integers(0, 4, (9, 9)))
    check("adding L @ 1 (= the burning vector) leaves a recurrent c alone", np.array_equal(add(c, laplacian_apply(np.ones((9, 9), np.int64))), c),
          "L @ ones equals sink_edges: " + str(np.array_equal(laplacian_apply(np.ones((9, 9), np.int64)), sink_edges(9, 9))))

    # 11 render
    a = render(f"{tmp}/sp_a.png")
    b = render(f"{tmp}/sp_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="sandpile.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
