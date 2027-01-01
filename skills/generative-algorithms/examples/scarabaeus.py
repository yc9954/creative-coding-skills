"""Scarabaeus (beetle curve): r = b cos(2 theta) - a cos(theta),
(x^2 + y^2)(x^2 + y^2 + a x)^2 - b^2 (x^2 - y^2)^2 = 0.

Equations, the quadrifolium case, the signed area and the astroid-pedal
construction as MathWorld states them. The origin-pass count is our
measurement.

Checks:
 1. forms: polar points satisfy the sextic for several (a, b); a = 0 is
    the quadrifolium r = b cos 2 theta; along rays the polynomial has
    degree 6
 2. signed area: (1/2) integral r^2 d theta over a full turn equals
    (pi/2)(a^2 + b^2); on a grid, the winding-weighted area matches it,
    while the area of the union of the loops is smaller wherever loops
    overlap (winding number 2)
 3. astroid pedal: build the astroid of scale 2b as points, turn it by
    -pi/4, move its centre to (-a, 0), take tangents from neighbouring
    points and drop perpendiculars from the origin; the feet lie on the
    sextic
 4. origin passes: r = 0 where 2b cos^2 t - a cos t - b = 0; the count of
    passes over a full turn is 4 whenever |a| < |b| (both roots inside
    [-1, 1]) and 2 when |a| > |b|
 5. render
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 5
fails = 0
def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {name}: {'ok' if ok else 'FAIL'} ({msg})")
    if not ok: fails += 1

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="scarabaeus.png")
args = ap.parse_args(); t0 = time.time()
def F(x, y, a, b): s = x*x + y*y; return s*(s + a*x)**2 - b*b*(x*x - y*y)**2
def curve(a, b, n=400001):
    th = np.linspace(0, 2*math.pi, n); r = b*np.cos(2*th) - a*np.cos(th); return th, r, r*np.cos(th), r*np.sin(th)
PARAMS = ((0.5, 1.0), (1.0, 1.0), (1.6, 1.0), (0.2, 1.3))

# 1. forms
res = 0.0
for a, b in PARAMS:
    _, _, X, Y = curve(a, b); res = max(res, float(np.max(np.abs(F(X, Y, a, b)))))
th, r, X, Y = curve(0.0, 1.0)
quad = float(np.max(np.abs((X*X + Y*Y)**3 - (X*X - Y*Y)**2)))
ts = np.linspace(0.5, 3, 9); co = np.polyfit(ts, [F(t*0.3, t*0.7, 0.5, 1.0) for t in ts], 8)
deg6 = max(abs(co[0]), abs(co[1])) < 1e-9 and abs(co[2]) > 1e-4
check(1, "forms", res < 1e-12 and quad < 1e-14 and deg6,
      f"polar points on the sextic to {res:.1e} for (a, b) in {PARAMS}; a = 0 gives (x^2+y^2)^3 = (x^2-y^2)^2 to {quad:.1e}; degree 6 along a ray (t^8, t^7 terms {max(abs(co[0]), abs(co[1])):.0e})")

# 2. signed area vs the area of the union
def winding_grid(X, Y, n=320, pad=0.05):
    x0, x1, y0, y1 = X.min() - pad, X.max() + pad, Y.min() - pad, Y.max() + pad
    gx, gy = np.meshgrid(np.linspace(x0, x1, n), np.linspace(y0, y1, n)); W = np.zeros_like(gx)
    for j in range(len(X) - 1):
        a1 = np.arctan2(Y[j] - gy, X[j] - gx); a2 = np.arctan2(Y[j + 1] - gy, X[j + 1] - gx)
        W += np.angle(np.exp(1j*(a2 - a1)))
    cell = (x1 - x0)/(n - 1)*(y1 - y0)/(n - 1)
    return np.rint(W/(2*math.pi)), cell
rows = []
for a, b in PARAMS:
    th, r, X, Y = curve(a, b)
    f = 0.5*r*r; integ = float(np.sum((f[1:] + f[:-1])/2)*(th[1] - th[0]))
    _, _, Xs, Ys = curve(a, b, 1201)
    W, cell = winding_grid(Xs, Ys)
    weighted = float(np.sum(W)*cell); union = float(np.sum(W != 0)*cell)
    rows.append((a, b, integ, math.pi/2*(a*a + b*b), abs(weighted), union, int(np.abs(W).max())))
err = max(abs(r_[2] - r_[3]) for r_ in rows)
wgt = max(abs(r_[4] - r_[3])/r_[3] for r_ in rows)
diff_union = [r_ for r_ in rows if r_[6] > 1 and abs(r_[5] - r_[4])/r_[4] > 0.05]
check(2, "signed area", err < 1e-9 and wgt < 0.02 and len(diff_union) >= 1,
      "; ".join(f"(a, b) = ({r_[0]}, {r_[1]}): integral {r_[2]:.9f} = pi/2 (a^2+b^2), winding-weighted grid {r_[4]:.3f}, union {r_[5]:.3f}, max winding {r_[6]}" for r_ in rows))

# 3. astroid pedal, built geometrically
worst = 0.0
for a, b in PARAMS:
    R = 2*abs(b); u = np.linspace(0, 2*math.pi, 200001)
    A = np.c_[R*np.cos(u)**3, R*np.sin(u)**3]
    ang = -math.pi/4 if b > 0 else math.pi/4
    Rm = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    A = A @ Rm.T + np.array([-a, 0.0])
    T = np.roll(A, -1, axis=0) - np.roll(A, 1, axis=0)                  # tangent from neighbouring points
    good = np.hypot(*T.T) > 1e-6*R                                       # skip the four cusps
    P, T = A[good], T[good]
    Tn = T/np.hypot(*T.T)[:, None]
    foot = P - np.sum(P*Tn, 1)[:, None]*Tn
    worst = max(worst, float(np.max(np.abs(F(foot[:, 0], foot[:, 1], a, b)))/(1 + (a*a + b*b)**3)))
check(3, "astroid pedal", worst < 1e-7,
      f"feet of perpendiculars from the origin to tangents of the turned, shifted astroid (scale 2b) lie on the sextic to {worst:.1e} (relative), for all four (a, b)")

# 4. origin passes
cnt = []
for a, b in PARAMS:
    th, r, _, _ = curve(a, b, 2000001); nz = r != 0
    s = np.sign(r[nz]); passes = int(np.sum(s[:-1] != s[1:]))
    roots = np.roots([2*b, -a, -b]); inside = int(np.sum(np.abs(roots.real) <= 1))
    cnt.append((a, b, passes, inside))
ok4 = all((c[2] == 4) == (abs(c[0]) < abs(c[1])) for c in cnt if abs(c[0]) != abs(c[1])) and all(c[2] == 2*c[3] for c in cnt if abs(c[0]) != abs(c[1]))
check(4, "origin passes", ok4,
      "; ".join(f"(a, b) = ({c[0]}, {c[1]}): {c[2]} sign changes of r, {c[3]} roots of 2b c^2 - a c - b in [-1, 1]" for c in cnt))

# 5. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
ax = axs[0]
for (a, b), col in zip(PARAMS[:3], ("#f5a623", "#4ecdc4", "#c792ea")):
    _, _, X, Y = curve(a, b, 4001); ax.plot(X, Y, color=col, lw=1.8, label=f"a = {a}, b = {b}")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper right")
ax.set_xlim(-2.8, 1.8); ax.set_ylim(-1.6, 1.6); ax.set_title("r = b cos 2t - a cos t: nested and overlapping loops", color="#e6e6e6", fontsize=10)
ax = axs[1]
a, b = 0.5, 1.0
R = 2*b; u = np.linspace(0, 2*math.pi, 2000); A = np.c_[R*np.cos(u)**3, R*np.sin(u)**3]
Rm = np.array([[math.cos(-math.pi/4), -math.sin(-math.pi/4)], [math.sin(-math.pi/4), math.cos(-math.pi/4)]]); A = A @ Rm.T + np.array([-a, 0.0])
ax.plot(A[:, 0], A[:, 1], color="#4ecdc4", lw=1.5)
_, _, X, Y = curve(a, b, 4001); ax.plot(X, Y, color="#f5a623", lw=2)
for j in range(40, 2000, 80):
    p = A[j]; tv = A[j + 1] - A[j - 1]; tv /= np.linalg.norm(tv); fp = p - np.dot(p, tv)*tv
    ax.plot([p[0] - 3*tv[0], p[0] + 3*tv[0]], [p[1] - 3*tv[1], p[1] + 3*tv[1]], color="#3a3f47", lw=0.5)
    ax.plot([0, fp[0]], [0, fp[1]], color="#c792ea", lw=0.6); ax.plot(*fp, "o", color="#ef5350", ms=3)
ax.set_xlim(-2.6, 1.6); ax.set_ylim(-2.1, 2.1); ax.set_title("pedal of a turned astroid centred at (-a, 0)", color="#e6e6e6", fontsize=10)
ax = axs[2]
for a, col in ((0.0, "#4ecdc4"), (0.2, "#c792ea"), (0.5, "#f5a623")):
    _, _, X, Y = curve(a, 1.0, 4001); ax.plot(X, Y, color=col, lw=1.6, label=f"a = {a}" + (" (quadrifolium)" if a == 0 else ""))
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="upper right")
ax.set_xlim(-1.7, 1.7); ax.set_ylim(-1.3, 1.3); ax.set_title("a -> 0: back to the four-leaved rose", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(5, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
