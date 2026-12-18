#!/usr/bin/env python3
"""Space-filling curves: Hilbert, Moore, Peano, Z-order (Morton) and the Gosper flowsnake.

A space-filling curve visits every cell of a grid once with unit steps, so it turns a 2D grid into a
1D list that keeps neighbours close. Creative uses: plotter paths that cover an area without lifting
the pen, pixel orders for dithering and glitch sorting, animation sweeps, and tile orders for
spatial indexing.

How this file builds them (no string rewriting for the square curves):
  - Hilbert order n+1 = four copies of order n: lower-left transposed, upper-left and upper-right
    shifted, lower-right turned the other way, so the copies join with one unit step each.
  - Peano order n+1 = nine copies of order n in a serpentine of 3x3 blocks, mirrored so each block
    starts next to where the last one ended.
  - Z-order: interleave the bits of x and y (Morton code). Cheap and parallel, but it jumps.
  - Moore and Gosper use the published L-systems (Moore: axiom LFL+F+LFL, L -> -RF+LFL+FR-,
    R -> +LF-RFR-FL+, 90 degrees; Gosper: axiom A, A -> A-B--B+A++AA+B-, B -> +A-BB--B-A++A+B,
    60 degrees, A and B both draw).

Facts this file checks (Wikipedia 'Hilbert curve', 'Moore curve', 'Z-order curve', 'Gosper curve';
marked lines are our measurement):
  - Hilbert, Peano and Moore visit every cell of their grid exactly once with unit steps.
  - the Moore curve is the closed (loop) version of the Hilbert curve: its ends are one step apart.
  - Z-order is bit interleaving; it visits every cell but jumps (our measurement of the jumps).
  - Hilbert order keeps points closer together than Z-order (Wikipedia: 'better order-preserving
    behaviour'; the window sizes below are our measurement).
  - aligned 2^k x 2^k blocks are contiguous runs of the Hilbert order, so 1-D error diffusion along
    the curve keeps every block's grey level within one pixel (our measurement; the idea behind
    Riemersma dithering, which Wikipedia lists as an application).
  - Gosper: 7^n steps on the hexagonal lattice, no edge or point visited twice, and seven copies
    scale by sqrt(7), so the end point is sqrt(7)^n away; each order turns by atan(sqrt(3)/5) =
    19.11 degrees (our measurement).

  python3 space_filling_curves.py --out sfc.png
  python3 space_filling_curves.py --selftest      # 11 checks

Written from those four Wikipedia articles and an L-system course page; no code copied.
"""
import argparse
import colorsys
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- square-grid curves (numpy)
def hilbert(n):
    """Order-n Hilbert curve as an (4^n, 2) int array on a 2^n grid, from (0,0) to (2^n-1, 0)."""
    P = np.zeros((1, 2), np.int64)
    for k in range(n):
        s = 1 << k
        x, y = P[:, 0], P[:, 1]
        P = np.concatenate([
            np.stack([y, x], 1),                       # lower-left: transpose, ends at (0, s-1)
            np.stack([x, y + s], 1),                   # upper-left
            np.stack([x + s, y + s], 1),               # upper-right
            np.stack([2 * s - 1 - y, s - 1 - x], 1),   # lower-right: anti-transpose, ends at (2s-1, 0)
        ])
    return P


def peano(n):
    """Order-n Peano curve on a 3^n grid, from (0,0) to (3^n-1, 3^n-1)."""
    P = np.zeros((1, 2), np.int64)
    for k in range(n):
        s = 3 ** k
        parts = []
        for i in range(3):
            for jj in range(3):
                j = jj if i % 2 == 0 else 2 - jj     # serpentine: up, down, up
                x = s - 1 - P[:, 0] if j % 2 else P[:, 0]
                y = s - 1 - P[:, 1] if i % 2 else P[:, 1]
                parts.append(np.stack([x + i * s, y + j * s], 1))
        P = np.concatenate(parts)
    return P


