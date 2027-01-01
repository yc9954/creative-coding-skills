"""Named quartic plane curves: 14 points fix a quartic, and the
singularities the Wikipedia page lists for the ampersand, bean, bicuspid,
bow and cruciform curves.

The stored copy of the page had lost every equation. The equations here
are the usual ones (general knowledge):
  ampersand  (y^2 - x^2)(x - 1)(2x - 3) = 4 (x^2 + y^2 - 2x)^2
  bean       x^4 + x^2 y^2 + y^4 = x (x^2 + y^2)
  bicuspid   (x^2 - a^2)(x - a)^2 + (y^2 - a^2)^2 = 0
  bow        x^4 = x^2 y - y^3
  cruciform  x^2 y^2 - b^2 x^2 - a^2 y^2 = 0
and each claim tested is one the page makes.

Checks:
 1. 14 points: the 14 x 15 matrix of quartic monomials at 14 random
    points has a one-dimensional null space (exactly one quartic); a 15th
    random point leaves none; 14 points taken from the ampersand give back
    its coefficients
 2. ampersand: exactly three real singular points, all ordinary double
    points (Hessian determinant < 0: two real branches crossing), so
    genus 3 - 3 = 0
 3. bean: the origin is its only singular point and an ordinary triple
    point (lowest terms -x(x^2 + y^2): three distinct tangents, one real)
 4. bicuspid: its only singular points are two cusps, at (a, +-a), where
    the curve looks like eta^2 = -xi^3 / (2a); genus 3 - 2 = 1
 5. bow: a single triple point at the origin with real tangents y = 0,
    y = +-x (lowest terms y(x - y)(x + y)), nothing else singular
 6. cruciform: x -> 1/x, y -> 1/y carries the ellipse a^2 x^2 + b^2 y^2 = 1
    onto it; the projective form is singular at [0:0:1], [0:1:0], [1:0:0];
    with a = b = h it holds every right triangle's legs p, q and altitude
    h (1/p^2 + 1/q^2 = 1/h^2)
 7. render
"""
import argparse, math, sys, time, itertools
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="quartic_zoo.png")
args = ap.parse_args(); t0 = time.time()
a_bc, a_cr, b_cr = 1.0, 1.0, 2.0
MON = [(i, j) for d in range(5) for i in range(d + 1) for j in [d - i]]     # x^i y^j, i + j <= 4: 15 monomials
def monos(x, y): return np.stack([x**i*y**j for i, j in MON], -1)

def amp(x, y): return (y*y - x*x)*(x - 1)*(2*x - 3) - 4*(x*x + y*y - 2*x)**2
def bean(x, y): return x**4 + x*x*y*y + y**4 - x*(x*x + y*y)
def bic(x, y, a=a_bc): return (x*x - a*a)*(x - a)**2 + (y*y - a*a)**2
def bow(x, y): return x**4 - x*x*y + y**3
def cru(x, y, a=a_cr, b=b_cr): return x*x*y*y - b*b*x*x - a*a*y*y

def grad(f, x, y, h=1e-6):
    return np.array([(f(x + h, y) - f(x - h, y))/(2*h), (f(x, y + h) - f(x, y - h))/(2*h)])
def hess(f, x, y, h=1e-4):
    fxx = (f(x + h, y) - 2*f(x, y) + f(x - h, y))/h**2; fyy = (f(x, y + h) - 2*f(x, y) + f(x, y - h))/h**2
    fxy = (f(x + h, y + h) - f(x + h, y - h) - f(x - h, y + h) + f(x - h, y - h))/(4*h*h)
    return np.array([[fxx, fxy], [fxy, fyy]])
def singular_points(f, box, n=161):
    """Newton on (f, f_x, f_y) = 0 (least squares) from a grid; keep converged, deduplicated points."""
    xs = np.linspace(box[0], box[1], n); ys = np.linspace(box[2], box[3], n); found = []
    for x0 in xs[::8]:
        for y0 in ys[::8]:
            p = np.array([x0, y0], float)
            for _ in range(60):
                g = grad(f, *p); H = hess(f, *p)
                J = np.vstack([g, H]); r = np.array([f(*p), g[0], g[1]])
                step, *_ = np.linalg.lstsq(J, -r, rcond=None); p = p + step
                if np.linalg.norm(step) < 1e-13: break
            if abs(f(*p)) < 1e-9 and np.linalg.norm(grad(f, *p)) < 1e-6 and box[0] - 1 < p[0] < box[1] + 1 and box[2] - 1 < p[1] < box[3] + 1:
                if all(np.linalg.norm(p - q) > 1e-2 for q in found): found.append(p)
    return found

