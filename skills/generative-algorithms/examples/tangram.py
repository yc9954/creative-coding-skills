"""Tangram: the seven pieces on a lattice, an exact-cover solver, and the 13 convex figures.

Scale the tangram so the small triangle has legs 1 (area 1/2); then the large triangles have legs 2, the
medium triangle legs sqrt 2 (hypotenuse 2), the square side 1, the parallelogram sides 1 and sqrt 2, and the
whole set has area 8 (16 small triangles). In this scale every piece, in its eight lattice orientations,
has integer corners, and every edge runs along an axis or a 45 degree diagonal. We cut each unit cell into
four quarter triangles (by both diagonals); a piece is the set of quarters it covers.

A figure is a set of quarters. Solving it is exact cover: pick one placement per piece so every quarter is
covered once (Knuth's Algorithm X, our own small dict-of-sets version).

Convex figures: a convex lattice polygon with edges in the 8 directions is a box a x b with its four corners
cut at 45 degrees (cut lengths c1..c4). We list every one of area 8 up to rotation and reflection and try to
solve each. Wang and Hsiung (1942) proved there are exactly 13 convex tangrams.

Run: python3 tangram.py --out tangram.png      (numpy + matplotlib, about 10 s)
"""
import argparse, sys, time
from itertools import product
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="tangram.png")
args = ap.parse_args()

PIECES = {                                   # polygons in lattice units, counter-clockwise
    "large A": [(0, 0), (2, 0), (0, 2)], "large B": [(0, 0), (2, 0), (0, 2)],
    "medium": [(0, 0), (2, 0), (1, 1)],
    "small A": [(0, 0), (1, 0), (0, 1)], "small B": [(0, 0), (1, 0), (0, 1)],
    "square": [(0, 0), (1, 0), (1, 1), (0, 1)],
    "parallelogram": [(0, 0), (1, 0), (2, 1), (1, 1)],
}
COLOURS = {"large A": "#c0392b", "large B": "#e67e22", "medium": "#f1c40f", "small A": "#27ae60", "small B": "#16a085",
           "square": "#2e5fa1", "parallelogram": "#8e44ad"}

def area(poly):
    p = np.array(poly, float)
    return 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))

def quarter_centroids(x, y):
    """The four quarter triangles of cell (x, y): bottom, right, top, left; their centroids."""
    c = (x + 0.5, y + 0.5)
    tri = {0: [(x, y), (x + 1, y), c], 1: [(x + 1, y), (x + 1, y + 1), c], 2: [(x + 1, y + 1), (x, y + 1), c], 3: [(x, y + 1), (x, y), c]}
    return {k: (sum(p[0] for p in t) / 3, sum(p[1] for p in t) / 3) for k, t in tri.items()}

def inside(poly, pt):
    """Point strictly inside a convex counter-clockwise polygon."""
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (x2 - x1) * (pt[1] - y1) - (y2 - y1) * (pt[0] - x1) <= 1e-12:
            return False
    return True

