"""Hyperbolic (reciprocal) spiral r = a / phi, from the Wikipedia page's
properties, each measured.

The page's equations were lost from the stored copy; r = a/phi and the
asymptote y = a are general knowledge, measured here.

Checks:
 1. shape: the branch closes in on the horizontal line y = a as phi -> 0
    and winds into the pole without reaching it; the pitch angle
    (tan = |r'|/r) grows with distance from the centre, against constant for
    the logarithmic and shrinking for the Archimedean spiral
 2. two constructions: the circle inverse of an Archimedean spiral and the
    central projection of a helix onto a plane across its axis both give
    r phi = const
 3. Cotes: a particle under an attractive inverse-cube force, started on
    the spiral with the matching speed, stays on it (RK4); the page's
    equal-arc property is r phi = a itself and is only drawn
 4. sector area: the area swept between two radii is proportional to their
    difference (constant a/2, measured)
 5. Maxwell: rolling the spiral along a straight line, the pole traces a
    tractrix (tangent segment from the path to the line of constant length,
    measured as a)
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="hyperbolic_spiral.png")
args = ap.parse_args(); t0 = time.time()
A = 1.0
def spiral(phi): r = A/phi; return np.c_[r*np.cos(phi), r*np.sin(phi)]

# 1. shape
small = np.geomspace(1e-6, 1e-2, 200); P = spiral(small)
asym = float(np.max(np.abs(P[:, 1] - A)))
xfar = float(P[0, 0])
big = np.linspace(50, 500, 2000); Pb = spiral(big)
rmin, turns = float(np.min(np.hypot(*Pb.T))), (big[-1] - big[0])/(2*math.pi)
phi = np.linspace(0.2, 20, 4000)
pitch_h = np.degrees(np.arctan(1/phi))                 # |r'|/r = 1/phi
rr_h = A/phi
pitch_a = np.degrees(np.arctan(1/phi))                 # Archimedean r = phi: |r'|/r = 1/phi but r grows with phi
rr_a = phi
order_h = np.all(np.diff(pitch_h[np.argsort(rr_h)]) > 0)
order_a = np.all(np.diff(pitch_a[np.argsort(rr_a)]) < 0)
# logarithmic r = e^(k phi): |r'|/r = k
k = 0.2; rr_l = np.exp(k*phi); pitch_l = np.degrees(np.arctan(np.abs(np.gradient(rr_l, phi, edge_order=2))/rr_l))[5:-5]
check(1, "shape", asym < 1e-4 and xfar > 1e5 and rmin > 0 and order_h and order_a and np.ptp(pitch_l) < 1e-2,
      f"|y - a| <= {asym:.1e} for phi <= 0.01 while x reaches {xfar:.1e}; {turns:.0f} turns from phi = 50 to 500 stay {rmin:.1e} from the pole; "
      f"pitch angle rises with r (hyperbolic, {pitch_h.min():.1f} -> {pitch_h.max():.1f} deg), falls (Archimedean), "
      f"constant {pitch_l.mean():.2f} deg (logarithmic, numeric derivative)")

# 2. inversion and helix projection
b = 0.3; ph2 = np.linspace(0.3, 25, 3000)
Ar = np.c_[b*ph2*np.cos(ph2), b*ph2*np.sin(ph2)]
Inv = Ar / np.sum(Ar**2, axis=1)[:, None]
pr_inv = np.hypot(*Inv.T) * np.unwrap(np.arctan2(Inv[:, 1], Inv[:, 0]))
Rh, ch, f = 1.0, 0.25, 2.0                             # helix (R cos t, R sin t, c t), eye at the origin, plane z = f
t = np.linspace(0.5, 30, 3000)
H = np.c_[Rh*np.cos(t), Rh*np.sin(t), ch*t]
proj = H[:, :2] * (f/H[:, 2])[:, None]
pr_hel = np.hypot(*proj.T) * np.unwrap(np.arctan2(proj[:, 1], proj[:, 0]))
rel = lambda v: float(np.ptp(v)/np.mean(v))
check(2, "inversion and helix", rel(pr_inv) < 1e-12 and rel(pr_hel) < 1e-12,
      f"inverse of r = {b} phi: r phi = {pr_inv.mean():.6f} (1/b = {1/b:.6f}), spread {rel(pr_inv):.1e}; "
      f"helix projected: r phi = {pr_hel.mean():.6f} (R f / c = {Rh*f/ch:.6f}), spread {rel(pr_hel):.1e}")

# 3. Cotes: an orbit under an attractive inverse-cube force
h = 1.3                                        # angular momentum per unit mass
def acc(q): r2 = q @ q; return -h*h*q/r2**2     # |F| = h^2 / r^3, toward O
p0 = 0.8; r0 = A/p0
pos = np.array([r0*math.cos(p0), r0*math.sin(p0)])
er, et = pos/r0, np.array([-math.sin(p0), math.cos(p0)])
vt = h/r0; vr = vt*(-A/p0**2)/r0                # dr/dt = (dr/dphi) dphi/dt, dphi/dt = h / r^2
vel = vr*er + vt*et
phis, rs, step = [], [], 0
energy0 = 0.5*(vel @ vel) - h*h/(2*(pos @ pos))
while pos @ pos > 0.1**2 and step < 400000:
    dt = 2e-3*(pos @ pos)/h                    # step shrinks with r^2 so each step turns a fixed small angle
    k1v, k1x = acc(pos), vel
    k2v, k2x = acc(pos + 0.5*dt*k1x), vel + 0.5*dt*k1v
    k3v, k3x = acc(pos + 0.5*dt*k2x), vel + 0.5*dt*k2v
    k4v, k4x = acc(pos + dt*k3x), vel + dt*k3v
    pos = pos + dt*(k1x + 2*k2x + 2*k3x + k4x)/6; vel = vel + dt*(k1v + 2*k2v + 2*k3v + k4v)/6
    step += 1
    if step % 20 == 0: phis.append(math.atan2(pos[1], pos[0])); rs.append(math.hypot(*pos))
phis = np.unwrap(np.array(phis)); rs = np.array(rs)
rphi = rs*phis
energy = 0.5*(vel @ vel) - h*h/(2*(pos @ pos))
check(3, "Cotes inverse-cube orbit", np.ptp(rphi)/A < 1e-6 and phis[-1] > 9 and abs(energy - h*h/(2*A*A)) < 1e-6,
      f"RK4 under |F| = h^2/r^3: r phi stays {rphi.mean():.7f} (spread {np.ptp(rphi):.1e}) while phi runs {phis[0]:.2f} -> {phis[-1]:.2f}; "
      f"energy {energy0:.6f} at the start and {energy:.6f} at r = {rs[-1]:.3f}, = h^2/(2a^2) = {h*h/(2*A*A):.6f} (our derivation)")

# 4. sector area
pairs = [(0.5, 1.0), (1.0, 3.0), (2.0, 9.0), (0.4, 7.5)]
ratios = []
for p1, p2 in pairs:
    n = 200000; mid = p1 + (np.arange(n) + 0.5)*(p2 - p1)/n
    area = 0.5*np.sum((A/mid)**2)*(p2 - p1)/n
    ratios.append(area/(A/p1 - A/p2))
check(4, "sector area", np.ptp(ratios) < 1e-8 and abs(np.mean(ratios) - A/2) < 1e-8,
      f"area / (r1 - r2) = {np.mean(ratios):.9f} on {len(pairs)} sectors, spread {np.ptp(ratios):.1e}")

# 5. rolling: the pole traces a tractrix
ph5 = np.linspace(0.05, 40, 400000)
r = A/ph5; dr = -A/ph5**2
ds = np.sqrt(r*r + dr*dr); s = np.concatenate([[0], np.cumsum(0.5*(ds[1:] + ds[:-1])*np.diff(ph5))])
Pp = np.c_[r*np.cos(ph5), r*np.sin(ph5)]
Tg = np.c_[dr*np.cos(ph5) - r*np.sin(ph5), dr*np.sin(ph5) + r*np.cos(ph5)]; Tg /= np.linalg.norm(Tg, axis=1)[:, None]
height = np.abs(Pp[:, 0]*Tg[:, 1] - Pp[:, 1]*Tg[:, 0])     # distance from the pole to the tangent line
along = -np.sum(Pp*Tg, axis=1)                              # pole's offset along the tangent from the contact point
X, Y = s + along, height
dX, dY = np.gradient(X, ph5), np.gradient(Y, ph5)
seg_len = Y*np.sqrt(dX**2 + dY**2)/np.abs(dY)               # tangent from the path point down to the line
sel = slice(2000, -2000)
check(5, "Maxwell's tractrix", np.ptp(seg_len[sel])/A < 1e-4 and abs(np.mean(seg_len[sel]) - A) < 1e-4,
      f"tangent segment from the pole's path to the line: {np.mean(seg_len[sel]):.6f} (a = {A}), spread {np.ptp(seg_len[sel]):.1e} "
      f"over {len(ph5[sel])} samples; pole height runs {Y[sel].min():.4f} .. {Y[sel].max():.4f}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.2), facecolor="#101318", gridspec_kw={"width_ratios": [1.2, 1.0, 1.0]})
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
pp = np.linspace(0.08, 60, 20000); S = spiral(pp)
axs[0].plot(S[:, 0], S[:, 1], color="#f5a623", lw=1.6); axs[0].plot(-S[:, 0], S[:, 1], color="#c792ea", lw=1, alpha=0.6)
axs[0].axhline(A, color="#ef5350", ls="--", lw=1); axs[0].set_xlim(-1.6, 4.5); axs[0].set_ylim(-1.0, 1.4); axs[0].set_aspect("equal")
axs[0].set_title("r = a/phi and its mirror branch, asymptote y = a", color="#e6e6e6")
for p0 in np.linspace(0.35, 3.0, 8):
    r0 = A/p0; w = np.linspace(0, p0, 100)
    axs[1].plot(r0*np.cos(w), r0*np.sin(w), color="#4ecdc4", lw=2)
    axs[1].plot(r0*math.cos(p0), r0*math.sin(p0), "o", color="#ef5350", ms=4)
pp1 = np.linspace(0.3, 3.2, 500); S1 = spiral(pp1); axs[1].plot(S1[:, 0], S1[:, 1], color="#f5a623", lw=1.4)
axs[1].axhline(0, color="#3a3f47"); axs[1].set_aspect("equal"); axs[1].set_title("lanes of length a end on the axis", color="#e6e6e6")
axs[2].plot(X[::50], Y[::50], color="#f5a623", lw=1.8); axs[2].axhline(0, color="#9aa0a6", lw=1)
for j in (20000, 60000, 150000):
    sl = (dY[j]/dX[j]); x0 = X[j] - Y[j]/sl
    axs[2].plot([X[j], x0], [Y[j], 0], color="#4ecdc4", lw=1.2); axs[2].plot(X[j], Y[j], "o", color="#ef5350", ms=4)
axs[2].set_aspect("equal"); axs[2].set_xlim(X[sel].min() - 0.3, X[sel].min() + 3.6); axs[2].set_ylim(-0.15, 1.15)
axs[2].set_title("pole of the rolling spiral: tractrix, tangent length a", color="#e6e6e6")
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(6, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
