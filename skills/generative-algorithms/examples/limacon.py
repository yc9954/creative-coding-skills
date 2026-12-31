"""Limacon of Pascal, r = b + a cos(theta), from every construction on the
Wikipedia page, each checked by fitting the traced points.

Checks:
 1. roulettes: a circle rolling outside an equal circle, and a circle
    rolling around a fixed circle of half its radius, both trace a limacon
    (fitted pole, a and b; our derivation: b = 2R, a = 2d for equal circles)
 2. shapes by b/a (thresholds are general knowledge, measured here): the
    curve passes through its pole twice (inner loop) for b < a, has a cusp
    at b = a, two inflection points for a < b < 2a and none for b >= 2a;
    the limacon trisectrix b = a/2 is the rose r = cos(theta/3)
 3. areas and length (general knowledge, measured): the half r^2 integral
    gives pi (b^2 + a^2/2) with the inner loop counted twice, inner and
    outer loops measured separately, and the perimeter equals
    4 (a + b) E(k), k^2 = 4ab/(a+b)^2, with E from the AGM
 4. pedal of a circle, conchoid of a circle from a point on it, inverses
    of conics from a focus (ellipse: no loop, parabola: cardioid,
    hyperbola: inner loop; measured b/a = 1/e), and the envelope of circles through a fixed
    point with centres on a circle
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

def fit_limacon(P):
    """Fit r = b + a cos(theta) about a pole (x0, y0) on the x axis of symmetry.
    Uses the implicit form (rho^2 - a X)^2 = b^2 rho^2, relative residual."""
    best = None
    def resid(v):
        x0, a, b = v; X = P[:, 0] - x0; Y = P[:, 1]; rho2 = X*X + Y*Y
        return ((rho2 - a*X)**2 - b*b*rho2) / (1 + rho2**2)
    for x0 in np.linspace(P[:, 0].min(), P[:, 0].max(), 25):
        for a0 in (0.5, 1.5, 3.0):
            v = np.array([x0, a0, 1.0])
            for _ in range(60):
                r = resid(v); J = np.array([(resid(v + np.eye(3)[j]*1e-7) - r)/1e-7 for j in range(3)]).T
                v = v + np.linalg.lstsq(J, -r, rcond=None)[0]
            e = np.max(np.abs(resid(v)))
            if np.isfinite(e) and (best is None or e < best[0]): best = (e, v)
    e, (x0, a, b) = best
    return e, x0, abs(a), abs(b)

def limacon(a, b, n=4000):
    t = np.linspace(0, 2*math.pi, n); r = b + a*np.cos(t)
    return np.c_[r*np.cos(t), r*np.sin(t)], t, r

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="limacon.png")
args = ap.parse_args(); t0 = time.time()
t = np.linspace(0, 2*math.pi, 1500)

# 1. roulettes
R, d = 1.0, 0.7
# rolling outside an equal circle: centre at 2R, rolls through angle 2t
P1 = np.c_[2*R*np.cos(t) - d*np.cos(2*t), 2*R*np.sin(t) - d*np.sin(2*t)]
e1, x01, a1, b1 = fit_limacon(P1)
# a circle of radius 2R rolling round a fixed circle of radius R that sits
# inside it: centre at distance R, no slip gives the body rotation t (1 - R/2R)
Rr = 2*R
t2 = np.linspace(0, 4*math.pi, 3000)          # two turns of the centre close the curve
c2 = (Rr - R)*np.c_[np.cos(t2), np.sin(t2)]
psi = t2*(1 - R/Rr)
P2 = c2 + d*np.c_[np.cos(psi), np.sin(psi)]
e2, x02, a2, b2 = fit_limacon(P2)
check(1, "roulettes", e1 < 1e-9 and e2 < 1e-9 and abs(a2 - 2*R) < 1e-6 and abs(b2 - d) < 1e-6 and abs(b1 - 2*R) < 1e-6 and abs(a1 - 2*d) < 1e-6,
      f"equal circles: fit residual {e1:.1e}, b = {b1:.6f}, a = {a1:.6f} (2R = {2*R}, 2d = {2*d}); "
      f"circle round a fixed circle of half its radius: residual {e2:.1e}, a = {a2:.4f} = 2R, b = {b2:.4f} = d, roles swapped")

# 2. shapes
def classify(a, b, n=20000):
    th = np.linspace(0, 2*math.pi, n, endpoint=False)
    r = b + a*np.cos(th); dr = -a*np.sin(th); ddr = -a*np.cos(th)
    kap_num = r*r + 2*dr*dr - r*ddr          # sign of curvature
    zeros = int(np.sum(np.sign(r[1:]) != np.sign(r[:-1])) + (np.sign(r[0]) != np.sign(r[-1])))
    infl = int(np.sum(np.sign(kap_num[1:]) * np.sign(kap_num[:-1]) < 0) + (np.sign(kap_num[0]) * np.sign(kap_num[-1]) < 0))
    return zeros, infl, float(np.min(np.hypot(r, dr)))
cls = {ba: classify(1.0, ba) for ba in (0.5, 0.9, 1.0, 1.2, 1.5, 1.99, 2.0, 2.5)}
inner = all(cls[ba][0] == 2 for ba in (0.5, 0.9)) and all(cls[ba][0] == 0 for ba in (1.2, 1.5, 2.0, 2.5))
cusp = cls[1.0][2] < 1e-6 and min(cls[ba][2] for ba in (0.9, 1.2)) > 0.05
dimple = all(cls[ba][1] == 2 for ba in (1.2, 1.5, 1.99)) and all(cls[ba][1] == 0 for ba in (2.0, 2.5))
# trisectrix b = a/2 against the rose r = cos(theta/3), over 0 .. 3 pi
s = np.linspace(0, 3*math.pi, 3000); rr = np.cos(s/3)
Q = np.c_[rr*np.cos(s), rr*np.sin(s)]
eq, x0q, aq, bq = fit_limacon(Q)
check(2, "shapes", inner and cusp and dimple and eq < 1e-9 and abs(bq/aq - 0.5) < 1e-9,
      "pole crossings " + ", ".join(f"{ba}:{cls[ba][0]}" for ba in (0.5, 0.9, 1.2)) +
      f"; speed at the cusp b = a {cls[1.0][2]:.1e}; inflections " + ", ".join(f"{ba}:{cls[ba][1]}" for ba in (1.2, 1.99, 2.0, 2.5)) +
      f"; rose r = cos(theta/3) is a limacon with b/a = {bq/aq:.9f} (residual {eq:.1e}, pole at x = {x0q:.6f})")

# 3. areas and length
def agm_E(k):
    if k >= 1 - 1e-15: return 1.0
    a0, b0, csum, pw = 1.0, math.sqrt(1 - k*k), k*k/2, 0.5
    while abs(a0 - b0) > 1e-16:
        a1, b1 = (a0 + b0)/2, math.sqrt(a0*b0); c1 = (a0 - b0)/2
        pw *= 2; csum += pw*c1*c1; a0, b0 = a1, b1
    return math.pi/(2*a0)*(1 - csum)
N = 400000
th = (np.arange(N) + 0.5)*2*math.pi/N
a, b = 1.0, 0.6
r = b + a*np.cos(th)
tot = 0.5*np.sum(r*r)*2*math.pi/N
innr = 0.5*np.sum((r*r)[r < 0])*2*math.pi/N
outr = tot - innr
# shoelace of the outer loop and of the inner loop, from the points themselves
xy = np.c_[r*np.cos(th), r*np.sin(th)]
def shoelace(Z): return 0.5*abs(np.sum(Z[:, 0]*np.roll(Z[:, 1], -1) - np.roll(Z[:, 0], -1)*Z[:, 1]))
sl_in, sl_out = shoelace(xy[r < 0]), shoelace(xy[r >= 0])
lens = []
for (a_, b_) in ((1.0, 0.6), (1.0, 1.0), (1.0, 1.5), (1.0, 3.0)):
    tt = np.linspace(0, 2*math.pi, 400001); rr_ = b_ + a_*np.cos(tt)
    Z = np.c_[rr_*np.cos(tt), rr_*np.sin(tt)]; Lp = np.sum(np.hypot(*np.diff(Z, axis=0).T))
    k = math.sqrt(4*a_*b_)/(a_ + b_); lens.append((b_, Lp, 4*(a_ + b_)*agm_E(k)))
lerr = max(abs(x - y)/y for _, x, y in lens)
check(3, "areas and length", abs(tot - math.pi*(b*b + a*a/2)) < 1e-9 and abs(sl_in - innr) < 1e-4 and abs(sl_out - outr) < 1e-4 and lerr < 1e-8,
      f"half r^2 integral {tot:.7f} vs pi(b^2 + a^2/2) {math.pi*(b*b + a*a/2):.7f}; inner loop {innr:.6f} (shoelace {sl_in:.6f}), "
      f"outer {outr:.6f} (shoelace {sl_out:.6f}), area between the loops {sl_out - sl_in:.6f}; "
      f"perimeter vs 4(a+b)E(k) to {lerr:.1e} (cardioid {lens[1][1]:.6f} = 8a)")

# 4. pedal, conchoid, inverse conics, envelope
phi = np.linspace(0, 2*math.pi, 1200, endpoint=False)
Cc, Rc = np.array([0.8, 0.3]), 1.1          # circle off the axis, then rotate to the axis for the fit
U = np.c_[np.cos(phi), np.sin(phi)]
T_pts = Cc + Rc*U; tang = np.c_[-U[:, 1], U[:, 0]]
feet = T_pts - np.sum(T_pts*tang, axis=1)[:, None]*tang       # foot of the perpendicular from O
ang0 = math.atan2(Cc[1], Cc[0]); Rot = np.array([[math.cos(ang0), math.sin(ang0)], [-math.sin(ang0), math.cos(ang0)]])
ep, x0p, ap_, bp = fit_limacon(feet @ Rot.T)
# conchoid of the circle centre (c, 0), radius c, from O on it: points at distance k either side of the
# second intersection of each line through O
cc, kk = 0.9, 0.6; th4 = np.linspace(-math.pi/2 + 1e-3, math.pi/2 - 1e-3, 1500)
D = np.c_[np.cos(th4), np.sin(th4)]
sec = (2*np.sum(D*np.array([cc, 0]), axis=1))[:, None]*D       # line-circle second intersection
Pc = np.r_[sec + kk*D, sec - kk*D]
ec, x0c, ac, bc = fit_limacon(Pc)
# inverses of conics with a focus at O
def inv(Z): return Z / np.sum(Z*Z, axis=1)[:, None]
s4 = np.linspace(-math.pi, math.pi, 2001)[:-1]
A_, B_ = 2.0, 1.2; cfoc = math.sqrt(A_**2 - B_**2)
ell = np.c_[cfoc + A_*np.cos(s4), B_*np.sin(s4)]                # ellipse with its left focus at O
u4 = np.linspace(-6, 6, 2001); f4 = 0.5
par = np.c_[u4**2/(4*f4) - f4, u4]                               # parabola y^2 = 4f(x + f), focus at O
Ah, Bh = 1.0, 1.3; ch = math.sqrt(Ah**2 + Bh**2); v4 = np.linspace(-2.5, 2.5, 1501)
hyp = np.r_[np.c_[-ch + Ah*np.cosh(v4), Bh*np.sinh(v4)], np.c_[-ch - Ah*np.cosh(v4), Bh*np.sinh(v4)]]
conic = {}
for nm, Z in (("ellipse", ell), ("parabola", par), ("hyperbola", hyp)):
    e_, x0_, a_, b_ = fit_limacon(inv(Z)); conic[nm] = (e_, x0_, b_/a_)
# envelope: second intersection of neighbouring circles through P with centres on a circle
rho, P = 1.0, np.array([0.6, 0.0]); s5 = np.linspace(0, 2*math.pi, 1500, endpoint=False); ds = 1e-6
c1 = rho*np.c_[np.cos(s5), np.sin(s5)]; c2_ = rho*np.c_[np.cos(s5 + ds), np.sin(s5 + ds)]
dirn = (c2_ - c1) / np.linalg.norm(c2_ - c1, axis=1)[:, None]
proj = c1 + np.sum((P - c1)*dirn, axis=1)[:, None]*dirn
env = 2*proj - P                                                  # P reflected in the line of centres
ee, x0e, ae, be = fit_limacon(env)
# centres on a line: the second intersection never moves
cl = np.c_[np.linspace(-3, 3, 50), np.full(50, -1.0)]; dl = np.array([1.0, 0.0])
env_line = 2*(cl + np.sum((P - cl)*dl, axis=1)[:, None]*dl) - P
spread = float(np.ptp(env_line, axis=0).max())
ok4 = (ep < 1e-9 and abs(bp - Rc) < 1e-6 and abs(ap_ - np.linalg.norm(Cc)) < 1e-6 and
       ec < 1e-9 and abs(ac - 2*cc) < 1e-6 and abs(bc - kk) < 1e-6 and
       all(conic[n][0] < 1e-9 for n in conic) and conic["ellipse"][2] > 1 and abs(conic["parabola"][2] - 1) < 1e-6
       and conic["hyperbola"][2] < 1 and abs(conic["ellipse"][2] - A_/cfoc) < 1e-6 and abs(conic["hyperbola"][2] - Ah/ch) < 1e-6 and ee < 1e-6 and abs(x0e - P[0]) < 1e-5 and spread < 1e-12)
check(4, "pedal, conchoid, inversion, envelope", ok4,
      f"pedal: b = {bp:.6f} = R, a = {ap_:.6f} = |OC|; conchoid: a = {ac:.6f} = 2c, b = {bc:.6f} = k; inverse conics b/a: "
      + ", ".join(f"{n} {conic[n][2]:.4f}" for n in conic) + f" = 1/e ({A_/cfoc:.4f}, 1, {Ah/ch:.4f})" +
      f" (all fits <= {max(conic[n][0] for n in conic):.1e}); envelope: residual {ee:.1e}, pole at P, b = {be:.4f}, a = {ae:.4f}; "
      f"centres on a line: second intersection moves {spread:.1e}")

# 5. render
plt.rcParams.update({"text.color": "#e6e6e6", "axes.labelcolor": "#e6e6e6", "xtick.color": "#9aa0a6", "ytick.color": "#9aa0a6"})
fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
cm = plt.cm.viridis
for i, ba in enumerate((0.5, 1.0, 1.5, 2.0, 2.8)):
    Z, _, _ = limacon(1.0, ba)
    axs[0].plot(Z[:, 0], Z[:, 1], color=cm(0.15 + 0.18*i), lw=2, label=f"b/a = {ba}")
axs[0].plot([0], [0], "o", color="#ef5350", ms=4); axs[0].legend(facecolor="#101318", edgecolor="#3a3f47", fontsize=9, loc="upper left")
axs[0].set_title("inner loop, cardioid, dimple, flat point, oval")
axs[1].plot(P1[:, 0], P1[:, 1], color="#f5a623", lw=2)
w = np.linspace(0, 2*math.pi, 200)
axs[1].plot(R*np.cos(w), R*np.sin(w), color="#9aa0a6", lw=1)
for tk in (0.9, 2.3, 4.0):
    ctr = 2*R*np.array([math.cos(tk), math.sin(tk)]); pt = P1[np.argmin(abs(t - tk))]
    axs[1].plot(ctr[0] + R*np.cos(w), ctr[1] + R*np.sin(w), color="#4ecdc4", lw=0.8, alpha=0.7)
    axs[1].plot([ctr[0], pt[0]], [ctr[1], pt[1]], color="#4ecdc4", lw=0.8); axs[1].plot(*pt, "o", color="#ef5350", ms=4)
axs[1].set_title("equal circle rolling outside: b = 2R, a = 2d")
for j in range(0, len(s5), 50):
    rr_ = np.linalg.norm(c1[j] - P)
    axs[2].plot(c1[j, 0] + rr_*np.cos(w), c1[j, 1] + rr_*np.sin(w), color="#4ecdc4", lw=0.5, alpha=0.45)
axs[2].plot(env[:, 0], env[:, 1], color="#f5a623", lw=2.2)
axs[2].plot(rho*np.cos(w), rho*np.sin(w), color="#9aa0a6", lw=1, ls="--"); axs[2].plot(*P, "o", color="#ef5350", ms=5)
axs[2].set_title("circles through P, centres on a circle: envelope")
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
