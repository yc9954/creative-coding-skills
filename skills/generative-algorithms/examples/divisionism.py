"""Divisionist pointillism: paint with a few pure colours as separate dots and let the eye do the mixing.

Seurat and Signac (1886) put small dots of unmixed colour side by side; the viewer's eye blends them into
fuller tones (Wikipedia, Pointillism, which also compares it to CMYK halftones and RGB screens). To make that
work in code:

- the dots are blue-noise (Poisson-disc) points, each painted with ONE colour from a small pure palette;
- the eye averages light, so mixing is done in linear RGB, not on sRGB numbers;
- colours are chosen by error diffusion over the dots: visit the dots in a random order, give each the palette
  colour nearest to (target + carried error), and pass the error on to its unvisited neighbours.
Compared with giving every dot its nearest palette colour, the blurred (seen from afar) picture gets much closer to
the target. Code is our own.

Run: python3 divisionism.py --out divisionism.png      (numpy + matplotlib, about 5 s)
"""
import argparse, sys, time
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
ap.add_argument("--out", default="divisionism.png")
args = ap.parse_args()
rng = np.random.default_rng(5)

def to_lin(s): return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
def to_srgb(l): return np.where(l <= 0.0031308, 12.92 * l, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
def lab(srgb):
    c = to_lin(np.clip(srgb, 0, 1))
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

# Target: a riverside afternoon (procedural): sky gradient, water, grass bank, a tree and a figure.
H, W = 240, 320
y, x = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
img = np.zeros((H, W, 3))
img[:] = np.stack([0.55 + 0.3 * y, 0.70 + 0.15 * y, 0.95 - 0.1 * y], -1)               # sky
water = y > 0.45
img[water] = (np.stack([0.25 + 0.15 * np.sin(x * 40 + y * 9), 0.45 + 0.1 * np.sin(x * 37), 0.65 + 0.1 * np.cos(x * 23)], -1))[water]
bank = y > 0.62 + 0.08 * np.sin(x * 5)
img[bank] = (np.stack([0.35 + 0.2 * x, 0.62 - 0.15 * y, 0.22 + 0.05 * x], -1))[bank]
tree = (np.hypot((x - 0.78) * 1.3, y - 0.30) < 0.20)
img[tree] = (np.stack([0.15 + 0.25 * (0.3 - (y - 0.3)), 0.40 + 0.2 * x, 0.18 + 0 * x], -1))[tree]
trunk = (np.abs(x - 0.78) < 0.012) & (y > 0.45) & (y < 0.7)
img[trunk] = (0.30, 0.20, 0.12)
fig_ = (np.hypot((x - 0.3) * 2.5, y - 0.56) < 0.05) | ((np.abs(x - 0.3) < 0.012) & (y > 0.6) & (y < 0.72))
img[fig_] = (0.85, 0.30, 0.25)
sun = np.hypot((x - 0.2) * 1.3, y - 0.15) < 0.06
img[sun] = (1.0, 0.92, 0.6)
img = np.clip(img, 0, 1)

# Palette: pure, saturated pigments plus white (Seurat-like: no greys or browns).
PAL = np.array([[0.98, 0.97, 0.92], [0.95, 0.85, 0.15], [0.95, 0.50, 0.10], [0.85, 0.15, 0.15], [0.75, 0.20, 0.55],
                [0.30, 0.25, 0.75], [0.10, 0.35, 0.80], [0.15, 0.60, 0.80], [0.15, 0.55, 0.25], [0.40, 0.70, 0.20],
                [0.10, 0.12, 0.30]])
PAL_L = to_lin(PAL)

# Dots: Poisson-disc (Bridson) in pixel units.
def poisson(w, h, r, k=20):
    cell = r / np.sqrt(2); gw, gh = int(np.ceil(w / cell)), int(np.ceil(h / cell))
    grid = -np.ones((gh, gw), int); pts = []; active = []
    p0 = np.array([w / 2, h / 2]); pts.append(p0); active.append(0); grid[int(p0[1] / cell), int(p0[0] / cell)] = 0
    while active:
        i = active[rng.integers(len(active))]; found = False
        for _ in range(k):
            a = rng.uniform(0, 2 * np.pi); d = rng.uniform(r, 2 * r)
            q = pts[i] + d * np.array([np.cos(a), np.sin(a)])
            if not (0 <= q[0] < w and 0 <= q[1] < h): continue
            gx, gy = int(q[0] / cell), int(q[1] / cell); ok = True
            for yy_ in range(max(gy - 2, 0), min(gy + 3, gh)):
                for xx_ in range(max(gx - 2, 0), min(gx + 3, gw)):
                    j = grid[yy_, xx_]
                    if j >= 0 and np.sum((pts[j] - q) ** 2) < r * r: ok = False; break
                if not ok: break
            if ok:
                pts.append(q); grid[gy, gx] = len(pts) - 1; active.append(len(pts) - 1); found = True; break
        if not found: active.remove(i)
    return np.array(pts)
R = 2.6
P = poisson(W, H, R)
# 1. Blue-noise spacing.
def min_dist(P):
    cell = R; keys = {}
    for i, p in enumerate(P): keys.setdefault((int(p[0] // cell), int(p[1] // cell)), []).append(i)
    m = np.inf
    for (gx, gy), ids in keys.items():
        nb = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in keys.get((gx + dx, gy + dy), [])]
        for i in ids:
            d = np.sqrt(((P[nb] - P[i]) ** 2).sum(1)); d = d[d > 0]
            if len(d): m = min(m, d.min())
    return m
md = min_dist(P)
check(1, "Poisson-disc dots", md >= R - 1e-9 and len(P) > 0.6 * W * H / (np.pi * R * R) * 0.9,
      f"{len(P)} dots, closest pair {md:.3f} px (radius {R}); about {len(P) / (W * H) * 100:.1f} dots per 100 px")

tgt = to_lin(img[np.clip(P[:, 1].astype(int), 0, H - 1), np.clip(P[:, 0].astype(int), 0, W - 1)])
# neighbour lists (within 2.5 R)
cellk = {}
for i, p in enumerate(P): cellk.setdefault((int(p[0] // (2.5 * R)), int(p[1] // (2.5 * R))), []).append(i)
nbrs = []
for i, p in enumerate(P):
    gx, gy = int(p[0] // (2.5 * R)), int(p[1] // (2.5 * R))
    cand = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in cellk.get((gx + dx, gy + dy), []) if j != i]
    cand = [j for j in cand if np.sum((P[j] - p) ** 2) < (2.5 * R) ** 2]
    nbrs.append(cand)

def nearest(c):
    return int(np.argmin(((PAL_L - c) ** 2).sum(1)))
naive = np.array([nearest(c) for c in tgt])
order = rng.permutation(len(P)); done = np.zeros(len(P), bool); err = np.zeros_like(tgt); choice = np.zeros(len(P), int)
for i in order:
    want = tgt[i] + err[i]
    k = nearest(np.clip(want, -0.2, 1.2)); choice[i] = k; done[i] = True
    e = want - PAL_L[k]
    rest = [j for j in nbrs[i] if not done[j]]
    if rest:
        w = np.array([1 / np.sum((P[j] - P[i]) ** 2) for j in rest]); w /= w.sum()
        for j, wj in zip(rest, w): err[j] += wj * e

def render(choice, scale=3):
    Hs, Ws = H * scale, W * scale
    out = np.zeros((Hs, Ws, 3)) + to_lin(np.array([0.93, 0.90, 0.82]))    # canvas
    yy_, xx_ = np.mgrid[0:Hs, 0:Ws] / scale
    # nearest dot per pixel within radius R*0.62 (dots don't overlap; canvas shows between)
    for (cx, cy), k in zip(P, choice):
        y0, y1 = int(max((cy - R) * scale, 0)), int(min((cy + R) * scale + 1, Hs)); x0, x1 = int(max((cx - R) * scale, 0)), int(min((cx + R) * scale + 1, Ws))
        m = (yy_[y0:y1, x0:x1] - cy) ** 2 + (xx_[y0:y1, x0:x1] - cx) ** 2 < (0.62 * R) ** 2
        out[y0:y1, x0:x1][m] = PAL_L[k]
    return out
def blur(a, sigma):
    if sigma <= 0: return a
    r = int(3 * sigma); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma ** 2)); k /= k.sum()
    b = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="edge"), k, mode="valid"), 0, a)
    return np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="edge"), k, mode="valid"), 1, b)

