"""Folded paper cutting (jianzhi): fold, cut through every layer, unfold into a symmetric design.

In Chinese paper cutting the paper is usually folded an even number of times, such as twice or four times,
before it is cut with scissors or a knife, so the opened design is symmetric. Folding a disc in half n times
leaves a wedge of angle 2 pi / 2^n with 2^n layers; a cut through the wedge appears 2^n times when opened, and
the opened design has the symmetry of a regular 2^(n-1)-gon (2^(n-1) mirror lines). A cut that crosses a fold
line joins its mirror image into one hole, and one that crosses the centre is a single hole.

Our model (own code): a pixel of the opened sheet is mapped back into the folded wedge (angle mod twice the
wedge, reflected in its second half); it is cut if that wedge point lies inside one of the cut shapes (discs).
Shapes are placed at random under rules that keep the paper in one piece with bridges at least 3 px wide;
the number of holes is predicted from where each shape sits (inside the wedge, across one fold, at the centre)
and compared with the holes counted in the opened sheet.

Run: python3 papercut.py --out papercut.png      (numpy + opencv + matplotlib, about 25 s)
"""
import argparse, math, sys, time
import numpy as np
import cv2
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
ap.add_argument("--out", default="papercut.png")
args = ap.parse_args()

S = 501
C = S // 2
R = 236.0
yy, xx = np.mgrid[0:S, 0:S].astype(float)
X, Y = xx - C, C - yy
RHO = np.hypot(X, Y)
PHI = np.arctan2(Y, X) % (2 * np.pi)


def fold_coords(n):
    """Map every pixel of the opened sheet into the folded wedge [0, alpha]."""
    alpha = 2 * np.pi / 2 ** n
    p = PHI % (2 * alpha)
    p = np.where(p > alpha, 2 * alpha - p, p)
    return RHO * np.cos(p), RHO * np.sin(p), alpha


def scallop(n):
    """Paper outline: a disc with a scalloped rim (the rim cut is also made through the folded stack)."""
    _, _, alpha = fold_coords(n)
    p = PHI % (2 * alpha)
    p = np.where(p > alpha, 2 * alpha - p, p)
    return RHO <= R * (1 - 0.035 * (1 - np.cos(2 * np.pi * p / alpha * 2)) / 2)


def place_shapes(n, rng, tries=4000):
    """Discs in the wedge: (x, y, r, kind) with kind 'in', 'fold0', 'fold1', 'centre' or 'rim'."""
    alpha = 2 * np.pi / 2 ** n
    shapes = []
    # one disc at the centre
    shapes.append((0.0, 0.0, rng.uniform(14, 22), "centre"))
    for _ in range(tries):
        if len(shapes) >= 14:
            break
        rho = rng.uniform(40, R + 8)
        psi = rng.uniform(0, alpha)
        r = rng.uniform(6, 19)
        x, y = rho * math.cos(psi), rho * math.sin(psi)
        d0 = rho * math.sin(psi)                 # distance to the fold at angle 0
        d1 = rho * math.sin(alpha - psi)         # distance to the fold at angle alpha
        if rho + r > R - 2 and rho - r < R - 30:
            kind = "rim"
            if d0 < r + 3 or d1 < r + 3:
                continue
        elif rho + r > R - 6:
            continue                              # too close to the rim to leave a bridge
        elif d0 < r and d1 > r + 4:
            kind = "fold0"
            if d0 > r - 4:                        # crossing by a sliver would leave a thin neck
                continue
        elif d1 < r and d0 > r + 4:
            kind = "fold1"
            if d1 > r - 4:
                continue
        elif d0 > r + 4 and d1 > r + 4:
            kind = "in"
        else:
            continue
        ok = all(math.hypot(x - a, y - b) > r + c + 5 for a, b, c, _ in shapes)
        # also keep clear of the mirror images of other shapes across both folds
        for a, b, c, _ in shapes:
            for th in (0.0, alpha):
                ca, sa = math.cos(2 * th), math.sin(2 * th)
                ma, mb = a * ca + b * sa, a * sa - b * ca
                if math.hypot(x - ma, y - mb) < r + c + 5 and (a, b) != (ma, mb):
                    ok = False
        if ok:
            shapes.append((x, y, r, kind))
    return shapes


def cut(n, shapes):
    fx, fy, alpha = fold_coords(n)
    paper = scallop(n)
    for x, y, r, _ in shapes:
        paper &= (fx - x) ** 2 + (fy - y) ** 2 > r * r
    return paper


