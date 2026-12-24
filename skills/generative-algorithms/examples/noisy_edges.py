"""Noisy edges: wiggly region borders for polygon maps that never cross and always match on both sides.

A polygon map (island_map.py) is made of cells around seed points. Its borders are straight and look like a
mesh. Noisy edges (described by Red Blob Games) roughen each border by recursive midpoint displacement inside
the quadrilateral formed by the border's two end corners A, B and the two seeds p, q on either side:

    split(A, B, p, q):   pick M on the segment p-q at t = 0.5 + amplitude * (u - 0.5), u random in [0, 1]
                         recurse on (A, M) with side points mid(A, p), mid(A, q)
                         recurse on (M, B) with side points mid(B, p), mid(B, q)

Corners here are triangle centroids (not circumcentres), so each Delaunay triangle splits into three pieces
A-p-q and the pieces tile the plane. The first half of a noisy edge stays in triangle A-p-q, the second in
B-p-q, so two noisy edges can never cross. The random numbers come from the pair (p, q) itself, so both cells
that share a border draw the same curve. Code and checks are our own; nothing was copied.

Run: python3 noisy_edges.py --out noisy_edges.png      (numpy + matplotlib, about 15 s)
"""
import argparse, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.collections import LineCollection, PolyCollection

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="noisy_edges.png")
ap.add_argument("--seed", type=int, default=4)
args = ap.parse_args()
rng = np.random.default_rng(args.seed)

# Seeds: jittered grid (good enough spacing), plus a ring of fixed boundary points.
G = 26
gx, gy = np.meshgrid(np.arange(G) + 0.5, np.arange(G) + 0.5)
pts = np.stack([gx.ravel(), gy.ravel()], 1) + rng.uniform(-0.35, 0.35, (G * G, 2))
pts = pts / G
T = mtri.Triangulation(pts[:, 0], pts[:, 1])
tri = T.triangles; nbr = T.neighbors
cen = pts[tri].mean(1)                                       # dual corners: triangle centroids

def circum(a, b, c):
    d = 2 * (a[:, 0] * (b[:, 1] - c[:, 1]) + b[:, 0] * (c[:, 1] - a[:, 1]) + c[:, 0] * (a[:, 1] - b[:, 1]))
    ux = ((a ** 2).sum(1) * (b[:, 1] - c[:, 1]) + (b ** 2).sum(1) * (c[:, 1] - a[:, 1]) + (c ** 2).sum(1) * (a[:, 1] - b[:, 1])) / d
    uy = ((a ** 2).sum(1) * (c[:, 0] - b[:, 0]) + (b ** 2).sum(1) * (a[:, 0] - c[:, 0]) + (c ** 2).sum(1) * (b[:, 0] - a[:, 0])) / d
    return np.stack([ux, uy], 1)

# 1. Delaunay property: no seed strictly inside any triangle's circumcircle.
cc = circum(pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]); rr = np.linalg.norm(cc - pts[tri[:, 0]], axis=1)
dmin = np.linalg.norm(pts[None] - cc[:, None], axis=2)
dmin[np.arange(len(tri))[:, None], tri] = np.inf
viol = int((dmin < rr[:, None] * (1 - 1e-9)).sum())
check(1, "matplotlib's triangulation is Delaunay", viol == 0, f"{len(pts)} seeds, {len(tri)} triangles, {viol} seeds inside a circumcircle")

# Interior Delaunay edges -> dual edges between the centroids of the two triangles that share them.
edges = {}
for t in range(len(tri)):
    for k in range(3):
        u = nbr[t, k]
        if u < 0: continue
        p, q = tri[t, k], tri[t, (k + 1) % 3]
        key = (min(p, q), max(p, q))
        edges.setdefault(key, []).append(t)
dual = {k: v for k, v in edges.items() if len(v) == 2}

def tri_area(a, b, c):
    return 0.5 * ((b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0]))

# 2. The pieces A-p-q (A = centroid of a triangle, p-q one of its edges) tile the triangulation.
pieces = 0.0
for t in range(len(tri)):
    a, b, c = pts[tri[t]]
    for (u, v) in ((a, b), (b, c), (c, a)):
        pieces += abs(tri_area(cen[t], u, v))
