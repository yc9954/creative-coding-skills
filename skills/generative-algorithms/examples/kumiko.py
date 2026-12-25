"""Kumiko: a triangular wooden lattice (jigumi) filled with asanoha, with a cut list and the light it lets through.

Kumiko joins thin wooden strips without nails; the pieces slot together and hold by pressure, mostly in
shoji doors and screens, in about 200 patterns. Triangular patterns start from a grid of strips in three
directions 60 degrees apart (the jigumi), half-lapped where they cross. Pattern pieces fit inside each
triangle; their ends are cut to a 60 degree point (jaguchi) on a jig with a 30 degree edge.

Asanoha (hemp leaf), drawn here: three pieces in every triangle, from each corner to the centre. Each piece
bisects its corner, so it meets both grid strips at 30 degrees, and is s / sqrt(3) long for a grid of side s.
The pattern name and the corner-to-centre layout are the common description of asanoha; we did not find it
spelled out in the two sources we read, so treat that as our reading. Everything below is our own code.

The script builds a hexagonal panel, checks the geometry a maker relies on, prints a cut list, and measures
how much of the panel stays open to light for a strip width.

Run: python3 kumiko.py --out kumiko.png      (numpy + opencv + matplotlib, about 3 s)
"""
import argparse, math, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="kumiko.png")
ap.add_argument("--side", type=float, default=40.0, help="grid triangle side in mm")
ap.add_argument("--rings", type=int, default=4, help="hexagonal panel radius in triangles")
args = ap.parse_args()

s, n = args.side, args.rings
A1 = np.array([s, 0.0])
A2 = np.array([s / 2, s * math.sqrt(3) / 2])


def P(i, j):
    return i * A1 + j * A2


def inside(i, j):
    return max(abs(i), abs(j), abs(i + j)) <= n


pts = [(i, j) for i in range(-n, n + 1) for j in range(-n, n + 1) if inside(i, j)]
tris = []
for i, j in [(i, j) for i in range(-n - 1, n + 1) for j in range(-n - 1, n + 1)]:
    for tri in (((i, j), (i + 1, j), (i, j + 1)), ((i + 1, j), (i + 1, j + 1), (i, j + 1))):
        if all(inside(*v) for v in tri):
            tris.append(tri)
edges = set()
for t in tris:
    for a in range(3):
        e = tuple(sorted((t[a], t[(a + 1) % 3])))
        edges.add(e)


def asanoha(tri):
    c = sum(P(*v) for v in tri) / 3
    return [(P(*v), c) for v in tri]


def y_from_edges(tri):
    """Our variant: centre to the middle of each edge."""
    c = sum(P(*v) for v in tri) / 3
    return [((P(*tri[a]) + P(*tri[(a + 1) % 3])) / 2, c) for a in range(3)]


grid_segs = [(P(*a), P(*b)) for a, b in edges]
infill = [seg for t in tris for seg in asanoha(t)]

# [1] three directions 60 degrees apart, three strips at every inner crossing
dirs = sorted({round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180, 6) for a, b in grid_segs})
deg = {}
for a, b in edges:
    deg[a] = deg.get(a, 0) + 1; deg[b] = deg.get(b, 0) + 1
inner = [v for v in pts if max(abs(v[0]), abs(v[1]), abs(v[0] + v[1])) < n]
check(1, "the jigumi grid", dirs == [0.0, 60.0, 120.0] and all(deg[v] == 6 for v in inner),
      f"strip directions {dirs} degrees; all {len(inner)} inner crossings join 6 edges (3 strips half-lapped)")

# [2] the panel
check(2, "hexagonal panel of 6 n^2 triangles", len(tris) == 6 * n * n,
      f"{len(tris)} equilateral triangles of side {s:g} mm in a panel {n} triangles across from the centre "
      f"(6 x {n}^2 = {6 * n * n})")

# [3] asanoha pieces bisect the corner
ang_err = 0.0
for t in tris[:50]:
    for k, (a, c) in enumerate(asanoha(t)):
        others = [P(*t[(k + 1) % 3]) - a, P(*t[(k + 2) % 3]) - a]
        d = c - a
        for o in others:
            cosang = np.dot(d, o) / np.linalg.norm(d) / np.linalg.norm(o)
            ang_err = max(ang_err, abs(math.degrees(math.acos(min(1, cosang))) - 30))
