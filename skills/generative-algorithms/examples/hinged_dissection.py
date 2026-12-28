"""Hinged dissection: Dudeney's four pieces that swing an equilateral triangle into a square.

Source read: Wikipedia, Haberdasher's problem (Dudeney posed it in 1907: dissect an equilateral triangle into a square
with four pieces; one of the simplest regular polygon to square dissections; a December 2024 preprint by Demaine,
Kamata and Uehara claims no dissection with three or fewer polygonal pieces exists; tangram and Ostomachion as other
dissections). The page gives no construction.

The construction used here is the classic ruler-and-compass one (bisect AB at D and BC at E; extend AE to F with
EF = EB; the semicircle on AF meets the extension of EB at H, so EH is the mean proportional of AE and EB and is the
square's side; mark J on AC with EJ = EH, K on AC with JK = EB; drop perpendiculars from D and K onto EJ at L and M).
It is written from that description, not copied. Everything below is measured: the pieces are rasterised, each hinge
is swung, and the result is compared with a square. Paper thickness and hinge play are not modelled.
Run: python hinged_dissection.py --out hinged_dissection.png
"""
import argparse, sys, time, itertools
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="hinged_dissection.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

h = np.sqrt(3) / 2
A, B, C = np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([0.5, h])
D, E = (A + B) / 2, (B + C) / 2
F = E + (E - A) / np.linalg.norm(E - A) * np.linalg.norm(B - E)
G, R = (A + F) / 2, np.linalg.norm(F - A) / 2
u = (B - E) / np.linalg.norm(B - E)
bq, cq = 2 * u @ (E - G), (E - G) @ (E - G) - R * R
H = E + u * (-bq + np.sqrt(bq * bq - 4 * cq)) / 2
side = np.linalg.norm(H - E)
w = (C - A) / np.linalg.norm(C - A)
bq, cq = 2 * w @ (A - E), (A - E) @ (A - E) - side * side
tJ = min(r for r in np.roots([1, bq, cq]).real if 0 <= r <= 1)
J = A + tJ * w; K = J + 0.5 * w
def foot(P, a, b):
    d = (b - a) / np.linalg.norm(b - a); return a + ((P - a) @ d) * d
L, M = foot(D, E, J), foot(K, E, J)

# 1. the compass step gives the right side length
area_tri = np.sqrt(3) / 4
check(1, "the semicircle step makes EH the mean proportional of AE and EB, which is exactly the side of a square of the triangle's area",
      abs(side ** 2 - area_tri) < 1e-12 and abs(side ** 2 - np.linalg.norm(E - A) * np.linalg.norm(B - E)) < 1e-12,
      f"EH = {side:.6f}, EH^2 = {side ** 2:.6f}, triangle area {area_tri:.6f}, AE x EB = {np.linalg.norm(E - A) * np.linalg.norm(B - E):.6f}; J is {tJ:.4f} of the way up AC, K at {tJ + 0.5:.4f}")

pieces = {"ADLJ": np.array([A, D, L, J]), "DBEL": np.array([D, B, E, L]), "ECKM": np.array([E, C, K, M]), "JMK": np.array([J, M, K])}
def poly_area(P): x, y = P.T; return 0.5 * abs(x @ np.roll(y, -1) - y @ np.roll(x, -1))
areas = {k: poly_area(v) for k, v in pieces.items()}

N = 400
def raster(polys, lo, hi):
    xs = np.linspace(lo[0], hi[0], N); ys = np.linspace(lo[1], hi[1], N)
    X, Y = np.meshgrid(xs, ys); pts = np.c_[X.ravel(), Y.ravel()]
    cnt = np.zeros(len(pts), int)
    for P in polys: cnt += Path(P).contains_points(pts).astype(int)
    return cnt.reshape(N, N), (xs[1] - xs[0]) * (ys[1] - ys[0])
cnt0, da0 = raster(list(pieces.values()), (-0.1, -0.1), (1.1, 1.0))
tri_mask = Path(np.array([A, B, C])).contains_points(np.c_[np.meshgrid(np.linspace(-0.1, 1.1, N), np.linspace(-0.1, 1.0, N))[0].ravel(), np.meshgrid(np.linspace(-0.1, 1.1, N), np.linspace(-0.1, 1.0, N))[1].ravel()]).reshape(N, N)
check(2, "the cuts EJ, DL and KM split the triangle into four pieces that cover it once",
      abs(sum(areas.values()) - area_tri) < 1e-12 and (cnt0 > 1).sum() * da0 < 2e-3 and ((cnt0 >= 1) != tri_mask).sum() * da0 < 5e-3,
      "areas " + ", ".join(f"{k} {v:.4f}" for k, v in areas.items()) + f", sum {sum(areas.values()):.6f}; doubly covered {(cnt0 > 1).sum() * da0:.1e}")

def rot(P, c, a):
    R_ = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); return (P - c) @ R_.T + c

def swing(t1, t2, t3):
    """Chain ADLJ -D- DBEL -E- ECKM -K- JMK with DBEL held still; each hinge turns by its angle."""
    out = {"DBEL": pieces["DBEL"], "ADLJ": rot(pieces["ADLJ"], D, t1)}
    ECKM = rot(pieces["ECKM"], E, t2); Kp = rot(K, E, t2)
    JMK = rot(rot(pieces["JMK"], K, t3), E, t2)
    out["ECKM"], out["JMK"] = ECKM, JMK
    return out

