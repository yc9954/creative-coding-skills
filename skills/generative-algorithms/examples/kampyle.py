"""Kampyle of Eudoxus x^4 = a^2 (x^2 + y^2), checked against every formula
on the Wikipedia page.

Checks:
 1. three forms agree: the parametric points (a sec t, a tan t sec t) lie on
    the Cartesian quartic and on the polar curve r = a sec^2 theta; the
    curve is symmetric about both axes, meets the x axis only at (+-a, 0)
    and has no real points with |x| < a (the origin, a solution of the
    quartic, is excluded on the page and isolated here)
 2. inflections: the curvature changes sign exactly four times, at
    (+-a sqrt6/2, +-a sqrt3/2)
 3. the page's Catalan series for the top half, y = x^2/a - (a/2) sum
    C_n (a/(2x))^(2n), converges to the exact branch, the error falling
    with each term
 4. the top half closes in on the parabola y = x^2/a - a/2 (the series'
    first term, our reading of the page's cut-off sentence): the gap
    falls like a^3/(8 x^2)
 5. render
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 5
fails = 0
def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {name}: {'ok' if ok else 'FAIL'} ({msg})")
    if not ok: fails += 1

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="kampyle.png")
args = ap.parse_args(); t0 = time.time()
a = 1.3

# 1. three forms
t = np.linspace(-1.5, 1.5, 6001)
P = np.c_[a/np.cos(t), a*np.tan(t)/np.cos(t)]
cart = np.max(np.abs(P[:, 0]**4 - a*a*(P[:, 0]**2 + P[:, 1]**2)) / P[:, 0]**4)
th = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(*P.T)
pol = np.max(np.abs(r - a/np.cos(th)**2) / r)
def on_curve(Z, tol=1e-9): return np.abs(Z[:, 0]**4 - a*a*(Z[:, 0]**2 + Z[:, 1]**2)) <= tol*np.maximum(1, Z[:, 0]**4)
mir = [on_curve(P*np.array(s)).all() for s in ((-1, 1), (1, -1), (-1, -1))]
xi = P[np.abs(P[:, 1]) < 1e-12][:, 0]
gx = np.linspace(-a*0.999, a*0.999, 801); gy = np.linspace(-5, 5, 801); GX, GY = np.meshgrid(gx, gy)
F = GX**4 - a*a*(GX**2 + GY**2)
no_inner = bool(np.all(F[np.abs(GX) > 1e-9] < 0))
check(1, "three forms", cart < 1e-12 and pol < 1e-12 and all(mir) and np.allclose(np.abs(xi), a) and no_inner,
      f"parametric points on x^4 = a^2(x^2+y^2) to {cart:.1e} and on r = a sec^2 to {pol:.1e}; mirror images on the curve {mir}; "
      f"right branch meets the x axis only at x = {sorted(set(np.round(xi, 9).tolist()))} (the mirror gives -a); quartic negative everywhere with 0 < |x| < a ({F.size} grid points), "
      f"so the origin is an isolated solution")

# 2. inflections
tt = np.linspace(-1.55, 1.55, 400001)
x, y = a/np.cos(tt), a*np.tan(tt)/np.cos(tt)
dx, dy = np.gradient(x, tt), np.gradient(y, tt); ddx, ddy = np.gradient(dx, tt), np.gradient(dy, tt)
kap = dx*ddy - dy*ddx
idx = np.where(np.sign(kap[1:]) != np.sign(kap[:-1]))[0]
pts = [(x[i], y[i]) for i in idx]
pred = (a*math.sqrt(6)/2, a*math.sqrt(3)/2)
err = max(min(math.hypot(abs(px) - pred[0], abs(py) - pred[1]) for _ in [0]) for px, py in pts) if pts else 1
# right branch gives two; the left branch (t + pi) mirrors them
check(2, "inflections", len(pts) == 2 and err < 1e-4,
      f"right branch: curvature changes sign at " + ", ".join(f"({px:.6f}, {py:.6f})" for px, py in pts) +
      f"; the mirror branch adds two more, four in all, at (+-a sqrt6/2, +-a sqrt3/2) = (+-{pred[0]:.6f}, +-{pred[1]:.6f})")

# 3. Catalan series
def catalan(n): return math.comb(2*n, n)//(n + 1)
rows, errs = [], []
for X in (2*a, 4*a):
    exact = X*X/a*math.sqrt(1 - a*a/(X*X))
    e = []
    S = 0.0
    for n in range(0, 25):
        S += catalan(n)*(a/(2*X))**(2*n)
        e.append(abs(X*X/a - a/2*S - exact))
    errs.append(e)
    rows.append(f"x = {X/a:.0f}a: error after 1, 3, 10, 25 terms {e[0]:.1e}, {e[2]:.1e}, {e[9]:.1e}, {e[24]:.1e}")
mono = all(all(e[i + 1] < e[i] for i in range(len(e) - 1) if e[i + 1] > 1e-13) for e in errs)
check(3, "Catalan series", mono and max(e[-1] for e in errs) < 1e-12, "; ".join(rows))

# 4. the parabola it approaches
Xs = np.array([3, 10, 30, 100, 300])*a
gap = Xs*Xs/a*np.sqrt(1 - a*a/(Xs*Xs)) - (Xs*Xs/a - a/2)
ratio = gap / (a**3/(8*Xs*Xs))
check(4, "asymptotic parabola", abs(gap[-1]) < 1e-4 and abs(ratio[-1] + 1) < 1e-3,
      "branch minus (x^2/a - a/2) at x/a = 3, 10, 30, 100, 300: " + ", ".join(f"{g:.2e}" for g in gap) +
      f"; times 8x^2/a^3: {ratio[-1]:.5f}")

# 5. render
fig, axs = plt.subplots(1, 2, figsize=(14, 6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
tp = np.linspace(-1.35, 1.35, 3000)
for s in (1, -1):
    axs[0].plot(s*a/np.cos(tp), a*np.tan(tp)/np.cos(tp), color="#f5a623", lw=2)
xx = np.linspace(-4.5, 4.5, 500); axs[0].plot(xx, xx*xx/a - a/2, "--", color="#4ecdc4", lw=1); axs[0].plot(xx, -(xx*xx/a - a/2), "--", color="#4ecdc4", lw=1)
for sx in (1, -1):
    for sy in (1, -1): axs[0].plot(sx*pred[0], sy*pred[1], "o", color="#ef5350", ms=6)
axs[0].axvspan(-a, a, color="#c792ea", alpha=0.08)
axs[0].set_xlim(-4.5, 4.5); axs[0].set_ylim(-12, 12); axs[0].set_title("kampyle, inflections, parabolas y = +-(x^2/a - a/2)", color="#e6e6e6")
for k, e in enumerate(errs):
    axs[1].semilogy(range(1, 26), np.maximum(e, 1e-17), "o-", ms=3, color=["#f5a623", "#4ecdc4"][k], label=f"x = {2*(k+1)}a")
axs[1].legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6"); axs[1].set_xlabel("Catalan terms", color="#9aa0a6")
axs[1].set_title("error of the Catalan series", color="#e6e6e6")
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
