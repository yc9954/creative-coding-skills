"""Cayley's sextic: r = a cos^3(theta/3),
4(x^2 + y^2 - (a/4) x)^3 = 27 (a/4)^2 (x^2 + y^2)^2.

The Cartesian equation, intercepts, node, parametrization and the
cardioid-pedal relation as the Wikipedia page states them; the stored
polar form reads "r = 4a cos3(theta/3)", which does not fit the page's
own Cartesian equation or intercepts, while r = a cos^3(theta/3) does.
The length 3 pi a / 2 and the sinusoidal-spiral pedal chain are general
knowledge or our derivation, measured.

Checks:
 1. forms: r = a cos^3(theta/3) and x = cos^3 t cos 3t, y = cos^3 t sin 3t
    (a = 1) satisfy the Cartesian sextic; the stored r = 4a cos^3 does not
 2. intercepts and node: (a, 0), (0, +-3 sqrt3 a/8), and a node at
    (-a/8, 0) reached at t = +-pi/3 with two distinct tangents and zero
    gradient
 3. pedal of the cardioid: feet of perpendiculars from the cusp to the
    tangents of r = b(1 + cos theta) fit a cos^3(theta/3) with a = 2b
 4. sinusoidal spirals: the cardioid is r^n = c^n cos(n theta) with
    n = 1/2; its pedal is n = 1/3 (Cayley's sextic), and the pedal of
    Cayley's sextic is n = 1/4 (index n -> n/(n + 1))
 5. length: the polyline length over theta in [0, 3 pi] is 3 pi a / 2
    (the speed is a cos^2(theta/3))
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="cayley_sextic.png")
args = ap.parse_args(); t0 = time.time()
a = 1.0
def F(x, y, a=a): s = x*x + y*y; return 4*(s - a/4*x)**3 - 27*(a/4)**2*s*s
th = np.linspace(0, 3*math.pi, 600001); r = a*np.cos(th/3)**3; X, Y = r*np.cos(th), r*np.sin(th)

# 1. forms
res = float(np.max(np.abs(F(X, Y))))
t = np.linspace(0, math.pi, 200001); xp, yp = np.cos(t)**3*np.cos(3*t), np.cos(t)**3*np.sin(3*t)
pres = float(np.max(np.abs(F(xp, yp, 1.0))))
r4 = 4*a*np.cos(th/3)**3; bad = float(np.max(np.abs(F(r4*np.cos(th), r4*np.sin(th)))))
check(1, "forms", res < 1e-14 and pres < 1e-14 and bad > 1.0,
      f"r = a cos^3(t/3) on the sextic to {res:.1e}; x = cos^3 t cos 3t, y = cos^3 t sin 3t to {pres:.1e}; the stored r = 4a cos^3 misses by up to {bad:.1f}")

# 2. intercepts and node
ints = [(float(X[0]), float(Y[0]))]
iy = np.where(np.sign(X[:-1]) != np.sign(X[1:]))[0]
yints = sorted(set(np.round(Y[iy], 6)))
tn = math.pi/3; pn = [(float(np.cos(s*tn)**3*np.cos(3*s*tn)), float(np.cos(s*tn)**3*np.sin(3*s*tn))) for s in (1, -1)]
def grad(x, y, h=1e-6): return np.array([(F(x + h, y) - F(x - h, y))/(2*h), (F(x, y + h) - F(x, y - h))/(2*h)])
gn = float(np.linalg.norm(grad(-a/8, 0.0)))
def vel(tv, h=1e-6):
    return np.array([(np.cos(tv + h)**3*np.cos(3*(tv + h)) - np.cos(tv - h)**3*np.cos(3*(tv - h)))/(2*h),
                     (np.cos(tv + h)**3*np.sin(3*(tv + h)) - np.cos(tv - h)**3*np.sin(3*(tv - h)))/(2*h)])
v1, v2 = vel(tn), vel(-tn); cross = abs(v1[0]*v2[1] - v1[1]*v2[0])/(np.linalg.norm(v1)*np.linalg.norm(v2))
ok2 = abs(ints[0][0] - a) < 1e-15 and any(abs(abs(v) - 3*math.sqrt(3)*a/8) < 1e-5 for v in yints) and all(abs(p[0] + a/8) < 1e-15 and abs(p[1]) < 1e-15 for p in pn) and gn < 1e-9 and cross > 0.1
check(2, "intercepts and node", ok2,
      f"theta = 0 at ({ints[0][0]:.1f}, 0); x = 0 crossings at y = {', '.join(f'{v:.6f}' for v in yints)} (3 sqrt3/8 = {3*math.sqrt(3)/8:.6f}); t = +-pi/3 both land at ({pn[0][0]:.4f}, {pn[0][1]:.1e}) = (-a/8, 0), "
      f"gradient {gn:.0e}, tangents at sin(angle) = {cross:.3f} (distinct)")

# 3. pedal of the cardioid about its cusp
def pedal(P):
    T = np.roll(P, -1, axis=0) - np.roll(P, 1, axis=0); n = np.hypot(*T.T); ok = n > 1e-9
    P, T = P[ok][1:-1], (T[ok]/n[ok][:, None])[1:-1]
    return P - np.sum(P*T, 1)[:, None]*T
b = 0.5; tc = np.linspace(-math.pi + 1e-3, math.pi - 1e-3, 400001); rc = b*(1 + np.cos(tc))
Cd = np.c_[rc*np.cos(tc), rc*np.sin(tc)]
Pd = pedal(Cd)
pr = np.hypot(*Pd.T); pt = np.arctan2(Pd[:, 1], Pd[:, 0])
pres3 = float(np.max(np.abs(F(Pd[:, 0], Pd[:, 1], 2*b))))
pres3b = float(np.max(np.abs(F(Pd[:, 0], Pd[:, 1], 2.2*b))))           # a wrong scale does not fit
check(3, "cardioid pedal", pres3 < 1e-12 and pres3b > 1e-3,
      f"feet from the cusp to tangents of r = {b}(1 + cos t) lie on Cayley's sextic with a = 2b = {2*b} to {pres3:.1e}; with a = 2.2b they miss by {pres3b:.1e}")

# 4. sinusoidal spiral chain
def spiral_index_fit(P):
    rr = np.hypot(*P.T); tt_ = np.unwrap(np.arctan2(P[:, 1], P[:, 0]))
    best = None
    for n in (1/2, 1/3, 1/4, 1/5):
        for k in range(-8, 9):                               # cos(n theta) with fractional n depends on which turn theta is on
            tk = tt_ + 2*math.pi*k
            c = float(np.median(rr/np.maximum(np.abs(np.cos(n*tk)), 1e-300)**(1/n)))
            e = float(np.max(np.abs(rr - c*np.abs(np.cos(n*tk))**(1/n))))
            if best is None or e < best[1]: best = (n, e, c)
    return best
card = spiral_index_fit(Cd); ped1 = spiral_index_fit(Pd)
Cs = np.c_[X, Y][1:-1]; ped2 = spiral_index_fit(pedal(np.c_[X, Y]))
check(4, "sinusoidal spirals", abs(card[0] - 1/2) < 1e-12 and abs(ped1[0] - 1/3) < 1e-12 and abs(ped2[0] - 1/4) < 1e-12 and max(card[1], ped1[1], ped2[1]) < 1e-6,
      f"best index: cardioid n = {card[0]:.4f} (error {card[1]:.0e}), its pedal n = {ped1[0]:.4f} ({ped1[1]:.0e}), pedal of the sextic n = {ped2[0]:.4f} ({ped2[1]:.0e}); n -> n/(n+1)")

# 5. length
L = float(np.sum(np.hypot(np.diff(X), np.diff(Y))))
check(5, "length", abs(L - 1.5*math.pi*a) < 1e-8, f"polyline over [0, 3 pi] {L:.10f} vs 3 pi a/2 = {1.5*math.pi*a:.10f}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]
ax.plot(X, Y, color="#f5a623", lw=2)
ax.plot([a, 0, 0, -a/8], [0, 3*math.sqrt(3)/8, -3*math.sqrt(3)/8, 0], "o", color="#ef5350", ms=5)
ax.plot(-a/8, 0, "o", color="#e6e6e6", mfc="none", ms=10)
ax.set_xlim(-0.35, 1.1); ax.set_ylim(-0.75, 0.75); ax.set_title("r = a cos^3(theta/3): node at (-a/8, 0)", color="#e6e6e6", fontsize=10)
ax = axs[1]
ax.plot(Cd[::40, 0], Cd[::40, 1], color="#4ecdc4", lw=1.5, label="cardioid r = b(1 + cos t)")
ax.plot(Pd[::40, 0], Pd[::40, 1], color="#f5a623", lw=2, label="pedal from the cusp")
for j in range(2000, len(Cd) - 2000, 25000):
    p = Cd[j]; tv = Cd[j + 1] - Cd[j - 1]; tv /= np.linalg.norm(tv); fp = p - np.dot(p, tv)*tv
    ax.plot([p[0] - 0.6*tv[0], p[0] + 0.6*tv[0]], [p[1] - 0.6*tv[1], p[1] + 0.6*tv[1]], color="#3a3f47", lw=0.6)
    ax.plot([0, fp[0]], [0, fp[1]], color="#c792ea", lw=0.6); ax.plot(*fp, "o", color="#ef5350", ms=3)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper left")
ax.set_xlim(-0.5, 1.2); ax.set_ylim(-0.85, 0.85); ax.set_title("pedal of a cardioid about its cusp", color="#e6e6e6", fontsize=10)
ax = axs[2]
for n, col in ((1.0, "#3a3f47"), (1/2, "#4ecdc4"), (1/3, "#f5a623"), (1/4, "#c792ea")):
    tt_ = np.linspace(-math.pi/(2*n) + 1e-4, math.pi/(2*n) - 1e-4, 20001) if n == 1.0 else np.linspace(0, math.pi/n, 20001)
    rr = np.abs(np.cos(n*tt_))**(1/n); ax.plot(rr*np.cos(tt_), rr*np.sin(tt_), color=col, lw=1.6, label=f"n = {n:.3g}")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper left")
ax.set_xlim(-0.4, 1.15); ax.set_ylim(-0.8, 0.8); ax.set_title("sinusoidal spirals: pedal sends n to n/(n + 1)", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