def zorder(n):
    """Z-order (Morton) visit order on a 2^n grid: x takes the even bits of d, y the odd bits."""
    d = np.arange(4 ** n, dtype=np.int64)
    x = np.zeros_like(d)
    y = np.zeros_like(d)
    for b in range(n):
        x |= ((d >> (2 * b)) & 1) << b
        y |= ((d >> (2 * b + 1)) & 1) << b
    return np.stack([x, y], 1)


def index_grid(P, side):
    """Inverse map: grid[y, x] = position of (x, y) along the curve."""
    g = np.full((side, side), -1, np.int64)
    g[P[:, 1], P[:, 0]] = np.arange(len(P))
    return g


# ---------------------------------------------------------------- L-systems on lattices
def lsystem(axiom, rules, n):
    s = axiom
    for _ in range(n):
        s = "".join(rules.get(c, c) for c in s)
    return s


def turtle(s, angle_steps, draw="F"):
    """Unit steps on a lattice with 360/angle_steps degree turns. Returns float points and exact
    integer points (step counts folded onto a 2-vector basis)."""
    d = 0
    cnt = [0] * angle_steps
    pts, keys = [(0.0, 0.0)], [(0, 0)]
    unit = [(math.cos(2 * math.pi * k / angle_steps), math.sin(2 * math.pi * k / angle_steps)) for k in range(angle_steps)]
    for c in s:
        if c in draw:
            cnt[d] += 1
            pts.append((pts[-1][0] + unit[d][0], pts[-1][1] + unit[d][1]))
            keys.append(lattice_key(cnt))
        elif c == "+":
            d = (d + 1) % angle_steps
        elif c == "-":
            d = (d - 1) % angle_steps
    return np.array(pts), keys


def lattice_key(c):
    if len(c) == 4:     # square lattice
        return (c[0] - c[2], c[1] - c[3])
    # hexagonal lattice, basis e0 (0 deg), e1 (60 deg): e2 = e1-e0, e3 = -e0, e4 = -e1, e5 = e0-e1
    return (c[0] - c[2] - c[3] + c[5], c[1] + c[2] - c[4] - c[5])


def moore(k):
    return turtle(lsystem("LFL+F+LFL", {"L": "-RF+LFL+FR-", "R": "+LF-RFR-FL+"}, k), 4)


def gosper(n):
    return turtle(lsystem("A", {"A": "A-B--B+A++AA+B-", "B": "+A-BB--B-A++A+B"}, n), 6, draw="AB")


# ---------------------------------------------------------------- locality and dithering
def window_stats(P, w):
    """Mean bounding-box area / w over all sliding windows of w consecutive points."""
    from numpy.lib.stride_tricks import sliding_window_view
    X = sliding_window_view(P[:, 0], w)
    Y = sliding_window_view(P[:, 1], w)
    area = (X.max(1) - X.min(1) + 1) * (Y.max(1) - Y.min(1) + 1)
    return float((area / w).mean())


def dither_along(img, P):
    """1-D error diffusion along the visit order P: each pixel rounds to 0/1 and passes its error on."""
    out = np.zeros_like(img)
    e = 0.0
    for x, y in P:
        v = img[y, x] + e
        o = 1.0 if v >= 0.5 else 0.0
        out[y, x] = o
        e = v - o
    return out


def test_image(side, seed=0):
    yy, xx = np.mgrid[0:side, 0:side] / (side - 1)
    r = np.hypot(xx - 0.5, yy - 0.5)
    v = 0.5 + 0.45 * np.cos(9 * r + 0.7 * seed) * (1 - r) + 0.1 * np.sin(6 * xx + seed)
    return np.clip(v, 0, 1)


# ---------------------------------------------------------------- render
def ramp(t, hue0):
    return tuple(int(255 * v) for v in colorsys.hsv_to_rgb((hue0 + 0.45 * t) % 1, 0.6, 0.95))


