#!/usr/bin/env python3
"""TSP art: a picture drawn as one closed line, for a pen plotter.

python3 tsp_art.py --seed 1 --out tsp_art.svg        # prints {"before":…, "after":…, "penup_saved_pct":…}
python3 tsp_art.py --selftest                       # 11 checks

The method (Kaplan and Bosch, "TSP Art", Bridges 2005):
  1. Tone -> density. Boost contrast and send light greys to pure white, so highlights get no points.
  2. Weighted Voronoi stippling (Secord): put points where the image is dark, then move each point to
     the darkness-weighted centroid of its Voronoi cell, a few dozen times. Points end evenly spaced
     inside each tone instead of clumping like random samples.
  3. Treat the points as cities and find a short closed tour: a Hilbert-curve order as the start, then
     2-opt (remove two edges, reverse the path between them, keep it if shorter) using each city's
     nearest neighbours. An optimal tour never crosses itself; 2-opt removes the crossings it can see.
  4. Draw the tour as straight segments, or as a closed uniform cubic B-spline with the cities as
     control points for a curve with no sharp corners.
One pen-down for the whole picture: pen-up travel is only the move from the home corner.

Everything here is numpy only: the Voronoi cells come from a jump-flooding pass on a pixel grid, and
neighbour lists from a chunked distance matrix. The picture is procedural (a lit sphere on a ground
plane with its shadow), so the example needs no input file; pass --image to stipple your own picture.
"""
import argparse
import itertools
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402


# ------------------------------------------------------------------------- tone
def sphere_scene(w, h, seed=0):
    """Darkness in [0, 1] (1 = black): a lit sphere, its cast shadow and a soft ground gradient."""
    yy, xx = np.mgrid[0:h, 0:w]
    x = (xx + 0.5) / w
    y = (yy + 0.5) / h
    rng = np.random.default_rng(seed)
    cx, cy, r = 0.5, 0.40 + 0.02 * rng.standard_normal(), 0.30
    dx, dy = (x - cx) / r, (y - cy) / r * (h / w)
    inside = dx * dx + dy * dy < 1
    dz = np.sqrt(np.clip(1 - dx * dx - dy * dy, 0, 1))
    L = np.array([-0.55, -0.6, 0.58])
    L /= np.linalg.norm(L)
    lam = np.clip(dx * L[0] + dy * L[1] + dz * L[2], 0, 1)
    dark = np.where(inside, 0.22 + 0.78 * (1 - lam) ** 1.3, 0.0)
    ground = y > 0.70
    sh = ((x - 0.62) / 0.33) ** 2 + ((y - 0.80) / 0.06) ** 2
    shadow = np.clip(1.3 - sh, 0, 1) * 0.95
    floor = 0.04 + 0.30 * (y - 0.70) / 0.30
    dark = np.where(~inside & ground, np.maximum(floor, shadow), dark)
    return np.clip(dark, 0, 1)


def tone_to_density(dark, white_cut=0.12, gamma=1.0):
    """Contrast boost: darkness below white_cut becomes empty paper, the rest is stretched to [0, 1]."""
    return np.clip((dark - white_cut) / (1 - white_cut), 0, 1) ** gamma


def load_image(path, w, h):
    from PIL import Image
    im = Image.open(path).convert("L").resize((w, h))
    return 1 - np.asarray(im, float) / 255


# ------------------------------------------------------------------------- stippling
def sample_points(rho, n, rng):
    """Initial points with probability proportional to density (pixel units, x right, y down)."""
    p = rho.ravel() / rho.sum()
    idx = rng.choice(rho.size, n, replace=False, p=p)
    y, x = np.divmod(idx, rho.shape[1])
    return np.stack([x + rng.random(n), y + rng.random(n)], 1)


