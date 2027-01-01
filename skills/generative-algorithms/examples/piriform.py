"""Piriform quartic (peg-top curve): a^4 y^2 = b^2 x^3 (2a - x),
x = a(1 + sin t), y = b cos t (1 + sin t).

Equations, area, centroid, chord, curvature and Ferreol's construction as
MathWorld states them; the inflection location is our derivation.

Checks:
 1. forms and cusp: the parametric points satisfy the quartic; at
    t = 3 pi / 2 the curve reaches the origin with zero speed and
    |y| ~ (b / a^2) sqrt(2a) x^(3/2) there (a cusp)
 2. area and centroid: shoelace area pi a b (an ellipse with semiaxes a,
    b); centroid (5a/4, 0); the map X = 1 - x/a, Y = y/(2b) gives the
    teardrop Y^2 = (1 - X)^3 (1 + X) / 4 with area pi/2, centroid (-1/4, 0)
 3. longest vertical chord: at x = 3a/2, length 3 sqrt(3) b / 2
 4. curvature: the closed form -ab(2 + 3 sin t + sin 3t) /
    (2 {a^2 cos^2 t + b^2 [cos 2t - sin t]^2}^(3/2)) matches the
    curvature computed from x', y', x'', y''; the numerator vanishes, away from the cusp, only
    where sin t = (1 - sqrt 3)/2: two inflections
 5. Ferreol's construction: on the circle with diameter (0,0)-(2a,0),
    u^2 = x(2a - x); the point (x, b x u / a^2) traces the curve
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="piriform.png")
args = ap.parse_args(); t0 = time.time()
a, b = 1.0, 0.7
def P(t): return np.c_[a*(1 + np.sin(t)), b*np.cos(t)*(1 + np.sin(t))]
def Fq(x, y): return a**4*y*y - b*b*x**3*(2*a - x)
t = np.linspace(0, 2*math.pi, 400001); C = P(t)

# 1. forms and cusp
res = np.max(np.abs(Fq(C[:, 0], C[:, 1])))
tc = 1.5*math.pi; Pc = P(np.array([tc]))[0]
d = np.c_[a*np.cos(t), b*(np.cos(2*t) - np.sin(t))]       # derivative (x', y')
spc = float(np.hypot(*d[np.argmin(np.abs(t - tc))]))
xs = np.array([1e-6, 1e-5, 1e-4]); ys = np.sqrt(b*b*xs**3*(2*a - xs))/a**2
ratio = ys/((b/a**2)*math.sqrt(2*a)*xs**1.5)
check(1, "forms and cusp", res < 1e-14 and np.hypot(*Pc) < 1e-15 and spc < 1e-12 and np.max(np.abs(ratio - 1)) < 1e-4,
      f"parametric points on the quartic to {res:.1e}; t = 3pi/2 lands at the origin, speed {spc:.1e}; "
      f"|y| / ((b/a^2) sqrt(2a) x^1.5) = {', '.join(f'{v:.7f}' for v in ratio)} at x = 1e-6, 1e-5, 1e-4")

# 2. area and centroid
def shoelace(Q):
    x, y = Q[:, 0], Q[:, 1]; cr = x[:-1]*y[1:] - x[1:]*y[:-1]; A = 0.5*np.sum(cr)
    return A, np.sum((x[:-1] + x[1:])*cr)/(6*A), np.sum((y[:-1] + y[1:])*cr)/(6*A)
A, cx, cy = shoelace(C)
T = np.c_[1 - C[:, 0]/a, C[:, 1]/(2*b)]
At, tx, ty = shoelace(T); At = abs(At)
tres = np.max(np.abs(T[:, 1]**2 - (1 - T[:, 0])**3*(1 + T[:, 0])/4))
check(2, "area and centroid", abs(abs(A) - math.pi*a*b) < 1e-9 and abs(cx - 1.25*a) < 1e-9 and abs(cy) < 1e-12
      and tres < 1e-15 and abs(At - math.pi/2) < 1e-9 and abs(tx + 0.25) < 1e-9,
      f"area {abs(A):.10f} vs pi ab = {math.pi*a*b:.10f}; centroid ({cx:.10f}, {cy:.1e}) vs (5a/4, 0); "
      f"teardrop on Y^2 = (1-X)^3(1+X)/4 to {tres:.1e}, area {At:.10f} vs pi/2, centroid x {tx:.10f} vs -1/4")

# 3. longest vertical chord: 2|y| as a function of x
xx = np.linspace(0, 2*a, 2000001); chord = 2*np.sqrt(b*b*xx**3*(2*a - xx))/a**2
j = int(np.argmax(chord))
check(3, "longest chord", abs(xx[j] - 1.5*a) < 2e-6 and abs(chord[j] - 3*math.sqrt(3)*b/2) < 1e-11,
      f"max of 2|y| at x = {xx[j]:.7f} (3a/2 = {1.5*a}), length {chord[j]:.12f} vs 3 sqrt3 b / 2 = {3*math.sqrt(3)*b/2:.12f}")

# 4. curvature and inflections
far = np.abs(np.angle(np.exp(1j*(t - tc)))) > 0.05
dd = np.c_[-a*np.sin(t), b*(-2*np.sin(2*t) - np.cos(t))]
knum = (d[:, 0]*dd[:, 1] - d[:, 1]*dd[:, 0])/np.hypot(*d.T)**3
kform = -a*b*(2 + 3*np.sin(t) + np.sin(3*t))/(2*(a*a*np.cos(t)**2 + b*b*(np.cos(2*t) - np.sin(t))**2)**1.5)
kerr = np.max(np.abs(knum - kform)[far])
num = 2 + 3*np.sin(t) + np.sin(3*t)
sg = np.sign(num[far]); idx = np.where(far)[0]
zc = [t[idx[i]] for i in range(len(idx) - 1) if sg[i] != sg[i + 1] and idx[i + 1] == idx[i] + 1]
sinz = [math.sin(z) for z in zc]; s0 = (1 - math.sqrt(3))/2
fac = np.max(np.abs(num - (-2*(np.sin(t) + 1)*(2*np.sin(t)**2 - 2*np.sin(t) - 1))))
check(4, "curvature", kerr < 1e-9 and len(zc) == 2 and max(abs(v - s0) for v in sinz) < 1e-4 and fac < 1e-13,
      f"closed form vs curvature from the exact derivatives {kerr:.1e} (away from the cusp); numerator = -2(s+1)(2s^2 - 2s - 1) to {fac:.1e}; "
      f"{len(zc)} sign changes, at sin t = {', '.join(f'{v:.6f}' for v in sinz)} vs (1 - sqrt3)/2 = {s0:.6f}")

# 5. Ferreol's construction
xf = np.linspace(0, 2*a, 200001); u = np.sqrt(np.clip(xf*(2*a - xf), 0, None))
M = np.c_[xf, b*xf*u/a**2]
fres = np.max(np.abs(Fq(M[:, 0], M[:, 1])))
# and every curve point is reached: nearest constructed point (both signs)
Mall = np.r_[M, M*[1, -1]]
sub = C[::400]; dmin = max(float(np.min(np.hypot(Mall[:, 0] - p[0], Mall[:, 1] - p[1]))) for p in sub)
check(5, "Ferreol construction", fres < 1e-14 and dmin < 2e-3,
      f"(x, b x u / a^2) with u^2 = x(2a - x) on the quartic to {fres:.1e}; every one of {len(sub)} curve samples within {dmin:.1e} of a constructed point")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]
for bb, col in ((0.35, "#c792ea"), (0.7, "#f5a623"), (1.1, "#4ecdc4")):
    ax.plot(a*(1 + np.sin(t)), bb*np.cos(t)*(1 + np.sin(t)), color=col, lw=2, label=f"b/a = {bb}")
ax.plot([1.5*a]*2, [-3*math.sqrt(3)*b/4, 3*math.sqrt(3)*b/4], color="#ef5350", lw=1.2)
ax.plot(1.25*a, 0, "+", color="#ef5350", ms=10)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper left")
ax.set_xlim(-0.2, 2.2); ax.set_ylim(-1.5, 1.5); ax.set_title("area pi ab; longest chord at x = 3a/2", color="#e6e6e6", fontsize=10)
ax = axs[1]
ax.scatter(C[::200, 0], C[::200, 1], c=np.clip(kform[::200], -3, 3), cmap="coolwarm", s=6)
for z in zc:
    p = P(np.array([z]))[0]; ax.plot(*p, "o", color="#e6e6e6", ms=6, mfc="none")
ax.set_xlim(-0.2, 2.2); ax.set_ylim(-1.2, 1.2); ax.set_title("signed curvature; inflections at sin t = (1 - sqrt3)/2", color="#e6e6e6", fontsize=10)
ax = axs[2]
ax.add_patch(plt.Circle((a, 0), a, fill=False, color="#4ecdc4", lw=1.2))
ax.plot(C[:, 0], C[:, 1], color="#f5a623", lw=2)
for xv in np.linspace(0.15, 1.85, 7):
    uv = math.sqrt(xv*(2*a - xv)); m = b*xv*uv/a**2
    ax.plot([xv, xv], [0, uv], color="#3a3f47", lw=0.8); ax.plot([0, xv], [0, uv], color="#3a3f47", lw=0.6)
    ax.plot(xv, uv, "o", color="#4ecdc4", ms=3); ax.plot(xv, m, "o", color="#ef5350", ms=4)
ax.set_xlim(-0.2, 2.2); ax.set_ylim(-1.2, 1.2); ax.set_title("Ferreol: (x, b x u / a^2), u on the circle", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
