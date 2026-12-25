"""Boro: decades of wear and mending, scrap indigo patches laid over every hole and stitched down.

Boro are Japanese textiles, mostly indigo-dyed cotton, linen or hemp, mended and patched with salvaged cloth
by farming families; repaired clothing often lasted several generations, building up a many-layered
patchwork over decades of mending.

Our model (own code, from that description): a stress map with a few hot spots (where a garment rubs) wears
the top cloth at every pixel each year; where the top layer wears through, the hole is covered with a
rectangular scrap patch that reaches a margin past the hole, and the patch's edge is stitched down with a
running stitch through all layers. Older patches fade. The output is the cloth after 70 years.

Run: python3 boro.py --out boro.png      (numpy + opencv + matplotlib, about 5 s)
"""
import argparse, sys, time
import numpy as np
import cv2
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
ap.add_argument("--out", default="boro.png")
ap.add_argument("--years", type=int, default=70)
args = ap.parse_args()

S = 320
MARGIN = 6
STITCH_ON, STITCH_OFF = 5, 3
rng = np.random.default_rng(8)
yy, xx = np.mgrid[0:S, 0:S].astype(float)

stress = np.full((S, S), 0.25)
for cy, cx, r, a in ((90, 80, 45, 1.0), (95, 240, 45, 1.0), (240, 160, 60, 0.8), (40, 160, 25, 0.5)):
    stress += a * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * r * r))
noise = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 14)
stress *= 1 + 0.12 * noise / noise.std()

layers = np.ones((S, S), int)            # how many cloth layers lie at each pixel
strength = np.ones((S, S))               # what is left of the top layer
top_id = np.zeros((S, S), int)           # which piece is on top (0 = original cloth)
pieces = [dict(year=0, shade=0.0, kind="base", box=None)]
stitches = np.zeros((S, S), bool)
patch_log = []                           # (patch box, hole box)


def running_stitch(mask_line):
    """Keep STITCH_ON pixels, skip STITCH_OFF, along each straight run of the line."""
    out = np.zeros_like(mask_line)
    ys, xs = np.nonzero(mask_line)
    for y, x in zip(ys, xs):
        t = (x if mask_line[y, max(x - 1, 0)] or mask_line[y, min(x + 1, S - 1)] else y)
        if t % (STITCH_ON + STITCH_OFF) < STITCH_ON:
            out[y, x] = True
    return out