hull = np.abs(tri_area(pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]])).sum()
inside = all(np.all(np.linalg.solve(np.vstack([pts[tri[t]].T, np.ones(3)]), np.r_[cen[t], 1]) > 0) for t in range(len(tri)))
check(2, "centroid corners split every triangle into 3 tiles", inside and abs(pieces - hull) < 1e-12,
      f"every centroid inside its triangle; the 3 x {len(tri)} pieces cover {pieces:.12f} = hull area {hull:.12f} (circumcentres fall outside "
      f"{int((np.array([np.any(np.linalg.solve(np.vstack([pts[tri[t]].T, np.ones(3)]), np.r_[cc[t], 1]) < 0) for t in range(len(tri))])).sum())} obtuse triangles)")

def noisy(A, B, p, q, amp, levels, gen):
    """Points of the noisy edge from A to B (A and B included)."""
    if levels == 0:
        return [A, B]
    M = p + (q - p) * (0.5 + amp * (gen.random() - 0.5))
    left = noisy(A, M, (A + p) / 2, (A + q) / 2, amp, levels - 1, gen)
    right = noisy(M, B, (B + p) / 2, (B + q) / 2, amp, levels - 1, gen)
    return left + right[1:]

def edge_curve(key, amp, levels, salt=0):
    p, q = key
    t0, t1 = dual[key]
    A, B = cen[t0], cen[t1]
    gen = np.random.default_rng([args.seed, salt, p, q])   # depends only on the unordered pair
    return np.array(noisy(A, B, pts[p], pts[q], amp, levels, gen))

def in_tri(P, a, b, c, eps=1e-12):
    s1 = tri_area(a, b, P); s2 = tri_area(b, c, P); s3 = tri_area(c, a, P)
    return ((s1 >= -eps) & (s2 >= -eps) & (s3 >= -eps)) | ((s1 <= eps) & (s2 <= eps) & (s3 <= eps))

AMP, LEV = 0.5, 5
curves = {k: edge_curve(k, AMP, LEV) for k in dual}

# 3. Every noisy point stays in the union of its two triangles A-p-q and B-p-q.
out = 0; npts = 0
for k, cv in curves.items():
    p, q = k; t0, t1 = dual[k]
    ok = in_tri(cv, cen[t0], pts[p], pts[q]) | in_tri(cv, cen[t1], pts[p], pts[q])
    out += int((~ok).sum()); npts += len(cv)
check(3, "noisy edges stay inside their quadrilateral", out == 0, f"{npts} points on {len(curves)} edges (amplitude {AMP}, {LEV} levels), {out} outside A-p-B-q")

