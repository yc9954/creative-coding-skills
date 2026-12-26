"""Pop-up card parallel folds: cut-and-crease boxes that rise as the card opens and lie flat when it is shut or flat.

From the excerpt of chapter 1 ("Parallel folds") of Joseph O'Rourke's Pop-Up Geometry (Cambridge University Press):
in a parallel fold the two valley creases and the mountain crease are parallel to the card centerline (gutter,
spine); equal cuts w on both sides give a rhombus, cuts w on the back and h on the front a parallelogram that is
w x h at 90 degrees (h > w makes a face for letters, h < w a platform); the card angle theta runs from 0 (closed)
through 90 to 180 (flat); the mountain point b moves on a circle of radius w: x = w + w cos(theta), z = w sin(theta).
Richard Hammack's review of the book describes the box fold as valley-mountain-valley.

Our model (own code): a cross-section with the spine at the origin, the back half along +x and the front half at
angle theta. The back valley is A = w e_back, the front valley B = h e_front and the mountain M = A + B, so the
strip is a parallelogram of rigid panels. We build a small skyline of such boxes, one with a second box set on its
back valley, and check the motion, flatness, protrusion when closed and the flat cut-and-crease layout.

Run: python3 popup_card.py --out popup_card.png      (numpy + matplotlib, a few seconds)
"""
import argparse, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="popup_card.png")
args = ap.parse_args()

L = 10.0                                                       # card half width (spine to edge), in cm
TH = np.radians(np.linspace(0, 180, 181))

def frames(th):
    return np.array([1.0, 0.0]), np.array([np.cos(th), np.sin(th)])
def box(w, h, th, base=np.zeros(2)):
    """Parallel fold with back cut w and front cut h, set on a fold at `base` whose halves are e_back and e_front."""
    eb, ef = frames(th)
    A = base + w * eb; B = base + h * ef
    return A, B, A + B - base

# [1] the rhombus mountain point follows O'Rourke's circle
w = 3.0
err = max(np.hypot(*(box(w, w, t)[2] - np.array([w + w * np.cos(t), w * np.sin(t)]))) for t in TH)
check(1, "the rhombus mountain point moves on x = w + w cos(theta), z = w sin(theta)", err < 1e-12, f"largest distance from the book's formula {err:.1e}")

# [2] the panels are rigid while the card opens
def lengths(w, h, th):
    A, B, M = box(w, h, th)
    return np.array([np.hypot(*A), np.hypot(*B), np.hypot(*(M - A)), np.hypot(*(M - B))])
dev = max(np.abs(lengths(2.0, 3.5, t) - [2.0, 3.5, 3.5, 2.0]).max() for t in TH)
check(2, "all four panels of a 2 x 3.5 parallelogram keep their lengths from 0 to 180 degrees", dev < 1e-12, f"largest length change {dev:.1e}")

# [3] at 90 degrees the box is w deep and h tall
A, B, M = box(2.0, 3.5, np.pi / 2)
check(3, "at 90 degrees the box has a w-deep platform and an h-tall face", np.allclose(M, [2.0, 3.5]) and np.isclose(A[1], 0) and np.isclose(B[0], 0, atol=1e-12),
      f"mountain at ({M[0]:.2f}, {M[1]:.2f}): platform from the front half out to x = {M[0]:.2f}, face up to z = {M[1]:.2f}")

# [4] flat when closed and when fully open
zs = [abs(box(2.0, 3.5, t)[2][1]) for t in (0.0, np.pi)]
mid = box(2.0, 3.5, np.pi / 2)[2][1]
check(4, "the box lies flat at 0 and 180 degrees and stands up in between", max(zs) < 1e-12 and mid > 3,
      f"mountain height {zs[0]:.1e} closed, {zs[1]:.1e} flat, {mid:.2f} at 90 degrees")

# [5] closed card: the box folds out to w + h from the spine, so it stays inside the card only if w + h <= L
tests = [(3, 4), (5, 5), (6, 5.5)]
stick = {f"{a}+{b}": round(float(max(box(a, b, 0.0)[2][0] - L, 0)), 2) for a, b in tests}
check(5, "when the card is shut the box reaches w + h from the spine; w + h above the card width sticks out", stick == {"3+4": 0, "5+5": 0, "6+5.5": 1.5},
      f"amount sticking out past a {L:g} cm card: {stick} (our answer to the book's exercise: w + h <= card width)")

# [6] the mountain stays inside the open wedge between the two halves, so the box never passes through the card
def inside(w, h):
    ok = True
    for t in TH[1:-1]:
        M = box(w, h, t)[2]
        ang = np.arctan2(M[1], M[0])
        ok &= (-1e-12 <= ang <= t + 1e-12)
    return ok
check(6, "for any positive cuts the mountain stays between the two card halves while opening", all(inside(a, b) for a, b in [(1, 5), (5, 1), (3, 3), (0.5, 9)]),
      "checked 4 shapes over 179 angles")

# [7] flat layout: valley at w on the back and at h on the front, mountain at w - h; a rhombus puts its mountain on the spine
def layout(w, h):
    return {"valley_back": w, "valley_front": -h, "mountain": w - h}
lay, rh = layout(2.0, 3.5), layout(3.0, 3.0)
order = sorted(lay, key=lay.get)
check(7, "the flat strip folds valley, mountain, valley and a rhombus's mountain sits on the spine", [o.split("_")[0] for o in order] == ["valley", "mountain", "valley"] and rh["mountain"] == 0,
      f"crease positions across the spine for 2 x 3.5: {lay}; rhombus mountain at {rh['mountain']}")

