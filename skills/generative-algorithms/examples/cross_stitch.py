"""Picture to cross-stitch chart: few colours, clean blocks, outlines, a symbol chart and a floss key.

Steps
1. Shrink the picture to the stitch grid (area average in linear light), one stitch per cell.
2. Pick the palette with k-means in CIELAB (Lloyd's algorithm, k-means++ start). Distances: CIE76 for
   clustering, CIE94 with the textile weighting kL = 2 (as Setiabudi et al. 2016 use for thread matching)
   when assigning, so lightness differences count half.
3. Clean "confetti": a stitch with no 4-neighbour of its colour is a lone cross that costs a thread start
   and end. Recolour it to the neighbouring colour nearest to it, repeat until none are left.
4. Optional Floyd-Steinberg dithering in Lab, to show the trade: smoother gradients from a distance,
   many more lone stitches up close.
5. Backstitch: cell edges between two colours that differ by more than a threshold become outline segments.
6. Chart: one symbol per colour, grid lines every 10 stitches, bold centre lines; key with stitch counts;
   finished size = stitches / fabric count.

Our palette is chosen from the picture; snapping to a real thread range (DMC, Anchor) needs that brand's
colour table, which we do not ship.

Run: python3 cross_stitch.py --out cross_stitch.png      (numpy + matplotlib + Pillow, about 3 s)
"""
import argparse, os, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--out", default="cross_stitch.png")
ap.add_argument("--image", default=os.path.join(HERE, "..", "..", "..", "gallery", "threejs", "progressive-accumulation.png"))
ap.add_argument("--w", type=int, default=80)
ap.add_argument("--colours", type=int, default=12)
args = ap.parse_args()

# ---------------------------------------------------------------- colour
def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
WHITE = M @ np.ones(3)
def f_lab(t):
    d = 6 / 29
    return np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4 / 29)
def f_inv(t):
    d = 6 / 29
    return np.where(t > d, t ** 3, 3 * d * d * (t - 4 / 29))
def to_lab(rgb):
    xyz = srgb_to_lin(rgb) @ M.T / WHITE
    fx, fy, fz = f_lab(xyz[..., 0]), f_lab(xyz[..., 1]), f_lab(xyz[..., 2])
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)
def from_lab(lab):
    fy = (lab[..., 0] + 16) / 116; fx = fy + lab[..., 1] / 500; fz = fy - lab[..., 2] / 200
    xyz = np.stack([f_inv(fx), f_inv(fy), f_inv(fz)], -1) * WHITE
    return lin_to_srgb(xyz @ np.linalg.inv(M).T)
def de76(a, b):
    return np.sqrt(((a - b) ** 2).sum(-1))
def de94(ref, x, kL=2.0, K1=0.048, K2=0.014):
    """CIE94 with textile weights (kL = 2, K1 = 0.048, K2 = 0.014). ref is the reference (palette) colour."""
    dL = ref[..., 0] - x[..., 0]
    C1 = np.hypot(ref[..., 1], ref[..., 2]); C2 = np.hypot(x[..., 1], x[..., 2])
    dC = C1 - C2
    dH2 = np.maximum((ref[..., 1] - x[..., 1]) ** 2 + (ref[..., 2] - x[..., 2]) ** 2 - dC ** 2, 0)
    return np.sqrt((dL / kL) ** 2 + (dC / (1 + K1 * C1)) ** 2 + dH2 / (1 + K2 * C1) ** 2)

# ---------------------------------------------------------------- grid
def to_grid(path, w):
    im = Image.open(path).convert("RGB")
    h = round(w * im.height / im.width)
    a = np.asarray(im).astype(float) / 255
    lin = srgb_to_lin(a)
    H0, W0 = a.shape[:2]
    ys = np.linspace(0, H0, h + 1).astype(int); xs = np.linspace(0, W0, w + 1).astype(int)
    g = np.array([[lin[ys[i]:ys[i + 1], xs[j]:xs[j + 1]].mean((0, 1)) for j in range(w)] for i in range(h)])
    return lin_to_srgb(g)