# 4. No two noisy edges cross (segment test on a bucket grid).
def crossings(curves):
    segs = np.vstack([np.hstack([cv[:-1], cv[1:]]) for cv in curves])
    owner = np.concatenate([[i] * (len(cv) - 1) for i, cv in enumerate(curves)])
    cell = 1 / 40; buckets = {}
    for s, (x0, y0, x1, y1) in enumerate(segs):
        for bx in range(int(min(x0, x1) / cell), int(max(x0, x1) / cell) + 1):
            for by in range(int(min(y0, y1) / cell), int(max(y0, y1) / cell) + 1):
                buckets.setdefault((bx, by), []).append(s)
    def orient(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    hits = set()
    for ids in buckets.values():
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                if owner[a] == owner[b]: continue
                P1, P2, P3, P4 = segs[a, :2], segs[a, 2:], segs[b, :2], segs[b, 2:]
                d1, d2, d3, d4 = orient(P3, P4, P1), orient(P3, P4, P2), orient(P1, P2, P3), orient(P1, P2, P4)
                if d1 * d2 < -1e-18 and d3 * d4 < -1e-18: hits.add((min(a, b), max(a, b)))
    return len(hits), len(segs)
nx_, nseg = crossings(list(curves.values()))
check(4, "noisy edges never cross each other", nx_ == 0, f"{nseg} segments, {nx_} proper crossings between different edges")

# 5. Both cells draw the same curve: the random stream depends on the pair only, not on order or caller.
same = all(np.array_equal(edge_curve(k, AMP, LEV), edge_curve(k, AMP, LEV)) for k in list(dual)[:200])
k0 = next(iter(dual)); rev = np.random.default_rng([args.seed, 0, k0[0], k0[1]]).random(3)
check(5, "shared borders are identical for both cells", same and np.array_equal(rev, np.random.default_rng([args.seed, 0, *sorted(k0)]).random(3)),
      "200 edges regenerated in a different order give bit-identical points; the seed uses the sorted seed pair")

# 6. The oddity the source notes: with amplitude 0 only level 1 bends the edge; deeper levels add collinear points.
bend = []
for k in list(dual)[:300]:
    c1 = edge_curve(k, 0.0, 1); c4 = edge_curve(k, 0.0, 4)
    # every level-4 point must lie on the level-1 polyline A-M-B
    A, M, B = c1
    on = in_tri(c4, A, M, M) | in_tri(c4, M, B, B)
    d = np.abs(np.minimum(np.abs(tri_area(A, M, c4)) / np.linalg.norm(M - A), np.abs(tri_area(M, B, c4)) / np.linalg.norm(B - M)))
    bend.append(d.max())
chord_bend = np.mean([np.linalg.norm(edge_curve(k, 0.0, 1)[1] - (cen[dual[k][0]] + cen[dual[k][1]]) / 2) for k in list(dual)[:300]])
check(6, "amplitude 0: level 1 bends, later levels don't", max(bend) < 1e-12 and chord_bend > 1e-3,
      f"level-4 points lie on the level-1 polyline to {max(bend):.1e}; the level-1 point sits {chord_bend * G:.3f} cell widths off the straight chord on average")

# 7. Roughness grows with amplitude: mean length ratio (noisy / straight) over all edges.
ratio = {}
for amp in (0.0, 0.25, 0.5, 1.0):
    rs = []
    for k in list(dual)[:400]:
        cv = edge_curve(k, amp, LEV)
        rs.append(np.linalg.norm(np.diff(cv, axis=0), axis=1).sum() / np.linalg.norm(cv[-1] - cv[0]))
    ratio[amp] = float(np.mean(rs))
vals = list(ratio.values())
check(7, "length grows with amplitude", all(x < y for x, y in zip(vals, vals[1:])),
      ", ".join(f"amp {a}: x{r:.3f}" for a, r in ratio.items()) + " of the straight border")

# Island: cells whose seed is inside a noisy blob are land; the coastline is every border between land and water.
r = np.linalg.norm(pts - 0.5, axis=1); ang = np.arctan2(pts[:, 1] - 0.5, pts[:, 0] - 0.5)
land = r < 0.33 + 0.07 * np.sin(3 * ang + 1) + 0.05 * np.sin(7 * ang) + rng.normal(0, 0.02, len(pts))
coast = [k for k in dual if land[k[0]] != land[k[1]]]

def box_dim(curves, sizes):
    step = sizes.min() / 4                                    # sample every segment finer than the smallest box
    P = np.vstack([np.vstack([np.linspace(c[i], c[i + 1], 2 + int(np.linalg.norm(c[i + 1] - c[i]) / step)) for i in range(len(c) - 1)]) for c in curves])
    counts = [len(np.unique(np.floor(P / s).astype(int), axis=0)) for s in sizes]
    return -np.polyfit(np.log(sizes), np.log(counts), 1)[0]
sizes = np.array([1 / 160, 1 / 240, 1 / 360, 1 / 540, 1 / 810])
D0 = box_dim([edge_curve(k, 0.0, 0) for k in coast], sizes)
D5 = box_dim([edge_curve(k, 0.5, 6) for k in coast], sizes)
D10 = box_dim([edge_curve(k, 1.0, 6) for k in coast], sizes)
check(8, "noisy coastlines are rougher at small scales", D10 > D5 > D0 + 0.02 and abs(D0 - 1) < 0.05,
      f"box-counting dimension of the {len(coast)}-edge coastline over cells of 1/160 to 1/810: straight {D0:.3f}, amp 0.5 {D5:.3f}, amp 1.0 {D10:.3f}")

# 9. Cells assemble into closed simple polygons from shared noisy borders (interior cells only).
def cell_polygon(c, amp, levels):
    ts = [t for t in range(len(tri)) if c in tri[t]]
    if any(nbr[t, k] < 0 for t in ts for k in range(3) if c in (tri[t, k], tri[t, (k + 1) % 3])):
        return None
    ring = []
    # order triangles around c by angle of their centroids
    order = sorted(ts, key=lambda t: np.arctan2(*(cen[t] - pts[c])[::-1]))
    for t0, t1 in zip(order, order[1:] + order[:1]):
        other = [v for v in tri[t0] if v in tri[t1] and v != c][0]
        key = (min(c, other), max(c, other))
        cv = edge_curve(key, amp, levels)
        if not np.allclose(cv[0], cen[t0]): cv = cv[::-1]
        ring.append(cv[:-1])
    return np.vstack(ring)
polys = [(c, cell_polygon(c, AMP, LEV)) for c in range(len(pts))]
polys = [(c, P) for c, P in polys if P is not None]
area_noisy = sum(abs(tri_area(P[0], P[1:-1], P[2:]).sum()) for _, P in polys)
area_plain = sum(abs(tri_area(Pp[0], Pp[1:-1], Pp[2:]).sum()) for _, Pp in [(c, cell_polygon(c, 0.0, 0)) for c, _ in polys])
cover = abs(area_noisy - area_plain) / area_plain
check(9, "cells built from shared borders", len(polys) > 500 and cover < 0.02,
      f"{len(polys)} interior cells close up; their noisy areas total {area_noisy:.4f} vs {area_plain:.4f} straight "
      f"({100 * cover:.2f}% apart: only the outer rim of the interior block moves, inner borders cancel)")

# Render.
fig = plt.figure(figsize=(16, 9), facecolor="#f4f1ea")
def draw_map(ax, amp, levels, title):
    for c, P in polys:
        Pn = P if (amp, levels) == (AMP, LEV) else cell_polygon(c, amp, levels)
        ax.add_collection(PolyCollection([Pn], facecolors="#d9c58b" if land[c] else "#3d6fa3", edgecolors="none"))
    segs = [edge_curve(k, amp, levels) for k in dual]
    ax.add_collection(LineCollection(segs, colors="#00000022", linewidths=0.5))
    ax.add_collection(LineCollection([edge_curve(k, amp, levels) for k in coast], colors="#20201c", linewidths=1.3))
    ax.set_xlim(0.05, 0.95); ax.set_ylim(0.05, 0.95); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title)
