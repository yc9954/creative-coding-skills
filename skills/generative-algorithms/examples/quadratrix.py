"""Quadratrix of Hippias: the crossing of a rotating line and a sliding
line in a square, used to divide angles and square the circle, and its
inverse, the cochleoid.

Setup (Wikipedia's construction): square of side a with corner O at the
origin; one line turns about O from vertical to horizontal at a steady
rate while a horizontal line slides from y = a to y = 0 at a steady rate,
both arriving together. The closed forms below (x = (2a/pi) phi cot phi,
endpoint 2a/pi, area (2 ln 2 / pi) a^2, cochleoid r = c sin phi / phi)
are general knowledge or our derivation, measured; the page's formulas
were lost from the stored copy.

Checks:
 1. the two moving lines, intersected step by step, trace one smooth
    curve; the crossing tends to (2a/pi, 0) as the lines arrive, where
    they coincide and have no unique crossing (Sporus)
 2. dividing angles: cutting the height of the crossing into 3 (or 5)
    equal parts and reading the quadratrix back gives exactly a third
    (fifth) of the angle
 3. squaring the circle: from the endpoint E, the rectangle a x a^2/(2E)
    has the quarter circle's area; its geometric-mean square (Euclid's
    theorem, built with a semicircle) does too, and the doubled square
    matches the full circle
 4. area under the quadratrix in the unit square: (2 ln 2)/pi by the
    shoelace of the traced points
 5. inversion in a circle about O turns the quadratrix (extended to
    negative parameters) into the cochleoid r = c sin phi / phi, and back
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="quadratrix.png")
args = ap.parse_args(); t0 = time.time()
a = 1.0

def crossing(s):
    """time s in [0, 1): rotating line through O at angle (pi/2)(1 - s), sliding line y = a(1 - s)"""
    phi = 0.5*math.pi*(1 - s); y = a*(1 - s)
    d = np.array([math.cos(phi), math.sin(phi)])      # rotating line: t d
    # horizontal line y = const: t sin(phi) = y
    return d*(y/d[1]), phi

# 1. the moving lines
S = np.linspace(0, 1 - 1e-9, 20001)
Q = np.array([crossing(s)[0] for s in S]); PH = np.array([crossing(s)[1] for s in S])
closed = np.max(np.abs(Q[:, 0] - (2*a/math.pi)*PH/np.tan(PH)))
seq = [crossing(1 - 10.0**-k)[0][0] for k in (2, 4, 6, 8)]
phi_end, y_end = 0.5*math.pi*(1 - 1.0), a*(1 - 1.0)                 # both motions at arrival
d_rot = (math.cos(phi_end), math.sin(phi_end)); d_sl = (1.0, 0.0)
coincide = abs(d_rot[0]*d_sl[1] - d_rot[1]*d_sl[0]) < 1e-15 and y_end == 0.0   # parallel, and the sliding line passes through O
steps = np.hypot(*np.diff(Q, axis=0).T)
check(1, "moving lines", closed < 1e-12 and abs(seq[-1] - 2*a/math.pi) < 1e-12 and coincide and steps.max() < 1e-3,
      f"crossings match x = (2a/pi) phi cot phi to {closed:.1e}, largest step {steps.max():.1e}; near arrival x = " +
      ", ".join(f"{v:.10f}" for v in seq) + f" -> 2a/pi = {2*a/math.pi:.10f}; at arrival both lines are the x axis (no unique crossing)")

# 2. dividing angles
def point_at_angle(theta):
    # the quadratrix point on the ray at angle theta: y = (2a/pi) theta
    y = 2*a/math.pi*theta; return np.array([y/math.tan(theta), y])
def angle_at_height(y):
    s = 1 - y/a; return crossing(s)[1], crossing(s)[0]
rows, worst = [], 0.0
for th_deg in (20, 45, 72, 89):
    th = math.radians(th_deg)
    # find where the ray meets the traced curve (no formula): nearest traced point in angle
    ang = np.arctan2(Q[:, 1], Q[:, 0]); k = np.argmin(np.abs(ang - th)); yP = Q[k, 1]
    for n in (3, 5):
        phi_n, _ = angle_at_height(yP/n)
        worst = max(worst, abs(phi_n - th/n))
    rows.append(f"{th_deg} deg -> {math.degrees(angle_at_height(yP/3)[0]):.4f} / {math.degrees(angle_at_height(yP/5)[0]):.4f}")
check(2, "dividing angles", worst < 2e-4,
      "angle -> third / fifth read off the traced curve: " + "; ".join(rows) + f" (largest error {math.degrees(worst):.1e} deg, set by the 20001-point trace)")

# 3. squaring the circle
E = seq[-1]
L = a*a/(2*E)                                         # fourth proportional: E : a = a : 2L  (intercept theorem)
rect = a*L
# geometric mean by a semicircle on a segment of length a + L: height at the join
R = (a + L)/2; xj = a - R; side = math.sqrt(R*R - xj*xj)
check(3, "squaring the circle", abs(rect - math.pi*a*a/4) < 1e-10 and abs(side*side - math.pi*a*a/4) < 1e-10 and abs((2*side)**2 - math.pi*a*a) < 1e-9,
      f"E = {E:.10f}; rectangle a x a^2/(2E) = {rect:.10f}, quarter circle {math.pi*a*a/4:.10f}; semicircle mean side {side:.10f}, "
      f"its square {side*side:.10f}; doubled square {(2*side)**2:.10f} vs circle {math.pi*a*a:.10f}")

# 4. area
poly = np.r_[[[0.0, 0.0]], Q]                 # O, then the curve from (0, a) down to (E, 0)
area = 0.5*abs(np.sum(poly[:, 0]*np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1)*poly[:, 1]))
check(4, "area", abs(area - 2*math.log(2)/math.pi) < 1e-6,
      f"region between the y axis, the curve and the base, by shoelace: {area:.8f}; (2 ln 2)/pi = {2*math.log(2)/math.pi:.8f}")

# 5. inversion and the cochleoid
phis = np.linspace(-6.0, 6.0, 24001); phis = phis[np.abs(phis) > 1e-6]
rq = (2*a/math.pi)*phis/np.sin(phis)
ok_r = np.abs(np.sin(phis)) > 1e-3
Qx = np.c_[rq*np.cos(phis), rq*np.sin(phis)][ok_r]; ph_ok = phis[ok_r]
Rinv = 1.0
C = Qx*(Rinv**2/np.sum(Qx*Qx, axis=1))[:, None]
rc = np.hypot(*C.T)*np.sign(np.sum(C*np.c_[np.cos(ph_ok), np.sin(ph_ok)], axis=1))
cfit = rc*ph_ok/np.sin(ph_ok)
back = C*(Rinv**2/np.sum(C*C, axis=1))[:, None]
check(5, "cochleoid", np.ptp(cfit)/np.mean(cfit) < 1e-12 and np.max(np.abs(back - Qx)) < 1e-9,
      f"inverse points satisfy r phi / sin phi = {np.mean(cfit):.10f} (pi R^2/(2a) = {math.pi*Rinv**2/(2*a):.10f}), spread {np.ptp(cfit):.1e}, "
      f"over phi in [-6, 6]; inverting again returns the quadratrix to {np.max(np.abs(back - Qx)):.1e}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
ax = axs[0]
ax.plot([0, a, a, 0, 0], [0, 0, a, a, 0], color="#3a3f47"); w = np.linspace(0, math.pi/2, 200); ax.plot(a*np.cos(w), a*np.sin(w), color="#3a3f47")
ax.plot(Q[:, 0], Q[:, 1], color="#f5a623", lw=2)
for s_, col in ((0.35, "#4ecdc4"), (0.7, "#c792ea")):
    p, ph = crossing(s_); ax.plot([0, 1.3*math.cos(ph)], [0, 1.3*math.sin(ph)], color=col, lw=1); ax.axhline(p[1], color=col, lw=1, ls="--"); ax.plot(*p, "o", color="#ef5350", ms=5)
ax.plot(2*a/math.pi, 0, "s", color="#ef5350"); ax.set_xlim(-0.05, 1.1); ax.set_ylim(-0.05, 1.1)
ax.set_title("two steady motions, endpoint 2a/pi", color="#e6e6e6")
ax = axs[1]; ax.plot(Q[:, 0], Q[:, 1], color="#f5a623", lw=1.5)
th = math.radians(72); P0 = point_at_angle(th); ax.plot([0, P0[0]], [0, P0[1]], color="#4ecdc4")
for j in (1, 2):
    pj = crossing(1 - j*P0[1]/(3*a))[0]; ax.plot([0, pj[0]*1.4], [0, pj[1]*1.4], color="#c792ea", lw=1); ax.axhline(j*P0[1]/3, color="#3a3f47", lw=0.8)
ax.set_xlim(-0.05, 1.1); ax.set_ylim(-0.05, 1.1); ax.set_title("trisecting 72 deg with the curve", color="#e6e6e6")
ax = axs[2]; ph2 = np.linspace(-12, 12, 6000); ph2 = ph2[np.abs(ph2) > 1e-6]; rcoch = (math.pi/(2*a))*np.sin(ph2)/ph2
ax.plot(rcoch*np.cos(ph2), rcoch*np.sin(ph2), color="#4ecdc4", lw=1.5)
ax.set_title("cochleoid r = c sin(phi)/phi (inverse)", color="#e6e6e6")
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(6, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