def kmeans(lab, k, rng, iters=40):
    X = lab.reshape(-1, 3)
    C = [X[rng.integers(len(X))]]
    for _ in range(k - 1):                                    # k-means++ start
        d2 = np.min([((X - c) ** 2).sum(1) for c in C], 0)
        C.append(X[rng.choice(len(X), p=d2 / d2.sum())])
    C = np.array(C); hist = []
    for _ in range(iters):
        d = ((X[:, None] - C[None]) ** 2).sum(-1)
        lab_ = d.argmin(1)
        hist.append(d.min(1).mean())                          # mean squared distance: Lloyd never raises it
        for j in range(k):
            if np.any(lab_ == j):
                C[j] = X[lab_ == j].mean(0)
    return C, np.array(hist)

def assign(lab, pal, metric="94"):
    d = de94(pal[None, None], lab[:, :, None]) if metric == "94" else de76(pal[None, None], lab[:, :, None])
    return d.argmin(-1)

def lone(idx):
    P = np.pad(idx, 1, constant_values=-1)
    same = (P[:-2, 1:-1] == idx) | (P[2:, 1:-1] == idx) | (P[1:-1, :-2] == idx) | (P[1:-1, 2:] == idx)
    return ~same

def clean_confetti(idx, lab, pal, max_rounds=10):
    idx = idx.copy(); H, W = idx.shape
    for r in range(max_rounds):
        L = lone(idx)
        if not L.any():
            return idx, r
        for y, x in zip(*np.nonzero(L)):
            nb = [idx[yy, xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if 0 <= yy < H and 0 <= xx < W]
            nb = np.unique(nb)
            idx[y, x] = nb[np.argmin(de94(pal[nb], lab[y, x][None]))]
    return idx, max_rounds

def dither(lab, pal):
    H, W, _ = lab.shape
    e = lab.copy(); idx = np.zeros((H, W), int)
    for y in range(H):
        for x in range(W):
            j = int(np.argmin(de76(pal, e[y, x]))); idx[y, x] = j
            err = e[y, x] - pal[j]
            for dy, dx, wgt in ((0, 1, 7), (1, -1, 3), (1, 0, 5), (1, 1, 1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W:
                    e[yy, xx] += err * wgt / 16
    return idx

def backstitch(idx, pal, thr):
    """Edges (as unit segments on the cell grid) between cells whose colours differ by more than thr (CIE76)."""
    segs = []
    dv = de76(pal[idx[:, :-1]], pal[idx[:, 1:]]) > thr          # vertical edges between columns x and x + 1
    for y, x in zip(*np.nonzero(dv)):
        segs.append(((x + 1, y), (x + 1, y + 1)))
    dh = de76(pal[idx[:-1]], pal[idx[1:]]) > thr                 # horizontal edges between rows
    for y, x in zip(*np.nonzero(dh)):
        segs.append(((x, y + 1), (x + 1, y + 1)))
    return segs

def chains(segs):
    """Number of connected polylines the segments form (union-find on endpoints)."""
    par = {}
    def find(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for a, b in segs:
        par[find(a)] = find(b)
    return len({find(a) for a, _ in segs})

# ---------------------------------------------------------------- run
rng = np.random.default_rng(5)
src = to_grid(args.image, args.w)
H, W = src.shape[:2]
lab = to_lab(src)

# 1. Lab conversion: white is L 100, a b 0; round trip back to sRGB is exact.
rt = np.abs(from_lab(lab) - src).max()
wl = to_lab(np.ones(3))
check(1, "CIELAB conversion", rt < 1e-9 and abs(wl[0] - 100) < 1e-9 and np.abs(wl[1:]).max() < 1e-9,
      f"round trip error {rt:.1e}; white = ({wl[0]:.4f}, {wl[1]:.1e}, {wl[2]:.1e})")

# 2. CIE94 textile: a pure lightness difference counts half; chroma and hue differences shrink with chroma.
a = np.array([50.0, 40.0, 0.0]); b = np.array([60.0, 40.0, 0.0]); c = np.array([50.0, 40.0, 10.0])
d_light = de94(a, b); d_hue_lo = de94(np.array([50.0, 5.0, 0.0]), np.array([50.0, 5.0, 10.0]))
check(2, "CIE94 textile weighting", abs(d_light - 5) < 1e-12 and de94(a, c) < de76(a, c) and de94(a, c) < d_hue_lo,
      f"dL 10 -> {d_light:.3f}; a hue step of 10 at chroma 40 -> {de94(a, c):.2f}, at chroma 5 -> {d_hue_lo:.2f} (CIE76 10)")

# 3. k-means: the mean distance never rises over Lloyd iterations.
pal, hist = kmeans(lab, args.colours, rng)
check(3, "k-means in Lab converges", np.all(np.diff(hist) <= 1e-9), f"{args.colours} colours, mean squared dE {hist[0]:.2f} -> {hist[-1]:.2f} "
      f"over {len(hist)} iterations, never rising (the mean unsquared dE can tick up; Lloyd only guarantees the squares)")

# 4. More colours, less error.
errs = {}
for k in (6, 12, 24):
    p, _ = kmeans(lab, k, np.random.default_rng(k))
    errs[k] = de76(p[assign(lab, p, "76")], lab).mean()
check(4, "error falls with palette size", errs[6] > errs[12] > errs[24],
      "mean dE76 per stitch: " + ", ".join(f"{k} colours {v:.2f}" for k, v in errs.items()))

idx94 = assign(lab, pal, "94"); idx76 = assign(lab, pal, "76")
n_lone = int(lone(idx94).sum())
clean, rounds = clean_confetti(idx94, lab, pal)
e_before = de76(pal[idx94], lab).mean(); e_after = de76(pal[clean], lab).mean()

# 5. Confetti cleanup: no lone stitches left, at a small cost in colour error.
check(5, "lone stitches removed", lone(clean).sum() == 0 and e_after - e_before < 1.0,
      f"{n_lone} lone stitches -> 0 in {rounds} rounds; mean dE76 {e_before:.2f} -> {e_after:.2f}")

# 6. Dithering: closer from a distance (3x3 blur in linear light), but far more lone stitches.
dith = dither(lab, pal)
def far_err(idx):
    g = srgb_to_lin(from_lab(pal[idx])); s = srgb_to_lin(src)
    k = np.ones(3) / 3
    blur = lambda z: np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 0, np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, z))
    return de76(to_lab(lin_to_srgb(blur(g))), to_lab(lin_to_srgb(blur(s))))[2:-2, 2:-2].mean()
fd, fc = far_err(dith), far_err(clean)
ld = int(lone(dith).sum())
check(6, "dithering trades lone stitches for smoothness", fd < fc and ld > 5 * max(n_lone, 1),
      f"error after a 3x3 blur {fd:.2f} dithered vs {fc:.2f} cleaned; lone stitches {ld} vs {n_lone} before cleanup")

# 7. CIE94 (kL 2) assignment moves stitches toward hue matches: it differs from CIE76 on some cells,
# and its lightness error is larger while its chroma-hue error is smaller.
diff = (idx94 != idx76).mean()
dl94 = np.abs(pal[idx94][..., 0] - lab[..., 0]).mean(); dl76 = np.abs(pal[idx76][..., 0] - lab[..., 0]).mean()
dab94 = de76(pal[idx94][..., 1:], lab[..., 1:]).mean(); dab76 = de76(pal[idx76][..., 1:], lab[..., 1:]).mean()
check(7, "CIE94 textile vs CIE76 assignment", diff > 0 and dl94 >= dl76 and dab94 <= dab76,
      f"{diff * 100:.1f}% of stitches differ; lightness error {dl94:.2f} vs {dl76:.2f}, a-b error {dab94:.2f} vs {dab76:.2f}")

# 8. Key: counts add up; finished size by fabric count (the cross-stitched.com 100 x 150 example included).
counts = np.bincount(clean.ravel(), minlength=args.colours)
size14 = (W / 14, H / 14)
ex = [(100 / c, 150 / c) for c in (14, 16, 18)]
check(8, "floss key and finished size", counts.sum() == W * H and abs(ex[0][0] - 7.1) < 0.05 and abs(ex[2][1] - 8.3) < 0.05,
      f"{counts.sum()} stitches = {W} x {H}; {W} x {H} on 14-count = {size14[0]:.2f} x {size14[1]:.2f} in; "
      f"100 x 150 = " + ", ".join(f"{a_:.1f} x {b_:.1f}" for a_, b_ in ex) + " in on 14 / 16 / 18-count")

# 9. Backstitch: only edges between clearly different colours, joined into few long lines.
segs = backstitch(clean, pal, 25.0)
all_edges = int((clean[:, :-1] != clean[:, 1:]).sum() + (clean[:-1] != clean[1:]).sum())
nch = chains(segs)
check(9, "backstitch outlines", 0 < len(segs) < all_edges and nch < len(segs) / 4,
      f"{len(segs)} of {all_edges} colour-change edges exceed dE 25, joined into {nch} lines")

# ---------------------------------------------------------------- render
SYM = list("+x*o#%@&=s/\\v^<>ABCDEFGHJKLMNPQRSTUVWXYZ")
fig = plt.figure(figsize=(16, 9.6), facecolor="#f4efe6")
gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.25])
ax0 = fig.add_subplot(gs[0, 0]); ax1 = fig.add_subplot(gs[0, 1]); ax2 = fig.add_subplot(gs[1, 0])
ax3 = fig.add_subplot(gs[1, 1]); axc = fig.add_subplot(gs[:, 2])
def show(a, img, t):
    a.imshow(img, interpolation="nearest"); a.set_title(t, fontsize=10); a.set_xticks([]); a.set_yticks([])
