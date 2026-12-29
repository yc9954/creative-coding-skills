"""Polyiamonds: enumerate shapes made of equilateral triangles, sort them by symmetry, and tile a rhombus with the 12 hexiamonds.

Source read: Wikipedia, Polyiamond (a polyform built from equilateral triangles; free forms up to rotation, reflection
and translation, one-sided forms counting mirror images apart; free counts 1, 1, 1, 3, 4, 12 for orders 1 to 6; the
22 forms of orders 1 to 6 are Blokus Trigon's pieces; possible symmetries are mirror, 2-, 3- and 6-fold rotation and
those with mirror; an asymmetric polyiamond needs at least 5 triangles and 3-fold rotation without mirror at least 7;
VERHEXT, Heinz Haber's 1960s hexiamond puzzle).

Our code: a triangle is (x, y, up/down) on the lattice spanned by (1, 0) and (1/2, sqrt(3)/2); shapes grow one
triangle at a time; the 12 symmetries of the triangular lattice act on triangle centroids, and translation is
removed by moving each triangle's cell to the origin and keeping the smallest form. A piece's symmetry group is the set of those 12 maps that send it to
itself. The 6 x 6 rhombus tiling uses dict-of-sets Algorithm X. Counts above order 6 and the rhombus tiling are
measured here, not taken from the source.
Run: python polyiamonds.py --out polyiamonds.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="polyiamonds.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

A, B = np.array([1.0, 0.0]), np.array([0.5, np.sqrt(3) / 2])
BAS = np.array([A, B]).T; BINV = np.linalg.inv(BAS)
def centroid(t):
    x, y, o = t; return x * A + y * B + (A + B) * (1 / 3 if o == 0 else 2 / 3)
def cell(c):
    u, v = BINV @ c; fx, fy = np.floor(u + 1e-9), np.floor(v + 1e-9)
    o = 0 if (u - fx) + (v - fy) < 1 else 1
    return (int(fx), int(fy), o)
def verts(t):
    x, y, o = t; p = x * A + y * B
    return np.array([p, p + A, p + B]) if o == 0 else np.array([p + A, p + B, p + A + B])
def nbrs(t):
    x, y, o = t
    return [(x, y, 1), (x - 1, y, 1), (x, y - 1, 1)] if o == 0 else [(x, y, 0), (x + 1, y, 0), (x, y + 1, 0)]

R60 = np.array([[0.5, -np.sqrt(3) / 2], [np.sqrt(3) / 2, 0.5]]); FLIP = np.array([[1.0, 0], [0, -1.0]])
SYMS = [np.linalg.matrix_power(R60, k) @ (FLIP if f else np.eye(2)) for f in (0, 1) for k in range(6)]
def transform(shape, M):
    return [cell(M @ centroid(t)) for t in shape]
def translate_norm(shape):
    """Move each triangle's cell to the origin in turn (a lattice translation) and keep the smallest sorted form."""
    best = None
    for (x, y, o) in shape:
        f = tuple(sorted((a - x, b - y, c) for a, b, c in shape))
        best = f if best is None or f < best else best
    return best
def canon(shape, syms=SYMS): return min(translate_norm(transform(shape, M)) for M in syms)

def grow(nmax):
    levels = {1: {canon([(0, 0, 0)])}}
    for n in range(2, nmax + 1):
        nxt = set()
        for s in levels[n - 1]:
            S = set(s)
            for t in s:
                for q in nbrs(t):
                    if q not in S: nxt.add(canon(list(S) + [q]))
        levels[n] = nxt
    return levels
lv = grow(8)
free = [len(lv[n]) for n in range(1, 9)]
one_sided = [len({canon(s, SYMS[:6]) for s0 in lv[n] for s in (s0, transform(s0, FLIP))}) for n in range(1, 9)]
check(1, "growing shapes triangle by triangle gives 1, 1, 1, 3, 4, 12 free polyiamonds for orders 1 to 6, 22 in all (Blokus Trigon's set)",
      free[:6] == [1, 1, 1, 3, 4, 12] and sum(free[:6]) == 22,
      f"free counts n = 1..8: {free}; one-sided: {one_sided} (orders 7 and 8 measured here only)")

def group(shape):
    base = translate_norm(shape)
    return [k for k, M in enumerate(SYMS) if translate_norm(transform(shape, M)) == base]
def kind(g):
    rot = [k for k in g if k < 6]; mir = any(k >= 6 for k in g)
    return (len(rot), mir)
first = {}
for n in range(1, 9):
    for s in sorted(lv[n]):
        kd = kind(group(list(s)))
        first.setdefault(kd, n)
asym = first.get((1, False)); c3 = first.get((3, False))
check(2, "the smallest asymmetric polyiamond has 5 triangles and the smallest with 3-fold turning symmetry but no mirror has 7, as the source states",
      asym == 5 and c3 == 7,
      "smallest order per symmetry (rotation order, mirror): " + ", ".join(f"{k}: {v}" for k, v in sorted(first.items())))

# 3. tile a 6 x 6 rhombus (72 triangles) with the 12 hexiamonds, each once
hexes = sorted(lv[6])
board = {(x, y, o) for x in range(6) for y in range(6) for o in (0, 1)}
cols = {c: set() for c in board}; cols.update({("p", i): set() for i in range(12)}); rows = {}
for i, h in enumerate(hexes):
    orients = {translate_norm(transform(list(h), M)) for M in SYMS}
    for o in orients:
        for dx in range(-6, 7):
            for dy in range(-6, 7):
                cov = tuple((a + dx, b + dy, c) for a, b, c in o)
                if all(c in board for c in cov):
                    rid = len(rows); rows[rid] = (i, cov); cols[("p", i)].add(rid)
                    for c in cov: cols[c].add(rid)
