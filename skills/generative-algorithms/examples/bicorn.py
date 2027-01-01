"""Bicorn (cocked hat curve): y^2 (a^2 - x^2) = (x^2 + 2ay - a^2)^2,
x = a sin t, y = a cos^2 t (2 + cos t) / (3 + sin^2 t).

Equations, cusps, area, arc length, curvature and tangential angle as
MathWorld states them (Sylvester 1864, Cayley 1867). Measured: the
curvature formula has the right size everywhere but the wrong sign on
|t| > pi/2, and the stored tangential-angle expression is the true angle
divided by 6t.

Checks:
 1. forms: the parametric points satisfy the quartic, which is symmetric
    in x -> -x
 2. cusps: at t = +-pi/2 the curve reaches (+-a, 0) with zero speed and
    the quartic's gradient vanishes there; it has no other real singular
    points on the curve
 3. area: shoelace area (16 sqrt3 - 27) pi a^2 / 3
 4. arc length: polyline length 5.0565300 a
 5. curvature: |MathWorld's kappa(t)| equals the curvature's size; its
    sign matches the signed curvature (increasing t) only for |t| < pi/2
    (the sec t factor flips it on the upper arc)
 6. tangential angle: the tangent's direction is
    phi = t + atan((sqrt7 - 4) tan(t/2)) - atan((sqrt7 + 4) tan(t/2));
    the stored "1/6 + [...]/(6t)" equals phi / (6t), not phi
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="bicorn.png")
args = ap.parse_args(); t0 = time.time()
a = 1.0
def P(t): return a*np.sin(t), a*np.cos(t)**2*(2 + np.cos(t))/(3 + np.sin(t)**2)
def F(x, y): return y*y*(a*a - x*x) - (x*x + 2*a*y - a*a)**2
def d1(t, h=1e-4):
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = P(t - 2*h), P(t - h), P(t + h), P(t + 2*h)
    return (x1 - 8*x2 + 8*x3 - x4)/(12*h), (y1 - 8*y2 + 8*y3 - y4)/(12*h)
def d2(t, h=1e-3):
    (x0, y0) = P(t); (x1, y1), (x2, y2), (x3, y3), (x4, y4) = P(t - 2*h), P(t - h), P(t + h), P(t + 2*h)
    return (-x1 + 16*x2 - 30*x0 + 16*x3 - x4)/(12*h*h), (-y1 + 16*y2 - 30*y0 + 16*y3 - y4)/(12*h*h)

t = np.linspace(-math.pi, math.pi, 2000001); X, Y = P(t)

# 1. forms
res = np.max(np.abs(F(X, Y)))
rng = np.random.default_rng(4); px, py = rng.uniform(-1.2, 1.2, (2, 2000))
mir = np.max(np.abs(F(-px, py) - F(px, py)))
check(1, "forms", res < 1e-14 and mir == 0, f"parametric points on y^2(a^2 - x^2) = (x^2 + 2ay - a^2)^2 to {res:.1e}; F(-x, y) - F(x, y) = {mir:.0e}")

# 2. cusps
def gradF(x, y, h=1e-6): return np.array([(F(x + h, y) - F(x - h, y))/(2*h), (F(x, y + h) - F(x, y - h))/(2*h)])
cusp = [P(np.array([s*math.pi/2])) for s in (1, -1)]
cpos = [(float(c[0][0]), float(c[1][0])) for c in cusp]
sp = [math.hypot(*[float(v[0]) for v in d1(np.array([s*math.pi/2]))]) for s in (1, -1)]
gc = [float(np.linalg.norm(gradF(*c))) for c in cpos]
# elsewhere on the curve the gradient stays away from zero
far = np.abs(np.abs(t) - math.pi/2) > 0.3                 # the gradient fades continuously into each cusp
gmin = float(np.min(np.hypot(*gradF(X[far][::500], Y[far][::500]))))
check(2, "cusps", all(abs(c[0]) - a < 1e-12 and abs(c[1]) < 1e-12 for c in cpos) and max(sp) < 1e-8 and max(gc) < 1e-8 and gmin > 1e-3,
      f"t = +-pi/2 give {cpos[0][0]:+.1f}, {cpos[1][0]:+.1f} on y = 0 with speed {max(sp):.0e} and gradient {max(gc):.0e}; more than 0.3 from either cusp |grad F| >= {gmin:.3f}")

# 3. area
area = 0.5*abs(np.sum(X[:-1]*Y[1:] - X[1:]*Y[:-1])); Ath = (16*math.sqrt(3) - 27)*math.pi*a*a/3
check(3, "area", abs(area - Ath) < 1e-9, f"shoelace {area:.12f} vs (16 sqrt3 - 27) pi a^2/3 = {Ath:.12f}")

# 4. arc length
L = float(np.sum(np.hypot(np.diff(X), np.diff(Y))))
check(4, "arc length", abs(L - 5.0565300*a) < 1e-7, f"polyline length {L:.9f} vs 5.0565300 a")

# 5. curvature
tc = np.linspace(-math.pi + 0.01, math.pi - 0.01, 20001); tc = tc[np.abs(np.abs(tc) - math.pi/2) > 0.02]
(dx, dy), (ddx, ddy) = d1(tc), d2(tc)
kn = (dx*ddy - dy*ddx)/(dx*dx + dy*dy)**1.5
kp = 6*math.sqrt(2)*(np.cos(tc) - 2)**3*(3*np.cos(tc) - 2)/np.cos(tc)/(a*(73 - 80*np.cos(tc) + 9*np.cos(2*tc))**1.5)
mag = float(np.max(np.abs(np.abs(kp) - np.abs(kn))/(1 + np.abs(kn))))
inner = np.abs(tc) < math.pi/2; outer = ~inner
s_in = float(np.max(np.abs(kp[inner] - kn[inner]))); s_out = float(np.max(np.abs(kp[outer] + kn[outer])))
check(5, "curvature", mag < 1e-7 and s_in < 1e-6 and s_out < 1e-6,
      f"|page kappa| vs |curvature| to {mag:.1e}; signed values agree to {s_in:.1e} for |t| < pi/2, and the page's sign is flipped for |t| > pi/2 (page = -kappa to {s_out:.1e})")

# 6. tangential angle
tq = np.linspace(-math.pi/2 + 0.02, math.pi/2 - 0.02, 4001); tq = tq[np.abs(tq) > 1e-3]
dxq, dyq = d1(tq); phi = np.arctan2(dyq, dxq)
s7 = math.sqrt(7); T = np.tan(tq/2)
phi_ours = tq + np.arctan((s7 - 4)*T) - np.arctan((s7 + 4)*T)
stored = 1/6 + (np.arctan((s7 - 4)*T) - np.arctan((s7 + 4)*T))/(6*tq)
e_ours = float(np.max(np.abs(np.angle(np.exp(1j*(phi_ours - phi))))))
e_stored = float(np.max(np.abs(stored - phi_ours/(6*tq)))); e_direct = float(np.max(np.abs(stored - phi)))
check(6, "tangential angle", e_ours < 1e-9 and e_stored < 1e-14 and e_direct > 0.3,
      f"t + atan((sqrt7-4)tan(t/2)) - atan((sqrt7+4)tan(t/2)) matches the tangent direction to {e_ours:.1e} on |t| < pi/2; "
      f"the stored expression equals it divided by 6t to {e_stored:.0e} and misses the angle itself by up to {e_direct:.2f} rad")

# 7. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]; ax.set_aspect("equal")
ax.fill(X[::200], Y[::200], color="#f5a623", alpha=0.2); ax.plot(X[::200], Y[::200], color="#f5a623", lw=2)
for c in cpos: ax.plot(*c, "o", color="#e6e6e6", mfc="none", ms=8)
for tt in np.linspace(-math.pi, math.pi, 25)[:-1]:
    x0, y0 = P(np.array([tt])); ax.plot(x0, y0, "o", color="#4ecdc4", ms=3)
ax.set_xlim(-1.2, 1.2); ax.set_ylim(-0.2, 1.15); ax.set_title("cocked hat: cusps at (+-a, 0), area (16 sqrt3 - 27) pi a^2/3", color="#e6e6e6", fontsize=10)
ax = axs[1]
ax.plot(tc, kn, color="#f5a623", lw=2.2, label="signed curvature")
ax.plot(tc, kp, color="#ef5350", lw=1.2, ls="--", label="MathWorld formula")
for s_ in (-1, 1): ax.axvline(s_*math.pi/2, color="#3a3f47", ls=":")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8); ax.set_ylim(-4, 4)
ax.set_xlabel("t", color="#9aa0a6"); ax.set_title("curvature: same size, sign flipped for |t| > pi/2", color="#e6e6e6", fontsize=10)
ax = axs[2]
ax.plot(tq, phi, color="#f5a623", lw=2.2, label="tangent direction")
ax.plot(tq, phi_ours, color="#4ecdc4", lw=1.2, ls="--", label="t + atan(..) - atan(..)")
ax.plot(tq, stored, color="#ef5350", lw=1.2, ls=":", label="stored 1/6 + [..]/(6t)")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax.set_xlabel("t", color="#9aa0a6"); ax.set_title("tangential angle", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(7, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
