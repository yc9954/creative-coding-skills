"""Lill's method: real roots of a polynomial from a right-angled path.

Wikipedia (Lill's method): draw the coefficients as segments, turning 90
degrees counterclockwise each time (negative lengths walk backwards, zero
ones still turn); a launch at angle theta from the origin that bounces at
right angles off each segment line and ends at the terminus gives the root
-tan(theta); the construction evaluates the polynomial by Horner's method;
the Thales circle solves quadratics; clockwise turns negate the roots and
walking the figure backwards gives the negative reciprocals; the solution
path resembles the construction for the deflated polynomial. The exact
forms checked here (the miss along the last segment equals p(x), the
bounce points sit at the Horner partial values, path lengths are the
Ruffini coefficients times sqrt(1 + x^2)) are our measurements.

Checks:
 1. Horner: for random x the path launched at atan(-x) misses the terminus
    by exactly p(x) along the last segment, and its k-th bounce point sits
    at P_(k+1) - h_k d_k with h_k = c_0 x^k + ... + c_k, the Horner partial value
 2. roots: scanning theta finds exactly the real roots of four polynomials,
    including Wikipedia's 3x^3 + 2x^2 - 7x + 2 (1/3, 1, -2), x^3 - 2 with
    zero coefficients, and one with negative leading terms
 3. Thales circle: for 3x^2 + 5x - 2, the circle on start-terminus meets
    the middle segment's line where the paths for 1/3 and -2 bounce
 4. mirror and reversal: clockwise turns give -r; walking the figure from
    the terminus backwards (reversed coefficients, clockwise) gives -1/r
 5. deflation: at a root, the solution path's segment lengths divided by
    sqrt(1 + r^2) are the coefficients of p(x)/(x - r) (Ruffini)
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="lill_method.png")
args = ap.parse_args(); t0 = time.time()

def rot(v, a): c, s = math.cos(a), math.sin(a); return np.array([c*v[0] - s*v[1], s*v[0] + c*v[1]])
def lill(c, e0=(1.0, 0.0), h=1, P0=(0.0, 0.0)):
    """Coefficient path: segment k has signed length c[k] along e0 turned h*k*90 degrees."""
    e0 = np.array(e0, float); dirs = [rot(e0, h*k*math.pi/2) for k in range(len(c))]
    P = [np.array(P0, float)]
    for a, d in zip(c, dirs): P.append(P[-1] + a*d)
    return np.array(P), dirs
def shoot(c, theta, e0=(1.0, 0.0), h=1, P0=(0.0, 0.0)):
    """Launch at theta from e0; at each segment line turn the same way the segments do."""
    P, dirs = lill(c, e0, h, P0); q = P[0].copy(); u = rot(np.array(e0, float), theta); H = [q.copy()]
    for k in range(1, len(c)):
        s, _ = np.linalg.solve(np.array([u, -dirs[k]]).T, P[k] - q); q = q + s*u; H.append(q.copy()); u = rot(u, h*math.pi/2)
    return P, np.array(H), float(np.dot(P[-1] - H[-1], dirs[-1]))
def lill_roots(c, **kw):
    th = np.linspace(-math.pi/2 + 1e-4, math.pi/2 - 1e-4, 40001) + 1.2345e-7
    m = np.array([shoot(c, t, **kw)[2] for t in th]); out = []
    for i in np.where(np.sign(m[:-1]) != np.sign(m[1:]))[0]:
        lo, hi = th[i], th[i + 1]
        for _ in range(80):
            mid = (lo + hi)/2
            if np.sign(shoot(c, mid, **kw)[2]) == np.sign(shoot(c, lo, **kw)[2]): lo = mid
            else: hi = mid
        out.append(-math.tan((lo + hi)/2))
    return np.sort(np.array(out))
def real_roots(c):
    r = np.roots(c); return np.sort(r[np.abs(r.imag) < 1e-9].real)

# 1. Horner
rng = np.random.default_rng(7); c = [3.0, 2.0, -7.0, 2.0]; worst_m = worst_h = 0.0
for x in rng.uniform(-3, 3, 25):
    P, H, miss = shoot(c, math.atan(-x)); _, dirs = lill(c)
    worst_m = max(worst_m, abs(miss - np.polyval(c, x))/(1 + abs(np.polyval(c, x))))
    for k in range(1, len(c)):
        hk = np.polyval(c[:k + 1], x); worst_h = max(worst_h, float(np.linalg.norm(H[k] - (P[k + 1] - hk*dirs[k]))))
check(1, "Horner", worst_m < 1e-12 and worst_h < 1e-10,
      f"25 random x: miss along the last segment = p(x) to {worst_m:.0e} relative; bounce k at P_(k+1) - h_k d_k to {worst_h:.0e}")

# 2. roots by scanning theta
polys = {"3x^3 + 2x^2 - 7x + 2": [3.0, 2.0, -7.0, 2.0], "x^3 - 2": [1.0, 0.0, 0.0, -2.0],
         "-x^4 + 5x^2 - 4": [-1.0, 0.0, 5.0, 0.0, -4.0], "x^5 - 3x^3 + x - 0.2": [1.0, 0.0, -3.0, 0.0, 1.0, -0.2]}
ok2 = True; msg2 = []
for name, cc in polys.items():
    got, true = lill_roots(cc), real_roots(cc)
    ok2 &= len(got) == len(true) and (len(got) == 0 or np.max(np.abs(got - true)) < 1e-9)
    msg2.append(f"{name}: " + ", ".join(f"{v:.6f}" for v in got))
check(2, "roots", ok2, "; ".join(msg2) + " (all match numpy roots to 1e-9)")

# 3. Thales circle for 3x^2 + 5x - 2
q = [3.0, 5.0, -2.0]; P, dirs = lill(q); C = (P[0] + P[-1])/2; R = np.linalg.norm(P[-1] - P[0])/2
# middle segment line: P[1] + s*dirs[1]; intersect with the circle
d = dirs[1]; w = P[1] - C; B = 2*np.dot(w, d); Cc = np.dot(w, w) - R*R; disc = B*B - 4*Cc
pts = [P[1] + ((-B + sg*math.sqrt(disc))/2)*d for sg in (1, -1)]
from_circle = sorted(-(p[1] - P[0][1])/(p[0] - P[0][0]) for p in pts)          # -slope of the first leg
bounce = sorted(-math.tan(math.atan2(shoot(q, math.atan(-r))[1][1][1], shoot(q, math.atan(-r))[1][1][0])) for r in (1/3, -2))
check(3, "Thales circle", np.allclose(from_circle, [-2, 1/3], atol=1e-12) and np.allclose(from_circle, bounce, atol=1e-12),
      f"circle on start-terminus meets the middle line at slopes giving roots {from_circle[0]:.12f}, {from_circle[1]:.12f}; the bounce points of the two solution paths agree")

# 4. mirror and reversal
ok4 = True; msg4 = []
for name, cc in list(polys.items())[:3]:
    true = real_roots(cc)
    cw = lill_roots(cc, h=-1)
    P, dirs = lill(cc); rev = lill_roots(cc[::-1], e0=tuple(-dirs[-1]), h=-1, P0=tuple(P[-1]))
    nz = true[np.abs(true) > 1e-9]
    ok4 &= np.allclose(cw, np.sort(-true), atol=1e-9) and np.allclose(rev, np.sort(-1/nz), atol=1e-9)
    msg4.append(f"{name}: clockwise {', '.join(f'{v:.4f}' for v in cw)}; backwards {', '.join(f'{v:.4f}' for v in rev)}")
check(4, "mirror and reversal", ok4, "; ".join(msg4) + " (= -r and -1/r)")

# 5. deflation
ok5 = True; msg5 = []
for name, cc in list(polys.items())[:2]:
    for r in real_roots(cc):
        _, H, _ = shoot(cc, math.atan(-r)); L = np.linalg.norm(np.diff(H, axis=0), axis=1)/math.sqrt(1 + r*r)
        quo, rem = np.polydiv(cc, [1.0, -r])
        ok5 &= np.allclose(L, np.abs(quo), atol=1e-9) and abs(rem[-1]) < 1e-9
    msg5.append(f"{name}: at r = {r:.4f} path lengths / sqrt(1 + r^2) = {', '.join(f'{v:.4f}' for v in L)} vs |p/(x - r)| = {', '.join(f'{abs(v):.4f}' for v in quo)}")
check(5, "deflation", ok5, "; ".join(msg5))

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
ax = axs[0]
c = [3.0, 2.0, -7.0, 2.0]; P, _ = lill(c)
ax.plot(P[:, 0], P[:, 1], color="#e6e6e6", lw=2.4, marker="o", ms=4, label="coefficients 3, 2, -7, 2")
for r, col in zip(real_roots(c), ("#f5a623", "#4ecdc4", "#c792ea")):
    _, H, _ = shoot(c, math.atan(-r)); ax.plot(H[:, 0], H[:, 1], color=col, lw=1.6, label=f"root {r:g}")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="lower right")
ax.set_xlim(-1, 14); ax.set_ylim(-4.5, 7); ax.set_title("three launch angles hit the terminus", color="#e6e6e6", fontsize=10)
ax = axs[1]
q = [3.0, 5.0, -2.0]; P, _ = lill(q)
ax.plot(P[:, 0], P[:, 1], color="#e6e6e6", lw=2.4, marker="o", ms=4)
th = np.linspace(0, 2*math.pi, 400); ax.plot(C[0] + R*np.cos(th), C[1] + R*np.sin(th), color="#3a3f47", lw=1.2, ls="--")
ax.axvline(P[1][0], color="#3a3f47", lw=0.8)
for p, col in zip(pts, ("#f5a623", "#4ecdc4")):
    ax.plot([P[0][0], p[0], P[-1][0]], [P[0][1], p[1], P[-1][1]], color=col, lw=1.8); ax.plot(*p, "o", color="#ef5350", ms=5)
ax.set_xlim(-2, 7); ax.set_ylim(-4.5, 7.5); ax.set_title("Thales circle: 3x^2 + 5x - 2 gives 1/3 and -2", color="#e6e6e6", fontsize=10)
ax = axs[2]
c = [1.0, 0.0, -3.0, 0.0, 1.0, -0.2]; P, _ = lill(c)
ax.plot(P[:, 0], P[:, 1], color="#e6e6e6", lw=2.4, marker="o", ms=4)
cols = ("#f5a623", "#4ecdc4", "#c792ea", "#ef5350", "#9aa0a6")
for r, col in zip(real_roots(c), cols):
    _, H, _ = shoot(c, math.atan(-r)); ax.plot(H[:, 0], H[:, 1], color=col, lw=1.3, label=f"{r:.4f}")
lg = ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper left", title="x^5 - 3x^3 + x - 0.2", title_fontsize=8)
lg.get_title().set_color("#e6e6e6")
ax.set_xlim(-0.5, 7.5); ax.set_ylim(-2.2, 3.6); ax.set_title("zero coefficients still turn: five roots", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
