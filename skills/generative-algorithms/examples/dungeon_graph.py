"""Room-graph dungeon (the TinyKeep method, as written up by Adonaac 2015): scatter rooms, push them apart,
promote the big ones to main rooms, connect them with a Delaunay triangulation, keep its minimum spanning
tree, add back a few edges for loops, and lay L-shaped corridors that pull in the small rooms they cross.

Steps (our own code):
1. ~150 rooms with normal-distributed sizes at uniform points in a disc, snapped to the tile grid.
2. Separation: while any rooms overlap, push each overlapping pair apart along the axis of least overlap.
3. Main rooms: width and height both above 1.25 x the mean size.
4. Delaunay triangulation of the main-room centres (brute force: a triangle is kept when its circumcircle
   holds no other centre; fine for a few dozen rooms).
5. Minimum spanning tree (Kruskal) of the Delaunay edges; the Euclidean MST of all pairs is always inside
   the Delaunay graph, which we check.
6. Add back a share of the other Delaunay edges (TinyKeep 15%, Adonaac 8-10%) so the map has loops.
7. Corridors: straight if the rooms overlap on an axis, otherwise an L; 3 tiles wide. Small rooms the
   corridors touch become part of the map.

Run: python3 dungeon_graph.py --out dungeon_graph.png      (numpy + matplotlib, about 5 s)
"""
import argparse, math, sys, time
from collections import deque
from itertools import combinations
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="dungeon_graph.png")
ap.add_argument("--seed", type=int, default=11)
ap.add_argument("--loops", type=float, default=0.12)
args = ap.parse_args()
rng = np.random.default_rng(args.seed)

# ---------------------------------------------------------------- 1-2 rooms and separation
N, R, MEAN, SD = 150, 30.0, 6.0, 2.5
r = R * np.sqrt(rng.random(N)); a = rng.random(N) * 2 * np.pi
w = np.clip(np.round(rng.normal(MEAN, SD, N)), 3, None).astype(int)
h = np.clip(np.round(rng.normal(MEAN, SD, N)), 3, None).astype(int)
x = np.round(r * np.cos(a) - w / 2).astype(int); y = np.round(r * np.sin(a) - h / 2).astype(int)

def overlaps(x, y, w, h):
    ox = np.minimum(x[:, None] + w[:, None], x[None] + w[None]) - np.maximum(x[:, None], x[None])
    oy = np.minimum(y[:, None] + h[:, None], y[None] + h[None]) - np.maximum(y[:, None], y[None])
    o = (ox > 0) & (oy > 0); np.fill_diagonal(o, False)
    return o, ox, oy

overlap0 = int(overlaps(x, y, w, h)[0].sum() // 2)
it = 0
while True:
    o, ox, oy = overlaps(x, y, w, h)
    pairs = np.argwhere(np.triu(o))
    if len(pairs) == 0 or it > 5000:
        break
    for i, j in pairs:
        cxi, cyi = x[i] + w[i] / 2, y[i] + h[i] / 2; cxj, cyj = x[j] + w[j] / 2, y[j] + h[j] / 2
        if ox[i, j] < oy[i, j]:                                   # push along x, half each, rounded up
            d = int(math.ceil(ox[i, j] / 2)); s = 1 if cxj >= cxi else -1
            if cxj == cxi: s = 1 if i < j else -1
            x[i] -= s * d; x[j] += s * d
        else:
            d = int(math.ceil(oy[i, j] / 2)); s = 1 if cyj >= cyi else -1
            if cyj == cyi: s = 1 if i < j else -1
            y[i] -= s * d; y[j] += s * d
    it += 1

# 1. Separation leaves no overlapping rooms, with integer (grid) positions.
check(1, "rooms pushed apart", not overlaps(x, y, w, h)[0].any(), f"{N} rooms, {overlap0} overlapping pairs -> 0 after {it} rounds")

# ---------------------------------------------------------------- 3-4 main rooms and Delaunay
main = np.flatnonzero((w > 1.25 * MEAN) & (h > 1.25 * MEAN))
P = np.stack([x[main] + w[main] / 2, y[main] + h[main] / 2], 1)
n = len(P)
def circum(a, b, c):
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if abs(d) < 1e-12: return None
    ux = ((a @ a) * (b[1] - c[1]) + (b @ b) * (c[1] - a[1]) + (c @ c) * (a[1] - b[1])) / d
    uy = ((a @ a) * (c[0] - b[0]) + (b @ b) * (a[0] - c[0]) + (c @ c) * (b[0] - a[0])) / d
    return np.array([ux, uy]), math.hypot(a[0] - ux, a[1] - uy)
tris = []
for i, j, k in combinations(range(n), 3):
    cc = circum(P[i], P[j], P[k])
    if cc is None: continue
    c, rad = cc
    dd = np.hypot(*(P - c).T); dd[[i, j, k]] = np.inf
    if (dd > rad * (1 + 1e-9)).all():
        tris.append((i, j, k))
edges = sorted({tuple(sorted(e)) for t in tris for e in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2]))})

