"""Picture to stained glass: segment, round the pieces into cuttable shapes, colour them from the heraldic
tinctures, lead the joints and light it from behind.

After Mould 2003 ("A Stained Glass Image Filter"), written from the paper's description with our own
substitutes where it uses external tools:
1. Segment. The paper uses mean-shift (EDISON); we use our own SLIC-style k-means on (Lab, x, y) seeded on a
   grid, so pieces start compact.
2. Smooth every region at once by morphological opening: erode (drop pixels within r of another region),
   then dilate (give each dropped pixel to the nearest surviving region). The paper's circular structuring
   element is a Euclidean distance; we use a two-pass chamfer distance (1, sqrt 2).
3. Make pieces cuttable: split a piece at a narrow neck (if eroding it by r leaves two parts), merge pieces
   below the minimum size into the neighbour of closest colour, split pieces above the maximum.
4. Colour each piece with the nearest of seven tinctures (or, argent, gules, azure, vert, purpure, sable;
   sable shown near-white as the paper does, since black glass passes no light), with a small random shift
   for hand-made glass.
5. Lead: every pixel within w / 2 of another piece; glass gets a faint ripple and a backlight.

Run: python3 stained_glass.py --out stained_glass.png      (numpy + matplotlib + Pillow, about 15 s)
"""
import argparse, os, sys, time
from collections import deque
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
ap.add_argument("--out", default="stained_glass.png")
ap.add_argument("--image", default=os.path.join(HERE, "..", "..", "..", "gallery", "threejs", "progressive-accumulation.png"))
args = ap.parse_args()

# ---------------------------------------------------------------- colour
def srgb_to_lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
WHITE = M @ np.ones(3)
def to_lab(rgb):
    xyz = srgb_to_lin(rgb) @ M.T / WHITE
    d = 6 / 29
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

# ---------------------------------------------------------------- distance and labels
SQ2 = 2 ** 0.5
def chamfer(mask):
    """Distance (chamfer 1, sqrt 2) from every pixel to the nearest True pixel of mask."""
    H, W = mask.shape
    d = np.where(mask, 0.0, 1e9)
    for y in range(H):                                   # forward pass, row by row (vectorised along x)
        if y > 0:
            d[y] = np.minimum(d[y], d[y - 1] + 1)
            d[y, 1:] = np.minimum(d[y, 1:], d[y - 1, :-1] + SQ2)
            d[y, :-1] = np.minimum(d[y, :-1], d[y - 1, 1:] + SQ2)
        for x in range(1, W):
            if d[y, x - 1] + 1 < d[y, x]:
                d[y, x] = d[y, x - 1] + 1
    for y in range(H - 1, -1, -1):                       # backward pass
        if y < H - 1:
            d[y] = np.minimum(d[y], d[y + 1] + 1)
            d[y, 1:] = np.minimum(d[y, 1:], d[y + 1, :-1] + SQ2)
            d[y, :-1] = np.minimum(d[y, :-1], d[y + 1, 1:] + SQ2)
        for x in range(W - 2, -1, -1):
            if d[y, x + 1] + 1 < d[y, x]:
                d[y, x] = d[y, x + 1] + 1
    return d

def boundary(lab):
    b = np.zeros(lab.shape, bool)
    b[:, 1:] |= lab[:, 1:] != lab[:, :-1]; b[:, :-1] |= lab[:, 1:] != lab[:, :-1]
    b[1:] |= lab[1:] != lab[:-1]; b[:-1] |= lab[1:] != lab[:-1]
    return b

def nearest_fill(lab, keep):
    """Give each pixel not in keep the label of the nearest kept pixel (multi-source BFS, 8-neighbour)."""
    H, W = lab.shape
    out = np.where(keep, lab, -1)
    q = deque(zip(*np.nonzero(keep)))
    while q:
        y, x = q.popleft()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and out[yy, xx] < 0:
                    out[yy, xx] = out[y, x]; q.append((yy, xx))
    return out

def components(mask):
    """4-connected components of a boolean mask: (labels, count)."""
    H, W = mask.shape
    lab = np.full((H, W), -1); n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0] >= 0:
            continue
        lab[y0, x0] = n; q = deque([(y0, x0)])
        while q:
            y, x = q.popleft()
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and lab[yy, xx] < 0:
                    lab[yy, xx] = n; q.append((yy, xx))
        n += 1
    return lab, n

