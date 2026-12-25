"""Linocut by the reduction method: one block, carved a little more before each colour, printed light to dark,
with gouge ridges left in the cleared areas and brayer speckle.

From the Wikipedia article: a relief print; the uncut raised areas take the ink, so the design is carved
mirror-reversed; a brayer inks the surface and the block is pressed onto paper by hand or press; several
colours come from separate blocks or by the reduction method, where one block prints a colour, is cleaned
and cut away wherever the next colour should not print, so the block gets smaller each time (Picasso).

Our version (own code): stage k leaves raised the parts darker than threshold t_k (thresholds falling, so
the block only shrinks); inks are opaque and printed light to dark (our choice; the article gives no order),
so each spot ends up the colour of the last stage that printed there. Ridges are left in cleared areas along
lines of equal distance from the edge, as a gouge leaves them.

Run: python3 linocut.py --out linocut.png      (numpy + opencv + matplotlib, a few seconds)
"""
import argparse, math, sys, time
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
ap.add_argument("--out", default="linocut.png")
args = ap.parse_args()

H, W = 300, 420
PAPER = np.array([0.95, 0.93, 0.87])
INKS = [np.array(c) for c in ((0.93, 0.78, 0.35), (0.85, 0.42, 0.22), (0.35, 0.30, 0.45), (0.10, 0.09, 0.12))]
THRESH = [0.85, 0.65, 0.45, 0.25]           # stage k keeps raised what is darker than this
rng = np.random.default_rng(7)

yy, xx = np.mgrid[0:H, 0:W]
lum = 0.95 - 0.35 * (yy / H)                                          # sky
lum[np.hypot(xx - 300, yy - 80) < 40] = 0.97                         # sun
lum = np.where(yy > 170 + 25 * np.sin(xx / 45.0), 0.55 - 0.15 * (yy / H), lum)   # far hills
lum = np.where(yy > 220 + 18 * np.sin(xx / 30.0 + 1), 0.30, lum)     # near hill
cv2.rectangle(lum, (90, 120), (100, 230), 0.12, -1)                  # a post
cv2.circle(lum, (95, 110), 28, 0.2, -1)                              # a tree crown
design = lum


def stage_raised(k):
    """Raised (uncarved) part of the design at stage k, before ridges."""
    return design < THRESH[k]


def ridges(raised, period=7, margin=6):
    """Gouge ridges left inside cleared areas, along lines of equal distance from the raised edge."""
    cleared = (~raised).astype(np.uint8)
    dist = cv2.distanceTransform(cleared, cv2.DIST_L2, 5)
    noise = cv2.GaussianBlur(np.random.default_rng(11).random((H, W)), (0, 0), 6)   # same ridges every print
    r = (np.abs((dist % period) - period / 2) < 0.6) & (dist > margin) & (noise > np.quantile(noise, 0.55))
    return r, dist


def block_for(k):
    """The block is carved mirror-reversed."""
    raised = stage_raised(k)
    rd, _ = ridges(raised)
    return np.fliplr(raised | (rd & (k == 0)))         # ridges only survive the first clearing


def ink_coverage(thick, seed=0):
    """Brayer coverage: thick ink is solid, thin ink leaves speckle where the paper grain is low."""
    grain = cv2.GaussianBlur(np.random.default_rng(100 + seed).random((H, W)), (0, 0), 1.2)
    return grain > np.quantile(grain, 0.02 if thick else 0.18)


def print_stages(order, thick=True, offsets=None):
    paper = np.tile(PAPER, (H, W, 1))
    for i, k in enumerate(order):
        blk = block_for(k)
        face = np.fliplr(blk)                                     # pressing mirrors it back
        if offsets and offsets[i]:
            face = np.roll(face, offsets[i], axis=1)              # block laid down off register
        imprint = face & ink_coverage(thick, k)                   # paper grain stays where it is
        paper[imprint] = INKS[k]
    return paper

order = [0, 1, 2, 3]
prn = print_stages(order)

# [1] mirror: the block is reversed, the print reads the right way
blk = block_for(2)
check(1, "the block is carved mirror-reversed and prints the right way round", np.array_equal(np.fliplr(blk), stage_raised(2))
      and not np.array_equal(blk, stage_raised(2)),
      "flipping the stage-3 block gives exactly the design's raised areas; the block itself differs")

# [2] reduction: the block only ever loses material
areas = [stage_raised(k).sum() for k in order]
subset = all(np.all(stage_raised(order[i + 1]) <= stage_raised(order[i])) for i in range(3))
check(2, "each stage only cuts more away", subset and all(a > b for a, b in zip(areas, areas[1:])),
      f"raised area per stage: {[int(a) for a in areas]} px; every later block lies inside the earlier one")

# [3, 4] colours: paper plus one per stage, each spot the last stage that printed it
solid = np.tile(PAPER, (H, W, 1)); exp = np.zeros((H, W), int) - 1
for k in order:
    m = stage_raised(k)
    solid[m] = INKS[k]; exp[m] = k
cols = {tuple(np.round(c, 3)) for c in solid.reshape(-1, 3)}
check(3, "paper plus four inks: five colours from one block", len(cols) == 5,
      f"{len(cols)} distinct colours with solid ink, no ridges")