# 1. fourteen points
rng = np.random.default_rng(7)
P14 = rng.normal(size=(14, 2)); M = monos(P14[:, 0], P14[:, 1])
sv = np.linalg.svd(M, compute_uv=False); null14 = int(np.sum(sv < 1e-10*sv[0])) + (15 - 14)
P15 = rng.normal(size=(15, 2)); sv15 = np.linalg.svd(monos(P15[:, 0], P15[:, 1]), compute_uv=False)
# ampersand points: solve for y on vertical lines
pts = []
for x0 in np.linspace(-0.95, 1.45, 9):
    ys = np.linspace(-2.5, 2.5, 20001); v = amp(x0, ys)
    for k0 in np.where(np.sign(v[:-1]) != np.sign(v[1:]))[0]:
        lo, hi = ys[k0], ys[k0 + 1]
        for _ in range(80):
            mid = (lo + hi)/2
            if np.sign(amp(x0, mid)) == np.sign(amp(x0, lo)): lo = mid
            else: hi = mid
        pts.append((x0, (lo + hi)/2))
pts = [pts[i] for i in np.linspace(0, len(pts) - 1, 14).round().astype(int)]
pts = np.array(pts[:14])
_, svA, Vt = np.linalg.svd(monos(pts[:, 0], pts[:, 1])); c_fit = Vt[-1]
# the ampersand's own coefficients: fit F on many points (it is an exact quartic polynomial)
G = rng.normal(size=(2, 400)); true = np.linalg.lstsq(monos(G[0], G[1]), amp(G[0], G[1]), rcond=None)[0]
c_fit = c_fit/np.dot(c_fit, true)*np.dot(true, true)
cerr = np.max(np.abs(c_fit - true))/np.max(np.abs(true))
check(1, "14 points", null14 == 1 and sv15[-1] > 1e-6*sv15[0] and len(pts) == 14 and cerr < 1e-6,
      f"null space of the 14 x 15 monomial matrix has dimension {null14}; with 15 points the smallest singular value is {sv15[-1]/sv15[0]:.1e} of the largest (no quartic); "
      f"14 ampersand points give back its coefficients to {cerr:.1e}")

# 2. ampersand
S_amp = singular_points(amp, (-1.5, 2.5, -2.5, 2.5))
dets = [float(np.linalg.det(hess(amp, *p))) for p in S_amp]
check(2, "ampersand", len(S_amp) == 3 and all(d < -1e-3 for d in dets),
      f"{len(S_amp)} real singular points: " + ", ".join(f"({p[0]:.6f}, {p[1]:.6f}) Hessian det {d:.3f}" for p, d in zip(S_amp, dets)) + "; genus 3 - 3 = 0")

# 3. bean
S_bean = singular_points(bean, (-1.5, 1.5, -1.5, 1.5))
hs = np.array([1e-2, 1e-3]); lead = [max(abs((bean(h*c, h*s) - (-(h*c)*((h*c)**2 + (h*s)**2))))/h**3 for c, s in [(0.6, 0.8), (-0.28, 0.96)]) for h in hs]
h0 = np.abs(hess(bean, 0.0, 0.0)).max()
check(3, "bean", len(S_bean) == 1 and np.linalg.norm(S_bean[0]) < 1e-3 and h0 < 1e-6 and lead[-1] < lead[0] and lead[-1] < 2e-3,
      f"singular points {', '.join(f'({p[0]:.1e}, {p[1]:.1e})' for p in S_bean)} (Newton converges slowly at a triple point); Hessian there {h0:.1e} (multiplicity >= 3); "
      f"(F + x(x^2 + y^2))/h^3 = {', '.join(f'{v:.1e}' for v in lead)} at h = 1e-2, 1e-3, so -x(x^2 + y^2) leads: tangents x = 0 and the complex pair y = +-ix")

# 4. bicuspid
S_bic = sorted(singular_points(bic, (-2, 2, -2, 2)), key=lambda p: p[1])
ok4 = len(S_bic) == 2 and all(abs(p[0] - a_bc) < 1e-3 and abs(abs(p[1]) - a_bc) < 1e-3 for p in S_bic)
dets4 = [float(np.linalg.det(hess(bic, *p))) for p in S_bic]
xi = -np.array([1e-2, 1e-3, 1e-4])
# on the branch through (a, a): (y^2 - a^2)^2 = -(x + a)(x - a)^3, so y^2 = a^2 + sqrt(-(x + a)(x - a)^3)
eta = np.sqrt(a_bc**2 + np.sqrt(-(2*a_bc + xi)*xi**3)) - a_bc
on = np.max(np.abs(bic(a_bc + xi, a_bc + eta)))
ratios = list(eta**2/(-xi**3/(2*a_bc)))
check(4, "bicuspid", ok4 and all(abs(d) < 1e-3 for d in dets4) and max(abs(r - 1) for r in ratios) < 0.02 and on < 1e-15,
      f"singular points {', '.join(f'({p[0]:.6f}, {p[1]:.6f})' for p in S_bic)}, Hessian dets {', '.join(f'{d:.1e}' for d in dets4)} (rank 1); "
      f"near (a, a): eta^2 / (-xi^3/(2a)) = {', '.join(f'{r:.4f}' for r in ratios)} at xi = -1e-2, -1e-3, -1e-4 (a cusp; points on the curve to {on:.0e}); genus 3 - 2 = 1")

