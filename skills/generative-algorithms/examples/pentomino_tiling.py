"""Pentomino tilings by exact cover: enumerate the pieces from scratch, then count every rectangle tiling.

Source read: Wikipedia, Pentomino (12 free, 18 one-sided and 63 fixed pentominoes; letters F I L N P T U V W X Y Z;
rectangle tilings with all twelve, not counting rotations and reflections of the whole rectangle: 6 x 10 has 2,339,
5 x 12 has 1,010, 4 x 15 has 368, 3 x 20 has 2; the 8 x 8 square with a 2 x 2 central hole has 65, found by Dana
Scott in 1958 by backtracking; Haselgrove 1960; Knuth's methods).

Our code: polyominoes grown cell by cell and normalised, then Knuth's Algorithm X written as dict-of-sets exact cover
(each piece used once, each cell covered once), always branching on the column with the fewest options. To count each
tiling once, the X pentomino, which is symmetric itself, is confined to one quarter of the rectangle (one eighth of
the square), which leaves every tiling at least one image in the search; tilings found twice because X sits on a
centre line are merged by comparing each board with its rotations and reflections. Colours and drawing are ours.
Run: python pentomino_tiling.py --out pentomino_tiling.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="pentomino_tiling.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

def norm(cells):
    mx = min(x for x, y in cells); my = min(y for x, y in cells)
    return tuple(sorted((x - mx, y - my) for x, y in cells))
def rots(cells): return [norm([(y, -x) for x, y in cells]), norm([(-x, -y) for x, y in cells]), norm([(-y, x) for x, y in cells]), norm(cells)]
def refl(cells): return norm([(-x, y) for x, y in cells])

def fixed_polyominoes(n):
    shapes = {((0, 0),)}
    for _ in range(n - 1):
        nxt = set()
        for s in shapes:
            for x, y in s:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    c = (x + dx, y + dy)
                    if c not in s: nxt.add(norm(list(s) + [c]))
        shapes = nxt
    return shapes

fixed = fixed_polyominoes(5)
one_sided = {min(rots(s)) for s in fixed}
free = {min(rots(s) + rots(refl(s))) for s in one_sided}
check(1, "growing polyominoes cell by cell gives 63 fixed, 18 one-sided and 12 free pentominoes",
      (len(fixed), len(one_sided), len(free)) == (63, 18, 12), f"{len(fixed)} fixed, {len(one_sided)} one-sided, {len(free)} free")

# name the free pieces by shape features (ours), so the X piece can be found
def name(s):
    xs = [x for x, y in s]; ys = [y for x, y in s]; w, h = max(xs) + 1, max(ys) + 1
    deg = sorted(sum((x + dx, y + dy) in s for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) for x, y in s)
    if max(w, h) == 5: return "I"
    if deg == [1, 1, 1, 1, 4]: return "X"
    return None
PIECES = sorted(free)
X = [p for p in PIECES if name(p) == "X"][0]
orient = {p: sorted(set(rots(p) + rots(refl(p)))) for p in PIECES}

def solve(W, H, holes=(), sym="rect"):
    """Count exact covers. The X piece is confined to the lower-left quarter (rect) or eighth (square)."""
    cells = [(x, y) for x in range(W) for y in range(H) if (x, y) not in holes]
    cols = {c: set() for c in cells}; cols.update({p: set() for p in PIECES})
    rows = {}
    for p in PIECES:
        for o in orient[p]:
            ow = max(x for x, y in o) + 1; oh = max(y for x, y in o) + 1
            for ox in range(W - ow + 1):
                for oy in range(H - oh + 1):
                    cov = [(x + ox, y + oy) for x, y in o]
                    if any(c in holes for c in cov): continue
                    if p == X:
                        cx, cy = ox + 1, oy + 1                     # centre of the X
                        if sym == "rect" and not (2 * cx <= W - 1 and 2 * cy <= H - 1): continue
                        if sym == "square" and not (2 * cx <= W - 1 and cy <= cx): continue
                    rid = len(rows); rows[rid] = (p, tuple(cov))
                    for c in cov: cols[c].add(rid)
                    cols[p].add(rid)
    sols = []
    RC = {r: (p, *cov) for r, (p, cov) in rows.items()}
    def cover(r):
        removed = []
        for j in RC[r]:
            for i in cols[j]:
                for k in RC[i]:
                    if k != j: cols[k].discard(i)
            removed.append(cols.pop(j))
        return removed
    def uncover(r, removed):
        for j in reversed(RC[r]):
            cols[j] = removed.pop()
            for i in cols[j]:
                for k in RC[i]:
                    if k != j: cols[k].add(i)
    def search(partial):
        if not cols:
            sols.append(list(partial)); return
        c = min(cols, key=lambda j: len(cols[j]))
        for r in list(cols[c]):
            partial.append(r); rem = cover(r); search(partial); uncover(r, rem); partial.pop()
    search([])
    grids = []
    for s in sols:
        g = np.full((H, W), -1, int)
        for r in s:
            p, cov = rows[r]
            for x, y in cov: g[y, x] = PIECES.index(p)
        grids.append(g)
    return grids

def canon(g, square=False):
    """Smallest of the board's symmetric images, so solutions found twice on a centre line collapse."""
    ims = [g, g[::-1], g[:, ::-1], g[::-1, ::-1]]
    if square: ims += [im.T for im in ims]
    return min(im.tobytes() for im in ims)

