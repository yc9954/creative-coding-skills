"""Buffon's needle: drop needles (and noodles) on ruled floors to estimate pi, and test Lazzarini's famous result.

Source read: Wikipedia, Buffon's needle problem (a needle of length l dropped on strips of width t crosses a line
with probability 2l/(t pi) when l <= t, so pi ~ 2 l n / (t h); Lazzarini 1901: l = 5/6 t, 3,408 = 213 x 16 tosses,
pi ~ 355/113, criticised as too good to be true; Barbier 1860: a circle of diameter t always crosses exactly twice,
and the argument extends to any curve (Buffon's noodle); Laplace's grid version: with a = b = t = 2l each family is
crossed with probability 1/pi, P(A and not B) = 3/(4 pi), and 100 grid drops match about 222 parallel-line drops;
Buffon 1733 and 1777).

Our code drops needles and curves with numpy (centre uniform, angle uniform) and counts line crossings exactly.
Seeds, needle counts and the noodle shapes are ours.
Run: python buffon_needle.py --out buffon_needle.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from math import comb, log, exp, lgamma, pi

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="buffon_needle.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(1777)

def drop(n, l, t=1.0):
    """Needle centres uniform across one strip, angles uniform; returns the number of lines each needle crosses."""
    y = rng.uniform(0, t, n); th = rng.uniform(0, pi, n)
    y0 = y - l / 2 * np.sin(th); y1 = y + l / 2 * np.sin(th)
    return (np.floor(y1 / t) - np.floor(y0 / t)).astype(int)

# 1. crossing probability for short needles
N = 2_000_000
rows1, ok1 = [], True
for l in (0.5, 5 / 6, 1.0):
    p_hat = (drop(N, l) > 0).mean(); p = 2 * l / pi; se = np.sqrt(p * (1 - p) / N)
    ok1 &= abs(p_hat - p) < 4 * se; rows1.append(f"l/t = {l:.3f}: {p_hat:.5f} vs 2l/(t pi) = {p:.5f} (pi estimate {2 * l / p_hat:.4f})")
check(1, "a short needle crosses a line with probability 2l/(t pi), so counting crossings estimates pi",
      ok1, "; ".join(rows1) + f"; {N:,} drops each")

# 2. Buffon's noodle: expected crossings depend only on length
def noodle(n, pts, t=1.0):
    """Drop a rigid polyline (shape given by pts) with random rotation and offset; count crossings of all segments."""
    th = rng.uniform(0, 2 * pi, n); off = rng.uniform(0, t, n)
    c, s = np.cos(th), np.sin(th)
    ys = pts[None, :, 0] * s[:, None] + pts[None, :, 1] * c[:, None] + off[:, None]
    k = np.floor(ys / t)
    return np.abs(np.diff(k, axis=1)).sum(1)
circ = np.c_[0.5 * np.cos(np.linspace(0, 2 * pi, 721)), 0.5 * np.sin(np.linspace(0, 2 * pi, 721))]     # diameter t
L_c = np.sum(np.hypot(*np.diff(circ, axis=0).T))
zig = np.c_[np.linspace(0, 3, 13), 0.4 * (np.arange(13) % 2)]; L_z = np.sum(np.hypot(*np.diff(zig, axis=0).T))
spi = np.c_[np.linspace(0, 1, 400) * 1.2 * np.cos(np.linspace(0, 6 * pi, 400)), np.linspace(0, 1, 400) * 1.2 * np.sin(np.linspace(0, 6 * pi, 400))]
L_s = np.sum(np.hypot(*np.diff(spi, axis=0).T))
cc = noodle(200_000, circ); cz = noodle(200_000, zig); cs = noodle(100_000, spi)
check(2, "Barbier's noodle: a circle of diameter t always crosses exactly twice, and any curve's mean crossings is 2L/(pi t)",
      set(np.unique(cc)) == {2} and abs(cz.mean() / (2 * L_z / pi) - 1) < 0.01 and abs(cs.mean() / (2 * L_s / pi) - 1) < 0.01,
      f"circle: crossings {sorted(int(v) for v in np.unique(cc))}; zigzag length {L_z:.2f}: mean {cz.mean():.4f} vs {2 * L_z / pi:.4f}; spiral length {L_s:.2f}: mean {cs.mean():.3f} vs {2 * L_s / pi:.3f}")

# 3. Lazzarini: how lucky is 355/113?
n_l, l_l = 3408, 5 / 6; p_l = 2 * l_l / pi
h_l = round(2 * l_l * n_l / (355 / 113))
def logpmf(k, n, p): return lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + k * log(p) + (n - k) * log(1 - p)
pmf = exp(logpmf(h_l, n_l, p_l))
sd_pi = pi * np.sqrt((1 - p_l) / (n_l * p_l))
sim = 2 * l_l * n_l / rng.binomial(n_l, p_l, 200_000)
frac = np.mean(np.abs(sim - pi) <= abs(355 / 113 - pi))
check(3, "Lazzarini's 3,408 throws need exactly 1,808 crossings to give 355/113; an honest run lands that close only about 1.4% of the time, and its typical error is far larger",
      h_l == 1808 and abs(2 * l_l * n_l / h_l - 355 / 113) < 1e-12 and 0.005 < pmf < 0.03 and sd_pi > 1e4 * abs(355 / 113 - pi),
      f"crossings needed {h_l}, probability of exactly that {pmf:.4f} (simulated {frac:.4f}); typical error of pi from 3,408 throws {sd_pi:.3f} vs Lazzarini's {abs(355 / 113 - pi):.1e}")

# 4. Laplace's grid: two line families, negatively correlated, beat one family
M = 1_000_000; l = 0.5; t = 1.0
x = rng.uniform(0, t, M); y = rng.uniform(0, t, M); th = rng.uniform(0, 2 * pi, M)
A = np.floor((y + l / 2 * np.sin(th)) / t) != np.floor((y - l / 2 * np.sin(th)) / t)
Bc = np.floor((x + l / 2 * np.cos(th)) / t) != np.floor((x - l / 2 * np.cos(th)) / t)
pA, pB, pAnB = A.mean(), Bc.mean(), (A & ~Bc).mean()
ratio = A.var() / ((A.astype(float) + Bc) / 2).var()
check(4, "on Laplace's grid each family is crossed with probability 1/pi and A-but-not-B with 3/(4 pi); averaging both makes one grid drop worth about 2.22 parallel drops",
      abs(pA - 1 / pi) < 0.002 and abs(pB - 1 / pi) < 0.002 and abs(pAnB - 3 / (4 * pi)) < 0.002 and abs(ratio - 2.22) < 0.05,
      f"P(A) {pA:.4f}, P(B) {pB:.4f} vs 1/pi {1 / pi:.4f}; P(A, not B) {pAnB:.4f} vs {3 / (4 * pi):.4f}; variance ratio {ratio:.3f} (100 grid drops ~ {100 * ratio:.0f} parallel drops)")

# ---------------- render ----------------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#fbf8f1")
ax = fig.add_axes([0.02, 0.08, 0.42, 0.86])
for k in range(9): ax.axhline(k, color="#8a6d3b", lw=1.2)
n_show = 160; cx = rng.uniform(0, 8, n_show); cy = rng.uniform(0, 8, n_show); a = rng.uniform(0, pi, n_show); ll = 5 / 6
for x0, y0, a0 in zip(cx, cy, a):
    y_a, y_b = y0 - ll / 2 * np.sin(a0), y0 + ll / 2 * np.sin(a0)
    hit = np.floor(y_a) != np.floor(y_b)
    ax.plot([x0 - ll / 2 * np.cos(a0), x0 + ll / 2 * np.cos(a0)], [y_a, y_b], color="#c0392b" if hit else "#34495e", lw=1.4)
ax.set_xlim(0, 8); ax.set_ylim(0, 8); ax.set_aspect("equal"); ax.axis("off"); ax.set_title("needles of length 5/6 t: red ones cross a line", fontsize=10)
ax = fig.add_axes([0.5, 0.56, 0.47, 0.38])
ns = np.unique(np.logspace(1, 6, 60).astype(int)); hits = np.cumsum(drop(ns[-1], 0.5) > 0)
est = 2 * 0.5 * ns / np.maximum(hits[ns - 1], 1)
ax.semilogx(ns, est, color="#c0392b", lw=1.2, label="running estimate")
ax.fill_between(ns, pi - 2 * pi * np.sqrt((1 - 1 / pi) / (ns / pi)), pi + 2 * pi * np.sqrt((1 - 1 / pi) / (ns / pi)), color="#bbb", alpha=0.5, label="+-2 standard errors")
ax.axhline(pi, color="k", lw=0.8); ax.axvline(3408, color="#8a6d3b", ls=":", lw=1); ax.text(3408, 3.6, " Lazzarini's 3,408", fontsize=7)
ax.set_ylim(2.6, 3.8); ax.legend(fontsize=7); ax.set_xlabel("needles dropped", fontsize=8); ax.set_ylabel("pi estimate", fontsize=8); ax.tick_params(labelsize=7)
ax.set_title("the estimate converges slowly", fontsize=10)
ax = fig.add_axes([0.53, 0.08, 0.2, 0.36])
ax.hist(sim, bins=60, color="#7f8c8d"); ax.axvline(355 / 113, color="#c0392b"); ax.set_title("pi from 3,408 honest throws", fontsize=9); ax.tick_params(labelsize=7)
ax = fig.add_axes([0.78, 0.08, 0.2, 0.36])
ax.bar(["circle", "zigzag", "spiral"], [cc.mean() / (2 * L_c / pi), cz.mean() / (2 * L_z / pi), cs.mean() / (2 * L_s / pi)], color="#34495e")
ax.axhline(1, color="#c0392b"); ax.set_ylim(0.9, 1.05); ax.set_title("noodles: crossings / (2L / pi t)", fontsize=9); ax.tick_params(labelsize=7)
fig.savefig(args.out, facecolor=fig.get_facecolor()); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