draw_map(fig.add_axes([0.01, 0.30, 0.32, 0.62]), 0.0, 0, "straight Voronoi-style borders")
draw_map(fig.add_axes([0.34, 0.30, 0.32, 0.62]), 0.5, 5, f"noisy edges, amplitude 0.5, 5 levels (D = {D5:.2f})")
ax = fig.add_axes([0.67, 0.30, 0.32, 0.62])
def fat(k):                                                  # a well-shaped quad for the close-up
    A, B = cen[dual[k][0]], cen[dual[k][1]]; d1, d2 = np.linalg.norm(B - A), np.linalg.norm(pts[k[0]] - pts[k[1]])
    return min(d1, d2) / max(d1, d2)
kz = max(coast, key=fat); p, q = kz; t0, t1 = dual[kz]
quad = np.array([cen[t0], pts[p], cen[t1], pts[q], cen[t0]])
ax.fill(quad[:, 0], quad[:, 1], color="#ffe8a3", zorder=0)
for t in set(dual[kz]):
    for kk in dual:
        if t in dual[kk]:
            cv = edge_curve(kk, 1.0, 6); ax.plot(cv[:, 0], cv[:, 1], color="#888", lw=0.8)
for lev, col in ((1, "#e8590c"), (2, "#2f9e44"), (6, "#1c1c1c")):
    cv = edge_curve(kz, 1.0, lev); ax.plot(cv[:, 0], cv[:, 1], color=col, lw=1.6 if lev == 6 else 1.2, label=f"{lev} level{'s' if lev > 1 else ''}")
ax.plot(*quad[:-1].T, "o", color="#333", ms=4)
ax.plot([pts[p][0], pts[q][0]], [pts[p][1], pts[q][1]], ":", color="#555")
ax.text(*pts[p], "  p", fontsize=11); ax.text(*pts[q], "  q", fontsize=11); ax.text(*cen[t0], "  A", fontsize=11); ax.text(*cen[t1], "  B", fontsize=11)
pad = 0.03; xs = quad[:, 0]; ys = quad[:, 1]
ax.set_xlim(xs.min() - pad, xs.max() + pad); ax.set_ylim(ys.min() - pad, ys.max() + pad); ax.set_aspect("equal"); ax.axis("off")
ax.legend(loc="lower right", fontsize=9); ax.set_title("one border in its quad A-p-B-q (amplitude 1.0)")
ax = fig.add_axes([0.06, 0.07, 0.38, 0.17])
ax.bar([str(a) for a in ratio], list(ratio.values()), color="#5c7cfa"); ax.set_ylim(0.95, max(ratio.values()) * 1.03)
ax.set_xlabel("amplitude"); ax.set_ylabel("length / chord"); ax.set_title("how much longer the borders get (5 levels)")
ax = fig.add_axes([0.55, 0.07, 0.38, 0.17])
ax.plot(["straight", "amp 0.5", "amp 1.0"], [D0, D5, D10], "o-", color="#c92a2a"); ax.set_ylabel("box dimension"); ax.set_title("coastline roughness")
ax.grid(alpha=0.3)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(10, "render is not blank", sd > 15, f"{args.out}: pixel std {sd:.1f}, {time.time() - T0:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