counts = {}
first = {}
for W, H, want in ((20, 3, 2), (15, 4, 368), (12, 5, 1010)):
    t = time.time(); gs = solve(W, H)
    counts[(W, H)] = (len({canon(g) for g in gs}), want, time.time() - t); first[(W, H)] = gs[0]
check(2, "exact cover counts every rectangle tiling with all twelve pieces and matches the published totals",
      all(c == w for c, w, _ in counts.values()),
      "; ".join(f"{H} x {W}: {c} (published {w}, {t:.0f} s)" for (W, H), (c, w, t) in counts.items()))

t = time.time(); g610 = solve(10, 6); n610 = len({canon(g) for g in g610}); t610 = time.time() - t
check(3, "the 6 x 10 rectangle, first solved by the Haselgroves in 1960, has 2,339 tilings",
      n610 == 2339, f"{n610} distinct tilings ({len(g610)} found with X confined, {t610:.0f} s)")

t = time.time()
hole = {(3, 3), (3, 4), (4, 3), (4, 4)}
g88 = solve(8, 8, holes=hole, sym="square"); n88 = len({canon(np.where(g < 0, 99, g), square=True) for g in g88})
check(4, "the 8 x 8 board with a 2 x 2 centre hole, Dana Scott's 1958 backtracking problem, has 65 tilings",
      n88 == 65, f"{n88} distinct tilings ({time.time() - t:.0f} s)")

# ---------------- render ----------------
pal = plt.cm.tab20(np.linspace(0, 1, 20))[[0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 1, 3]]
def draw(ax, g, title):
    H, W = g.shape
    img = np.ones((H, W, 3))
    for y in range(H):
        for x in range(W):
            if g[y, x] >= 0: img[y, x] = pal[g[y, x]][:3]
    ax.imshow(img, interpolation="nearest")
    for y in range(H):
        for x in range(W):
            if x + 1 < W and g[y, x] != g[y, x + 1]: ax.plot([x + 0.5, x + 0.5], [y - 0.5, y + 0.5], "k", lw=1.6)
            if y + 1 < H and g[y, x] != g[y + 1, x]: ax.plot([x - 0.5, x + 0.5], [y + 0.5, y + 0.5], "k", lw=1.6)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=9)
    for s in ax.spines.values(): s.set_linewidth(2)
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="white")
draw(fig.add_axes([0.02, 0.80, 0.60, 0.15]), first[(20, 3)], "3 x 20: one of 2")
draw(fig.add_axes([0.02, 0.52, 0.45, 0.22]), first[(15, 4)], "4 x 15: one of 368")
draw(fig.add_axes([0.02, 0.06, 0.36, 0.40]), first[(12, 5)], "5 x 12: one of 1,010")
rng = np.random.default_rng(5)
for i, j in enumerate(rng.choice(len(g610), 4, replace=False)):
    draw(fig.add_axes([0.40 + (i % 2) * 0.15, 0.06 + (i // 2) * 0.23, 0.14, 0.2]), g610[j], "6 x 10")
draw(fig.add_axes([0.70, 0.40, 0.28, 0.5]), g88[0], "8 x 8, 2 x 2 hole: one of 65")
ax = fig.add_axes([0.72, 0.08, 0.25, 0.25])
labels = ["3x20", "4x15", "5x12", "6x10", "8x8-4"]; vals = [counts[(20, 3)][0], counts[(15, 4)][0], counts[(12, 5)][0], n610, n88]
ax.bar(labels, vals, color="#5b7db1"); ax.set_yscale("log"); ax.set_ylabel("distinct tilings", fontsize=8); ax.tick_params(labelsize=7)
for i, v in enumerate(vals): ax.text(i, v * 1.1, str(v), ha="center", fontsize=7)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time (pure-Python exact cover takes about 200 s here, so the budget is 600 s)", float(pix.std()) > 15 and el < 600, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