# Render with no canvas gaps for the colour test: Voronoi-like fill (every pixel takes its nearest dot).
gy, gx = np.mgrid[0:H, 0:W] + 0.5
idx = np.zeros((H, W), int); best = np.full((H, W), np.inf)
for i, (cx, cy) in enumerate(P):
    y0, y1 = int(max(cy - 2 * R, 0)), int(min(cy + 2 * R + 1, H)); x0, x1 = int(max(cx - 2 * R, 0)), int(min(cx + 2 * R + 1, W))
    d = (gy[y0:y1, x0:x1] - cy) ** 2 + (gx[y0:y1, x0:x1] - cx) ** 2
    m = d < best[y0:y1, x0:x1]; best[y0:y1, x0:x1][m] = d[m]; idx[y0:y1, x0:x1][m] = i
tgt_lin = to_lin(img)
def seen_error(choice, sigma):
    lin = PAL_L[choice][idx]
    a = to_srgb(np.stack([blur(lin[..., c], sigma) for c in range(3)], -1)); b = to_srgb(np.stack([blur(tgt_lin[..., c], sigma) for c in range(3)], -1))
    return float(np.linalg.norm(lab(np.clip(a, 0, 1)) - lab(np.clip(b, 0, 1)), axis=-1).mean())

# 2. Every dot is one pure palette colour.
check(2, "every dot is a pure palette colour", set(np.unique(choice)) <= set(range(len(PAL))),
      f"{len(np.unique(choice))} of {len(PAL)} palette colours used; dot counts {np.bincount(choice, minlength=len(PAL)).tolist()}")