# 5. bow
S_bow = singular_points(bow, (-1.5, 1.5, -1.5, 1.5))
fac = np.max(np.abs(G[0]**2*G[1] - G[1]**3 - G[1]*(G[0] - G[1])*(G[0] + G[1])))
hb = np.abs(hess(bow, 0.0, 0.0)).max()
check(5, "bow", len(S_bow) == 1 and np.linalg.norm(S_bow[0]) < 1e-3 and hb < 1e-6 and fac < 1e-12,
      f"singular points {', '.join(f'({p[0]:.1e}, {p[1]:.1e})' for p in S_bow)}; Hessian there {hb:.1e}; x^2 y - y^3 = y(x - y)(x + y) to {fac:.0e}: tangents y = 0, y = x, y = -x")

# 6. cruciform
th = np.linspace(0.05, 2*math.pi, 5000); ex, ey = np.cos(th)/a_cr, np.sin(th)/b_cr   # a^2 x^2 + b^2 y^2 = 1
ok_ = (np.abs(ex) > 1e-3) & (np.abs(ey) > 1e-3)
cres = np.max(np.abs(cru(1/ex[ok_], 1/ey[ok_]))/(1 + (1/ex[ok_])**2*(1/ey[ok_])**2))
def Gh(x, y, z, a=a_cr, b=b_cr): return x*x*y*y - b*b*x*x*z*z - a*a*y*y*z*z
def gradh(x, y, z, h=1e-6):
    return np.array([(Gh(x + h, y, z) - Gh(x - h, y, z))/(2*h), (Gh(x, y + h, z) - Gh(x, y - h, z))/(2*h), (Gh(x, y, z + h) - Gh(x, y, z - h))/(2*h)])
sing = [np.linalg.norm(gradh(*p)) for p in ((0, 0, 1), (0, 1, 0), (1, 0, 0))]
# other projective points on the curve are smooth
smooth = min(np.linalg.norm(gradh(1/ex[j], 1/ey[j], 1.0)) for j in np.where(ok_)[0][::50])
tri = rng.uniform(0.2, 5, size=(1000, 2)); p_, q_ = tri[:, 0], tri[:, 1]; hyp = np.hypot(p_, q_); h_ = p_*q_/hyp
pyth = np.max(np.abs(1/p_**2 + 1/q_**2 - 1/h_**2)*h_**2)
pc = np.max(np.abs(cru(p_, q_, h_, h_))/(p_*q_)**2)
check(6, "cruciform", cres < 1e-12 and max(sing) < 1e-8 and smooth > 1e-3 and pyth < 1e-12 and pc < 1e-12,
      f"reciprocals of ellipse points on the cruciform to {cres:.1e}; projective gradient at [0:0:1], [0:1:0], [1:0:0] = {', '.join(f'{v:.0e}' for v in sing)} "
      f"(elsewhere >= {smooth:.2f}); 1000 right triangles: 1/p^2 + 1/q^2 = 1/h^2 to {pyth:.1e}, (p, q) on the a = b = h cruciform to {pc:.1e}")

# 7. render
curves = [("ampersand", amp, (-1.5, 2.2, -2.2, 2.2), S_amp), ("bean", bean, (-0.5, 1.5, -1.0, 1.0), S_bean),
          ("bicuspid", bic, (-2.0, 2.0, -2.0, 2.0), S_bic), ("bow", bow, (-1.2, 1.2, -1.4, 1.0), S_bow),
          ("cruciform a=1, b=2", cru, (-6, 6, -6, 6), [])]
fig, axs = plt.subplots(2, 3, figsize=(15, 10), facecolor="#101318")
cols = ["#f5a623", "#4ecdc4", "#c792ea", "#ef5350", "#f5a623"]
for ax, (nm, f, box, S), col in zip(axs.flat, curves, cols):
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
    xs = np.linspace(box[0], box[1], 900); ys = np.linspace(box[2], box[3], 900); XX, YY = np.meshgrid(xs, ys)
    ax.contour(XX, YY, f(XX, YY), levels=[0], colors=[col], linewidths=2)
    for p in S: ax.plot(*p, "o", color="#e6e6e6", ms=7, mfc="none", mew=1.5)
    ax.set_title(nm, color="#e6e6e6", fontsize=11)
ax = axs[1, 1]
for s_ in (-1, 1): ax.axvline(s_*a_cr, color="#3a3f47", ls="--"); ax.axhline(s_*b_cr, color="#3a3f47", ls="--")
ax.plot(ex, ey, color="#4ecdc4", lw=1.5)
ax = axs[1, 2]; ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
xs = np.linspace(-1.5, 2.2, 700); ys = np.linspace(-2.2, 2.2, 700); XX, YY = np.meshgrid(xs, ys)
c_s = c_fit
Z = monos(XX, YY) @ c_s
ax.contour(XX, YY, Z, levels=[0], colors=["#4ecdc4"], linewidths=2)
ax.plot(pts[:, 0], pts[:, 1], "o", color="#ef5350", ms=5)
ax.set_title("the one quartic through 14 ampersand points", color="#e6e6e6", fontsize=11)
plt.tight_layout(); fig.savefig(args.out, dpi=90, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(7, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
