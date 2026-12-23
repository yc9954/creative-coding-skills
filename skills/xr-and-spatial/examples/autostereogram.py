"""Autostereograms ("Magic Eye"): one image that shows depth when the eyes look through it.

Method of Thimbleby, Inglis and Witten (1994), written from the paper's description (no code copied):
- Depth z in 0 (far plane) .. 1 (near plane). A point at depth z is seen by the two eyes through two image
  pixels s apart: s(z) = round((1 - mu z) E / (2 - mu z)), with E the eye separation in pixels (2.5 in at
  72 dpi = 180 px) and mu = 1/3 the depth of field. Far plane 90 px, near plane 72 px: 19 depth levels.
- Per scan line, each x links the pixel pair (left, right) = (x - s // 2, x - s // 2 + s): they must match.
  The pairs are kept in a "same" array (union of chains, always pointing right), symmetric about x so
  neither eye is favoured.
- Hidden-surface removal: drop the pair if something nearer blocks either eye's ray to that point.
- Colour right to left: a pixel with no partner gets a random dot (or a texture pixel), one with a partner
  copies it.
We also build the older asymmetric version (each pixel copies the one s to its left) to show its sideways
shift, and decode every stereogram back to depth by finding, for each pixel, the separation whose pixel
pairs agree most.

Run: python3 autostereogram.py OUTDIR      (numpy + Pillow + matplotlib, about 3 s)
"""
import os, sys, time
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

DPI, MU = 72, 1 / 3
E = round(2.5 * DPI)
def sep(z):
    return np.round((1 - MU * z) * E / (2 - MU * z)).astype(int)
FAR, NEAR = int(sep(0.0)), int(sep(1.0))

# ---------------------------------------------------------------- scene: depth map
H, W = 300, 560
yy, xx = np.mgrid[0:H, 0:W].astype(float)
Z = np.zeros((H, W))
r = np.hypot(xx - 170, yy - 150)
Z = np.maximum(Z, np.where(r < 95, np.sqrt(np.clip(1 - (r / 95) ** 2, 0, 1)), 0) * 0.9)          # dome
tor = np.hypot(np.hypot(xx - 400, yy - 150) - 70, 0)
Z = np.maximum(Z, np.where(tor < 28, 0.55 + 0.35 * np.sqrt(np.clip(1 - (tor / 28) ** 2, 0, 1)), 0))  # ring
step = ((np.abs(xx - 400) < 22) & (np.abs(yy - 150) < 22))
Z = np.where(step, 0.45, Z)                                                                          # plateau in the hole

def links(zrow, hsr=True):
    """The 'same' array for one scan line: same[x] = x (free) or the pixel to its right it must match."""
    n = len(zrow); same = np.arange(n)
    s_all = sep(zrow)
    for x in range(n):
        s = int(s_all[x]); left = x - s // 2; right = left + s
        if left < 0 or right >= n:
            continue
        if hsr:
            z = zrow[x]; t = 1; visible = True
            while True:
                zt = z + 2 * (2 - MU * z) * t / (MU * E)
                if zt >= 1:
                    break
                if (x - t >= 0 and zrow[x - t] >= zt) or (x + t < n and zrow[x + t] >= zt):
                    visible = False; break
                t += 1
            if not visible:
                continue
        # follow existing chains so that each pixel keeps one partner, always to its right
        l, rr = left, right
        while True:
            k = same[l]
            if k == l or k == rr:
                break
            if k < rr:
                l = k
            else:
                same[l] = rr; l, rr = rr, k
        same[l] = rr
    return same

def colour(same_rows, rng, levels=2, texture=None):
    img = np.zeros(same_rows.shape, float)
    Hh, Ww = same_rows.shape
    for y in range(Hh):
        same = same_rows[y]
        for x in range(Ww - 1, -1, -1):
            if same[x] == x:
                img[y, x] = texture[y % texture.shape[0], x % texture.shape[1]] if texture is not None else rng.integers(levels) / (levels - 1)
            else:
                img[y, x] = img[y, same[x]]
    return img

