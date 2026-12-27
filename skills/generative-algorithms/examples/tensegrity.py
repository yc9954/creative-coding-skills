"""Tensegrity prisms: let struts push against a net of cables until they settle, then check the twist and the self-stress.

From the Wikipedia article on tensegrity: compression members sit inside a continuous net of tension and do not touch
each other (Snelson's X-Piece of 1948, Fuller's word "tensegrity"); the three-rod prism (T3) has 3 rods and 6 tendons
around two triangles, its stable top and bottom triangles are turned by 5 pi/6 (150 degrees) relative to each other,
and a self-equilibrium with parallel base triangles twisted by pi/6 (30 degrees) is described too; it has a unique
self-stress state with opposite signs in rods and cables; any linear transformation of a tensegrity is a tensegrity.

Our version (own code): dynamic relaxation with tension-only cables (pulled shorter than their spans) and stiff
struts (pushed longer), all nodes free. We measure the twist, the forces, the equilibrium matrix's null space (the
self-stress states) and the effect of a random linear map, for prisms with 3 to 6 struts.

Run: python3 tensegrity.py --out tensegrity.png      (numpy + matplotlib, under a minute)
"""
import argparse, sys, time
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
ap.add_argument("--out", default="tensegrity.png")
args = ap.parse_args()

def members(n):
    cab = [(i, (i + 1) % n) for i in range(n)] + [(n + i, n + (i + 1) % n) for i in range(n)] + [(i, n + i) for i in range(n)]
    st = [(i, n + (i + 1) % n) for i in range(n)]
    return np.array(cab), np.array(st)

def relax(n, twist0=40.0, seed=0, steps=12000, X0=None):
    rng = np.random.default_rng(seed)
    a = 2 * np.pi / n
    if X0 is None:
        B = np.array([[np.cos(i * a), np.sin(i * a), 0] for i in range(n)])
        T = np.array([[np.cos(i * a + np.radians(twist0)), np.sin(i * a + np.radians(twist0)), 1.2] for i in range(n)])
        X = np.vstack([B, T]) + rng.normal(0, 0.01, (2 * n, 3))
    else:
        X = X0.copy()
    cab, st = members(n)
    Lc = np.r_[np.full(2 * n, 0.9 * 2 * np.sin(np.pi / n)), np.full(n, 1.0)]
    Ls = 2.2
    V = np.zeros_like(X)
    for _ in range(steps):
        F = np.zeros_like(X)
        d = X[cab[:, 1]] - X[cab[:, 0]]; L = np.linalg.norm(d, axis=1)
        f = (8 * np.maximum(L - Lc, 0) / L)[:, None] * d
        np.add.at(F, cab[:, 0], f); np.add.at(F, cab[:, 1], -f)
        d = X[st[:, 1]] - X[st[:, 0]]; L = np.linalg.norm(d, axis=1)
        f = (200 * (L - Ls) / L)[:, None] * d
        np.add.at(F, st[:, 0], f); np.add.at(F, st[:, 1], -f)
        V = 0.9 * V + 0.002 * F
        X = X + V
    return X, F

def twist(X, n):
    B, T = X[:n, :2] - X[:n, :2].mean(0), X[n:, :2] - X[n:, :2].mean(0)
    return np.degrees(np.arctan2(T[:, 1], T[:, 0]) - np.arctan2(B[:, 1], B[:, 0])) % 360

def eq_matrix(X, n):
    cab, st = members(n)
    mem = np.vstack([cab, st])
    A = np.zeros((3 * len(X), len(mem)))
    for m, (i, j) in enumerate(mem):
        d = X[i] - X[j]
        A[3 * i:3 * i + 3, m] = d; A[3 * j:3 * j + 3, m] = -d
    return A, len(cab)

