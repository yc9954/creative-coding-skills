"""Penrose triangle (tribar): draw the impossible triangle as a real 3D object that only closes from one view.

From the Wikipedia article: three straight beams of square cross-section meeting pairwise at right angles;
it cannot exist as a solid in ordinary space; each partial view is consistent but the whole is impossible;
first drawn by Oscar Reutersvard in 1934, popularised by Lionel and Roger Penrose (1958); real solids exist
that look the same from one angle, like the sculpture in East Perth.

Our version (own code): three beams along +x, +y, +z of length L. In an isometric view along (1, 1, 1) the
three unit axes project 120 degrees apart and sum to zero, so the chain's far end lands exactly on its start.
We ray-cast the boxes (slab test) to render it, check that the gap is hidden from that view and opens from
any other, and count the angles that make it impossible.

Run: python3 penrose_triangle.py --out penrose_triangle.png      (numpy + matplotlib, a few seconds)
"""
import argparse, math, sys, time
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
ap.add_argument("--out", default="penrose_triangle.png")
args = ap.parse_args()

L, Wd = 4.0, 1.0
BOXES = [  # (min corner, max corner): beam A along x, B along y, C along z
    (np.array([0, 0, 0.0]), np.array([L + Wd, Wd, Wd])),
    (np.array([L, 0, 0.0]), np.array([L + Wd, L + Wd, Wd])),
    (np.array([L, L, 0.0]), np.array([L + Wd, L + Wd, L + Wd])),
]
START = np.array([Wd / 2, Wd / 2, Wd / 2])                 # centre of A's first cube
END = np.array([L + Wd / 2, L + Wd / 2, L + Wd / 2])        # centre of C's last cube


def basis(view):
    d = view / np.linalg.norm(view)
    up = np.array([0, 0, 1.0])
    u = np.cross(up, d); u /= np.linalg.norm(u)
    v = np.cross(d, u)
    return d, u, v


def project(p, view):
    d, u, v = basis(view)
    return np.array([p @ u, p @ v])


def render(view, n=420, extent=4.5):
    """Orthographic ray cast from the viewer (far along +view) towards the scene. Returns shade, box id, depth."""
    d, u, v = basis(view)
    c = np.mean([(lo + hi) / 2 for lo, hi in BOXES], 0)   # centre of the beams, not of the bounding cube
    s = np.linspace(-extent, extent, n)
    U, V = np.meshgrid(s, -s)
    O = c + U[..., None] * u + V[..., None] * v + 30 * d
    D = -d
    best_t = np.full(U.shape, np.inf); best_id = np.full(U.shape, -1); best_ax = np.full(U.shape, -1)
    for k, (lo, hi) in enumerate(BOXES):
        with np.errstate(divide="ignore", invalid="ignore"):
            t1 = (lo - O) / D; t2 = (hi - O) / D
        tmin = np.minimum(t1, t2); tmax = np.maximum(t1, t2)
        tn = tmin.max(-1); tf = tmax.min(-1); ax = tmin.argmax(-1)
        hit = (tn <= tf) & (tf > 0) & (tn < best_t)
        best_t[hit] = tn[hit]; best_id[hit] = k; best_ax[hit] = ax[hit]
    shade = np.ones(U.shape)
    tone = {0: 0.55, 1: 0.35, 2: 0.85}                     # faces facing x, y, z
    for a, g in tone.items():
        shade[best_ax == a] = g
    shade[best_id < 0] = 1.0
    return shade, best_id, best_t, U, V

ISO = np.array([1.0, 1.0, 1.0])

# [1] the chain's end lands on its start in the isometric view
pe, ps = project(END, ISO), project(START, ISO)
check(1, "seen along (1, 1, 1) the far end sits exactly on the start", np.linalg.norm(pe - ps) < 1e-12,
      f"projected gap {np.linalg.norm(pe - ps):.1e} (axes project 120 degrees apart and sum to zero)")

# [2] but it is open in space, by L * sqrt(3) along the view
gap = END - START
check(2, "in 3D the triangle is open, by L sqrt(3) along the line of sight", abs(np.linalg.norm(gap) - L * math.sqrt(3)) < 1e-12
      and abs(abs(gap @ ISO / np.linalg.norm(ISO)) - np.linalg.norm(gap)) < 1e-12,
      f"gap {np.linalg.norm(gap):.4f} = {L} x sqrt(3), all of it along the view direction; three positive "
      f"perpendicular steps can never sum to zero")

# [3] right angles between consecutive beams; [4] the drawn angles
dirs = [np.array([1, 0, 0.0]), np.array([0, 1, 0.0]), np.array([0, 0, 1.0])]
dots = [abs(dirs[i] @ dirs[(i + 1) % 3]) for i in range(3)]
check(3, "consecutive beams meet at right angles", max(dots) == 0, f"|dot products| {[float(x) for x in dots]}")
p2 = [project(dd, ISO) for dd in dirs]
def ang(a, b):
    return math.degrees(math.acos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))
