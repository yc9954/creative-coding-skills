#!/usr/bin/env python3
"""Penrose rhombus tilings from de Bruijn's pentagrid, plus five-wave quasicrystal interference.

Pentagrid: take five unit vectors e_j at multiples of 72 degrees. Family j is the set of lines
z . e_j + gamma_j = k for every integer k. Each point z of the plane gets five integers
K_j(z) = ceil(z . e_j + gamma_j). Where a line of family r meets a line of family s, the four cells
around the crossing give four integer 5-vectors; sending K to sum K_j e_j turns them into the corners
of a rhombus. Doing this for every crossing tiles the plane with two rhombs:

    families 72 degrees apart  -> thick rhomb (72 / 108 degrees)
    families 144 degrees apart -> thin rhomb  (36 / 144 degrees)

Facts this file measures (sources below, plus our own measurement where marked):
  - thick / thin count -> golden ratio phi (Austin; Wikipedia), area ratio is exactly phi.
  - with sum(gamma) = 0 only seven vertex neighbourhoods appear, the number Wikipedia gives for P3;
    with sum(gamma) = 0.3 we count 11 to 13 (depends on the offsets), so the matching rules fail (our measurement).
  - the vertex 'index' sum_j K_j takes 4 values when sum(gamma) is 0, 5 otherwise (our measurement).
  - gamma_j all equal (0.2) gives a tiling with fivefold rotational symmetry about the origin.
  - cut and project: the same integer vectors sent through the 'other' plane (angles 4 pi j / 5) stay in a
    bounded window however far the tiling grows; that is why the pattern never repeats yet is ordered.
  - sum_j cos(2 pi f z . e_j) (five plane waves) is exactly 10-fold symmetric: the popular 'quasicrystal'
    animation is this sum with the phase moving.

  python3 penrose_pentagrid.py --out penrose.png
  python3 penrose_pentagrid.py --selftest      # 11 checks

Written from David Austin's AMS Feature Column 'Penrose Tilings Tied up in Ribbons' (2005), the Wikipedia
article on Penrose tilings and the preface of D'Andrea's 'A Guide to Penrose Tilings'; no code copied.
"""
import argparse
import itertools
import math
import sys
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
PHI = (1 + 5 ** 0.5) / 2
E = np.array([(math.cos(2 * math.pi * j / 5), math.sin(2 * math.pi * j / 5)) for j in range(5)])
E_PERP = np.array([(math.cos(4 * math.pi * j / 5), math.sin(4 * math.pi * j / 5)) for j in range(5)])


def pentagrid(gamma, R):
    """Rhombs dual to the pentagrid crossings within radius R. Each tile is (r, s, K) with K the integer
    5-vector of its base corner; corners are K, K+u_r, K+u_r+u_s, K+u_s mapped through E."""
    gamma = np.asarray(gamma, float)
    N = int(R) + 3
    tiles = []
    for r, s in itertools.combinations(range(5), 2):
        A = np.array([E[r], E[s]])
        Ainv = np.linalg.inv(A)
        kr, ks = np.meshgrid(np.arange(-N, N + 1), np.arange(-N, N + 1), indexing="ij")
        rhs = np.stack([kr.ravel() - gamma[r], ks.ravel() - gamma[s]], 1)
        z = rhs @ Ainv.T
        keep = (z ** 2).sum(1) <= R * R
        z = z[keep]
        K = np.ceil(z @ E.T + gamma).astype(np.int64)
        K[:, r] = kr.ravel()[keep]
        K[:, s] = ks.ravel()[keep]
        tiles += [(r, s, k) for k in K]
    return tiles


def corners_int(t):
    r, s, K = t
    ur = np.eye(5, dtype=np.int64)[r]
    us = np.eye(5, dtype=np.int64)[s]
    return [K, K + ur, K + ur + us, K + us]


def corners(t):
    return np.array([c @ E for c in corners_int(t)])


def is_thick(t):
    return (t[1] - t[0]) % 5 in (1, 4)


def vertex_stars(tiles):
    """Map rounded vertex -> list of (direction of the tile from the vertex, corner angle in degrees)."""
    V = defaultdict(list)
    for t in tiles:
        P = corners(t)
        c = P.mean(0)
        for i in range(4):
            p, a, b = P[i], P[(i + 1) % 4], P[(i - 1) % 4]
            u, w = a - p, b - p
            ang = math.degrees(math.acos(np.clip(u @ w, -1, 1)))
            d = c - p
            V[tuple(np.round(p, 6))].append((math.degrees(math.atan2(d[1], d[0])) % 360, int(round(ang))))
    return V


def vertex_configs(tiles, rmax):
    """Distinct cyclic angle sequences (up to rotation and mirror) at full vertices within rmax."""
    seen, n = set(), 0
    for p, L in vertex_stars(tiles).items():
        if sum(a for _, a in L) != 360 or math.hypot(*p) > rmax:
            continue
        n += 1
        seq = [a for _, a in sorted(L)]
        seen.add(min(tuple(s[i:] + s[:i]) for s in (seq, seq[::-1]) for i in range(len(seq))))
    return seen, n


