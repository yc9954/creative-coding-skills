"""Pop-up card V-fold: a single cut across the spine plus two fold lines to one spine point, solved as a rigid vertex.

Sources read: Richard Hammack's review of O'Rourke's Pop-Up Geometry: in a V-fold "a single cut is made in a paper
rectangle that is folded along a spine" and "two additional fold lines join the two endpoints of the cut to a point
on the spine". Li, Ju, Gu and Hu, A Geometric Study of V-style Pop-ups: Theories and Algorithms: general v-style
pop-ups need an angle condition (gamma + delta > pi, alpha + beta + gamma + delta > 2 pi, gamma - alpha = delta -
beta > 0) and must fold flat as the fold angle goes to 0; similar conditions were studied for simple v-folds.

Our model (own code): the vertex O on the spine has four creases in the flat sheet: the spine below O (the card's
valley), the spine above O up to the cut (the piece's centre crease, now a mountain) and the two fold lines at
angles phi1, phi2 from it. With the card open by theta, the fold lines u, v sit in the two halves, and the centre
crease c must keep its paper angles to them: c.u = cos(phi1), c.v = cos(phi2), |c| = 1. That is a line meeting the
unit sphere, solved directly; one root is the unfolded spine, the other the popped-up piece.

Run: python3 popup_vfold.py --out popup_vfold.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="popup_vfold.png")
args = ap.parse_args()

S = np.array([1.0, 0.0, 0.0])                                 # spine direction (from O toward the cut)
def halves(th):
    return np.array([0.0, 1.0, 0.0]), np.array([0.0, np.cos(th), np.sin(th)])
def solve(p1, p2, th):
    """Centre crease direction of the popped piece, or None if the vertex cannot reach this card angle."""
    eb, ef = halves(th)
    u = np.cos(p1) * S + np.sin(p1) * eb; v = np.cos(p2) * S + np.sin(p2) * ef
    A = np.array([u, v]); b = np.array([np.cos(p1), np.cos(p2)])
    p = np.linalg.lstsq(A, b, rcond=None)[0]
    d = np.cross(u, v); n = np.linalg.norm(d)
    if n < 1e-12:
        return None, u, v
    d /= n
    B, C = 2 * p @ d, p @ p - 1
    disc = B * B - 4 * C
    if disc < 0:
        return None, u, v
    roots = [p + t * d for t in ((-B + np.sqrt(disc)) / 2, (-B - np.sqrt(disc)) / 2)]
    return max(roots, key=lambda c: np.linalg.norm(c - S)), u, v

TH = np.radians(np.linspace(1, 179, 179))
phi = np.radians(40)

# [1] flat-foldability of the vertex in the flat sheet (Kawasaki and Maekawa)
def sectors(p1, p2):
    return np.degrees([p1, p2, np.pi - p2, np.pi - p1])       # centre, v, spine below, u, back to centre
sym, asym = sectors(phi, phi), sectors(np.radians(40), np.radians(50))
alt = lambda s: (s[0] + s[2], s[1] + s[3])
check(1, "the symmetric vertex satisfies Kawasaki (alternate angles sum to 180) and Maekawa; 40/50 does not", np.allclose(alt(sym), 180) and not np.allclose(alt(asym), 180),
      f"sectors {np.round(sym, 1)} -> {np.round(alt(sym), 1)}; 40/50 sectors -> {np.round(alt(asym), 1)}; creases: 1 mountain (centre) and 3 valleys, |M - V| = 2")

# [2] the direct solve matches our closed form for the symmetric case
def closed(p, th):
    y = 2 * np.tan(p) / (1 / np.cos(p) ** 2 + np.tan(th / 2) ** 2)
    return np.array([1 - y * np.tan(p), y, y * np.tan(th / 2)])
err = max(np.linalg.norm(solve(phi, phi, t)[0] - closed(phi, t)) for t in TH)
check(2, "the line-sphere solve matches c = (1 - y tan(phi), y, y tan(theta/2)) with y = 2 tan(phi) / (sec^2(phi) + tan^2(theta/2))", err < 1e-9,
      f"largest difference over 179 angles {err:.1e} (we derived the formula from the two dot-product conditions)")

# [3] the piece is rigid: cut endpoints A = r u, B = r v and tip T = d c keep every distance
r = 4.0; d = r * np.cos(phi)                                   # straight cut perpendicular to the spine
def piece(p1, p2, th, r=r):
    c, u, v = solve(p1, p2, th)
    return r * u, r * v, r * np.cos(p1) * c, c
def dists(th):
    A, B, T, _ = piece(phi, phi, th)
    return np.array([np.linalg.norm(A), np.linalg.norm(B), np.linalg.norm(T), np.linalg.norm(A - T), np.linalg.norm(B - T)])
D = np.array([dists(t) for t in TH])
check(3, "the two piece triangles keep all their side lengths while the card opens", np.abs(D - D[0]).max() < 1e-9,
      f"sides {np.round(D[0], 3)}; largest change {np.abs(D - D[0]).max():.1e}")

# [4] the centre crease rises in the bisecting plane of the card
bis = max(abs(np.arctan2(c[2], c[1]) - t / 2) for t in TH for c in [solve(phi, phi, t)[0]])
check(4, "the popped centre crease always lies in the plane halfway between the two card halves", bis < 1e-9, f"largest angle off the bisector {np.degrees(bis):.1e} degrees")

# [5] flat at both ends: c -> spine when open flat, c -> 2 phi inside the back half when shut
c_open = solve(phi, phi, np.radians(179.999))[0]; c_shut = solve(phi, phi, np.radians(0.001))[0]
ang_shut = np.degrees(np.arctan2(c_shut[1], c_shut[0]))
check(5, "the piece lies flat at both ends: on the spine when open flat, turned by 2 phi when shut", np.linalg.norm(c_open - S) < 1e-3 and abs(c_shut[2]) < 1e-4 and abs(ang_shut - 80) < 1e-3,
      f"open: {np.round(c_open, 4)}; shut: angle {ang_shut:.3f} degrees from the spine (2 phi = 80), height {c_shut[2]:.1e}")

# [6] where the tip lands when shut: it swings 2 phi off the spine, so check it stays on the card
Lcard = 6.0
tips = {}
for pd in (30, 40, 50, 60):
    p = np.radians(pd)
    T = r * np.cos(p) * solve(p, p, np.radians(0.001))[0]
    tips[pd] = (round(float(T[0]), 2), round(float(T[1]), 2))
check(6, "shut, the tip moves into the back half by r cos(phi) sin(2 phi) and below O when phi > 45", all(abs(tips[pd][1] - r * np.cos(np.radians(pd)) * np.sin(np.radians(2 * pd))) < 0.01 for pd in tips) and tips[60][0] < 0 < tips[30][0] and max(t[1] for t in tips.values()) < Lcard,
      f"tip (along spine, into back half) for phi 30..60: {tips}; all inside a {Lcard:g} cm half")

# [7] the symmetric piece never leaves the open wedge between the halves
def wedge_ok(p1, p2):
    lo = 1e9
    for t in TH:
        c = solve(p1, p2, t)[0]
        if c is None:
            return False, -1
        a = np.arctan2(c[2], c[1])
        lo = min(lo, a, t - a)
    return lo >= -1e-9, lo
okw, low = wedge_ok(phi, phi)
check(7, "the symmetric piece stays between the two halves at every angle", okw, f"smallest clearance to a half {np.degrees(low):.2f} degrees (0 only at the ends)")

# [8] an asymmetric single-sheet V-fold (40 / 50 degrees) swings through the back half: it can't be made from one sheet
okA, lowA = wedge_ok(np.radians(40), np.radians(50))
check(8, "a 40/50 degree V-fold passes through the card, as the failed Kawasaki test predicts", not okA and lowA < np.radians(-5),
      f"its centre crease goes {np.degrees(-lowA):.1f} degrees past a card half while opening")

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#f2ede4")
H, Lh = 10.0, Lcard
VF = [(2.0, 40, 3.2, "#d8644a", "#f09b7d"), (6.2, 55, 2.6, "#3f7fb0", "#8ec0e3")]   # (spine height of O, phi, r, colours)
for k, deg in enumerate((50, 90, 140)):
    th = np.radians(deg)
    ax = fig.add_axes([0.0 + k * 0.24, 0.33, 0.26, 0.62], projection="3d"); ax.computed_zorder = False
    eb, ef = halves(th)
    for e, col in ((eb, "#ffffff"), (ef, "#ece6da")):
        q = [np.zeros(3), H * S, H * S + Lh * e, Lh * e]
        ax.add_collection3d(Poly3DCollection([[tuple(p) for p in q]], facecolors=col, edgecolors="#9a8f7c", lw=0.8, zorder=1))
    for y0, pd, rr, c1, c2 in VF:
        p = np.radians(pd)
        A, B, T, _ = piece(p, p, th, rr)
        O = y0 * S
        tri = [[tuple(O), tuple(O + A), tuple(O + T)], [tuple(O), tuple(O + B), tuple(O + T)]]
        ax.add_collection3d(Poly3DCollection(tri, facecolors=[c1, c2], edgecolors="#3a2a1a", lw=0.7, zorder=2))
    ax.set_xlim(0, 10); ax.set_ylim(-1, 7); ax.set_zlim(0, 7)
    ax.view_init(26, -150); ax.set_axis_off(); ax.set_title(f"card open {deg} degrees", fontsize=11)
ax = fig.add_axes([0.76, 0.58, 0.22, 0.36])
for pd in (30, 40, 55, 70):
    p = np.radians(pd)
    hgt = [r * np.cos(p) * solve(p, p, t)[0][2] for t in TH]
    ax.plot(np.degrees(TH), hgt, label=f"phi = {pd}")
ax.set_xlabel("card angle (degrees)"); ax.set_ylabel("tip height above back half (cm)"); ax.legend(fontsize=8)
ax.set_title("how high the tip rises", fontsize=10)
ax = fig.add_axes([0.76, 0.1, 0.22, 0.36])
for (p1, p2), col in (((40, 40), "#3f7fb0"), ((40, 50), "#c43b2f")):
    a = [np.degrees(np.arctan2(solve(np.radians(p1), np.radians(p2), t)[0][2], solve(np.radians(p1), np.radians(p2), t)[0][1])) for t in TH]
    ax.plot(np.degrees(TH), a, color=col, label=f"{p1}/{p2} degrees")
ax.plot(np.degrees(TH), np.degrees(TH), "k--", lw=0.8, label="front half"); ax.axhline(0, color="k", lw=0.8)
ax.set_xlabel("card angle (degrees)"); ax.set_ylabel("centre crease angle (degrees)"); ax.legend(fontsize=8)
ax.set_title("must stay between 0 and the front half", fontsize=10)
ax = fig.add_axes([0.06, 0.04, 0.6, 0.26])                     # flat crease pattern
ax.add_patch(plt.Rectangle((0, -Lh), H, 2 * Lh, fc="white", ec="#5a4a3a"))
ax.plot([0, H], [0, 0], color="#2f5fa8", ls=(0, (6, 3)), lw=1.4)
for y0, pd, rr, c1, c2 in VF:
    p = np.radians(pd)
    Ax, Ay = y0 + rr * np.cos(p), rr * np.sin(p)
    ax.plot([Ax, Ax], [-Ay, Ay], color="#c43b2f", lw=2)                       # the cut
    ax.plot([y0, Ax], [0, Ay], color="#2f5fa8", ls=(0, (6, 3)), lw=1.6); ax.plot([y0, Ax], [0, -Ay], color="#2f5fa8", ls=(0, (6, 3)), lw=1.6)
    ax.plot([y0, Ax], [0, 0], color="white", lw=3); ax.plot([y0, Ax], [0, 0], color="#2f2f2f", ls=(0, (1, 2)), lw=1.6)
ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-0.3, H + 0.3)
ax.set_title("flat sheet (spine horizontal): red cuts, blue dashed valleys, black dotted mountains", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