def paper_at(n, shapes, x, y):
    """Is the opened sheet paper at points (x, y)? Same rule as cut(), evaluated at any points."""
    alpha = 2 * np.pi / 2 ** n
    rho, phi = np.hypot(x, y), np.arctan2(y, x) % (2 * np.pi)
    p = phi % (2 * alpha)
    p = np.where(p > alpha, 2 * alpha - p, p)
    fx, fy = rho * np.cos(p), rho * np.sin(p)
    out = rho <= R * (1 - 0.035 * (1 - np.cos(2 * np.pi * p / alpha * 2)) / 2)
    for cx, cy, r, _ in shapes:
        out &= (fx - cx) ** 2 + (fy - cy) ** 2 > r * r
    return out


PRNG = np.random.default_rng(99)
PX, PY = PRNG.uniform(-R, R, 40000), PRNG.uniform(-R, R, 40000)


def sym_mismatch(n, shapes, kind, deg):
    """Share of 40 000 random points whose paper/cut state changes under a turn or a mirror (exact geometry)."""
    t = math.radians(deg)
    if kind == "turn":
        qx, qy = PX * math.cos(t) - PY * math.sin(t), PX * math.sin(t) + PY * math.cos(t)
    else:
        c2, s2 = math.cos(2 * t), math.sin(2 * t)
        qx, qy = PX * c2 + PY * s2, PX * s2 - PY * c2
    return float((paper_at(n, shapes, PX, PY) != paper_at(n, shapes, qx, qy)).mean())


def holes(paper):
    """Connected empty regions inside the outline that do not reach the outside."""
    empty = (~paper).astype(np.uint8)
    nl, lab = cv2.connectedComponents(empty, connectivity=4)
    outside = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    return sum(1 for k in range(1, nl) if k not in outside)