def waves(n, size, freq, phase=0.0):
    y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    f = np.zeros_like(x)
    for j in range(n):
        a = 2 * math.pi * j / n
        f += np.cos(2 * math.pi * freq * (x * math.cos(a) + y * math.sin(a)) + phase)
    return f


def draw_tiles(tiles, size, scale, colour_of, edge=(14, 15, 20)):
    im = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(im)
    c = size / 2
    for t in tiles:
        P = corners(t) * scale + c
        if (P < -5).any() or (P > size + 5).any():
            continue
        d.polygon([tuple(p) for p in P], fill=colour_of(t), outline=edge)
    return im


def render(out, seed=0):
    W, H, S = 1000, 340, 300
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # 1: fivefold-symmetric tiling (all gamma = 0.2)
    t1 = pentagrid(np.full(5, 0.2), 13)
    p1 = draw_tiles(t1, S, 15, lambda t: (230, 180, 70) if is_thick(t) else (40, 110, 160))
    # 2: a random sum-zero tiling, coloured by which pair of families made each rhomb (10 colours)
    rng = np.random.default_rng(seed)
    g = rng.random(5)
    g -= g.mean()
    t2 = pentagrid(g, 13)
    pal = [(220, 70, 90), (230, 180, 70), (90, 170, 120), (40, 110, 160), (150, 100, 200)]

    def col(t):
        base = np.array(pal[(t[0] + t[1]) % 5], float)
        return tuple(int(v) for v in (base if is_thick(t) else 0.55 * base + 0.45 * 30))
    p2 = draw_tiles(t2, S, 15, col)
    # 3: five-wave interference
    f = waves(5, S, 9.0)
    v = ((f - f.min()) / (f.max() - f.min()))[..., None]
    rgb = (BG + v * (np.array([240, 220, 180]) - BG)).astype(np.uint8)
    p3 = Image.fromarray(rgb)
    for k, p in enumerate((p1, p2, p3)):
        im.paste(p, (20 + k * 330, 20))
    for k, s in enumerate(("pentagrid, all gamma = 0.2", "random gamma, sum 0", "sum of 5 plane waves")):
        d.text((20 + k * 330, 324), s, fill=(200, 200, 210))
    im.save(out)
    return im