lvl = np.searchsorted(-np.array(THRESH), -design, side="right") - 1      # how many thresholds the spot is under
lvl = np.array([[sum(design[i, j] < t for t in THRESH) - 1 for j in range(0, W, 7)] for i in range(0, H, 7)])
check(4, "each spot shows the last colour printed there", np.array_equal(lvl, exp[::7, ::7]),
      "on a 7 px grid, the ink index matches the number of thresholds the spot is darker than")

# [5] brayer: thin ink speckles
cov_thick = ink_coverage(True).mean(); cov_thin = ink_coverage(False).mean()
check(5, "thin ink leaves speckle, thick ink prints solid", cov_thick > 0.97 and cov_thin < 0.85,
      f"inked share of the raised surface: {cov_thick:.2f} thick, {cov_thin:.2f} thin")

# [6] registration: stage 2 printed 2 px off leaves a halo along its edges
off = print_stages(order, offsets=[0, 0, 2, 0])
diff = np.any(np.abs(off - prn) > 1e-9, axis=2)
s2 = stage_raised(2)
moved = s2 ^ np.roll(s2, 2, axis=1)                             # where stage 3 moved
halo = moved & ~stage_raised(3)                                 # minus what the stage 4 colour covers
rows_edges = np.sum(np.abs(np.diff(s2.astype(int), axis=1)))
check(6, "printing one stage 2 px off leaves a 2 px halo along its side edges", abs(diff.sum() - halo.sum()) < 0.1 * halo.sum() + 20
      and abs(moved.sum() - 2 * rows_edges) < 0.15 * 2 * rows_edges,
      f"moved strip {moved.sum()} px = 2 px x {rows_edges} edge crossings; after the last colour {halo.sum()} px "
      f"predicted, {diff.sum()} changed")

# [7] ridges follow the contours
r0, dist = ridges(stage_raised(0))
gx = cv2.Sobel(dist, cv2.CV_32F, 1, 0, ksize=5); gy = cv2.Sobel(dist, cv2.CV_32F, 0, 1, ksize=5)
rf = cv2.GaussianBlur(r0.astype(np.float32), (0, 0), 1.0)
rx = cv2.Sobel(rf, cv2.CV_32F, 1, 0, ksize=5); ry = cv2.Sobel(rf, cv2.CV_32F, 0, 1, ksize=5)
m = r0 & (np.hypot(rx, ry) > 1e-3) & (np.hypot(gx, gy) > 1e-3)
cosang = np.abs(rx[m] * gx[m] + ry[m] * gy[m]) / (np.hypot(rx[m], ry[m]) * np.hypot(gx[m], gy[m]))
check(7, "gouge ridges run along the shapes' outlines", np.median(cosang) > 0.8 and r0.sum() > 500,
      f"{r0.sum()} ridge pixels; median |cos| between their cross-direction and the distance gradient {np.median(cosang):.2f} "
      f"(1 = parallel to the outline)")

# [8] order matters: light to dark keeps the tones, dark first inverts them
def lum_of(img):
    return img @ np.array([0.3, 0.59, 0.11])
good = np.corrcoef(lum_of(print_stages([0, 1, 2, 3])).ravel(), design.ravel())[0, 1]
bad_img = np.tile(PAPER, (H, W, 1))
for i, k in enumerate([0, 1, 2, 3]):
    bad_img[stage_raised(k)] = INKS[3 - i]          # dark ink on the biggest block first
bad = np.corrcoef(lum_of(bad_img).ravel(), design.ravel())[0, 1]
check(8, "printing light to dark keeps the picture's tones; dark first turns them over", good > 0.85 and bad < good - 0.5,
      f"print brightness vs design: {good:.2f} light to dark, {bad:.2f} dark to light")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#efebe3")
a = fig.add_axes([0.02, 0.36, 0.46, 0.6]); a.imshow(prn); a.axis("off"); a.set_title("reduction linocut, 4 colours from one block", fontsize=11)
for i, k in enumerate(order):
    a = fig.add_axes([0.02 + i * 0.12, 0.05, 0.11, 0.26]); a.imshow(block_for(k), cmap="copper_r"); a.axis("off")
    a.set_title(f"block, stage {k + 1} (mirrored)", fontsize=8)
a = fig.add_axes([0.52, 0.52, 0.22, 0.44]); a.imshow(print_stages(order, thick=False)); a.axis("off"); a.set_title("thin ink: speckle", fontsize=10)
a = fig.add_axes([0.76, 0.52, 0.22, 0.44]); a.imshow(off); a.axis("off"); a.set_title("stage 3 printed 2 px off", fontsize=10)
a = fig.add_axes([0.52, 0.05, 0.22, 0.4]); a.imshow(np.clip(bad_img, 0, 1)); a.axis("off"); a.set_title("dark ink first: tones turned over", fontsize=10)
a = fig.add_axes([0.76, 0.05, 0.22, 0.4]); a.imshow(design, cmap="gray", vmin=0, vmax=1); a.axis("off"); a.set_title("design (lightness)", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
