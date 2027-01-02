"""The besace: x = a cos t + b sin t, y = -sin t (a cos t + b sin t).

The parametrization is the one John D. Cook plots when fitting the Meta
logo; 2dcurves says the besace is a Lissajous curve, becomes the
lemniscate of Gerono at the parameter value zero, and approaches a
parabola for a large parameter. The implicit quartic, the Gerono
decomposition and the area are our derivation, measured here.

Checks:
 1. quartic: every point satisfies (x^2 + b y)^2 = a^2 (x^2 - y^2)
    (eliminate t: sin t = -y/x, cos t = (x + b y/x)/a); b = 0 is the
    lemniscate of Gerono x^4 = a^2 (x^2 - y^2)
 2. Gerono plus a parabolic shear: with R = sqrt(a^2 + b^2) and
    s = t - atan2(b, a), x = R cos s and
    y = (a/R)(-R sin s cos s) - (b/R^2) x^2
 3. Lissajous 1:2: x = R cos s, y + b/2 = (R/2) cos(2t + phase); width 2R,
    height R for every (a, b), so the aspect ratio is fixed at 2:1
 4. node: the only self-crossing is the origin, reached twice per turn with
    two distinct tangents
 5. area: each loop encloses (2/3) a R, Gerono's 2R^2/3 scaled by a/R,
    since a vertical shear by a function of x keeps area
 6. parabola limit: the curve stays within exactly a/2 of the parabola
    y = -b x^2/R^2, so relative to its height R (a/(2R)) it closes on the
    parabola as b/a grows, and b/R^2 tends to 1/b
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="besace.png")
args = ap.parse_args(); t0 = time.time()

def besace(a, b, t):
    u = a*np.cos(t) + b*np.sin(t); return u, -np.sin(t)*u
t = np.linspace(0, 2*math.pi, 400001)[:-1]
params = [(1.0, 0.0), (1.0, 0.4), (1.0, 1.5), (0.6, 2.0), (97.98, 20.0)]

# 1. quartic
res = []
for a, b in params:
    x, y = besace(a, b, t); sc = (a*a + b*b)**2
    res.append(float(np.max(np.abs((x*x + b*y)**2 - a*a*(x*x - y*y))))/sc)
xg, yg = besace(1.0, 0.0, t); dger = float(np.max(np.abs(xg**4 - (xg*xg - yg*yg))))
check(1, "quartic", max(res) < 1e-14 and dger < 1e-15,
      f"(x^2 + b y)^2 = a^2 (x^2 - y^2) to {max(res):.0e} relative over {len(params)} (a, b); b = 0 gives x^4 = x^2 - y^2 to {dger:.0e}")

# 2. Gerono plus parabolic shear
d2 = 0.0
for a, b in params:
    R = math.hypot(a, b); s = t - math.atan2(b, a); x, y = besace(a, b, t)
    d2 = max(d2, float(np.max(np.abs(x - R*np.cos(s))))/R, float(np.max(np.abs(y - ((a/R)*(-R*np.sin(s)*np.cos(s)) - (b/R**2)*x*x))))/R)
check(2, "Gerono + shear", d2 < 1e-14, f"x = R cos s and y = (a/R) y_Gerono - (b/R^2) x^2 to {d2:.0e} relative")

# 3. Lissajous 1:2 and the fixed aspect ratio
d3 = 0.0; asp = []
for a, b in params:
    R = math.hypot(a, b); x, y = besace(a, b, t)
    ph = math.atan2(a, b)                                            # y + b/2 = (R/2) cos(2t + ph): -(a/2) sin 2t + (b/2) cos 2t
    d3 = max(d3, float(np.max(np.abs(y + b/2 - (R/2)*np.cos(2*t + ph))))/R)
    w, h = float(x.max() - x.min()), float(y.max() - y.min()); asp.append((w/(2*R), h/R))
check(3, "Lissajous 1:2", d3 < 1e-14 and all(abs(p - 1) < 1e-9 and abs(q - 1) < 1e-9 for p, q in asp),
      f"y + b/2 = (R/2) cos(2t + phase) to {d3:.0e}; width/2R and height/R = 1 to 1e-9 for all {len(params)} (a, b), so width:height is always 2:1")

# 4. node
def crossings(X, Y):
    A_ = np.c_[X, Y]; B_ = np.roll(A_, -1, 0); n = len(A_); hits = []
    for i in range(n):
        p, r = A_[i], B_[i] - A_[i]; end = n - (1 if i == 0 else 0)
        q = A_[i + 2:end]; sv = B_[i + 2:end] - q
        if len(q) == 0: continue
        den = r[0]*sv[:, 1] - r[1]*sv[:, 0]; ok = np.abs(den) > 1e-15; qp = q - p; dd = np.where(ok, den, 1)
        u = np.where(ok, (qp[:, 0]*sv[:, 1] - qp[:, 1]*sv[:, 0])/dd, -1); v = np.where(ok, (qp[:, 0]*r[1] - qp[:, 1]*r[0])/dd, -1)
        for j in np.where((u >= 0) & (u < 1) & (v >= 0) & (v < 1))[0]: hits.append(p + u[j]*r)
    return hits
tc = np.linspace(0, 2*math.pi, 2001)[:-1] + 1e-3
ok4 = True; msg4 = []
for a, b in params[:4]:
    hs = crossings(*besace(a, b, tc)); tz = math.atan2(-a, b)
    v = [np.array([-a*math.sin(tt) + b*math.cos(tt), -(math.cos(tt)*(a*math.cos(tt) + b*math.sin(tt)) + math.sin(tt)*(-a*math.sin(tt) + b*math.cos(tt)))]) for tt in (tz, tz + math.pi)]
    sn = abs(v[0][0]*v[1][1] - v[0][1]*v[1][0])/(np.linalg.norm(v[0])*np.linalg.norm(v[1]))
    x0, y0 = besace(a, b, np.array([tz, tz + math.pi]))
    ok4 &= len(hs) == 1 and np.hypot(*hs[0]) < 1e-3 and float(np.max(np.hypot(x0, y0))) < 1e-15 and sn > 0.05
    msg4.append(f"b = {b}: {len(hs)} crossing, sin(tangent angle) {sn:.3f}")
check(4, "node", ok4, "; ".join(msg4) + "; both at the origin, t = atan2(-a, b) and + pi")

# 5. loop areas
ok5 = True; msg5 = []
for a, b in params[:4]:
    R = math.hypot(a, b); tz = math.atan2(-a, b)
    for k in range(2):
        tl = np.linspace(tz + k*math.pi, tz + (k + 1)*math.pi, 200001); x, y = besace(a, b, tl)
        A_ = abs(0.5*float(np.sum(x[:-1]*y[1:] - x[1:]*y[:-1])))
        ok5 &= abs(A_ - 2*a*R/3) < 1e-9
    msg5.append(f"b = {b}: {A_:.9f} vs (2/3) a R = {2*a*R/3:.9f}")
check(5, "loop areas", ok5, "; ".join(msg5))

# 6. parabola limit
ok6 = True; msg6 = []
for ratio in (2, 10, 50):
    a, b = 1.0, float(ratio); R = math.hypot(a, b); x, y = besace(a, b, t)
    dev = float(np.max(np.abs(y + b*x*x/R**2)))
    ok6 &= abs(dev - a/2) < 1e-6; msg6.append(f"b/a = {ratio}: max |y + b x^2/R^2| = {dev:.6f}, / height {dev/R:.4f}")
check(6, "parabola limit", ok6, "; ".join(msg6) + " (always a/2)")

# 7. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
ax = axs[0]
for (a, b), col in zip(params[:4], ("#4ecdc4", "#f5a623", "#c792ea", "#ef5350")):
    x, y = besace(a, b, t); ax.plot(x, y, color=col, lw=1.6, label=f"a = {a}, b = {b}")
ax.plot(0, 0, "o", color="#e6e6e6", ms=4)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="lower left")
ax.set_xlim(-2.3, 2.3); ax.set_ylim(-2.4, 0.8); ax.set_title("b = 0 is Gerono's lemniscate; all cross at the origin", color="#e6e6e6", fontsize=10)
ax = axs[1]
a, b = 1.0, 1.2; R = math.hypot(a, b); s = t - math.atan2(b, a); x, y = besace(a, b, t)
ax.plot(R*np.cos(s), -R*np.sin(s)*np.cos(s), color="#3a3f47", lw=1.4, label="Gerono, radius R")
ax.plot(R*np.cos(s), (a/R)*(-R*np.sin(s)*np.cos(s)), color="#4ecdc4", lw=1.4, label="squashed by a/R")
xx = np.linspace(-R, R, 200); ax.plot(xx, -xx*xx*b/R**2, color="#c792ea", lw=1, ls="--", label="shear -b x^2/R^2")
ax.plot(x, y, color="#f5a623", lw=2.2, label="besace")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="lower left")
ax.set_xlim(-1.8, 1.8); ax.set_ylim(-2.0, 0.9); ax.set_title("Gerono, squashed, then sheared along a parabola", color="#e6e6e6", fontsize=10)
ax = axs[2]
a, b = 97.98, 20.0; x, y = besace(a, b, t)
ax.plot(x, -y, color="#4ecdc4", lw=9, solid_capstyle="round")
ax.set_xlim(-130, 130); ax.set_ylim(-70, 70); ax.set_title("a = 97.98, b = 20 (the logo fit), flipped", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(7, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
