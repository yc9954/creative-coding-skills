"""Conchoid of Durer ("ein muschellini", Underweysung der Messung, 1525):
Q = (t, 0) and R = (0, b - t) slide on the axes with q + r = b; P and P'
sit on line QR at distance a from Q.

Construction, equation, asymptotes, singular points, special cases and
the parabola envelope as Wikipedia and MathWorld state them.

Checks:
 1. construction and equation: P and P' from the construction, and
    MathWorld's parametrization, lie on
    2y^2(x^2+y^2) - 2by^2(x+y) + (b^2 - 3a^2)y^2 - a^2x^2 + 2a^2b(x+y) + a^2(a^2 - b^2) = 0
 2. asymptotes: as t -> +-infinity the branches approach y = +-a/sqrt2
 3. singular points: the two finite ones lie where x + y = b meets
    x^2 + y^2 - bx = a^2; the one with larger x is a crunode; the other is
    a crunode (a > b), a cusp at (0, a) (a = b), or an acnode (a < b) that
    no real t reaches
 4. special cases: b = 0 gives 2(y^2 - a^2/2)(x^2 + y^2 - a^2), two lines
    and a circle; a = 0 gives 2y^2((x - b/2)^2 + (y - b/2)^2), the x-axis
    and the isolated point (b/2, b/2)
 5. envelope: the lines QR touch the parabola (x - y)^2 - 2b(x + y) + b^2 = 0
    (sqrt x + sqrt y = sqrt b on the arc between the axes)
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="durer_conchoid.png")
args = ap.parse_args(); t0 = time.time()
def F(x, y, a, b):
    return 2*y*y*(x*x + y*y) - 2*b*y*y*(x + y) + (b*b - 3*a*a)*y*y - a*a*x*x + 2*a*a*b*(x + y) + a*a*(a*a - b*b)
def construct(t, a, b):
    Q = np.c_[t, 0*t]; R = np.c_[0*t, b - t]; u = R - Q; u /= np.linalg.norm(u, axis=1)[:, None]
    return Q + a*u, Q - a*u

# 1. construction and equation
worst = 0.0
t = np.linspace(-30, 30, 60001)
for a, b in ((3.0, 1.0), (3.0, 3.0), (3.0, 5.0), (16.0, 13.0)):
    P, Pp = construct(t, a, b)
    for S in (P, Pp):
        worst = max(worst, float(np.max(np.abs(F(S[:, 0], S[:, 1], a, b))/(1 + (S**2).sum(1))**2)))
    d = np.sqrt(t*t + (b - t)**2)
    for s in (1, -1):
        xm, ym = t + s*a*t/d, -s*a*(b - t)/d
        worst = max(worst, float(np.max(np.abs(F(xm, ym, a, b))/(1 + xm*xm + ym*ym)**2)))
check(1, "construction and equation", worst < 1e-11,
      f"P, P' and MathWorld's x = t +- at/d, y = -+a(b - t)/d on the quartic to {worst:.1e} (relative), for (a, b) = (3, 1), (3, 3), (3, 5) and Durer's (16, 13)")

# 2. asymptotes
a, b = 3.0, 1.0
ys = []
for T in (1e3, 1e6):
    P, Pp = construct(np.array([T, -T]), a, b); ys.append((P[:, 1], Pp[:, 1]))
yl = np.r_[ys[-1][0], ys[-1][1]]; gap = float(np.max(np.abs(np.abs(yl) - a/math.sqrt(2)))); gap3 = float(np.max(np.abs(np.abs(np.r_[ys[0][0], ys[0][1]]) - a/math.sqrt(2))))
check(2, "asymptotes", gap < 1e-5 and gap3 > gap and (yl > 0).any() and (yl < 0).any(),
      f"the four branch ends sit within {gap3:.1e} of |y| = a/sqrt2 = {a/math.sqrt(2):.6f} at t = +-1e3 and within {gap:.1e} at t = +-1e6, above and below")

# 3. singular points
def singular(a, b):
    # x + y = b and x^2 + y^2 - b x = a^2  ->  2x^2 - 3bx + b^2 - a^2 = 0
    xs = np.roots([2, -3*b, b*b - a*a]).real; return sorted([(x, b - x) for x in xs], key=lambda p: -p[0])
def grad(x, y, a, b, h=1e-6): return np.array([(F(x + h, y, a, b) - F(x - h, y, a, b))/(2*h), (F(x, y + h, a, b) - F(x, y - h, a, b))/(2*h)])
def hess(x, y, a, b, h=1e-4):
    fxx = (F(x + h, y, a, b) - 2*F(x, y, a, b) + F(x - h, y, a, b))/h**2; fyy = (F(x, y + h, a, b) - 2*F(x, y, a, b) + F(x, y - h, a, b))/h**2
    fxy = (F(x + h, y + h, a, b) - F(x + h, y - h, a, b) - F(x - h, y + h, a, b) + F(x - h, y - h, a, b))/(4*h*h); return fxx*fyy - fxy*fxy
rows = []
for a, b, expect in ((3.0, 1.0, "crunode"), (3.0, 3.0, "cusp"), (3.0, 5.0, "acnode")):
    (p1, p2) = singular(a, b)
    on = max(abs(F(*p, a, b)) for p in (p1, p2)); gr = max(np.linalg.norm(grad(*p, a, b)) for p in (p1, p2))
    d1, d2 = hess(*p1, a, b), hess(*p2, a, b)
    kind2 = "crunode" if d2 < -1e-3 else ("acnode" if d2 > 1e-3 else "cusp")
    P, Pp = construct(np.linspace(-200, 200, 800001), a, b); pts = np.r_[P, Pp]
    reach = float(np.min(np.hypot(pts[:, 0] - p2[0], pts[:, 1] - p2[1])))
    rows.append((a, b, p1, d1, p2, d2, kind2, expect, on, gr, reach))
ok3 = all(r_[8] < 1e-9 and r_[9] < 1e-6 and r_[3] < -1e-3 and r_[6] == r_[7] for r_ in rows)
ok3 &= abs(rows[1][4][0]) < 1e-12 and abs(rows[1][4][1] - 3.0) < 1e-12 and rows[2][10] > 0.1 and rows[0][10] < 1e-3
check(3, "singular points", ok3,
      "; ".join(f"a = {r_[0]:g}, b = {r_[1]:g}: ({r_[2][0]:.4f}, {r_[2][1]:.4f}) det {r_[3]:.1f} crunode, ({r_[4][0]:.4f}, {r_[4][1]:.4f}) det {r_[5]:.2g} {r_[6]}, nearest traced point {r_[10]:.1e}" for r_ in rows))

# 4. special cases
G = np.random.default_rng(8).normal(size=(2, 500))*3
a0 = 2.0
fb0 = np.max(np.abs(F(G[0], G[1], a0, 0.0) - 2*(G[1]**2 - a0*a0/2)*(G[0]**2 + G[1]**2 - a0*a0)))
b0 = 2.5
fa0 = np.max(np.abs(F(G[0], G[1], 0.0, b0) - 2*G[1]**2*((G[0] - b0/2)**2 + (G[1] - b0/2)**2)))
check(4, "special cases", fb0 < 1e-10 and fa0 < 1e-10,
      f"b = 0: F = 2(y^2 - a^2/2)(x^2 + y^2 - a^2) to {fb0:.0e}; a = 0: F = 2y^2((x - b/2)^2 + (y - b/2)^2) to {fa0:.0e}")

# 5. envelope of the lines QR: x/t + y/(b - t) = 1
b = 1.0; tt = np.linspace(0.02, 0.98, 9601); h = 1e-6
def line(tv): return np.c_[1/tv, 1/(b - tv)], np.ones_like(tv)          # n . p = 1
n1, c1 = line(tt); n2, c2 = line(tt + h)
E = np.array([np.linalg.solve(np.array([u, v]), [1, 1]) for u, v in zip(n1, n2)])
pe = np.max(np.abs((E[:, 0] - E[:, 1])**2 - 2*b*(E[:, 0] + E[:, 1]) + b*b))
sq = np.max(np.abs(np.sqrt(E[:, 0]) + np.sqrt(E[:, 1]) - math.sqrt(b)))
check(5, "envelope", pe < 1e-5 and sq < 1e-5,
      f"neighbouring construction lines meet on (x - y)^2 - 2b(x + y) + b^2 = 0 to {pe:.1e}, i.e. sqrt x + sqrt y = sqrt b to {sq:.1e}: a parabola tangent to both axes")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax, (a, b, title) in zip(axs, ((3.0, 1.0, "a = 3, b = 1: loop (two crunodes)"), (3.0, 3.0, "a = 3, b = 3: cusp at (0, a)"), (3.0, 5.0, "a = 3, b = 5: acnode, with construction"))):
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
    xs = np.linspace(-9, 9, 1100); XX, YY = np.meshgrid(xs, xs)
    ax.contour(XX, YY, F(XX, YY, a, b), levels=[0], colors=["#f5a623"], linewidths=1.8)
    for s_ in (1, -1): ax.axhline(s_*a/math.sqrt(2), color="#3a3f47", ls="--", lw=0.8)
    ax.axhline(0, color="#3a3f47", lw=0.6); ax.axvline(0, color="#3a3f47", lw=0.6)
    for p in singular(a, b): ax.plot(*p, "o", color="#e6e6e6", mfc="none", ms=8)
    if b == 5.0:
        for tv in np.linspace(-3, 8, 12):
            Q = np.array([tv, 0.0]); R = np.array([0.0, b - tv]); u = (R - Q)/np.linalg.norm(R - Q)
            ax.plot([Q[0] - 9*u[0], Q[0] + 9*u[0]], [Q[1] - 9*u[1], Q[1] + 9*u[1]], color="#4ecdc4", lw=0.5, alpha=0.6)
            ax.plot(*(Q + a*u), "o", color="#ef5350", ms=3); ax.plot(*(Q - a*u), "o", color="#c792ea", ms=3)
        s = np.linspace(0, 1, 400); ax.plot(b*s**2, b*(1 - s)**2, color="#4ecdc4", lw=1.5)
    ax.set_xlim(-9, 9); ax.set_ylim(-9, 9); ax.set_title(title, color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
