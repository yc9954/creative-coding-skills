"""The cornoid: x = a cos t (1 - 2 sin^2 t), y = a sin t (1 + 2 cos^2 t).

Everything stated is MathWorld's: the parametrization, the sextic
-4a^6 + 3a^2 x^4 + x^6 + 8a^4 y^2 - 6a^2 x^2 y^2 + 3x^4 y^2 - 5a^2 y^4
+ 3x^2 y^4 + y^6 = 0, Shikin's construction (a horizontal chord MN of the
circle of radius a; the foot of the perpendicular from N to the tangent at
M), the length 4a[E(k) - 3K(k) + 3 Pi(1/4, k)] with k = sqrt(2) i, about
10.6017029 a, and the areas: one loop (3 pi - 8) a^2 / 8, the outer
envelope (3 pi + 8) a^2 / 4, and 4a^2 outside the loops. The winding
picture that ties the areas to the shoelace is ours.

Checks:
 1. sextic: the parametrization lies on MathWorld's Cartesian equation
 2. construction: the foot of the perpendicular from N to the tangent at M
    is the parametrized point, for every M on the circle
 3. self-crossings: the curve crosses itself at two points, which close two
    small loops
 4. areas: a winding-number grid finds winding 2 on the loops and 1 on the
    rest; its areas match 2 (3 pi - 8)/8, 4 and the envelope (3 pi + 8)/4,
    and the shoelace equals 3 pi/2 = 4 + 2 * 2 * (3 pi - 8)/8, which gives
    the loop area exactly
 5. length: the polyline, MathWorld's elliptic form (numeric integrals with
    k^2 = -2) and 10.6017029 agree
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="cornoid.png")
args = ap.parse_args(); t0 = time.time()

def cornoid(a, t): return a*np.cos(t)*(1 - 2*np.sin(t)**2), a*np.sin(t)*(1 + 2*np.cos(t)**2)
def F(x, y, a):
    return (-4*a**6 + 3*a*a*x**4 + x**6 + 8*a**4*y*y - 6*a*a*x*x*y*y + 3*x**4*y*y - 5*a*a*y**4 + 3*x*x*y**4 + y**6)
a = 1.0; t = np.linspace(0, 2*math.pi, 400001); X, Y = cornoid(a, t)

# 1. sextic
res = max(float(np.max(np.abs(F(*cornoid(aa, t), aa))))/aa**6 for aa in (0.5, 1.0, 2.0))
check(1, "sextic", res < 1e-13, f"parametric points on MathWorld's sextic to {res:.0e} (relative to a^6) for a = 0.5, 1, 2")

# 2. construction
M = np.c_[a*np.cos(t), a*np.sin(t)]; N = np.c_[-a*np.cos(t), a*np.sin(t)]; T = np.c_[-np.sin(t), np.cos(t)]
Fp = M + np.sum((N - M)*T, 1)[:, None]*T
dcon = float(np.max(np.hypot(Fp[:, 0] - X, Fp[:, 1] - Y)))
check(2, "construction", dcon < 1e-15, f"foot of the perpendicular from N = (-a cos t, a sin t) to the tangent at M = (a cos t, a sin t) equals the parametrized point to {dcon:.0e}")

# 3. self-crossings
def crossings(Xc, Yc):
    A_ = np.c_[Xc, Yc]; B_ = np.roll(A_, -1, 0); n = len(A_); hits = []
    for i in range(n):
        p, r = A_[i], B_[i] - A_[i]; end = n - (1 if i == 0 else 0)
        q = A_[i + 2:end]; sv = B_[i + 2:end] - q
        if len(q) == 0: continue
        den = r[0]*sv[:, 1] - r[1]*sv[:, 0]; ok = np.abs(den) > 1e-15; qp = q - p; dd = np.where(ok, den, 1)
        u = np.where(ok, (qp[:, 0]*sv[:, 1] - qp[:, 1]*sv[:, 0])/dd, -1); v = np.where(ok, (qp[:, 0]*r[1] - qp[:, 1]*r[0])/dd, -1)
        for j in np.where((u >= 0) & (u < 1) & (v >= 0) & (v < 1))[0]: hits.append(p + u[j]*r)
    return hits
tc = np.linspace(0, 2*math.pi, 4001)[:-1] + 1e-4; hits = crossings(*cornoid(a, tc))
check(3, "self-crossings", len(hits) == 2 and abs(hits[0][1] + hits[1][1]) < 1e-3 and abs(hits[0][0] - hits[1][0]) < 1e-3,
      f"{len(hits)} crossings at " + ", ".join(f"({h[0]:.4f}, {h[1]:.4f})" for h in hits) + " (mirror pair)")

# 4. areas via winding numbers
n = 700; g = np.linspace(-1.6, 1.6, n); GX, GY = np.meshgrid(g, g); W = np.zeros_like(GX)
tt = np.linspace(0, 2*math.pi, 3001); px, py = cornoid(a, tt)
for i in range(len(tt) - 1):
    d = np.arctan2(py[i + 1] - GY, px[i + 1] - GX) - np.arctan2(py[i] - GY, px[i] - GX); W += (d + math.pi) % (2*math.pi) - math.pi
W = np.round(W/(2*math.pi)); dA = (g[1] - g[0])**2
A1, A2 = float(np.sum(W == 1)*dA), float(np.sum(W == 2)*dA)
shoe = 0.5*float(np.sum(X[:-1]*Y[1:] - X[1:]*Y[:-1]))
loop, env = (3*math.pi - 8)/8*a*a, (3*math.pi + 8)/4*a*a
loop_exact = (shoe - 4*a*a)/4
ok4 = (abs(A2 - 2*loop) < 5e-3 and abs(A1 - 4*a*a) < 5e-3 and abs(A1 + A2 - env) < 5e-3 and abs(shoe - 1.5*math.pi*a*a) < 1e-9
       and abs(loop_exact - loop) < 1e-9 and set(np.unique(W)) <= {0.0, 1.0, 2.0})
check(4, "areas", ok4, f"grid: winding 2 on {A2:.4f} (two loops, 2 x {loop:.4f}), winding 1 on {A1:.4f} (4a^2), union {A1 + A2:.4f} (envelope {env:.4f}); "
      f"shoelace {shoe:.10f} = 3 pi/2, so one loop = (shoelace - 4)/4 = {loop_exact:.10f} = (3 pi - 8)/8")

# 5. length
L = float(np.sum(np.hypot(np.diff(X), np.diff(Y))))
th = np.linspace(0, math.pi/2, 2000001); s2 = np.sin(th)**2
K = np.trapezoid(1/np.sqrt(1 + 2*s2), th); E = np.trapezoid(np.sqrt(1 + 2*s2), th); Pi = np.trapezoid(1/((1 - 0.25*s2)*np.sqrt(1 + 2*s2)), th)
Lmw = 4*a*(E - 3*K + 3*Pi)
check(5, "length", abs(L - Lmw) < 1e-8 and abs(L - 10.6017029) < 1e-7, f"polyline {L:.9f}, 4a[E - 3K + 3 Pi(1/4)] with k^2 = -2 gives {Lmw:.9f}, MathWorld 10.6017029")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
ax = axs[0]
ax.plot(np.cos(t), np.sin(t), color="#3a3f47", lw=1)
ax.plot(X, Y, color="#f5a623", lw=2)
for tv in np.linspace(0.2, 2*math.pi - 0.2, 11):
    m = np.array([math.cos(tv), math.sin(tv)]); nn = np.array([-math.cos(tv), math.sin(tv)]); tg = np.array([-math.sin(tv), math.cos(tv)])
    f = m + np.dot(nn - m, tg)*tg
    ax.plot([m[0], nn[0]], [m[1], nn[1]], color="#4ecdc4", lw=0.7); ax.plot([m[0] - 1.2*tg[0], m[0] + 1.2*tg[0]], [m[1] - 1.2*tg[1], m[1] + 1.2*tg[1]], color="#3a3f47", lw=0.6)
    ax.plot([nn[0], f[0]], [nn[1], f[1]], color="#c792ea", lw=0.7); ax.plot(*f, "o", color="#ef5350", ms=3)
ax.set_xlim(-1.8, 1.8); ax.set_ylim(-1.8, 1.8); ax.set_title("chord MN, tangent at M, foot from N", color="#e6e6e6", fontsize=10)
ax = axs[1]
cm = np.full(W.shape, np.nan); cm[W == 1] = 1; cm[W == 2] = 2
ax.imshow(np.ma.masked_invalid(cm), extent=[g[0], g[-1], g[0], g[-1]], origin="lower", cmap=matplotlib.colors.ListedColormap(["#2a4d5a", "#f5a623"]), vmin=1, vmax=2)
ax.plot(X, Y, color="#e6e6e6", lw=1.2)
for h in hits: ax.plot(*h, "o", color="#ef5350", ms=5)
ax.set_xlim(-1.6, 1.6); ax.set_ylim(-1.6, 1.6); ax.set_title("winding 1 (area 4a^2) and 2 (two loops)", color="#e6e6e6", fontsize=10)
ax = axs[2]
for k_, aa in enumerate(np.linspace(0.3, 1.5, 7)):
    xx, yy = cornoid(aa, t); ax.plot(xx, yy, color=plt.cm.plasma(0.15 + 0.7*k_/6), lw=1.4)
ax.set_xlim(-2.4, 2.4); ax.set_ylim(-2.4, 2.4); ax.set_title("a = 0.3 to 1.5", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
