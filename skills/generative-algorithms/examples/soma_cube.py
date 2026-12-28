"""Soma cube: derive Piet Hein's seven pieces from scratch and count every way they fill a 3 x 3 x 3 cube.

Source read: Wikipedia, Soma cube (Piet Hein, 1933, during a Heisenberg lecture; seven pieces, six tetracubes and one
tricube, 3 + 6 x 4 = 27 cubes; two pieces are mirror images; 240 distinct solutions not counting rotations and
reflections, found by hand by Conway and Guy in 1961 and by backtracking since; Parker Brothers claimed 1,105,920
counting every rotation and reflection; the T piece always fills two corners, in one orientation only; Gardner,
September 1958).

Our code: polycubes grown cell by cell and reduced under the 24 rotations; the Soma pieces are the ones of size 3
and 4 that are not boxes. Every placement in the 3 x 3 x 3 grid goes into a dict-of-sets Algorithm X exact cover.
Solutions are then reduced under the 48 rotations and reflections of the cube, swapping the mirror pair's labels
whenever a reflection is used. Colours and the exploded view are ours.
Run: python soma_cube.py --out soma_cube.png
"""
import argparse, sys, time, itertools
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="soma_cube.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

def norm(cells):
    m = np.min(cells, 0); return tuple(sorted(map(tuple, np.asarray(cells) - m)))
# the 24 rotation matrices and 48 signed permutations
SYM48 = [np.array(M) for p in itertools.permutations(range(3)) for s in itertools.product((1, -1), repeat=3)
         for M in [[[s[i] if j == p[i] else 0 for j in range(3)] for i in range(3)]]]
ROT24 = [M for M in SYM48 if round(np.linalg.det(M)) == 1]
def rot_class(cells): return min(norm(np.asarray(cells) @ R.T) for R in ROT24)

def polycubes(n):
    shapes = {((0, 0, 0),)}
    for _ in range(n - 1):
        nxt = set()
        for s in shapes:
            for c in s:
                for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                    q = tuple(np.add(c, d))
                    if q not in s: nxt.add(norm(list(s) + [q]))
        shapes = nxt
    return {rot_class(s) for s in shapes}
def is_box(s):
    a = np.array(s); return len(s) == np.prod(a.max(0) - a.min(0) + 1)
tri, tet = polycubes(3), polycubes(4)
pieces = sorted([s for s in tri | tet if not is_box(s)], key=lambda s: (len(s), s))
mirror = {}
for i, s in enumerate(pieces):
    m = rot_class(np.array(s) * [-1, 1, 1]); mirror[i] = pieces.index(m)
pairs = [(i, j) for i, j in mirror.items() if i < j]
check(1, "growing polycubes gives 2 tricubes and 8 tetracubes up to rotation; dropping the boxes leaves exactly seven pieces totalling 27 cubes, one mirror pair among them",
      (len(tri), len(tet), len(pieces), sum(map(len, pieces)), len(pairs)) == (2, 8, 7, 27, 1),
      f"{len(tri)} tricubes, {len(tet)} tetracubes; Soma pieces {len(pieces)} with {sum(map(len, pieces))} cubes; mirror pairs {pairs}")

# placements
cells = [(x, y, z) for x in range(3) for y in range(3) for z in range(3)]
rows, cols = {}, {c: set() for c in cells}
cols.update({("p", i): set() for i in range(7)})
for i, s in enumerate(pieces):
    orients = {norm(np.array(s) @ R.T) for R in ROT24}
    for o in orients:
        o = np.array(o)
        for off in itertools.product(range(3), repeat=3):
            q = o + off
            if q.max() > 2: continue
            rid = len(rows); cov = [tuple(c) for c in q]; rows[rid] = (i, cov)
            cols[("p", i)].add(rid)
            for c in cov: cols[c].add(rid)
RC = {r: (("p", i), *cov) for r, (i, cov) in rows.items()}
sols = []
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
def search(part):
    if not cols: sols.append(list(part)); return
    c = min(cols, key=lambda j: len(cols[j]))
    for r in list(cols[c]):
        part.append(r); rem = cover(r); search(part); uncover(r, rem); part.pop()
t = time.time(); search([]); t_search = time.time() - t
grids = []
for s in sols:
    g = np.zeros((3, 3, 3), int)
    for r in s:
        i, cov = rows[r]
        for c in cov: g[c] = i
    grids.append(g)

IDX = {c: k for k, c in enumerate(cells)}
PERMS = []
for M in SYM48:
    perm = np.zeros(27, int)
    for c in cells: perm[IDX[tuple(int(v) for v in (M @ (np.array(c) - 1) + 1))]] = IDX[c]
    PERMS.append((perm, round(np.linalg.det(M)) == -1))