def asymmetric(Zm, rng, levels=2):
    img = np.zeros(Zm.shape)
    for y in range(Zm.shape[0]):
        for x in range(Zm.shape[1]):
            s = int(sep(Zm[y, x]))
            img[y, x] = img[y, x - s] if x >= s else rng.integers(levels) / (levels - 1)
    return img

def box(a, ry, rx):
    c = np.cumsum(np.cumsum(np.pad(a, ((ry + 1, ry), (rx + 1, rx))), 0), 1)
    return c[2 * ry + 1:, 2 * rx + 1:] - c[:-2 * ry - 1, 2 * rx + 1:] - c[2 * ry + 1:, :-2 * rx - 1] + c[:-2 * ry - 1, :-2 * rx - 1]

def decode(img, symmetric=True):
    """For every pixel, the separation in NEAR..FAR whose pixel pairs agree most over a 9 x 5 window."""
    Hh, Ww = img.shape
    best = np.full((Hh, Ww), -1.0); arg = np.zeros((Hh, Ww), int)
    for s in range(NEAR, FAR + 1):
        eq = np.zeros((Hh, Ww))
        xs = np.arange(Ww)
        left = xs - s // 2 if symmetric else xs - s
        right = left + s if symmetric else xs
        ok = (left >= 0) & (right < Ww)
        eq[:, ok] = (img[:, left[ok]] == img[:, right[ok]]).astype(float)
        score = box(eq, 2, 4)
        upd = score > best
        best[upd] = score[upd]; arg[upd] = s
    return arg

rng = np.random.default_rng(1)

# 1. The separation law: 90 px far, 72 px near, 19 levels at 72 dpi, E = 2.5 in, mu = 1/3.
levels = np.unique(sep(np.linspace(0, 1, 2001)))
check(1, "separation law", FAR == 90 and NEAR == 72 and len(levels) == 19,
      f"E = {E} px, s(0) = {FAR}, s(1) = {NEAR}, {len(levels)} distinct separations")

same_h = np.array([links(Z[y], hsr=True) for y in range(H)])
same_n = np.array([links(Z[y], hsr=False) for y in range(H)])
sirds = colour(same_h, rng)

# 2. Every kept link holds in the coloured image.
viol = 0; nlinks = 0
for y in range(H):
    x = np.flatnonzero(same_h[y] != np.arange(W)); nlinks += len(x)
    viol += int(np.sum(sirds[y, x] != sirds[y, same_h[y, x]]))
check(2, "all links satisfied", viol == 0, f"{nlinks} linked pixels, {viol} mismatches")

# 3. Decoding recovers the depth: separation within one level of s(z) on visible interior pixels.
true_s = sep(Z)
dec = decode(sirds)
interior = (xx > FAR) & (xx < W - FAR) & (yy > 4) & (yy < H - 5)
edge = np.zeros_like(interior)
gz = np.hypot(*np.gradient(Z))
edge = box((gz > 0.02).astype(float), 3, 6) > 0
mask = interior & ~edge
acc1 = np.mean(np.abs(dec[mask] - true_s[mask]) <= 1)
check(3, "decoding gives the depth back", acc1 > 0.97, f"{acc1 * 100:.1f}% of interior pixels (away from depth edges) decode within one level")

# 4. Hidden-surface removal drops links that one eye cannot see, mostly beside depth edges.
dropped = (same_n != np.arange(W)).sum() - (same_h != np.arange(W)).sum()
check(4, "hidden-surface removal", dropped > 0, f"{(same_n != np.arange(W)).sum()} links without, {(same_h != np.arange(W)).sum()} with HSR ({dropped} dropped)")