# 3. The eye mixes light: averaging in sRGB numbers is wrong by several Delta E for a red/blue mix.
red, blue = PAL[3], PAL[6]
lin_mix = to_srgb((to_lin(red) + to_lin(blue)) / 2); srgb_mix = (red + blue) / 2
dE = float(np.linalg.norm(lab(lin_mix) - lab(srgb_mix)))
check(3, "optical mixing happens in linear light", dE > 3,
      f"a 50/50 red-blue dot field seen from afar: linear-light average vs sRGB-number average differ by Delta E {dE:.1f} (the sRGB one is too dark)")
# 4. Error diffusion over dots beats nearest colour per dot, seen from a distance.
e_naive = seen_error(naive, 4.0); e_ed = seen_error(choice, 4.0)
check(4, "error diffusion beats nearest-colour dots", e_ed < 0.6 * e_naive,
      f"mean Delta E after a 4 px blur: {e_ed:.2f} with error diffusion vs {e_naive:.2f} with each dot's nearest colour")
# 5. The further away, the better the mix (larger blur, smaller error).
es = [seen_error(choice, s) for s in (1.0, 2.0, 4.0, 8.0)]
check(5, "mixing improves with viewing distance", all(a_ > b_ for a_, b_ in zip(es, es[1:])),
      "mean Delta E at blur 1 / 2 / 4 / 8 px: " + " / ".join(f"{v:.2f}" for v in es))
# 6. Error diffusion keeps the local average: mean linear colour of all dots vs targets.
mean_err = np.abs(PAL_L[choice].mean(0) - tgt.mean(0)).max(); mean_naive = np.abs(PAL_L[naive].mean(0) - tgt.mean(0)).max()
check(6, "mean colour is mostly preserved", mean_err < 0.3 * mean_naive,
      f"largest channel error of the mean linear colour {mean_err:.4f} vs {mean_naive:.4f} for nearest-colour dots; the rest is error that "
      f"the last dots of each neighbourhood have nowhere to pass, and sky colours just outside the palette's gamut")
# 7. Flat test patch: a mid green made from the palette alone is matched as a mixture of several colours.
patch = np.array([0.45, 0.55, 0.40]); pl = to_lin(patch)
ch = []; e = np.zeros(3)
for _ in range(400):
    k = nearest(pl + e); ch.append(k); e = pl + e - PAL_L[k]
mix = PAL_L[ch].mean(0)
check(7, "a colour not in the palette comes out as a mixture", len(set(ch)) >= 2 and float(np.linalg.norm(lab(to_srgb(mix)) - lab(patch))) < 2.0,
      f"sage green {patch.tolist()} from {len(set(ch))} pure colours ({sorted(set(ch))}); mixed result Delta E {float(np.linalg.norm(lab(to_srgb(mix)) - lab(patch))):.2f}")
# 8. Canvas between the dots lightens the picture (Wikipedia: pointillist colours often seem brighter).
paint = render(choice, scale=2)
cover = np.mean(np.any(paint != to_lin(np.array([0.93, 0.90, 0.82])), axis=-1))
lum_dots = float((PAL_L[choice] @ np.array([0.2126, 0.7152, 0.0722])).mean()); lum_paint = float((paint @ np.array([0.2126, 0.7152, 0.0722])).mean())
check(8, "canvas showing between dots raises brightness", lum_paint > lum_dots and 0.4 < cover < 0.9,
      f"dots cover {100 * cover:.0f}% of the canvas; mean luminance {lum_paint:.3f} with canvas gaps vs {lum_dots:.3f} for the dots alone")

fig = plt.figure(figsize=(16, 9), facecolor="#f4f1ea")
ax = fig.add_axes([0.01, 0.52, 0.24, 0.42]); ax.imshow(img); ax.set_title("target"); ax.axis("off")
ax = fig.add_axes([0.01, 0.05, 0.24, 0.40]); ax.imshow(np.clip(to_srgb(blur3 := np.stack([blur(PAL_L[choice][idx][..., c], 4) for c in range(3)], -1)), 0, 1))
ax.set_title(f"seen from afar (4 px blur): Delta E {e_ed:.1f}"); ax.axis("off")
ax = fig.add_axes([0.27, 0.05, 0.50, 0.89]); ax.imshow(np.clip(to_srgb(paint), 0, 1)); ax.set_title(f"{len(P)} dots, {len(PAL)} pure colours, error diffusion in linear light"); ax.axis("off")
ax = fig.add_axes([0.79, 0.55, 0.20, 0.38]); ax.imshow(np.clip(to_srgb(render(naive, scale=2))[120:300, 220:400], 0, 1)); ax.set_title(f"nearest colour per dot (Delta E {e_naive:.1f})"); ax.axis("off")
ax = fig.add_axes([0.80, 0.08, 0.18, 0.36]); ax.imshow(PAL[None]); ax.set_title("palette"); ax.axis("off")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"{args.out}: pixel std {sd:.1f}")
check(10, "runs in reasonable time", time.time() - T0 < 180, f"{time.time() - T0:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