show(ax0, src, f"source shrunk to {W} x {H} stitches")
show(ax1, from_lab(pal[idx94]), f"{args.colours} colours (k-means, CIE94 textile): {n_lone} lone stitches")
stitched = from_lab(pal[clean])
show(ax2, stitched, f"cleaned, with backstitch: {len(segs)} segments")
for (x0, y0), (x1, y1) in segs:
    ax2.plot([x0 - 0.5, x1 - 0.5], [y0 - 0.5, y1 - 0.5], color="#111", lw=0.7)
show(ax3, from_lab(pal[dith]), f"Floyd-Steinberg in Lab: {ld} lone stitches")
# chart: a 30 x 24 window around the white sphere, with symbols, grid every 10, key with counts
y0, x0 = H // 2 - 2, W // 2 - 22
win = clean[y0:y0 + 24, x0:x0 + 30]
axc.imshow(np.clip(from_lab(pal[win]) * 0.35 + 0.65, 0, 1), interpolation="nearest")
for (yy, xx), v in np.ndenumerate(win):
    L = pal[v][0]
    axc.text(xx, yy, SYM[v], ha="center", va="center", fontsize=8, family="monospace", color="#222")
for i in range(0, 31):
    axc.axvline(i - 0.5, color="#555" if (x0 + i) % 10 == 0 else "#bbb", lw=1.4 if (x0 + i) % 10 == 0 else 0.4)
