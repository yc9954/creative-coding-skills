"""Beloch's fold: solving a real cubic x^3 - a x^2 - b x + c = 0 with one
origami fold, and the cubic curve traced by the folded point.

From Niijima, "On Beloch's curve that appears when solving real cubics with
origami" (arXiv 2312.10780): a fold placing A(-1, 0) on x = 1 and
P(b, a + c) on y = a - c has a root as its y-intercept; the reflections P'
of P over every fold placing A on x = 1 trace
F(x, y) = 2(q - y)^2 - (q + y)(q - y)(p - x) - (p - x)^2 (p + x) = 0 with
(p, q) = (b, a + c); P is its only singular point, isolated, a cusp or a
crossing as 4p + q^2 is negative, zero or positive; the loop winds once
around A when p > 1 and not at all when p < 1. The numeric checks, the
delian and trisection examples and the loop parameters r^2 - q r - p = 0
are ours.

Checks:
 1. the fold: for each real root r of four cubics (including x^3 = 2 and
    the trisection cubic of 60 degrees), the perpendicular bisector of A and
    A'(1, 2r) has y-intercept r and sends P onto y = a - c
 2. the curve: reflections of P over folds for every r match the paper's
    parametrization and lie on F = 0
 3. solving: the curve meets y = a - c exactly at the reflections for the
    real roots, as many times as the cubic has real roots
 4. the singular point: F and its gradient vanish at P, the Hessian
    determinant is -4(4p + q^2), and the point is isolated, a cusp or a
    crossing by that sign
 5. the loop: for 4p + q^2 > 0 the orbit returns to P at r^2 - q r - p = 0,
    and the loop between winds once around A when p > 1, zero times when
    p < 1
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="beloch_fold.png")
args = ap.parse_args(); t0 = time.time()

A = np.array([-1.0, 0.0])
def reflect(P, r):
    """Reflect P over the fold through (0, r) perpendicular to (1, r) (the bisector of A and (1, 2r))."""
    r = np.asarray(r, float); n = np.stack([np.ones_like(r), r], -1); d = P - np.stack([np.zeros_like(r), r], -1)
    return P - 2*(np.sum(d*n, -1)/np.sum(n*n, -1))[..., None]*n
def Fcurve(x, y, p, q): return 2*(q - y)**2 - (q + y)*(q - y)*(p - x) - (p - x)**2*(p + x)
def real_roots(a, b, c):
    rr = np.roots([1, -a, -b, c]); return np.sort(rr[np.abs(rr.imag) < 1e-9].real)
cubics = {"(x-1)(x+2)(x-1/2)": (-0.5, 2.5, 1.0), "x^3 = 2": (0.0, 0.0, -2.0),
          "cos 20 deg: x^3 - 3x/4 - 1/8": (0.0, 0.75, -0.125), "x^3 - x^2 - 4x + 1": (1.0, 4.0, 1.0)}

# 1. the fold
ok1 = True; worst = 0.0; msg1 = []
for name, (a, b, c) in cubics.items():
    P = np.array([b, a + c])
    for r in real_roots(a, b, c):
        Ap = reflect(A, r); Pp = reflect(P, r)
        worst = max(worst, abs(Ap[0] - 1), abs(Ap[1] - 2*r), abs(Pp[1] - (a - c)))
    msg1.append(f"{name}: {len(real_roots(a, b, c))} root(s)")
cr = real_roots(0, 0, -2)[0]; tr = real_roots(0, 0.75, -0.125).max()
check(1, "the fold", worst < 1e-12 and abs(cr - 2**(1/3)) < 1e-12 and abs(tr - math.cos(math.radians(20))) < 1e-12,
      f"A lands on (1, 2r) and P on y = a - c to {worst:.0e}; " + "; ".join(msg1) + f"; cube root of 2 = {cr:.12f}, cos 20 deg = {tr:.12f}")

# 2. the curve
rs = np.linspace(-30, 30, 200001); d2 = 0.0; dF = 0.0
for name, (a, b, c) in cubics.items():
    p, q = b, a + c; P = np.array([p, q]); Pp = reflect(P, rs)
    s = ((2 + p)*rs**2 - 2*q*rs - p)/(rs**2 + 1); t = (2*rs**3 - q*rs**2 - 2*p*rs + q)/(rs**2 + 1)
    d2 = max(d2, float(np.max(np.hypot(Pp[:, 0] - s, Pp[:, 1] - t))/(1 + np.max(np.abs(rs)))))
    dF = max(dF, float(np.max(np.abs(Fcurve(Pp[:, 0], Pp[:, 1], p, q))/(1 + np.hypot(*Pp.T)**3))))
check(2, "the curve", d2 < 1e-14 and dF < 1e-14, f"reflections match the paper's (s, t) to {d2:.0e} and lie on F = 0 to {dF:.0e} (relative) for all four cubics, r in [-30, 30]")

# 3. solving by intersection
ok3 = True; msg3 = []
for name, (a, b, c) in cubics.items():
    p, q = b, a + c; P = np.array([p, q]); rr = np.linspace(-6, 6, 1200001) + 1.2345e-7; Pp = reflect(P, rr)   # offset so no sample sits on a root
    g = Pp[:, 1] - (a - c); idx = np.where(np.sign(g[:-1]) != np.sign(g[1:]))[0]
    hits = rr[idx] - g[idx]*(rr[idx + 1] - rr[idx])/(g[idx + 1] - g[idx])
    true = real_roots(a, b, c)
    ok3 &= len(hits) == len(true) and np.max(np.abs(np.sort(hits) - true)) < 1e-9
    msg3.append(f"{name}: {len(hits)} hit(s)")
check(3, "solving", ok3, "the orbit crosses y = a - c at r = each real root to 1e-9; " + "; ".join(msg3))

# 4. the singular point
def hess(p, q, h=1e-4):
    f = lambda x, y: Fcurve(x, y, p, q); x, y = p, q
    fxx = (f(x + h, y) - 2*f(x, y) + f(x - h, y))/h**2; fyy = (f(x, y + h) - 2*f(x, y) + f(x, y - h))/h**2
    fxy = (f(x + h, y + h) - f(x + h, y - h) - f(x - h, y + h) + f(x - h, y - h))/(4*h*h)
    gx = (f(x + h, y) - f(x - h, y))/(2*h); gy = (f(x, y + h) - f(x, y - h))/(2*h)
    return fxx*fyy - fxy**2, math.hypot(gx, gy), f(x, y)
ok4 = True; msg4 = []
for (p, q, kind) in [(-2.0, 1.0, "isolated"), (-1.0, 2.0, "cusp"), (2.0, 1.0, "crossing"), (0.5, 1.0, "crossing")]:
    H, gn, f0 = hess(p, q); D = 4*p + q*q
    ok4 &= abs(f0) < 1e-12 and gn < 1e-6 and abs(H - (-4*D)) < 1e-5
    Pp = reflect(np.array([p, q]), np.linspace(-50, 50, 2000001)); dmin = float(np.min(np.hypot(Pp[:, 0] - p, Pp[:, 1] - q)))
    got = "isolated" if dmin > 1e-3 else ("cusp" if abs(D) < 1e-12 else "crossing")
    ok4 &= got == kind; msg4.append(f"(p, q) = ({p}, {q}): 4p + q^2 = {D:+.0f}, Hessian {H:+.5f}, orbit comes within {dmin:.1e} of P -> {got}")
check(4, "singular point", ok4, "; ".join(msg4))

# 5. the loop and its winding around A
ok5 = True; msg5 = []
for (p, q) in [(2.0, 1.0), (3.0, -0.5), (0.5, 1.0), (-0.1, 1.5)]:
    r1, r2 = sorted(np.roots([1, -q, -p]).real)
    back = max(float(np.hypot(*(reflect(np.array([p, q]), r) - np.array([p, q])))) for r in (r1, r2))
    rl = np.linspace(r1, r2, 200001); L = reflect(np.array([p, q]), rl) - A
    ang = np.unwrap(np.arctan2(L[:, 1], L[:, 0])); w = round((ang[-1] - ang[0])/(2*math.pi), 6)
    want = 1 if p > 1 else 0
    ok5 &= back < 1e-12 and abs(abs(w) - want) < 1e-6
    msg5.append(f"p = {p}: |winding| {abs(w):.0f}")
check(5, "loop winding", ok5, "orbit returns to P at r^2 - q r - p = 0; " + "; ".join(msg5) + " (1 when p > 1, 0 when p < 1)")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
ax = axs[0]
a, b, c = 0.0, 0.0, -2.0; P = np.array([b, a + c]); r = cr
ax.axvline(1, color="#4ecdc4", lw=1.2); ax.axhline(a - c, color="#c792ea", lw=1.2)
xs = np.linspace(-3, 4, 10); ax.plot(xs, r - xs/r, color="#f5a623", lw=2)           # fold: through (0, r), slope -1/r
Ap, Pp = reflect(A, r), reflect(P, r)
for u, v, col in ((A, Ap, "#4ecdc4"), (P, Pp, "#c792ea")):
    ax.plot([u[0], v[0]], [u[1], v[1]], color=col, lw=0.8, ls="--"); ax.plot(*u, "o", color=col, ms=6); ax.plot(*v, "o", color=col, ms=6, mfc="none")
ax.plot(0, r, "o", color="#ef5350", ms=6)
ax.text(-2.8, r - 0.1, f"y-intercept {r:.6f}\n= cube root of 2", color="#e6e6e6", fontsize=9)
ax.text(-2.8, -2.5, "A to x = 1, P to y = a - c", color="#9aa0a6", fontsize=9)
ax.set_xlim(-3, 4); ax.set_ylim(-3, 3.2); ax.set_title("one fold doubles the cube: x^3 = 2", color="#e6e6e6", fontsize=10)
ax = axs[1]
a, b, c = -0.5, 2.5, 1.0; p, q = b, a + c; rr = np.linspace(-40, 40, 400001); O = reflect(np.array([p, q]), rr)
ax.plot(O[:, 0], O[:, 1], color="#f5a623", lw=1.8, label="Beloch's curve (orbit of P')")
ax.axhline(a - c, color="#c792ea", lw=1.2, label="y = a - c")
for r in real_roots(a, b, c):
    v = reflect(np.array([p, q]), r); ax.plot(*v, "o", color="#ef5350", ms=6); ax.text(v[0] + 0.1, v[1] - 0.45, f"r = {r:g}", color="#e6e6e6", fontsize=9)
ax.plot(p, q, "o", color="#e6e6e6", ms=5); ax.plot(*A, "o", color="#4ecdc4", ms=5)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper left")
ax.set_xlim(-2, 6); ax.set_ylim(-5, 4); ax.set_title("(x - 1)(x + 2)(x - 1/2): three crossings, three roots", color="#e6e6e6", fontsize=10)
ax = axs[2]
yy = np.linspace(-6, 6, 400); xx = -yy**2/4; ax.plot(xx, yy, color="#3a3f47", lw=1, ls="--", label="4x + y^2 = 0")
for (p, q), col in (((-2.0, 1.0), "#4ecdc4"), ((-1.0, 2.0), "#c792ea"), ((2.0, 1.0), "#f5a623")):
    O = reflect(np.array([p, q]), np.linspace(-40, 40, 400001)); ax.plot(O[:, 0], O[:, 1], color=col, lw=1.5)
    ax.plot(p, q, "o", color=col, ms=6, label=f"P = ({p:g}, {q:g}): 4p + q^2 = {4*p + q*q:+g}")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="lower left")
ax.set_xlim(-4, 5); ax.set_ylim(-5, 5); ax.set_title("isolated point, cusp, crossing", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