def squareness(polys):
    """Turn so EJ is horizontal, then compare the union with its bounding box."""
    ang = -np.arctan2(*(J - E)[::-1])
    P2 = [rot(p, E, ang) for p in polys]
    allp = np.vstack(P2); lo, hi = allp.min(0), allp.max(0)
    cnt, da = raster(P2, lo, hi)
    return (hi - lo), float((cnt >= 1).mean()), float((cnt > 1).sum() * da)

# 3. try every hinge setting in quarter turns: exactly one makes a square
res = {}
for a1, a2, a3 in itertools.product((0, 90, 180, 270), repeat=3):
    dims, fill, over = squareness(list(swing(*np.radians([a1, a2, a3])).values()))
    res[(a1, a2, a3)] = (dims, fill, over)
good = [k for k, (d, f, o) in res.items() if f > 0.985 and o < 1e-3 and abs(d[0] - d[1]) < 5e-3]
dims, fill, over = res[good[0]] if good else (np.zeros(2), 0, 1)
check(3, "of the 64 quarter-turn settings of the three hinges, exactly one closes the pieces into a square of side EH",
      len(good) == 1 and np.all(np.abs(dims - side) < 5e-3),
      f"settings that work: {good}; square {dims[0]:.4f} x {dims[1]:.4f} (EH = {side:.4f}), fill {fill:.4f} (edge pixels at {N} px), overlap {over:.1e}; "
      f"next best setting fills {sorted(v[1] for v in res.values())[-2]:.3f}")

# 4. a half turn can go either way at each hinge: which direction choices swing without two pieces overlapping?
def worst_overlap(angles, steps=25):
    worst = 0.0
    for f in np.linspace(0, 1, steps):
        polys = list(swing(*(angles * f)).values()); allp = np.vstack(polys)
        cnt, da = raster(polys, allp.min(0) - 0.01, allp.max(0) + 0.01); worst = max(worst, float((cnt > 1).sum() * da))
    return worst
dirs = {sg: worst_overlap(np.radians(180) * np.array(sg)) for sg in itertools.product((1, -1), repeat=3)}
free = [sg for sg, v in dirs.items() if v < 1e-3]
target = np.radians(180) * np.array(free[0] if free else (1, 1, 1))
check(4, "turning all three hinges together, some choices of turning direction swing the pieces without any two overlapping (sampled at 25 steps, flat in the plane), others collide",
      len(free) >= 1 and len(free) < 8,
      "; ".join(f"{''.join('+' if s > 0 else '-' for s in sg)}: worst overlap {v:.3f}" for sg, v in dirs.items()))

# ---------------- render ----------------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="white")
cols = {"ADLJ": "#e07a5f", "DBEL": "#3d405b", "ECKM": "#81b29a", "JMK": "#f2cc8f"}
n = 6
for i, f in enumerate(np.linspace(0, 1, n)):
    ax = fig.add_axes([0.01 + i * 0.165, 0.40, 0.16, 0.56])
    for k, P in swing(*(target * f)).items():
        ax.add_patch(plt.Polygon(P, fc=cols[k], ec="k", lw=1, alpha=0.9))
    for p in (D, E): ax.plot(*p, "wo", ms=5, mec="k")
    ax.set_aspect("equal"); ax.set_xlim(-0.5, 1.7); ax.set_ylim(-0.9, 1.6); ax.axis("off"); ax.set_title(f"swing {f:.0%}", fontsize=9)
ax = fig.add_axes([0.03, 0.03, 0.3, 0.36])
for k, P in pieces.items(): ax.add_patch(plt.Polygon(P, fc=cols[k], ec="k", lw=1))
for nm, p in dict(A=A, B=B, C=C, D=D, E=E, J=J, K=K, L=L, M=M, H=H, F=F).items():
    ax.plot(*p, "k.", ms=4); ax.text(p[0] + 0.02, p[1] + 0.02, nm, fontsize=8)
th = np.linspace(-np.pi, 0, 100); ax.plot(G[0] + R * np.cos(th + np.arctan2(*(F - A)[::-1])), G[1] + R * np.sin(th + np.arctan2(*(F - A)[::-1])), "0.6", lw=0.8)
ax.plot(*np.array([A, F]).T, "0.6", lw=0.8); ax.plot(*np.array([E, H]).T, "0.6", lw=0.8)
ax.set_aspect("equal"); ax.axis("off"); ax.set_title("construction: EH is the square's side", fontsize=9)
ax = fig.add_axes([0.38, 0.06, 0.3, 0.3])
ax.bar(range(64), [res[k][1] for k in res], color=["#81b29a" if k in good else "0.7" for k in res])
ax.set_ylim(0.6, 1.01); ax.set_xlabel("hinge setting (64 quarter-turn combinations)", fontsize=8); ax.set_ylabel("fill of bounding box", fontsize=8); ax.tick_params(labelsize=7)
ax.set_title("only one setting gives a square", fontsize=9)
fig.text(0.72, 0.2, f"side EH = {side:.5f}\narea check: EH^2 = {side ** 2:.5f} = sqrt(3)/4\n4 pieces, 3 hinges (D, E, K)", fontsize=9)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