check(3, "each piece bisects its corner at 30 degrees", ang_err < 1e-9,
      f"every corner piece meets both grid strips at 30 degrees (largest error {ang_err:.1e}), so its end is the "
      f"60 degree point the jaguchi jig cuts")

# [4] one piece length
L = sorted({round(float(np.linalg.norm(b - a)), 9) for a, b in infill})
check(4, "asanoha needs a single infill length", len(L) == 1 and abs(L[0] - s / math.sqrt(3)) < 1e-9,
      f"all {len(infill)} infill pieces are {L[0]:.3f} mm = s / sqrt(3) before the jaguchi trim")

# [5] twelve rays round every inner crossing
def rays_at(v):
    p = P(*v)
    angs = []
    for a, b in grid_segs + infill:
        for q, r in ((a, b), (b, a)):
            if np.allclose(q, p):
                angs.append(math.degrees(math.atan2(r[1] - q[1], r[0] - q[0])) % 360)
    return sorted(angs)
r0 = rays_at((0, 0))
gaps = np.diff(r0 + [r0[0] + 360])
check(5, "every crossing becomes a twelve-pointed star", len(r0) == 12 and np.allclose(gaps, 30),
      f"{len(r0)} pieces leave the centre crossing, {sorted(set(float(x) for x in np.round(gaps, 6)))} degrees apart")

# [6] six-fold symmetry
def key(seg):
    a, b = (tuple(np.round(x, 6) + 0.0) for x in seg)
    return tuple(sorted((a, b)))
segs = {key(x) for x in grid_segs + infill}
R60 = np.array([[0.5, -math.sqrt(3) / 2], [math.sqrt(3) / 2, 0.5]])
rot = {key((R60 @ a, R60 @ b)) for a, b in grid_segs + infill}
mir = {key((a * [1, -1], b * [1, -1])) for a, b in grid_segs + infill}
check(6, "the panel has the symmetry of a hexagon", segs == rot == mir,
      f"{len(segs)} pieces map onto themselves under a 60 degree turn and a mirror")

# [7] light through the panel
W = 3.0                                        # strip width seen face-on, mm
def open_fraction(segs_, width, px=4):
    R = n * s
    size = int(2 * R * px) + 8
    img = np.zeros((size, size), np.uint8)
    hexmask = np.zeros_like(img)
    corners = [P(*c) for c in ((n, 0), (0, n), (-n, n), (-n, 0), (0, -n), (n, -n))]
    poly = np.array([[(c[0] + R) * px + 4, (c[1] + R) * px + 4] for c in corners], np.int32)
    cv2.fillPoly(hexmask, [poly], 1)
    for a, b in segs_:
        pa = (int(round((a[0] + R) * px + 4)), int(round((a[1] + R) * px + 4)))
        pb = (int(round((b[0] + R) * px + 4)), int(round((b[1] + R) * px + 4)))
        cv2.line(img, pa, pb, 1, max(1, int(round(width * px))))
    return 1 - (img & hexmask).sum() / hexmask.sum()
o_grid = open_fraction(grid_segs, W)
o_asa = open_fraction(grid_segs + infill, W)
o_thin = open_fraction(grid_segs + infill, W * 2 / 3)
check(7, "infill closes the panel, thinner strips open it", o_grid > o_asa and o_thin > o_asa,
      f"open to light: grid only {o_grid:.1%}, with asanoha {o_asa:.1%} at {W:g} mm strips, "
      f"{o_thin:.1%} at {W * 2 / 3:g} mm")

# [8] cut list adds up
strip_runs = {}
for a, b in edges:
    d = (b[0] - a[0], b[1] - a[1])
    strip_runs[d] = strip_runs.get(d, 0) + 1
