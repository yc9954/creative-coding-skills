"""The seven Huzita-Hatori origami axioms as fold-line solvers.

Wikipedia (Huzita-Hatori axioms): the statements of all seven, axiom 5
with 0, 1 or 2 solutions (a circle about p2 through p1 meets l1), axiom 6
with 0 to 3 (a common tangent of the parabolas with foci p1, p2 and
directrices l1, l2; a cubic; the Beloch fold), axiom 7 adding no new
numbers, and axiom 6 reaching cubic numbers such as those of angle
trisection. The solvers, the fold-tangent-to-parabola check and the
heptagon example (cos(2 pi/7) from one axiom-6 fold; 7 is a Pierpont
prime) are ours.

A fold is a line (point, unit direction); folding reflects across it.

Checks:
 1. axioms 1-4 and 7: each solver's fold meets its condition (through both
    points; p1 onto p2; l1 onto l2, both bisectors; perpendicular to l1
    through p1; p onto l1 and perpendicular to l2)
 2. axiom 5: moving l1 away from p2 gives 2, 1 and 0 folds, matching the
    circle-line discriminant, and every fold passes p2 and sends p1 onto l1
 3. axiom 6: a setup with 3 folds and one with 1; each fold sends p1 onto
    l1 and p2 onto l2 and is tangent to both parabolas
 4. heptagon: the axiom-6 folds for the cubic 8x^3 + 4x^2 - 4x - 1 = 0 give
    cos(2 pi/7), cos(4 pi/7), cos(6 pi/7), so the regular 7-gon's vertices
    follow from one fold
 5. solution counts: over 3000 random setups, axiom 5 never gives more than
    2 folds and axiom 6 never more than 3, and both reach their maximum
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="origami_axioms.png")
args = ap.parse_args(); t0 = time.time()

def unit(v): v = np.asarray(v, float); return v/np.linalg.norm(v)
def perp(v): return np.array([-v[1], v[0]])
def line(p, d): return (np.asarray(p, float), unit(d))
def reflect(x, L):
    p, d = L; v = np.asarray(x, float) - p; return p + 2*np.dot(v, d)*d - v
def dist_pt_line(x, L): p, d = L; v = np.asarray(x, float) - p; return abs(v[0]*d[1] - v[1]*d[0])
def on_line(x, L, tol=1e-9): return dist_pt_line(x, L) < tol
def parallel(a, b): return abs(a[1][0]*b[1][1] - a[1][1]*b[1][0]) < 1e-12
def meet(a, b):
    M = np.array([a[1], -b[1]]).T; s, _ = np.linalg.solve(M, b[0] - a[0]); return a[0] + s*a[1]

def ax1(p1, p2): return line(p1, np.subtract(p2, p1))
def ax2(p1, p2): return line((np.add(p1, p2))/2, perp(np.subtract(p2, p1)))
def ax3(l1, l2):
    if parallel(l1, l2):
        off = l2[0] - l1[0]; return [line(l1[0] + off/2, l1[1])]
    X = meet(l1, l2); d1, d2 = l1[1], l2[1]
    return [line(X, d1 + d2), line(X, d1 - d2)]
def ax4(p1, l1): return line(p1, perp(l1[1]))
def ax5(p1, p2, l1):
    """Folds through p2 putting p1 on l1: p1's image lies on the circle about p2 of radius |p1 p2|."""
    r = np.linalg.norm(np.subtract(p1, p2)); w = l1[0] - p2; B = 2*np.dot(w, l1[1]); C = np.dot(w, w) - r*r
    disc = B*B - 4*C; out = []
    if disc < -1e-12: return out
    roots = [(-B)/2] if abs(disc) <= 1e-12 else [(-B + s*math.sqrt(disc))/2 for s in (1, -1)]
    for s in roots:
        Q = l1[0] + s*l1[1]
        if np.linalg.norm(Q - p1) > 1e-12: out.append(ax2(p1, Q))
    return out