def draw_poly(d, Q, hue0, width=1, segs=96):
    n = len(Q)
    step = max(1, n // segs)
    for i in range(0, n - 1, step):
        d.line(Q[i:min(i + step, n - 1) + 1], fill=ramp(i / n, hue0), width=width)


def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    hue = (0.55 + 0.17 * seed) % 1
    S = 228
    # 1: Hilbert order 6
    P = hilbert(6)
    s = S / 63
    draw_poly(d, [(16 + x * s, 312 - y * s) for x, y in P], hue)
    # 2: Peano order 4 (81 x 81)
    P = peano(4)
    s = S / 80
    draw_poly(d, [(262 + x * s, 312 - y * s) for x, y in P], hue + 0.2)
    # 3: Gosper order 4
    pts, _ = gosper(4)
    lo, hi = pts.min(0), pts.max(0)
    s = S / (hi - lo).max()
    off = (S - (hi - lo) * s) / 2
    draw_poly(d, [(508 + off[0] + (x - lo[0]) * s, 312 - off[1] - (y - lo[1]) * s) for x, y in pts], hue + 0.4)
    # 4: Hilbert-order dither of a 128 x 128 test image, shown at 2x
    img = test_image(128, seed)
    dith = dither_along(img, hilbert(7))
    tile = Image.fromarray((dith[::-1] * 230 + 14).astype(np.uint8)).resize((256, 256), Image.NEAREST)
    im.paste(tile.convert("RGB").crop((0, 0, S, S)), (756, 312 - S))
    lab = (200, 200, 210)
    d.text((16, 324), "Hilbert, order 6", fill=lab)
    d.text((262, 324), "Peano, order 4", fill=lab)
    d.text((508, 324), "Gosper flowsnake, order 4", fill=lab)
    d.text((756, 324), "error diffusion along Hilbert", fill=lab)
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    def unit_steps(P):
        return bool((np.abs(np.diff(P, axis=0)).sum(1) == 1).all())

    # 1 Hilbert: bijection with unit steps, orders 1..8
    ok = True
    for n in range(1, 9):
        P = hilbert(n)
        side = 1 << n
        g = index_grid(P, side)
        ok &= len(P) == side * side and (g >= 0).all() and unit_steps(P)
        ok &= tuple(P[0]) == (0, 0) and tuple(P[-1]) == (side - 1, 0)
    check("Hilbert visits every cell of 2^n x 2^n once with unit steps", ok, "orders 1..8, 65536 cells at n = 8")

    # 2 Peano
    ok = True
    for n in range(1, 6):
        P = peano(n)
        side = 3 ** n
        ok &= len(P) == side * side and (index_grid(P, side) >= 0).all() and unit_steps(P)
        ok &= tuple(P[-1]) == (side - 1, side - 1)
    check("Peano visits every cell of 3^n x 3^n once, corner to corner", ok, "orders 1..5, 59049 cells at n = 5")

    # 3 Moore: closed loop over the same grid
    ok, info = True, []
    for k in range(1, 7):
        _, keys = moore(k)
        A = np.array(keys)
        side = A[:, 0].max() - A[:, 0].min() + 1
        ok &= len(set(keys)) == len(keys) == side * side and unit_steps(A)
        ok &= int(np.abs(A[-1] - A[0]).sum()) == 1
        info.append(int(side))
    check("Moore visits every cell once and its ends are one step apart (a loop)", ok, f"sides {info}")

    # 4 Z-order is bit interleaving and a bijection, but it jumps
    n = 7
    Z = zorder(n)
    g = index_grid(Z, 1 << n)
    jump = np.hypot(*np.diff(Z, axis=0).T)
    probe = all(g[y, x] == int("".join(f"{(y >> b) & 1}{(x >> b) & 1}" for b in reversed(range(n))), 2)
                for x, y in [(5, 9), (127, 0), (64, 63), (101, 37)])
    check("Z-order = interleaved bits; every cell once; jumps (our measurement)",
          (g >= 0).all() and probe and jump.max() > 60,
          f"mean step {jump.mean():.3f}, longest jump {jump.max():.1f}, {int((jump > 1).sum())} of {len(jump)} steps > 1")

    # 5 locality: Hilbert windows are more compact than Z-order windows
    H7 = hilbert(7)
    rows = [(w, window_stats(H7, w), window_stats(Z, w)) for w in (16, 64, 256)]
    check("Hilbert windows are tighter than Z-order windows (our measurement)",
          all(h < z for _, h, z in rows),
          "; ".join(f"w={w}: bbox/w {h:.2f} vs {z:.2f}" for w, h, z in rows))

    # 6 aligned blocks are contiguous index runs in Hilbert and Z-order (quadtree orders), not in row-major
    gH = index_grid(H7, 128)

    def runs(gg):
        return all(gg[y:y + 8, x:x + 8].max() - gg[y:y + 8, x:x + 8].min() == 63 for y in range(0, 128, 8) for x in range(0, 128, 8))
    gR = np.arange(128 * 128).reshape(128, 128)
    check("every aligned 8x8 block is one run of 64 indices in Hilbert and Z-order, not row-major",
          runs(gH) and runs(g) and not runs(gR), "256 blocks on 128 x 128")

    # 7 dithering along the curve keeps block grey levels within 1 pixel
    img = test_image(128)
    dH = dither_along(img, H7)
    rm = np.stack(np.meshgrid(np.arange(128), np.arange(128)), -1).reshape(-1, 2)   # row-major order
    dR = dither_along(img, rm)

    def worst(dd):
        return max(abs(dd[y:y + 8, x:x + 8].sum() - img[y:y + 8, x:x + 8].sum()) for y in range(0, 128, 8) for x in range(0, 128, 8))
    wH, wR = worst(dH), worst(dR)
    check("Hilbert-order error diffusion: every 8x8 block within 1 grey pixel (our measurement)",
          wH < 1.0 and wR > wH and abs(dH.sum() - img.sum()) < 1,
          f"worst block error {wH:.3f} px (row-major order: {wR:.3f})")

    # 8 Gosper: 7^n steps, no repeated edge or point
    ok = True
    for n in range(1, 6):
        _, keys = gosper(n)
        edges = {frozenset(e) for e in zip(keys, keys[1:])}
        ok &= len(keys) - 1 == 7 ** n and len(edges) == 7 ** n and len(set(keys)) == len(keys)
    check("Gosper: 7^n steps on the hex lattice, no edge or point visited twice", ok, "orders 1..5, 16807 steps at n = 5")

    # 9 Gosper scale and turn per order
    ends = [gosper(n)[0][-1] for n in range(1, 6)]
    dist = [float(np.hypot(*e)) for e in ends]
    ang = [math.degrees(math.atan2(e[1], e[0])) for e in ends]
    dang = [(b - a) % 360 for a, b in zip(ang, ang[1:])]
    target = math.degrees(math.atan(math.sqrt(3) / 5))
    ok = all(abs(dd - 7 ** ((k + 1) / 2)) < 1e-6 for k, dd in enumerate(dist)) and all(abs(min(t, 360 - t) - target) < 1e-6 for t in dang)
    check("Gosper end point at sqrt(7)^n, turning atan(sqrt(3)/5) per order", ok,
          f"distances {[round(v, 3) for v in dist]}, turn {min(dang[0], 360 - dang[0]):.3f} deg")

    # 10 Hilbert and Moore agree on locality: Moore order k is four Hilbert pieces
    _, mk = moore(5)
    M = np.array(mk)
    M -= M.min(0)
    check("Moore order 5 is as compact as Hilbert order 6 (our measurement)",
          abs(window_stats(M, 64) - window_stats(hilbert(6), 64)) < 0.15,
          f"bbox/w at w=64: Moore {window_stats(M, 64):.3f}, Hilbert {window_stats(hilbert(6), 64):.3f}")

    # 11 render
    A_ = np.asarray(render(f"{tmp}/sfc_a.png"), float)
    B_ = np.asarray(render(f"{tmp}/sfc_b.png"), float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="space_filling_curves.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