inner = [ang(-p2[i], p2[(i + 1) % 3]) for i in range(3)]
check(4, "the picture shows a 60-60-60 triangle of 90-degree corners", all(abs(x - 60) < 1e-9 for x in inner),
      f"drawn inner angles {[round(x, 6) for x in inner]} (sum {sum(inner):.0f}) while each depicted corner is 90 "
      f"(sum 270): no flat or solid triangle can do both")

# [5] the false joint: C's end hides A's start completely
shade, bid, depth, U, V = render(ISO)
d_, u_, v_ = basis(ISO)
CEN = np.mean([(lo + hi) / 2 for lo, hi in BOXES], 0)
cA = np.array([(START - CEN) @ u_, (START - CEN) @ v_])
foot = (np.abs(U - cA[0]) < 0.3) & (np.abs(V - cA[1]) < 0.3)
check(5, "from the magic view, the end of beam C covers the start of beam A", foot.sum() > 50 and np.all(bid[foot] == 2),
      f"{foot.sum()} pixels over A's first cube: {np.sum(bid[foot] == 0)} show beam A, {np.sum(bid[foot] == 2)} show beam C")

# [6] three face tones, like the classic drawing
obj = bid >= 0
vals, cnt = np.unique(np.round(shade[obj], 2), return_counts=True)
check(6, "three face directions give three tones", len(vals) == 3 and cnt.min() > 0.1 * obj.sum(),
      f"tones {[float(x) for x in vals]} covering {[round(float(c / obj.sum()), 2) for c in cnt]} of the object")

# [7] any other view opens the gap
VIEW2 = np.array([1.0, 1.8, 1.0])
shade2, bid2, _, U2, V2 = render(VIEW2)
sep = np.linalg.norm(project(END, VIEW2) - project(START, VIEW2))
seenA = np.sum(bid2[(np.abs(U2 - ((START - CEN) @ basis(VIEW2)[1])) < 0.3) & (np.abs(V2 - ((START - CEN) @ basis(VIEW2)[2])) < 0.3)] == 0)
check(7, "turning the view a little opens the gap", sep > Wd and seenA > 0,
      f"view (1, 1.8, 1): ends {sep:.2f} apart on screen (beam width {Wd}), A's first cube now visible ({seenA} px)")

# [8] two true joints, one false
def end_cube(k, first):
    """Centre of the first or last unit cube of beam k, read from its box and direction."""
    lo, hi = BOXES[k]
    c = (lo + hi) / 2
    ax = int(np.argmax(hi - lo))
    c[ax] = lo[ax] + Wd / 2 if first else hi[ax] - Wd / 2
    return c
corners = {"A-B": np.linalg.norm(end_cube(0, False) - end_cube(1, True)),
           "B-C": np.linalg.norm(end_cube(1, False) - end_cube(2, True)),
           "C-A": np.linalg.norm(end_cube(2, False) - end_cube(0, True))}
check(8, "two corners really join; the third only seems to", corners["A-B"] == 0 and corners["B-C"] == 0 and abs(corners["C-A"] - L * math.sqrt(3)) < 1e-12,
      f"distance between the meeting cubes: A-B {corners['A-B']:.2f}, B-C {corners['B-C']:.2f}, C-A {corners['C-A']:.2f}")
false = corners["C-A"]

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f2efe9")
a = fig.add_axes([0.02, 0.06, 0.46, 0.86]); a.imshow(shade, cmap="gray", vmin=0, vmax=1); a.axis("off")
a.set_title("seen along (1, 1, 1): an impossible triangle", fontsize=12)
a = fig.add_axes([0.5, 0.48, 0.23, 0.45]); a.imshow(shade2, cmap="gray", vmin=0, vmax=1); a.axis("off")
a.set_title("same object, view turned a little", fontsize=10)
ax3 = fig.add_axes([0.75, 0.48, 0.23, 0.45], projection="3d")
for lo, hi in BOXES:
    xx, yy, zz = np.indices((2, 2, 2)).astype(float)
    ax3.bar3d(lo[0], lo[1], lo[2], *(hi - lo), color="#c9b48a", alpha=0.8, shade=True)
ax3.plot(*zip(START, END), "--", color="#b03030"); ax3.view_init(15, -70); ax3.set_title("the real object: an open chain", fontsize=10)
ax3.set_box_aspect((1, 1, 1))
a = fig.add_axes([0.53, 0.07, 0.42, 0.33]); a.axis("off")
txt = ("drawn: three 60 degree corners (sum 180)\n"
       "meant: three 90 degree corners (sum 270)\n\n"
       f"gap in space: {false:.2f} = L sqrt(3), all along the line of sight\n"
       "two corners real, one an alignment")
a.text(0.0, 0.9, txt, fontsize=13, va="top", family="monospace")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