def ax6(p1, l1, p2, l2, span=60.0, n=240001):
    """Folds putting p1 on l1 and p2 on l2: take Q on l1, fold = bisector of p1 Q, ask p2's image to land on l2."""
    def g(s):
        L = ax2(p1, l1[0] + s*l1[1]); img = reflect(p2, L); v = img - l2[0]; return v[0]*l2[1][1] - v[1]*l2[1][0]
    ss = np.linspace(-span, span, n) + 1.234567e-6
    Q = l1[0] + ss[:, None]*l1[1]; M = (p1 + Q)/2; D = Q - p1; Dn = np.stack([-D[:, 1], D[:, 0]], 1)
    Dn /= np.linalg.norm(Dn, axis=1)[:, None]; v = p2 - M; img = M + 2*np.sum(v*Dn, 1)[:, None]*Dn - v
    w = img - l2[0]; gs = w[:, 0]*l2[1][1] - w[:, 1]*l2[1][0]; out = []              # vectorised g(s)
    for i in np.where(np.sign(gs[:-1]) != np.sign(gs[1:]))[0]:
        lo, hi = ss[i], ss[i + 1]
        if abs(gs[i]) > 1e3 or abs(gs[i + 1]) > 1e3: continue               # a pole, not a root
        for _ in range(100):
            mid = (lo + hi)/2
            if np.sign(g(mid)) == np.sign(g(lo)): lo = mid
            else: hi = mid
        out.append(ax2(p1, l1[0] + (lo + hi)/2*l1[1]))
    return out
def ax7(p, l1, l2):
    """Fold perpendicular to l2 putting p on l1: its direction is n2 = perp(d2); p moves along d2."""
    d2 = l2[1]; Q = meet(line(p, d2), l1); return ax2(p, Q)

# 1. axioms 1-4 and 7
p1, p2 = np.array([0.3, 0.2]), np.array([1.7, 1.1]); l1 = line((0, -0.5), (1, 0.3)); l2 = line((0.2, 0), (0.4, 1))
F1 = ax1(p1, p2); F2 = ax2(p1, p2); F3 = ax3(l1, l2); F4 = ax4(p1, l1); F7 = ax7(p1, l1, l2)
c1 = on_line(p1, F1) and on_line(p2, F1)
c2 = np.linalg.norm(reflect(p1, F2) - p2) < 1e-12
c3 = all(on_line(reflect(l1[0], F), l2) and on_line(reflect(l1[0] + l1[1], F), l2) for F in F3)
c4 = on_line(p1, F4) and abs(np.dot(F4[1], l1[1])) < 1e-12
c7 = on_line(reflect(p1, F7), l1) and abs(np.dot(F7[1], l2[1])) < 1e-12
Fp = ax3(l1, line(l1[0] + perp(l1[1])*0.8, l1[1])); cpar = len(Fp) == 1 and on_line(reflect(l1[0], Fp[0]), line(l1[0] + perp(l1[1])*0.8, l1[1]))
check(1, "axioms 1-4, 7", c1 and c2 and c3 and c4 and c7 and cpar,
      f"through both points {c1}; p1 onto p2 {c2}; l1 onto l2 by both bisectors {c3} (parallel lines: one midline {cpar}); perpendicular through p1 {c4}; p onto l1 perpendicular to l2 {c7}")

# 2. axiom 5
q1, q2 = np.array([0.0, 0.0]), np.array([0.0, 1.0]); r = 1.0; counts = []; ok2 = True
for yl, want in ((0.4, 2), (2.0, 1), (2.6, 0)):
    L = line((0, yl), (1, 0)); Fs = ax5(q1, q2, L); counts.append(len(Fs))
    ok2 &= len(Fs) == want and all(on_line(q2, F) and on_line(reflect(q1, F), L) for F in Fs)
check(2, "axiom 5", ok2, f"line y = 0.4, 2.0, 2.6 against the circle about p2 = (0, 1) of radius 1: {counts} folds; each passes p2 and puts p1 on the line")

# 3. axiom 6
def tangent_to_parabola(F, focus, directrix):
    # a fold putting the focus on the directrix touches the parabola at the fold point over the image
    Q = reflect(focus, F); T = meet(line(Q, perp(directrix[1])), F)
    on_par = abs(np.linalg.norm(T - focus) - dist_pt_line(T, directrix)) < 1e-8
    # tangency: every other point of the fold is closer to the directrix than the focus is... i.e. outside
    s = np.linspace(-5, 5, 2001); pts = T + s[:, None]*F[1]
    fval = np.linalg.norm(pts - focus, axis=1) - np.array([dist_pt_line(x, directrix) for x in pts])
    return on_par and np.all(fval >= -1e-9)