# [1, 2] the T3 prism settles: forces vanish, cables pull, struts push
X3, F3 = relax(3)
cab, st = members(3)
Lc_now = np.linalg.norm(X3[cab[:, 1]] - X3[cab[:, 0]], axis=1); Lc0 = np.r_[np.full(6, 0.9 * 2 * np.sin(np.pi / 3)), np.full(3, 1.0)]
Ls_now = np.linalg.norm(X3[st[:, 1]] - X3[st[:, 0]], axis=1)
check(1, "relaxation reaches equilibrium", np.abs(F3).max() < 1e-6, f"largest leftover force {np.abs(F3).max():.1e}")
check(2, "every cable is stretched (in tension) and every strut squeezed (in compression)", np.all(Lc_now > Lc0) and np.all(Ls_now < 2.2),
      f"cable stretch {np.round(Lc_now - Lc0, 4)}; strut squeeze {np.round(2.2 - Ls_now, 5)}")

# [3] the twist: 30 degrees between cable-joined corners, 150 between the two ends of each strut, triangles parallel
tw = twist(X3, 3)
strut_tw = (tw + 120) % 360
nb = np.cross(X3[1] - X3[0], X3[2] - X3[0]); nt = np.cross(X3[4] - X3[3], X3[5] - X3[3])
par = np.degrees(np.arccos(min(1.0, abs(nb @ nt) / np.linalg.norm(nb) / np.linalg.norm(nt))))   # angle between the triangles' planes
check(3, "the triangles sit in parallel planes, turned 30 degrees (corner to cable-joined corner) = 150 degrees (strut end to strut end)", np.allclose(tw, 30, atol=0.01) and np.allclose(strut_tw, 150, atol=0.01) and par < 1e-4,
      f"twist {np.round(tw, 3)}; along the struts {np.round(strut_tw, 3)}; angle between the triangle planes {par:.1e} degrees")

# [4] struts do not touch each other
def seg_dist(p1, q1, p2, q2, k=200):
    s = np.linspace(0, 1, k)
    A = p1 + s[:, None] * (q1 - p1); B = p2 + s[:, None] * (q2 - p2)
    return np.min(np.linalg.norm(A[:, None] - B[None], axis=2))
dmin = min(seg_dist(X3[a], X3[b], X3[c], X3[d]) for (a, b), (c, d) in [(st[i], st[j]) for i in range(3) for j in range(i + 1, 3)])
check(4, "the struts never touch", dmin > 0.2, f"closest approach between struts {dmin:.3f} (strut length {Ls_now.mean():.3f})")

# [5] exactly one self-stress state at the settled shape, cables and struts with opposite signs; none at other twists
A, nc = eq_matrix(X3, 3)
U, S, Vt = np.linalg.svd(A)
q = Vt[-1]; q = q * np.sign(q[0])
def regular(tw_deg, h):
    a = 2 * np.pi / 3
    B = np.array([[np.cos(i * a), np.sin(i * a), 0] for i in range(3)])
    r = np.linalg.norm(X3[3:, :2] - X3[3:, :2].mean(0), axis=1).mean() / np.linalg.norm(X3[:3, :2] - X3[:3, :2].mean(0), axis=1).mean()
    T = np.array([[r * np.cos(i * a + np.radians(tw_deg)), r * np.sin(i * a + np.radians(tw_deg)), h] for i in range(3)])
    return np.vstack([B, T])
h = np.ptp(X3[:, 2]) / np.linalg.norm(X3[:3, :2] - X3[:3, :2].mean(0), axis=1).mean()
smin = {d: np.linalg.svd(eq_matrix(regular(d, h), 3)[0], compute_uv=False)[-1] for d in (10, 20, 30, 40, 50)}
check(5, "one self-stress state (cables +, struts -) at 30 degrees, none at other twists", S[-1] / S[0] < 1e-8 and S[-2] / S[0] > 1e-3 and np.all(q[:nc] > 0) and np.all(q[nc:] < 0) and smin[30] < 1e-9 and min(smin[d] for d in (10, 20, 40, 50)) > 1e-3,
      f"smallest singular values {S[-1] / S[0]:.1e}, next {S[-2] / S[0]:.3f}; regular prism at 10..50 degrees: {[f'{v:.1e}' for v in smin.values()]}")

