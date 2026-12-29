"""Pinwheel tiling (Conway's subdivision, Radin's tiling): a right triangle
with legs in ratio 2:1 splits into five copies of itself scaled by 1/sqrt(5),
and repeating the split gives tiles in ever more orientations.

A tile is (R, L, S): R the right-angle corner, R->L the long leg, R->S the
short leg. Split (in the tile's frame, with R at the origin, L at (2, 0) and
S at (0, 1)): the children have right angles at (1/5, 2/5), (2/5, 4/5),
(1/5, 2/5), (6/5, 2/5) and (6/5, 2/5), and four of them meet at the long
leg's midpoint (1, 0). The layout came from an exact search of all placements
on a 1/5 grid: only two five-tile splits exist, and only this one has four
tiles at that midpoint (the other is the altitude-plus-midpoints split).

Checks:
 1. exact rational arithmetic: all five children are right triangles with
    legs in ratio 2:1, each with 1/5 of the parent's area
 2. four children meet at the midpoint of the parent's long leg, and every
    child is turned against the parent by arctan(1/2) or its complement (an
    angle that is not a rational multiple of pi), measured exactly
 3. after 4 generations (625 tiles) random points in the parent fall in
    exactly one tile, so the tiles cover it without overlap
 4. orientations: the number of distinct tile directions keeps growing with
    each generation, and by generation 8 every 30-degree sector holds tiles
    (unevenly: the page's uniform spread is a limit, and it comes slowly)
 5. render is not blank and runs in reasonable time
"""
import argparse, sys, time
from fractions import Fraction as Fr
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

NCHECK = 5
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def mul(p, t):
    return (p[0] * t, p[1] * t)


def mid(p, q):
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)


def frame(tile, al, be):
    """Point R + al (L - R) + be (S - R) in the tile's own frame."""
    R, L, S = tile
    return add(R, add(mul(sub(L, R), al), mul(sub(S, R), be)))


def split(tile, exact=True):
    """Conway's pinwheel split into five children, in the tile's frame."""
    f = (lambda n, d: Fr(n, d)) if exact else (lambda n, d: n / d)
    R, L, S = tile
    A = frame(tile, f(1, 10), f(2, 5))
    M = frame(tile, f(1, 2), f(0, 1))
    B = frame(tile, f(1, 5), f(4, 5))
    C = frame(tile, f(3, 5), f(2, 5))
    return [(A, M, R), (B, R, S), (A, M, B), (C, B, M), (C, L, M)]


def d2(p, q):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def dot(u, v):
    return u[0] * v[0] + u[1] * v[1]


def cross(u, v):
    return u[0] * v[1] - u[1] * v[0]


def area(t):
    R, L, S = t
    return abs(cross(sub(L, R), sub(S, R))) / 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="pinwheel_tiling.png")
    args = ap.parse_args()
    t0 = time.time()

    root = ((Fr(2), Fr(0)), (Fr(0), Fr(0)), (Fr(2), Fr(1)))   # R, L, S
    gens = [[root]]
    for _ in range(4):
        gens.append([c for t in gens[-1] for c in split(t)])
    bad = 0
    for g in range(4):
        for t in gens[g]:
            kids = split(t)
            A = area(t)
            for k in kids:
                R, L, S = k
                right = dot(sub(L, R), sub(S, R)) == 0
                ratio = d2(R, L) == 4 * d2(R, S)
                if not (right and ratio and area(k) * 5 == A):
                    bad += 1
            if sum(area(k) for k in kids) != A:
                bad += 1
    check(1, "five exact copies", bad == 0,
          f"{sum(len(g) for g in gens[:4])} splits over 4 generations, {bad} children not a 2:1 right triangle of area 1/5")

    kids = split(root)
    m = mid(root[0], root[1])
    meet = sum(1 for k in kids if m in k)
    u = sub(root[1], root[0])
    tans = []
    for k in kids:
        v = sub(k[1], k[0])
        tans.append(abs(cross(u, v) / dot(u, v)) if dot(u, v) != 0 else None)
    turned = all(x in (Fr(1, 2), Fr(2)) for x in tans)
    check(2, "middle-side meeting point and turn", meet == 4 and turned,
          f"{meet} children have the midpoint of the long leg as a corner; tan of the angle between each child's "
          f"long leg and the parent's: {[str(x) for x in tans]} (all arctan(1/2) or its complement)")

    T4 = np.array([[[float(x) for x in p] for p in t] for t in gens[4]])
    rng = np.random.default_rng(3)
    u = rng.random((60000, 2))
    flip = u.sum(1) > 1
    u[flip] = 1 - u[flip]
    R0, L0, S0 = (np.array([float(x) for x in p]) for p in root)
    pts = R0 + u[:, :1] * (L0 - R0) + u[:, 1:] * (S0 - R0)
    count = np.zeros(len(pts), dtype=int)
    for tri in T4:
        a, b, c = tri
        v0, v1 = b - a, c - a
        w = pts - a
        den = v0[0] * v1[1] - v0[1] * v1[0]
        s = (w[:, 0] * v1[1] - w[:, 1] * v1[0]) / den
        t = (v0[0] * w[:, 1] - v0[1] * w[:, 0]) / den
        count += (s >= 0) & (t >= 0) & (s + t <= 1)
    once = float((count == 1).mean())
    check(3, "cover without overlap", once > 0.9999,
          f"{len(T4)} tiles, {len(pts)} random points in the parent: exactly one tile {once:.5f}, "
          f"none {float((count == 0).mean()):.5f}, two or more {float((count > 1).mean()):.5f}")

    # float generations for orientation counts
    tiles = [tuple(tuple(float(x) for x in p) for p in root)]
    counts = []
    for g in range(1, 9):
        tiles = [c for t in tiles for c in split(t, exact=False)]
        arr = np.array(tiles)
        v1 = arr[:, 1] - arr[:, 0]
        v2 = arr[:, 2] - arr[:, 0]
        ang = np.arctan2(v1[:, 1], v1[:, 0])
        refl = np.sign(v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0])
        key = set(zip(np.round(ang, 9).tolist(), refl.tolist()))
        counts.append(len(key))
    hist = np.histogram(np.mod(ang, 2 * np.pi), bins=12, range=(0, 2 * np.pi))[0]
    grows = all(b > a for a, b in zip(counts, counts[1:]))
    check(4, "ever more orientations", grows and hist.min() > 0,
          f"distinct (direction, handedness) per generation 1..8: {counts}; generation 8 has {len(tiles)} tiles, "
          f"direction counts in 12 sectors {hist.tolist()}")

    fig, axs = plt.subplots(1, 2, figsize=(15, 7.2), facecolor="#101318")
    def gen(n):
        ts = [tuple(tuple(float(x) for x in p) for p in root)]
        for _ in range(n):
            ts = [c for t in ts for c in split(t, exact=False)]
        P = np.array(ts)
        v = P[:, 1] - P[:, 0]
        return P, np.mod(np.arctan2(v[:, 1], v[:, 0]), 2 * np.pi)

    for ax, n, lw in ((axs[0], 3, 0.8), (axs[1], 5, 0.3)):
        P, an = gen(n)
        pc = PolyCollection(P, array=an, cmap="twilight", edgecolors="#101318", linewidths=lw)
        ax.add_collection(pc)
        ax.set_title(f"pinwheel subdivision, {n} generations ({len(P):,} tiles), colour = direction",
                     color="#dfe3ea", fontsize=12)
    for ax in axs:
        ax.set_xlim(-0.05, 2.05)
        ax.set_ylim(-0.05, 1.05)
        ax.set_aspect("equal")
        ax.axis("off")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