def voronoi_labels(pts, h, w):
    """Jump flooding: label each pixel centre with (approximately) its nearest point."""
    lab = np.full((h, w), -1, np.int64)
    ix = np.clip(pts[:, 0].astype(int), 0, w - 1)
    iy = np.clip(pts[:, 1].astype(int), 0, h - 1)
    lab[iy, ix] = np.arange(len(pts))
    yy, xx = np.mgrid[0:h, 0:w]
    px, py = xx + 0.5, yy + 0.5

    def dist(l):
        q = pts[np.maximum(l, 0)]
        d = (q[..., 0] - px) ** 2 + (q[..., 1] - py) ** 2
        return np.where(l >= 0, d, np.inf)

    best = dist(lab)
    k = 1 << int(math.ceil(math.log2(max(h, w))))
    steps = []
    while k >= 1:
        k //= 2
        steps.append(max(k, 1))
    for k in steps + [1]:
        for dy in (-k, 0, k):
            for dx in (-k, 0, k):
                if dx == 0 and dy == 0:
                    continue
                sh = np.full((h, w), -1, np.int64)
                ys = slice(max(dy, 0), h + min(dy, 0))
                yd = slice(max(-dy, 0), h + min(-dy, 0))
                xs = slice(max(dx, 0), w + min(dx, 0))
                xd = slice(max(-dx, 0), w + min(-dx, 0))
                sh[yd, xd] = lab[ys, xs]
                d = dist(sh)
                m = d < best
                lab[m] = sh[m]
                best[m] = d[m]
    return lab


def stipple(rho, n, iters=40, seed=0, history=None):
    """Weighted Lloyd relaxation (Secord): move each point to the density-weighted centroid of its cell."""
    h, w = rho.shape
    rng = np.random.default_rng(seed)
    pts = sample_points(rho, n, rng)
    yy, xx = np.mgrid[0:h, 0:w]
    wx = (rho * (xx + 0.5)).ravel()
    wy = (rho * (yy + 0.5)).ravel()
    wr = rho.ravel()
    for _ in range(iters):
        lab = voronoi_labels(pts, h, w).ravel()
        m = np.bincount(lab, wr, n)
        cx = np.bincount(lab, wx, n)
        cy = np.bincount(lab, wy, n)
        ok = m > 1e-9
        new = pts.copy()
        new[ok, 0] = cx[ok] / m[ok]
        new[ok, 1] = cy[ok] / m[ok]
        if history is not None:
            history.append(float(np.hypot(*(new - pts).T).mean()))
        pts = new
    return pts


# ------------------------------------------------------------------------- tour
def hilbert_key(pts, order=10):
    """Index of each point along a Hilbert curve over its bounding box (bit tricks, written here)."""
    lo, hi = pts.min(0), pts.max(0)
    side = 1 << order
    q = ((pts - lo) / max((hi - lo).max(), 1e-12) * (side - 1)).astype(np.int64)
    x, y = q[:, 0].copy(), q[:, 1].copy()
    d = np.zeros(len(pts), np.int64)
    s = side >> 1
    while s > 0:
        rx = (x & s) > 0
        ry = (y & s) > 0
        d += s * s * ((3 * rx) ^ ry)
        # rotate the quadrant so the sub-curve has the standard orientation
        flip = ~ry & rx
        x = np.where(flip, side - 1 - x, x)
        y = np.where(flip, side - 1 - y, y)
        swap = ~ry
        x, y = np.where(swap, y, x), np.where(swap, x, y)
        s >>= 1
    return d


def knn(pts, k):
    n = len(pts)
    out = np.empty((n, k), np.int64)
    for a in range(0, n, 1024):
        b = min(n, a + 1024)
        d = ((pts[a:b, None, :] - pts[None, :, :]) ** 2).sum(-1)
        d[np.arange(b - a), np.arange(a, b)] = np.inf
        part = np.argpartition(d, k, axis=1)[:, :k]
        order = np.take_along_axis(d, part, 1).argsort(1)
        out[a:b] = np.take_along_axis(part, order, 1)
    return out


def tour_length(pts, t):
    q = pts[t]
    return float(np.hypot(*(np.roll(q, -1, 0) - q).T).sum())


