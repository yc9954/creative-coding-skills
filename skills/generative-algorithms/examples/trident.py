"""Trident of Newton (parabola of Descartes): x y = a x^3 + b x^2 + c x + d,
i.e. y = a x^2 + b x + c + d/x.

Claims as MathWorld, MacTutor and Wikipedia state them: a cubic with
four infinite legs, the y-axis an asymptote to two legs that run to
contrary parts, one or three crossings of the x-axis, an ordinary double
point in the projective plane, a double point at the origin for special
parameters, genus zero, and not a parabola. The asymptotic parabola is
general knowledge, measured.

Checks:
 1. forms: y = ax^2 + bx + c + d/x satisfies the cubic; x = t gives a
    rational parametrization (genus zero)
 2. legs: as x -> 0+ and 0- the curve runs to opposite infinities along
    the y-axis, and as x -> +-infinity it runs off with y -> +infinity
    (a > 0): four infinite legs
 3. x-axis: the curve meets y = 0 where ax^3 + bx^2 + cx + d = 0, one
    point for one parameter set and three for another
 4. not a parabola, but close to one: y - (ax^2 + bx + c) = d/x -> 0, and
    the cubic cannot be written as a parabola (the difference never
    vanishes for d != 0)
 5. double points: the projective form xyz = ax^3 + bx^2 z + cxz^2 + dz^3
    is singular at [0:1:0] with two distinct tangents (x = 0, z = 0); with
    d = 0 it splits into the y-axis and a parabola, crossing at (0, c)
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="trident.png")
args = ap.parse_args(); t0 = time.time()
P1 = (1.0, -1.0, -2.0, 1.0)              # a, b, c, d
def yt(x, p): a, b, c, d = p; return a*x*x + b*x + c + d/x
def F(x, y, p): a, b, c, d = p; return x*y - (a*x**3 + b*x*x + c*x + d)

# 1. forms
x = np.r_[np.linspace(-6, -1e-3, 30001), np.linspace(1e-3, 6, 30001)]
res = np.max(np.abs(F(x, yt(x, P1), P1))/(1 + np.abs(yt(x, P1))*np.abs(x)))
check(1, "forms", res < 1e-14, f"y = ax^2 + bx + c + d/x on xy = ax^3 + bx^2 + cx + d to {res:.1e} (relative); x = t, y(t) rational, so genus 0")

# 2. four legs
near = [yt(s*e, P1) for s in (1, -1) for e in (1e-3, 1e-6)]
far = [yt(s*e, P1) for s in (1, -1) for e in (1e3, 1e6)]
check(2, "legs", near[0] > 0 and near[1] > near[0] and near[2] < 0 and near[3] < near[2] and min(far) > 0 and far[1] > far[0] and far[3] > far[2],
      f"y(1e-3), y(1e-6) = {near[0]:.3g}, {near[1]:.3g}; y(-1e-3), y(-1e-6) = {near[2]:.3g}, {near[3]:.3g} (contrary parts along x = 0); "
      f"y(1e3), y(1e6) = {far[0]:.3g}, {far[1]:.3g}; y(-1e3), y(-1e6) = {far[2]:.3g}, {far[3]:.3g}: four infinite legs")

# 3. x-axis crossings
P3 = (1.0, 0.0, 0.0, 1.0)                # x^3 + 1: one real root
def crossings(p):
    out = []
    for xs in (np.linspace(-10, -1e-6, 400001), np.linspace(1e-6, 10, 400001)):   # each side of the asymptote separately
        sg = np.sign(yt(xs, p)); out += list(xs[:-1][sg[:-1] != sg[1:]])
    return np.array(out)
c1, c3 = crossings(P3), crossings(P1)
r1 = np.sort(np.roots(P3).real[np.abs(np.roots(P3).imag) < 1e-9]); r3 = np.sort(np.roots(P1).real[np.abs(np.roots(P1).imag) < 1e-9])
check(3, "x-axis", len(c1) == 1 and len(c3) == 3 and np.allclose(np.sort(c1), r1, atol=1e-4) and np.allclose(np.sort(c3), r3, atol=1e-4),
      f"x^3 + 1: {len(c1)} crossing at {', '.join(f'{v:.4f}' for v in c1)}; x^3 - x^2 - 2x + 1: {len(c3)} crossings at {', '.join(f'{v:.4f}' for v in np.sort(c3))}")

# 4. asymptotic parabola, not a parabola
a, b, c, d = P1
gaps = [abs(yt(X, P1) - (a*X*X + b*X + c)) for X in (10.0, 100.0, 1000.0)]
xd = np.linspace(0.1, 50, 5000); diff = yt(xd, P1) - (a*xd*xd + b*xd + c)
check(4, "asymptotic parabola", gaps[0] > gaps[1] > gaps[2] and max(abs(g - abs(d)/X)/(abs(d)/X) for g, X in zip(gaps, (10.0, 100.0, 1000.0))) < 1e-6 and np.min(np.abs(diff)) > 0,
      f"|y - (ax^2 + bx + c)| = {', '.join(f'{g:.1e}' for g in gaps)} at x = 10, 100, 1000 (= |d/x|), never zero on x > 0, so the curve only approaches the parabola")

# 5. double points
def Gh(X, Y, Z, p): a, b, c, d = p; return X*Y*Z - (a*X**3 + b*X*X*Z + c*X*Z*Z + d*Z**3)
def gradh(pt, p, h=1e-6):
    pt = np.array(pt, float); return np.array([(Gh(*(pt + h*e), p) - Gh(*(pt - h*e), p))/(2*h) for e in np.eye(3)])
g_inf = float(np.linalg.norm(gradh((0, 1, 0), P1)))
# local form at [0:1:0] (Y = 1): X Z - (a X^3 + b X^2 Z + c X Z^2 + d Z^3); lowest term X Z -> tangents X = 0 and Z = 0
hs = np.array([1e-2, 1e-3]); lead = [max(abs(Gh(h*cc, 1.0, h*ss, P1) - (h*cc)*(h*ss))/h**2 for cc, ss in [(0.6, 0.8), (0.8, -0.6)]) for h in hs]
# other points on the curve are smooth
sm = min(float(np.linalg.norm(gradh((xx, yt(xx, P1), 1.0), P1))) for xx in np.r_[np.linspace(-5, -0.1, 50), np.linspace(0.1, 5, 50)])
P0 = (1.0, -1.0, -2.0, 0.0)
G = np.random.default_rng(6).normal(size=(2, 500))
split = np.max(np.abs(F(G[0], G[1], P0) - G[0]*(G[1] - (P0[0]*G[0]**2 + P0[1]*G[0] + P0[2]))))
g0 = float(np.linalg.norm([(F(1e-6, P0[2], P0) - F(-1e-6, P0[2], P0))/2e-6, (F(0, P0[2] + 1e-6, P0) - F(0, P0[2] - 1e-6, P0))/2e-6]))
check(5, "double points", g_inf < 1e-9 and lead[-1] < lead[0] and lead[-1] < 1e-2 and sm > 1e-3 and split < 1e-12 and g0 < 1e-8,
      f"projective gradient at [0:1:0] {g_inf:.0e}, lowest term XZ there ((G - XZ)/h^2 = {', '.join(f'{v:.0e}' for v in lead)}): an ordinary double point with tangents X = 0, Z = 0; "
      f"elsewhere |grad| >= {sm:.2f}; d = 0 splits into x(y - ax^2 - bx - c) to {split:.0e}, singular at (0, c) (gradient {g0:.0e})")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6")
    for sp_ in ax.spines.values(): sp_.set_color("#3a3f47")
xl = np.r_[np.linspace(-4, -0.02, 3000), np.nan, np.linspace(0.02, 4, 3000)]
ax = axs[0]
ax.plot(xl, yt(xl, P1), color="#f5a623", lw=2, label="x y = x^3 - x^2 - 2x + 1")
ax.plot(xl, a*xl**2 + b*xl + c, color="#4ecdc4", lw=1, ls="--", label="asymptotic parabola")
ax.axvline(0, color="#c792ea", lw=1, ls=":"); ax.axhline(0, color="#3a3f47", lw=0.8)
ax.plot(c3, 0*c3, "o", color="#ef5350", ms=5)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax.set_ylim(-12, 16); ax.set_title("four infinite legs, three x-axis crossings", color="#e6e6e6", fontsize=10)
ax = axs[1]
for p, col, lab in ((P3, "#f5a623", "x y = x^3 + 1"), ((1.0, 0.0, -3.0, -1.0), "#4ecdc4", "x y = x^3 - 3x - 1"), ((0.5, 1.0, 0.0, 2.0), "#c792ea", "x y = x^3/2 + x^2 + 2")):
    ax.plot(xl, yt(xl, p), color=col, lw=1.8, label=lab)
ax.axvline(0, color="#3a3f47", lw=1, ls=":"); ax.axhline(0, color="#3a3f47", lw=0.8)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax.set_ylim(-12, 16); ax.set_title("the trident family", color="#e6e6e6", fontsize=10)
ax = axs[2]
ax.plot(xl, P0[0]*xl**2 + P0[1]*xl + P0[2], color="#f5a623", lw=2, label="d = 0: parabola")
ax.axvline(0, color="#4ecdc4", lw=2, label="... and the y-axis")
ax.plot(0, P0[2], "o", color="#e6e6e6", mfc="none", ms=9)
for dd, al in ((0.3, 0.9), (0.05, 0.6)):
    ax.plot(xl, yt(xl, (1.0, -1.0, -2.0, dd)), color="#c792ea", lw=1, alpha=al)
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8)
ax.set_ylim(-12, 16); ax.set_title("d -> 0: the trident splits, double point at (0, c)", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
