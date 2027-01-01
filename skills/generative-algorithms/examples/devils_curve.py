"""Devil's curve: y^2 (y^2 - a^2) = x^2 (x^2 - b^2),
r^2 (sin^2 t - cos^2 t) = a^2 sin^2 t - b^2 cos^2 t.

Equations, shapes, the crunode, the degenerate case and the lobe-area
formula as MathWorld states them (Cramer 1750, Lacroix 1810).

Checks:
 1. forms: MathWorld's polar and parametric forms land on the quartic
 2. crunode: the lowest-order terms b^2 x^2 - a^2 y^2 split into two real
    tangent lines y = +-(b/a) x through the origin
 3. shapes: for |a| < |b| the two bounded lobes stand on the y-axis
    (vertical hourglass), for |a| > |b| on the x-axis; the bounded lobes
    fill exactly the directions with tan^2 t > b^2/a^2 (resp. < )
 4. degenerate case: for |a| = |b| the quartic equals
    (y^2 - x^2)(x^2 + y^2 - a^2): a circle and the lines y = +-x
 5. lobe area: (M^2 + m^2) atan(m/M) - (M^2 - m^2) atanh(m/M) matches the
    polar integral over the two bounded lobes for several (a, b), and
    tends to pi M^2 / 2 as m -> M
 6. render (with the electric motor curve y^2 (y^2 - 96) = x^2 (x^2 - 100))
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="devils_curve.png")
args = ap.parse_args(); t0 = time.time()
def F(x, y, a, b): return y*y*(y*y - a*a) - x*x*(x*x - b*b)
def r2(t, a, b): return (a*a*np.sin(t)**2 - b*b*np.cos(t)**2)/(np.sin(t)**2 - np.cos(t)**2)
a, b = 1.0, math.sqrt(2.0)                                 # MathWorld's picture: a^2 = 1, b^2 = 2

# 1. forms
t = np.linspace(0, 2*math.pi, 200001)
R2 = r2(t, a, b); ok_ = (R2 > 0) & np.isfinite(R2) & (R2 < 1e4)
rr = np.sqrt(R2[ok_]); X, Y = rr*np.cos(t[ok_]), rr*np.sin(t[ok_])
pres = np.max(np.abs(F(X, Y, a, b))/(1 + rr**4))
xp = np.cos(t[ok_])*np.sqrt((a*a*np.sin(t[ok_])**2 - b*b*np.cos(t[ok_])**2)/(np.sin(t[ok_])**2 - np.cos(t[ok_])**2))
yp = np.sin(t[ok_])*np.sqrt((a*a*np.sin(t[ok_])**2 - b*b*np.cos(t[ok_])**2)/(np.sin(t[ok_])**2 - np.cos(t[ok_])**2))
pares = np.max(np.abs(F(xp, yp, a, b))/(1 + (xp*xp + yp*yp)**2))
check(1, "forms", pres < 1e-13 and pares < 1e-13,
      f"polar points on the quartic to {pres:.1e}, parametric points to {pares:.1e} (relative to 1 + r^4), over {ok_.sum()} angles with real r")

# 2. crunode
hs = np.array([1e-2, 1e-3])
lead = [max(abs(F(h*cc, h*ss, a, b) - (b*b*(h*cc)**2 - a*a*(h*ss)**2))/h**2 for cc, ss in [(0.6, 0.8), (0.96, -0.28), (0, 1)]) for h in hs]
G = np.random.default_rng(2).normal(size=(2, 400))
fac = np.max(np.abs(b*b*G[0]**2 - a*a*G[1]**2 - (b*G[0] - a*G[1])*(b*G[0] + a*G[1])))
check(2, "crunode", lead[-1] < lead[0] and lead[-1] < 1e-5 and fac < 1e-12,
      f"(F - (b^2 x^2 - a^2 y^2))/h^2 = {', '.join(f'{v:.1e}' for v in lead)}; b^2 x^2 - a^2 y^2 = (bx - ay)(bx + ay) to {fac:.0e}: two real tangents y = +-{b/a:.6f} x")

# 3. shapes: bounded lobes' extent
def lobes(a, b, n=400001):
    tt = np.linspace(0, 2*math.pi, n); q = r2(tt, a, b)
    # bounded directions: r^2 > 0 and the ray stays away from the 45-degree asymptote directions
    sel = (q >= 0) & (np.abs(np.abs(np.tan(tt)) - 1) > 1e-6)
    if abs(a) < abs(b): sel &= np.tan(tt)**2 > (b/a)**2 - 1e-12
    else: sel &= np.tan(tt)**2 < (b/a)**2 + 1e-12
    rr_ = np.sqrt(np.clip(q[sel], 0, None)); return rr_*np.cos(tt[sel]), rr_*np.sin(tt[sel]), tt, q
shape = []
for (aa, bb) in ((1.0, math.sqrt(2)), (1.3, 0.7)):
    lx, ly, tt, q = lobes(aa, bb)
    bounded_max = float(np.max(np.hypot(lx, ly)))
    shape.append((aa, bb, float(np.max(np.abs(lx))), float(np.max(np.abs(ly))), bounded_max))
# and the other positive-r^2 directions run off to infinity near 45 deg
tt = np.linspace(0.6, math.pi/4 - 1e-7, 200001); grow = float(np.sqrt(r2(tt[-1], 1.0, math.sqrt(2))))
v, h_ = shape[0], shape[1]
check(3, "shapes", v[3] > v[2] and abs(v[3] - 1.0) < 1e-9 and h_[2] > h_[3] and abs(h_[2] - 0.7) < 1e-9 and grow > 1e3,
      f"a = 1, b = sqrt2: bounded lobes reach |x| <= {v[2]:.4f}, |y| <= {v[3]:.6f} (= a, vertical); a = 1.3, b = 0.7: |x| <= {h_[2]:.6f} (= b), |y| <= {h_[3]:.4f} (horizontal); "
      f"the other branch reaches r = {grow:.3g} by 1e-7 rad short of 45 deg")

# 4. degenerate case
aa = 1.2; dres = np.max(np.abs(F(G[0], G[1], aa, aa) - (G[1]**2 - G[0]**2)*(G[0]**2 + G[1]**2 - aa*aa)))
check(4, "degenerate", dres < 1e-12, f"a = b = 1.2: F = (y^2 - x^2)(x^2 + y^2 - a^2) to {dres:.1e}")

# 5. lobe area
def area_formula(a, b):
    M, m = max(abs(a), abs(b)), min(abs(a), abs(b))
    return (M*M + m*m)*math.atan(m/M) - (M*M - m*m)*math.atanh(m/M)
def area_polar(a, b, n=4000001):
    # bounded lobes: directions between t0 = atan(b/a) and pi - t0 (a < b), doubled for the lower lobe; a > b: around the x-axis
    if abs(a) < abs(b):
        t0 = math.atan(abs(b/a)); tt = np.linspace(t0, math.pi - t0, n)
    else:
        t0 = math.atan(abs(b/a)); tt = np.linspace(-t0, t0, n)
    f = 0.5*np.clip(r2(tt, a, b), 0, None)
    return 2*float(np.sum((f[1:] + f[:-1])/2)*(tt[1] - tt[0]))
rows = []
for (aa, bb) in ((1.0, math.sqrt(2)), (1.3, 0.7), (0.5, 2.0), (2.0, 1.9)):
    rows.append((aa, bb, area_formula(aa, bb), area_polar(aa, bb)))
err = max(abs(r_[2] - r_[3]) for r_ in rows)
lim = [area_formula(1.0, 1.0 - e) for e in (1e-3, 1e-6)]
check(5, "lobe area", err < 1e-8 and abs(lim[-1] - math.pi/2) < 1e-4 and abs(lim[0] - math.pi/2) > abs(lim[-1] - math.pi/2),
      "; ".join(f"(a, b) = ({r_[0]:g}, {r_[1]:.4g}): formula {r_[2]:.9f}, polar {r_[3]:.9f}" for r_ in rows) +
      f"; M = 1, m = 1 - 1e-3, 1 - 1e-6 give {lim[0]:.6f}, {lim[1]:.6f} -> pi/2 = {math.pi/2:.6f}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax, (aa, bb, title, lim_) in zip(axs, ((1.0, math.sqrt(2), "a^2 = 1, b^2 = 2: vertical hourglass", 2.6),
                                           (1.3, 0.7, "a = 1.3, b = 0.7: horizontal hourglass", 2.6),
                                           (math.sqrt(96), 10.0, "electric motor curve y^2(y^2-96) = x^2(x^2-100)", 16))):
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
    xs = np.linspace(-lim_, lim_, 1200); XX, YY = np.meshgrid(xs, xs)
    ax.contour(XX, YY, F(XX, YY, aa, bb), levels=[0], colors=["#f5a623"], linewidths=2)
    lx, ly, _, _ = lobes(aa, bb)
    ax.scatter(lx[::200], ly[::200], s=2, color="#4ecdc4")
    for sg in (1, -1): ax.plot(xs, sg*xs, color="#3a3f47", lw=0.8, ls="--")
    ax.plot(xs, (bb/aa)*xs, color="#c792ea", lw=0.8); ax.plot(xs, -(bb/aa)*xs, color="#c792ea", lw=0.8)
    ax.set_xlim(-lim_, lim_); ax.set_ylim(-lim_, lim_); ax.set_title(title, color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