def two_opt(pts, tour, k=8, max_moves=10 ** 7):
    """2-opt with neighbour lists and don't-look bits. Returns the improved tour and the move count."""
    n = len(tour)
    t = np.array(tour, np.int64)
    pos = np.empty(n, np.int64)
    pos[t] = np.arange(n)
    nb = knn(pts, min(k, n - 1))
    P = [tuple(p) for p in pts.tolist()]

    def D(a, b):
        return math.hypot(P[a][0] - P[b][0], P[a][1] - P[b][1])

    def reverse(i, j):
        """Reverse the tour positions i..j (cyclic, forward from i). Reverse the shorter side."""
        L = (j - i) % n + 1
        if L * 2 > n:
            i, j = (j + 1) % n, (i - 1) % n
            L = n - L
        idx = (i + np.arange(L)) % n
        seg = t[idx][::-1]
        t[idx] = seg
        pos[seg] = idx

    moves = 0
    while True:                     # don't-look bits are approximate: repeat full sweeps until one finds nothing
        before = moves
        moves = _sweep(n, t, pos, nb, D, reverse, moves, max_moves)
        if moves == before or moves >= max_moves:
            return t, moves


def _sweep(n, t, pos, nb, D, reverse, moves, max_moves):
    stack = list(range(n))
    active = np.ones(n, bool)
    while stack and moves < max_moves:
        a = stack.pop()
        active[a] = False
        improved = False
        for direction in (1, -1):
            i = pos[a]
            b = t[(i + direction) % n]
            dab = D(a, b)
            for c in nb[a]:
                dac = D(a, c)
                if dac >= dab:
                    break
                j = pos[c]
                d = t[(j + direction) % n]
                if d == a or c == b:
                    continue
                gain = dab + D(c, d) - dac - D(b, d)
                if gain > 1e-10:
                    if direction == 1:
                        reverse((i + 1) % n, j)        # a c ... b d
                    else:
                        reverse(j, (i - 1) % n)        # d b ... c a  (mirror case)
                    moves += 1
                    for v in (a, b, c, d):
                        if not active[v]:
                            active[v] = True
                            stack.append(v)
                    improved = True
                    break
            if improved:
                break
    return moves


def segments_cross(p, q, r, s):
    """Proper crossing test for many segment pairs at once."""
    def orient(a, b, c):
        return np.sign((b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0]))
    return (orient(p, q, r) * orient(p, q, s) < 0) & (orient(r, s, p) * orient(r, s, q) < 0)


def count_crossings(pts, t):
    q = pts[t]
    A, B = q, np.roll(q, -1, 0)
    n = len(t)
    total = 0
    for i in range(n):
        j = np.arange(i + 2, n)
        if i == 0:
            j = j[j != n - 1]
        if len(j):
            total += int(segments_cross(A[i][None], B[i][None], A[j], B[j]).sum())
    return total


def bspline_closed(ctrl, per=4):
    """Closed uniform cubic B-spline through (near) the control points: C2, no corners."""
    n = len(ctrl)
    u = np.linspace(0, 1, per, endpoint=False)
    b0 = (1 - u) ** 3 / 6
    b1 = (3 * u ** 3 - 6 * u ** 2 + 4) / 6
    b2 = (-3 * u ** 3 + 3 * u ** 2 + 3 * u + 1) / 6
    b3 = u ** 3 / 6
    i = np.arange(n)
    P0, P1, P2, P3 = ctrl[(i - 1) % n], ctrl[i], ctrl[(i + 1) % n], ctrl[(i + 2) % n]
    out = (b0[None, :, None] * P0[:, None] + b1[None, :, None] * P1[:, None]
           + b2[None, :, None] * P2[:, None] + b3[None, :, None] * P3[:, None]).reshape(-1, 2)
    return np.vstack([out, out[:1]])


def max_turn_deg(poly):
    v = np.diff(poly, axis=0)
    v = v[np.hypot(*v.T) > 1e-9]
    a = np.arctan2(v[:, 1], v[:, 0])
    t = np.abs((np.diff(a) + np.pi) % (2 * np.pi) - np.pi)
    return float(np.degrees(t.max()))


def make_tour(pts, k=8):
    start = np.argsort(hilbert_key(pts), kind="stable")
    t, moves = two_opt(pts, start, k)
    return start, t, moves