def hull_count(pts):
    q = sorted(map(tuple, pts))
    def cr(o, a_, b_): return (a_[0] - o[0]) * (b_[1] - o[1]) - (a_[1] - o[1]) * (b_[0] - o[0])
    lo, up = [], []
    for p in q:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(q):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return len(lo) + len(up) - 2
hc = hull_count(P)

# 2. Delaunay: triangle and edge counts match Euler's formula for n points with h on the hull.
check(2, "Delaunay triangulation", len(tris) == 2 * n - 2 - hc and len(edges) == 3 * n - 3 - hc,
      f"{n} main rooms (of {N}), {hc} on the hull: {len(tris)} triangles (2n-2-h = {2 * n - 2 - hc}), {len(edges)} edges (3n-3-h = {3 * n - 3 - hc})")

# ---------------------------------------------------------------- 5 MST
def length(e): return float(np.hypot(*(P[e[0]] - P[e[1]])))
def kruskal(es):
    par = list(range(n))
    def f(a_):
        while par[a_] != a_:
            par[a_] = par[par[a_]]; a_ = par[a_]
        return a_
    out = []
    for e in sorted(es, key=length):
        ra, rb = f(e[0]), f(e[1])
        if ra != rb:
            par[ra] = rb; out.append(e)
    return out
mst = kruskal(edges)
mst_all = kruskal(list(combinations(range(n), 2)))
wd, wa = sum(map(length, mst)), sum(map(length, mst_all))
check(3, "MST of the Delaunay graph = MST of all pairs", len(mst) == n - 1 and abs(wd - wa) < 1e-9 and set(mst_all) <= set(edges),
      f"{len(mst)} edges, total {wd:.3f} tiles from Delaunay vs {wa:.3f} from all {n * (n - 1) // 2} pairs; every all-pairs MST edge is a Delaunay edge")

# ---------------------------------------------------------------- 6 loops
rest = [e for e in edges if e not in set(mst)]
k_add = int(round(args.loops * len(rest)))
extra = [rest[i] for i in rng.choice(len(rest), k_add, replace=False)]
graph = mst + extra
cyc = len(graph) - n + 1
check(4, "loops added back", cyc == k_add and k_add > 0, f"{k_add} of {len(rest)} spare Delaunay edges ({args.loops * 100:.0f}%) -> {cyc} independent loops (E - V + 1)")

# ---------------------------------------------------------------- 7 corridors on a grid
X0, Y0 = x.min() - 4, y.min() - 4
GW, GH = x.max() + w.max() - X0 + 8, y.max() + h.max() - Y0 + 8
grid = np.zeros((GH, GW), np.uint8)          # 0 empty, 1 main room, 2 hall room, 3 corridor
def fill(gx0, gy0, gw, gh, v, only_empty=False):
    sl = grid[gy0 - Y0:gy0 - Y0 + gh, gx0 - X0:gx0 - X0 + gw]
    if only_empty: sl[sl == 0] = v
    else: sl[...] = v
corr = np.zeros_like(grid, bool)
def hline(xa, xb, yc):
    xa, xb = sorted((xa, xb)); corr[yc - 1 - Y0:yc + 2 - Y0, xa - 1 - X0:xb + 2 - X0] = True
