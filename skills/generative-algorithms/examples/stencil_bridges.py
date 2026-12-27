"""Stencil bridges: find the islands a cut stencil would lose and tie each one back to the sheet with a short bridge.

From the Wikipedia article on stencils: a reusable stencil must stay intact after the design is made, so islands are
joined to the rest of the stencil by bridges, narrow strips of material left uncut; multi-layer stencils use a
different grey for each layer; a screen-printing stencil sits on a mesh and need not be one piece.

Our version (own code, numpy + OpenCV): the sheet is everything that is not cut. Connected components of the sheet
that are not the main piece are islands (the counters of B, O, A, R...). For each island we use a labelled distance
transform from the main sheet to find the nearest main pixel, draw a straight bridge of fixed width to it, and repeat
until the sheet is one piece, so nested islands get tied in turn. A three-tone image is cut into stacked layers the
same way.

Run: python3 stencil_bridges.py --out stencil_bridges.png      (numpy + OpenCV + Pillow + matplotlib, seconds)
"""
import argparse, sys, time
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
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
ap.add_argument("--out", default="stencil_bridges.png")
args = ap.parse_args()

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BW = 7                                                         # bridge width in px

def text_cut(s, size=150, pad=30):
    f = ImageFont.truetype(FONT, size)
    w = int(f.getlength(s)) + 2 * pad; h = size + 2 * pad
    im = Image.new("L", (w, int(h * 1.15)), 0)
    ImageDraw.Draw(im).text((pad, pad), s, font=f, fill=255)
    return np.asarray(im) > 127                                # True where the knife removes material

def islands(cut):
    """Label the sheet (uncut material); the component touching the border is the main sheet."""
    sheet = (~cut).astype(np.uint8)
    n, lab = cv2.connectedComponents(sheet, connectivity=4)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    main = max(border, key=lambda k: (lab == k).sum())
    return lab, main, [k for k in range(1, n) if k != main]

def bridge_all(cut, bw=BW):
    """Return the bridged cut mask and a list of (island area, bridge length, euclidean min distance)."""
    cut = cut.copy(); log = []
    for _ in range(100):
        lab, main, isl = islands(cut)
        if not isl:
            return cut, log
        mainmask = (lab == main)
        src = np.where(mainmask, 0, 1).astype(np.uint8)
        dist, lbl = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, cv2.DIST_MASK_PRECISE, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(mainmask)
        idx_to_xy = np.zeros((lbl.max() + 1, 2), int)
        zero_lbl = lbl[mainmask]
        idx_to_xy[zero_lbl] = np.stack([xs, ys], 1)
        k = min(isl, key=lambda k: dist[lab == k].min())       # tie the nearest island first
        m = lab == k
        yy, xx = np.nonzero(m)
        j = np.argmin(dist[yy, xx])
        p = (int(xx[j]), int(yy[j])); q = tuple(int(v) for v in idx_to_xy[lbl[yy[j], xx[j]]])
        B = np.zeros(cut.shape, np.uint8)
        cv2.line(B, p, q, 1, bw)
        log.append((int(m.sum()), float(np.hypot(p[0] - q[0], p[1] - q[1])), float(dist[yy, xx].min())))
        cut &= ~B.astype(bool)
    raise RuntimeError("did not converge")

# [1] islands found equal the sum of each glyph's own holes
WORD = "BOARD 1986"
cut = text_cut(WORD)
_, _, isl0 = islands(cut)
each = {ch: len(islands(text_cut(ch))[2]) for ch in WORD.replace(" ", "")}
per = sum(each.values())
check(1, "the islands in the word equal the counters of its letters counted one by one", len(isl0) == per == 10, f"{len(isl0)} islands in {WORD!r}; letters one by one give {per}: {each}")

# [2] after bridging the sheet is one piece
bc, log = bridge_all(cut)
check(2, "after bridging the stencil is one piece and nothing falls out", len(islands(bc)[2]) == 0 and len(log) == len(isl0), f"{len(log)} bridges for {len(isl0)} islands")

# [3] each bridge is as short as the gap allows
gap_ok = all(abs(L - d) < 0.75 for _, L, d in log)
check(3, "each bridge runs straight to the nearest point of the sheet", gap_ok, f"bridge lengths {[round(L, 1) for _, L, _ in log]} px vs nearest distances {[round(d, 1) for *_, d in log]}")

# [4] the painted letters barely change
lost = (cut & ~bc).sum() / cut.sum()
iou = (bc & cut).sum() / (bc | cut).sum()
check(4, "bridges take a small bite out of the letters", lost < 0.04 and iou > 0.96, f"paint area lost {100 * lost:.2f}%, IoU with the uncut letters {iou:.3f}")

# [5] narrower bridges lose less paint but every width still yields one piece
res = {}
for w in (3, 7, 12):
    b, lg = bridge_all(cut, w)
    res[w] = ((cut & ~b).sum() / cut.sum(), len(islands(b)[2]))
