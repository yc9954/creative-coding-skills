"""Cartesian ovals: d(P, S) + m d(Q, S) = a, with Descartes' lens.

Checks:
 1. one quartic: points of all four sign equations d1 +- m d2 = +-a lie on a
    single quartic in x, y (15-monomial null space of size 1, fitted from
    the points); m = 1 gives an ellipse (conic fit), P = Q a circle
 2. the two ovals: disjoint and nested, at least one focus inside both,
    for a = 3 (both foci inside) and a = 1.3 (P outside the inner oval)
 3. Chasles' third focus: a point R on the axis that, paired with P or
    with Q, defines the same oval (found by search; it matches
    R = (a^2 - m^2 c^2) / (c (1 - m^2)), a closed form we fitted, on two
    parameter sets); the limacon as a Cartesian oval with one focus at its
    pole and the other at (a^2 - b^2)/(2a) (our derivation, measured)
 4. Descartes' lens: with m equal to the index ratio, every ray from P
    that reaches the oval and is refracted by Snell's law there meets Q (aplanatic), while a
    sphere with the same vertex curvature spreads the axis crossings
    (spherical aberration)
 5. render
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path

NCHECK = 5
fails = 0
def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {name}: {'ok' if ok else 'FAIL'} ({msg})")
    if not ok: fails += 1

def ovals(m, a, c, n=2000):
    """Rays from P = (0, 0); Q = (c, 0). Returns the points of d1 + m d2 = a
    ('sum') and of |d1 - m d2| = a ('diff'), m != 1."""
    Q = np.array([c, 0.0]); out = {"sum": [], "diff": []}
    for th in np.linspace(0, 2*math.pi, n, endpoint=False):
        u = np.array([math.cos(th), math.sin(th)]); q = u @ Q
        for s in (1, -1):                     # (a - s t)^2 = m^2 d2^2
            A = m*m - 1; B = 2*s*a - 2*m*m*q; C = m*m*c*c - a*a
            disc = B*B - 4*A*C
            if disc < 0: continue
            for t in ((-B + math.sqrt(disc))/(2*A), (-B - math.sqrt(disc))/(2*A)):
                if t < 0: continue
                S = t*u; d2 = np.linalg.norm(S - Q)
                if abs(t + m*d2 - a) < 1e-9: out["sum"].append(S)
                elif abs(abs(t - m*d2) - a) < 1e-9: out["diff"].append(S)
    return {k: np.array(v) for k, v in out.items()}

def mono(Z, deg):
    x, y = Z[:, 0], Z[:, 1]
    return np.array([x**i * y**j for i in range(deg + 1) for j in range(deg + 1 - i)]).T

def nullspace(Z, deg):
    M = mono(Z / np.max(np.abs(Z)), deg)
    s = np.linalg.svd(M / np.linalg.norm(M, axis=0), compute_uv=False)
    return s

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="cartesian_oval.png")
args = ap.parse_args(); t0 = time.time()

# 1. one quartic
m, a, c = 1.5, 3.0, 1.0
O = ovals(m, a, c)
allpts = np.r_[O["sum"], O["diff"]]
s4 = nullspace(allpts, 4)
s3 = nullspace(allpts, 3)
# ellipse case m = 1 (built directly: d1 + d2 = a), and the circle P = Q
th = np.linspace(0, 2*math.pi, 800, endpoint=False); ae = 3.0
E = np.c_[c/2 + ae/2*np.cos(th), math.sqrt(ae**2 - c**2)/2*np.sin(th)]
ell_sum = np.max(np.abs(np.hypot(E[:, 0], E[:, 1]) + np.hypot(E[:, 0] - c, E[:, 1]) - ae))
s2 = nullspace(E, 2)
Oc = ovals(1.5, 2.5, 0.0)["sum"]; rad = np.hypot(Oc[:, 0], Oc[:, 1])
check(1, "one quartic", s4[-1] < 1e-10 and s4[-2] > 1e-6 and s3[-1] > 1e-4 and ell_sum < 1e-12 and s2[-1] < 1e-12 and np.ptp(rad) < 1e-12,
      f"{len(allpts)} points from both ovals: smallest singular values of the quartic system {s4[-1]:.1e}, {s4[-2]:.1e} "
      f"(null space 1), cubic none ({s3[-1]:.1e}); m = 1: d1 + d2 = a to {ell_sum:.1e}, conic fit {s2[-1]:.1e}; "
      f"P = Q: radius {rad.mean():.6f} = a/(1+m) spread {np.ptp(rad):.1e}")

# 2. the two ovals
def inside(poly, pt):
    ang = np.arctan2(poly[:, 1] - np.mean(poly[:, 1]), poly[:, 0] - np.mean(poly[:, 0]))
    return Path(poly[np.argsort(ang)]).contains_point(pt)
rows = []; ok2 = True
for aa in (3.0, 1.3):
    Oa = ovals(m, aa, c); inner, outer = Oa["sum"], Oa["diff"]
    dmin = np.min(np.hypot(*(inner[:, None, :] - outer[None, ::4, :]).transpose(2, 0, 1)))
    nested = all(inside(outer, p) for p in inner[::50])
    flags = [(inside(inner, f), inside(outer, f)) for f in ((0, 0), (c, 0))]
    both = any(x and y for x, y in flags)
    ok2 = ok2 and dmin > 0.05 and nested and both
    rows.append(f"a = {aa}: gap {dmin:.3f}, nested {nested}, P in (inner, outer) {flags[0]}, Q {flags[1]}")
check(2, "two ovals", ok2, "; ".join(rows))

# 3. third focus, limacon
def affine_res(W, R, X):
    dR = np.hypot(W[:, 0] - R, W[:, 1]); dX = np.hypot(W[:, 0] - X, W[:, 1])
    A = np.c_[np.ones(len(W)), dX]; s = np.linalg.lstsq(A, dR, rcond=None)[0]
    return np.max(np.abs(A @ s - dR)), s
found = []
for (mm, aa) in ((1.5, 3.0), (2.0, 3.0)):
    W = ovals(mm, aa, c)["sum"]
    g = np.linspace(-20, 20, 4001)
    e = np.array([affine_res(W, R, 0.0)[0] if min(abs(R), abs(R - c)) > 0.05 else 1e9 for R in g])
    R = g[np.argmin(e)]
    lo, hi = R - 0.01, R + 0.01
    for _ in range(80):
        m1, m2 = lo + (hi - lo)/3, hi - (hi - lo)/3
        if affine_res(W, m1, 0.0)[0] < affine_res(W, m2, 0.0)[0]: hi = m2
        else: lo = m1
    R = (lo + hi)/2
    eP, sP = affine_res(W, R, 0.0); eQ, sQ = affine_res(W, R, c)
    found.append((mm, aa, R, (aa*aa - mm*mm*c*c)/(c*(1 - mm*mm)), eP, eQ))
ok3 = all(abs(R - pr) < 1e-6 and eP < 1e-9 and eQ < 1e-9 for _, _, R, pr, eP, eQ in found)
tl = np.linspace(0, 2*math.pi, 1200, endpoint=False); limerr = []
for al, bl in ((1.0, 0.6), (1.0, 1.5)):
    r = bl + al*np.cos(tl); S = np.c_[r*np.cos(tl), r*np.sin(tl)]
    q = (al*al - bl*bl)/(2*al); dQ = np.hypot(S[:, 0] - q, S[:, 1])
    lin = dQ - (bl/al)*r                       # signed r: constant +-q
    limerr.append(np.max(np.abs(np.abs(lin) - abs(q))))
ok3 = ok3 and max(limerr) < 1e-12
check(3, "third focus and limacon", ok3,
      "; ".join(f"m = {mm}, a = {aa}: R = {R:.6f} (closed form {pr:.6f}), oval fit with (P, R) {eP:.1e}, (Q, R) {eQ:.1e}"
                for mm, aa, R, pr, eP, eQ in found) +
      f"; limacons b/a = 0.6 and 1.5: d(Q, S) - (b/a) r = +-q to {max(limerr):.1e}")

# 4. Descartes' lens
n = 1.5; aL = 1.3                        # P outside the oval in index 1, Q inside in index n
def f(S): return np.linalg.norm(S) + n*np.linalg.norm(S - np.array([c, 0.0]))
def hit(P, u, surf):
    lo, hi = 0.0, 0.0
    tt = np.linspace(0, 6, 6001); vals = np.array([surf(P + t*u) for t in tt])
    k = np.where(np.diff(np.sign(vals)) != 0)[0]
    if len(k) == 0: return None
    lo, hi = tt[k[0]], tt[k[0] + 1]
    for _ in range(80):
        mid = (lo + hi)/2
        if np.sign(surf(P + mid*u)) == np.sign(surf(P + lo*u)): lo = mid
        else: hi = mid
    return P + (lo + hi)/2*u
def refract(u, nrm, n1, n2):
    if nrm @ u > 0: nrm = -nrm
    ci = -nrm @ u; eta = n1/n2; k = 1 - eta*eta*(1 - ci*ci)
    return eta*u + (eta*ci - math.sqrt(k))*nrm
P0 = np.zeros(2); Qp = np.array([c, 0.0])
vert = hit(P0, np.array([1.0, 0.0]), lambda S: f(S) - aL)
# vertex curvature of the oval from three nearby points
ys = np.array([-1e-3, 0, 1e-3]); pts = []
for yy in ys:
    lo, hi = 0.0, c
    for _ in range(80):
        mid = (lo + hi)/2
        if f(np.array([mid, yy])) > aL: lo = mid
        else: hi = mid
    pts.append((lo + hi)/2)
k0 = (pts[0] - 2*pts[1] + pts[2])/(1e-3)**2; rc = 1/abs(k0)
Csph = vert + np.array([rc, 0.0])
miss, cross_o, cross_s, snell = [], [], [], []
Wl0 = ovals(n, aL, c)["sum"]; half = 0.9*np.max(np.abs(np.arctan2(Wl0[:, 1], Wl0[:, 0])))
rays = np.linspace(-half, half, 41)   # rays that reach the oval
for ang in rays:
    u = np.array([math.cos(ang), math.sin(ang)])
    S = hit(P0, u, lambda X: f(X) - aL)
    g1 = S/np.linalg.norm(S); g2 = (S - Qp)/np.linalg.norm(S - Qp); nrm = (g1 + n*g2); nrm /= np.linalg.norm(nrm)
    d = refract(u, nrm, 1.0, n)
    w = Qp - S; miss.append(abs(d[0]*w[1] - d[1]*w[0]))
    s1 = abs(u[0]*nrm[1] - u[1]*nrm[0]); s2 = abs(d[0]*nrm[1] - d[1]*nrm[0]); snell.append(abs(s1 - n*s2))
    if abs(d[1]) > 1e-12: cross_o.append(S[0] - S[1]*d[0]/d[1])
    Ss = hit(P0, u, lambda X: np.linalg.norm(X - Csph) - rc)
    if Ss is not None and abs(ang) > 1e-9:
        ns = (Ss - Csph)/rc; ds = refract(u, ns, 1.0, n); cross_s.append(Ss[0] - Ss[1]*ds[0]/ds[1])
spread_o = np.ptp(np.array(cross_o)); spread_s = np.ptp(np.array(cross_s))
check(4, "Descartes' lens", max(miss) < 1e-9 and max(snell) < 1e-12 and spread_o < 1e-8 and spread_s > 1e-3,
      f"{len(rays)} rays from P within +-{math.degrees(half):.1f} deg (90% of the oval's angular width): refracted rays miss Q by <= {max(miss):.1e}, Snell residual {max(snell):.1e}, "
      f"axis crossings spread {spread_o:.1e}; sphere with the vertex radius {rc:.4f}: crossings spread {spread_s:.4f}")

# 5. render
fig, axs = plt.subplots(1, 3, figsize=(17, 5.6), facecolor="#101318")
plt.rcParams.update({"text.color": "#e6e6e6"})
for ax in axs:
    ax.set_facecolor("#101318"); ax.set_aspect("equal"); ax.tick_params(colors="#9aa0a6")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
def sort_loop(Z, ctr=None):   # order by angle around a point inside the oval
    ctr = Z.mean(axis=0) if ctr is None else np.asarray(ctr)
    ang = np.arctan2(Z[:, 1] - ctr[1], Z[:, 0] - ctr[0]); Z = Z[np.argsort(ang)]; return np.r_[Z, Z[:1]]
for aa, col in ((2.0, "#4ecdc4"), (3.0, "#f5a623"), (4.0, "#c792ea")):
    Oa = ovals(m, aa, c)
    for key, ls in (("sum", "-"), ("diff", "--")):
        Z = sort_loop(Oa[key], (0, 0)); axs[0].plot(Z[:, 0], Z[:, 1], ls, color=col, lw=1.8, label=f"a = {aa}" if key == "sum" else None)
axs[0].plot([0, c], [0, 0], "o", color="#ef5350", ms=5); axs[0].legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6")
axs[0].set_title("m = 1.5: inner and outer ovals", color="#e6e6e6")
W = ovals(1.5, 3.0, c)["sum"]; Z = sort_loop(W)
axs[1].plot(Z[:, 0], Z[:, 1], color="#f5a623", lw=2)
R3 = found[0][2]
for F, nm in ((0, "P"), (c, "Q"), (R3, "R")):
    axs[1].plot(F, 0, "o", color="#ef5350", ms=5); axs[1].annotate(nm, (F, 0.12), color="#e6e6e6", ha="center")
axs[1].axhline(0, color="#3a3f47", lw=0.8); axs[1].set_title(f"Chasles' third focus R = {R3:.2f}", color="#e6e6e6")
Wl = ovals(n, aL, c)["sum"]; Z = sort_loop(Wl)
axs[2].fill(Z[:, 0], Z[:, 1], color="#4ecdc4", alpha=0.18); axs[2].plot(Z[:, 0], Z[:, 1], color="#4ecdc4", lw=2)
for ang in rays[::3]:
    u = np.array([math.cos(ang), math.sin(ang)]); S = hit(P0, u, lambda X: f(X) - aL)
    axs[2].plot([0, S[0], c], [0, S[1], 0], color="#f5a623", lw=0.8)
axs[2].plot([0, c], [0, 0], "o", color="#ef5350", ms=5)
axs[2].set_title("index 1.5: every ray from P meets Q", color="#e6e6e6")
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt = time.time() - t0
check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
