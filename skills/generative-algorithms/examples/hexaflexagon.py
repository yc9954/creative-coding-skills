"""Hexaflexagons: which folds turn a straight strip of equilateral triangles into a flat hexagon, and what it closes into.

Source read: Wikipedia, Flexagon (the trihexaflexagon has three faces and is made from a strip of nine equilateral
triangles, some patterns use ten with two glued together; it is folded every third triangle like the recycling
symbol into a Mobius strip; the hexahexaflexagon has six faces and is made from nineteen triangles; faces 1, 2 and 3
are easier to reach than 4, 5 and 6; the Tuckerman traverse 1-3-6-1-3-2-4-3-2-1-5-2; Arthur Stone, Princeton, 1939;
Martin Gardner, Scientific American, December 1956).

Our model: lay the strip out flat, choose a set of hinges to fold flat (a fold reflects everything past the hinge
across it), and search every hinge set. A set is kept when the last triangle lands exactly on the first (the glue
tab) and the rest cover the six triangles of one regular hexagon. Only the flat footprint is modelled: the order of
layers and whether paper would pass through paper are not checked, so the flexing itself is untested here. The
Tuckerman cycle is drawn from the source, not derived.
Run: python hexaflexagon.py --out hexaflexagon.png
"""
import argparse, sys, time, itertools
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="hexaflexagon.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

H = np.sqrt(3) / 2
def strip(n):
    """n equilateral triangles in a straight zigzag strip; triangle i shares an edge with i + 1."""
    B = lambda k: (k, 0.0); T = lambda k: (k + 0.5, H)
    tris = []
    for i in range(n):
        k = i // 2
        tris.append([B(k), B(k + 1), T(k)] if i % 2 == 0 else [B(k + 1), T(k + 1), T(k)])
    return np.array(tris, float)

def hinge(tris, j):
    """The edge shared by triangles j and j + 1."""
    a, b = tris[j], tris[j + 1]
    sh = [p for p in a if np.min(np.abs(b - p).sum(1)) < 1e-9]
    return np.array(sh)

def reflect(P, p, q):
    d = (q - p) / np.linalg.norm(q - p); v = P - p
    return p + 2 * (v @ d)[..., None] * d - v

_HC = {}
def fold(tris, folds):
    """Fold the hinges in `folds` flat; working from the far end keeps earlier hinge lines where they were."""
    t = tris.copy()
    for j in sorted(folds, reverse=True):
        key = (len(tris), j)
        if key not in _HC: _HC[key] = hinge(tris, j)
        p, q = _HC[key]
        t[j + 1:] = reflect(t[j + 1:], p, q)
    return t

def cent(t): return np.round(t.mean(1), 6)

def hexagon_ok(t):
    """Do these triangles cover exactly the six triangles around one vertex? Returns (ok, layers per sector)."""
    c = cent(t); u, inv, cnt = np.unique(c, axis=0, return_inverse=True, return_counts=True)
    if len(u) != 6: return False, None
    m = u.mean(0); r = np.hypot(*(u - m).T)
    if np.ptp(r) > 1e-6 or abs(r[0] - 1 / np.sqrt(3)) > 1e-6: return False, None
    ang = np.arctan2(*(u - m).T[::-1]); order = np.argsort(ang)
    return True, cnt[order]

def search(n):
    tris = strip(n); sols = []
    for k in range(n):
        for folds in itertools.combinations(range(n - 1), k):
            t = fold(tris, folds)
            if np.abs(np.sort(t[-1], 0) - np.sort(t[0], 0)).max() > 1e-6: continue   # glue tab on the first triangle
            ok, layers = hexagon_ok(t[:-1])
            if ok: sols.append((folds, layers, t))
    return tris, sols

# 1 + 2. the 10-triangle trihexaflexagon strip (9 plus a glue tab)
tris10, sol10 = search(10)
min10 = min(len(s[0]) for s in sol10)
best10 = [s for s in sol10 if len(s[0]) == min10]
check(1, "a 10-triangle strip closes into a flat hexagon by folding every third hinge, as the source describes",
      len(best10) >= 1 and all(np.all(np.diff(s[0]) == 3) for s in best10),
      f"{len(sol10)} hinge sets close the strip into a hexagon out of {2 ** 9}; the fewest folds is {min10}, at hinges "
      + ", ".join(str(tuple(int(x) + 1 for x in s[0])) for s in best10))
f10, lay10, t10 = best10[0]
check(2, "the 9 triangles stack 1 and 2 deep in alternate sectors, so 9 leaves fill 6 sectors",
      sorted(lay10.tolist()) == [1, 1, 1, 2, 2, 2] and all(lay10[i] != lay10[(i + 1) % 6] for i in range(6)),
      f"layers around the hexagon: {lay10.tolist()}")

# 3. orientation of the closing glue: an odd number of folds between the ends makes the band one-sided
def glue_det(folds, n):
    """Determinant of the isometry that carries the last triangle onto the first: (-1)^(folds between them)."""
    return (-1) ** len([j for j in folds if j < n - 1])
