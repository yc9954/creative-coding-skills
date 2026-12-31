"""Semicubical (Neile's) parabola y^2 = a^2 x^3: cusp, tangent chord,
Neile's rectification, the evolute of a parabola, and Leibniz's isochrone.

The page's formulas were lost from the stored copy; y^2 = a^2 x^3, the
parametrisation (t^2, a t^3), the third intersection at -t/2 and the arc
length formula are general knowledge, measured here.

Checks:
 1. cusp and similarity: points of (t^2, t^3) fit one cubic, every real
    point has x >= 0, the tangent vector vanishes only at t = 0, and
    scaling by a^2 maps y^2 = a^2 x^3 onto the unit curve
 2. tangent chord: the tangent at a point of the upper branch meets the
    curve again at exactly one other point, on the lower branch, at
    parameter -t/2
 3. Neile's length: the polyline from the cusp to (4, 8) on the unit curve
    measures 9.073 (the page's example), equal to (8/27)((1 + 9x/4)^(3/2) - 1)
 4. evolute: the centres of curvature of the parabola y = x^2 lie on a
    semicubical parabola with its cusp shifted 1/2 up the axis,
    (Y - 1/2)^3 = (27/16) X^2
 5. isochrone: a bead sliding without friction on x = k y^(3/2), started
    at the cusp with the matching speed, falls equal heights in equal
    times (RK4 along the arc), while a straight chute does not
 6. render
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 6
fails = 0
def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {name}: {'ok' if ok else 'FAIL'} ({msg})")
    if not ok: fails += 1

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="semicubical_parabola.png")
args = ap.parse_args(); t0 = time.time()

# 1. cusp and similarity
t = np.linspace(-2, 2, 4001); P = np.c_[t**2, t**3]
x, y = P[:, 0]/4, P[:, 1]/8
ij = [(i, j) for i in range(4) for j in range(4 - i)]
M = np.array([x**i * y**j for i, j in ij]).T; nrm = np.linalg.norm(M, axis=0)
s = np.linalg.svd(M/nrm, compute_uv=False)
speed = np.hypot(2*t, 3*t*t)
a = 1.7; Pa = np.c_[t**2, a*t**3]                               # y^2 = a^2 x^3
res_a = np.max(np.abs(Pa[:, 1]**2 - a*a*Pa[:, 0]**3))
Q = a*a*Pa; res_unit = np.max(np.abs(Q[:, 1]**2 - Q[:, 0]**3)) / np.max(Q[:, 0]**3)
check(1, "cusp and similarity", s[-1] < 1e-12 and s[-2] > 1e-4 and P[:, 0].min() >= 0 and np.sum(speed < 1e-9) == 1 and res_a < 1e-9 and res_unit < 1e-14,
      f"cubic null space {s[-1]:.1e} then {s[-2]:.1e}; min x {P[:,0].min():.1e}; tangent vanishes at {np.sum(speed < 1e-9)} sample (t = 0); "
      f"a = {a}: y^2 - a^2 x^3 <= {res_a:.1e}, after scaling by a^2 the unit curve to {res_unit:.1e}")

# 2. tangent chord
rows, ok2 = [], True
for t0_ in (0.4, 1.0, 1.7):
    p = np.array([t0_**2, t0_**3]); d = np.array([2*t0_, 3*t0_**2])
    # points (s^2, s^3) on the tangent: cross((s^2, s^3) - p, d) = 0, a cubic in s
    poly = np.array([-d[0], d[1], 0.0, -(d[1]*p[0] - d[0]*p[1])])   # -2t s^3 + 3t^2 s^2 - (3t^2 t^2 - 2t t^3)
    roots = np.roots(poly); real = np.sort(roots[np.abs(roots.imag) < 1e-7].real)
    others = real[np.abs(real - t0_) > 1e-4]
    ok2 &= len(others) == 1 and abs(others[0] + t0_/2) < 1e-9 and others[0]**3 < 0
    rows.append(f"t = {t0_}: roots {np.round(real, 6).tolist()}, other point at s = {others[0]:.6f} (y = {others[0]**3:.4f})")
check(2, "tangent chord", ok2, "; ".join(rows) + "; the double root is the point of tangency")

# 3. Neile's length
tt = np.linspace(0, 2, 200001); C = np.c_[tt**2, tt**3]
L = float(np.sum(np.hypot(*np.diff(C, axis=0).T)))
Lf = 8/27*((1 + 9*4/4)**1.5 - 1)
check(3, "Neile's length", abs(L - 9.073) < 5e-4 and abs(L - Lf) < 1e-6,
      f"polyline cusp -> (4, 8): {L:.6f}; (8/27)((1 + 9x/4)^(3/2) - 1) = {Lf:.6f}; page: 9.073")

# 4. evolute of y = x^2
xs = np.linspace(-1.5, 1.5, 3001); h = xs[1] - xs[0]; ys = xs**2
d1, d2 = np.gradient(ys, h, edge_order=2), np.gradient(np.gradient(ys, h, edge_order=2), h, edge_order=2)
k = d2/(1 + d1*d1)**1.5
nx, ny = -d1/np.sqrt(1 + d1*d1), 1/np.sqrt(1 + d1*d1)
X, Y = xs + nx/k, ys + ny/k
mid = slice(5, -5)
res4 = np.max(np.abs((Y[mid] - 0.5)**3 - 27/16*X[mid]**2)) / np.max(np.abs(X[mid]**2))
cusp = (X[np.argmin(np.abs(xs))], Y[np.argmin(np.abs(xs))])
check(4, "evolute of a parabola", res4 < 1e-6 and abs(cusp[1] - 0.5) < 1e-6 and abs(cusp[0]) < 1e-9,
      f"centres of curvature of y = x^2 from finite differences: (Y - 1/2)^3 = (27/16) X^2 to {res4:.1e} relative, cusp at ({cusp[0]:.1e}, {cusp[1]:.6f})")

# 5. isochrone: x = k y^(3/2) with y measured downwards, g = 9.81
g, v0 = 9.81, 1.5
kk = (2/3)*math.sqrt(2*g)/v0                       # dx/dy = sqrt(2 g y)/v0 (our derivation)
yy = np.linspace(0, 3.0, 300001); xx = kk*yy**1.5
sarc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xx), np.diff(yy)))])
def run(svals, yvals, v_start, T=1.5, dt=1e-4):
    """bead along a curve given as y(s); d^2 s/dt^2 = g dy/ds"""
    dyds = np.gradient(yvals, svals)
    f = lambda s_: np.interp(s_, svals, dyds)
    s_, v_, out = 0.0, v_start, []
    for n in range(int(T/dt)):
        if n % 500 == 0: out.append((n*dt, np.interp(s_, svals, yvals)))
        a1 = g*f(s_); k1 = (v_, a1)
        k2 = (v_ + 0.5*dt*a1, g*f(s_ + 0.5*dt*v_))
        k3 = (v_ + 0.5*dt*k2[1], g*f(s_ + 0.5*dt*k2[0]))
        k4 = (v_ + dt*k3[1], g*f(s_ + dt*k3[0]))
        s_ += dt*(k1[0] + 2*k2[0] + 2*k3[0] + k4[0])/6; v_ += dt*(k1[1] + 2*k2[1] + 2*k3[1] + k4[1])/6
    return np.array(out)
iso = run(sarc, yy, v0)
lin = np.polyfit(iso[:, 0], iso[:, 1], 1); dev = float(np.max(np.abs(np.polyval(lin, iso[:, 0]) - iso[:, 1])))
sl = np.linspace(0, 3.0*math.sqrt(2), 3001); chute = run(sl, sl/math.sqrt(2), v0)
lin2 = np.polyfit(chute[:, 0], chute[:, 1], 1); dev2 = float(np.max(np.abs(np.polyval(lin2, chute[:, 0]) - chute[:, 1])))
check(5, "isochrone", dev < 1e-4 and abs(lin[0] - v0) < 1e-4 and dev2 > 0.05,
      f"on the semicubical parabola the depth grows at {lin[0]:.6f} per second (start speed {v0}), largest gap from a straight line {dev:.1e}; "
      f"45-degree chute with the same start: gap {dev2:.3f}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.4), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
tc = np.linspace(-1.9, 1.9, 800); axs[0].plot(tc**2, tc**3, color="#f5a623", lw=2)
for t0_, col in ((0.8, "#4ecdc4"), (1.5, "#c792ea")):
    p = np.array([t0_**2, t0_**3]); d = np.array([2*t0_, 3*t0_**2]); q = np.array([t0_**2/4, -t0_**3/8])
    lam = np.linspace(-1.2, 0.5, 2); line = p[None] + lam[:, None]*d[None]
    axs[0].plot(line[:, 0], line[:, 1], color=col, lw=1); axs[0].plot(*p, "o", color=col); axs[0].plot(*q, "s", color=col)
axs[0].set_xlim(-0.3, 3.8); axs[0].set_ylim(-4, 6); axs[0].set_title("y^2 = x^3: tangent at t meets it again at -t/2", color="#e6e6e6")
axs[1].plot(xs, ys, color="#4ecdc4", lw=1.5)
for j in range(0, len(xs), 150): axs[1].plot([xs[j], X[j]], [ys[j], Y[j]], color="#3a3f47", lw=0.6)
axs[1].plot(X[mid], Y[mid], color="#f5a623", lw=2); axs[1].set_xlim(-2, 2); axs[1].set_ylim(-0.2, 3); axs[1].set_aspect("equal")
axs[1].set_title("evolute of y = x^2: cusp at (0, 1/2)", color="#e6e6e6")
axs[2].plot(xx[::300], -yy[::300], color="#f5a623", lw=2)
pts = iso[::2]
for tm, dep in pts:
    xi = kk*dep**1.5; axs[2].plot(xi, -dep, "o", color="#ef5350", ms=4)
    axs[2].axhline(-dep, color="#3a3f47", lw=0.5)
axs[2].set_title("isochrone: equal drops in equal times", color="#e6e6e6"); axs[2].set_aspect("equal")
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