def quarters(poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    out = set()
    for x in range(int(min(xs)) - 1, int(max(xs)) + 1):
        for y in range(int(min(ys)) - 1, int(max(ys)) + 1):
            for k, c in quarter_centroids(x, y).items():
                if inside(poly, c):
                    out.add((x, y, k))
    return frozenset(out)

def transforms(poly):
    """The 8 rotations and reflections of a polygon, kept counter-clockwise, as frozensets of quarters (deduped)."""
    out = {}
    for rot in range(4):
        for mir in (False, True):
            p = []
            for x, y in poly:
                for _ in range(rot):
                    x, y = -y, x
                if mir:
                    x = -x
                p.append((x, y))
            if mir:
                p = p[::-1]
            q = quarters(p)
            mx = min(t[0] for t in q); my = min(t[1] for t in q)
            norm = frozenset((t[0] - mx, t[1] - my, t[2]) for t in q)
            out.setdefault(norm, [(x - mx, y - my) for x, y in p])
    return out

ORIENT = {name: transforms(poly) for name, poly in PIECES.items()}

def solve(target, limit=1):
    """All (up to limit) exact covers of the target quarter set by the seven pieces."""
    target = frozenset(target)
    rows = {}
    for name, orients in ORIENT.items():
        for shape, poly in orients.items():
            xs = [t[0] for t in target]; ys = [t[1] for t in target]
            for dx in range(min(xs), max(xs) + 1):
                for dy in range(min(ys), max(ys) + 1):
                    cells = frozenset((x + dx, y + dy, k) for x, y, k in shape)
                    if cells <= target:
                        rows[(name, shape, dx, dy)] = cells | {name}
    cols = {c: set() for c in target | set(PIECES)}
    for r, cs in rows.items():
        for c in cs:
            cols[c].add(r)
    sols = []
    def select(r):
        removed = []
        for c in rows[r]:
            for rr in cols[c]:
                for cc in rows[rr]:
                    if cc != c:
                        cols[cc].discard(rr)
            removed.append(cols.pop(c))
        return removed
    def deselect(r, removed):
        for c in reversed(list(rows[r])):
            cols[c] = removed.pop()
            for rr in cols[c]:
                for cc in rows[rr]:
                    if cc != c:
                        cols[cc].add(rr)
    def search(sol):
        if not cols:
            sols.append(list(sol)); return len(sols) >= limit
        c = min(cols, key=lambda k: len(cols[k]))
        for r in list(cols[c]):
            sol.append(r); rem = select(r)
            if search(sol): return True
            deselect(r, rem); sol.pop()
        return False
    search([])
    return sols, len(rows)

# 1. Areas: 2 large (2 each), medium 1, 2 small (1/2 each), square 1, parallelogram 1 -> 8, i.e. 16 small triangles.
areas = {n: area(p) for n, p in PIECES.items()}
quarts = {n: len(quarters(p)) for n, p in PIECES.items()}
check(1, "piece areas", sum(areas.values()) == 8 and all(quarts[n] == 4 * areas[n] for n in PIECES),
      ", ".join(f"{n} {areas[n]:g}" for n in PIECES) + f"; total {sum(areas.values()):g} = 16 small triangles; quarters = 4 x area")

# 2. Orientations on the lattice: triangles 4, square 1, parallelogram 4 (half-turn symmetric: 2 turns x mirror).
counts = {n: len(o) for n, o in ORIENT.items()}
check(2, "distinct lattice orientations", counts["large A"] == 4 and counts["medium"] == 4 and counts["small A"] == 4
      and counts["square"] == 1 and counts["parallelogram"] == 4,
      f"triangles {counts['large A']}, square {counts['square']}, parallelogram {counts['parallelogram']} (2 turns x mirror; a half turn maps it onto itself)")

# 3. The classic square (side 2 sqrt 2: a diamond on this lattice) has a solution.
diamond = [(2, 0), (4, 2), (2, 4), (0, 2)]
sq_sol, sq_rows = solve(quarters(diamond))
check(3, "the classic square solves", len(sq_sol) == 1, f"diamond of area {area(diamond):g}: solved, {sq_rows} candidate placements")

# 4. Enumerate convex figures: box a x b with corner cuts, area 8, up to symmetry.
def octagon(a, b, c1, c2, c3, c4):
    p = [(c1, 0), (a - c2, 0), (a, c2), (a, b - c3), (a - c3, b), (c4, b), (0, b - c4), (0, c1)]
    out = []
    for q in p:
        if not out or out[-1] != q:
            out.append(q)
    if out[0] == out[-1]:
        out.pop()
    return out
cands = {}
for a, b in product(range(1, 9), repeat=2):
    for c1, c2, c3, c4 in product(range(0, 5), repeat=4):
        if c1 + c2 > a or c3 + c4 > a or c1 + c4 > b or c2 + c3 > b:
            continue
        if 2 * a * b - (c1 * c1 + c2 * c2 + c3 * c3 + c4 * c4) != 16:
            continue
        poly = octagon(a, b, c1, c2, c3, c4)
        if len(poly) < 3:
            continue
        key = min(transforms(poly), key=lambda s: sorted(s))   # canonical form: smallest of the 8 images
        cands.setdefault(key, poly)
check(4, "convex lattice figures of area 8", len(cands) > 13, f"{len(cands)} distinct convex 8-direction polygons of area 8 up to rotation and reflection")

# 5. Solve every candidate: exactly 13 can be built (Wang and Hsiung 1942).
solved, unsolved = [], []
for key, poly in cands.items():
    s, _ = solve(key)
    (solved if s else unsolved).append((poly, s[0] if s else None, key))
check(5, "exactly 13 convex tangrams", len(solved) == 13, f"{len(solved)} of {len(cands)} convex candidates can be built from the seven pieces")

# 6. Each solution covers its figure exactly once and uses each piece once.
ok = True
for poly, sol, key in solved:
    cov = []
    for name, shape, dx, dy in sol:
        cov += [(x + dx, y + dy, k) for x, y, k in shape]
    ok &= len(cov) == len(set(cov)) == 32 and set(cov) == set(key) and sorted(r[0] for r in sol) == sorted(PIECES)
check(6, "solutions are exact covers", ok, "every solved figure: 32 quarters covered once, each of the seven pieces used once")

# 7. Count all solutions of the square (as quarter covers; the two large and two small pieces are interchangeable).
all_sq, _ = solve(quarters(diamond), limit=10000)
def placed(sol):
    return frozenset((r[0].split()[0], frozenset((x + r[2], y + r[3]) for x, y in ORIENT[r[0]][r[1]])) for r in sol)
def sym(pl):
    imgs = []
    for rot in range(4):
        for mir in (False, True):
            def f(p):
                x, y = p
                for _ in range(rot):
                    x, y = 4 - y, x                       # quarter turn about the diamond's centre (2, 2)
                return (4 - x, y) if mir else (x, y)
            imgs.append(frozenset((t, frozenset(map(f, vs))) for t, vs in pl))
    return min(imgs, key=lambda z: sorted((t, sorted(v)) for t, v in z))
distinct = {placed(s_) for s_ in all_sq}
classes = {sym(p) for p in distinct}
check(7, "every way to make the square on this lattice", len(classes) == 1 and len(distinct) == 8,
      f"{len(all_sq)} labelled covers, {len(distinct)} once the two large and two small pieces are not told apart, "
      f"{len(classes)} up to the square's 8 symmetries: the familiar arrangement is the only one on this lattice")

# 8. A non-convex classic: a house (square with a triangle roof) solves too, and an impossible shape does not.
house = quarters([(0, 0), (2, 0), (2, 2), (0, 2)]) | quarters([(-1, 2), (3, 2), (1, 4)])   # 2 x 2 walls, overhanging roof
bad = quarters([(0, 0), (8, 0), (8, 1), (0, 1)])               # 8 x 1 strip: area 8 but the large triangles cannot fit
hs, _ = solve(house); bs, _ = solve(bad)
check(8, "a house solves, a 1-wide strip does not", len(hs) == 1 and len(bs) == 0 and len(house) == 32 and len(bad) == 32,
      f"house (2 x 2 walls under an overhanging roof, area {len(house) / 4:g}): {'solved' if hs else 'none'}; 8 x 1 strip: {'solved' if bs else 'no solution'}")

# 9. Convex figures that fail: the solver proves them impossible by exhausting the search.
check(9, "the other candidates are impossible", len(unsolved) == len(cands) - 13,
      f"{len(unsolved)} convex candidates have no cover (search exhausted for each)")

# ---------------------------------------------------------------- render
def draw(ax, sol, title):
    for name, shape, dx, dy in sol:
        poly = ORIENT[name][shape]
        ax.add_patch(MPoly([(x + dx, y + dy) for x, y in poly], closed=True, fc=COLOURS[name], ec="#222", lw=1.2))
    ax.set_aspect("equal"); ax.autoscale_view(); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=8)
    for sp in ax.spines.values():
        sp.set_visible(False)
fig, axs = plt.subplots(3, 6, figsize=(15, 8), facecolor="#f4efe6")
order = sorted(solved, key=lambda t: (len(t[0]), max(p[0] for p in t[0])))
for i, (poly, sol, _) in enumerate(order):
    draw(axs.ravel()[i], sol, f"convex {i + 1}: {len(poly)} sides")
draw(axs.ravel()[13], hs[0], "house (not convex)")
draw(axs.ravel()[14], sq_sol[0], "the square")
ax = axs.ravel()[15]
ax.axis("off")
ax.text(0.0, 0.5, f"{len(cands)} convex candidates\n{len(solved)} solvable (Wang & Hsiung: 13)\n{len(unsolved)} proved impossible\nby exhaustive exact cover", fontsize=10, va="center")
for a_ in axs.ravel()[16:]:
    a_.axis("off")
fig.tight_layout()
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
img = plt.imread(args.out)[..., :3]
std = float(img.std() * 255)
check(10, "render is not blank", std > 15, f"{args.out}, pixel std {std:.1f}, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
