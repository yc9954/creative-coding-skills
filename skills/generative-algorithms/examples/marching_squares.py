#!/usr/bin/env python3
"""Marching squares: contour lines (isolines) of any 2D field, as joined polylines.

Sample a field on a grid. For each 2x2 cell, mark the corners above the level, read them as a 4-bit
index (top-left is the high bit, then clockwise), and draw the segment that the index selects. Put each
end on its cell edge by linear interpolation between the two corner values, not at the midpoint.
Two cases (index 5 and 10, diagonal corners above) are saddles: average the four corners to decide
whether the centre is inside, and connect the ends to match.

Here the table is not typed in: an edge is crossed when its two corners are on different sides, so a
cell crosses exactly 2 edges (one segment) or 4 (a saddle, two segments). Ends are keyed by the grid
edge they lie on, so neighbouring cells share the exact same point and joining segments into
polylines and closed loops is a lookup, not a float comparison.

Uses: topographic contour maps and plotter line art from any height field, metaball outlines
(Jamie Wong: f = sum r_i^2 / d_i^2, outline at f = 1), outlines of SDFs, isobars on data.

Facts this file checks (Wikipedia 'Marching squares', Jamie Wong 'Metaballs and Marching Squares';
marked lines are our measurement):
  - 16 cases from 4 corner bits; linear interpolation along edges; centre average for the saddles.
  - on a circle, interpolated ends lie far closer to the true curve than midpoints (our measurement).
  - every crossed interior edge is shared by two cells, so closed contours have as many segments as
    crossed edges, and joining gives closed loops.
  - metaballs: the outline is the level f = 1; two balls split into two loops when far apart and merge
    into one when close.

  python3 marching_squares.py --out contours.png
  python3 marching_squares.py --selftest      # 11 checks

Written from those two pages; no code copied.
"""
import argparse
import colorsys
import math
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- core
def edge_points(F, level):
    """Crossing points on every horizontal edge (between F[i, j] and F[i, j+1]) and vertical edge
    (between F[i, j] and F[i+1, j]). Coordinates are (x = column, y = row); NaN where not crossed."""
    above = F >= level
    with np.errstate(divide="ignore", invalid="ignore"):
        th = (level - F[:, :-1]) / (F[:, 1:] - F[:, :-1])
        tv = (level - F[:-1, :]) / (F[1:, :] - F[:-1, :])
    ch = above[:, :-1] != above[:, 1:]
    cv = above[:-1, :] != above[1:, :]
    ii, jj = np.mgrid[0:F.shape[0], 0:F.shape[1] - 1]
    hx = np.where(ch, jj + th, np.nan)
    hy = np.where(ch, ii.astype(float), np.nan)
    ii, jj = np.mgrid[0:F.shape[0] - 1, 0:F.shape[1]]
    vx = np.where(cv, jj.astype(float), np.nan)
    vy = np.where(cv, ii + tv, np.nan)
    return above, (hx, hy, ch), (vx, vy, cv)


def cell_index(above):
    """4-bit case per cell: top-left 8, top-right 4, bottom-right 2, bottom-left 1 (clockwise from TL)."""
    a = above.astype(np.int64)
    return 8 * a[:-1, :-1] + 4 * a[:-1, 1:] + 2 * a[1:, 1:] + a[1:, :-1]


def segments(F, level, saddle="centre", mid=False):
    """Return segments as pairs of edge ids. Edge id: ('h', i, j) top/bottom edges, ('v', i, j) sides.
    Also returns a dict id -> point. saddle: 'centre' (average rule), 'join' or 'split' (fixed)."""
    above, (hx, hy, ch), (vx, vy, cv) = edge_points(F, level)
    if mid:
        hx = np.where(ch, np.floor(np.nan_to_num(hx)) + 0.5, np.nan)
        vy = np.where(cv, np.floor(np.nan_to_num(vy)) + 0.5, np.nan)
    idx = cell_index(above)
    H, W = idx.shape
    # per cell, the four edges: top (h i j), right (v i j+1), bottom (h i+1 j), left (v i j)
    crossed = np.stack([ch[:-1, :], cv[:, 1:], ch[1:, :], cv[:, :-1]], -1)
    ncross = crossed.sum(-1)
    ids = []
    # ordinary cells: the two crossed edges
    ci, cj = np.nonzero(ncross == 2)
    which = np.argsort(~crossed[ci, cj], axis=1, kind="stable")[:, :2]
    names = [lambda i, j: ("h", i, j), lambda i, j: ("v", i, j + 1), lambda i, j: ("h", i + 1, j), lambda i, j: ("v", i, j)]
    for i, j, (e0, e1) in zip(ci.tolist(), cj.tolist(), which.tolist()):
        ids.append((names[e0](i, j), names[e1](i, j)))
    # saddles: index 5 (TR and BL above) or 10 (TL and BR above)
    si, sj = np.nonzero(ncross == 4)
    centre = (F[:-1, :-1] + F[:-1, 1:] + F[1:, 1:] + F[1:, :-1]) / 4 >= level
    for i, j in zip(si.tolist(), sj.tolist()):
        c = {"centre": bool(centre[i, j]), "join": True, "split": False}[saddle]
        T, R, B, L = names[0](i, j), names[1](i, j), names[2](i, j), names[3](i, j)
        if idx[i, j] == 5:
            pair = [(L, T), (R, B)] if c else [(T, R), (B, L)]      # centre above: cut off TL and BR
        else:
            pair = [(T, R), (L, B)] if c else [(L, T), (R, B)]      # centre above: cut off TR and BL
        ids.extend(pair)
    pts = {}
    for e in {e for s in ids for e in s}:
        k, i, j = e
        pts[e] = (hx[i, j], hy[i, j]) if k == "h" else (vx[i, j], vy[i, j])
    return ids, pts


