"""Bertrand's paradox: three honest ways to draw a "random chord" give three different answers, and only one survives Jaynes's test.

Source read: Wikipedia, Bertrand paradox (probability) (Bertrand, 1889: the chance a random chord beats the side of
the inscribed equilateral triangle; random endpoints give 1/3, a random point on a random radius gives 1/2, a random
midpoint gives 1/4; the methods weight diameters differently; Jaynes 1973: with no position or size given, the answer
should not change under translation and scaling, which picks the radial method, and he imagined straws thrown onto
a circle; method 2 is scale and translation invariant, method 3 only scale invariant, method 1 neither; Drory 2015
argues other procedures can justify the others; spinner, straw and fly-in-molasses experiments).

Our code draws each kind of chord with numpy. Jaynes's straws are lines thrown over a wide disc with uniform angle;
those that hit the circle are kept. Invariance is tested by asking each method's chords, restricted to a smaller
offset circle, the same question about that circle. Mean chord lengths are our own derivations, checked by sampling.
Run: python bertrand_paradox.py --out bertrand_paradox.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="bertrand_paradox.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(1889)
SIDE = np.sqrt(3)                   # inscribed triangle side for radius 1

def method1(n):
    a, b = rng.uniform(0, 2 * np.pi, (2, n))
    return np.c_[np.cos(a), np.sin(a)], np.c_[np.cos(b), np.sin(b)]
def chord_from(d, phi):
    """Chord at signed distance d from the centre, normal direction phi."""
    half = np.sqrt(np.clip(1 - d * d, 0, None)); nx, ny = np.cos(phi), np.sin(phi)
    cx, cy = d * nx, d * ny
    return np.c_[cx - half * ny, cy + half * nx], np.c_[cx + half * ny, cy - half * nx]
def method2(n): return chord_from(rng.uniform(0, 1, n), rng.uniform(0, 2 * np.pi, n))
def method3(n):
    r = np.sqrt(rng.uniform(0, 1, n)); return chord_from(r, rng.uniform(0, 2 * np.pi, n))
def straws(n):
    """Jaynes: long straws land anywhere over a wide disc (radius 30) at any angle; keep those crossing the unit circle.
    A square would project unevenly onto diagonal directions and bias the answer (we saw 0.506)."""
    rr = 30 * np.sqrt(rng.uniform(0, 1, n)); aa = rng.uniform(0, 2 * np.pi, n)
    c = np.c_[rr * np.cos(aa), rr * np.sin(aa)]; phi = rng.uniform(0, np.pi, n)
    nrm = np.c_[np.cos(phi), np.sin(phi)]; d = np.sum(c * nrm, 1)
    keep = np.abs(d) < 1
    return chord_from(d[keep], phi[keep])
def length(P, Q): return np.hypot(*(P - Q).T)

N = 1_000_000
meth = {"endpoints": method1, "radial point": method2, "midpoint": method3}
res = {k: f(N) for k, f in meth.items()}
probs = {k: float((length(*v) > SIDE).mean()) for k, v in res.items()}
se = lambda p: np.sqrt(p * (1 - p) / N)
want = {"endpoints": 1 / 3, "radial point": 1 / 2, "midpoint": 1 / 4}
check(1, "the three ways of picking a random chord give 1/3, 1/2 and 1/4, as Bertrand found",
      all(abs(probs[k] - want[k]) < 4 * se(want[k]) for k in want), ", ".join(f"{k} {probs[k]:.4f}" for k in probs) + f" ({N:,} chords each)")

S = straws(6_000_000); p_s = float((length(*S) > SIDE).mean())
check(2, "Jaynes's thrown straws, kept where they cross the circle, land on the radial-point answer 1/2",
      abs(p_s - 0.5) < 4 * np.sqrt(0.25 / len(S[0])), f"{len(S[0]):,} straws crossed the circle; longer than the side: {p_s:.4f}")

# 3. translation invariance: ask the same question of a smaller circle inside, offset from the centre
cen, r2 = np.array([0.3, 0.15]), 0.45
def sub_prob(P, Q):
    d = Q - P; L = np.hypot(*d.T); u = d / L[:, None]; nrm = np.c_[-u[:, 1], u[:, 0]]
    dist = np.abs(np.sum((cen - P) * nrm, 1)); hit = dist < r2
    sub_len = 2 * np.sqrt(r2 ** 2 - dist[hit] ** 2)
    return float((sub_len > SIDE * r2).mean()), int(hit.sum())
sub = {k: sub_prob(*v) for k, v in res.items()}; sub_s = sub_prob(*S)
check(3, "restricted to a smaller off-centre circle, the radial and straw chords still give 1/2, while endpoint and midpoint chords drift: only the radial method is translation invariant",
      abs(sub["radial point"][0] - 0.5) < 0.01 and abs(sub_s[0] - 0.5) < 0.01 and abs(sub["endpoints"][0] - 1 / 3) > 0.02 and abs(sub["midpoint"][0] - 0.25) > 0.02,
      ", ".join(f"{k} {v[0]:.4f} ({v[1]:,} chords)" for k, v in sub.items()) + f", straws {sub_s[0]:.4f}")

# 4. mean chord length (our derivations, unit radius): 4/pi, pi/2, 4/3
mean_want = {"endpoints": 4 / np.pi, "radial point": np.pi / 2, "midpoint": 4 / 3}
means = {k: float(length(*v).mean()) for k, v in res.items()}
check(4, "the methods also disagree on the average chord: 4/pi for endpoints, pi/2 for radial points and 4/3 for midpoints (unit circle)",
      all(abs(means[k] - mean_want[k]) < 0.002 for k in means), ", ".join(f"{k} {means[k]:.4f} vs {mean_want[k]:.4f}" for k in means))

# ---------------- render ----------------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="white")
cols = {"endpoints": "#1f6f8b", "radial point": "#c0392b", "midpoint": "#7d5ba6", "straws": "#d68910"}
show = dict(res); show["straws"] = S
for i, (k, (P, Q)) in enumerate(show.items()):
    ax = fig.add_axes([0.01 + i * 0.245, 0.42, 0.235, 0.52])
    m = 500; segs = np.stack([P[:m], Q[:m]], 1)
    ax.add_collection(LineCollection(segs, colors=cols[k], linewidths=0.35, alpha=0.6))
    ax.add_patch(plt.Circle((0, 0), 1, fill=False, lw=1.2)); ax.add_patch(plt.Circle(cen, r2, fill=False, lw=0.8, ls="--", color="0.4"))
    tri = np.array([[np.cos(a), np.sin(a)] for a in np.pi / 2 + np.arange(4) * 2 * np.pi / 3]); ax.plot(*tri.T, color="k", lw=0.8)
    ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.05, 1.05); ax.set_aspect("equal"); ax.axis("off")
    pv = probs.get(k, p_s); ax.set_title(f"{k}: P(longer than side) = {pv:.3f}", fontsize=9)
ax = fig.add_axes([0.06, 0.07, 0.4, 0.28])
bins = np.linspace(0, 2, 61)
for k, (P, Q) in show.items(): ax.hist(length(P, Q)[:400000], bins=bins, histtype="step", density=True, color=cols[k], label=k, lw=1.4)
ax.axvline(SIDE, color="k", ls=":"); ax.legend(fontsize=7); ax.set_xlabel("chord length (radius 1)", fontsize=8); ax.tick_params(labelsize=7)
ax.set_title("chord length distributions", fontsize=9)
ax = fig.add_axes([0.56, 0.07, 0.4, 0.28])
names = list(sub) + ["straws"]; vals = [sub[k][0] for k in sub] + [sub_s[0]]; base = [1 / 3, 1 / 2, 1 / 4, 1 / 2]
x = np.arange(4); ax.bar(x - 0.18, base, 0.36, color="0.75", label="big circle"); ax.bar(x + 0.18, vals, 0.36, color=[cols[n] for n in names], label="small off-centre circle")
ax.set_xticks(x); ax.set_xticklabels(names, fontsize=7); ax.legend(fontsize=7); ax.set_title("same question on a translated circle (dashed)", fontsize=9); ax.tick_params(labelsize=7)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