def point_in_rhomb(q, P):
    cr = [(P[(i + 1) % 4][0] - P[i][0]) * (q[1] - P[i][1]) - (P[(i + 1) % 4][1] - P[i][1]) * (q[0] - P[i][0])
          for i in range(4)]
    return all(c > 0 for c in cr) or all(c < 0 for c in cr)


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(3)
    g0 = rng.random(5)
    g0 -= g0.mean()
    T = pentagrid(g0, 14)

    # 1 shapes
    sides, angs, areas = set(), set(), {True: set(), False: set()}
    for t in T[::7]:
        P = corners(t)
        for i in range(4):
            u, w = P[(i + 1) % 4] - P[i], P[i - 1] - P[i]
            sides.add(round(float(np.linalg.norm(u)), 9))
            angs.add(int(round(math.degrees(math.acos(np.clip(u @ w, -1, 1))))))
        x, y = P[:, 0], P[:, 1]
        areas[is_thick(t)].add(round(0.5 * abs(x @ np.roll(y, -1) - y @ np.roll(x, -1)), 9))
    ar = next(iter(areas[True])) / next(iter(areas[False]))
    check("unit rhombs with 36/144 and 72/108 corners; area ratio is phi",
          sides == {1.0} and angs == {36, 72, 108, 144} and len(areas[True]) == len(areas[False]) == 1
          and abs(ar - PHI) < 1e-9, f"corner angles {sorted(angs)}; thick/thin area {ar:.9f}")

    # 2 counts -> phi
    th = sum(is_thick(t) for t in T)
    ratio = th / (len(T) - th)
    check("thick / thin count close to phi", abs(ratio - PHI) / PHI < 0.01,
          f"{th} thick, {len(T) - th} thin in radius 14: ratio {ratio:.4f} vs {PHI:.4f}")

    # 3 every interior edge is shared by exactly two tiles
    edges = defaultdict(int)
    for t in T:
        P = np.round(corners(t), 6)
        for i in range(4):
            edges[tuple(sorted((tuple(P[i]), tuple(P[(i + 1) % 4]))))] += 1
    inner = {e: c for e, c in edges.items() if max(math.hypot(*e[0]), math.hypot(*e[1])) < 8}
    check("edge to edge: every edge near the centre is shared by exactly 2 rhombs",
          set(inner.values()) == {2}, f"{len(inner)} edges within radius 8")

    # 4 no gaps or overlaps: random points inside lie in exactly one rhomb
    near = [corners(t) for t in T if np.linalg.norm(corners(t).mean(0)) < 9]
    counts = []
    for q in rng.uniform(-5, 5, (600, 2)):
        counts.append(sum(point_in_rhomb(q, P) for P in near if np.abs(P - q).max() < 2))
    check("no gaps, no overlaps", set(counts) == {1},
          f"600 random points: hits per point {sorted(set(counts))}; {len(near)} rhombs tested")

    # 5 vertex index takes 4 values when sum gamma = 0, 5 values when it is 0.3
    def indices(tiles):
        return sorted({int(c.sum()) for t in tiles for c in corners_int(t)})
    g3 = g0 + 0.3 / 5
    T3 = pentagrid(g3, 14)
    i0, i3 = indices(T), indices(T3)
    check("vertex index sum K_j: 4 values with sum gamma 0, 5 with 0.3 (our measurement)",
          len(i0) == 4 and len(i3) == 5, f"{i0} vs {i3}")

    # 6 seven vertex neighbourhoods (Wikipedia's count for P3) vs more when sum gamma != 0
    c0, n0 = vertex_configs(T, 8)
    c3, n3 = vertex_configs(T3, 8)
    check("only 7 kinds of vertex with sum gamma 0; more without it", len(c0) == 7 and len(c3) > 7,
          f"{len(c0)} kinds over {n0} vertices vs {len(c3)} kinds over {n3} with sum gamma 0.3")

    # 7 fivefold symmetry with equal gammas
    Ts = pentagrid(np.full(5, 0.2), 12)
    pts = np.array(sorted({tuple(np.round(c @ E, 6)) for t in Ts for c in corners_int(t)}))
    inner = pts[np.linalg.norm(pts, axis=1) < 7]
    rot = np.array([[math.cos(2 * math.pi / 5), -math.sin(2 * math.pi / 5)],
                    [math.sin(2 * math.pi / 5), math.cos(2 * math.pi / 5)]])
    moved = inner @ rot.T
    gap = np.array([np.linalg.norm(pts - m, axis=1).min() for m in moved])
    sym = float((gap < 1e-6).mean())
    check("all gamma = 0.2: vertex set turns into itself under 72 degrees", sym == 1.0,
          f"{len(inner)} vertices within radius 7, {100 * sym:.0f}% land on vertices")

    # 8 not periodic: no translation by a vertex-to-vertex vector up to length 6 maps the vertices onto themselves
    P = np.array(sorted({tuple(np.round(c @ E, 6)) for t in T for c in corners_int(t)}))
    S = {tuple(p) for p in P}
    core = P[np.linalg.norm(P, axis=1) < 5]
    best = 0.0
    for v in P[(np.linalg.norm(P, axis=1) > 0.5) & (np.linalg.norm(P, axis=1) < 6)]:
        hit = np.mean([tuple(np.round(p + v, 6)) in S for p in core])
        best = max(best, hit)
    check("no translation symmetry", best < 0.95, f"best shift moves {100 * best:.0f}% of core vertices onto vertices")

    # 9 cut and project: the 'perpendicular' image stays bounded as the patch grows
    rad = []
    for R in (7, 14):
        Ts_ = pentagrid(g0, R)
        perp = np.array([c @ E_PERP for t in Ts_ for c in corners_int(t)])
        par = np.array([c @ E for t in Ts_ for c in corners_int(t)])
        rad.append((np.linalg.norm(par, axis=1).max(), np.linalg.norm(perp, axis=1).max()))
    check("cut and project: perpendicular image bounded while the tiling doubles", abs(rad[1][1] - rad[0][1]) < 0.15 and rad[1][0] > 1.8 * rad[0][0],
          f"parallel radius {rad[0][0]:.1f} -> {rad[1][0]:.1f}, perpendicular {rad[0][1]:.3f} -> {rad[1][1]:.3f}")

    # 10 five plane waves: 10-fold symmetric, and not 5-fold only
    f = waves(5, 401, 7.0)
    y, x = np.mgrid[-1:1:401j, -1:1:401j]
    a = math.pi / 5
    xr, yr = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    f2 = sum(np.cos(2 * math.pi * 7.0 * (xr * math.cos(2 * math.pi * j / 5) + yr * math.sin(2 * math.pi * j / 5)))
             for j in range(5))
    check("five plane waves are 10-fold symmetric", np.abs(f - f2).max() < 1e-9 and abs(f[200, 200] - 5) < 1e-9,
          f"36-degree turn changes it by {np.abs(f - f2).max():.1e}; centre value {f[200, 200]:.1f}")

    # 11 render
    A_ = np.asarray(render(f"{tmp}/pg_a.png"), float)
    B_ = np.asarray(render(f"{tmp}/pg_b.png"), float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="penrose_pentagrid.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
