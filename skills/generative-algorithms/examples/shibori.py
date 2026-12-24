"""Itajime shibori: fold the cloth, clamp shapes on the stack, let the dye soak in, then unfold.

Shibori is resist dyeing: bound, stitched, folded or clamped parts of the cloth keep the dye out. In itajime the
cloth is folded several times and pressed between boards, so unfolding gives a repeat of the board shape with
mirror symmetry at every fold (Wikipedia, Shibori). Here:

- a square cloth is accordion-folded into nx strips one way and ny the other, giving a stack of nx * ny layers
  (a triangle-wave map sends each cloth point to a point of the folded square; folding the x-folded packet along y
  reverses the layer order in every odd y strip);
- boards (a disc in the middle, quarter discs on the corners) clamp every layer;
- dye reaches the unclamped area of each layer at a rate that falls off with the layer's depth in the stack, and
  creeps (diffuses) sideways into the clamped area: c_t = D lap c + s_k (1 - c) outside the boards;
- the cloth is unfolded by looking every cloth point up in its layer, and drawn with an indigo colour.
Model and code are our own; it is a sketch of the look, not a dye-chemistry simulation.

Run: python3 shibori.py --out shibori.png      (numpy + matplotlib, about 5 s)
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="shibori.png")
args = ap.parse_args()

def fold(u, n):
    """Accordion fold of [0, n) into [0, 1): position in the folded strip and strip index (odd strips mirrored)."""
    k = np.minimum(np.floor(u).astype(int), n - 1); f = u - k
    return np.where(k % 2 == 0, f, 1 - f), k

def laplace_noflux(c):
    p = np.pad(c, [(0, 0)] * (c.ndim - 2) + [(1, 1), (1, 1)], mode="edge")
    return p[..., :-2, 1:-1] + p[..., 2:, 1:-1] + p[..., 1:-1, :-2] + p[..., 1:-1, 2:] - 4 * c

def soak(G, layers, board, D, s0, lam, steps, dt, saturate=True):
    """Dye in the folded stack: shape (layers, G, G). Exposed cells get dye at s_k, clamped cells only by diffusion."""
    depth = np.minimum(np.arange(layers), layers - 1 - np.arange(layers)).astype(float)
    s = (s0 * np.exp(-depth / lam))[:, None, None] * (~board)[None]
    c = np.zeros((layers, G, G))
    for _ in range(steps):
        c += dt * (D * laplace_noflux(c) + s * ((1 - c) if saturate else 1.0))
    return c, s

# 1. The fold map: every folded point is hit once per strip, odd strips are mirror images.
n = 4; u = np.linspace(0, n, 4001)[:-1]
f, k = fold(u, n)
mirror = np.allclose(f[k == 1], 1 - (u[k == 1] - 1), atol=1e-12) and np.allclose(f[k == 0], u[k == 0], atol=1e-12)
check(1, "accordion fold map", f.min() >= 0 and f.max() <= 1 and np.bincount(k).tolist() == [1000] * 4 and mirror,
      "4 strips of 1000 samples each land in [0, 1]; in odd strips the folded position runs backwards (a mirror)")

# 2. The diffusion step against the exact solution: dye held at 1 on one edge of a long strip, c = erfc(x / 2 sqrt(D t)).
D = 1.0; dt = 0.2; steps = 1500; L = 200
c = np.zeros(L)
for _ in range(steps):
    p = np.r_[1.0, c, c[-1]]; c = c + dt * D * (p[:-2] - 2 * c + p[2:])
x = np.arange(L) + 1.0; exact = np.array([math.erfc(xi / (2 * math.sqrt(D * steps * dt))) for xi in x])
err = np.abs(c - exact).max()
check(2, "explicit diffusion vs erfc", err < 0.01, f"t = {steps * dt:.0f}, D = 1, cells of 1: max error {err:.4f} against erfc(x / 2 sqrt(D t))")

G = 64; NX = NY = 3; layers = NX * NY
yy, xx = (np.mgrid[0:G, 0:G] + 0.5) / G
board = (np.hypot(xx - 0.5, yy - 0.5) < 0.22)
for cx, cy in ((0, 0), (1, 0), (0, 1), (1, 1)):
    board |= np.hypot(xx - cx, yy - cy) < 0.18
# 3. Mass balance with a linear source: total dye = sum of source x time.
c_lin, s_lin = soak(G, layers, board, D, 0.002, 2.5, 400, dt, saturate=False)
expect = s_lin.sum() * 400 * dt
check(3, "dye mass balance", abs(c_lin.sum() - expect) < 1e-9 * expect, f"total dye {c_lin.sum():.6f} = source x time {expect:.6f} (no-flux edges)")

DC = 0.12                                                  # creep under the boards is slow next to the soak
cst, _ = soak(G, layers, board, DC, 0.01, 2.5, 600, dt)
# 4. Creep under the board: the 50% line moves in by about 0.95 sqrt(D t) for a saturated edge.
lay0 = cst[0]; row = lay0[G // 2]                      # through the middle disc
inside = (xx[G // 2] > 0.5 - 0.22) & (xx[G // 2] < 0.5)
edge_val = row[np.where(inside)[0][0] - 1]
pen = np.sum(row[inside] > 0.5 * edge_val)
check(4, "dye creeps a short way under the boards", 0 < pen < 0.35 * inside.sum() and row[G // 2] < 0.05 * edge_val,
      f"on the outer layer the dye reaches half its edge value {pen} cells under the disc (radius {inside.sum()} cells); centre {row[G // 2] / edge_val:.3f} of the edge")
# 5. Outer layers take more dye than the middle of the stack.
mean_l = np.array([cst[k][~board].mean() for k in range(layers)])
check(5, "outer layers are darker", mean_l[0] > mean_l[layers // 2] and abs(mean_l[0] - mean_l[-1]) < 1e-12,
      "mean dye on the exposed area per layer: " + ", ".join(f"{m:.2f}" for m in mean_l))

# Unfold: cloth of NX x NY folded squares, each cloth pixel reads its layer.
R = 6                                                      # cloth pixels per folded cell
W = G * NX * R // 2
cu, cv = (np.mgrid[0:W, 0:W] + 0.5) / W * np.array([NY, NX])[:, None, None]
fy, ky = fold(cu, NY); fx, kx = fold(cv, NX)
def stack_layer(ky, kx, nx):
    """Fold the x strips first (layers in kx order), then fold that packet along y: odd y strips lie reversed."""
    return ky * nx + np.where(ky % 2 == 0, kx, nx - 1 - kx)
layer = stack_layer(ky, kx, NX)
gi = np.minimum((fy * G).astype(int), G - 1); gj = np.minimum((fx * G).astype(int), G - 1)
cloth = cst[layer, gi, gj]
# 6. Mirror symmetry at every fold line between strips at the same depth (the stack's two outer layers match).
c0 = cloth[:, :W // NX]; c1 = cloth[:, W // NX:2 * W // NX][:, ::-1]
sym_rows = np.abs(c0[: W // NY] - cloth[: W // NY, W // NX:2 * W // NX][:, ::-1] * (mean_l[0] / max(mean_l[1], 1e-12))).max()
pure = cloth.copy()
c_eq, _ = soak(G, layers, board, DC, 0.01, np.inf, 600, dt)   # no depth fall-off: every layer the same
cl_eq = c_eq[layer, gi, gj]
a_ = cl_eq[:, :W // NX]; b_ = cl_eq[:, W // NX:2 * W // NX][:, ::-1]
check(6, "unfolded cloth is mirror-symmetric at the folds", np.abs(a_ - b_).max() < 1e-12,
      f"with the same dye on every layer, strip 2 is strip 1 mirrored to {np.abs(a_ - b_).max():.1e}; with depth fall-off the strips differ by {np.abs(c0 - c1).max():.2f}")
# 7. Repeat count: one white motif per fold cell for the disc (plus merged corner motifs).
white = cl_eq < 0.25
from collections import deque
def components(mask):
    seen = np.zeros_like(mask); comps = 0
    for s in zip(*np.nonzero(mask)):
        if seen[s]: continue
        comps += 1; dq = deque([s]); seen[s] = True
        while dq:
            i, j = dq.popleft()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a2, b2 = i + di, j + dj
                if 0 <= a2 < W and 0 <= b2 < W and mask[a2, b2] and not seen[a2, b2]: seen[a2, b2] = True; dq.append((a2, b2))
    return comps
ncomp = components(white)
expect_c = NX * NY + (NX + 1) * (NY + 1)
check(7, "the board shape repeats once per folded square", ncomp == expect_c,
      f"{ncomp} white motifs = {NX * NY} discs + {(NX + 1) * (NY + 1)} corner motifs (corner quarters join across folds into whole discs)")
# 8. White share close to the board share (creep shrinks it a little).
share_board = board.mean(); share_white = white.mean()
check(8, "resisted area close to the board area", 0.6 * share_board < share_white <= share_board + 1e-9,
      f"boards cover {100 * share_board:.1f}% of the folded square; {100 * share_white:.1f}% of the cloth stays under 0.25 dye")

# Colour: indigo, reflectance falls with dye (Beer-Lambert-like with a per-channel strength).
def indigo(cmap):
    k = np.array([1.9, 1.4, 0.55])
    rgb = np.exp(-k[None, None] * 2.2 * cmap[..., None]) * np.array([0.97, 0.96, 0.92])
    return np.clip(rgb, 0, 1)
fig = plt.figure(figsize=(16, 9), facecolor="#f4f1ea")
ax = fig.add_axes([0.02, 0.52, 0.20, 0.40]); ax.imshow(board, cmap="Greys"); ax.set_title("boards on the folded square"); ax.axis("off")
ax = fig.add_axes([0.02, 0.06, 0.20, 0.40])
ax.plot(range(layers), mean_l, "o-", color="#1d3b6e"); ax.set_xlabel("layer in the stack"); ax.set_ylabel("mean dye, exposed area"); ax.set_title("outer layers soak up more"); ax.grid(alpha=0.3)
ax = fig.add_axes([0.25, 0.06, 0.36, 0.86]); ax.imshow(indigo(cloth)); ax.set_title(f"unfolded: {NX} x {NY} accordion folds, {layers} layers"); ax.axis("off")
for t in range(1, NX):
    ax.axvline(t * W / NX - 0.5, color="#ffffff30", lw=0.6)
for t in range(1, NY):
    ax.axhline(t * W / NY - 0.5, color="#ffffff30", lw=0.6)
ax = fig.add_axes([0.63, 0.06, 0.36, 0.86])
c2, _ = soak(G, 16, board | (np.abs(xx - yy) < 0.04) | (np.abs(xx + yy - 1) < 0.04), DC, 0.01, 1.5, 600, dt)
f2y, k2y = fold(cu * 4 / NY, 4); f2x, k2x = fold(cv * 4 / NX, 4)
cl2 = c2[stack_layer(k2y, k2x, 4), np.minimum((f2y * G).astype(int), G - 1), np.minimum((f2x * G).astype(int), G - 1)]
ax.imshow(indigo(cl2)); ax.set_title("4 x 4 folds, disc plus diagonal sticks, steeper depth fall-off"); ax.axis("off")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"{args.out}: pixel std {sd:.1f}")
check(10, "runs quickly", time.time() - T0 < 120, f"{time.time() - T0:.1f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