# 5. The far plane is exactly periodic with period 90 (background rows above the objects).
bg = sirds[5:40]
period_ok = np.all(bg[:, FAR // 2 + 90:W - 60] == bg[:, FAR // 2:W - 60 - 90])
check(5, "flat background repeats every 90 px", period_ok, "rows 5-39 equal themselves shifted by 90 px")

# 6. The older asymmetric method copies each pixel from s to its left: the decoded shape slides sideways by s/2.
asym = asymmetric(Z, np.random.default_rng(2))
dec_a = decode(asym, symmetric=True)
def best_shift(d):
    rows = slice(60, 240); cols = np.arange(110, W - 110)
    errs = {k: np.mean(np.abs(d[rows][:, cols + k] - true_s[rows][:, cols])) for k in range(-60, 61)}
    k = min(errs, key=errs.get)
    return -k, errs[k]
sh_s, e_s = best_shift(dec); sh_a, e_a = best_shift(asym_dec := dec_a)
check(6, "symmetric links stay put, asymmetric ones shift", sh_s == 0 and 30 <= sh_a <= 45,
      f"decoded depth sits {sh_s} px left of the drawn depth with symmetric links, {sh_a} px left with the asymmetric "
      f"method (about s/2 for s 74-90)")

# 7. Chance matches: binary dots agree by chance half the time, 8 grey levels one time in eight, so wrong
# separations score lower and decoding errors fall (the paper suggests about 8 grey levels).
sirds8 = colour(same_h, np.random.default_rng(3), levels=8)
dec8 = decode(sirds8)
acc8 = np.mean(np.abs(dec8[interior] - true_s[interior]) <= 1); acc2 = np.mean(np.abs(dec[interior] - true_s[interior]) <= 1)
check(7, "more grey levels, fewer chance matches", acc8 > acc2, f"decoded within one level on all interior pixels: 2 levels {acc2 * 100:.1f}%, 8 levels {acc8 * 100:.1f}%")

# 8. A texture works like random dots as long as its tile is at least the far separation wide.
tex = (np.random.default_rng(4).random((60, FAR)) ** 0.7)
tex = np.round(tex * 15) / 15
sirds_t = colour(same_h, rng, texture=tex)
dec_t = decode(sirds_t)
acc_t = np.mean(np.abs(dec_t[mask] - true_s[mask]) <= 1)
check(8, "texture stereogram", acc_t > 0.97, f"{acc_t * 100:.1f}% of interior pixels decode within one level with a 90 px texture tile")

# 9. Depth resolution: only 19 separations exist, so z is quantised; report the steps.
zz = np.linspace(0, 1, 2001); s_ = sep(zz)
steps = zz[1:][np.diff(s_) != 0]
check(9, "depth is quantised to the separation steps", len(steps) == 18,
      f"{len(steps)} steps in z; the first at z = {steps[0]:.3f}, the last at {steps[-1]:.3f}, "
      f"gaps {np.diff(steps).min():.3f}-{np.diff(steps).max():.3f}")

# ---------------------------------------------------------------- outputs
def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name))
dots = np.repeat(sirds8[..., None], 3, -1)
for cx in (W / 2 - FAR / 2, W / 2 + FAR / 2):                     # convergence marks, far plane apart
    m = np.hypot(xx - cx, yy - (H - 12)) < 5
    dots[m] = [0.8, 0.1, 0.1]
save(dots, "autostereogram_sirds.png")
fig, axs = plt.subplots(2, 3, figsize=(15, 6.4), facecolor="#f4efe6")
show = [(Z, "depth map (dome, ring, plateau)", "gray"), (sirds, "random-dot stereogram, 2 levels", "gray"),
        (sirds_t, "texture stereogram (90 px tile)", "viridis"), (dec, "decoded separation (2 levels)", "magma_r"),
        (dec8, "decoded separation (8 levels)", "magma_r"), (dec_a, "decoded, asymmetric method: shifted", "magma_r")]
for a, (im, t, cm) in zip(axs.ravel(), show):
    a.imshow(im, cmap=cm, interpolation="nearest"); a.set_title(t, fontsize=10); a.set_xticks([]); a.set_yticks([])
fig.tight_layout()
fig.savefig(os.path.join(OUT, "autostereogram.png"), dpi=80, facecolor=fig.get_facecolor())
img = plt.imread(os.path.join(OUT, "autostereogram.png"))[..., :3]
check(10, "render is not blank", img.std() * 255 > 15, f"autostereogram.png pixel std {img.std() * 255:.1f}, autostereogram_sirds.png saved, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