def predicted_holes(n, shapes):
    m = 2 ** n
    table = {"in": m, "fold0": m // 2, "fold1": m // 2, "centre": 1, "rim": 0}
    return sum(table[s[3]] for s in shapes)


def bridges_ok(paper):
    er = cv2.erode(paper.astype(np.uint8), np.ones((3, 3), np.uint8))
    return cv2.connectedComponents(er, connectivity=4)[0] - 1 == 1


designs = {}
attempts = {}
for n in (2, 4):
    rng = np.random.default_rng(10 + n)
    for a in range(1, 50):
        sh = place_shapes(n, rng)
        p = cut(n, sh)
        if cv2.connectedComponents(p.astype(np.uint8), connectivity=4)[0] - 1 == 1 and bridges_ok(p):
            designs[n] = (sh, p)
            attempts[n] = a
            break

# [1] one piece
ok1 = all(n in designs for n in (2, 4))
check(1, "the cut paper stays in one piece", ok1,
      "; ".join(f"{n} folds: one piece after {attempts[n]} layout(s), {len(designs[n][0])} cuts in the wedge" for n in designs))

# [2] bridges
check(2, "every bridge is at least 3 px wide", all(bridges_ok(designs[n][1]) for n in designs),
      "eroding the paper by one pixel all round still leaves one connected piece, for both designs")


# [3] symmetry of the opened sheet
sym = {}
for n, (sh, p) in designs.items():
    k = 2 ** (n - 1)
    sym[n] = (sym_mismatch(n, sh, "turn", 360 / k), sym_mismatch(n, sh, "mirror", 0.0))
check(3, "unfolding gives the dihedral symmetry", all(r == 0 and m == 0 for r, m in sym.values()),
      "; ".join(f"{n} folds: turn by {360 / 2 ** (n - 1):g} degrees changes {r:.2%} of 40 000 test points, mirror {m:.2%}"
                for n, (r, m) in sym.items()))

# [4] count of mirror lines
counts = {}
for n, (sh, p) in designs.items():
    errs = np.array([sym_mismatch(n, sh, "mirror", d) for d in np.arange(0, 180, 0.25)])
    counts[n] = int((errs == 0).sum())
check(4, "the opened sheet has 2^(n-1) mirror lines", all(counts[n] == 2 ** (n - 1) for n in counts),
      ", ".join(f"{n} folds: {counts[n]} mirror lines (expected {2 ** (n - 1)})" for n in counts)
      + ", from testing every quarter degree")

# [5] holes predicted from where each cut sits
pred = {n: predicted_holes(n, designs[n][0]) for n in designs}
meas = {n: holes(designs[n][1]) for n in designs}
check(5, "the number of holes follows from the folds", pred == meas,
      "; ".join(f"{n} folds: predicted {pred[n]}, counted {meas[n]} (kinds " +
                ", ".join(f"{k} {sum(1 for s in designs[n][0] if s[3] == k)}" for k in ("in", "fold0", "fold1", "centre", "rim")) + ")"
                for n in designs))

# [6] the wedge decides the cut share
share = {}
for n, (sh, p) in designs.items():
    fx, fy, alpha = fold_coords(n)
    wedge = (PHI <= alpha) & (RHO <= R)
    outline = scallop(n)
    share[n] = (1 - p[outline].mean(), 1 - p[outline & wedge].mean())
check(6, "the cut share of the whole sheet equals that of one wedge", all(abs(a - b) < 0.01 for a, b in share.values()),
      "; ".join(f"{n} folds: {a:.1%} of the sheet cut away vs {b:.1%} of one wedge" for n, (a, b) in share.items()))

# [7] cutting through the stack: each wedge layer sees the same cut
n = 4
sh, p = designs[n]
alpha = 2 * np.pi / 2 ** n
layer_diffs = []
fx, fy, _ = fold_coords(n)
for k in range(2 ** n):
    m = (PHI >= k * alpha) & (PHI < (k + 1) * alpha) & (RHO < R - 3)
    layer_diffs.append(1 - p[m].mean())
check(7, "every layer of the folded stack is cut alike", max(layer_diffs) - min(layer_diffs) < 0.01,
      f"the 16 wedges of the four-fold design have cut shares from {min(layer_diffs):.2%} to {max(layer_diffs):.2%}")

# [8] no symmetry you didn't fold for
r90 = sym_mismatch(2, designs[2][0], "turn", 90)
check(8, "two folds do not give fourfold symmetry by accident", r90 > 0.01,
      f"turning the two-fold design by 90 degrees changes {r90:.1%} of the test points (by 180 degrees {sym[2][0]:.2%})")

# render
RED, CREAM = np.array([0.78, 0.10, 0.12]), np.array([0.97, 0.94, 0.87])
def show(p):
    img = np.ones((S, S, 3)) * CREAM
    img[p] = RED
    sh_ = cv2.GaussianBlur(p.astype(np.float32), (0, 0), 2.0)
    img = np.where(p[..., None], img, img * (1 - 0.12 * np.roll(np.roll(sh_, 3, 0), 3, 1)[..., None]))
    return img

fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ax = fig.add_axes([0.33, 0.05, 0.36, 0.86]); ax.imshow(show(designs[4][1])); ax.axis("off")
ax.set_title(f"four folds: 16 layers, 8 mirror lines, {meas[4]} holes", fontsize=12)
ax = fig.add_axes([0.71, 0.5, 0.27, 0.44]); ax.imshow(show(designs[2][1])); ax.axis("off")
ax.set_title(f"two folds: 4 layers, 2 mirror lines, {meas[2]} holes", fontsize=10)
wedge_img = show(designs[4][1]).copy()
fx, fy, alpha = fold_coords(4)
outside_wedge = ~((PHI <= alpha) & (RHO <= R + 4))
wedge_img[outside_wedge] = wedge_img[outside_wedge] * 0.25 + CREAM * 0.75
ax = fig.add_axes([0.02, 0.5, 0.29, 0.44]); ax.imshow(wedge_img); ax.axis("off")
for x, y, r, kind in designs[4][0]:
    ax.add_patch(plt.Circle((C + x, C - y), r, fill=False, ec={"in": "k", "fold0": "#1f77b4", "fold1": "#2ca02c", "centre": "#9467bd", "rim": "#ff7f0e"}[kind], lw=1.2))
ax.set_title("the folded wedge and its cuts (blue/green: across a fold)", fontsize=10)
ax = fig.add_axes([0.05, 0.08, 0.24, 0.3])
ds = np.arange(0, 180, 0.5)
ax.plot(ds, [sym_mismatch(4, designs[4][0], "mirror", d) * 100 for d in ds], color="#7a1f1f")
ax.set_xlabel("mirror line angle (degrees)"); ax.set_ylabel("mismatch (%)"); ax.set_facecolor("#efe9dd")
ax.set_title("four folds: 8 angles mirror exactly", fontsize=10)
ax = fig.add_axes([0.74, 0.08, 0.22, 0.3]); ax.axis("off")
rows = [("folds", "2", "4"), ("layers", "4", "16"), ("mirror lines", f"{counts[2]}", f"{counts[4]}"),
        ("holes pred / counted", f"{pred[2]} / {meas[2]}", f"{pred[4]} / {meas[4]}"),
        ("cut away", f"{share[2][0]:.0%}", f"{share[4][0]:.0%}")]
for i, row in enumerate(rows):
    for j, cell in enumerate(row):
        ax.text([0, 0.62, 0.86][j], 0.9 - i * 0.18, cell, fontsize=10, transform=ax.transAxes,
                color="#333" if i else "#000", weight="bold" if i == 0 else "normal")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