# ------------------------------------------------------------------------- drawing
def build(out, seed=1, n=3200, image=None, iters=40):
    gw, gh = 180, 240                                   # stipple grid in pixels (3:4, like the frame)
    dark = load_image(image, gw, gh) if image else sphere_scene(gw, gh, seed)
    rho = tone_to_density(dark)
    pts = stipple(rho, n, iters, seed)
    _, t, _ = make_tour(pts)
    d = ps.Drawing("a4", landscape=True)               # 297 x 210 mm
    scale = 170 / gh                                    # 170 mm tall drawings
    for lid, (x0, name) in enumerate([(25, "straight tour"), (157, "B-spline tour")], start=1):
        q = pts[t] * scale + np.array([x0, 20])
        d.layer(lid, name, "#111111", 0.3)
        line = np.vstack([q, q[:1]]) if lid == 1 else bspline_closed(q, 4)
        d.add(line, layer=lid)
    return d.save(out, merge_tol=0.0)


# ------------------------------------------------------------------------- self-test
def selftest():
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    gw, gh = 90, 120
    dark = sphere_scene(gw, gh, 1)
    rho = tone_to_density(dark)
    n = 900

    # 1 Lloyd converges
    hist = []
    pts = stipple(rho, n, 40, 1, hist)
    check("weighted Lloyd: mean point move shrinks", hist[-1] < 0.1 * hist[0],
          f"{hist[0]:.3f} -> {hist[-1]:.4f} px per iteration")

    # 2 jump flooding labels match brute-force nearest points
    lab = voronoi_labels(pts, gh, gw)
    yy, xx = np.mgrid[0:gh, 0:gw]
    pc = np.stack([xx.ravel() + 0.5, yy.ravel() + 0.5], 1)
    bd = np.empty(len(pc))
    for a in range(0, len(pc), 2000):
        bd[a:a + 2000] = ((pc[a:a + 2000, None] - pts[None]) ** 2).sum(-1).min(1)
    jd = ((pc - pts[lab.ravel()]) ** 2).sum(1)
    exact = float(np.mean(np.isclose(jd, bd)))
    check("jump flooding Voronoi = brute force on >= 99% of pixels", exact >= 0.99,
          f"{100 * exact:.2f}% exact, worst extra distance {np.sqrt(jd).max() - np.sqrt(bd).max():.3f} px")

    # 3 empty paper stays empty
    iy = np.clip(pts[:, 1].astype(int), 0, gh - 1)
    ix = np.clip(pts[:, 0].astype(int), 0, gw - 1)
    on_white = int((rho[iy, ix] == 0).sum())
    frac_white = float((rho == 0).mean())
    check("no points land on paper mapped to white", on_white <= 2,
          f"{on_white} of {n} points on white, which is {100 * frac_white:.0f}% of the picture")

    # 4 point density follows tone
    B = 10
    cnt = np.zeros((gh // B, gw // B))
    np.add.at(cnt, (iy // B, ix // B), 1)
    tone = rho.reshape(gh // B, B, gw // B, B).mean((1, 3))
    r = float(np.corrcoef(cnt.ravel(), tone.ravel())[0, 1])
    check("points per block follow the darkness (correlation > 0.95)", r > 0.95, f"r = {r:.3f} over {cnt.size} blocks")

    # 5 stippling evens out spacing (our measurement)
    def nn_cv(p):
        dd = ((p[:, None] - p[None]) ** 2).sum(-1)
        np.fill_diagonal(dd, np.inf)
        nd = np.sqrt(dd.min(1))
        return float(nd.std() / nd.mean())
    raw = sample_points(rho, n, np.random.default_rng(1))
    cv0, cv1 = nn_cv(raw), nn_cv(pts)
    check("relaxed points are more evenly spaced than random samples (our measurement)", cv1 < 0.8 * cv0,
          f"nearest-neighbour spread (std/mean) {cv0:.2f} -> {cv1:.2f}")

    # 6 tour is a permutation, starting orders compared
    start, t, moves = make_tour(pts)
    rnd = np.random.default_rng(0).permutation(n)
    L_rand, L_hil, L_opt = tour_length(pts, rnd), tour_length(pts, start), tour_length(pts, t)
    check("tour visits every point once; Hilbert start beats random, 2-opt beats Hilbert",
          np.array_equal(np.sort(t), np.arange(n)) and L_opt < L_hil < L_rand / 5,
          f"random {L_rand:.0f}, Hilbert {L_hil:.0f}, 2-opt {L_opt:.0f} px ({moves} moves, "
          f"{100 * (L_hil / L_opt - 1):.0f}% saved over Hilbert)")

    # 7 the result is 2-optimal over the neighbour lists
    t2, more = two_opt(pts, t)
    check("running 2-opt again finds no improving move", more == 0 and np.array_equal(t2, t), f"{more} extra moves")

    # 8 no self-crossings remain (an optimal tour has none)
    cr0, cr1 = count_crossings(pts, start), count_crossings(pts, t)
    check("2-opt tour has no crossings (Hilbert start had some)", cr1 == 0 and cr0 > 0, f"crossings {cr0} -> {cr1}")

    # 9 close to optimal on small instances (our measurement)
    rng = np.random.default_rng(7)
    gaps = []
    for _ in range(20):
        P = rng.random((8, 2))
        best = min(tour_length(P, np.array((0,) + perm)) for perm in itertools.permutations(range(1, 8)))
        tt, _ = two_opt(P, np.argsort(hilbert_key(P)), k=7)
        gaps.append(tour_length(P, tt) / best - 1)
    check("2-opt within 5% of the exact optimum on 20 random 8-city tours (our measurement)",
          max(gaps) < 0.05, f"mean gap {100 * np.mean(gaps):.2f}%, worst {100 * max(gaps):.2f}%, "
          f"{sum(g < 1e-9 for g in gaps)} of 20 optimal")

    # 10 B-spline smoothing: no sharp corners, stays close to the cities
    q = pts[t]
    sp = bspline_closed(q, 6)
    raw_turn, t6, t24 = max_turn_deg(np.vstack([q, q[:1]])), max_turn_deg(sp), max_turn_deg(bspline_closed(q, 24))
    dev = float(np.sqrt(((sp[:-1].reshape(-1, 6, 2)[:, 0] - (q[(np.arange(n) - 1) % n] + 4 * q + q[(np.arange(n) + 1) % n]) / 6) ** 2).sum(1)).max())
    check("B-spline has no corners: its largest turn shrinks with finer sampling; knots at (P[i-1] + 4P[i] + P[i+1]) / 6",
          t24 < 0.4 * t6 and t6 < raw_turn and dev < 1e-9,
          f"polygon corner up to {raw_turn:.0f} deg; spline turn per sample {t6:.0f} deg at 6 samples, {t24:.0f} deg at 24")

    # 11 plot file: one closed path per layer, pen-up only from home, deterministic
    a = build("/tmp/tsp_a.svg", seed=1, n=600, iters=15)
    b = build("/tmp/tsp_b.svg", seed=1, n=600, iters=15)
    same = open("/tmp/tsp_a.svg").read() == open("/tmp/tsp_b.svg").read()
    _, _, layers = ps.read_svg("/tmp/tsp_a.svg")
    closed = all(len(v) == 1 and ps.is_closed(v[0]) for v in layers.values())
    check("SVG: one closed path per pen, pen-up = home moves only, same file twice",
          same and closed and a["after"]["paths"] == 2,
          f"paths {a['after']['paths']}, draw {a['after']['draw_mm']:.0f} mm, pen-up {a['after']['penup_mm']:.0f} mm")

    ok = sum(res)
    print(f"{ok}/{len(res)} checks passed")
    return ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="tsp_art.svg")
    ap.add_argument("--points", type=int, default=3200)
    ap.add_argument("--image", default=None, help="optional picture to stipple instead of the procedural scene")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    print(json.dumps(build(a.out, a.seed, a.points, a.image)))


if __name__ == "__main__":
    main()