def join(ids):
    """Chain segments (pairs of edge ids) into polylines. Returns lists of edge ids; closed loops repeat
    their first id at the end."""
    adj = {}
    for a, b in ids:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen = set()
    lines = []
    starts = [e for e, n in adj.items() if len(n) == 1] + list(adj)      # open ends first
    for s in starts:
        if s in seen:
            continue
        line = [s]
        seen.add(s)
        prev, cur = None, s
        while True:
            nxt = [n for n in adj[cur] if n != prev and (n not in seen or (n == s and len(line) > 2))]
            if not nxt:
                break
            n = nxt[0]
            line.append(n)
            if n == s:
                break
            seen.add(n)
            prev, cur = cur, n
        lines.append(line)
    return lines


def contours(F, level, **kw):
    ids, pts = segments(F, level, **kw)
    return [np.array([pts[e] for e in line]) for line in join(ids)]


def shoelace(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))


# ---------------------------------------------------------------- fields
def metaball_field(w, h, balls, scale=1.0):
    yy, xx = np.mgrid[0:h, 0:w] * scale
    f = np.zeros((h, w))
    for x, y, r in balls:
        f += r * r / np.maximum((xx - x) ** 2 + (yy - y) ** 2, 1e-9)
    return f


def terrain(w, h, seed=0, octaves=6):
    """Smooth height field from summed random plane waves (a cheap fBm stand-in)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w] / max(w, h)
    z = np.zeros((h, w))
    for o in range(octaves):
        f = 2.5 * 2 ** o
        for _ in range(4):
            a = rng.uniform(0, 2 * np.pi)
            z += np.cos(2 * np.pi * f * (xx * np.cos(a) + yy * np.sin(a)) + rng.uniform(0, 2 * np.pi)) / 2 ** o
    z -= z.min()
    return z / z.max()


# ---------------------------------------------------------------- render
def hsv(h, s, v):
    return tuple(int(255 * c) for c in colorsys.hsv_to_rgb(h % 1, s, v))


def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    hue = (0.08 + 0.21 * seed) % 1
    S = 300
    # 1: topographic map, 18 levels, index contour every 5th
    n = 151
    Z = terrain(n, n, seed)
    k = (S - 1) / (n - 1)
    # hypsometric fill: colour each pixel by its band
    up = np.asarray(Image.fromarray((Z * 255).astype(np.uint8)).resize((S, S), Image.BILINEAR), float) / 255
    band = np.floor(up * 18) / 18
    rgb = np.zeros((S, S, 3))
    for c in range(3):
        lo, hi = np.array(hsv(hue + 0.45, 0.35, 0.22)), np.array(hsv(hue, 0.45, 0.55))
        rgb[..., c] = lo[c] + (hi[c] - lo[c]) * band
    im.paste(Image.fromarray(rgb.astype(np.uint8)), (20, 10))
    for L in range(1, 18):
        col = (235, 230, 215) if L % 5 == 0 else (150, 150, 140)
        for P in contours(Z, L / 18):
            d.line([(20 + x * k, 10 + y * k) for x, y in P], fill=col, width=2 if L % 5 == 0 else 1)
    # 2: metaballs, nested levels
    rng = np.random.default_rng(seed + 3)
    balls = [(rng.uniform(25, 75), rng.uniform(25, 75), rng.uniform(6, 11)) for _ in range(7)]
    M = metaball_field(101, 101, balls)
    k = (S - 1) / 100
    for t, L in enumerate([0.35, 0.5, 0.7, 1.0, 1.4, 2.0, 3.0]):
        col = hsv(hue + 0.55 + 0.05 * t, 0.6, 0.45 + 0.08 * t)
        for P in contours(M, L):
            d.line([(350 + x * k, 10 + y * k) for x, y in P], fill=col, width=3 if L == 1.0 else 1)
    # 3: how it works: coarse grid, corner states, midpoint vs interpolated outline
    g = 13
    xs = np.linspace(0, 100, g)
    MC = metaball_field(g, g, balls, scale=100 / (g - 1))
    k = (S - 1) / (g - 1)
    ox, oy = 680, 10
    for i in range(g):
        d.line([(ox, oy + i * k), (ox + S - 1, oy + i * k)], fill=(40, 42, 52))
        d.line([(ox + i * k, oy), (ox + i * k, oy + S - 1)], fill=(40, 42, 52))
    for P in contours(MC, 1.0, mid=True):
        d.line([(ox + x * k, oy + y * k) for x, y in P], fill=(120, 120, 130), width=1)
    for P in contours(MC, 1.0):
        d.line([(ox + x * k, oy + y * k) for x, y in P], fill=hsv(hue + 0.6, 0.6, 1.0), width=2)
    for i in range(g):
        for j in range(g):
            on = MC[i, j] >= 1
            r = 3 if on else 2
            d.ellipse([ox + j * k - r, oy + i * k - r, ox + j * k + r, oy + i * k + r],
                      fill=(240, 220, 120) if on else (70, 72, 85))
    _ = xs
    lab = (200, 200, 210)
    d.text((20, 324), "topographic contours of a height field", fill=lab)
    d.text((350, 324), "metaballs: levels of sum r^2/d^2 (bold f = 1)", fill=lab)
    d.text((680, 324), "13x13 grid: midpoints (grey) vs interpolated", fill=lab)
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 the 16-case table
    seen = {}
    for c in range(16):
        bits = [(c >> 3) & 1, (c >> 2) & 1, (c >> 1) & 1, c & 1]       # TL TR BR BL
        F = np.array([[bits[0], bits[1]], [bits[3], bits[2]]], float)
        ids, _ = segments(F, 0.5)
        seen[c] = len(ids)
    ok = seen[0] == seen[15] == 0 and seen[5] == seen[10] == 2 and all(seen[c] == 1 for c in range(16) if c not in (0, 5, 10, 15))
    check("16 cases: 0 and 15 empty, 5 and 10 two segments, the other 12 one segment", ok,
          "".join(str(seen[c]) for c in range(16)))

    # 2 circle: interpolated ends lie near the true circle, midpoints don't (our measurement)
    n, r = 41, 13.3
    yy, xx = np.mgrid[0:n, 0:n]
    F = np.hypot(xx - 20.2, yy - 19.7)
    Pi = contours(F, r)
    Pm = contours(F, r, mid=True)
    ei = np.abs(np.hypot(Pi[0][:, 0] - 20.2, Pi[0][:, 1] - 19.7) - r).max()
    em = np.abs(np.hypot(Pm[0][:, 0] - 20.2, Pm[0][:, 1] - 19.7) - r).max()
    check("circle: interpolated ends within 0.01 cell, midpoints up to 0.5 (our measurement)",
          len(Pi) == 1 and ei < 0.01 and em > 20 * ei, f"max radial error {ei:.4f} vs {em:.3f} cells")

    # 3 area and length of the contour polygon
    A = abs(shoelace(Pi[0]))
    Lc = float(np.hypot(*np.diff(Pi[0], axis=0).T).sum())
    Lm = float(np.hypot(*np.diff(Pm[0], axis=0).T).sum())
    check("circle contour: area within 0.2% of pi r^2, length within 0.2% of 2 pi r",
          abs(A / (math.pi * r * r) - 1) < 0.002 and abs(Lc / (2 * math.pi * r) - 1) < 0.002,
          f"area {A:.2f} vs {math.pi * r * r:.2f}, length {Lc:.3f} vs {2 * math.pi * r:.3f} (midpoints: {Lm:.3f})")

    # 4 topology: closed loops, segments = crossed edges
    Z = terrain(121, 121, 2)
    Zp = np.pad(Z, 1, constant_values=-1)                 # border below every level: all loops close
    ok, info = True, []
    for L in (0.3, 0.5, 0.7):
        ids, pts = segments(Zp, L)
        lines = join(ids)
        closed = all(line[0] == line[-1] for line in lines)
        ok &= closed and len(ids) == len(pts)
        info.append(f"{L}: {len(lines)} loops, {len(ids)} segments")
    check("padded field: every contour is a closed loop; segments = crossed edges", ok, "; ".join(info))

    # 5 fill the loops (even-odd) and compare with the thresholded field
    S = 4
    u = (np.arange((Zp.shape[0] - 1) * S) + 0.5) / S          # pixel centres in grid units
    i0 = np.minimum(u.astype(int), Zp.shape[0] - 2)
    fr = u - i0
    Zr = Zp[i0] * (1 - fr)[:, None] + Zp[i0 + 1] * fr[:, None]            # bilinear, rows then columns
    Zb = Zr[:, i0] * (1 - fr)[None, :] + Zr[:, i0 + 1] * fr[None, :]
    mask_true = Zb >= 0.5
    acc = np.zeros(mask_true.shape, bool)
    for P in contours(Zp, 0.5):
        m = Image.new("1", (mask_true.shape[1], mask_true.shape[0]), 0)
        ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in P], fill=1)
        acc ^= np.asarray(m, bool)
    inter = np.logical_and(acc, mask_true).sum()
    iou = inter / np.logical_or(acc, mask_true).sum()
    check("even-odd fill of the loops matches the thresholded field (IoU > 0.97, our measurement)", iou > 0.97, f"IoU {iou:.4f}")

    # 6 nested levels never cross (contours of one field at two levels share no point)
    a = {tuple(np.round(p, 9)) for P in contours(Zp, 0.5) for p in P}
    b = {tuple(np.round(p, 9)) for P in contours(Zp, 0.52) for p in P}
    check("levels 0.50 and 0.52 share no point", len(a & b) == 0, f"{len(a)} and {len(b)} points")

    # 7 metaballs: the outline is f = 1, two balls split then merge
    balls = [(30.0, 40.0, 8.0), (60.0, 40.0, 8.0)]
    M = metaball_field(91, 81, balls)
    P = contours(M, 1.0)
    pts = np.vstack(P)
    f_on = sum(r * r / ((pts[:, 0] - x) ** 2 + (pts[:, 1] - y) ** 2) for x, y, r in balls)
    counts = []
    for gap in (30, 24, 20, 16, 12):
        Mg = metaball_field(91, 81, [(45 - gap / 2, 40, 8), (45 + gap / 2, 40, 8)])
        counts.append(len(contours(Mg, 1.0)))
    # two equal balls: along the axis the field at the midpoint is 2 r^2 / (gap/2)^2, so they merge below gap = 2 sqrt(2) r
    check("metaballs: outline at f = 1; two balls split, then merge below gap 2 sqrt(2) r",
          np.abs(f_on - 1).max() < 0.02 and counts == [2, 2, 1, 1, 1],
          f"f on outline 1 +- {np.abs(f_on - 1).max():.4f}; loops at gaps 30/24/20/16/12: {counts} (merge at {2 * math.sqrt(2) * 8:.1f})")

    # 8 saddle rule: compare with the true field at the cell centre (our measurement)
    tot = right = up = 0
    for sd in range(40):
        fine = terrain(321, 321, sd, octaves=3)
        coarse = fine[::16, ::16]
        idx = cell_index(coarse >= 0.5)
        for i, j in zip(*np.nonzero((idx == 5) | (idx == 10))):
            true = fine[i * 16 + 8, j * 16 + 8] >= 0.5
            right += true == (coarse[i:i + 2, j:j + 2].mean() >= 0.5)
            up += true
            tot += 1
    check("saddles: the centre average guesses the true centre better than a fixed rule (our measurement)",
          tot >= 50 and right > max(up, tot - up),
          f"{tot} saddle cells in 40 fields: average right {right} ({100 * right / tot:.0f}%), "
          f"always-inside {up}, always-outside {tot - up}")

    # 9 joining is exact: shared edges give identical points
    ids, pts = segments(Zp, 0.5)
    deg = {}
    for s in ids:
        for e in s:
            deg[e] = deg.get(e, 0) + 1
    check("every crossed edge is used by exactly two segments (no float matching needed)",
          set(deg.values()) == {2}, f"{len(deg)} edges")

    # 10 speed on a large grid
    big = terrain(601, 601, 1)
    t0 = time.time()
    nseg = sum(len(segments(big, L / 10)[0]) for L in range(1, 10))
    dt = time.time() - t0
    check("9 levels of a 601 x 601 field in under 10 s", dt < 10, f"{nseg} segments in {dt:.2f} s")

    # 11 render
    A_ = np.asarray(render(f"{tmp}/ms_a.png"), float)
    B_ = np.asarray(render(f"{tmp}/ms_b.png"), float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="marching_squares.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