RC = {r: (("p", i), *cov) for r, (i, cov) in rows.items()}
def cover(r):
    rem = []
    for j in RC[r]:
        for i in cols[j]:
            for k in RC[i]:
                if k != j: cols[k].discard(i)
        rem.append(cols.pop(j))
    return rem
def uncover(r, rem):
    for j in reversed(RC[r]):
        cols[j] = rem.pop()
        for i in cols[j]:
            for k in RC[i]:
                if k != j: cols[k].add(i)
sol = []
def search(part):
    if not cols: sol.append(list(part)); return True
    c = min(cols, key=lambda j: len(cols[j]))
    for r in list(cols[c]):
        part.append(r); rem = cover(r)
        if search(part): uncover(r, rem); part.pop(); return True
        uncover(r, rem); part.pop()
    return False
t = time.time(); found = search([]); t_tile = time.time() - t
covered = sorted(c for r in sol[0] for c in rows[r][1]) if found else []
check(3, "exact cover finds a tiling of the 6 x 6 rhombus (72 triangles) using each of the 12 hexiamonds once",
      found and covered == sorted(board) and sorted(rows[r][0] for r in sol[0]) == list(range(12)),
      f"{len(rows)} placements, first tiling found in {t_tile:.1f} s, cells covered {len(covered)} of 72")

# 4. count every rhombus tiling, then merge the ones related by the rhombus's own symmetries
allsol = []
def search_all(part):
    if not cols: allsol.append(list(part)); return
    c = min(cols, key=lambda j: len(cols[j]))
    for r in list(cols[c]):
        part.append(r); rem = cover(r); search_all(part); uncover(r, rem); part.pop()
t = time.time(); search_all([]); t_all = time.time() - t
board_maps = []
for M in SYMS:
    img = transform(sorted(board), M)
    dx = -min(a_ for a_, b_, c_ in img); dy = -min(b_ for a_, b_, c_ in img)
    moved = {(a_ + dx, b_ + dy, c_) for a_, b_, c_ in img}
    if moved == board: board_maps.append((M, dx, dy))
def partition_key(s, M, dx, dy):
    parts = []
    for r in s:
        cov = transform(list(rows[r][1]), M); parts.append(tuple(sorted((a_ + dx, b_ + dy, c_) for a_, b_, c_ in cov)))
    return tuple(sorted(parts))
distinct = {min(partition_key(s, *bm) for bm in board_maps) for s in allsol}
grp = [len(group(list(h))) for h in hexes]
check(4, "every tiling of the rhombus is found; merging tilings related by the rhombus's symmetries leaves a quarter of them, so none is symmetric itself",
      len(board_maps) == 4 and len(allsol) == 4 * len(distinct),
      f"{len(allsol)} tilings in {t_all:.0f} s, rhombus symmetries {len(board_maps)}, distinct {len(distinct)} (measured here, not from the source)")

# ---------------- render ----------------
pal = plt.cm.tab20(np.linspace(0, 1, 20))[[0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 1, 3]]
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="white")
ax = fig.add_axes([0.0, 0.05, 0.5, 0.88])
if found:
    for r in sol[0]:
        i, cov = rows[r]
        for t_ in cov: ax.add_patch(plt.Polygon(verts(t_), fc=pal[i], ec=pal[i], lw=0.5))
        S = set(cov)
        for t_ in cov:
            V = verts(t_)
            for a in range(3):
                e = (V[a], V[(a + 1) % 3]); mid = (e[0] + e[1]) / 2
                inside = any(np.allclose(mid, (W[b] + W[(b + 1) % 3]) / 2) for q in S if q != t_ for W in [verts(q)] for b in range(3))
                if not inside: ax.plot(*np.array(e).T, "k", lw=1.6)
ax.set_aspect("equal"); ax.autoscale_view(); ax.axis("off"); ax.set_title("6 x 6 rhombus tiled with the 12 hexiamonds", fontsize=10)
for i, h in enumerate(hexes):
    a2 = fig.add_axes([0.52 + (i % 6) * 0.08, 0.62 - (i // 6) * 0.16, 0.075, 0.14])
    for t_ in h: a2.add_patch(plt.Polygon(verts(t_), fc=pal[i], ec="k", lw=0.6))
    a2.set_aspect("equal"); a2.autoscale_view(); a2.axis("off"); a2.set_title(f"|G|={grp[i]}", fontsize=7)
a3 = fig.add_axes([0.56, 0.08, 0.4, 0.28])
a3.bar(range(1, 9), free, color="#5b7db1", label="free"); a3.plot(range(1, 9), one_sided, "o-", color="#c0504d", label="one-sided")
a3.set_yscale("log"); a3.set_xlabel("triangles", fontsize=8); a3.legend(fontsize=7); a3.tick_params(labelsize=7)
for n, v in zip(range(1, 9), free): a3.text(n, v * 1.15, str(v), ha="center", fontsize=7)
a3.set_title("polyiamonds by order", fontsize=9)
fig.text(0.53, 0.94, "the 12 hexiamonds and their symmetry group sizes", fontsize=9)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
