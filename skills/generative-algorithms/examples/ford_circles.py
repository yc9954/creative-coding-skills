"""Ford circles: a circle on every fraction, touching exactly its Farey neighbours, checked with exact arithmetic.

Source read: Wikipedia, Ford circle (each reduced fraction p/q gets a circle tangent to the x-axis at p/q; two Ford
circles are tangent when their fractions are Farey neighbours and disjoint otherwise; no two interiors meet; the
tangent circles match neighbours in a Farey sequence or ancestors in the Stern-Brocot tree; the circles' total area
in the unit square is below 1 and is a convergent sum tied to Euler's totient, the zeta function and Apery's
constant; a subset of an Apollonian gasket; horocycles; the modular group maps them to each other; Lester Ford, 1938).

The extract dropped the formulas, so the example uses the standard ones (centre (p/q, 1/(2q^2)), radius 1/(2q^2))
and checks the source's statements with Python Fractions, exactly. The closed form of the area,
(pi/4) zeta(3)/zeta(4), is our derivation from the totient's Dirichlet series and is checked numerically.
Run: python ford_circles.py --out ford_circles.png
"""
import argparse, sys, time
from fractions import Fraction as Fr
from math import gcd, pi
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="ford_circles.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)

Q = 30
fracs = [(p, q) for q in range(1, Q + 1) for p in range(0, q + 1) if gcd(p, q) == 1]
def circ(p, q): return Fr(p, q), Fr(1, 2 * q * q)                     # centre x (= tangency point) and radius = centre y

# 1. tangent exactly when |ps - qr| = 1, disjoint otherwise (exact rational arithmetic)
tangent = disjoint = overlap = mism = 0
for i in range(len(fracs)):
    p, q = fracs[i]; x1, r1 = circ(p, q)
    for j in range(i + 1, len(fracs)):
        r_, s = fracs[j]; x2, r2 = circ(r_, s)
        d2 = (x1 - x2) ** 2 + (r1 - r2) ** 2; s2 = (r1 + r2) ** 2
        neighbours = abs(p * s - q * r_) == 1
        if d2 == s2: tangent += 1; mism += not neighbours
        elif d2 > s2: disjoint += 1; mism += neighbours
        else: overlap += 1
check(1, "with exact fractions, two Ford circles touch exactly when |ps - qr| = 1 (Farey neighbours) and are otherwise apart; no two overlap",
      overlap == 0 and mism == 0 and tangent > 0,
      f"{len(fracs)} fractions in [0, 1] with q <= {Q}: {tangent} tangent pairs, {disjoint} disjoint, {overlap} overlapping, {mism} mismatches with the Farey test")

# 2. neighbours in the Farey sequence F_n are exactly the tangent pairs among circles with q <= n
def farey(n):
    a, b, c, d = 0, 1, 1, n; seq = [(0, 1)]
    while c <= n:
        k = (n + b) // d; a, b, c, d = c, d, k * c - a, k * d - b; seq.append((a, b))
    return seq
ok2, rows2 = True, []
for n in (5, 8, 13):
    F = farey(n)
    phi_sum = 1 + sum(sum(1 for k in range(1, m + 1) if gcd(k, m) == 1) for m in range(1, n + 1))
    adj_t = all(circ(*F[i])[0] - circ(*F[i + 1])[0] != 0 and
                (circ(*F[i])[0] - circ(*F[i + 1])[0]) ** 2 + (circ(*F[i])[1] - circ(*F[i + 1])[1]) ** 2 == (circ(*F[i])[1] + circ(*F[i + 1])[1]) ** 2
                for i in range(len(F) - 1))
    ok2 &= adj_t and len(F) == phi_sum; rows2.append(f"F_{n}: {len(F)} terms (1 + sum of totients = {phi_sum}), consecutive circles all tangent: {adj_t}")
check(2, "consecutive terms of each Farey sequence are tangent circles, and F_n has 1 + phi(1) + ... + phi(n) terms",
      ok2, "; ".join(rows2))

# 3. Descartes: two neighbouring circles, their mediant's circle and the x-axis (curvature 0) satisfy the circle theorem
bad = 0; cnt = 0
for p, q in fracs:
    for r_, s in fracs:
        if q + s <= 60 and p * s - q * r_ == -1:
            k1, k2, k3 = Fr(2 * q * q), Fr(2 * s * s), Fr(2 * (q + s) ** 2)
            cnt += 1; bad += (k1 + k2 + k3) ** 2 != 2 * (k1 ** 2 + k2 ** 2 + k3 ** 2)
check(3, "for every neighbouring pair, their circles, the mediant's circle and the axis satisfy Descartes' theorem exactly, which is why Ford circles sit in an Apollonian gasket",
      cnt > 0 and bad == 0, f"{cnt} triples checked, {bad} failures")

# 4. total area in the unit square
M = 100000
ph = np.arange(M + 1, dtype=float)
for i in range(2, M + 1):                      # totient sieve
    if ph[i] == i:
        ph[i::i] -= ph[i::i] / i
qs = np.arange(1, M + 1, dtype=float); area = float(np.sum(pi / 4 * ph[1:] / qs ** 4))
z3 = float(np.sum(1.0 / np.arange(1, 200001) ** 3)); z4 = pi ** 4 / 90
closed = pi / 4 * z3 / z4
check(4, "the circles on fractions in [0, 1) cover a total area below 1, and the sum (pi/4) sum phi(q)/q^4 equals (pi/4) zeta(3)/zeta(4)",
      area < 1 and abs(area - closed) < 1e-9, f"sum to q = {M}: {area:.10f}; (pi/4) zeta(3)/zeta(4) = {closed:.10f} (= 45 zeta(3)/(2 pi^3))")

# ---------------- render ----------------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#fdfaf3")
ax = fig.add_axes([0.03, 0.08, 0.94, 0.86])
cm = plt.cm.viridis
for p, q in sorted(fracs, key=lambda t: t[1]):
    if q > 24: continue
    x, r = float(Fr(p, q)), 1 / (2 * q * q)
    ax.add_patch(plt.Circle((x, r), r, fc=cm(min(q, 12) / 12), ec="k", lw=0.4, alpha=0.9))
    if q <= 6: ax.text(x, 2 * r + 0.008, f"{p}/{q}", ha="center", fontsize=8)
F = farey(5)
ax.plot([float(Fr(*a)) for a in F], [-0.02] * len(F), "k|", ms=8)
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.04, 0.56); ax.set_aspect("equal"); ax.axhline(0, color="k", lw=0.8)
ax.axis("off"); ax.set_title(f"Ford circles for denominators up to 24; tick marks: Farey sequence F5. Total area of all of them: {closed:.5f}", fontsize=10)
fig.savefig(args.out, facecolor=fig.get_facecolor()); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
