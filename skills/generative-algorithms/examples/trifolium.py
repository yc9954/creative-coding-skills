"""Regular trifolium (three-leaved rose, "torpille" of de Longchamps):
r = a cos(3 theta), (x^2 + y^2)^2 = a (x^3 - 3 x y^2).

The page's equations were lost from the stored copy; the polar and
Cartesian forms, the Kepler folium family, the elliptic length, the
hypotrochoid and the deltoid pedal are general knowledge or our
derivation, measured here.

Checks:
 1. forms and symmetry: polar points satisfy the quartic, which is
    unchanged by a 120 deg turn and by the mirror y -> -y
 2. triple point: every line through the origin meets the curve in a
    triple root at the origin and one more point, at a cos(3 phi); the
    lowest-order terms a(x^3 - 3 x y^2) split into three lines, the
    tangents at 30, 90 and 150 deg
 3. area and length: shoelace area pi a^2 / 4 (one leaf pi a^2 / 12),
    polyline length 6 a E(m = 8/9) with E from the AGM
 4. Kepler's folium (x^2 + y^2)(y^2 + x(x + b)) = 4 a x y^2: b = a is the
    (mirrored) trifolium, b = 0 the bifolium r = 4a cos(t) sin^2(t),
    b = 4a the simple folium r = -4a cos^3(t)
 5. rolling and pedal: a circle of radius 1 rolling inside one of radius
    3/2 with the pen at 1/2 traces r = cos(3 theta); the feet of the
    perpendiculars from the centre of a deltoid onto its tangents fit
    r = c cos(3 theta + phi)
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="trifolium.png")
args = ap.parse_args(); t0 = time.time()
a = 1.0
def F(x, y): return (x*x + y*y)**2 - a*(x**3 - 3*x*y*y)
th = np.linspace(0, math.pi, 200001)
r = a*np.cos(3*th); X, Y = r*np.cos(th), r*np.sin(th)

# 1. forms and symmetry
res = np.max(np.abs(F(X, Y)))
rng = np.random.default_rng(1); px, py = rng.uniform(-1.2, 1.2, (2, 2000))
c, s = math.cos(2*math.pi/3), math.sin(2*math.pi/3)
rot = np.max(np.abs(F(c*px - s*py, s*px + c*py) - F(px, py)))
mir = np.max(np.abs(F(px, -py) - F(px, py)))
check(1, "forms and symmetry", res < 1e-14 and rot < 1e-12 and mir == 0,
      f"r = a cos 3t points on the quartic to {res:.1e}; F changes by {rot:.1e} under a 120 deg turn and {mir:.0e} under y -> -y")

# 2. triple point
worst, others = 0.0, []
for phi in np.linspace(0.05, math.pi - 0.05, 37):
    cp, sp = math.cos(phi), math.sin(phi)
    # F(t cp, t sp) = t^4 - a t^3 cos(3 phi): coefficients of t^4 .. t^0 by fitting 5 samples
    ts = np.array([-2, -1, 0.5, 1, 2.0]); V = np.vander(ts, 5)
    coef = np.linalg.solve(V, F(ts*cp, ts*sp))
    worst = max(worst, np.max(np.abs(coef[2:])))           # t^2, t, 1 terms vanish: triple root at 0
    others.append(abs(-coef[1]/coef[0] - a*math.cos(3*phi)))
# lowest terms x^3 - 3 x y^2 = x (x - sqrt3 y)(x + sqrt3 y): zero along directions where cos(3 phi) = 0
dirs = np.linspace(0, math.pi, 1800001); g = np.cos(3*dirs)
zc = dirs[:-1][np.sign(g[:-1]) != np.sign(g[1:])]
tang = np.degrees(zc)
fac = np.max(np.abs(px*(px - math.sqrt(3)*py)*(px + math.sqrt(3)*py) - (px**3 - 3*px*py**2)))
check(2, "triple point", worst < 1e-12 and max(others) < 1e-12 and np.allclose(tang, [30, 90, 150], atol=1e-4) and fac < 1e-12,
      f"37 lines: t^2, t, 1 coefficients <= {worst:.1e}, fourth root at a cos(3 phi) to {max(others):.1e}; "
      f"tangent lines at {', '.join(f'{v:.4f}' for v in tang)} deg; x^3 - 3xy^2 = x(x - sqrt3 y)(x + sqrt3 y) to {fac:.1e}")

# 3. area and length
area = 0.5*abs(np.sum(X[:-1]*Y[1:] - X[1:]*Y[:-1]))
m1 = th <= math.pi/6; m2 = th >= 5*math.pi/6
lx = np.r_[X[m2], X[m1]]; ly = np.r_[Y[m2], Y[m1]]           # leaf on the +x axis
leaf = 0.5*abs(np.sum(lx[:-1]*ly[1:] - lx[1:]*ly[:-1]))
length = np.sum(np.hypot(np.diff(X), np.diff(Y)))
def ellE(m):
    a0, b0, p = 1.0, math.sqrt(1 - m), 0.5                   # E(m) = K(m) (1 - sum 2^{n-1} c_n^2)
    tot = 0.5*m
    for _ in range(40):
        cN = (a0 - b0)/2; a0, b0 = (a0 + b0)/2, math.sqrt(a0*b0); p *= 2; tot += p*cN*cN
    return math.pi/(2*a0)*(1 - tot)
Lth = 6*a*ellE(8/9)
check(3, "area and length", abs(area - math.pi*a*a/4) < 1e-8 and abs(leaf - math.pi*a*a/12) < 1e-8 and abs(length - Lth) < 1e-8,
      f"area {area:.10f} vs pi/4 = {math.pi/4:.10f}; leaf {leaf:.10f} vs pi/12; length {length:.10f} vs 6E(8/9) = {Lth:.10f}")

# 4. Kepler's folium family
def K(b, x, y): return (x*x + y*y)*(y*y + x*(x + b)) - 4*a*x*y*y
t = np.linspace(0, math.pi, 4001)
fams = {"trifolium b=a": (a, -a*np.cos(3*t)), "bifolium b=0": (0.0, 4*a*np.cos(t)*np.sin(t)**2),
        "simple folium b=4a": (4*a, -4*a*np.cos(t)**3)}
kres = {k: float(np.max(np.abs(K(b, rr*np.cos(t), rr*np.sin(t))))) for k, (b, rr) in fams.items()}
eq = np.max(np.abs(K(a, -px, py) - F(px, py)))
check(4, "Kepler folium", max(kres.values()) < 1e-12 and eq < 1e-12,
      "; ".join(f"{k} residual {v:.1e}" for k, v in kres.items()) + f"; K(a, -x, y) equals the trifolium's F(x, y) to {eq:.1e}")

# 5. hypotrochoid and deltoid pedal
u = np.linspace(0, 4*math.pi, 40001); R0, r0, d0 = 1.5, 1.0, 0.5
hx = (R0 - r0)*np.cos(u) + d0*np.cos((R0 - r0)/r0*u); hy = (R0 - r0)*np.sin(u) - d0*np.sin((R0 - r0)/r0*u)
hyp = np.max(np.abs(F(hx, hy)))
v = np.linspace(0, 2*math.pi, 20000, endpoint=False)
D = np.c_[2*np.cos(v) + np.cos(2*v), 2*np.sin(v) - np.sin(2*v)]
T = np.c_[-2*np.sin(v) - 2*np.sin(2*v), 2*np.cos(v) - 2*np.cos(2*v)]
ok = np.hypot(*T.T) > 1e-6
D, T = D[ok], T[ok]
Ft = D - (np.sum(D*T, 1)/np.sum(T*T, 1))[:, None]*T
pr = np.sum(Ft*Ft, 1)                                     # r^2 = r * (A cos3t + B sin3t) -> x(...) form
pt = np.arctan2(Ft[:, 1], Ft[:, 0]); prr = np.sqrt(pr)
# signed fit: r = A cos 3t + B sin 3t with the radius taken as +|F|; a rose visits each point with r of either sign
Amat = np.c_[np.cos(3*pt), np.sin(3*pt)]; coefP, *_ = np.linalg.lstsq(Amat, prr, rcond=None)
pres = np.max(np.abs(Amat@coefP - prr)); cP = math.hypot(*coefP)
# also: x^2 + y^2 squared vs c (x^3 - 3xy^2) rotated
check(5, "rolling and pedal", hyp < 1e-12 and pres < 1e-9,
      f"hypotrochoid R = 3/2, r = 1, d = 1/2 on r = cos 3t to {hyp:.1e}; deltoid pedal fits r = {cP:.6f} cos(3t + {math.degrees(math.atan2(-coefP[1], coefP[0])):.3f} deg) to {pres:.1e}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]
ax.fill(lx, ly, color="#f5a623", alpha=0.18); ax.plot(X, Y, color="#f5a623", lw=2)
for ang in (30, 90, 150):
    e = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); ax.plot([-1.2*e[0], 1.2*e[0]], [-1.2*e[1], 1.2*e[1]], color="#4ecdc4", lw=1)
phi = math.radians(14); q = a*math.cos(3*phi)*np.array([math.cos(phi), math.sin(phi)])
ax.plot([-1.2*math.cos(phi), 1.2*math.cos(phi)], [-1.2*math.sin(phi), 1.2*math.sin(phi)], color="#3a3f47"); ax.plot(*q, "o", color="#ef5350", ms=5); ax.plot(0, 0, "o", color="#ef5350", ms=5)
ax.set_xlim(-1.2, 1.2); ax.set_ylim(-1.2, 1.2); ax.set_title("r = cos 3t: triple point, tangents at 30/90/150 deg", color="#e6e6e6", fontsize=10)
ax = axs[1]
for (k, (b, rr)), col in zip(fams.items(), ("#f5a623", "#4ecdc4", "#c792ea")):
    ax.plot(rr*np.cos(t), rr*np.sin(t), color=col, lw=1.8, label=k)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper right")
ax.set_xlim(-4.3, 2.3); ax.set_ylim(-2.3, 2.3); ax.set_title("Kepler's folium family", color="#e6e6e6", fontsize=10)
ax = axs[2]
ax.plot(D[:, 0], D[:, 1], color="#c792ea", lw=1.5)
for j in range(0, len(D), len(D)//24):
    ax.plot([0, Ft[j, 0]], [0, Ft[j, 1]], color="#3a3f47", lw=0.6)
    ax.plot([D[j, 0] - 1.2*T[j, 0]/np.hypot(*T[j]), D[j, 0] + 1.2*T[j, 0]/np.hypot(*T[j])],
            [D[j, 1] - 1.2*T[j, 1]/np.hypot(*T[j]), D[j, 1] + 1.2*T[j, 1]/np.hypot(*T[j])], color="#3a3f47", lw=0.5)
ax.plot(Ft[:, 0], Ft[:, 1], color="#f5a623", lw=2)
ax.set_xlim(-3.3, 3.3); ax.set_ylim(-3.3, 3.3); ax.set_title("pedal of a deltoid from its centre", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