# [8] a second box on the first box's back valley: it rises in the same wedge, folds flat and needs w + w2 + h2 <= L
w1, h1, w2, h2 = 2.0, 3.0, 2.5, 2.0
def nested(th):
    A, B, M = box(w1, h1, th)
    eb, ef = frames(th)
    A2 = A + w2 * eb; B2 = A + h2 * ef                       # the second box's halves: the back card past A and panel A-M
    return A2, B2, A2 + B2 - A
ok_rigid = max(abs(np.hypot(*(nested(t)[2] - nested(t)[0])) - h2) + abs(np.hypot(*(nested(t)[2] - nested(t)[1])) - w2) for t in TH) < 1e-12
flat = max(abs(nested(t)[2][1]) for t in (0, np.pi)) < 1e-12
reach = nested(0.0)[2][0]
check(8, "a box set on the first box's back valley stays rigid, folds flat and reaches w + w2 + h2 when shut", ok_rigid and flat and np.isclose(reach, w1 + w2 + h2) and h2 <= h1,
      f"closed reach {reach:.2f} cm (card {L:g} cm); its cut h2 = {h2} fits on the first box's {h1} cm panel")

# ---------- render ----------
BOXES = [  # (y0, y1, w, h) along the spine; heights and depths of a small skyline
    (0.6, 2.2, 2.0, 5.5), (2.6, 3.8, 3.0, 3.0), (4.2, 6.2, 1.5, 7.0), (6.6, 7.6, 4.0, 2.5), (8.0, 9.4, 2.5, 4.5)]
H = 10.0
def quads(th):
    eb, ef = frames(th)
    to3 = lambda p, y: (p[0], y, p[1])
    Q, C = [], []
    for y0, y1, bw, bh in BOXES:
        A, B, M = box(bw, bh, th)
        for p, q, col in ((A, M, "#f3d9a8"), (B, M, "#e0904e")):
            Q.append([to3(p, y0), to3(q, y0), to3(q, y1), to3(p, y1)]); C.append(col)
    A2, B2, M2 = nested(th)
    for p, q, col in ((A2, M2, "#9cc5a1"), (B2, M2, "#4f8f68")):
        Q.append([to3(p, 3.0), to3(q, 3.0), to3(q, 3.6), to3(p, 3.6)]); C.append(col)
    return Q, C
fig = plt.figure(figsize=(16, 9), facecolor="#f2ede4")
for k, deg in enumerate((45, 90, 135)):
    th = np.radians(deg)
    ax = fig.add_axes([0.0 + k * 0.25, 0.42, 0.26, 0.55], projection="3d")
    ax.computed_zorder = False                                 # the boxes sit inside the open wedge, so draw them over the card
    eb, ef = frames(th)
    for e, col in ((eb, "#ffffff"), (ef, "#ece6da")):
        card = [(0, 0, 0), (L * e[0], 0, L * e[1]), (L * e[0], H, L * e[1]), (0, H, 0)]
        ax.add_collection3d(Poly3DCollection([card], facecolors=col, edgecolors="#9a8f7c", linewidths=0.8, zorder=1))
    Q, C = quads(th)
    ax.add_collection3d(Poly3DCollection(Q, facecolors=C, edgecolors="#5a4a3a", linewidths=0.6, zorder=2))
    ax.set_xlim(-4, 10); ax.set_ylim(0, 10); ax.set_zlim(0, 10)
    ax.view_init(24, -28); ax.set_axis_off(); ax.set_title(f"card open {deg} degrees", fontsize=11)
ax = fig.add_axes([0.77, 0.45, 0.21, 0.5])
for bw, bh in ((3, 3), (2, 5.5), (4, 2.5)):
    P = np.array([box(bw, bh, t)[2] for t in TH])
    ax.plot(P[:, 0], P[:, 1], label=f"mountain path, w={bw}, h={bh}")
ax.set_aspect("equal"); ax.axhline(0, color="k", lw=0.5); ax.legend(fontsize=8); ax.set_title("mountain crease paths, 0 to 180 degrees", fontsize=10)
ax.set_xlabel("x from spine (cm)"); ax.set_ylabel("height (cm)")
ax = fig.add_axes([0.05, 0.05, 0.9, 0.33])                     # flat cut-and-crease sheet
ax.add_patch(plt.Rectangle((-L, 0), 2 * L, H, fc="white", ec="#5a4a3a"))
ax.plot([0, 0], [0, H], color="#bbbbbb", lw=1, ls=(0, (2, 2)))
for y0, y1, bw, bh in BOXES:
    lay = layout(bw, bh)
    ax.plot([0, 0], [y0, y1], color="white", lw=2.5)        # the spine does not fold inside a box strip
    ax.plot([-bh, bw], [y0, y0], color="#c43b2f", lw=1.8); ax.plot([-bh, bw], [y1, y1], color="#c43b2f", lw=1.8)
    for key, x in lay.items():
        st = (0, (6, 3)) if key.startswith("valley") else (0, (1, 2))
        ax.plot([x, x], [y0, y1], color="#2f5fa8" if key.startswith("valley") else "#2f2f2f", lw=1.6, ls=st)
ax.set_xlim(-L - 0.5, L + 0.5); ax.set_ylim(-0.5, H + 0.5); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("flat sheet (rotated: spine is the vertical centre line): red cuts, blue dashed valleys, black dotted mountains", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
