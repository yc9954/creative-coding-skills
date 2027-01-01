"""Kappa curve: x^2 (x^2 + y^2) = a^2 y^2, x = a sin t, y = a sin t tan t,
r = a tan(theta).

Equations, asymptotes, the slope formula, a curvature formula and a
tangential-angle formula as the Wikipedia page states them. The tacnode
reading of the origin and the finite area under an unbounded branch are
our derivation.

Checks:
 1. forms and asymptotes: parametric and polar points satisfy the
    quartic; as t -> pi/2 the branch runs off to infinity with x -> a
    (x = a - a(pi/2 - t)^2/2 + ...), the vertical asymptote
 2. origin: the gradient of F = x^4 + x^2 y^2 - a^2 y^2 vanishes there and
    the lowest-order term is -a^2 y^2, a doubled horizontal tangent; the
    two branches through it bend opposite ways, y ~ +x^2/a and -x^2/a (a
    tacnode)
 3. slope: the page's dy/dx = x(2x^2 + y^2) / (y(a^2 - x^2)) equals the
    parametric y'(t)/x'(t)
 4. curvature: the page's kappa(theta) = 8(3 - sin^2)sin^4 /
    (a (sin^2 2theta + 4)^(3/2)) does NOT match the curvature of
    r = a tan(theta) at the same theta; it does match at pi/2 - theta,
    i.e. with cos in place of sin (2/a at the origin, 0 at the asymptote)
 5. tangential angle: the page's -atan(sin(2 theta)/2) is, up to sign,
    the angle psi between the radius and the tangent (tan psi = r/r'),
    not the direction of the tangent
 6. area: the region 0 <= x <= a under the upper branch
    y = x^2/sqrt(a^2 - x^2) is unbounded but its area is pi a^2 / 4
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="kappa_curve.png")
args = ap.parse_args(); t0 = time.time()
a = 1.0
def F(x, y): return x**4 + x*x*y*y - a*a*y*y

# 1. forms and asymptotes
t = np.r_[np.linspace(-1.45, 1.45, 20001), np.linspace(math.pi - 1.45, math.pi + 1.45, 20001)]
X, Y = a*np.sin(t), a*np.sin(t)*np.tan(t)
scale = 1 + np.abs(Y)**2
res = np.max(np.abs(F(X, Y))/scale)
th = np.linspace(-1.45, 1.45, 20001); rr = a*np.tan(th)
pres = np.max(np.abs(F(rr*np.cos(th), rr*np.sin(th)))/(1 + (rr*np.sin(th))**2))
eps = np.array([1e-2, 1e-3, 1e-4]); xa = a*np.sin(math.pi/2 - eps); ya = a*np.sin(math.pi/2 - eps)*np.tan(math.pi/2 - eps)
gap = (a - xa)/(a*eps**2/2)
check(1, "forms and asymptotes", res < 1e-13 and pres < 1e-13 and np.all(ya > 0.99/eps) and np.max(np.abs(gap - 1)) < 1e-4,
      f"parametric on the quartic to {res:.1e} and polar to {pres:.1e} (relative to 1 + y^2); at t = pi/2 - eps, y = {', '.join(f'{v:.4g}' for v in ya)} "
      f"while (a - x)/(a eps^2/2) = {', '.join(f'{v:.6f}' for v in gap)}")

# 2. origin: tacnode
gx = lambda x, y: 4*x**3 + 2*x*y*y; gy = lambda x, y: 2*x*x*y - 2*a*a*y
g0 = abs(gx(0, 0)) + abs(gy(0, 0))
hs = np.array([1e-2, 1e-3]); low = [(F(h*0.3, h*0.8) + a*a*(h*0.8)**2)/h**2 for h in hs]   # F + a^2 y^2 is O(h^4)
tt = np.array([1e-3, -1e-3]); up = (a*np.sin(tt)*np.tan(tt))/((a*np.sin(tt))**2/a)
tl = math.pi + tt; dn = (a*np.sin(tl)*np.tan(tl))/((a*np.sin(tl))**2/a)
check(2, "origin", g0 == 0 and max(abs(v) for v in low) < 1e-3 and np.allclose(up, 1, atol=1e-5) and np.allclose(dn, -1, atol=1e-5),
      f"gradient {g0} at the origin; (F + a^2 y^2)/h^2 = {', '.join(f'{v:.1e}' for v in low)} (so -a^2 y^2 leads); "
      f"y/(x^2/a) = {', '.join(f'{v:.7f}' for v in up)} near t = 0 and {', '.join(f'{v:.7f}' for v in dn)} near t = pi")

# 3. slope
tm = t[np.abs(np.sin(t)) > 1e-3]
xp, yp = a*np.cos(tm), a*np.sin(tm)*(1 + 1/np.cos(tm)**2)
xs, ys = a*np.sin(tm), a*np.sin(tm)*np.tan(tm)
page = xs*(2*xs*xs + ys*ys)/(ys*(a*a - xs*xs))
serr = np.max(np.abs(page - yp/xp)/(1 + np.abs(yp/xp)))
check(3, "slope", serr < 1e-9, f"x(2x^2 + y^2)/(y(a^2 - x^2)) vs y'(t)/x'(t) on {len(tm)} points: {serr:.1e} relative")

# 4. curvature
tc = np.linspace(0.02, 1.5, 5000)
def kappa_num(tv):
    x1 = a*np.cos(tv); y1 = a*np.sin(tv)*(1 + 1/np.cos(tv)**2)
    x2 = -a*np.sin(tv); y2 = a*(np.cos(tv) + np.cos(tv)/np.cos(tv)**2 + 2*np.sin(tv)**2/np.cos(tv)**3)
    return (x1*y2 - y1*x2)/(x1*x1 + y1*y1)**1.5
def kappa_page(v): return 8*(3 - np.sin(v)**2)*np.sin(v)**4/(a*(np.sin(2*v)**2 + 4)**1.5)
kn = kappa_num(tc)
same = np.max(np.abs(kappa_page(tc) - kn)); shifted = np.max(np.abs(kappa_page(math.pi/2 - tc) - kn))
k0 = float(kappa_num(np.array([1e-6]))[0])
check(4, "curvature", same > 0.5 and shifted < 1e-9 and abs(k0 - 2/a) < 1e-9,
      f"page formula at the same theta is off by up to {same:.3f}; at pi/2 - theta it matches to {shifted:.1e}; curvature at the origin {k0:.9f} = 2/a")

# 5. tangential angle
tq = np.linspace(0.05, 1.45, 2000)
r_ = a*np.tan(tq); dr = a/np.cos(tq)**2
psi = np.arctan(r_/dr)
pagephi = -np.arctan(0.5*np.sin(2*tq))
tang_dir = np.arctan2(a*np.sin(tq)*(1 + 1/np.cos(tq)**2), a*np.cos(tq))
e_psi = np.max(np.abs(pagephi + psi)); e_dir = np.max(np.abs(np.abs(pagephi) - tang_dir))
check(5, "tangential angle", e_psi < 1e-13 and e_dir > 0.5,
      f"-atan(sin(2t)/2) = -psi with tan psi = r/r' to {e_psi:.1e}; differs from the tangent's direction angle by up to {e_dir:.2f} rad")

# 6. area under the unbounded branch: y = x^2/sqrt(a^2 - x^2); with x = a sin t, y dx = a^2 sin^2 t dt
n = 2000001; tt_ = np.linspace(0, math.pi/2, n); f = a*a*np.sin(tt_)**2
area = float(np.sum((f[1:] + f[:-1])/2)*(tt_[1] - tt_[0]))
br = np.linspace(0, 0.999, 5); ybr = br**2/np.sqrt(a*a - br**2); ypar = a*np.sin(np.arcsin(br/a))*np.tan(np.arcsin(br/a))
# x-grid sums on [0, a(1 - d)] approach the same value as d shrinks (the tail is O(sqrt d))
parts = []
for dd in (1e-2, 1e-4, 1e-6):
    xg = np.linspace(0, a*(1 - dd), 2000001); yg = xg**2/np.sqrt(a*a - xg*xg)
    parts.append(float(np.sum((yg[1:] + yg[:-1])/2*np.diff(xg))))
gaps = [math.pi*a*a/4 - v for v in parts]
check(6, "area", abs(area - math.pi*a*a/4) < 1e-12 and np.max(np.abs(ybr - ypar)) < 1e-12 and all(g1 > g2 > 0 for g1, g2 in zip(gaps, gaps[1:])) and gaps[-1] < 3e-3,
      f"upper branch y = x^2/sqrt(a^2 - x^2) (matches the parametric form to {np.max(np.abs(ybr - ypar)):.0e}); area {area:.12f} vs pi a^2/4 = {math.pi/4:.12f}; "
      f"x-grid sums stopping at a(1 - d), d = 1e-2, 1e-4, 1e-6, fall short by {', '.join(f'{g:.1e}' for g in gaps)}")

# 7. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]; ax.set_aspect("equal")
for lo, hi in ((-1.45, 1.45), (math.pi - 1.45, math.pi + 1.45)):
    tv = np.linspace(lo, hi, 4000); ax.plot(a*np.sin(tv), a*np.sin(tv)*np.tan(tv), color="#f5a623", lw=2)
xf = np.linspace(0, 0.9995, 3000); ax.fill_between(xf, 0, xf**2/np.sqrt(1 - xf**2), color="#f5a623", alpha=0.15)
for s_ in (-1, 1): ax.axvline(s_*a, color="#4ecdc4", lw=1, ls="--")
xo = np.linspace(-0.5, 0.5, 100); ax.plot(xo, xo**2/a, color="#c792ea", lw=1, ls=":"); ax.plot(xo, -xo**2/a, color="#c792ea", lw=1, ls=":")
ax.set_xlim(-1.6, 1.6); ax.set_ylim(-3, 3); ax.set_title("x^2(x^2 + y^2) = a^2 y^2: tacnode, asymptotes x = +-a", color="#e6e6e6", fontsize=10)
ax = axs[1]
tv = np.linspace(0.02, 1.5, 1000)
ax.plot(np.degrees(tv), kappa_num(tv), color="#f5a623", lw=2.2, label="curvature of r = a tan(t)")
ax.plot(np.degrees(tv), kappa_page(tv), color="#ef5350", lw=1.4, ls="--", label="page formula at t")
ax.plot(np.degrees(tv), kappa_page(math.pi/2 - tv), color="#4ecdc4", lw=1.2, ls=":", label="page formula at 90 deg - t")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax.set_xlabel("theta (deg)", color="#9aa0a6"); ax.set_title("curvature: the printed formula needs theta -> 90 deg - theta", color="#e6e6e6", fontsize=10)
ax = axs[2]
ax.plot(np.degrees(tq), np.degrees(psi), color="#f5a623", lw=2, label="psi, radius to tangent")
ax.plot(np.degrees(tq), -np.degrees(pagephi), color="#4ecdc4", lw=1.2, ls="--", label="minus page's tangential angle")
ax.plot(np.degrees(tq), np.degrees(tang_dir), color="#c792ea", lw=1.5, label="tangent direction")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax.set_xlabel("theta (deg)", color="#9aa0a6"); ax.set_ylabel("deg", color="#9aa0a6"); ax.set_title("the page's tangential angle is -psi", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(7, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
