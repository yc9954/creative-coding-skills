"""Serpentine curve: x^2 y + a^2 y - a b x = 0, y = a b x / (x^2 + a^2),
x = a cot t (or a tan t), y = b sin t cos t.

Forms, derivatives, curvature and the "flipped" generalization as the
Wikipedia page states them. Measured: the page's y' = ab(a - x)(a - x)/...
has a double root at x = a only; the factor (a^2 - x^2) is what matches.
The collinearity of the three inflections is the general cubic fact,
measured here.

Checks:
 1. forms: both parametrizations and the function lie on the cubic; the
    x-axis is the asymptote (y -> 0 as |x| -> infinity)
 2. extrema: y' = ab(a^2 - x^2)/(x^2 + a^2)^2 matches the numerical
    slope, the page's (a - x)(a - x) version does not; extrema at x = +-a
    with y = +-b/2 for every a
 3. inflections: the page's y'' = 2abx(x^2 - 3a^2)/(x^2 + a^2)^3 matches;
    it vanishes at x = 0, +-sqrt3 a, and the three points lie on the line
    y = b x/(4a)
 4. curvature: both of the page's curvature formulas (the parametric one
    read with csc^4 t) match the curvature of the curve
 5. flipped curve: y^2 (x^2 + 1)^2 = x^2 is the serpentine with a = b = 1
    together with its mirror image (b = -1)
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="serpentine.png")
args = ap.parse_args(); t0 = time.time()
a, b = 1.3, 0.9
def F(x, y): return x*x*y + a*a*y - a*b*x
def yf(x, a=a, b=b): return a*b*x/(x*x + a*a)

# 1. forms
t = np.linspace(0.01, math.pi - 0.01, 20001)
x1, y1 = a/np.tan(t), b*np.sin(t)*np.cos(t)
t2 = np.linspace(-math.pi/2 + 0.01, math.pi/2 - 0.01, 20001)
x2, y2 = a*np.tan(t2), b*np.sin(t2)*np.cos(t2)
r1 = np.max(np.abs(F(x1, y1))/(1 + x1*x1)); r2 = np.max(np.abs(F(x2, y2))/(1 + x2*x2))
xs = np.linspace(-20, 20, 40001); r3 = np.max(np.abs(F(xs, yf(xs)))/(1 + xs*xs))
far = [abs(float(yf(X))) for X in (1e2, 1e4, 1e6)]
check(1, "forms", max(r1, r2, r3) < 1e-14 and far[0] > far[1] > far[2] and far[2] < 1e-5,
      f"cot form, tan form and y = abx/(x^2+a^2) on the cubic to {max(r1, r2, r3):.1e}; |y| at x = 1e2, 1e4, 1e6: {', '.join(f'{v:.1e}' for v in far)} (asymptote y = 0)")

# 2. extrema
xg = np.linspace(-6, 6, 120001); h = 1e-5
num = (yf(xg + h) - yf(xg - h))/(2*h)
good = a*b*(a*a - xg*xg)/(xg*xg + a*a)**2; page = a*b*(a - xg)*(a - xg)/(a*a + xg*xg)**2
e_good = float(np.max(np.abs(num - good))); e_page = float(np.max(np.abs(num - page)))
ext = []
for aa in (0.5, 1.3, 4.0):
    xx = np.linspace(-10*aa, 10*aa, 400001); yy = yf(xx, aa, b)
    ext.append((aa, float(xx[np.argmax(yy)]), float(yy.max()), float(xx[np.argmin(yy)]), float(yy.min())))
ok2 = all(abs(e[1] - e[0]) < 1e-3*e[0] and abs(e[2] - b/2) < 1e-10 and abs(e[3] + e[0]) < 1e-3*e[0] and abs(e[4] + b/2) < 1e-10 for e in ext)
check(2, "extrema", e_good < 1e-9 and e_page > 0.1 and ok2,
      f"ab(a^2 - x^2)/(x^2 + a^2)^2 vs the numerical slope {e_good:.1e}; the page's ab(a - x)^2/(...) is off by up to {e_page:.2f}; "
      + "; ".join(f"a = {e[0]}: max {e[2]:.10f} at x = {e[1]:.4f}, min {e[4]:.10f} at x = {e[3]:.4f}" for e in ext) + f" (b/2 = {b/2})")

# 3. inflections
h2 = 1e-4; num2 = (yf(xg + h2) - 2*yf(xg) + yf(xg - h2))/h2**2
pg2 = 2*a*b*xg*(xg*xg - 3*a*a)/(xg*xg + a*a)**3
e2 = float(np.max(np.abs(num2 - pg2)))
nz = pg2 != 0; sg = np.sign(pg2[nz]); xz = xg[nz]
infl = xz[:-1][sg[:-1] != sg[1:]]
ex_ = np.array([-math.sqrt(3)*a, 0.0, math.sqrt(3)*a]); pts = np.c_[ex_, yf(ex_)]          # exact roots of y'', located by the sign changes above
col = float(np.max(np.abs(pts[:, 1] - b*pts[:, 0]/(4*a))))
check(3, "inflections", e2 < 1e-6 and len(infl) == 3 and np.allclose(np.sort(infl), [-math.sqrt(3)*a, 0, math.sqrt(3)*a], atol=2e-4) and col < 1e-14,
      f"page y'' vs numerical {e2:.1e}; sign changes at x = {', '.join(f'{v:.4f}' for v in infl)} (+-sqrt3 a = {math.sqrt(3)*a:.4f}); "
      f"the three points lie on y = bx/(4a) to {col:.1e}")

# 4. curvature
tt = np.linspace(0.05, math.pi - 0.05, 4001)
def P(tv): return a/np.tan(tv), b*np.sin(tv)*np.cos(tv)
hh = 1e-4
(xa, ya), (xb, yb), (xc, yc) = P(tt - hh), P(tt), P(tt + hh)
dx, dy = (xc - xa)/(2*hh), (yc - ya)/(2*hh); ddx, ddy = (xc - 2*xb + xa)/hh**2, (yc - 2*yb + ya)/hh**2
kn = (dx*ddy - dy*ddx)/(dx*dx + dy*dy)**1.5
cot = 1/np.tan(tt)
kpage = -2*a*b*cot*(cot**2 - 3)/(b*b*np.cos(2*tt)**2 + a*a/np.sin(tt)**4)**1.5
e_par = float(np.max(np.abs(kpage - kn)/(1 + np.abs(kn))))
kx_num = num2/(1 + num**2)**1.5
kalt = 2*a*b*xg*(xg*xg - 3*a*a)/((xg*xg + a*a)**3*(1 + (a**3*b - a*b*xg*xg)**2/(xg*xg + a*a)**4)**1.5)
e_alt = float(np.max(np.abs(kalt - kx_num)))
check(4, "curvature", e_par < 1e-6 and e_alt < 1e-6,
      f"parametric formula (csc^4 t) vs the curvature for increasing t: {e_par:.1e} relative; x-form formula vs y''/(1 + y'^2)^1.5: {e_alt:.1e}")

# 5. flipped curve
xf = np.linspace(-8, 8, 16001)
f_up = np.max(np.abs((yf(xf, 1, 1))**2*(xf*xf + 1)**2 - xf*xf)); f_dn = np.max(np.abs((yf(xf, 1, -1))**2*(xf*xf + 1)**2 - xf*xf))
# and nothing else: for each x the quartic in y has exactly the two roots +-x/(x^2+1)
roots_ok = all(np.allclose(np.sort(np.roots([(x0*x0 + 1)**2, 0, -x0*x0]).real), np.sort([x0/(x0*x0 + 1), -x0/(x0*x0 + 1)])) for x0 in (-3, -0.5, 0.7, 2.5))
check(5, "flipped", f_up < 1e-13 and f_dn < 1e-13 and roots_ok,
      f"a = b = 1 serpentine on y^2(x^2+1)^2 = x^2 to {f_up:.0e}, its mirror (b = -1) to {f_dn:.0e}; at sample x the only y-roots are +-x/(x^2+1)")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]
xp = np.linspace(-8, 8, 4000)
for aa, col in ((0.5, "#c792ea"), (1.3, "#f5a623"), (3.0, "#4ecdc4")):
    ax.plot(xp, yf(xp, aa, b), color=col, lw=2, label=f"a = {aa}")
    ax.plot([aa, -aa], [b/2, -b/2], "o", color=col, ms=5)
for s_ in (1, -1): ax.axhline(s_*b/2, color="#3a3f47", ls="--", lw=0.8)
ax.axhline(0, color="#3a3f47", lw=0.8)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax.set_title("y = abx/(x^2 + a^2): extrema +-b/2 at x = +-a", color="#e6e6e6", fontsize=10)
ax = axs[1]
ax.plot(xp, yf(xp), color="#f5a623", lw=2)
ax.plot(pts[:, 0], pts[:, 1], "o", color="#ef5350", ms=6)
ax.plot(xp, b*xp/(4*a), color="#4ecdc4", lw=1, ls="--")
ax.set_ylim(-0.7, 0.7); ax.set_title("three inflections on the line y = bx/(4a)", color="#e6e6e6", fontsize=10)
ax = axs[2]
ax.plot(xf, yf(xf, 1, 1), color="#f5a623", lw=2, label="b = 1"); ax.plot(xf, yf(xf, 1, -1), color="#4ecdc4", lw=2, label="b = -1")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax.set_title("y^2(x^2 + 1)^2 = x^2: a serpentine and its mirror", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