setups = {"three folds": (np.array([-1.0, 0.0]), line((1, 0), (0, 1)), np.array([2.5, 1.0]), line((0, 1.5), (1, 0))),
          "one fold": (np.array([-1.0, 0.0]), line((1, 0), (0, 1)), np.array([0.0, -2.0]), line((0, 2.0), (1, 0)))}
ok3 = True; msg3 = []; sol6 = {}
for name, (a1, m1, a2, m2) in setups.items():
    Fs = ax6(a1, m1, a2, m2); sol6[name] = Fs
    good = all(on_line(reflect(a1, F), m1, 1e-8) and on_line(reflect(a2, F), m2, 1e-8) and tangent_to_parabola(F, a1, m1) and tangent_to_parabola(F, a2, m2) for F in Fs)
    ok3 &= good; msg3.append(f"{name}: {len(Fs)}")
ok3 &= len(sol6["three folds"]) == 3 and len(sol6["one fold"]) == 1
check(3, "axiom 6", ok3, "; ".join(msg3) + "; every fold puts p1 on l1, p2 on l2 and touches both parabolas")

# 4. heptagon: x^3 - a x^2 - b x + c with 8x^3 + 4x^2 - 4x - 1 = 0 -> a = -1/2, b = 1/2, c = -1/8
a, b, c = -0.5, 0.5, -0.125
Fs = ax6(np.array([-1.0, 0.0]), line((1, 0), (0, 1)), np.array([b, a + c]), line((0, a - c), (1, 0)))
ys = sorted(meet(F, line((0, 0), (0, 1)))[1] for F in Fs)                          # each fold's y-intercept is a root
want = sorted(math.cos(2*math.pi*k/7) for k in (1, 2, 3))
check(4, "heptagon", len(ys) == 3 and np.allclose(ys, want, atol=1e-12),
      f"axiom-6 fold intercepts {', '.join(f'{v:.12f}' for v in ys)} = cos(2 pi k/7), k = 3, 2, 1")

# 5. solution counts over random setups
rng = np.random.default_rng(11); c5 = {}; c6 = {}
for _ in range(1500):
    P1, P2 = rng.uniform(-2, 2, 2), rng.uniform(-2, 2, 2); L1 = line(rng.uniform(-2, 2, 2), unit(rng.normal(size=2)))
    n5 = len(ax5(P1, P2, L1)); c5[n5] = c5.get(n5, 0) + 1
rng = np.random.default_rng(12)
for _ in range(1500):
    P1, P2 = rng.uniform(-2, 2, 2), rng.uniform(-2, 2, 2)
    L1 = line(rng.uniform(-2, 2, 2), unit(rng.normal(size=2))); L2 = line(rng.uniform(-2, 2, 2), unit(rng.normal(size=2)))
    if dist_pt_line(P1, L1) < 0.05 or dist_pt_line(P2, L2) < 0.05: continue
    n6 = len(ax6(P1, L1, P2, L2, span=200.0, n=20001)); c6[n6] = c6.get(n6, 0) + 1
check(5, "solution counts", max(c5) == 2 and max(c6) == 3 and c5.get(2, 0) > 0 and c6.get(3, 0) > 0,
      f"axiom 5 fold counts {dict(sorted(c5.items()))}; axiom 6 {dict(sorted(c6.items()))} (max 2 and 3)")

# 6. render
fig = plt.figure(figsize=(16, 9), facecolor="#101318")
def style(ax, t):
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6", labelsize=7); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
    ax.set_title(t, color="#e6e6e6", fontsize=9); ax.set_xlim(-1, 3); ax.set_ylim(-1.5, 2.2)
def draw_line(ax, L, col, lw=1.6, ls="-"):
    p, d = L; s = np.array([-10, 10]); ax.plot(p[0] + s*d[0], p[1] + s*d[1], color=col, lw=lw, ls=ls)
