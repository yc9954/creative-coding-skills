"""Bullet-nose curve: a^2 y^2 - b^2 x^2 = x^2 y^2, i.e. y = +-b x / sqrt(a^2 - x^2),
x = a cos t, y = b cot t.

The quartic, its three projective double points, the inflection count
and the central-binomial series are as the Wikipedia page states them;
the parametric form, the asymptotes, the hyperbola link and the area are
general knowledge or our derivation.

Checks:
 1. forms and singular points: the parametric and explicit forms satisfy
    the quartic; x -> +-a as y -> infinity (asymptotes); the projective
    form is singular at [0:0:1], [0:1:0], [1:0:0], and the origin is a
    node with tangent slopes +-b/a
 2. series: f(z) = sum C(2n, n) z^(2n+1) = z / sqrt(1 - 4z^2), and the
    branches are y = +-2b f(x/(2a)); the stored page's "f(x/(2a)) +- 2b"
    (an added 2b) does not fit
 3. inflections: y'' = 3 a^2 b x / (a^2 - x^2)^(5/2) changes sign only at
    x = 0, so each branch inflects at the node (2 real inflections); the
    curve has no smooth points at infinity, so the page's third inflection
    is not among the real points
 4. hyperbola: x -> 1/x, y -> 1/y carries the hyperbola a^2 x^2 - b^2 y^2 = 1
    onto the curve
 5. area: the region 0 <= x < a between a branch and the x-axis is
    unbounded but has area a b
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="bullet_nose.png")
args = ap.parse_args(); t0 = time.time()
a, b = 1.0, 0.8
def F(x, y): return a*a*y*y - b*b*x*x - x*x*y*y
def yb(x): return b*x/np.sqrt(a*a - x*x)

# 1. forms and singular points
t = np.linspace(0.02, math.pi - 0.02, 20001); X, Y = a*np.cos(t), b/np.tan(t)
res = np.max(np.abs(F(X, Y))/(1 + Y*Y))
xe = np.linspace(-0.999, 0.999, 20001); eres = np.max(np.abs(F(xe, yb(xe)))/(1 + yb(xe)**2))
eps = np.array([1e-2, 1e-3, 1e-4]); gap = (a - a*np.cos(eps))/(a*eps**2/2); yinf = b/np.tan(eps)
def Gh(x, y, z): return a*a*y*y*z*z - b*b*x*x*z*z - x*x*y*y
def gradh(p, h=1e-6):
    p = np.array(p, float); return np.array([(Gh(*(p + h*e)) - Gh(*(p - h*e)))/(2*h) for e in np.eye(3)])
sing = [float(np.linalg.norm(gradh(p))) for p in ((0, 0, 1), (0, 1, 0), (1, 0, 0))]
smooth = min(float(np.linalg.norm(gradh((X[j], Y[j], 1.0)))) for j in range(100, len(t) - 100, 500) if abs(X[j]) > 1e-3)
# lowest-order terms a^2 y^2 - b^2 x^2 = (a y - b x)(a y + b x): node, slopes +-b/a
G = np.random.default_rng(3).normal(size=(2, 500))
fac = np.max(np.abs(a*a*G[1]**2 - b*b*G[0]**2 - (a*G[1] - b*G[0])*(a*G[1] + b*G[0])))
slope = yb(np.array([1e-7]))[0]/1e-7
check(1, "forms and singular points", res < 1e-13 and eres < 1e-13 and np.max(np.abs(gap - 1)) < 1e-4 and np.all(yinf > 0.99*b/eps)
      and max(sing) < 1e-9 and smooth > 1e-3 and fac < 1e-12 and abs(slope - b/a) < 1e-12,
      f"x = a cos t, y = b cot t on the quartic to {res:.1e}, explicit form to {eres:.1e}; at t = eps, y = {', '.join(f'{v:.4g}' for v in yinf)} while (a - x)/(a eps^2/2) = {', '.join(f'{v:.6f}' for v in gap)}; "
      f"projective gradient at the three vertices {', '.join(f'{v:.0e}' for v in sing)} (elsewhere >= {smooth:.2f}); lowest terms (ay - bx)(ay + bx) to {fac:.0e}, branch slope at 0 = {slope:.12f} = b/a")

# 2. series
z = np.linspace(-0.45, 0.45, 901)
part = sum(math.comb(2*n, n)*z**(2*n + 1) for n in range(400))
closed = z/np.sqrt(1 - 4*z*z)
serr = np.max(np.abs(part - closed))
first = [math.comb(2*n, n) for n in range(4)]
xs = np.linspace(-0.9, 0.9, 1801)
def f(zz): return zz/np.sqrt(1 - 4*zz*zz)
mult = np.max(np.abs(2*b*f(xs/(2*a)) - yb(xs)))
add_plus = np.max(np.abs(f(xs/(2*a)) + 2*b - yb(xs))); add_minus = np.max(np.abs(f(xs/(2*a)) - 2*b - yb(xs)))
check(2, "series", first == [1, 2, 6, 20] and serr < 1e-12 and mult < 1e-14 and min(add_plus, add_minus) > 0.5,
      f"coefficients {first}; 400-term sum vs z/sqrt(1 - 4z^2) on |z| <= 0.45: {serr:.1e}; y = 2b f(x/(2a)) to {mult:.1e}; "
      f"the added form f(x/(2a)) +- 2b is off by at least {min(add_plus, add_minus):.2f}")

# 3. inflections
xg = np.linspace(-0.95, 0.95, 190001)
h = 1e-4; ypp = (yb(xg + h) - 2*yb(xg) + yb(xg - h))/h**2
form = 3*a*a*b*xg/(a*a - xg*xg)**2.5
perr = np.max(np.abs(ypp - form)/(1 + np.abs(form)))
nz = form != 0; xf_, ff_ = xg[nz], form[nz]
sc = xf_[:-1][np.sign(ff_[:-1]) != np.sign(ff_[1:])]
infpts = [(1, 0, 0), (0, 1, 0)]                      # z = 0 gives x^2 y^2 = 0: only these two points
inf_on = [abs(Gh(*p)) for p in infpts]; inf_sing = [float(np.linalg.norm(gradh(p))) for p in infpts]
check(3, "inflections", perr < 1e-5 and len(sc) == 1 and abs(sc[0]) < 1e-4 and max(inf_on) == 0 and max(inf_sing) < 1e-9,
      f"numerical y'' vs 3a^2 b x/(a^2 - x^2)^2.5 to {perr:.1e} (relative); sign change only at x = {sc[0]:.1e}, on each of the 2 branches; "
      f"points at infinity [1:0:0], [0:1:0] are both double points, so no third real inflection (the page's count of three not reproduced over the reals)")

# 4. hyperbola reciprocal
u = np.linspace(-2.5, 2.5, 5001); hx = np.cosh(u)/a; hy = np.sinh(u)/b         # a^2 x^2 - b^2 y^2 = 1
okh = np.abs(hy) > 1e-3
hres = np.max(np.abs(F(1/hx[okh], 1/hy[okh]))/(1 + (1/hy[okh])**2))
check(4, "hyperbola", hres < 1e-13, f"reciprocals of {okh.sum()} points on a^2 x^2 - b^2 y^2 = 1 lie on the bullet nose to {hres:.1e}")

# 5. area: with x = a cos t, y dx = -a b cos t dt ... integrate y dx over x in [0, a) via x = a sin s: y dx = a b sin s ds
s = np.linspace(0, math.pi/2, 2000001); fs = a*b*np.sin(s)
area = float(np.sum((fs[1:] + fs[:-1])/2)*(s[1] - s[0]))
check(5, "area", abs(area - a*b) < 1e-12, f"area under y = bx/sqrt(a^2 - x^2) for 0 <= x < a: {area:.12f} vs ab = {a*b:.12f}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]; ax.set_aspect("equal")
xp = np.linspace(-0.9995, 0.9995, 4000)
ax.fill_between(xp[xp >= 0], 0, yb(xp[xp >= 0]), color="#f5a623", alpha=0.15)
ax.plot(xp, yb(xp), color="#f5a623", lw=2); ax.plot(xp, -yb(xp), color="#f5a623", lw=2)
for s_ in (-1, 1): ax.axvline(s_*a, color="#4ecdc4", ls="--", lw=1)
ax.plot(0, 0, "o", color="#e6e6e6", mfc="none", ms=8)
ax.set_xlim(-1.5, 1.5); ax.set_ylim(-4, 4); ax.set_title("a^2 y^2 - b^2 x^2 = x^2 y^2: node, asymptotes, area ab", color="#e6e6e6", fontsize=10)
ax = axs[1]
ax.plot(xs, yb(xs), color="#f5a623", lw=2.5, label="bullet-nose branch")
ax.plot(xs, 2*b*f(xs/(2*a)), color="#4ecdc4", lw=1.2, ls="--", label="2b f(x/2a)")
ax.plot(xs, f(xs/(2*a)) + 2*b, color="#ef5350", lw=1.2, ls=":", label="f(x/2a) + 2b (as stored)")
for N, col in ((1, "#3a3f47"), (3, "#5a606a"), (8, "#c792ea")):
    pz = sum(math.comb(2*n, n)*(xs/(2*a))**(2*n + 1) for n in range(N))
    ax.plot(xs, 2*b*pz, color=col, lw=1, label=f"{N}-term series")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8); ax.set_ylim(-3, 3.5)
ax.set_title("branches from sum C(2n, n) z^(2n+1)", color="#e6e6e6", fontsize=10)
ax = axs[2]; ax.set_aspect("equal")
uu = np.linspace(-1.6, 1.6, 2000)
for sx in (1, -1):
    ax.plot(sx*np.cosh(uu)/a, np.sinh(uu)/b, color="#4ecdc4", lw=1.8)
for j in np.linspace(0.15, 1.5, 7):
    p = np.array([np.cosh(j)/a, np.sinh(j)/b]); q = 1/p
    ax.plot([p[0], q[0]], [p[1], q[1]], color="#3a3f47", lw=0.8); ax.plot(*p, "o", color="#4ecdc4", ms=4); ax.plot(*q, "o", color="#ef5350", ms=4)
ax.plot(xp, yb(xp), color="#f5a623", lw=2); ax.plot(xp, -yb(xp), color="#f5a623", lw=2)
ax.set_xlim(-3, 3); ax.set_ylim(-3.2, 3.2); ax.set_title("reciprocal of the hyperbola a^2 x^2 - b^2 y^2 = 1", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