check(5, "wider bridges cost more paint; every width gives one piece", res[3][0] < res[7][0] < res[12][0] and all(v[1] == 0 for v in res.values()),
      ", ".join(f"{w} px: {100 * v[0]:.2f}% lost" for w, v in res.items()))

# [6] nested islands (a target of rings) are tied in turn, innermost last
H = 360
yy, xx = np.mgrid[0:H, 0:H]
rr = np.hypot(xx - H / 2, yy - H / 2)
rings = ((rr // 30) % 2 == 1) & (rr < 175)                     # cut rings: material rings between them become islands
_, _, isl_r = islands(rings)
br, lg_r = bridge_all(rings)
check(6, "a target of nested rings needs one bridge per ring island, tied from the outside in", len(isl_r) == len(lg_r) and len(islands(br)[2]) == 0 and all(lg_r[i][0] > lg_r[i + 1][0] for i in range(len(lg_r) - 1)),
      f"{len(isl_r)} islands at first; bridged islands by area {[a for a, *_ in lg_r]}")

# [7, 8] a three-tone picture as stacked layers (light to dark), each layer bridged into one piece
def picture():
    S = 360
    y, x = np.mgrid[0:S, 0:S] / S
    f = np.zeros((S, S))
    f += np.exp(-((x - 0.5) ** 2 + (y - 0.45) ** 2) / 0.08)
    f -= 0.9 * np.exp(-((x - 0.38) ** 2 + (y - 0.38) ** 2) / 0.003) + 0.9 * np.exp(-((x - 0.62) ** 2 + (y - 0.38) ** 2) / 0.003)
    f -= 0.7 * ((np.abs(y - 0.62 - 0.2 * (x - 0.5) ** 2 * 4) < 0.02) & (np.abs(x - 0.5) < 0.15))
    f += 0.15 * np.sin(18 * x) * np.sin(14 * y)
    return np.digitize(f, [0.25, 0.6])                         # 0 dark, 1 mid, 2 light
T = picture()
layers = [T >= 1, T >= 2]                                      # spray mid grey through layer 1, then light through layer 2
bridged, nisl = [], []
for L in layers:
    nisl.append(len(islands(L)[2]))
    b, _ = bridge_all(L)
    bridged.append(b)
one_piece = all(len(islands(b)[2]) == 0 for b in bridged)
check(7, "each layer of the three-tone picture is bridged into one piece", one_piece and sum(nisl) > 0, f"islands before bridging: layer 1 {nisl[0]}, layer 2 {nisl[1]}; after: 0 and 0")
paint = np.zeros(T.shape, int)
for k, b in enumerate(bridged, 1):
    paint[b] = k
agree = (paint == T).mean()
check(8, "spraying the layers in order rebuilds the picture except under the bridges", agree > 0.97, f"{100 * agree:.2f}% of pixels get their tone")

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#e9e4da")
ax = fig.add_axes([0.02, 0.56, 0.6, 0.38])
sheet_img = np.where(bc[..., None], [0.95, 0.93, 0.88], [0.22, 0.35, 0.48])
bridges = cut & ~bc
sheet_img[bridges] = [0.85, 0.32, 0.2]
ax.imshow(sheet_img); ax.set_axis_off(); ax.set_title(f"cut stencil of {WORD!r}: {len(log)} bridges (orange) hold the counters", fontsize=11)
ax = fig.add_axes([0.02, 0.1, 0.6, 0.38])
spray = np.ones(bc.shape + (3,))
spray[bc] = [0.12, 0.12, 0.12]
ax.imshow(spray); ax.set_axis_off(); ax.set_title("sprayed through the stencil", fontsize=11)
ax = fig.add_axes([0.64, 0.55, 0.16, 0.4])
ax.imshow(np.where(br[..., None], [0.95, 0.93, 0.88], [0.22, 0.35, 0.48])); ax.set_axis_off(); ax.set_title("nested rings, bridged", fontsize=10)
pal = np.array([[0.13, 0.12, 0.14], [0.55, 0.36, 0.32], [0.95, 0.84, 0.66]])
ax = fig.add_axes([0.82, 0.55, 0.16, 0.4]); ax.imshow(pal[T]); ax.set_axis_off(); ax.set_title("three-tone picture", fontsize=10)
for i, b in enumerate(bridged):
    ax = fig.add_axes([0.64 + i * 0.12, 0.08, 0.11, 0.36])
    ax.imshow(np.where(b[..., None], [0.95, 0.93, 0.88], [0.22, 0.35, 0.48])); ax.set_axis_off(); ax.set_title(f"layer {i + 1} stencil", fontsize=9)
ax = fig.add_axes([0.88, 0.08, 0.11, 0.36]); ax.imshow(pal[paint]); ax.set_axis_off(); ax.set_title("sprayed result", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