# [6] any linear map of a tensegrity is a tensegrity: the same force densities balance the mapped nodes
rng = np.random.default_rng(3)
Mlin = np.eye(3) + 0.4 * rng.normal(size=(3, 3))
Xm = X3 @ Mlin.T
res = np.abs(eq_matrix(Xm, 3)[0] @ q).max()
check(6, "after a random linear map the same cable and strut force densities still balance every node", res < 1e-9 and np.linalg.det(Mlin) != 0, f"residual {res:.1e} with det {np.linalg.det(Mlin):.2f}")

# [7] it is stable: pushed and released, it returns to the same twist
Xp = X3 + np.random.default_rng(9).normal(0, 0.08, X3.shape)
Xr, _ = relax(3, X0=Xp)
check(7, "after a push it settles back to the same twist", np.allclose(twist(Xr, 3), 30, atol=0.01), f"twist after the push {np.round(twist(Xr, 3), 3)}")

# [8] prisms with more struts: our runs land on 90 - 180/n between joined corners (90 + 180/n along the struts)
tws = {}
for n in (4, 5, 6):
    Xn, _ = relax(n)
    tws[n] = float(np.mean(twist(Xn, n)))
check(8, "4, 5 and 6-strut prisms settle at 90 - 180/n degrees", all(abs(tws[n] - (90 - 180 / n)) < 0.05 for n in tws),
      ", ".join(f"n={n}: {tws[n]:.2f} (predicted {90 - 180 / n:.2f}, along struts {tws[n] + 360 / n:.2f})" for n in tws))

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#14161b")
for k, n in enumerate((3, 4, 5, 6)):
    Xn = X3 if n == 3 else relax(n)[0]
    ax = fig.add_axes([0.0 + k * 0.19, 0.38, 0.2, 0.58], projection="3d", facecolor="#14161b")
    c, s = members(n)
    for i, j in c:
        ax.plot(*Xn[[i, j]].T, color="#8fd0ff", lw=1.2)
    for i, j in s:
        ax.plot(*Xn[[i, j]].T, color="#ffb347", lw=5, solid_capstyle="round")
    ax.scatter(*Xn.T, color="white", s=12)
    ax.set_box_aspect((1, 1, 1)); ax.set_axis_off(); ax.view_init(22, 30 + 15 * k)
    ax.set_title(f"{n} struts, twist {np.mean(twist(Xn, n)):.1f} degrees", color="#e9eef5", fontsize=10)
ax = fig.add_axes([0.79, 0.45, 0.19, 0.45], facecolor="#1d2028")
ds = np.linspace(0, 60, 121)
sv = [np.linalg.svd(eq_matrix(regular(d, h), 3)[0], compute_uv=False)[-1] for d in ds]
ax.semilogy(ds, np.maximum(sv, 1e-16), color="#ffb347"); ax.axvline(30, color="#8fd0ff", ls="--", lw=0.8)
ax.set_xlabel("twist (degrees)", color="#c9d1dc"); ax.set_ylabel("smallest singular value", color="#c9d1dc"); ax.tick_params(colors="#c9d1dc")
ax.set_title("a self-stress exists only at 30 degrees", color="#e9eef5", fontsize=10)
ax = fig.add_axes([0.06, 0.08, 0.4, 0.24], facecolor="#1d2028")
labels = [f"cable {i}" for i in range(nc)] + [f"strut {i}" for i in range(3)]
ax.bar(range(len(q)), q / np.abs(q).max(), color=["#8fd0ff"] * nc + ["#ffb347"] * 3)
ax.set_xticks(range(len(q))); ax.set_xticklabels(labels, rotation=60, fontsize=7, color="#c9d1dc"); ax.tick_params(colors="#c9d1dc")
ax.set_title("the self-stress: force densities (cables pull, struts push)", color="#e9eef5", fontsize=10)
ax = fig.add_axes([0.55, 0.06, 0.2, 0.3], projection="3d", facecolor="#14161b")
for i, j in members(3)[0]:
    ax.plot(*Xm[[i, j]].T, color="#8fd0ff", lw=1.2)
for i, j in members(3)[1]:
    ax.plot(*Xm[[i, j]].T, color="#ffb347", lw=4)
ax.set_axis_off(); ax.set_title("same prism after a random linear map", color="#e9eef5", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
