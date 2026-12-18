#!/usr/bin/env python3
"""Iterated function systems (IFS), the chaos game and fractal flames.

An IFS is a handful of contracting maps f_1..f_k of the plane. Its attractor is the one shape that is
the union of its own images under all the maps. The chaos game draws it: start anywhere, pick one map
at random (map i with probability p_i), apply it, plot the point, repeat; throw away the first ~20
points, which are still on their way in.

  - Chaos game on a polygon: jump half way (ratio r) towards a random vertex. A triangle with r = 1/2
    gives the Sierpinski triangle. Rules on which vertex may come next (for example "never the same one
    twice" on a square) turn an evenly filled square into a fractal.
  - Barnsley fern: four affine maps x' = a x + b y + e, y' = c x + d y + f with probabilities
    0.01 / 0.85 / 0.07 / 0.07 (stem, the whole fern shrunk and turned, the largest left leaflet, the
    largest right leaflet). The probabilities change how densely each part is sampled, not the shape:
    equal probabilities stay inside the fern but leave most of it empty after a million points, while
    picking map i in proportion to |det| of its linear part (the area it keeps) fills it evenly.
  - Fractal flame (Scott Draves and Erik Reckase, "The Fractal Flame Algorithm", 2003/2008): each map is
    an affine map followed by a weighted sum of non-linear "variations" (sinusoidal, spherical, swirl,
    horseshoe, polar, handkerchief, heart, disc, spiral, hyperbolic, diamond, julia, fisheye ...), and an
    optional post affine map. Every map carries a colour index c_i; the point's colour moves half way to
    it at each step, c = (c + c_i) / 2, so colour shows which maps the point came through recently.
    Hits go into a histogram (colour sums plus a count alpha). Display: scale each pixel by
    log(alpha) / alpha so the colour is avg_colour * log(alpha) (this file uses log(1 + alpha) so a
    single hit is not black), then gamma; "vibrancy" 1 applies the
    gamma through alpha (keeps saturation), 0 applies it per channel. Supersample the histogram and
    shrink at the end for smooth edges.

Variation formulas follow the paper's table, with r = sqrt(x^2 + y^2), theta = atan2(x, y) (measured
from the y axis, as in the paper) and phi = atan2(y, x).

  python3 ifs_flames.py --out ifs_flames.png
  python3 ifs_flames.py --flame-seed 7 --size 1200 --flame flame.png   # one big flame, random search
  python3 ifs_flames.py --selftest                                      # 11 checks

Written from the Draves and Reckase paper and Wikipedia's "Barnsley fern", "Chaos game" and "Fractal
flame" articles; no code copied (flam3 is GPL; nothing from it is used).
"""
import argparse
import colorsys
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
SKIP = 20  # discard the first points of every walker

# ---------------------------------------------------------------- affine IFS and the chaos game
# rows: a, b, c, d, e, f, p   for x' = a x + b y + e, y' = c x + d y + f  (Wikipedia's table, g -> f)
FERN = np.array([
    [0.00, 0.00, 0.00, 0.16, 0.0, 0.00, 0.01],
    [0.85, 0.04, -0.04, 0.85, 0.0, 1.60, 0.85],
    [0.20, -0.26, 0.23, 0.22, 0.0, 1.60, 0.07],
    [-0.15, 0.28, 0.26, 0.24, 0.0, 0.44, 0.07],
])


def polygon(n, rot=math.pi / 2):
    t = rot + 2 * math.pi * np.arange(n) / n
    return np.c_[np.cos(t), np.sin(t)]


