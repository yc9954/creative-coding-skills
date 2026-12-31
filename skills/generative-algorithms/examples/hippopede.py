"""Hippopede (horse fetter): the spiric section of a torus cut by a plane
parallel to its axis and tangent to its inner equator, (x^2+y^2)^2 =
c x^2 + d y^2, with Booth's ovals (d > 0) and Booth's lemniscates (d < 0).

Checks:
 1. the section of the torus made by a circle of radius a turning about an
    axis at distance b (Wikipedia's construction), cut by the plane
    x = b - a, fits (x^2+y^2)^2 = c x^2 + d y^2 on six tori; the fitted
    coefficients follow c = 4ab, d = 4b(a - b) (a closed form we fitted to
    the measurements), so b = 2a gives d = -c, the lemniscate of Bernoulli
 2. degree 4, bicircular, symmetric: a free quartic fit has a one-
    dimensional null space, its top-degree part is (x^2+y^2)^2 and every
    odd-power coefficient vanishes
 3. shapes: for d > 0 the origin is an isolated point (the quartic is 0
    there, the traced oval stays away); for d < 0 the curve crosses itself
    at the origin along tan^2 = -c/d, at +-45 deg for Bernoulli
 4. Booth's oval is convex only for d/c at or above a threshold, measured by
    bisection on the inflection count (general knowledge says 1/2)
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

def section(a, b, n=4000):
    """torus: circle of radius a about the z axis at distance b; plane x = b - a; returns (y, z)"""
    pts = []
    for y in np.linspace(-(a + b)*1.2, (a + b)*1.2, n):
        rho = math.sqrt((b - a)**2 + y*y); v = a*a - (rho - b)**2
        if v >= 0:
            z = math.sqrt(v); pts += [(y, z), (y, -z)]
    return np.array(pts)
def fit_cd(P):
    Y, Z = P[:, 0], P[:, 1]; A = np.c_[Y*Y, Z*Z]; rhs = (Y*Y + Z*Z)**2
    s = np.linalg.lstsq(A, rhs, rcond=None)[0]
    return s, float(np.max(np.abs(A @ s - rhs)) / np.max(rhs))
def polar(c, d, n=20000):
    th = np.linspace(0, 2*math.pi, n, endpoint=False); r2 = c*np.cos(th)**2 + d*np.sin(th)**2
    ok = r2 >= 0; r = np.sqrt(r2[ok]); return np.c_[r*np.cos(th[ok]), r*np.sin(th[ok])], th[ok]

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="hippopede.png")
args = ap.parse_args(); t0 = time.time()

# 1. spiric section
tori = [(1.0, 0.5), (1.0, 1.0), (1.0, 1.5), (1.0, 2.0), (0.5, 1.0), (0.3, 1.0)]
rows, ok1 = [], True
for a, b in tori:
    (c, d), e = fit_cd(section(a, b))
    ok1 &= e < 1e-12 and abs(c - 4*a*b) < 1e-9 and abs(d - 4*b*(a - b)) < 1e-9
    rows.append(f"a={a}, b={b}: c={c:.6f}, d={d:.6f} (rel. residual {e:.1e})")
check(1, "spiric section", ok1, "; ".join(rows) + "; c = 4ab, d = 4b(a - b) on all six, so (1, 2) is the lemniscate d = -c")

# 2. quartic, bicircular, symmetric
P = polar(3.0, -1.2)[0]; sc = np.max(np.abs(P)); x, y = P[:, 0]/sc, P[:, 1]/sc
ij = [(i, j) for i in range(5) for j in range(5 - i)]
M = np.array([x**i * y**j for i, j in ij]).T; nrm = np.linalg.norm(M, axis=0)
U, s, Vt = np.linalg.svd(M/nrm, full_matrices=False); v = Vt[-1]/nrm; v /= np.max(np.abs(v))
coef = {k: v[n] for n, k in enumerate(ij)}
top = np.array([coef[(4, 0)], coef[(2, 2)], coef[(0, 4)]]); top = top/top[0]
odd = max(abs(coef[k]) for k in ij if k[0] % 2 or k[1] % 2)
low = max(abs(coef[k]) for k in ij if sum(k) in (0, 1, 3))
check(2, "quartic and bicircular", s[-1] < 1e-12 and s[-2] > 1e-4 and np.max(np.abs(top - [1, 2, 1])) < 1e-9 and odd < 1e-9 and low < 1e-9,
      f"quartic null space: {s[-1]:.1e} then {s[-2]:.1e}; top-degree x^4 : x^2y^2 : y^4 = {top[0]:.6f} : {top[1]:.6f} : {top[2]:.6f}; "
      f"odd-power coefficients <= {odd:.1e}, constant/linear/cubic <= {low:.1e}")

# 3. the origin, on the traced torus sections
rows3, ok3 = [], True
for a, b in ((1.0, 0.5), (0.5, 0.3), (1.0, 1.5), (1.0, 2.0)):
    S = section(a, b, 40001); c, d = 4*a*b, 4*b*(a - b)
    rr = np.hypot(*S.T); dmin = float(np.min(rr))
    if d > 0:
        ok3 &= dmin > 0.1
        rows3.append(f"(a, b) = ({a}, {b}), d/c = {d/c:.2f}: section stays {dmin:.3f} from O, where the quartic is 0 (isolated point)")
    else:
        ang = np.degrees(np.mod(np.arctan2(S[:, 1], S[:, 0]), math.pi))[(rr < 0.03) & (rr > 1e-6)]
        lo_, hi_ = float(np.mean(ang[ang < 90])), float(np.mean(ang[ang > 90]))
        pred = math.degrees(math.atan(math.sqrt(-c/d)))
        ok3 &= dmin < 1e-9 and abs(lo_ - pred) < 0.5 and abs(hi_ - (180 - pred)) < 0.5
        rows3.append(f"(a, b) = ({a}, {b}), d/c = {d/c:.2f}: through O, branches at {lo_:.2f} and {hi_:.2f} deg vs atan sqrt(-c/d) = {pred:.2f}")
check(3, "origin", ok3, "; ".join(rows3))

# 4. convexity threshold of Booth's oval
def inflections(c, d, n=40000):
    th = np.linspace(0, 2*math.pi, n, endpoint=False)
    r2 = c*np.cos(th)**2 + d*np.sin(th)**2; r = np.sqrt(r2)
    dr = (d - c)*np.sin(th)*np.cos(th)/r
    ddr = ((d - c)*np.cos(2*th) - dr*dr)/r
    k = r*r + 2*dr*dr - r*ddr
    return int(np.sum(np.sign(k) != np.sign(np.roll(k, 1))))
lo, hi = 0.05, 0.95                         # d/c with inflections at lo, none at hi
assert inflections(1, lo) > 0 and inflections(1, hi) == 0
for _ in range(40):
    m = (lo + hi)/2
    if inflections(1, m) > 0: lo = m
    else: hi = m
check(4, "convexity", abs(hi - 0.5) < 1e-6,
      f"inflections at d/c = 0.3: {inflections(1, 0.3)}, 0.49: {inflections(1, 0.49)}, 0.51: {inflections(1, 0.51)}; "
      f"convex from d/c = {hi:.7f}")

# 5. render
fig = plt.figure(figsize=(16, 6), facecolor="#101318")
ax3 = fig.add_subplot(1, 3, 1, projection="3d"); ax3.set_facecolor("#101318")
a, b = 1.0, 1.6
u, w = np.meshgrid(np.linspace(0, 2*math.pi, 60), np.linspace(0, 2*math.pi, 30))
X = (b + a*np.cos(w))*np.cos(u); Y = (b + a*np.cos(w))*np.sin(u); Z = a*np.sin(w)
ax3.plot_wireframe(X, Y, Z, color="#4ecdc4", lw=0.4, alpha=0.5)
S = section(a, b); ax3.scatter(np.full(len(S), b - a), S[:, 0], S[:, 1], s=0.5, color="#f5a623")
yy, zz = np.meshgrid(np.linspace(-2.8, 2.8, 2), np.linspace(-1.2, 1.2, 2))
ax3.plot_surface(np.full_like(yy, b - a), yy, zz, color="#c792ea", alpha=0.15)
ax3.set_axis_off(); ax3.view_init(25, 35); ax3.set_box_aspect((1, 1, 0.45))
ax3.set_title("torus cut by a plane tangent to its inner equator", color="#e6e6e6")
ax = fig.add_subplot(1, 3, 2); ax.set_facecolor("#101318"); ax.set_aspect("equal")
for bb, col in zip((0.6, 0.9, 1.0, 1.3, 2.0, 2.6), plt.cm.plasma(np.linspace(0.15, 0.9, 6))):
    S = section(1.0, bb); ang = np.arctan2(S[:, 1], S[:, 0]); o = np.argsort(ang)
    ax.scatter(S[:, 0], S[:, 1], s=0.3, color=col, label=f"b/a = {bb}")
ax.legend(markerscale=12, facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper right")
ax.set_title("sections: ovals, then figure eights (b > a)", color="#e6e6e6"); ax.tick_params(colors="#9aa0a6")
ax2 = fig.add_subplot(1, 3, 3); ax2.set_facecolor("#101318"); ax2.set_aspect("equal")
for d, col in ((0.3, "#ef5350"), (0.5, "#f5a623"), (0.8, "#4ecdc4"), (-1.0, "#c792ea")):
    Z_, _ = polar(1.0, d, 4000); ax2.plot(Z_[:, 0], Z_[:, 1], ".", ms=0.8, color=col, label=f"d/c = {d}")
ax2.legend(markerscale=12, facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax2.set_title("Booth: dimpled below d/c = 1/2, Bernoulli at -1", color="#e6e6e6"); ax2.tick_params(colors="#9aa0a6")
for a_ in (ax, ax2):
    for sp in a_.spines.values(): sp.set_color("#3a3f47")
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
