"""Fermat's (parabolic) spiral r = a sqrt(phi), its inverse the lituus
r = 1/(a sqrt(phi)), and Vogel's sunflower on it.

Checks (statements from the Wikipedia pages on Fermat's spiral and the
lituus, measured):
 1. the two branches r = +-a sqrt(phi) meet smoothly at the origin with
    no double points; turn spacing along a ray times r tends to pi a^2
    (spacing ~ 1/r), against constant (Archimedean) and ~ r (logarithmic)
 2. the origin is an inflection point with the x axis as tangent
    (curvature -> 0), and the polar slope angle falls monotonically
 3. areas: every stripe between neighbouring turns has area 2 pi^2 a^2,
    and the region inside the first turn (closed by its end radius) has
    pi^2 a^2, half the circle of radius a sqrt(2 pi) (shoelace on the
    traced curves)
 4. inversion at the unit circle gives the lituus (r^2 phi = 1/a^2), the
    two meet on the unit circle at phi = 1/a^2, and the x axis is the
    lituus's asymptote
 5. Vogel's model: seeds at r = c sqrt(n), angle n times the golden angle
    137.508 deg have the most even nearest-neighbour spacing of the angles
    tried, and the index steps between neighbours are Fibonacci numbers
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="fermat_spiral.png")
args = ap.parse_args(); t0 = time.time()
a = 0.7
def branch(phi, s=1): r = s*a*np.sqrt(phi); return np.c_[r*np.cos(phi), r*np.sin(phi)]

def self_crossings(P):
    """count proper crossings between non-adjacent segments (sweep in x)"""
    A, B = P[:-1], P[1:]; n = len(A); cnt = 0
    lo = np.minimum(A[:, 0], B[:, 0]); hi = np.maximum(A[:, 0], B[:, 0]); order = np.argsort(lo)
    def orient(p, q, r): return (q[..., 0]-p[..., 0])*(r[..., 1]-p[..., 1]) - (q[..., 1]-p[..., 1])*(r[..., 0]-p[..., 0])
    for ii, i in enumerate(order):
        j = order[ii+1:]; j = j[lo[j] <= hi[i]]; j = j[np.abs(j - i) > 1]
        if len(j) == 0: continue
        o1 = orient(A[i], B[i], A[j]); o2 = orient(A[i], B[i], B[j])
        o3 = orient(A[j], B[j], A[i][None]); o4 = orient(A[j], B[j], B[i][None])
        cnt += int(np.sum((o1*o2 < 0) & (o3*o4 < 0)))
    return cnt

# 1. branches and spacing
phi = np.linspace(0, 6*math.pi, 6000)
full = np.r_[branch(phi[::-1], -1), branch(phi[1:], 1)]
cross = self_crossings(full)
tdir_pos = branch(np.array([1e-8]))[0]; tdir_neg = branch(np.array([1e-8]), -1)[0]
smooth = abs(math.atan2(tdir_pos[1], tdir_pos[0])) < 1e-3 and abs(abs(math.atan2(tdir_neg[1], tdir_neg[0])) - math.pi) < 1e-3
p0 = np.array([1.0, 10.0, 1000.0, 1e5])
spacing = a*np.sqrt(p0 + 2*math.pi) - a*np.sqrt(p0); prod = spacing*a*np.sqrt(p0)
arch = (p0 + 2*math.pi) - p0; logs = np.exp(0.1*(p0[:2] + 2*math.pi)) - np.exp(0.1*p0[:2])
check(1, "branches and spacing", cross == 0 and smooth and abs(prod[-1] - math.pi*a*a) < 1e-4*a*a,
      f"{len(full)}-point curve with both branches: {cross} self-crossings; both branches leave O along the x axis; "
      f"spacing x r = " + ", ".join(f"{v:.5f}" for v in prod) + f" -> pi a^2 = {math.pi*a*a:.5f}")

# 2. inflection at the origin, slope angle
ph = np.geomspace(1e-6, 1.0, 400)
x, y = (a*np.sqrt(ph))*np.cos(ph), (a*np.sqrt(ph))*np.sin(ph)
dx, dy = np.gradient(x, ph, edge_order=2), np.gradient(y, ph, edge_order=2)
ddx, ddy = np.gradient(dx, ph, edge_order=2), np.gradient(dy, ph, edge_order=2)
kap = (dx*ddy - dy*ddx)/(dx*dx + dy*dy)**1.5
rr = np.hypot(x, y)
fit = np.polyfit(np.log(rr[20:200]), np.log(np.abs(kap[20:200])), 1)
slope_ang = np.degrees(np.arctan(1/(2*np.linspace(0.01, 30, 3000))))      # tan = r'/r = 1/(2 phi)
# numeric slope angle from points
phn = np.linspace(0.01, 30, 3000); P = branch(phn); rn = a*np.sqrt(phn); drn = a/(2*np.sqrt(phn))
T = np.c_[drn*np.cos(phn) - rn*np.sin(phn), drn*np.sin(phn) + rn*np.cos(phn)]   # exact tangent
R = P/np.linalg.norm(P, axis=1)[:, None]
radial = np.abs(np.sum(T*R, axis=1)); tang = np.abs(R[:, 0]*T[:, 1] - R[:, 1]*T[:, 0])
alpha = np.degrees(np.arctan2(radial, tang))
check(2, "inflection", abs(kap[0]) < 1e-2 and fit[0] > 0.9 and np.all(np.diff(alpha) < 0) and np.max(np.abs(alpha - slope_ang)) < 1e-3,
      f"curvature {kap[0]:.1e} at r = {rr[0]:.1e}, falling like r^{fit[0]:.3f}; polar slope angle {alpha[0]:.2f} -> {alpha[-1]:.3f} deg, "
      f"monotone, matching atan(1/(2 phi)) to {np.max(np.abs(alpha - slope_ang)):.1e}")

# 3. areas
def shoelace(Z): return 0.5*abs(np.sum(Z[:, 0]*np.roll(Z[:, 1], -1) - np.roll(Z[:, 0], -1)*Z[:, 1]))
stripes = []
for f0 in (2*math.pi, 3.7, 9.0, 20.0):
    inner = branch(np.linspace(f0, f0 + 2*math.pi, 40001)); outer = branch(np.linspace(f0 + 2*math.pi, f0 + 4*math.pi, 40001))
    # region between turn k and turn k+1: (area inside outer loop) - (area inside inner loop), each closed by its radial segment
    stripes.append(shoelace(outer) - shoelace(inner))
black = shoelace(branch(np.linspace(0, 2*math.pi, 40001)))   # first turn closed by its end radius
check(3, "areas", max(abs(s - 2*math.pi**2*a*a) for s in stripes) < 1e-6 and abs(black - math.pi**2*a*a) < 1e-6,
      "stripes " + ", ".join(f"{s:.6f}" for s in stripes) + f" vs 2 pi^2 a^2 = {2*math.pi**2*a*a:.6f}; "
      f"inside the first turn {black:.6f} vs pi^2 a^2 = {math.pi**2*a*a:.6f}")

# 4. inversion: the lituus
phl = np.linspace(1e-6, 30, 20000); F = branch(phl)
L = F/np.sum(F*F, axis=1)[:, None]
rl = np.hypot(*L.T); thl = np.unwrap(np.arctan2(L[:, 1], L[:, 0]))
const = rl*rl*thl
meet = 1/a**2; Pm = branch(np.array([meet]))[0]
Fs = branch(np.geomspace(1e-12, 1e-6, 50)); small = Fs/np.sum(Fs*Fs, axis=1)[:, None]
check(4, "lituus by inversion", np.ptp(const)*a*a < 1e-9 and abs(np.linalg.norm(Pm) - 1) < 1e-12 and np.max(np.abs(small[:, 1])) < 2e-3 and small[0, 0] > 1e5,
      f"inverse points r^2 phi = {const.mean():.9f} (1/a^2 = {1/a**2:.9f}, spread {np.ptp(const):.1e}); at phi = 1/a^2 = {meet:.4f} "
      f"the spiral point has |r| = {np.linalg.norm(Pm):.12f}; lituus for phi <= 1e-6: x up to {small[0,0]:.1e}, |y| <= {np.max(np.abs(small[:,1])):.1e}")

# 5. Vogel
GOLD = 180*(3 - math.sqrt(5))
def seeds(angle_deg, n=1500, c=1.0):
    k = np.arange(1, n + 1); th = np.radians(angle_deg)*k
    return np.c_[c*np.sqrt(k)*np.cos(th), c*np.sqrt(k)*np.sin(th)]
def nn_stats(S):
    D = np.hypot(S[:, None, 0] - S[None, :, 0], S[:, None, 1] - S[None, :, 1]); np.fill_diagonal(D, np.inf)
    j = np.argmin(D, axis=1); d = D[np.arange(len(S)), j]
    inner = np.arange(len(S)) < int(0.9*len(S))      # leave out the rim
    return float(np.std(d[inner])/np.mean(d[inner])), np.abs(j - np.arange(len(S)))[inner]
cvs = {ang: nn_stats(seeds(ang))[0] for ang in (GOLD, 137.0, 137.3, 137.7, 138.0, 140.0)}
_, steps = nn_stats(seeds(GOLD))
vals, counts = np.unique(steps, return_counts=True); top = vals[np.argsort(counts)[::-1][:3]]
fib = {1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377}
check(5, "Vogel", min(cvs, key=cvs.get) == GOLD and set(top.tolist()) <= fib,
      "nearest-neighbour spacing CV " + ", ".join(f"{k:.3f} deg: {v:.3f}" for k, v in cvs.items()) +
      f"; most common index steps to the nearest seed {sorted(top.tolist())}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.set_aspect("equal"); ax.tick_params(colors="#9aa0a6")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
ph6 = np.linspace(0, 6*math.pi, 4000)
pos, neg = branch(ph6), branch(ph6, -1)
for k in range(3):
    seg = slice(k*len(ph6)//3, (k + 1)*len(ph6)//3 + 1)
    ring = np.r_[pos[seg], neg[seg][::-1]]
    axs[0].fill(ring[:, 0], ring[:, 1], color=["#4ecdc4", "#f5a623", "#c792ea"][k], alpha=0.25)
axs[0].plot(pos[:, 0], pos[:, 1], color="#f5a623", lw=1.5); axs[0].plot(neg[:, 0], neg[:, 1], color="#c792ea", lw=1.5)
axs[0].set_title("r = +-a sqrt(phi): two branches", color="#e6e6e6")
w = np.linspace(0, 2*math.pi, 300); axs[1].plot(np.cos(w), np.sin(w), color="#3a3f47", ls="--")
Fp = branch(np.linspace(0, 8, 2000)); axs[1].plot(Fp[:, 0], Fp[:, 1], color="#f5a623", lw=1.5, label="Fermat")
Lp = L[(rl < 3)]; axs[1].plot(Lp[:, 0], Lp[:, 1], color="#4ecdc4", lw=1.5, label="lituus (inverse)")
axs[1].plot(*Pm, "o", color="#ef5350", ms=5); axs[1].set_xlim(-2.5, 3); axs[1].set_ylim(-2.2, 2.2)
axs[1].legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", loc="lower left")
axs[1].set_title("inversion at the unit circle", color="#e6e6e6")
S = seeds(GOLD, 900); sz = np.linspace(6, 26, len(S))
axs[2].scatter(S[:, 0], S[:, 1], s=sz, c=np.arange(len(S)), cmap="viridis")
axs[2].set_title(f"Vogel: r = sqrt(n), n x {GOLD:.3f} deg", color="#e6e6e6")
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(6, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