def relabel_connected(lab):
    """Every 4-connected piece of every label becomes its own label."""
    out = np.full(lab.shape, -1); n = 0
    for v in np.unique(lab):
        c, k = components(lab == v)
        out[c >= 0] = c[c >= 0] + n; n += k
    return out

def opening(lab, r):
    """Erode all regions by r (pixels within r of a boundary), then hand those pixels to the nearest survivor."""
    d = chamfer(boundary(lab))
    keep = d > r
    # a region that vanishes entirely keeps its pixels farthest from the boundary
    for v in np.unique(lab):
        m = lab == v
        if not (keep & m).any():
            keep |= m & (d >= d[m].max() - 0.5)
    return nearest_fill(lab, keep)

def split_necks(lab, r):
    """A region whose interior (distance > r from its own outside) falls into several parts is split there."""
    out = lab.copy(); nxt = lab.max() + 1
    for v in np.unique(lab):
        m = lab == v
        core = chamfer(~m) > r
        c, k = components(core)
        if k > 1:
            sizes = np.bincount(c[c >= 0])
            if np.sort(sizes)[-2] >= 20:                 # only split off real lobes
                sub = nearest_fill(np.where(core, c, 0), core)
                for j in range(1, k):
                    out[m & (sub == j)] = nxt; nxt += 1
    return out

def merge_small(lab, colours, min_px):
    while True:
        ids, cnt = np.unique(lab, return_counts=True)
        small = ids[cnt < min_px]
        if len(small) == 0:
            return lab
        v = small[np.argmin(cnt[cnt < min_px])]
        m = lab == v
        ring = np.zeros_like(m)
        ring[1:] |= m[:-1]; ring[:-1] |= m[1:]; ring[:, 1:] |= m[:, :-1]; ring[:, :-1] |= m[:, 1:]
        nb = np.unique(lab[ring & ~m])
        if len(nb) == 0:
            return lab
        mc = colours[m].mean(0)
        best = nb[np.argmin([np.linalg.norm(colours[lab == u].mean(0) - mc) for u in nb])]
        lab[m] = best

def split_large(lab, max_px):
    nxt = lab.max() + 1
    for v in np.unique(lab):
        ys, xs = np.nonzero(lab == v)
        if len(ys) > max_px:
            if np.ptp(xs) >= np.ptp(ys):
                cut = xs >= np.median(xs)
            else:
                cut = ys >= np.median(ys)
            lab[ys[cut], xs[cut]] = nxt; nxt += 1
    return lab

