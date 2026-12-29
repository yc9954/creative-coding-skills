"""Spherical harmonics: build the real basis from scratch, check its properties numerically, and use it for lighting and shapes.

Source read: Wikipedia, Spherical harmonics (eigenfunctions of the Laplace-Beltrami operator on the sphere, separation
constant l(l+1); 2l+1 functions per degree; an associated Legendre function times e^(i m phi) with a normalisation
constant, orthonormal; Condon-Shortley phase (-1)^m in one place only; real (tesseral) harmonics, cosine type for
m > 0 and sine type for m < 0; nodal lines: |m| meridians and l - |m| circles of latitude, zonal m = 0, sectoral
|m| = l; Unsold's theorem from the addition theorem; graphics uses for indirect lighting and shape modelling; Laplace
1782, Legendre; named by Thomson and Tait in 1867).

The extract did not show the normalisation constant, the eigenvalue's sign or Unsold's sum, so the example uses the
standard forms (N = sqrt((2l+1)/(4 pi) (l-m)!/(l+m)!), eigenvalue -l(l+1), sum (2l+1)/(4 pi)) and checks every one
numerically instead of trusting them. Associated Legendre functions come from the usual three-term recurrence,
written here. The light probe and the shape coefficients are ours.
Run: python spherical_harmonics.py --out spherical_harmonics.png
"""
import argparse, sys, time
from math import factorial, pi, sqrt
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="spherical_harmonics.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

def assoc_legendre(l, m, x):
    """P_l^m(x) for m >= 0, Condon-Shortley phase included."""
    pmm = np.ones_like(x); s = np.sqrt(np.clip(1 - x * x, 0, None)); f = 1.0
    for _ in range(m): pmm = -pmm * f * s; f += 2
    if l == m: return pmm
    pm1 = x * (2 * m + 1) * pmm
    if l == m + 1: return pm1
    for ll in range(m + 2, l + 1):
        pll = ((2 * ll - 1) * x * pm1 - (ll + m - 1) * pmm) / (ll - m); pmm, pm1 = pm1, pll
    return pm1

def Y(l, m, theta, phi):
    """Real spherical harmonic: cos type for m > 0, sin type for m < 0; theta from +z, phi around z."""
    am = abs(m)
    N = sqrt((2 * l + 1) / (4 * pi) * factorial(l - am) / factorial(l + am))
    P = assoc_legendre(l, am, np.cos(theta))
    if m == 0: return N * P
    return sqrt(2) * N * P * (np.cos(am * phi) if m > 0 else np.sin(am * phi)) * (-1) ** am   # undo the phase for real forms

LMAX = 6
# quadrature: Gauss-Legendre in cos(theta), uniform in phi
nq = 48
xg, wg = np.polynomial.legendre.leggauss(nq)
ph = np.linspace(0, 2 * pi, 2 * nq, endpoint=False)
TH, PH = np.meshgrid(np.arccos(xg), ph, indexing="ij"); W = np.outer(wg, np.full(len(ph), 2 * pi / len(ph)))
basis = [(l, m) for l in range(LMAX + 1) for m in range(-l, l + 1)]
Ys = np.array([Y(l, m, TH, PH) for l, m in basis])

# 1. orthonormal, 2l+1 per degree
G = np.einsum("aij,bij,ij->ab", Ys, Ys, W)
counts = [sum(1 for l, m in basis if l == L) for L in range(LMAX + 1)]
check(1, "the real harmonics up to degree 6 are orthonormal on the sphere, with 2l+1 of them per degree",
      np.abs(G - np.eye(len(basis))).max() < 1e-12 and counts == [2 * L + 1 for L in range(LMAX + 1)],
      f"{len(basis)} functions, largest Gram error {np.abs(G - np.eye(len(basis))).max():.1e}, per degree {counts}")

# 2. Laplace-Beltrami eigenvalue by finite differences on a fine grid
h = 1e-4
th0 = np.linspace(0.3, 2.8, 9); ph0 = np.linspace(0.1, 6.0, 9); T2, P2 = np.meshgrid(th0, ph0)
worst = 0.0
for l, m in basis[1:]:
    f = lambda t, p: Y(l, m, t, p)
    d_t = (f(T2 + h, P2) - f(T2 - h, P2)) / (2 * h)
    d_tt = (f(T2 + h, P2) - 2 * f(T2, P2) + f(T2 - h, P2)) / h ** 2
    d_pp = (f(T2, P2 + h) - 2 * f(T2, P2) + f(T2, P2 - h)) / h ** 2
    lap = d_tt + np.cos(T2) / np.sin(T2) * d_t + d_pp / np.sin(T2) ** 2
    val = f(T2, P2); mask = np.abs(val) > 0.05
    worst = max(worst, float(np.abs(lap[mask] / val[mask] + l * (l + 1)).max() / (l * (l + 1))))
check(2, "each one is an eigenfunction of the sphere's Laplacian with eigenvalue -l(l+1)",
      worst < 1e-3, f"largest relative error of the ratio Laplacian/Y against -l(l+1): {worst:.1e}")

# 3. nodal lines: |m| meridians and l - |m| latitude circles
def nodal(l, m):
    t = np.linspace(1e-3, pi - 1e-3, 4001); p = np.linspace(0, 2 * pi, 8001, endpoint=False) + 0.0123      # offset so no sample sits on a zero
    lat = Y(l, m, t, np.full_like(t, 0.3))                  # along a meridian at a generic longitude
    lon = Y(l, m, np.full_like(p, 1.0), p)                  # around a generic latitude
    sc = lambda v: int(np.sum(np.sign(v[1:]) * np.sign(v[:-1]) < 0))
    return sc(lat), sc(np.r_[lon, lon[:1]]) // 2