for i in range(0, 25):
    axc.axhline(i - 0.5, color="#555" if (y0 + i) % 10 == 0 else "#bbb", lw=1.4 if (y0 + i) % 10 == 0 else 0.4)
axc.axvline(W // 2 - x0 - 0.5, color="#c0392b", lw=1.6); axc.axhline(H // 2 - y0 - 0.5, color="#c0392b", lw=1.6)
axc.set_xticks([]); axc.set_yticks([])
axc.set_title(f"chart window (stitches {x0}-{x0 + 29}, rows {y0}-{y0 + 23}); red = centre lines", fontsize=10)
order = np.argsort(-counts)
key = "  ".join(f"{SYM[j]} {counts[j]}" for j in order)
axc.text(0.0, -0.13, "key (symbol, stitches): " + key, transform=axc.transAxes, fontsize=8.5, family="monospace", va="top", wrap=True)
for i, j in enumerate(order):
    axc.add_patch(plt.Rectangle((i * 2.5 - 0.5, 24.2), 2.0, 1.0, color=np.clip(from_lab(pal[j]), 0, 1), clip_on=False))
    axc.text(i * 2.5 + 0.5, 25.9, SYM[j], ha="center", va="top", fontsize=8, family="monospace", clip_on=False)
fig.tight_layout()
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
img = plt.imread(args.out)[..., :3]
std = float(img.std() * 255)
check(10, "render is not blank", std > 15, f"{args.out}, pixel std {std:.1f}, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