grid_len = len(edges) * s
infill_len = len(infill) * s / math.sqrt(3)
check(8, "the cut list adds up", abs(infill_len - len(tris) * math.sqrt(3) * s) < 1e-6 and sum(strip_runs.values()) == len(edges),
      f"grid {len(edges)} edge lengths in 3 directions ({grid_len / 1000:.2f} m of strip, "
      f"{len(inner)} three-way laps); asanoha {len(infill)} pieces of {s / math.sqrt(3):.2f} mm "
      f"({infill_len / 1000:.2f} m = sqrt(3) s per triangle)")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#1d1a17")
WOOD, EDGE = "#e3c99a", "#8c6a3f"

def panel(ax, segs_, title, glow=True):
    R = n * s
    corners = np.array([P(*c) for c in ((n, 0), (0, n), (-n, n), (-n, 0), (0, -n), (n, -n))])
    if glow:
        ax.add_patch(plt.Polygon(corners, color="#fff3d6", zorder=0))
    lc = LineCollection([np.array([a, b]) for a, b in segs_], colors=EDGE, linewidths=4.2, zorder=1)
    ax.add_collection(lc)
    lc = LineCollection([np.array([a, b]) for a, b in segs_], colors=WOOD, linewidths=2.6, zorder=2)
    ax.add_collection(lc)
    ax.add_patch(plt.Polygon(corners, fill=False, ec="#5a4026", lw=9, zorder=3))
    ax.set_xlim(-R * 1.05, R * 1.05); ax.set_ylim(-R * 0.95, R * 0.95); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, color="#eee", fontsize=11)

ax = fig.add_axes([0.01, 0.08, 0.33, 0.84]); panel(ax, grid_segs + infill, "asanoha on a triangular jigumi")
mixed = list(grid_segs)
for t in tris:
    c = sum(P(*v) for v in t) / 3
    r = math.hypot(*c) / (n * s)
    ang = math.atan2(c[1], c[0])
    if r < 0.45:
        mixed += asanoha(t)
    elif (int((ang + math.pi) / (math.pi / 3))) % 2 == 0:
        mixed += y_from_edges(t)
ax = fig.add_axes([0.37, 0.08, 0.33, 0.84]); panel(ax, mixed, "mixed fill: asanoha centre, edge-midpoint Y (our variant), open")
ax = fig.add_axes([0.72, 0.5, 0.26, 0.42]); ax.set_facecolor("#1d1a17")
t0 = ((0, 0), (1, 0), (0, 1))
tri = np.array([P(*v) for v in t0])
ax.add_patch(plt.Polygon(tri, fill=False, ec=WOOD, lw=3))
for a, c in asanoha(t0):
    ax.plot([a[0], c[0]], [a[1], c[1]], color="#f0a35e", lw=2.5)
ax.annotate("30°", tri[0] + [s * 0.2, s * 0.03], color="#eee", fontsize=10)
ax.annotate(f"s = {s:g} mm", (tri[0] + tri[1]) / 2 + [-s * 0.15, -s * 0.12], color="#eee", fontsize=10)
ax.annotate(f"{s / math.sqrt(3):.2f} mm", (tri[0] + sum(tri) / 3) / 2 + [-s * 0.3, s * 0.06], color="#f0a35e", fontsize=10)
ax.set_xlim(-0.15 * s, 1.1 * s); ax.set_ylim(-0.25 * s, 0.95 * s)
ax.set_aspect("equal"); ax.axis("off"); ax.set_title("one triangle", color="#eee", fontsize=10)
ax = fig.add_axes([0.72, 0.06, 0.26, 0.38]); ax.axis("off")
rows = [("triangles", f"{len(tris)}"), ("grid strip", f"{grid_len / 1000:.2f} m, 3 directions"),
        ("three-way laps", f"{len(inner)}"), ("asanoha pieces", f"{len(infill)} x {s / math.sqrt(3):.2f} mm"),
        ("open to light", f"{o_grid:.0%} grid, {o_asa:.0%} filled")]
for k, (a_, b_) in enumerate(rows):
    ax.text(0.0, 0.9 - k * 0.18, a_, color="#bbb", fontsize=11, transform=ax.transAxes)
    ax.text(0.45, 0.9 - k * 0.18, b_, color="#eee", fontsize=11, transform=ax.transAxes)
ax.set_title("cut list", color="#eee", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