def vline(ya, yb, xc):
    ya, yb = sorted((ya, yb)); corr[ya - 1 - Y0:yb + 2 - Y0, xc - 1 - X0:xc + 2 - X0] = True
shapes = {"straight": 0, "L": 0}
for i, j in graph:
    a_, b_ = main[i], main[j]
    ca = (int(x[a_] + w[a_] // 2), int(y[a_] + h[a_] // 2)); cb = (int(x[b_] + w[b_] // 2), int(y[b_] + h[b_] // 2))
    mx, my = (ca[0] + cb[0]) // 2, (ca[1] + cb[1]) // 2
    if max(x[a_], x[b_]) + 1 <= mx <= min(x[a_] + w[a_], x[b_] + w[b_]) - 2:        # overlap in x: vertical corridor
        vline(ca[1], cb[1], mx); shapes["straight"] += 1
    elif max(y[a_], y[b_]) + 1 <= my <= min(y[a_] + h[a_], y[b_] + h[b_]) - 2:
        hline(ca[0], cb[0], my); shapes["straight"] += 1
    else:
        hline(ca[0], cb[0], ca[1]); vline(ca[1], cb[1], cb[0]); shapes["L"] += 1
hall = []
for i in range(N):
    if i in set(main): continue
    if corr[y[i] - Y0:y[i] + h[i] - Y0, x[i] - X0:x[i] + w[i] - X0].any():
        hall.append(i)
for i in hall: fill(x[i], y[i], w[i], h[i], 2)
for i in main: fill(x[i], y[i], w[i], h[i], 1)
grid[(grid == 0) & corr] = 3

# 5. Every main room is reachable from every other over floor tiles.
floor = grid > 0
def bfs(start):
    seen = np.zeros_like(floor); q = deque([start]); seen[start] = True
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = cy + dy, cx + dx
            if 0 <= yy < GH and 0 <= xx < GW and floor[yy, xx] and not seen[yy, xx]:
                seen[yy, xx] = True; q.append((yy, xx))
    return seen
s0 = bfs((int(y[main[0]] + h[main[0]] // 2 - Y0), int(x[main[0]] + w[main[0]] // 2 - X0)))
reach = all(s0[int(y[m] + h[m] // 2 - Y0), int(x[m] + w[m] // 2 - X0)] for m in main)
check(5, "all main rooms connected on the grid", reach, f"BFS from one main room reaches all {n}; floor {floor.sum()} tiles")

# 6. Corridors are 3 tiles wide: every corridor tile lies in some 3 x 3 block of corridor tiles.
c = corr
blk = c[:-2, :-2] & c[1:-1, :-2] & c[2:, :-2] & c[:-2, 1:-1] & c[1:-1, 1:-1] & c[2:, 1:-1] & c[:-2, 2:] & c[1:-1, 2:] & c[2:, 2:]
cov = np.zeros_like(c)
for dy in range(3):
    for dx in range(3):
        cov[dy:dy + blk.shape[0], dx:dx + blk.shape[1]] |= blk
check(6, "corridors at least 3 tiles wide", (cov | ~c).all(), f"{c.sum()} corridor tiles, all inside a 3x3 corridor block; {shapes['straight']} straight, {shapes['L']} L-shaped")

# 7. Hall rooms: the small rooms the corridors touch join the map, the rest are dropped.
check(7, "corridors pick up small rooms", 0 < len(hall) < N - n, f"{len(hall)} of {N - n} small rooms join as hall rooms; {N - n - len(hall)} dropped")

# 8. Loop share changes the map: more added edges, more loops, shorter detours (mean graph distance).
def mean_hops(gr):
    adj = {i: [] for i in range(n)}
    for i, j in gr:
        adj[i].append((j, length((i, j)))); adj[j].append((i, length((i, j))))
    tot = 0.0
    for s in range(n):
        dist = {s: 0.0}; q = [(0.0, s)]
        import heapq
        while q:
            d_, u = heapq.heappop(q)
            if d_ > dist[u]: continue
            for v, l in adj[u]:
                if d_ + l < dist.get(v, 1e18):
                    dist[v] = d_ + l; heapq.heappush(q, (d_ + l, v))
        tot += sum(dist.values())
    return tot / (n * (n - 1))
d_tree, d_ours, d_full = mean_hops(mst), mean_hops(graph), mean_hops(edges)
check(8, "loops shorten detours", d_tree > d_ours > d_full, f"mean path between main rooms: tree {d_tree:.1f}, +{args.loops * 100:.0f}% edges {d_ours:.1f}, full Delaunay {d_full:.1f} tiles")

# 9. Delaunay maximises the smallest angle: compare with a fan triangulation of the same points (same edges count).
def min_angle(tr):
    best = 180.0
    for i, j, k in tr:
        for a_, b_, c_ in ((i, j, k), (j, k, i), (k, i, j)):
            u, v = P[b_] - P[a_], P[c_] - P[a_]
            ang = math.degrees(math.acos(np.clip(u @ v / (np.linalg.norm(u) * np.linalg.norm(v)), -1, 1)))
            best = min(best, ang)
    return best
def orient(a_, b_, c_):
    return np.sign((P[b_][0] - P[a_][0]) * (P[c_][1] - P[a_][1]) - (P[b_][1] - P[a_][1]) * (P[c_][0] - P[a_][0]))
tested = worse = 0; gain = []
for t1, t2 in combinations(tris, 2):                   # every interior edge whose quad is convex
    sh = set(t1) & set(t2)
    if len(sh) != 2:
        continue
    p_, q_ = list(sh); o1 = (set(t1) - sh).pop(); o2 = (set(t2) - sh).pop()
    if orient(p_, q_, o1) == orient(p_, q_, o2) or orient(o1, o2, p_) == orient(o1, o2, q_):
        continue
    tested += 1
    dl, fl = min_angle([t1, t2]), min_angle([(o1, o2, p_), (o1, o2, q_)])
    worse += fl > dl + 1e-9; gain.append(dl - fl)
check(9, "Delaunay keeps the fattest triangles", tested > 0 and worse == 0,
      f"flipping any of {tested} interior edges never raises the smallest angle of its two triangles "
      f"(Delaunay ahead by {min(gain):.2f}-{max(gain):.1f} deg)")

# ---------------------------------------------------------------- render
fig, axs = plt.subplots(1, 3, figsize=(16, 6), facecolor="#f4efe6")
def rooms(a_, idx, col, alpha=1.0, fill_=True):
    for i in idx:
        a_.add_patch(plt.Rectangle((x[i], y[i]), w[i], h[i], fc=col if fill_ else "none", ec="#555", lw=0.5, alpha=alpha))
a0 = axs[0]; rooms(a0, range(N), "#d9d2c5"); rooms(a0, main, "#c0392b", 0.8)
a0.set_title(f"{N} rooms pushed apart; {n} main rooms (red)", fontsize=10)
a1 = axs[1]; rooms(a1, main, "#c0392b", 0.35)
for e in edges:
    a1.plot(*P[list(e)].T, color="#bbb", lw=0.8)
for e in mst:
    a1.plot(*P[list(e)].T, color="#2e5fa1", lw=2)
for e in extra:
    a1.plot(*P[list(e)].T, color="#e67e22", lw=2, ls="--")
a1.set_title(f"Delaunay (grey), MST (blue), {k_add} loop edges (orange)", fontsize=10)
a2 = axs[2]
cm = np.array([[0.10, 0.09, 0.12], [0.80, 0.30, 0.24], [0.83, 0.71, 0.50], [0.62, 0.58, 0.52]])
a2.imshow(cm[grid], origin="lower", extent=(X0, X0 + GW, Y0, Y0 + GH), interpolation="nearest")
a2.set_title(f"tile map: main rooms, {len(hall)} hall rooms, 3-wide corridors", fontsize=10)
for a_ in axs:
    a_.set_aspect("equal"); a_.set_xlim(X0, X0 + GW); a_.set_ylim(Y0, Y0 + GH); a_.set_xticks([]); a_.set_yticks([])
fig.tight_layout()
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
img = plt.imread(args.out)[..., :3]
std = float(img.std() * 255)
check(10, "render is not blank", std > 15, f"{args.out}, pixel std {std:.1f}, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