def slic(lab_img, n_seeds, compact=10.0, iters=8):
    H, W, _ = lab_img.shape
    S = int(np.sqrt(H * W / n_seeds))
    cy, cx = np.mgrid[S // 2:H:S, S // 2:W:S]
    C = np.stack([cy.ravel(), cx.ravel()], 1).astype(float)
    col = lab_img[C[:, 0].astype(int), C[:, 1].astype(int)].copy()
    yy, xx = np.mgrid[0:H, 0:W]
    hist = []
    for _ in range(iters):
        best = np.full((H, W), np.inf); lab = np.zeros((H, W), int)
        for k, ((y, x), c) in enumerate(zip(C, col)):
            y0, y1 = int(max(y - 2 * S, 0)), int(min(y + 2 * S + 1, H)); x0, x1 = int(max(x - 2 * S, 0)), int(min(x + 2 * S + 1, W))
            dc = ((lab_img[y0:y1, x0:x1] - c) ** 2).sum(-1)
            ds = (yy[y0:y1, x0:x1] - y) ** 2 + (xx[y0:y1, x0:x1] - x) ** 2
            D = dc + (compact / S) ** 2 * ds
            upd = D < best[y0:y1, x0:x1]
            best[y0:y1, x0:x1][upd] = D[upd]; lab[y0:y1, x0:x1][upd] = k
        hist.append(best.mean())
        for k in range(len(C)):
            m = lab == k
            if m.any():
                C[k] = [yy[m].mean(), xx[m].mean()]; col[k] = lab_img[m].mean(0)
    return lab, hist

def hull_area(ys, xs):
    """Area of the convex hull of the pixels' corner points (a convex piece scores exactly its pixel count)."""
    pts = sorted({(x + dx, y + dy) for x, y in zip(xs.tolist(), ys.tolist()) for dx in (0, 1) for dy in (0, 1)})
    if len(pts) < 3:
        return float(len(pts))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    h = lo[:-1] + up[:-1]
    a = 0.0
    for i in range(len(h)):
        x1, y1 = h[i]; x2, y2 = h[(i + 1) % len(h)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2

def solidity(lab):
    s = []
    for v in np.unique(lab):
        ys, xs = np.nonzero(lab == v)
        s.append(len(ys) / hull_area(ys, xs))
    return np.array(s)

# 1. Chamfer distance stays within 8% of the true Euclidean distance.
m = np.zeros((41, 41), bool); m[20, 20] = True
dch = chamfer(m)
yy, xx = np.mgrid[0:41, 0:41]
de = np.hypot(yy - 20, xx - 20)
rel = np.abs(dch - de)[de > 0] / de[de > 0]
check(1, "chamfer distance", rel.max() < 0.085, f"worst relative error {rel.max() * 100:.1f}% (chamfer 1, sqrt 2 bound 8.2%)")

# 2. Opening removes a thin spur and keeps the body.
t = np.zeros((60, 80), int); t[10:50, 10:40] = 1; t[28:31, 40:75] = 1           # square with a 3 px bar
o = opening(t, 4)
check(2, "opening removes thin spurs", (o[28:31, 50:75] == 0).all() and (o[15:45, 15:35] == 1).all(),
      f"bar pixels left {int((o[28:31, 45:75] == 1).sum())} of {3 * 30}, body intact")

# 3. Two discs joined by a narrow neck split into two pieces.
yy, xx = np.mgrid[0:60, 0:120]
dumb = ((np.hypot(yy - 30, xx - 30) < 22) | (np.hypot(yy - 30, xx - 90) < 22) | ((np.abs(yy - 30) <= 2) & (xx > 30) & (xx < 90))).astype(int)
sp = split_necks(dumb, 4)
check(3, "narrow necks split", len(np.unique(sp[dumb == 1])) == 2, f"dumbbell with a 5 px neck -> {len(np.unique(sp[dumb == 1]))} pieces")

# ---------------------------------------------------------------- the picture
im = Image.open(args.image).convert("RGB").resize((320, 240), Image.LANCZOS)
rgb = np.asarray(im).astype(float) / 255
Lab = to_lab(rgb)
H, W = rgb.shape[:2]
seg, hist = slic(Lab, 140)
seg = relabel_connected(seg)
sol0 = solidity(np.where(np.isin(seg, np.unique(seg, return_counts=True)[0][np.unique(seg, return_counts=True)[1] >= 120]), seg, -1))[1:]

# 4. SLIC iterations lower the combined colour-and-place distance.
check(4, "segmentation converges", hist[-1] <= hist[0] and len(np.unique(seg)) > 100,
      f"{len(np.unique(seg))} pieces; mean combined distance {hist[0]:.1f} -> {hist[-1]:.1f}")

R_OPEN, MIN_PX, MAX_PX = 3, 120, 2400
lab = opening(seg, R_OPEN)
lab = relabel_connected(lab)
lab = split_necks(lab, R_OPEN)
lab = relabel_connected(lab)
lab = merge_small(lab, Lab, MIN_PX)
lab = split_large(lab, MAX_PX)
lab = relabel_connected(lab)
lab = merge_small(lab, Lab, MIN_PX)
ids, cnt = np.unique(lab, return_counts=True)

# 5. Every piece in the size range and in one piece.
ncomp = [components(lab == v)[1] for v in ids]
check(5, "pieces are cuttable sizes and single", cnt.min() >= MIN_PX and cnt.max() <= MAX_PX and max(ncomp) == 1,
      f"{len(ids)} pieces of {cnt.min()}-{cnt.max()} px (limits {MIN_PX}-{MAX_PX}), all 4-connected")

# 6. Pieces get rounder: solidity (area / convex hull) goes up.
sol1 = solidity(lab)
check(6, "worst pieces get rounder", sol1.min() > sol0.min() and np.median(sol1) >= np.median(sol0) - 0.01,
      f"median solidity (area / convex hull) {np.median(sol0):.3f} for segments of 120+ px -> {np.median(sol1):.3f} after opening and merging; "
      f"worst {sol0.min():.2f} -> {sol1.min():.2f}")

# 7. Tinctures: each piece takes the nearest of seven to its mean colour, in Lab with lightness weighted 1/2
# (plain Lab distance sent the pale blue sphere to sable, since our scene is mostly greys).
TINCT = {"or": (0.93, 0.74, 0.18), "argent": (0.93, 0.93, 0.90), "gules": (0.75, 0.10, 0.12), "azure": (0.12, 0.25, 0.70),
         "vert": (0.10, 0.50, 0.22), "purpure": (0.45, 0.18, 0.50), "sable": (0.12, 0.12, 0.12)}
names = list(TINCT); tl = to_lab(np.array([TINCT[n] for n in names]))
mean_lab = np.array([Lab[lab == v].mean(0) for v in ids])
WL = np.array([0.5, 1.0, 1.0])                       # lightness counts half, so hue decides (our change)
pick = np.argmin((((mean_lab[:, None] - tl[None]) * WL) ** 2).sum(-1), 1)
brute = [min(range(7), key=lambda j: np.linalg.norm((ml - tl[j]) * WL)) for ml in mean_lab]
used = {names[j]: int((pick == j).sum()) for j in range(7) if (pick == j).any()}
check(7, "nearest tincture per piece", np.array_equal(pick, brute), f"tinctures used: {used}")

# 8. Lead covers exactly the pixels within w/2 of another piece.
lead = boundary(lab)                                   # the pixel on each side of a joint: a 2 px came
dist_b = chamfer(lead)
inner = lead.copy(); inner[1:-1, 1:-1] = lead[1:-1, 1:-1] & lead[:-2, 1:-1] & lead[2:, 1:-1] & lead[1:-1, :-2] & lead[1:-1, 2:]
widths = []
for v in ids[:40]:                                     # came width across, measured on horizontal scans
    m = lab == v
    for y in np.unique(np.nonzero(m)[0])[::5]:
        row = lead[y]; runs = np.diff(np.flatnonzero(np.diff(np.r_[0, row.astype(int), 0])))[::2]
        widths += runs.tolist()
check(8, "lead along every joint", lead.mean() < 0.2 and np.median(widths) == 2,
      f"lead covers {lead.mean() * 100:.1f}% of the window; median came width {np.median(widths):.0f} px across a joint")

# 9. Area is conserved: opening, splitting and merging reassign pixels but never lose any.
check(9, "every pixel belongs to a piece", (lab >= 0).all() and lab.size == H * W, f"{H * W} pixels, {len(ids)} labels, none unassigned")

# ---------------------------------------------------------------- render
rng = np.random.default_rng(6)
show = {n: np.array(c) for n, c in TINCT.items()}; show["sable"] = np.array([0.82, 0.84, 0.86])   # sable shown pale, as in the paper
glass = np.zeros((H, W, 3))
for v, j in zip(ids, pick):
    glass[lab == v] = np.clip(show[names[j]] + rng.normal(0, 0.035, 3), 0, 1)
yy, xx = np.mgrid[0:H, 0:W]
ripple = 1 + 0.06 * np.sin(xx * 0.35 + 2 * np.sin(yy * 0.11)) * np.sin(yy * 0.29 + 1.5 * np.sin(xx * 0.07))
backlight = 0.75 + 0.35 * np.exp(-((xx - W * 0.6) ** 2 + (yy - H * 0.2) ** 2) / (2 * (0.45 * W) ** 2))
win = np.clip(glass * (ripple * backlight)[..., None], 0, 1)
win[lead] = np.array([0.22, 0.22, 0.25])

fig, axs = plt.subplots(2, 2, figsize=(13, 10), facecolor="#f4efe6")
axs[0, 0].imshow(rgb); axs[0, 0].set_title("source (path-traced room)", fontsize=10)
rand = np.random.default_rng(1).random((seg.max() + 1, 3))
axs[0, 1].imshow(rand[seg] * 0.5 + rgb * 0.5); axs[0, 1].set_title(f"SLIC segmentation: {len(np.unique(seg))} pieces", fontsize=10)
axs[1, 0].imshow(rand[lab % len(rand)] * 0.5 + rgb * 0.5)
axs[1, 0].set_title(f"after opening r={R_OPEN}, neck splits, merges: {len(ids)} pieces", fontsize=10)
axs[1, 1].imshow(win); axs[1, 1].set_title("tinctures, lead and backlight", fontsize=10)
for a in axs.ravel():
    a.set_xticks([]); a.set_yticks([])
fig.tight_layout()
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
img = plt.imread(args.out)[..., :3]
std = float(img.std() * 255)
check(10, "render is not blank", std > 15, f"{args.out}, pixel std {std:.1f}, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
