"""Bifolium: (x^2 + y^2)^2 = a x^2 y, r = a sin(theta) cos^2(theta).

The stored Wikipedia page had lost its formulas; the equations are
general knowledge. What the page states and we test: a quartic, the
circle-and-tangent construction, and a total area of about 0.10 for
a = 1. The size relation of the construction (a = 4 times the circle's
diameter) and the Kepler-folium link are our measurements.

Checks:
 1. forms: polar points satisfy the quartic; it is unchanged by x -> -x
    (two mirror-image leaves) and is of degree 4
 2. origin: the lowest-order term is a x^2 y, so the origin is a triple
    point with tangent lines x = 0 (counted twice) and y = 0
 3. area: shoelace area pi a^2 / 32 = 0.0982 for a = 1, which the page
    rounds to 0.10
 4. construction: circle C through O with tangent line L at O; for Q on
    C take P with PQ parallel to L and PQ = OQ; the points P lie on the
    bifolium with a = 4 d (d = the circle's diameter), one leaf for each
    side of Q
 5. Kepler's folium: turned by 90 deg the bifolium is Kepler's folium
    (x^2 + y^2)(y^2 + x(x + b)) = 4 k x y^2 with b = 0, k = a/4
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="bifolium.png")
args = ap.parse_args(); t0 = time.time()
a = 1.0
def F(x, y, A=a): return (x*x + y*y)**2 - A*x*x*y
th = np.linspace(0, math.pi, 400001); r = a*np.sin(th)*np.cos(th)**2; X, Y = r*np.cos(th), r*np.sin(th)

# 1. forms
res = np.max(np.abs(F(X, Y)))
rng = np.random.default_rng(11); px, py = rng.uniform(-1, 1, (2, 3000))
mir = np.max(np.abs(F(-px, py) - F(px, py)))
# degree: F(t x, t y) is a polynomial in t of degree 4 (fit 6 samples, top coefficients)
ts = np.linspace(0.5, 3, 7); Vals = np.array([F(t*0.3, t*0.7) for t in ts]); co = np.polyfit(ts, Vals, 6)
deg4 = abs(co[0]) < 1e-10 and abs(co[1]) < 1e-10 and abs(co[2]) > 1e-3
check(1, "forms", res < 1e-15 and mir == 0 and deg4,
      f"r = a sin t cos^2 t on (x^2+y^2)^2 = a x^2 y to {res:.1e}; F(-x, y) - F(x, y) = {mir:.0e}; along a ray F is a polynomial of degree 4 (t^6, t^5 coefficients {abs(co[0]):.0e}, {abs(co[1]):.0e})")

# 2. origin: triple point
hs = np.array([1e-2, 1e-3])
lead = [max(abs(F(h*cc, h*ss) + a*(h*cc)**2*(h*ss))/h**3 for cc, ss in [(0.6, 0.8), (-0.96, 0.28), (0.8, -0.6)]) for h in hs]
dirs = np.linspace(0, math.pi, 1800001); g = np.cos(dirs)**2*np.sin(dirs)
# x^2 y vanishes on y = 0 (0 and 180 deg) and on x = 0 where it touches zero without changing sign (double)
sgn_x0 = (np.sign(g[np.abs(dirs - math.pi/2 + 1e-3).argmin()]), np.sign(g[np.abs(dirs - math.pi/2 - 1e-3).argmin()]))
sgn_y0 = (float(np.sign(0.5**2*(-1e-3))), float(np.sign(0.5**2*(1e-3))))   # x^2 y just below and above y = 0 at x = 0.5
check(2, "origin", lead[-1] < lead[0] and lead[-1] < 2e-3 and sgn_x0 == (1.0, 1.0) and sgn_y0 == (-1.0, 1.0),
      f"(F + a x^2 y)/h^3 = {', '.join(f'{v:.1e}' for v in lead)} at h = 1e-2, 1e-3, so a x^2 y leads (multiplicity 3); "
      f"x^2 y keeps its sign across x = 0 (the doubled tangent) and changes sign across y = 0")

# 3. area
area = 0.5*abs(np.sum(X[:-1]*Y[1:] - X[1:]*Y[:-1]))
check(3, "area", abs(area - math.pi*a*a/32) < 1e-10 and round(area, 2) == 0.10,
      f"area {area:.10f} vs pi a^2/32 = {math.pi/32:.10f}; to two places {area:.2f}, the page's 0.10")

# 4. the construction
d = 0.25                                           # circle with diameter d, through O, tangent to the x-axis at O
phi = np.linspace(0.001, math.pi - 0.001, 20001)
Q = np.c_[d*np.sin(phi)*np.cos(phi), d*np.sin(phi)**2]; OQ = np.hypot(*Q.T)
leaves = []
for sg in (1, -1):
    P = Q + sg*np.c_[OQ, 0*OQ]; leaves.append(P)
Pall = np.vstack(leaves)
A_fit = float(np.dot(Pall[:, 0]**2*Pall[:, 1], (Pall[:, 0]**2 + Pall[:, 1]**2)**2)/np.dot(Pall[:, 0]**2*Pall[:, 1], Pall[:, 0]**2*Pall[:, 1]))
cres = np.max(np.abs(F(Pall[:, 0], Pall[:, 1], 4*d)))
sides = [int(np.sign(np.median(L[:, 0]))) for L in leaves]
check(4, "construction", abs(A_fit - 4*d) < 1e-12 and cres < 1e-15 and sorted(sides) == [-1, 1],
      f"points P fit (x^2+y^2)^2 = A x^2 y with A = {A_fit:.12f} = 4d (d = {d}), residual {cres:.1e}; PQ to one side traces the leaf at x {'>' if sides[0] > 0 else '<'} 0, the other side the other leaf")

# 5. Kepler's folium with b = 0, turned 90 deg
def Kep(x, y, b, k): return (x*x + y*y)*(y*y + x*(x + b)) - 4*k*x*y*y
kres = np.max(np.abs(Kep(Y, -X, 0.0, a/4)))          # (x, y) -> (y, -x) turns by -90 deg
kres2 = np.max(np.abs(Kep(py, -px, 0.0, a/4) - F(px, py)))
check(5, "Kepler folium", kres < 1e-15 and kres2 < 1e-14,
      f"the bifolium turned 90 deg lies on Kepler's folium with b = 0, k = a/4 to {kres:.1e}; the polynomials agree to {kres2:.1e}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]
ax.fill(X, Y, color="#f5a623", alpha=0.2); ax.plot(X, Y, color="#f5a623", lw=2)
ax.axvline(0, color="#c792ea", lw=1, ls="--"); ax.axhline(0, color="#c792ea", lw=1, ls="--")
ax.set_xlim(-0.45, 0.45); ax.set_ylim(-0.08, 0.35); ax.set_title("(x^2+y^2)^2 = a x^2 y: area pi a^2/32", color="#e6e6e6", fontsize=10)
ax = axs[1]
cc = plt.Circle((0, d/2), d/2, fill=False, color="#4ecdc4", lw=1.5); ax.add_patch(cc); ax.axhline(0, color="#3a3f47")
for L, col in zip(leaves, ("#f5a623", "#ef5350")): ax.plot(L[:, 0], L[:, 1], color=col, lw=2)
for ph in np.linspace(0.3, math.pi - 0.3, 9):
    q = np.array([d*math.sin(ph)*math.cos(ph), d*math.sin(ph)**2]); oq = math.hypot(*q)
    ax.plot([0, q[0]], [0, q[1]], color="#3a3f47", lw=0.8)
    ax.plot([q[0] - oq, q[0] + oq], [q[1], q[1]], color="#5a606a", lw=0.8)
    ax.plot(*q, "o", color="#4ecdc4", ms=3); ax.plot([q[0] - oq, q[0] + oq], [q[1], q[1]], "o", color="#e6e6e6", ms=3)
ax.set_xlim(-0.4, 0.4); ax.set_ylim(-0.05, 0.3); ax.set_title("circle, tangent, PQ = OQ parallel to it (a = 4d)", color="#e6e6e6", fontsize=10)
ax = axs[2]
tk = np.linspace(0, math.pi, 4001); k = a/4
for (b_, rr), col, lab in (((0.0, 4*k*np.cos(tk)*np.sin(tk)**2), "#f5a623", "b = 0 (bifolium)"),
                           ((k, -k*np.cos(3*tk)), "#4ecdc4", "b = k (trifolium)"),
                           ((4*k, -4*k*np.cos(tk)**3), "#c792ea", "b = 4k (simple folium)")):
    ax.plot(rr*np.cos(tk), rr*np.sin(tk), color=col, lw=1.8, label=lab)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper left")
ax.set_xlim(-1.15, 0.55); ax.set_ylim(-0.6, 0.6); ax.set_title("Kepler's folium family, k = a/4", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
