"""The ophiuride: x(x^2 + y^2) + (a x - b y) y = 0,
r = (b sin theta - a cos theta) tan theta.

Implicit and polar forms, the cissoid at a = 0, the parabola-pedal
description and the curvature formula are MathWorld's; 2dcurves gives
x^3 + x y^2 - y^2 + a x y = 0 (b = 1). MathWorld leaves the curvature's
parameter t undefined: it fits with t = theta (measured). Which parabola
and which point, the asymptote and the node are our derivation, measured.

Checks:
 1. forms: the polar curve lies on the cubic for several (a, b), and the
    2dcurves form is the b = 1 case
 2. cissoid: a = 0 gives x^3 = y^2 (b - x), whose points come from the
    classic construction on the circle of diameter b (OP = chord BQ)
 3. pedal: feet of perpendiculars from the origin to the tangents of
    (y + a)^2 = -4 b x, a parabola whose vertex tangent x = 0 passes
    through the origin, land on the ophiuride
 4. asymptote: x -> b as theta -> +-pi/2, with y -> +-infinity
 5. node: the origin, reached at theta = 0 and tan theta = a/b, gradient
    zero, tangents y = 0 and y = (a/b) x; with a = 0 the tangents merge
    (the cissoid's cusp)
 6. curvature: MathWorld's kappa(t) with t = theta matches finite
    differences, sign included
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="ophiuride.png")
args = ap.parse_args(); t0 = time.time()

def F(x, y, a, b): return x*(x*x + y*y) + (a*x - b*y)*y
def oph(a, b, th): r = (b*np.sin(th) - a*np.cos(th))*np.tan(th); return r*np.cos(th), r*np.sin(th)
th = np.linspace(-1.45, 1.45, 200001)
params = [(1.0, 0.7), (1.0, 0.0), (0.5, 1.0), (2.0, 1.0), (0.0, 1.0)]

# 1. forms
res = 0.0
for a, b in params:
    x, y = oph(a, b, th); res = max(res, float(np.max(np.abs(F(x, y, a, b))/(1 + np.hypot(x, y)**3))))
a2 = 0.8; x, y = oph(a2, 1.0, th); d2c = float(np.max(np.abs(x**3 + x*y*y - y*y + a2*x*y - F(x, y, a2, 1.0))))
check(1, "forms", res < 1e-14 and d2c < 1e-9, f"polar points on x(x^2 + y^2) + (ax - by)y = 0 to {res:.0e} (relative to 1 + r^3) for {len(params)} (a, b); 2dcurves' x^3 + xy^2 - y^2 + axy equals b = 1 to {d2c:.0e}")

# 2. cissoid at a = 0, from the circle construction
b = 1.0; x, y = oph(0.0, b, th); dc = float(np.max(np.abs(x**3 - y*y*(b - x))/(1 + np.hypot(x, y)**3)))
# circle of diameter b on the x-axis (centre (b/2, 0)), tangent x = b; a ray from O at angle phi meets the
# circle at Q and the tangent at B; P on the ray with OP = QB
phi = np.linspace(-1.4, 1.4, 2001); OQ = b*np.cos(phi); OB = b/np.cos(phi); OP = OB - OQ
Pc = np.c_[OP*np.cos(phi), OP*np.sin(phi)]
dcon = float(np.max(np.abs(F(Pc[:, 0], Pc[:, 1], 0.0, b))/(1 + OP**3)))
check(2, "cissoid", dc < 1e-14 and dcon < 1e-14, f"a = 0: x^3 = y^2 (b - x) to {dc:.0e}; the construction OP = QB (circle of diameter b, tangent x = b) lands on it to {dcon:.0e}")

# 3. parabola pedal
ok3 = True; msg3 = []
for a, b in [(1.0, 0.7), (0.5, 1.0), (2.0, 1.0)]:
    s = np.linspace(-40, 40, 400001); py = s - a; px = -s*s/(4*b)     # (y + a)^2 = -4 b x with y + a = s
    tx, ty = -s/(2*b), np.ones_like(s); n = np.hypot(tx, ty); tx, ty = tx/n, ty/n
    dot = px*tx + py*ty; fx, fy = px - dot*tx, py - dot*ty
    e = float(np.max(np.abs(F(fx, fy, a, b))/(1 + np.hypot(fx, fy)**3)))
    ok3 &= e < 1e-13; msg3.append(f"(a, b) = ({a}, {b}): {e:.0e}")
check(3, "parabola pedal", ok3, "feet from O to tangents of (y + a)^2 = -4bx, vertex (0, -a), vertex tangent x = 0 through O: " + ", ".join(msg3))

# 4. asymptote
a, b = 1.0, 0.7; tn = np.array([1.5, 1.55, 1.569, 1.5707])
x4, y4 = oph(a, b, tn)
check(4, "asymptote", abs(x4[-1] - b) < 1e-4 and np.all(np.diff(np.abs(x4 - b)) < 0) and y4[-1] > 1e3,
      "theta -> pi/2: x = " + ", ".join(f"{v:.6f}" for v in x4) + f" -> b = {b}, y up to {y4[-1]:.0f}")

# 5. node at the origin
def grad(x, y, a, b, h=1e-7): return np.array([(F(x + h, y, a, b) - F(x - h, y, a, b))/(2*h), (F(x, y + h, a, b) - F(x, y - h, a, b))/(2*h)])
ok5 = True; msg5 = []
for a, b in [(1.0, 0.7), (2.0, 1.0)]:
    tz = math.atan2(a, b); x0, y0 = oph(a, b, np.array([0.0, tz]))
    dirs = []
    for tt in (0.0, tz):
        xa, ya = oph(a, b, np.array([tt - 1e-6, tt + 1e-6])); dirs.append(math.atan2(ya[1] - ya[0], xa[1] - xa[0]))
    ang = [abs(math.tan(dd)) for dd in dirs]
    ok5 &= float(np.max(np.hypot(x0, y0))) < 1e-15 and np.linalg.norm(grad(0.0, 0.0, a, b)) < 1e-10 and ang[0] < 1e-5 and abs(ang[1] - a/b) < 1e-5
    msg5.append(f"(a, b) = ({a}, {b}): tangent slopes {ang[0]:.1e} and {ang[1]:.6f} (a/b = {a/b:.6f})")
xa, ya = oph(0.0, 1.0, np.array([-1e-3, 1e-3]))
cusp = abs(ya[0]) > 0 and np.sign(ya[0]) != np.sign(ya[1]) and xa[0] > 0 and xa[1] > 0  # both sides leave the origin into x > 0
check(5, "node", ok5 and cusp, "; ".join(msg5) + "; a = 0: both sides leave into x > 0 (a cusp)")

# 6. curvature with t = theta
a, b = 1.0, 0.7; tt = np.linspace(-1.4, 1.4, 2801); h = 1e-3
V = [np.array(oph(a, b, tt + k*h)) for k in (-2, -1, 0, 1, 2)]
d1 = (V[0] - 8*V[1] + 8*V[3] - V[4])/(12*h); d2 = (-V[0] + 16*V[1] - 30*V[2] + 16*V[3] - V[4])/(12*h*h)
kap = (d1[0]*d2[1] - d1[1]*d2[0])/np.hypot(*d1)**3
sec = 1/np.cos(tt)
kmw = 2*(a*a - 3*b*b + b*sec**2*(3*b - a*sec*np.sin(3*tt)))/(a*a - 3*b*b + b*b*(2 + np.cos(2*tt))*sec**4 - 4*a*b*np.tan(tt))**1.5
dk = float(np.max(np.abs(kap - kmw)/np.maximum(1, np.abs(kmw))))
check(6, "curvature", dk < 1e-6, f"kappa(theta) from MathWorld vs finite differences over theta in [-1.4, 1.4]: {dk:.0e} relative, sign included; kappa(0) = {kmw[1400]:.6f} = 2/a")

# 7. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
th2 = np.linspace(-1.535, 1.535, 20001)
ax = axs[0]
for (a, b), col in zip([(1.0, 0.7), (0.5, 1.0), (2.0, 1.0), (0.0, 1.0)], ("#f5a623", "#4ecdc4", "#c792ea", "#ef5350")):
    x, y = oph(a, b, th2); ax.plot(x, y, color=col, lw=1.6, label=f"a = {a}, b = {b}" + (" (cissoid)" if a == 0 else ""))
    ax.axvline(b, color=col, lw=0.6, ls="--", alpha=0.6)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="lower left")
ax.set_xlim(-1.1, 1.3); ax.set_ylim(-2.0, 2.0); ax.set_title("ophiurides and their asymptotes x = b", color="#e6e6e6", fontsize=10)
ax = axs[1]
a, b = 1.0, 0.7; s = np.linspace(-6, 6, 4001); ax.plot(-s*s/(4*b), s - a, color="#4ecdc4", lw=1.5, label="parabola (y + a)^2 = -4bx")
x, y = oph(a, b, th2); ax.plot(x, y, color="#f5a623", lw=2, label="pedal from O")
for sv in np.linspace(-2.6, 2.6, 19):
    px, py = -sv*sv/(4*b), sv - a; tv = np.array([-sv/(2*b), 1.0]); tv /= np.linalg.norm(tv); fp = np.array([px, py]) - np.dot([px, py], tv)*tv
    ax.plot([px - 1.2*tv[0], px + 1.2*tv[0]], [py - 1.2*tv[1], py + 1.2*tv[1]], color="#3a3f47", lw=0.6)
    ax.plot([0, fp[0]], [0, fp[1]], color="#c792ea", lw=0.6); ax.plot(*fp, "o", color="#ef5350", ms=3)
ax.axvline(0, color="#9aa0a6", lw=0.6, ls=":"); ax.plot(0, 0, "o", color="#e6e6e6", ms=4)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="lower left")
ax.set_xlim(-2.4, 1.2); ax.set_ylim(-2.4, 1.8); ax.set_title("pedal of a parabola from a point on its vertex tangent", color="#e6e6e6", fontsize=10)
ax = axs[2]
for k in range(5):
    ang = 2*math.pi*k/5; c_, s_ = math.cos(ang), math.sin(ang)
    x, y = oph(1.0, 0.35, np.linspace(-1.2, 1.35, 4001)); m = np.hypot(x, y) < 1.6
    ax.plot(c_*x[m] - s_*y[m], s_*x[m] + c_*y[m], color="#f5a623", lw=2.2)
ax.plot(0, 0, "o", color="#e6e6e6", ms=5)
ax.set_xlim(-1.5, 1.5); ax.set_ylim(-1.5, 1.5); ax.set_title("five rotated arms: the brittle-star name", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(7, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