holes_seen = 0
for year in range(1, args.years + 1):
    yearly = cv2.GaussianBlur(rng.random((S, S)).astype(np.float32), (0, 0), 3)
    strength -= 0.035 * stress * (0.7 + 0.6 * (yearly - yearly.min()) / (np.ptp(yearly) + 1e-9))
    hole = strength <= 0
    if not hole.any():
        continue
    # holes close together get one patch: group them after a small dilation
    grouped = cv2.dilate(hole.astype(np.uint8), np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(grouped, connectivity=8)
    for k in range(1, n):
        ys_, xs_ = np.nonzero((lab == k) & hole)
        if len(ys_) == 0:
            continue
        x, y, w, h = xs_.min(), ys_.min(), xs_.max() - xs_.min() + 1, ys_.max() - ys_.min() + 1
        holes_seen += 1
        ex = rng.integers(0, 16, 4)             # scraps come in odd sizes: extra beyond the margin
        x0, y0 = max(x - MARGIN - ex[0], 0), max(y - MARGIN - ex[1], 0)
        x1, y1 = min(x + w + MARGIN + ex[2], S), min(y + h + MARGIN + ex[3], S)
        pid = len(pieces)
        kind = rng.choice(["plain", "stripe", "check", "kasuri"])
        pieces.append(dict(year=year, shade=rng.uniform(-0.15, 0.15), kind=kind, box=(y0, x0, y1, x1)))
        patch_log.append(((y0, x0, y1, x1), (y, x, y + h, x + w)))
        layers[y0:y1, x0:x1] += 1
        strength[y0:y1, x0:x1] = 1.0 + 0.3 * rng.random()
        top_id[y0:y1, x0:x1] = pid
        edge = np.zeros((S, S), bool)
        edge[y0 + 1, x0 + 1:x1 - 1] = edge[y1 - 2, x0 + 1:x1 - 1] = True
        edge[y0 + 1:y1 - 1, x0 + 1] = edge[y0 + 1:y1 - 1, x1 - 2] = True
        stitches[y0:y1, x0:x1] = False          # stitches under a new patch are hidden
        stitches |= running_stitch(edge)

# [1] no hole left open
check(1, "every hole is covered", (strength > 0).all(),
      f"{holes_seen} holes appeared over {args.years} years and each got a patch; no pixel is worn through at the end")

# [2] margins
ok2 = all(py0 <= hy0 - min(MARGIN, hy0) and px0 <= hx0 - min(MARGIN, hx0) and py1 >= min(hy1 + MARGIN, S) and px1 >= min(hx1 + MARGIN, S)
          for (py0, px0, py1, px1), (hy0, hx0, hy1, hx1) in patch_log)
check(2, "patches reach past their holes", ok2,
      f"all {len(patch_log)} patches extend at least {MARGIN} px beyond the hole on every side (or to the cloth edge)")

# [3] layers pile up where the cloth rubs
corr = float(np.corrcoef(stress.ravel(), layers.ravel())[0, 1])
check(3, "layers pile up where the cloth rubs", layers.max() >= 4 and corr > 0.5,
      f"up to {layers.max()} layers, mean {layers.mean():.2f}; correlation of layer count with stress {corr:.2f}")

# [4] patching goes on for decades
years = np.array([p["year"] for p in pieces[1:]])
decades = np.bincount(years // 10, minlength=args.years // 10 + 1)
check(4, "mending spans decades", (decades[1:args.years // 10] > 0).sum() >= 4,
      "patches per decade: " + ", ".join(f"{10 * i}s {c}" for i, c in enumerate(decades[:args.years // 10 + 1]) if c))

# [5] running stitch rhythm
runs = []
for row in stitches[::3]:
    r, n = [], 0
    for v in row:
        if v: n += 1
        elif n: r.append(n); n = 0
    runs += r
runs = np.array([r for r in runs if r > 1])          # length-1 runs are vertical seams crossing the row
mode = int(np.bincount(runs).argmax()) if len(runs) else 0
check(5, "running stitches keep their rhythm", len(runs) > 50 and mode == STITCH_ON and np.mean(runs <= STITCH_ON) > 0.95,
      f"{len(runs)} horizontal stitch dashes on sampled rows; most common length {mode} px for a {STITCH_ON} on / "
      f"{STITCH_OFF} off stitch, {np.mean(runs <= STITCH_ON):.0%} no longer (later patches cut some short)")

# [6] older patches have faded
def colour_of(pid):
    p = pieces[pid]
    age = args.years - p["year"]
    base = np.array([0.10, 0.17, 0.36]) * (1 + p["shade"])
    return np.clip(base + (np.array([0.62, 0.66, 0.72]) - base) * (1 - np.exp(-age / 80)), 0, 1)
ages = np.array([args.years - pieces[i]["year"] for i in range(len(pieces))])
light = np.array([colour_of(i).mean() for i in range(len(pieces))])
r_age = float(np.corrcoef(ages, light)[0, 1])
check(6, "older cloth is paler", r_age > 0.7,
      f"correlation of piece age with lightness {r_age:.2f} over {len(pieces)} pieces (original cloth {ages[0]} years old)")

# [7] stitches go through more than one layer
on_one = int((stitches & (layers < 2)).sum())
check(7, "every stitch holds a patch to what lies below", on_one == 0 and stitches.any(),
      f"{int(stitches.sum())} stitch pixels, {on_one} of them on a single layer")

# [8] the mended cloth is heavier where it is mended
added = layers.sum() / (S * S) - 1
check(8, "mending adds cloth", added > 0.5,
      f"{added:.0%} more cloth than the original by area; {np.mean(layers >= 2):.0%} of the surface is patched")

# render
img = np.zeros((S, S, 3))
for pid in np.unique(top_id):
    m = top_id == pid
    c = colour_of(pid)
    kind = pieces[pid]["kind"]
    tex = np.ones((S, S))
    if kind == "stripe":
        tex = np.where(((xx // 4) % 3) == 0, 1.35, 1.0)
    elif kind == "check":
        tex = np.where((((xx // 6) + (yy // 6)) % 2) == 0, 1.25, 0.9)
    elif kind == "kasuri":
        tex = np.where(((xx + 2 * yy) % 17 < 2) & ((xx - yy) % 23 < 6), 2.2, 1.0)
    img[m] = np.clip(c[None, :] * tex[m][:, None], 0, 1)
weave = 0.9 + 0.1 * (((xx + yy) % 2) == 0)
img *= weave[..., None]
img *= (1 - 0.06 * np.minimum(layers - 1, 4) / 4)[..., None]
img[stitches] = (0.93, 0.91, 0.85)
fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ax = fig.add_axes([0.28, 0.04, 0.44, 0.9]); ax.imshow(img, interpolation="nearest"); ax.axis("off")
ax.set_title(f"{args.years} years of wear and mending: {len(pieces) - 1} patches, up to {layers.max()} layers", fontsize=11)
ax = fig.add_axes([0.02, 0.52, 0.23, 0.42]); ax.imshow(stress, cmap="magma"); ax.axis("off")
ax.set_title("where the garment rubs (stress)", fontsize=10)
ax = fig.add_axes([0.02, 0.06, 0.23, 0.42]); im = ax.imshow(layers, cmap="Blues"); ax.axis("off")
ax.set_title("layers of cloth", fontsize=10); fig.colorbar(im, ax=ax, fraction=0.04)
ax = fig.add_axes([0.76, 0.56, 0.21, 0.35])
ax.bar(np.arange(len(decades)) * 10, decades, width=8, color="#1f3a6b")
ax.set_xlabel("decade (years)"); ax.set_ylabel("patches"); ax.set_facecolor("#efe9dd")
ax.set_title("patches per decade", fontsize=10)
ax = fig.add_axes([0.76, 0.1, 0.21, 0.33])
ax.scatter(ages, light, s=10, color="#1f3a6b"); ax.set_xlabel("age of piece (years)"); ax.set_ylabel("lightness")
ax.set_facecolor("#efe9dd"); ax.set_title("indigo fades with age", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
