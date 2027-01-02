"""The atriphtaloid: x^4 (x^2 + y^2) = (a x^2 - b)^2, a, b > 0.

MathWorld gives the sextic and its link (via Ferreol) to Haughton and
Townsend's idealized sea surface; 2dcurves glosses the name (atriptos,
without friction; thalassa, sea) and calls it a circular algebraic curve.
Both pages show the shapes only as images, so the explicit branches, the
asymptote, the extent, the oval condition 4a^3 > 27b and the circularity
check are our derivation, measured here.

Checks:
 1. branches: y = +-sqrt((a x^2 - b)^2 / x^4 - x^2) lies on the sextic,
    and the curve is symmetric in both axes
 2. circular: the degree-6 part x^4 (x^2 + y^2) vanishes at the circular
    points (1, +-i), the degree-4 part does not need to
 3. asymptote and extent: y -> infinity as x -> 0 (x = 0 is an asymptote),
    and real points need |a x^2 - b| >= |x|^3, so |x| stays below the
    largest root of x^3 = a x^2 - b or of x^3 = b - a x^2
 4. ovals: on x > 0 the x-axis is crossed where x^3 = |a x^2 - b|; that is
    3 times when 4a^3 > 27b (an oval beside the asymptotic branch) and once
    otherwise, matching the cubic's discriminant b(4a^3 - 27b); at
    4a^3 = 27b the oval is a single isolated point
 5. components: a grid sign count finds 2 pieces for x > 0 with the oval
    and 1 without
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

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="atriphtaloid.png")
args = ap.parse_args(); t0 = time.time()

def F(x, y, a, b): return x**4*(x*x + y*y) - (a*x*x - b)**2
def branch(x, a, b):
    y2 = (a*x*x - b)**2/x**4 - x*x; return np.where(y2 >= 0, np.sqrt(np.maximum(y2, 0)), np.nan)
params = [(1.0, 0.1), (1.0, 0.2), (1.5, 0.5), (1.0, 0.5)]

# 1. branches and symmetry
worst = 0.0
for a, b in params:
    x = np.linspace(0.02, 2, 200001); y = branch(x, a, b); m = ~np.isnan(y)
    worst = max(worst, float(np.max(np.abs(F(x[m], y[m], a, b))/(1 + x[m]**6 + y[m]**2*x[m]**4))))
xs, ys = np.random.default_rng(1).uniform(-2, 2, (2, 1000)); a, b = params[0]
sym = float(max(np.max(np.abs(F(xs, ys, a, b) - F(-xs, ys, a, b))), np.max(np.abs(F(xs, ys, a, b) - F(xs, -ys, a, b)))))
check(1, "branches", worst < 1e-14 and sym < 1e-13, f"explicit branches on the sextic to {worst:.0e} relative for {len(params)} (a, b); F(+-x, +-y) agree to {sym:.0e}")

# 2. circular points
def top(x, y): return x**4*(x*x + y*y)
def quartic_part(x, y, a): return -(a*x*x)**2
vals = [abs(top(1, 1j)), abs(top(1, -1j))]; q4 = abs(quartic_part(1, 1j, 1.0))
check(2, "circular", max(vals) == 0 and q4 > 0, f"degree-6 part at (1, i) and (1, -i): {vals} (the curve passes the circular points at infinity); degree-4 part there {q4:.1f}")

# 3. asymptote and extent
ok3 = True; msg3 = []
for a, b in [p_ for p_ in params if abs(4*p_[0]**3 - 27*p_[1]) > 1e-9]:      # the tangent case is check 4's
    yv = branch(np.array([1e-2, 1e-3, 1e-4]), a, b)
    r1 = np.roots([1, -a, 0, b]); r2 = np.roots([1, a, 0, -b])
    cand = [z.real for z in np.r_[r1, r2] if abs(z.imag) < 1e-12 and z.real > 0]; xmax = max(cand)
    x = np.linspace(1e-3, 3, 300001); y = branch(x, a, b); xr = float(x[~np.isnan(y)].max())
    ok3 &= np.all(np.diff(yv) > 0) and yv[-1] > 1e3 and abs(xr - xmax) < 2e-5
    msg3.append(f"(a, b) = ({a}, {b}): y(1e-4) = {yv[-1]:.0f}, last real x {xr:.5f} vs root {xmax:.5f}")
check(3, "asymptote and extent", ok3, "; ".join(msg3))

# 4. ovals and the discriminant
ok4 = True; msg4 = []
for a, b in params:
    x = np.linspace(1e-4, 3, 3000001) + 1.2345e-9; g = x**3 - np.abs(a*x*x - b)
    n = int(np.sum(np.sign(g[:-1]) != np.sign(g[1:]))); D = b*(4*a**3 - 27*b)
    want = 3 if D > 0 else 1; ok4 &= n == want
    msg4.append(f"(a, b) = ({a}, {b}): 4a^3 - 27b = {4*a**3 - 27*b:+.2f}, {n} crossing(s)")
# at 4a^3 = 27b the oval shrinks to one isolated point: (a, b) = (1.5, 0.5) at (1, 0)
h = 1e-6; gx = (F(1 + h, 0, 1.5, 0.5) - F(1 - h, 0, 1.5, 0.5))/(2*h); gy = (F(1, h, 1.5, 0.5) - F(1, -h, 1.5, 0.5))/(2*h)
ring = [F(1 + 0.01*math.cos(t), 0.01*math.sin(t), 1.5, 0.5) for t in np.linspace(0, 2*math.pi, 64)]
iso = F(1.0, 0.0, 1.5, 0.5) == 0 and math.hypot(gx, gy) < 1e-6 and (min(ring) > 0 or max(ring) < 0)
ok4 &= iso; msg4.append(f"(1.5, 0.5): F(1, 0) = 0 with zero gradient and one sign on a ring around it (an isolated point)")
check(4, "ovals", ok4, "; ".join(msg4))

# 5. connected pieces on x > 0 by a grid flood fill of the curve's cells
def pieces(a, b, n=700):
    xg = np.linspace(0.005, 1.8, n); yg = np.linspace(-3, 3, 2*n); X, Y = np.meshgrid(xg, yg)
    S = np.sign(F(X, Y, a, b)); cell = (S[:-1, :-1] != S[1:, :-1]) | (S[:-1, :-1] != S[:-1, 1:]) | (S[:-1, :-1] != S[1:, 1:])
    seen = np.zeros_like(cell); count = 0
    for i, j in zip(*np.where(cell)):
        if seen[i, j]: continue
        count += 1; stack = [(i, j)]; seen[i, j] = True
        while stack:
            u, v = stack.pop()
            for du in (-1, 0, 1):
                for dv in (-1, 0, 1):
                    p, q = u + du, v + dv
                    if 0 <= p < cell.shape[0] and 0 <= q < cell.shape[1] and cell[p, q] and not seen[p, q]:
                        seen[p, q] = True; stack.append((p, q))
    return count
pc = {ab: pieces(*ab) for ab in [(1.0, 0.1), (1.0, 0.5)]}
check(5, "components", pc[(1.0, 0.1)] == 2 and pc[(1.0, 0.5)] == 1,
      f"x > 0 grid pieces: (a, b) = (1, 0.1) -> {pc[(1.0, 0.1)]} (branch + oval), (1, 0.5) -> {pc[(1.0, 0.5)]}")

# 6. render
fig, axs = plt.subplots(1, 3, figsize=(16, 5.6), facecolor="#101318")
for ax in axs:
    ax.set_facecolor("#101318"); ax.tick_params(colors="#9aa0a6"); ax.set_aspect("equal")
    for sp in ax.spines.values(): sp.set_color("#3a3f47")
def draw(ax, a, b, col, lbl=None):
    xg = np.linspace(-2, 2, 1601); yg = np.linspace(-3, 3, 2401); X, Y = np.meshgrid(xg, yg)
    cs = ax.contour(X, Y, F(X, Y, a, b), levels=[0], colors=[col], linewidths=1.8)
    if lbl: ax.plot([], [], color=col, lw=1.8, label=lbl)
ax = axs[0]
draw(ax, 1.0, 0.1, "#f5a623", "a = 1, b = 0.1 (4a^3 > 27b)"); ax.axvline(0, color="#3a3f47", lw=0.8, ls="--")
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="lower left")
ax.set_xlim(-1.3, 1.3); ax.set_ylim(-3, 3); ax.set_title("ovals beside the asymptotic branches", color="#e6e6e6", fontsize=10)
ax = axs[1]
for (a, b), col in zip([(1.0, 0.05), (1.0, 0.13), (1.0, 0.148), (1.0, 0.3)], ("#4ecdc4", "#f5a623", "#c792ea", "#ef5350")):
    draw(ax, a, b, col, f"b = {b}" + ("  (4a^3 = 27b at 0.148)" if b == 0.148 else ""))
ax.legend(facecolor="#101318", edgecolor="#3a3f47", labelcolor="#e6e6e6", fontsize=8, loc="lower left")
ax.set_xlim(0, 1.3); ax.set_ylim(-1.6, 1.6); ax.set_title("the oval shrinks to a point and vanishes (a = 1)", color="#e6e6e6", fontsize=10)
ax = axs[2]
for k, b in enumerate(np.linspace(0.02, 0.6, 14)):
    draw(ax, 1.0, b, plt.cm.viridis(k/13))
ax.set_xlim(-1.3, 1.3); ax.set_ylim(-2.2, 2.2); ax.set_title("a = 1, b from 0.02 to 0.6", color="#e6e6e6", fontsize=10)
plt.tight_layout(); fig.savefig(args.out, dpi=100, facecolor="#101318")
img = plt.imread(args.out); std = float(np.std(img[..., :3]*255)); dt_ = time.time() - t0
check(6, "render", std > 15 and dt_ < 300, f"pixel std {std:.1f}, {dt_:.0f} s")
print(f"{NCHECK-fails}/{NCHECK} checks passed")
sys.exit(1 if fails else 0)
