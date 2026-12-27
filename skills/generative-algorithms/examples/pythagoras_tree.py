"""Pythagoras tree: squares on right triangles, recursively, with the page's claims measured.

From the Wikipedia article on the Pythagoras tree (fractal): invented by the Dutch mathematics teacher Albert E.
Bosman in 1942; on a square two smaller squares are built so that corners coincide pairwise, each triple of touching
squares enclosing a right triangle; iteration n adds 2^n squares with total area 1; the tree with base L x L fits in a
6L x 4L box; its area is about 14.6133694787 (between 5 and 18); squares start to overlap at the order 5 iteration;
keeping an isosceles triangle but changing its half-angle (45 degrees for the standard tree), 30 degrees keeps the
squares the same size (a rhombitrihexagonal tiling) with the first overlap at the fourth iteration, and 90 degrees has
no overlap and total area twice the base square's.

Our version (own code, numpy + OpenCV): squares are stored as their base edges, a whole level at a time; the apex of
each triangle comes from a function, so the isosceles family and the asymmetric right-triangle tree share one code
path. Overlaps are measured by exact convex clipping (Sutherland-Hodgman), the union area by rasterising with
sub-pixel coordinates.

Run: python3 pythagoras_tree.py --out pythagoras_tree.png      (numpy, OpenCV, matplotlib, about 30 s)
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="pythagoras_tree.png")
args = ap.parse_args()

def rot(v):
    return np.stack([-v[..., 1], v[..., 0]], -1)
def levels(depth, apex):
    """List of (2^n, 4, 2) arrays: corners p0 p1 p2 p3 of every square, level by level."""
    p0, p1 = np.array([[0.0, 0.0]]), np.array([[1.0, 0.0]])
    out = []
    for d in range(depth + 1):
        n = rot(p1 - p0); p2, p3 = p1 + n, p0 + n
        out.append(np.stack([p0, p1, p2, p3], 1))
        A = apex(p3, p2)
        p0, p1 = np.concatenate([p3, A]), np.concatenate([A, p2])
    return out
def isosceles(half):
    def f(a, b):
        e = b - a; L = np.linalg.norm(e, axis=1, keepdims=True)
        return (a + b) / 2 + rot(e) / L * (L / 2) / np.tan(half)
    return f
def right(theta):
    def f(a, b):
        e = b - a; c, s = np.cos(theta), np.sin(theta)
        return a + c * np.stack([c * e[:, 0] - s * e[:, 1], s * e[:, 0] + c * e[:, 1]], 1)
    return f
def area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
def clip(subj, clipper):
    out = list(subj)
    for i in range(len(clipper)):
        a, b = clipper[i], clipper[(i + 1) % len(clipper)]
        inp, out = out, []
        if not inp:
            break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            P, Q = inp[j], inp[(j + 1) % len(inp)]
            sp, sq = side(P), side(Q)
            if sp >= 0: out.append(P)
            if (sp >= 0) != (sq >= 0): out.append(P + sp / (sp - sq) * (Q - P))
    return np.array(out) if len(out) >= 3 else None
def first_overlap(L):
    sq = [(d, s) for d, lv in enumerate(L) for s in lv]
    for k in range(len(sq)):
        for j in range(k):
            c = clip(sq[k][1], sq[j][1])
            if c is not None and area(c) > 1e-9:
                return sq[k][0], sq[j][0], area(c)
    return None

STD = isosceles(np.pi / 4)
L = levels(10, STD)

# [1] iteration n adds 2^n squares of side (1/sqrt 2)^n, total area 1 per iteration
ok1 = all(len(lv) == 2 ** n and np.allclose([np.linalg.norm(s[1] - s[0]) for s in lv], 2 ** (-n / 2)) and abs(sum(area(s) for s in lv) - 1) < 1e-9 for n, lv in enumerate(L))
check(1, "iteration n has 2^n squares of side 2^(-n/2) and total area 1", ok1, f"levels 0..10: counts {[len(lv) for lv in L[:5]]}..., area per level {[round(float(sum(area(s) for s in lv)), 9) for lv in L[:4]]}...")

# [2] children share a corner (the apex) and their squares' areas add up to the parent's (a^2 + b^2 = c^2), also asymmetric
def triples(Lv):
    err_corner = err_pyth = 0.0
    for d in range(len(Lv) - 1):
        par, ch = Lv[d], Lv[d + 1]; m = len(par)
        left, rightc = ch[:m], ch[m:]
        err_corner = max(err_corner, np.abs(left[:, 1] - rightc[:, 0]).max(), np.abs(left[:, 0] - par[:, 3]).max(), np.abs(rightc[:, 1] - par[:, 2]).max())
        a2 = np.sum((left[:, 1] - left[:, 0]) ** 2, 1); b2 = np.sum((rightc[:, 1] - rightc[:, 0]) ** 2, 1); c2 = np.sum((par[:, 1] - par[:, 0]) ** 2, 1)
        err_pyth = max(err_pyth, np.abs(a2 + b2 - c2).max())
    return err_corner, err_pyth
LA = levels(10, right(np.radians(30)))
e_std, e_asym = triples(L), triples(LA)
check(2, "every parent and its two children meet corner to corner around a right triangle, a^2 + b^2 = c^2 (45 and 30 degree trees)",
      max(e_std + e_asym) < 1e-12, f"worst corner gap / area error: 45 deg {e_std[0]:.1e} / {e_std[1]:.1e}, 30 deg {e_asym[0]:.1e} / {e_asym[1]:.1e}")

# [3] the tree fits in a 6 x 4 box (unit base)
LB = levels(20, STD)
pts = np.concatenate([lv.reshape(-1, 2) for lv in LB])
w, h = pts[:, 0].max() - pts[:, 0].min(), pts[:, 1].max()
check(3, "the standard tree to depth 20 fits inside a 6 x 4 box and nearly fills it", w < 6 and h < 4 and w > 5.99 and h > 3.99,
      f"bounding box {w:.4f} x {h:.4f} (x from {pts[:, 0].min():.4f} to {pts[:, 0].max():.4f})")

# [4] overlap starts at iteration 5 for the standard tree
fo = first_overlap(levels(6, STD))
check(4, "in the standard tree the first overlap appears at iteration 5", fo is not None and fo[0] == 5,
      f"first overlapping pair: iteration {fo[0]} square with iteration {fo[1]} square, shared area {fo[2]:.6f}")

# [5] half-angle 30 degrees: equal squares, first overlap at iteration 4
L30 = levels(5, isosceles(np.radians(30)))
sides30 = {round(float(np.linalg.norm(s[1] - s[0])), 12) for lv in L30 for s in lv}
fo30 = first_overlap(L30)
check(5, "half-angle 30 degrees keeps every square the same size and first overlaps at iteration 4", sides30 == {1.0} and fo30 is not None and fo30[0] == 4,
      f"side lengths {sides30}; first overlap at iteration {fo30[0]} (area {fo30[2]:.3f}, a whole square: the tiling closes up)")

# [6] half-angle 90 degrees: no overlap, total area 2
L90 = levels(9, isosceles(np.radians(89.999999)))
a90 = sum(area(s) for lv in L90 for s in lv)
check(6, "half-angle 90 degrees: no overlap and the area tends to twice the base square", first_overlap(levels(6, isosceles(np.radians(89.999999)))) is None and abs(a90 - 2) < 0.01,
      f"area to iteration 9 {a90:.5f} (the limit is 2; each iteration halves)")

# [7] union area by rasterising: grows with depth and stays between the page's bounds 5 and 18
def union_area(depth, res=1000):
    img = np.zeros((4 * res, 6 * res), np.uint8)
    for lv in levels(depth, STD):
        cv2.fillPoly(img, list(((lv - np.array([-2.5, 0.0])) * res * 256).round().astype(np.int32)), 1, shift=8)
    return img.sum() / res ** 2, img
ua = {}
for d in (12, 17, 22):
    ua[d], img = union_area(d)
check(7, "rasterised union area grows with depth and stays between 5 and 18 (page: about 14.613)", ua[12] < ua[17] < ua[22] and all(5 < v < 18 for v in ua.values()),
      ", ".join(f"depth {d}: {v:.3f}" for d, v in ua.items()) + " (1000 px per unit; tiny squares are over-counted by pixel coverage, so the last digits depend on resolution)")

# [8] the asymmetric 30 degree tree leans: its box is off-centre but every iteration still has area 1
pa = np.concatenate([lv.reshape(-1, 2) for lv in levels(16, right(np.radians(30)))])
cx = (pa[:, 0].min() + pa[:, 0].max()) / 2
check(8, "the 30 degree right-triangle tree keeps area 1 per iteration but leans to one side", all(abs(sum(area(s) for s in lv) - 1) < 1e-9 for lv in LA) and abs(cx - 0.5) > 0.3,
      f"box centre x {cx:.3f} vs 0.5 for the symmetric tree; box {pa[:, 0].max() - pa[:, 0].min():.3f} x {pa[:, 1].max():.3f}")

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#f4efe6")
def draw(ax, Ls, title, cmap="viridis"):
    cm = plt.get_cmap(cmap)
    for d, lv in enumerate(Ls):
        ax.add_collection(PolyCollection(list(lv), facecolors=cm(d / max(1, len(Ls) - 1)), edgecolors="#222", linewidths=0.3 if d < 8 else 0, alpha=0.9))
    p = np.concatenate([lv.reshape(-1, 2) for lv in Ls])
    ax.set_xlim(p[:, 0].min() - 0.2, p[:, 0].max() + 0.2); ax.set_ylim(-0.2, p[:, 1].max() + 0.2)
    ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title(title, fontsize=11)
ax = fig.add_axes([0.0, 0.05, 0.48, 0.88]); draw(ax, levels(14, STD), "Pythagoras tree, 45 degrees, 14 iterations (box 6 x 4)", "summer")
ax.add_patch(plt.Rectangle((-2.5, 0), 6, 4, fill=False, ls="--", color="#c33"))
ax = fig.add_axes([0.5, 0.42, 0.24, 0.52]); draw(ax, levels(14, right(np.radians(30))), "right triangle 30/60 degrees", "autumn")
ax = fig.add_axes([0.76, 0.42, 0.23, 0.52]); draw(ax, levels(4, isosceles(np.radians(30))), "half-angle 30: equal squares", "cool")
ax = fig.add_axes([0.5, 0.05, 0.24, 0.3]); draw(ax, levels(9, isosceles(np.radians(89.999))), "half-angle 90: area 2, no overlap", "winter")
ax = fig.add_axes([0.79, 0.08, 0.19, 0.26]); ax.plot(list(ua), list(ua.values()), "o-"); ax.axhline(14.6133694787, ls="--", color="#c33")
ax.set_xlabel("depth"); ax.set_ylabel("union area"); ax.set_title("raster area vs the page's 14.613", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