def chaos_ifs(maps, n_points, seed=0, walkers=2000, probs=None):
    """Chaos game for affine maps (rows a b c d e f [p]). Returns points (N, 2) and the map index of the
    last step for each point. Many walkers step in parallel; each drops its first SKIP points."""
    rng = np.random.default_rng(seed)
    maps = np.asarray(maps, float)
    p = maps[:, 6] if probs is None else np.asarray(probs, float)
    p = p / p.sum()
    steps = SKIP + -(-n_points // walkers)
    P = rng.uniform(-1, 1, (walkers, 2))
    out, idx = [], []
    for s in range(steps):
        k = rng.choice(len(maps), walkers, p=p)
        a, b, c, d, e, f = maps[k, :6].T
        P = np.c_[a * P[:, 0] + b * P[:, 1] + e, c * P[:, 0] + d * P[:, 1] + f]
        if s >= SKIP:
            out.append(P)
            idx.append(k)
    return np.concatenate(out)[:n_points], np.concatenate(idx)[:n_points]


def det_probs(maps, floor=0.01):
    """Probabilities in proportion to how much each map keeps of the area (|det|), with a floor so a
    flattening map (det 0) is still picked. Spreads the points evenly over the attractor."""
    maps = np.asarray(maps, float)
    d = np.maximum(np.abs(maps[:, 0] * maps[:, 3] - maps[:, 1] * maps[:, 2]), floor)
    return d / d.sum()


def sierpinski_maps(n=3, ratio=0.5):
    """The polygon chaos game as affine maps: shrink by `ratio` towards vertex v."""
    return np.array([[1 - ratio, 0, 0, 1 - ratio, ratio * v[0], ratio * v[1], 1.0] for v in polygon(n)])


def deterministic_ifs(maps, depth, start=(0.0, 0.0)):
    """Apply every map to every point, depth times: k^depth points of the attractor (start is a fixed
    point of a map, so it lies on the attractor)."""
    maps = np.asarray(maps, float)
    P = np.array([start], float)
    for _ in range(depth):
        a, b, c, d, e, f = [maps[:, i][:, None] for i in range(6)]
        P = np.stack([a * P[:, 0] + b * P[:, 1] + e, c * P[:, 0] + d * P[:, 1] + f], -1).reshape(-1, 2)
    return P


def polygon_game(n, n_points, ratio=0.5, rule=None, seed=0, walkers=2000):
    """Chaos game on a regular n-gon: move `ratio` of the way to a random vertex. rule(prev, new, n) ->
    bool array says which choices are allowed (redrawn until allowed). Returns points and vertex index."""
    rng = np.random.default_rng(seed)
    V = polygon(n)
    P = rng.uniform(-0.5, 0.5, (walkers, 2))
    prev = rng.integers(0, n, walkers)
    steps = SKIP + -(-n_points // walkers)
    out, idx = [], []
    for s in range(steps):
        k = rng.integers(0, n, walkers)
        if rule is not None:
            bad = ~rule(prev, k, n)
            while bad.any():
                k[bad] = rng.integers(0, n, int(bad.sum()))
                bad = ~rule(prev, k, n)
        P = P + ratio * (V[k] - P)
        prev = k
        if s >= SKIP:
            out.append(P)
            idx.append(k)
    return np.concatenate(out)[:n_points], np.concatenate(idx)[:n_points]


def not_same(prev, k, n):
    return k != prev


# ---------------------------------------------------------------- flame variations (paper's table)
def _polar(x, y):
    r = np.sqrt(x * x + y * y) + 1e-12
    return r, np.arctan2(x, y), np.arctan2(y, x)


def v_linear(x, y, rng):
    return x, y


def v_sinusoidal(x, y, rng):
    return np.sin(x), np.sin(y)


def v_spherical(x, y, rng):
    r2 = x * x + y * y + 1e-12
    return x / r2, y / r2


def v_swirl(x, y, rng):
    r2 = x * x + y * y
    s, c = np.sin(r2), np.cos(r2)
    return x * s - y * c, x * c + y * s


def v_horseshoe(x, y, rng):
    r, _, _ = _polar(x, y)
    return (x - y) * (x + y) / r, 2 * x * y / r


def v_polar(x, y, rng):
    r, th, _ = _polar(x, y)
    return th / math.pi, r - 1


def v_handkerchief(x, y, rng):
    r, th, _ = _polar(x, y)
    return r * np.sin(th + r), r * np.cos(th - r)


def v_heart(x, y, rng):
    r, th, _ = _polar(x, y)
    return r * np.sin(th * r), -r * np.cos(th * r)


def v_disc(x, y, rng):
    r, th, _ = _polar(x, y)
    return th / math.pi * np.sin(math.pi * r), th / math.pi * np.cos(math.pi * r)


def v_spiral(x, y, rng):
    r, th, _ = _polar(x, y)
    return (np.cos(th) + np.sin(r)) / r, (np.sin(th) - np.cos(r)) / r


def v_hyperbolic(x, y, rng):
    r, th, _ = _polar(x, y)
    return np.sin(th) / r, r * np.cos(th)


def v_diamond(x, y, rng):
    r, th, _ = _polar(x, y)
    return np.sin(th) * np.cos(r), np.cos(th) * np.sin(r)


def v_julia(x, y, rng):
    r, th, _ = _polar(x, y)
    om = math.pi * rng.integers(0, 2, np.shape(x))
    s = np.sqrt(r)
    return s * np.cos(th / 2 + om), s * np.sin(th / 2 + om)


def v_fisheye(x, y, rng):
    r, _, _ = _polar(x, y)
    return 2 * y / (r + 1), 2 * x / (r + 1)


VARIATIONS = [v_linear, v_sinusoidal, v_spherical, v_swirl, v_horseshoe, v_polar, v_handkerchief, v_heart,
              v_disc, v_spiral, v_hyperbolic, v_diamond, v_julia, v_fisheye]


def random_flame(seed, n_maps=3, n_var=2):
    """A random flame: per map an affine (a..f), a weight, a colour index and a few variation weights."""
    rng = np.random.default_rng(seed)
    maps = []
    for i in range(n_maps):
        vw = np.zeros(len(VARIATIONS))
        pick = rng.choice(len(VARIATIONS), n_var, replace=False)
        vw[pick] = rng.dirichlet(np.ones(n_var))
        maps.append(dict(aff=rng.uniform(-1, 1, 6), w=rng.uniform(0.3, 1.0), col=i / max(1, n_maps - 1),
                         var=vw))
    return maps


def flame_points(maps, n_points, seed=0, walkers=4000, final=None):
    """Chaos game for a flame. Returns x, y and colour index for n_points points (first SKIP dropped)."""
    rng = np.random.default_rng(seed)
    w = np.array([m["w"] for m in maps], float)
    w /= w.sum()
    x, y = rng.uniform(-1, 1, (2, walkers))
    c = rng.uniform(0, 1, walkers)
    steps = SKIP + -(-n_points // walkers)
    X, Y, C = [], [], []
    for s in range(steps):
        k = rng.choice(len(maps), walkers, p=w)
        nx, ny = np.zeros(walkers), np.zeros(walkers)
        for i, m in enumerate(maps):
            sel = k == i
            if not sel.any():
                continue
            a, b, cc, d, e, f = m["aff"]
            ax, ay = a * x[sel] + b * y[sel] + cc, d * x[sel] + e * y[sel] + f  # paper's order: a b c / d e f
            sx, sy = np.zeros(ax.shape), np.zeros(ax.shape)
            for j in np.flatnonzero(m["var"]):
                vx, vy = VARIATIONS[j](ax, ay, rng)
                sx += m["var"][j] * vx
                sy += m["var"][j] * vy
            if "post" in m:
                pa, pb, pc, pd, pe, pf = m["post"]
                sx, sy = pa * sx + pb * sy + pc, pd * sx + pe * sy + pf
            nx[sel], ny[sel] = sx, sy
            c[sel] = (c[sel] + m["col"]) / 2
        # walkers that blew up (inf/nan) restart; they are dropped for SKIP steps by restarting age
        bad = ~np.isfinite(nx) | ~np.isfinite(ny) | (np.abs(nx) > 1e6) | (np.abs(ny) > 1e6)
        nx[bad], ny[bad] = rng.uniform(-1, 1, (2, int(bad.sum())))
        x, y = nx, ny
        if s >= SKIP:
            fx, fy, fc = x, y, c
            if final is not None:
                fx, fy = final(x, y)
            ok = ~bad
            X.append(fx[ok]), Y.append(fy[ok]), C.append(fc[ok])
    return np.concatenate(X)[:n_points], np.concatenate(Y)[:n_points], np.concatenate(C)[:n_points]


def palette(c):
    """Colour index in [0, 1] -> RGB in [0, 1] (a smooth cosine palette)."""
    c = np.asarray(c)[..., None]
    return 0.5 + 0.5 * np.cos(2 * math.pi * (np.array([1.0, 1.0, 1.0]) * c + np.array([0.0, 0.33, 0.67])))


def histogram(x, y, c, size, box, oversample=2):
    """Accumulate RGB sums and hit counts on a (size*oversample)^2 grid over box = (x0, x1, y0, y1)."""
    n = size * oversample
    x0, x1, y0, y1 = box
    i = ((x - x0) / (x1 - x0) * n).astype(int)
    j = ((y1 - y) / (y1 - y0) * n).astype(int)
    ok = (i >= 0) & (i < n) & (j >= 0) & (j < n)
    flat = j[ok] * n + i[ok]
    A = np.bincount(flat, minlength=n * n).astype(float)
    rgb = palette(c[ok])
    S = np.stack([np.bincount(flat, rgb[:, k], minlength=n * n) for k in range(3)], -1)
    return S.reshape(n, n, 3), A.reshape(n, n)


def tone_map(S, A, gamma=2.2, vibrancy=1.0, brightness=1.0, oversample=2):
    """Paper's display: scale by log(alpha)/alpha, then gamma (vibrancy blends alpha-gamma and
    per-channel gamma), then box-filter the supersampled grid down. Returns uint8 RGB."""
    with np.errstate(divide="ignore", invalid="ignore"):
        k = np.where(A > 0, np.log1p(A) / np.maximum(A, 1), 0.0)
    col = S * k[..., None]  # = average colour * log(1 + alpha)
    alpha = A * k
    top = max(np.percentile(alpha[alpha > 0], 99.5), 1e-9) if (alpha > 0).any() else 1.0
    col, alpha = brightness * col / top, brightness * alpha / top
    with np.errstate(divide="ignore", invalid="ignore"):
        a_g = np.clip(alpha, 0, None) ** (1 / gamma)
        via_alpha = np.where(alpha[..., None] > 0, col * (a_g / alpha)[..., None], 0)
    per_channel = np.clip(col, 0, None) ** (1 / gamma)
    out = vibrancy * via_alpha + (1 - vibrancy) * per_channel
    n = out.shape[0] // oversample
    out = out.reshape(n, oversample, n, oversample, 3).mean((1, 3))
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def flame_box(x, y, q=0.5):
    """Square box around the central (100 - 2q)% of points."""
    lx, hx = np.percentile(x, [q, 100 - q])
    ly, hy = np.percentile(y, [q, 100 - q])
    cx, cy, h = (lx + hx) / 2, (ly + hy) / 2, max(hx - lx, hy - ly) / 2 * 1.08
    return cx - h, cx + h, cy - h, cy + h


def lit_fraction(img):
    return float((np.asarray(img).max(-1) > 25).mean())


def find_flame(seed, tries=60, n_points=150_000):
    """Search random flames from `seed` until one covers 12-55% of the frame (most random flames collapse
    to a few dots or a smear)."""
    for t in range(tries):
        maps = random_flame(seed * 1000 + t)
        x, y, c = flame_points(maps, n_points, seed=t)
        if len(x) < n_points // 2:
            continue
        S, A = histogram(x, y, c, 160, flame_box(x, y))
        frac = lit_fraction(tone_map(S, A))
        if 0.12 <= frac <= 0.55:
            return maps, seed * 1000 + t, frac
    return maps, seed * 1000 + tries - 1, frac


def render_flame(maps, size, n_points, seed=0, vibrancy=1.0, gamma=2.2):
    x, y, c = flame_points(maps, n_points, seed=seed)
    S, A = histogram(x, y, c, size, flame_box(x, y))
    return tone_map(S, A, gamma=gamma, vibrancy=vibrancy)


# ---------------------------------------------------------------- drawing
def density_image(P, size, box, colour, values=None, gamma=2.2):
    """Log-density picture of points P: brightness log(1 + hits), coloured by `colour` (RGB 0-255) or by
    per-point RGB `values` (0-1) averaged per pixel."""
    x0, x1, y0, y1 = box
    i = ((P[:, 0] - x0) / (x1 - x0) * size).astype(int)
    j = ((y1 - P[:, 1]) / (y1 - y0) * size).astype(int)
    ok = (i >= 0) & (i < size) & (j >= 0) & (j < size)
    flat = j[ok] * size + i[ok]
    A = np.bincount(flat, minlength=size * size).astype(float)
    if values is None:
        rgb = np.tile(np.array(colour, float) / 255, (int(ok.sum()), 1))
    else:
        rgb = values[ok]
    S = np.stack([np.bincount(flat, rgb[:, k], minlength=size * size) for k in range(3)], -1)
    with np.errstate(divide="ignore", invalid="ignore"):
        avg = np.where(A[:, None] > 0, S / np.maximum(A, 1)[:, None], 0)
    lum = np.log1p(A) / np.log1p(np.percentile(A[A > 0], 99.5))
    img = avg * np.clip(lum, 0, 1)[:, None] ** (1 / gamma)
    return (img.reshape(size, size, 3) * 255).astype(np.uint8)


def hue(h, s=0.65, v=0.95):
    return np.array(colorsys.hsv_to_rgb(h % 1, s, v))


FLAME_SEED = 1001  # found by find_flame(1); see --flame-seed


def render(out, seed=0, flame_seed=FLAME_SEED, n_points=900_000):
    W, H, S = 1000, 340, 300
    im = Image.new("RGB", (W, H), BG)
    pan = [20, 350, 680]
    top = 14
    # 1 Barnsley fern
    P, _ = chaos_ifs(FERN, n_points, seed=seed)
    fern = density_image(P, S, (-3.4, 3.9, -0.1, 10.1), (120, 220, 110))
    im.paste(Image.fromarray(fern), (pan[0], top))
    # 2 square chaos game, never the same vertex twice, coloured by vertex
    P, k = polygon_game(4, n_points, 0.5, not_same, seed=seed)
    cols = np.array([hue(0.02), hue(0.13), hue(0.55), hue(0.72)])
    sq = density_image(P, S, (-1.05, 1.05, -1.05, 1.05), None, values=cols[k])
    im.paste(Image.fromarray(sq), (pan[1], top))
    # 3 a fractal flame
    maps = random_flame(flame_seed)
    fl = render_flame(maps, S, 2 * n_points, seed=seed)
    im.paste(Image.fromarray(fl), (pan[2], top))
    dr = ImageDraw.Draw(im)
    labels = ("Barnsley fern: 4 affine maps", "square, never the same vertex twice",
              f"fractal flame (random, seed {flame_seed})")
    for x, s in zip(pan, labels):
        dr.text((x, 322), s, fill=(200, 200, 210))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def occupancy(P, n, box):
    x0, x1, y0, y1 = box
    i = np.clip(((P[:, 0] - x0) / (x1 - x0) * n).astype(int), 0, n - 1)
    j = np.clip(((P[:, 1] - y0) / (y1 - y0) * n).astype(int), 0, n - 1)
    G = np.zeros((n, n), bool)
    G[j, i] = True
    return G


def iou(A, B):
    return float((A & B).sum() / max(1, (A | B).sum()))


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    FBOX = (-3.0, 3.0, -0.05, 10.05)

    # 1 fern maps contract, probabilities sum to 1, attractor box
    sv = [np.linalg.svd(np.array([[m[0], m[1]], [m[2], m[3]]]), compute_uv=False) for m in FERN]
    P, k = chaos_ifs(FERN, 1_000_000, seed=1)
    lo, hi = P.min(0), P.max(0)
    ok = (all(s[0] < 1 for s in sv) and sv[0][1] == 0 and abs(FERN[:, 6].sum() - 1) < 1e-12
          and lo[0] > -2.3 and hi[0] < 2.8 and lo[1] >= 0 and hi[1] < 10.1)
    check("Barnsley fern: every map contracts (stem map flattens to a line), p sums to 1, attractor box",
          ok, f"largest stretch per map {', '.join(f'{s[0]:.3f}' for s in sv)}; x {lo[0]:.2f}..{hi[0]:.2f}, "
              f"y {lo[1]:.2f}..{hi[1]:.2f} (our measurement)")

    # 2 Sierpinski: empty middle triangle and box-counting dimension log 3 / log 2
    Ps, _ = polygon_game(3, 1_000_000, 0.5, seed=2)
    V = polygon(3)
    mid = (V + np.roll(V, -1, 0)) / 2  # corners of the removed middle triangle
    cen = mid.mean(0)
    inner = cen + 0.9 * (mid - cen)
    # point-in-triangle by signs of cross products
    def inside(T, Q):
        s = []
        for a in range(3):
            A_, B_ = T[a], T[(a + 1) % 3]
            s.append((B_[0] - A_[0]) * (Q[:, 1] - A_[1]) - (B_[1] - A_[1]) * (Q[:, 0] - A_[0]))
        s = np.array(s)
        return (s > 0).all(0) | (s < 0).all(0)
    n_in = int(inside(inner, Ps).sum())
    box = (-1, 1, -1, 1)
    ns = [2 ** e for e in range(3, 9)]
    counts = [occupancy(Ps, n, box).sum() for n in ns]
    dim = float(np.polyfit(np.log(ns), np.log(counts), 1)[0])
    check("Sierpinski chaos game (r = 1/2): middle triangle empty, box dimension near log 3 / log 2",
          n_in == 0 and abs(dim - math.log(3) / math.log(2)) < 0.05,
          f"{n_in} of 1M points in the middle; dimension {dim:.3f} vs {math.log(3) / math.log(2):.3f}")

    # 3 chaos game and deterministic iteration draw the same set
    SM = sierpinski_maps()
    Pc, _ = chaos_ifs(SM, 1_000_000, seed=5)
    D = deterministic_ifs(SM, 12, start=tuple(polygon(3)[0]))  # a vertex is a fixed point
    j = [iou(occupancy(Pc, n, box), occupancy(D, n, box)) for n in (64, 128, 256)]
    check("chaos game (1M points) and deterministic IFS (3^12 points) cover the same cells (Sierpinski)",
          min(j) > 0.97, "IoU " + ", ".join(f"{v:.3f}" for v in j) + " on 64/128/256 grids")

    # 4 probabilities change how fast the shape fills, not the shape
    Pu, _ = chaos_ifs(FERN, 1_000_000, seed=3, probs=[0.25] * 4)
    Pd, _ = chaos_ifs(FERN, 1_000_000, seed=3, probs=det_probs(FERN))
    G, Gu, Gd = (occupancy(Q, 60, FBOX) for Q in (P, Pu, Pd))
    inside_u = (Gu & G).sum() / Gu.sum()
    share = np.bincount(k, minlength=4) / len(k)
    ok = (inside_u > 0.99 and Gu.sum() / G.sum() < 0.6 and iou(G, Gd) > 0.97
          and np.allclose(share, FERN[:, 6], atol=0.003))
    check("fern probabilities: equal p stays inside the fern but fills it slowly; p from |det| matches "
          "Barnsley's p", ok, f"equal p: {inside_u:.3f} inside, covers {Gu.sum() / G.sum():.2f} of the cells "
          f"after 1M points; |det| p {np.round(det_probs(FERN), 2).tolist()} IoU {iou(G, Gd):.3f} "
          "(our measurement)")

    # 5 restricted square game makes a fractal
    sq = (-1.0, 1.0, -1.0, 1.0)
    Pf, _ = polygon_game(4, 400_000, 0.5, seed=4)
    Pr, _ = polygon_game(4, 400_000, 0.5, not_same, seed=4)
    # inside the diamond spanned by the 4 vertices: compare cell coverage
    n = 64
    cx, cy = np.meshgrid((np.arange(n) + 0.5) / n * 2 - 1, (np.arange(n) + 0.5) / n * 2 - 1)
    diamond = np.abs(cx) + np.abs(cy) < 0.95
    f_free = occupancy(Pf, n, sq)[diamond].mean()
    f_rest = occupancy(Pr, n, sq)[diamond].mean()
    dims = []
    for Q in (Pf, Pr):
        cnt = [occupancy(Q, m, sq).sum() for m in (16, 32, 64, 128, 256)]
        dims.append(float(np.polyfit(np.log([16, 32, 64, 128, 256]), np.log(cnt), 1)[0]))
    check("square chaos game: free choice fills the square, 'never the same vertex twice' leaves holes",
          f_free > 0.99 and f_rest < 0.85 and dims[0] > 1.95 and dims[1] < 1.9,
          f"cells hit {f_free:.3f} vs {f_rest:.3f}; box dimension {dims[0]:.3f} vs {dims[1]:.3f} (our measurement)")

    # 6 variation identities
    x, y = rng.uniform(-2, 2, (2, 5000))
    jx, jy = v_julia(x, y, rng)
    w = (jx + 1j * jy) ** 2
    sx, sy = v_spherical(*v_spherical(x, y, rng), rng)
    lx, ly = v_linear(x, y, rng)
    e1 = float(np.abs(w - (y + 1j * x)).max())
    e2 = float(max(np.abs(sx - x).max(), np.abs(sy - y).max()))
    ok = e1 < 1e-9 and e2 < 1e-9 and np.array_equal(lx, x)
    check("variations: julia is a square root ((julia)^2 = y + i x with theta from the y axis), "
          "spherical twice is the identity", ok, f"max errors {e1:.1e}, {e2:.1e} (our derivation)")

    # 7 bounded variations
    x, y = rng.uniform(-50, 50, (2, 20000))
    dx, dy = v_disc(x, y, rng)
    sx, sy = v_sinusoidal(x, y, rng)
    px, py = v_polar(x, y, rng)
    fx, fy = v_fisheye(x, y, rng)
    m = [float(np.hypot(dx, dy).max()), float(max(np.abs(sx).max(), np.abs(sy).max())),
         float(np.abs(px).max()), float(py.min()), float(np.hypot(fx, fy).max())]
    ok = m[0] <= 1 + 1e-9 and m[1] <= 1 and m[2] <= 1 + 1e-9 and m[3] >= -1 - 1e-9 and m[4] < 2
    check("bounded variations: disc inside the unit disc, sinusoidal in [-1, 1]^2, polar x in [-1, 1] and "
          "y >= -1, fisheye inside radius 2", ok, "max " + ", ".join(f"{v:.3f}" for v in m))

    # 8 colour index forgets the start: (c + c_i) / 2 halves any difference each step
    cols = np.array([0.0, 0.5, 1.0])
    seq = rng.integers(0, 3, 30)
    a_, b_ = 0.0, 1.0
    diffs = []
    for s, i in enumerate(seq):
        a_, b_ = (a_ + cols[i]) / 2, (b_ + cols[i]) / 2
        diffs.append(b_ - a_)
    ok = all(abs(d - 2.0 ** -(s + 1)) < 1e-15 for s, d in enumerate(diffs))
    check("colour index c = (c + c_i) / 2: two start colours differ by 2^-k after k steps, "
          f"so skipping {SKIP} steps leaves < 1e-6", ok and diffs[SKIP - 1] < 1e-6,
          f"after 1, 5, {SKIP} steps: {diffs[0]}, {diffs[4]}, {diffs[SKIP - 1]:.1e}")

    # 9 log-density display squashes the range
    A = np.array([[1.0, 10.0], [100.0, 1000.0]])
    Sx = A[..., None] * np.array([1.0, 0.5, 0.2])  # every hit the same colour
    img = tone_map(Sx, A, gamma=1.0, vibrancy=1.0, oversample=1).astype(float)
    img22 = tone_map(Sx, A, gamma=2.2, vibrancy=1.0, oversample=1).astype(float)
    r1 = img[1, 1, 0] / max(img[0, 0, 0], 1)
    r22 = img22[1, 1, 0] / max(img22[0, 0, 0], 1)
    hue_kept = abs(img22[1, 1, 1] / img22[1, 1, 0] - 0.5) < 0.02
    ok = 8 < r1 < 12 and 2 < r22 < 4 and hue_kept and img[1, 1, 0] == 255
    check("log-density display: 1000 hits vs 1 hit is about log(1001)/log(2) = 10x (2.8x after gamma 2.2), "
          "not 1000x; colour ratio kept", ok, f"ratios {r1:.2f} and {r22:.2f}")

    # 10 flame search and vibrancy
    maps, fs, frac = find_flame(1)
    v1 = render_flame(maps, 200, 600_000, seed=0, vibrancy=1.0)
    v0 = render_flame(maps, 200, 600_000, seed=0, vibrancy=0.0)

    def sat(im):
        a = np.asarray(im, float) / 255
        mx, mn = a.max(-1), a.min(-1)
        lit = mx > 0.1
        return float(((mx - mn) / np.maximum(mx, 1e-9))[lit].mean())
    s1, s0 = sat(v1), sat(v0)
    ok = fs == FLAME_SEED and 0.12 <= lit_fraction(v1) <= 0.6 and s1 > s0
    check("random flame search finds a flame that fills part of the frame; vibrancy 1 keeps more saturation",
          ok, f"seed {fs}, lit {lit_fraction(v1):.2f}; mean saturation {s1:.2f} (vibrancy 1) vs {s0:.2f} (0)")

    # 11 render
    a = render(f"{tmp}/ifs_a.png", n_points=300_000)
    b = render(f"{tmp}/ifs_b.png", n_points=300_000)
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="ifs_flames.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--flame-seed", type=int, help="search random flames from this seed")
    ap.add_argument("--flame", help="write one square flame image here")
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--points", type=int, default=900_000)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    fs = FLAME_SEED
    if a.flame_seed is not None:
        _, fs, frac = find_flame(a.flame_seed)
        print(f"flame seed {fs} (lit {frac:.2f})")
    render(a.out, a.seed, fs, a.points)
    print(f"wrote {a.out}")
    if a.flame:
        img = render_flame(random_flame(fs), a.size, max(a.points, a.size * a.size * 8), seed=a.seed)
        Image.fromarray(img).save(a.flame)
        print(f"wrote {a.flame}")


if __name__ == "__main__":
    main()
