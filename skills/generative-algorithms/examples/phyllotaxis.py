#!/usr/bin/env python3
"""Phyllotaxis: sunflower heads, pine cones and the Fibonacci sphere.

Vogel's model of a sunflower head puts floret n at angle n * alpha and radius c * sqrt(n). The square root
keeps the density even (n florets fill area pi r^2), and alpha = 137.5078 degrees, the golden angle
pi (3 - sqrt 5), keeps the florets from lining up. Nearest neighbours form two families of spirals
(parastichies) whose counts are consecutive Fibonacci numbers that grow outward (nearest neighbours 34 and 55
apart around n = 100, 144 and 233 apart around n = 6000). A tiny change of alpha (137.3 or 137.6 degrees) turns the spirals into spokes; a rational alpha
(144 = 2/5 of a turn) gives exactly 5 spokes and points that crowd together.

The cylindrical model (The Algorithmic Beauty of Plants, ch. 4) wraps the same idea round a cylinder for
pineapples and cones: phi = n alpha, height = h n. For parastichy pair (m, n) the divergence must lie in a
window (135.918365 to 138.139542 degrees for (5, 8)); at the end of the window, with the right h, each scale
touches six neighbours (5, 8, 13: the pineapple).

The Fibonacci lattice on the sphere (Gonzalez 2010) is the same golden-angle walk on a sphere:
P = 2N + 1 points, latitude asin(2 i / P), longitude 2 pi i / golden ratio, i = -N..N. Every point has its
own latitude, all cells have nearly the same area, and it estimates areas better than a latitude-longitude
grid with the same number of points.

  python3 phyllotaxis.py --out phyllotaxis.png
  python3 phyllotaxis.py --angle 137.3 --n 3000 --single spokes.png       # one head, any angle
  python3 phyllotaxis.py --selftest                                         # 11 checks

Written from Prusinkiewicz and Lindenmayer, The Algorithmic Beauty of Plants, chapter 4 (algorithmicbotany
.org), MathWorld's "Vogel Spiral" and Gonzalez, "Measurement of areas on a sphere using Fibonacci and
latitude-longitude lattices" (arXiv:0912.4540); no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
PHI = (1 + 5 ** 0.5) / 2
GOLDEN = math.pi * (3 - 5 ** 0.5)  # radians, 137.5078 degrees
FIB = [1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610]


# ---------------------------------------------------------------- planar (Vogel)
def vogel(n, alpha=GOLDEN, c=1.0, start=0):
    k = np.arange(start, start + n, dtype=float)
    th = k * alpha
    r = c * np.sqrt(k)
    return r * np.cos(th) + 1j * r * np.sin(th)


def nearest(z, idx=None, k=1):
    """Indices and distances of the k nearest neighbours of z[idx] among all of z (brute force in blocks)."""
    if idx is None:
        idx = np.arange(len(z))
    out_i, out_d = [], []
    for s in range(0, len(idx), 512):
        q = z[idx[s:s + 512]]
        D = np.abs(q[:, None] - z[None, :])
        D[np.arange(len(q)), idx[s:s + 512]] = np.inf
        j = np.argsort(D, axis=1)[:, :k]
        out_i.append(j)
        out_d.append(np.take_along_axis(D, j, 1))
    return np.concatenate(out_i), np.concatenate(out_d)


def parastichies(z, lo, hi, k=4):
    """The two commonest index differences to the k nearest neighbours of points lo..hi."""
    idx = np.arange(lo, hi)
    j, _ = nearest(z, idx, k)
    diff = np.abs(j - idx[:, None]).ravel()
    vals, counts = np.unique(diff, return_counts=True)
    top = vals[np.argsort(-counts)[:2]]
    return tuple(sorted(int(v) for v in top))


def nn_spread(alpha, n=4000, skip=200):
    """Coefficient of variation of the nearest-neighbour distance (outer points), and its minimum / c."""
    z = vogel(n, alpha)
    idx = np.arange(skip, n - 200)
    _, d = nearest(z, idx, 1)
    d = d[:, 0]
    return float(d.std() / d.mean()), float(d.min())


# ---------------------------------------------------------------- cylinder (ABOP ch. 4)
def hex_cylinder(m, n):
    """alpha, h and scale diameter where scales touch six neighbours (parastichies m, n, m + n), on a cylinder
    of circumference 2 pi, from ABOP equations 4.7, 4.10, 4.12, 4.13."""
    s = m * m + m * n + n * n
    dm = math.pi * (m + 2 * n) / s
    dn = math.pi * (2 * m + n) / s
    h = math.sqrt((dm * dm - dn * dn) / (n * n - m * m))
    d = 2 * math.pi / math.sqrt(s)
    return dm, dn, h, d


def cylinder_points(count, alpha, h):
    k = np.arange(count, dtype=float)
    return np.mod(k * alpha, 2 * math.pi), k * h


def cylinder_neighbours(alpha, h, count=600, i0=300, k=6):
    """Distances and index differences from scale i0 to its k nearest neighbours on the unrolled cylinder."""
    x, y = cylinder_points(count, alpha, h)
    dx = np.abs(x - x[i0])
    dx = np.minimum(dx, 2 * math.pi - dx)
    d = np.hypot(dx, y - y[i0])
    d[i0] = np.inf
    j = np.argsort(d)[:k]
    return np.abs(j - i0), d[j]


# ---------------------------------------------------------------- sphere (Gonzalez 2010)
def fibonacci_sphere(N):
    i = np.arange(-N, N + 1, dtype=float)
    P = 2 * N + 1
    lat = np.arcsin(2 * i / P)
    lon = np.mod(2 * math.pi * i / PHI, 2 * math.pi)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], 1)


def latlon_sphere(P):
    """A latitude-longitude grid with about P points, cell centres, weighted later by cell area."""
    nlat = int(round(math.sqrt(P / 2)))
    nlon = int(round(P / nlat))
    lat = (np.arange(nlat) + 0.5) / nlat * math.pi - math.pi / 2
    lon = (np.arange(nlon) + 0.5) / nlon * 2 * math.pi
    LA, LO = np.meshgrid(lat, lon, indexing="ij")
    w = np.cos(LA).ravel()
    pts = np.stack([np.cos(LA) * np.cos(LO), np.cos(LA) * np.sin(LO), np.sin(LA)], -1).reshape(-1, 3)
    return pts, w / w.sum()


def cap_error(pts, w, caps):
    """RMS and max error of estimated cap area fractions (cap: axis u, cos of angular radius t)."""
    errs = []
    for u, t in caps:
        inside = pts @ u >= t
        est = w[inside].sum()
        true = (1 - t) / 2
        errs.append(est - true)
    return float(np.sqrt(np.mean(np.square(errs)))), float(np.max(np.abs(errs)))


# ---------------------------------------------------------------- drawing
def hsv(h, s, v):
    import colorsys
    return tuple(int(255 * x) for x in colorsys.hsv_to_rgb(h % 1, s, v))


def draw_head(n, alpha, size, arms=34, ss=3, dot=0.58):
    """Florets n with index k mod arms equal lie on one parastichy arm; alternate two colours per arm."""
    S = size * ss
    im = Image.new("RGB", (S, S), BG)
    dr = ImageDraw.Draw(im)
    z = vogel(n, alpha, 1.0)
    sc = S / 2 * 0.96 / math.sqrt(n)
    rad = dot * sc  # neighbours sit about 1.1 c apart
    for k, p in enumerate(z):
        x, y = S / 2 + p.real * sc, S / 2 - p.imag * sc
        t = k / n
        if (k % arms) % 2:
            col = hsv(0.11 - 0.05 * t, 0.8, 0.95)
        else:
            col = hsv(0.02 + 0.03 * t, 0.75, 0.55 + 0.25 * t)
        r = rad
        dr.ellipse([x - r, y - r, x + r, y + r], fill=col)
    return im.resize((size, size), Image.LANCZOS)


def draw_cylinder(size, m=5, n=8, rows=14, ss=3):
    """Unrolled pineapple: hexagonal scales, coloured by the three parastichy families."""
    dm, dn, h, d = hex_cylinder(m, n)
    alpha = hex_alpha(m, n)
    S = size * ss
    im = Image.new("RGB", (S, S), BG)
    dr = ImageDraw.Draw(im)
    count = int(S / (h * S / (2 * math.pi))) + 40
    x, y = cylinder_points(count, alpha, h)
    sc = S / (2 * math.pi)
    r = d / 2 * sc * 0.93
    for k in range(count):
        for dxw in (-2 * math.pi, 0, 2 * math.pi):
            px = (x[k] + dxw) * sc
            py = S - (y[k] * sc) + r - (count * h * sc - S) / 2
            if -r < px < S + r and -r < py < S + r:
                fam = (k % m == 0, k % n == 0, k % (m + n) == 0)
                col = (250, 205, 90) if fam[0] else (120, 190, 250) if fam[1] else (235, 120, 140) if fam[2] else (70, 110, 80)
                dr.regular_polygon((px, py, r), 6, rotation=30, fill=col)
    return im.resize((size, size), Image.LANCZOS)


def hex_alpha(m, n):
    """Divergence (radians) at the hexagonal point of the (m, n) window, golden side."""
    dm, dn, h, d = hex_cylinder(m, n)
    turns = round(m * GOLDEN / (2 * math.pi))
    # delta_m = m alpha - turns 2 pi, sign as the golden angle's own offset
    sign = 1 if m * GOLDEN - turns * 2 * math.pi > 0 else -1
    return (turns * 2 * math.pi + sign * dm) / m


def draw_sphere(N, size, ss=3):
    S = size * ss
    im = Image.new("RGB", (S, S), BG)
    dr = ImageDraw.Draw(im)
    P = fibonacci_sphere(N)
    # tilt for a view from above the equator
    a = 0.45
    R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Q = P @ R.T
    order = np.argsort(Q[:, 1])  # far side first (y into the screen)
    sc = S / 2 * 0.94
    rr = sc * 1.6 / math.sqrt(len(P))
    for k in order:
        x, yv, zz = Q[k]
        if yv > 0.15:
            continue
        lam = 0.35 + 0.65 * max(0.0, -yv)  # brighter towards the viewer
        i = k - N
        col = hsv(0.55 + 0.25 * (i % 21 == 0) - 0.4 * (i % 13 == 0), 0.55, min(1.0, 0.35 + 0.65 * lam))
        px, py = S / 2 + x * sc, S / 2 - zz * sc
        r = rr * (0.4 + 0.6 * max(0.0, -yv))
        dr.ellipse([px - r, py - r, px + r, py + r], fill=col)
    return im.resize((size, size), Image.LANCZOS)


def render(out, n=2200):
    W, H, Pn = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Phyllotaxis", fill=(200, 200, 210))
    panels = [draw_head(n, GOLDEN, Pn), draw_head(n, math.radians(137.6), Pn),
              draw_cylinder(Pn), draw_sphere(700, Pn)]
    labels = ("golden angle 137.508, 34 arms coloured", "137.6 degrees: spokes appear",
              "pineapple: 5, 8, 13 hexagonal scales", "Fibonacci sphere, 1401 points")
    for i, (p, s) in enumerate(zip(panels, labels)):
        x = 20 + i * 245
        im.paste(p, (x, 40))
        dr.text((x, 284), s, fill=(200, 200, 210))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 golden angle and even density
    deg = math.degrees(GOLDEN)
    z = vogel(6000)
    rings = []
    for lo in (300, 1500, 3000, 4500):
        _, d = nearest(z, np.arange(lo, lo + 400), 1)
        rings.append(float(d.mean()))
    flat = max(rings) / min(rings) - 1
    check("golden angle 137.5078 = 360 (1 - 1/phi); r = c sqrt(n) keeps spacing even",
          abs(deg - 137.50776405) < 1e-6 and abs(deg - 360 * (1 - 1 / PHI)) < 1e-9 and flat < 0.03,
          f"{deg:.6f} degrees; mean nearest-neighbour distance by ring " + ", ".join(f"{v:.3f}" for v in rings)
          + f" c (spread {100 * flat:.1f}%)")

    # 2 parastichy numbers are consecutive Fibonacci, growing outward
    z = vogel(8000)
    pairs = [parastichies(z, lo, lo + 300) for lo in (100, 600, 2000, 6000)]
    cons = all(p[0] in FIB and p[1] in FIB and FIB.index(p[1]) == FIB.index(p[0]) + 1 for p in pairs)
    grow = all(a[0] <= b[0] for a, b in zip(pairs, pairs[1:])) and pairs[-1][0] > pairs[0][0]
    check("nearest-neighbour spirals come in consecutive Fibonacci pairs that grow outward", cons and grow,
          f"index differences around n = 100, 600, 2000, 6000: {pairs} (our measurement)")

    # 3 sensitivity: golden is the most even
    spreads = {a: nn_spread(math.radians(a))[0] for a in (137.3, 137.5, math.degrees(GOLDEN), 137.6, 137.7)}
    best = min(spreads, key=spreads.get)
    check("the golden angle spaces florets most evenly; 137.3 and 137.6 do not",
          abs(best - math.degrees(GOLDEN)) < 1e-9 and spreads[137.3] > 2 * spreads[best] and spreads[137.6] > 2 * spreads[best],
          "nearest-neighbour CV " + ", ".join(f"{a:.4f}: {v:.3f}" for a, v in spreads.items()) + " (our measurement)")

    # 4 rational angle: exact spokes
    z = vogel(500, math.radians(144))
    ang = np.mod(np.round(np.degrees(np.angle(z[1:])), 4), 360.0)
    spokes = len(np.unique(ang))
    check("a rational angle (144 = 2/5 turn) gives exactly 5 spokes", spokes == 5,
          f"{spokes} distinct directions among 499 points")

    # 5 Delone: golden keeps a minimum spacing, 2/5 crowds
    mins_g, mins_r = [], []
    for n in (1000, 4000, 16000):
        zg = vogel(n)
        idx = np.arange(n // 2, n, max(1, n // 2000))
        mins_g.append(float(nearest(zg, idx, 1)[1].min()))
        zr = vogel(n, math.radians(144))
        mins_r.append(float(nearest(zr, idx, 1)[1].min()))
    check("golden spacing stays bounded below as n grows; the 2/5 spokes crowd to 0",
          min(mins_g) > 0.5 and mins_r[-1] < mins_r[0] / 3,
          "outer-half minimum spacing (units of c) at n = 1000, 4000, 16000: golden "
          + ", ".join(f"{v:.3f}" for v in mins_g) + "; 2/5 turn " + ", ".join(f"{v:.3f}" for v in mins_r))

    # 6 encyclic numbers n Dm - m Dn = +-1
    rows = []
    ok = True
    for m, n in ((2, 3), (3, 5), (5, 8), (8, 13), (13, 21), (21, 34)):
        Dm = round(m * GOLDEN / (2 * math.pi))
        Dn = round(n * GOLDEN / (2 * math.pi))
        v = n * Dm - m * Dn
        ok &= abs(v) == 1
        rows.append(f"({m},{n}): {v:+d}")
    check("encyclic numbers of Fibonacci pairs satisfy n Dm - m Dn = +-1 (ABOP eq. 4.6)", ok, ", ".join(rows))

    # 7 cylinder: the (5, 8) window and the hexagonal pineapple
    dm, dn, h, d = hex_cylinder(5, 8)
    alpha = hex_alpha(5, 8)
    diffs, dist = cylinder_neighbours(alpha, h)
    lo_hi = math.degrees(alpha)
    other = math.degrees(hex_alpha_other(5, 8))
    eq = float(dist.max() - dist.min())
    check("pineapple: at the window's end every scale touches 6 neighbours at 5, 8, 13 (ABOP 4.7-4.13)",
          sorted(set(diffs.tolist())) == [5, 8, 13] and eq < 1e-9 and abs(dist[0] - d) < 1e-9
          and abs(lo_hi - 138.139542) < 1e-5 and abs(other - 135.918365) < 1e-5,
          f"window {other:.6f}..{lo_hi:.6f} degrees (ABOP prints 135.918365..138.139542); at {lo_hi:.6f}: neighbours {sorted(diffs.tolist())}, "
          f"distances equal to {eq:.1e}, diameter {d:.4f} = 2 pi / sqrt 129, h {h:.5f}")

    # 8 the other end of the window is the (3, 5, 8) hexagon
    dm3, dn3, h3, d3 = hex_cylinder(3, 5)
    diffs3, dist3 = cylinder_neighbours(hex_alpha_other(5, 8), h3)
    check("the window's other end is the (3, 5, 8) hexagon (cone-like, larger scales)",
          sorted(set(diffs3.tolist())) == [3, 5, 8] and float(dist3.max() - dist3.min()) < 1e-9 and abs(dist3[0] - d3) < 1e-9,
          f"at {other:.6f} degrees with h {h3:.5f}: neighbours {sorted(diffs3.tolist())}, diameter {d3:.4f} = 2 pi / sqrt 49")

    # 9 Fibonacci sphere: each point its own latitude, equal bands
    N = 2000
    P = fibonacci_sphere(N)
    unit = float(np.abs(np.linalg.norm(P, axis=1) - 1).max())
    zs = P[:, 2]
    bands = np.histogram(zs, bins=10, range=(-1, 1))[0]
    check("Fibonacci sphere: unit vectors, distinct latitudes, equal counts in equal-area bands",
          unit < 1e-12 and len(np.unique(np.round(zs, 12))) == len(zs) and bands.max() - bands.min() <= 1,
          f"{len(P)} points; band counts {bands.tolist()}")

    # 10 area estimates beat a lat-long grid
    rng = np.random.default_rng(1)
    caps = []
    for _ in range(1500):
        u = rng.normal(size=3)
        u /= np.linalg.norm(u)
        caps.append((u, math.cos(rng.uniform(0.05, 1.2))))
    wf = np.full(len(P), 1 / len(P))
    ef, mf = cap_error(P, wf, caps)
    G, wg = latlon_sphere(len(P))
    eg, mg = cap_error(G, wg, caps)
    check("Fibonacci lattice estimates spherical cap areas better than a cos-weighted lat-long grid",
          ef < eg and mf < mg,
          f"{len(P)} vs {len(G)} points, 1500 random caps: RMS error {ef:.2e} vs {eg:.2e} ({100 * (1 - ef / eg):.0f}% lower), "
          f"max {mf:.2e} vs {mg:.2e} ({100 * (1 - mf / mg):.0f}% lower; our measurement, Gonzalez reports at least 40% on his tests)")

    # 11 render
    a = render(f"{tmp}/ph_a.png", 1500)
    b = render(f"{tmp}/ph_b.png", 1500)
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def hex_alpha_other(m, n):
    """Divergence at the other end of the (m, n) window, where (m, n, n - m) meet."""
    k = n - m  # at this end the touching triple is (n - m, m, n)
    s = k * k + k * m + m * m
    # equations 4.12 / 4.13 for the pair (k, m): delta of m, the larger one if k < m
    dm = math.pi * (2 * k + m) / s if k < m else math.pi * (k * 2 + m) / s
    turns = round(m * GOLDEN / (2 * math.pi))
    sign = 1 if m * GOLDEN - turns * 2 * math.pi > 0 else -1
    return (turns * 2 * math.pi + sign * dm) / m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="phyllotaxis.png")
    ap.add_argument("--n", type=int, default=2200)
    ap.add_argument("--angle", type=float, help="divergence angle in degrees for --single")
    ap.add_argument("--single", help="write one square sunflower head here")
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        alpha = math.radians(a.angle) if a.angle is not None else GOLDEN
        draw_head(a.n, alpha, a.size).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out, a.n)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