d10 = glue_det(f10, 10)
# measure it directly: affine map from the flat last triangle to the flat first triangle via the folded state
def affine(src, dst):
    A = np.c_[src, np.ones(3)]; M = np.linalg.solve(A, dst); return M[:2].T
F_last = affine(tris10[-1], t10[-1]); F_first = affine(tris10[0], t10[0])
det_meas = np.linalg.det(np.linalg.inv(F_first) @ F_last)
check(3, "gluing the tab reverses orientation, so the closed strip is a Mobius band, as the source says",
      round(det_meas) == -1 and d10 == -1, f"{len(f10)} folds between the ends; measured determinant of the gluing map {det_meas:+.2f}")

# 4. the 19-triangle hexahexaflexagon strip (18 plus a glue tab)
tris19, sol19 = search(19)
even19 = [s for s in sol19 if s[1].tolist() == [3] * 6]
min19 = min(len(s[0]) for s in even19) if even19 else None
check(4, "a straight 19-triangle strip can also close into a flat hexagon with its 18 leaves three deep in every sector",
      len(even19) > 0,
      f"{len(sol19)} hinge sets of {2 ** 18} pass the footprint test but most pile up unevenly; {len(even19)} give 3 layers in every sector, "
      f"fewest folds {min19}, e.g. hinges {tuple(int(x) + 1 for x in min(even19, key=lambda s: len(s[0]))[0]) if even19 else None}; "
      f"gluing reverses orientation on {sum(glue_det(s[0], 19) == -1 for s in even19)} of them (an even fold count keeps it two-sided; flat folds alone do not reproduce the coiled strip, so this is not a claim about the real hexahexaflexagon)")
f19 = min(even19, key=lambda s: len(s[0]))

# ---------------- render ----------------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="white")
pal = plt.cm.tab10(np.arange(10))
def draw(ax, t, idx=None, alpha=0.75, lab=True):
    for i, tri in enumerate(t):
        c = pal[(idx[i] if idx is not None else i) % 10]
        ax.add_patch(Polygon(tri, closed=True, fc=c, ec="k", lw=0.8, alpha=alpha))
        if lab: ax.text(*tri.mean(0), str(i + 1), ha="center", va="center", fontsize=7)
    ax.set_aspect("equal"); ax.autoscale_view(); ax.axis("off")
ax = fig.add_axes([0.02, 0.80, 0.55, 0.15]); draw(ax, tris10)
for j in f10:
    p, q = hinge(tris10, j); ax.plot(*np.array([p, q]).T, "r--", lw=1.5)
ax.set_title("trihexaflexagon strip, 10 triangles (10 glues onto 1); red: folds", fontsize=9)
ax = fig.add_axes([0.02, 0.45, 0.25, 0.32]); draw(ax, t10[:-1], alpha=0.45)
c = cent(t10[:-1]); u, cnt = np.unique(c, axis=0, return_counts=True)
for p, n in zip(u, cnt): ax.text(p[0], p[1] - 0.18, f"x{n}", ha="center", fontsize=8, color="darkred")
ax.set_title("folded flat: layers per sector", fontsize=9)
ax = fig.add_axes([0.02, 0.22, 0.95, 0.15]); draw(ax, tris19, lab=True)
for j in f19[0]:
    p, q = hinge(tris19, j); ax.plot(*np.array([p, q]).T, "r--", lw=1.2)
ax.set_title(f"hexahexaflexagon strip, 19 triangles; one of {len(even19)} fold sets that stack 3 deep everywhere ({len(f19[0])} folds)", fontsize=9)
ax = fig.add_axes([0.30, 0.45, 0.25, 0.32]); draw(ax, f19[2][:-1], alpha=0.3, lab=False)
c = cent(f19[2][:-1]); u, cnt = np.unique(c, axis=0, return_counts=True)
for p, n in zip(u, cnt): ax.text(p[0], p[1], f"x{n}", ha="center", va="center", fontsize=9, color="darkred")
ax.set_title("19-strip folded flat", fontsize=9)
ax = fig.add_axes([0.60, 0.42, 0.37, 0.50]); seq = [1, 3, 6, 1, 3, 2, 4, 3, 2, 1, 5, 2]
ang = np.linspace(0, 2 * np.pi, 13)[:-1]
xy = np.c_[np.cos(ang), np.sin(ang)]
for i in range(12):
    ax.annotate("", xy[(i + 1) % 12] * 0.88, xy[i] * 0.88, arrowprops=dict(arrowstyle="->", color="0.5"))
    ax.add_patch(plt.Circle(xy[i], 0.11, fc=pal[seq[i] - 1], ec="k")); ax.text(*xy[i], str(seq[i]), ha="center", va="center", fontsize=10)
ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Tuckerman traverse of the hexahexaflexagon (from the source, not simulated)", fontsize=9)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
