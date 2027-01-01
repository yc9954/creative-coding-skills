"""Quadrifolium (four-leaved clover): r = a cos(2 theta),
(x^2 + y^2)^3 = a^2 (x^2 - y^2)^2; turned by 45 deg, (x^2 + y^2)^3 = 4 a^2 x^2 y^2.

The stored Wikipedia page had lost its formulas; the equations, the
length 8aE(3/4), the rational parametrization and the hypotrochoid are
general knowledge or our derivation. What the page states and we test:
a rose of angular frequency 2, a second form after a 45 deg turn, genus
zero, area exactly half the circumcircle, perimeter through the complete
elliptic integral and the AGM.

Checks:
 1. forms: polar points satisfy the sextic; after a 45 deg turn they
    satisfy (x^2 + y^2)^3 = 4 a^2 x^2 y^2; the curve is unchanged by a
    90 deg turn and by both mirrors
 2. origin: (x^2 + y^2)^3 is sixth order, so a^2 (x^2 - y^2)^2 leads: a
    point of multiplicity 4 whose tangent lines y = x and y = -x each
    count twice; all four leaves pass through it
 3. area: shoelace area pi a^2 / 2, half of the circumcircle (radius a)
 4. perimeter: polyline length 8 a E(m = 3/4), with E from the AGM
 5. genus zero: with s = tan(theta/2), x(s) and y(s) are rational and
    trace the whole curve (a rational curve has genus zero)
 6. rolling: a circle of radius 3/2 rolling inside one of radius 2, pen
    at 1/2, traces r = cos(2 theta)
 7. render
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 7
fails = 0
def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {name}: {'ok' if ok else 'FAIL'} ({msg})")
    if not ok: fails += 1

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="quadrifolium.png")
args = ap.parse_args(); t0 = time.time()
a = 1.0
def F(x, y): return (x*x + y*y)**3 - a*a*(x*x - y*y)**2
def F45(x, y): return (x*x + y*y)**3 - 4*a*a*x*x*y*y
th = np.linspace(0, 2*math.pi, 400001); r = a*np.cos(2*th); X, Y = r*np.cos(th), r*np.sin(th)

# 1. forms and symmetry
res = np.max(np.abs(F(X, Y)))
c, s = math.cos(math.pi/4), math.sin(math.pi/4)
res45 = np.max(np.abs(F45(c*X - s*Y, s*X + c*Y)))
rng = np.random.default_rng(5); px, py = rng.uniform(-1.2, 1.2, (2, 2000))
sym = max(np.max(np.abs(F(-py, px) - F(px, py))), np.max(np.abs(F(px, -py) - F(px, py))), np.max(np.abs(F(-px, py) - F(px, py))))
check(1, "forms", res < 1e-15 and res45 < 1e-14 and sym < 1e-13,
      f"r = a cos 2t on (x^2+y^2)^3 = a^2(x^2-y^2)^2 to {res:.1e}; turned 45 deg, on (x^2+y^2)^3 = 4a^2 x^2 y^2 to {res45:.1e}; F changes by {sym:.0e} under a 90 deg turn and both mirrors")

# 2. origin
hs = np.array([1e-2, 1e-3])
lead = [max(abs(F(h*cc, h*ss) + a*a*((h*cc)**2 - (h*ss)**2)**2)/h**4 for cc, ss in [(0.6, 0.8), (0.28, -0.96), (1, 0)]) for h in hs]
dirs = np.linspace(0, math.pi, 1800001); q = np.cos(dirs)**2 - np.sin(dirs)**2      # (x^2 - y^2) on the unit circle
zc = np.degrees(dirs[:-1][np.sign(q[:-1]) != np.sign(q[1:])])
passes = np.degrees(th[:-1][(np.sign(r[:-1]) != np.sign(r[1:]))])
check(2, "origin", lead[-1] < lead[0] and lead[-1] < 1e-5 and np.allclose(zc, [45, 135], atol=1e-4) and len(passes) == 4,
      f"(F + a^2(x^2 - y^2)^2)/h^4 = {', '.join(f'{v:.1e}' for v in lead)} at h = 1e-2, 1e-3, so the quartic term leads (multiplicity 4); "
      f"it vanishes along {', '.join(f'{v:.4f}' for v in zc)} deg, each line squared; r changes sign {len(passes)} times over a full turn, at {', '.join(f'{v:.1f}' for v in passes)} deg")

# 3. area
area = 0.5*abs(np.sum(X[:-1]*Y[1:] - X[1:]*Y[:-1]))
check(3, "area", abs(area - math.pi*a*a/2) < 1e-9 and abs(area/(math.pi*a*a) - 0.5) < 1e-9,
      f"shoelace area {area:.10f} vs pi a^2/2 = {math.pi/2:.10f}; ratio to the circumcircle {area/(math.pi*a*a):.10f}")

# 4. perimeter via the AGM
def ellE(m):
    a0, b0, p, tot = 1.0, math.sqrt(1 - m), 0.5, 0.5*m
    for _ in range(40):
        cN = (a0 - b0)/2; a0, b0 = (a0 + b0)/2, math.sqrt(a0*b0); p *= 2; tot += p*cN*cN
    return math.pi/(2*a0)*(1 - tot)
L = float(np.sum(np.hypot(np.diff(X), np.diff(Y)))); Lth = 8*a*ellE(0.75)
check(4, "perimeter", abs(L - Lth) < 1e-7, f"polyline length {L:.10f} vs 8 a E(3/4) = {Lth:.10f}")

# 5. rational parametrization
sgrid = np.sinh(np.linspace(-12, 12, 400001))            # reaches |s| ~ 8e4, i.e. theta within 3e-5 of pi
cs, sn = (1 - sgrid**2)/(1 + sgrid**2), 2*sgrid/(1 + sgrid**2)
c2 = cs*cs - sn*sn
xr, yr = a*c2*cs, a*c2*sn
rres = np.max(np.abs(F(xr, yr)))
# coverage: every polar sample is near a rational sample
sub = np.c_[X, Y][::2000]; R = np.c_[xr, yr]
dmax = max(float(np.min(np.hypot(R[:, 0] - p[0], R[:, 1] - p[1]))) for p in sub)
# degree: numerator and denominator of x(s) are polynomials; check x(s)(1 + s^2)^3 is a polynomial of degree 6 by exact fit
ss = np.linspace(-2, 2, 15)
xs_ = a*(((1 - ss**2)/(1 + ss**2))**2 - (2*ss/(1 + ss**2))**2)*((1 - ss**2)/(1 + ss**2))
coef = np.polyfit(ss, xs_*(1 + ss**2)**3, 8)
deg_ok = np.max(np.abs(coef[:2])) < 1e-9
check(5, "genus zero", rres < 1e-14 and dmax < 2e-3 and deg_ok,
      f"x = a(c^2 - s_^2)c, y = a(c^2 - s_^2)s_ with c, s_ rational in tan(t/2) lie on the sextic to {rres:.1e}; every one of {len(sub)} polar samples within {dmax:.1e} of a rational sample; "
      f"x(s)(1 + s^2)^3 fits a polynomial of degree 6 (degree 7, 8 coefficients {np.max(np.abs(coef[:2])):.0e})")

# 6. hypotrochoid
u = np.linspace(0, 6*math.pi, 60001); R0, r0, d0 = 2.0, 1.5, 0.5
hx = (R0 - r0)*np.cos(u) + d0*np.cos((R0 - r0)/r0*u); hy = (R0 - r0)*np.sin(u) - d0*np.sin((R0 - r0)/r0*u)
hres = np.max(np.abs(F(hx, hy)))
check(6, "rolling", hres < 1e-15, f"hypotrochoid R = 2, r = 3/2, d = 1/2 on r = cos 2t to {hres:.1e}")

# 7. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]
ax.add_patch(plt.Circle((0, 0), a, fill=True, color="#4ecdc4", alpha=0.08)); ax.add_patch(plt.Circle((0, 0), a, fill=False, color="#4ecdc4", lw=1))
ax.fill(X, Y, color="#f5a623", alpha=0.25); ax.plot(X, Y, color="#f5a623", lw=2)
for ang in (45, 135):
    e = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); ax.plot([-1.1*e[0], 1.1*e[0]], [-1.1*e[1], 1.1*e[1]], color="#c792ea", lw=1, ls="--")
ax.set_xlim(-1.15, 1.15); ax.set_ylim(-1.15, 1.15); ax.set_title("r = a cos 2t: area = half the circumcircle", color="#e6e6e6", fontsize=10)
ax = axs[1]
Xr, Yr = c*X - s*Y, s*X + c*Y
ax.plot(Xr, Yr, color="#4ecdc4", lw=2)
sd = np.tan(np.linspace(-math.pi, math.pi, 41)[1:-1]/2); cd_, sd_ = (1 - sd**2)/(1 + sd**2), 2*sd/(1 + sd**2)
ax.plot(a*(cd_**2 - sd_**2)*cd_, a*(cd_**2 - sd_**2)*sd_, "o", color="#ef5350", ms=3)
ax.plot(X, Y, color="#f5a623", lw=1, alpha=0.5)
ax.set_xlim(-1.15, 1.15); ax.set_ylim(-1.15, 1.15); ax.set_title("turned 45 deg: (x^2+y^2)^3 = 4a^2 x^2 y^2; rational samples", color="#e6e6e6", fontsize=10)
ax = axs[2]
ax.add_patch(plt.Circle((0, 0), R0, fill=False, color="#3a3f47", lw=1.2))
ax.plot(hx, hy, color="#f5a623", lw=2)
for uu in np.linspace(0, 6*math.pi, 5)[:-1] + 0.4:
    cc = (R0 - r0)*np.array([math.cos(uu), math.sin(uu)])
    ax.add_patch(plt.Circle(cc, r0, fill=False, color="#4ecdc4", lw=0.6, alpha=0.5))
    pen = np.array([hx[np.argmin(np.abs(u - uu))], hy[np.argmin(np.abs(u - uu))]])
    ax.plot([cc[0], pen[0]], [cc[1], pen[1]], color="#c792ea", lw=0.8); ax.plot(*pen, "o", color="#ef5350", ms=3)
ax.set_xlim(-2.2, 2.2); ax.set_ylim(-2.2, 2.2); ax.set_title("circle 3/2 rolling in circle 2, pen at 1/2", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(7, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