ok3, rows3 = True, []
for l, m in [(3, 0), (3, 2), (4, 4), (5, -3), (6, 1)]:
    lat_c, mer = nodal(l, m); ok3 &= (lat_c == l - abs(m) and mer == abs(m)); rows3.append(f"({l},{m}): {lat_c} latitude, {mer} meridian")
check(3, "the zero set is l - |m| circles of latitude and |m| meridians, as the source says",
      ok3, "; ".join(rows3))

# 4. Unsold: the squares of one degree sum to a constant; and lighting: projection error falls with degree
uns = [np.ptp(sum(Y(L, m, TH, PH) ** 2 for m in range(-L, L + 1))) for L in range(LMAX + 1)]
uns_val = [float(sum(Y(L, m, TH, PH) ** 2 for m in range(-L, L + 1)).mean() * 4 * pi) for L in range(LMAX + 1)]
def probe(t, p):
    """Our light probe: a warm sun, a blue sky dome and a dark ground."""
    sun = np.exp(40 * (np.sin(t) * np.cos(p) * np.sin(0.6) * np.cos(0.4) + np.sin(t) * np.sin(p) * np.sin(0.6) * np.sin(0.4) + np.cos(t) * np.cos(0.6) - 1))
    return 2.0 * sun + 0.6 * np.clip(np.cos(t), 0, None) + 0.05
L_true = probe(TH, PH)
errs = []
for lm in range(LMAX + 1):
    idx = [i for i, (l, m) in enumerate(basis) if l <= lm]
    c = np.einsum("aij,ij,ij->a", Ys[idx], L_true, W)
    rec = np.einsum("a,aij->ij", c, Ys[idx])
    errs.append(float(np.sqrt(np.sum(W * (rec - L_true) ** 2) / np.sum(W * L_true ** 2))))
check(4, "Unsold's theorem holds (each degree's squares sum to (2l+1)/4pi everywhere), and projecting a light probe onto more bands never increases the error",
      max(uns) < 1e-12 and all(abs(v - (2 * L + 1)) < 1e-9 for L, v in enumerate(uns_val)) and all(b <= a + 1e-12 for a, b in zip(errs, errs[1:])),
      f"spread of the sum per degree {max(uns):.1e}, 4pi x sum = {[round(v, 6) for v in uns_val]}; relative error by max degree {[round(e, 3) for e in errs]}")

# ---------------- render ----------------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="white")
tt, pp = np.meshgrid(np.linspace(0, pi, 90), np.linspace(0, 2 * pi, 180), indexing="ij")
k = 0
for l in range(4):
    for m in range(-l, l + 1):
        ax = fig.add_axes([0.02 + (m + 3) * 0.065, 0.76 - l * 0.19, 0.065, 0.19], projection="3d")
        v = Y(l, m, tt, pp); r = np.abs(v)
        X, Yc, Z = r * np.sin(tt) * np.cos(pp), r * np.sin(tt) * np.sin(pp), r * np.cos(tt)
        col = plt.cm.coolwarm(0.5 + 0.5 * np.sign(v))
        ax.plot_surface(X, Yc, Z, facecolors=col, rstride=3, cstride=3, linewidth=0, antialiased=False, shade=False)
        lim = 0.5; ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim); ax.set_box_aspect((1, 1, 1)); ax.axis("off")
        ax.set_title(f"l={l} m={m}", fontsize=6, pad=-4)
ax = fig.add_axes([0.5, 0.55, 0.22, 0.38]); ax.imshow(L_true[::-1], cmap="inferno", aspect="auto", extent=[0, 360, 180, 0]); ax.set_title("light probe (ours)", fontsize=9); ax.tick_params(labelsize=6); ax.set_xlabel("longitude", fontsize=7); ax.set_ylabel("angle from zenith", fontsize=7)
idx = [i for i, (l, m) in enumerate(basis) if l <= 2]; c = np.einsum("aij,ij,ij->a", Ys[idx], L_true, W); rec = np.einsum("a,aij->ij", c, Ys[idx])
ax = fig.add_axes([0.76, 0.55, 0.22, 0.38]); ax.imshow(rec[::-1], cmap="inferno", aspect="auto", extent=[0, 360, 180, 0]); ax.set_title("same probe in 9 coefficients (l <= 2)", fontsize=9); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.53, 0.1, 0.2, 0.3]); ax.plot(range(LMAX + 1), errs, "o-", color="#b5543c"); ax.set_xlabel("max degree", fontsize=8); ax.set_ylabel("relative error", fontsize=8); ax.tick_params(labelsize=7); ax.set_title("projection error", fontsize=9)
ax = fig.add_axes([0.76, 0.02, 0.22, 0.42], projection="3d")
coef = {(0, 0): 1.0, (2, 0): 0.35, (3, 2): 0.3, (4, -3): 0.25, (6, 5): 0.2}
r = sum(c_ * Y(l, m, tt, pp) for (l, m), c_ in coef.items()) * 2 + 1.2
X, Yc, Z = r * np.sin(tt) * np.cos(pp), r * np.sin(tt) * np.sin(pp), r * np.cos(tt)
ax.plot_surface(X, Yc, Z, facecolors=plt.cm.viridis((r - r.min()) / np.ptp(r)), rstride=2, cstride=2, linewidth=0, shade=False)
ax.set_box_aspect((1, 1, 1)); ax.axis("off"); ax.set_title("a shape from 5 harmonics", fontsize=9)
fig.text(0.02, 0.06, "|Y_lm| radius, red positive, blue negative", fontsize=8)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