def dot(ax, x, col, mfc=None): ax.plot(x[0], x[1], "o", color=col, ms=5, mfc=mfc or col)
small = [("1: through p1 and p2", lambda ax: (draw_line(ax, F1, "#f5a623"), dot(ax, p1, "#4ecdc4"), dot(ax, p2, "#4ecdc4"))),
         ("2: p1 onto p2", lambda ax: (draw_line(ax, F2, "#f5a623"), dot(ax, p1, "#4ecdc4"), dot(ax, p2, "#c792ea"))),
         ("3: l1 onto l2 (two folds)", lambda ax: ([draw_line(ax, F, "#f5a623") for F in F3], draw_line(ax, l1, "#4ecdc4", 1.2, "--"), draw_line(ax, l2, "#c792ea", 1.2, "--"))),
         ("4: perpendicular to l1 via p1", lambda ax: (draw_line(ax, F4, "#f5a623"), draw_line(ax, l1, "#4ecdc4", 1.2, "--"), dot(ax, p1, "#4ecdc4"))),
         ("7: p onto l1, perpendicular to l2", lambda ax: (draw_line(ax, F7, "#f5a623"), draw_line(ax, l1, "#4ecdc4", 1.2, "--"), draw_line(ax, l2, "#c792ea", 1.2, "--"), dot(ax, p1, "#4ecdc4"), dot(ax, reflect(p1, F7), "#4ecdc4", "none")))]
for i, (t, fn) in enumerate(small):
    ax = fig.add_axes([0.02 + i*0.196, 0.56, 0.18, 0.38]); style(ax, t); fn(ax)
ax = fig.add_axes([0.03, 0.05, 0.28, 0.45]); style(ax, "5: through p2, p1 onto l1 (2, 1, 0 folds)")
for yl, col in ((0.4, "#f5a623"), (2.0, "#c792ea")):
    L = line((0, yl), (1, 0)); draw_line(ax, L, col, 1.0, "--")
    for F in ax5(q1, q2, L): draw_line(ax, F, col, 1.6); dot(ax, reflect(q1, F), col, "none")
draw_line(ax, line((0, 2.6), (1, 0)), "#ef5350", 1.0, "--")
th = np.linspace(0, 2*math.pi, 300); ax.plot(np.cos(th), 1 + np.sin(th), color="#3a3f47", lw=1)
dot(ax, q1, "#4ecdc4"); dot(ax, q2, "#e6e6e6"); ax.set_xlim(-2.2, 2.2); ax.set_ylim(-1.2, 3.0)
ax = fig.add_axes([0.35, 0.05, 0.3, 0.45]); style(ax, "6: three folds, each tangent to both parabolas")
a1, m1, a2, m2 = setups["three folds"]
for foc, dr, col in ((a1, m1, "#4ecdc4"), (a2, m2, "#c792ea")):
    s = np.linspace(-12, 12, 4001); Dp = dr[0] + s[:, None]*dr[1]; nrm = perp(dr[1])
    # parabola point over directrix point D: along the normal at t with |X - focus| = t
    w = foc - Dp; tt = np.sum(w*w, 1)/(2*np.dot(w, nrm)); X = Dp + tt[:, None]*nrm
    ax.plot(X[:, 0], X[:, 1], color=col, lw=1.2); draw_line(ax, dr, col, 1.0, "--"); dot(ax, foc, col)
for F, col in zip(sol6["three folds"], ("#f5a623", "#ef5350", "#e6e6e6")): draw_line(ax, F, col, 1.5)
ax.set_xlim(-4, 6); ax.set_ylim(-4, 5)
ax = fig.add_axes([0.69, 0.05, 0.29, 0.45]); style(ax, "heptagon from one axiom-6 fold")
k = np.arange(8); ax.plot(np.cos(2*math.pi*k/7), np.sin(2*math.pi*k/7), color="#f5a623", lw=2)
for v, col in zip(ys, ("#c792ea", "#4ecdc4", "#ef5350")):
    ax.axvline(v, color=col, lw=1, ls="--"); ax.plot(v, 0, "o", color=col, ms=5)
th = np.linspace(0, 2*math.pi, 300); ax.plot(np.cos(th), np.sin(th), color="#3a3f47", lw=1)
ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3)
fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