MIR = np.array([mirror[i] for i in range(7)])
def canon(g):
    """Smallest image of the solution under the 48 symmetries; reflections swap the mirror pair's labels."""
    f = g.ravel(); best = None
    for perm, refl in PERMS:
        h = f[perm]; h = MIR[h] if refl else h
        b = h.tobytes(); best = b if best is None or b < best else best
    return best
distinct = {canon(g) for g in grids}
check(2, "exact cover finds every filling of the cube; reduced by the cube's 48 symmetries (mirror pair swapped under reflections) it leaves 240, Conway and Guy's count",
      len(distinct) == 240 and len(grids) == 240 * 48,
      f"{len(grids)} raw solutions in {t_search:.0f} s, {len(distinct)} distinct; 240 x 48 = {240 * 48}")

# 3. the T piece and the corners
CORN = [c for c in cells if all(v in (0, 2) for v in c)]
T_idx = [i for i, s in enumerate(pieces) if len(s) == 4 and sorted(np.ptp(np.array(s), 0)) == [0, 1, 2] and
         max(sum(np.abs(np.subtract(a, b)).sum() == 1 for b in s) for a in s) == 3][0]
tc = [sum(g[c] == T_idx for c in CORN) for g in grids]
per_piece = {i: max(sum(g[c] == i for c in CORN) for g in grids) for i in range(7)}
check(3, "in every solution the T piece fills exactly two of the eight corners, as the source states",
      set(tc) == {2}, f"T piece corner counts over all solutions: {sorted(int(v) for v in set(tc))}; most corners any solution gives each piece: {[int(v) for v in per_piece.values()]}")

# 4. Parker Brothers' number: every solution, every symmetry, and every way to turn each piece in place
def self_rotations(s):
    """Rotations that map a piece onto itself (counted as different moves by the Parker Brothers figure)."""
    return sum(norm(np.array(s) @ R.T) == norm(s) for R in ROT24)
prod_self = int(np.prod([self_rotations(s) for s in pieces]))
check(4, "Parker Brothers' 1,105,920 equals the raw count times the ways each piece can be turned in place onto itself (our reading of their claim)",
      len(grids) * prod_self == 1105920, f"{len(grids)} x {prod_self} = {len(grids) * prod_self}; self-rotations per piece {[self_rotations(s) for s in pieces]}")

# ---------------- render ----------------
pal = ["#e63946", "#f4a261", "#2a9d8f", "#264653", "#e9c46a", "#8d5ac4", "#6c8ebf"]
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="white")
rng = np.random.default_rng(4)
picks = [grids[i] for i in rng.choice(len(grids), 3, replace=False)]
for k, g in enumerate(picks):
    ax = fig.add_axes([0.01 + k * 0.2, 0.5, 0.2, 0.46], projection="3d")
    filled = np.ones((3, 3, 3), bool); colors = np.empty((3, 3, 3), object)
    for c in cells: colors[c] = pal[g[c]]
    ax.voxels(filled, facecolors=colors, edgecolor="k", linewidth=0.4); ax.set_box_aspect((1, 1, 1)); ax.axis("off")
    ax.set_title(f"one of 240", fontsize=9)
ax = fig.add_axes([0.6, 0.45, 0.4, 0.52], projection="3d")
g = picks[0]
filled = np.zeros((9, 9, 9), bool); colors = np.empty((9, 9, 9), object)
for c in cells:
    i = g[c]; q = np.array(c) + np.array([i % 3, i // 3, 0]) * 3
    if q.max() < 9: filled[tuple(q)] = True; colors[tuple(q)] = pal[i]
ax.voxels(filled, facecolors=colors, edgecolor="k", linewidth=0.3); ax.set_box_aspect((1, 1, 0.4)); ax.axis("off"); ax.set_title("the same solution pulled apart by piece", fontsize=9)
ax = fig.add_axes([0.05, 0.07, 0.9, 0.33])
for i, s in enumerate(pieces):
    a3 = fig.add_axes([0.03 + i * 0.137, 0.1, 0.13, 0.3], projection="3d")
    f = np.zeros((3, 3, 3), bool)
    for c in s: f[c] = True
    a3.voxels(f, facecolors=pal[i], edgecolor="k", linewidth=0.4); a3.set_box_aspect((1, 1, 1)); a3.axis("off")
    a3.set_title(f"{len(s)} cubes" + (", mirror pair" if i in mirror and mirror[i] != i else "") + (", T" if i == T_idx else ""), fontsize=8)
ax.axis("off")
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
