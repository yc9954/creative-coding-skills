"""Kente-style strip cloth: narrow woven strips with warp stripes and weft blocks, sewn edge to edge.

Kente is woven on a loom as long narrow bands that are sewn together; an 18th-century account says twelve
long strips sewn together made a sash. The simple design ahwepan is warp stripes in plain weave on a single
pair of heddles; adweneasa fills every block of plain weave with weft patterns and needs three heddles.

Our model (own code; the layout and colours are our choices, not a copy of any named cloth):
- each strip is a drawdown: rows are picks (weft passes), columns are warp ends; plain weave lifts the ends
  where (end + pick) is even;
- warp-faced stretches show the warp colour (stripes along the strip); weft-faced blocks show the weft colour
  (bands across); a pattern weft floats over the ends that a third shaft lifts, inside a motif;
- the minimum number of shafts for a straight threading is the number of distinct end columns in the
  drawdown, which we count for a plain strip and a patterned one;
- twelve strips are sewn side by side, every other strip shifted by half a block, which makes the checks.

Run: python3 kente.py --out kente.png      (numpy + matplotlib, about 2 s)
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
ap.add_argument("--out", default="kente.png")
args = ap.parse_args()

ENDS, PICKS = 24, 480          # warp ends per strip, picks along the strip
BLOCK = 40                     # picks per block
N_STRIPS = 12
PAL = {"gold": (0.90, 0.68, 0.10), "green": (0.05, 0.45, 0.22), "red": (0.75, 0.10, 0.10),
       "black": (0.06, 0.06, 0.06), "blue": (0.10, 0.25, 0.60), "white": (0.95, 0.94, 0.90)}
WARP = ["gold"] * 6 + ["green"] * 3 + ["red"] * 2 + ["gold"] * 2 + ["red"] * 2 + ["green"] * 3 + ["gold"] * 6
assert len(WARP) == ENDS
MOTIF = np.array([[0, 0, 1, 1, 0, 0],
                  [0, 1, 1, 1, 1, 0],
                  [1, 1, 0, 0, 1, 1],
                  [1, 1, 0, 0, 1, 1],
                  [0, 1, 1, 1, 1, 0],
                  [0, 0, 1, 1, 0, 0]], bool)


def strip(offset, patterned):
    """Return (visible colour names, lift drawdown, kind map) for one strip.
    kind: 0 warp-faced, 1 weft-faced block, 2 pattern weft float."""
    e = np.arange(ENDS)[None, :]
    p = np.arange(PICKS)[:, None]
    lift = ((e + p) % 2 == 0)                                  # plain weave, two shafts
    block_row = ((p + offset) // BLOCK) % 2 == 1                 # every other block is weft-faced
    kind = np.where(block_row, 1, 0) * np.ones((1, ENDS), int)
    vis = np.array(WARP, object)[None, :].repeat(PICKS, 0)
    weft_col = np.where((((p + offset) // BLOCK) // 2) % 2 == 0, "black", "blue")
    vis = np.where(block_row, np.broadcast_to(weft_col, (PICKS, ENDS)), vis)
    if patterned:
        # motif in the middle of each weft-faced block, 3 picks and 3 ends per motif cell
        local = (p + offset) % BLOCK
        my, mx = (local - (BLOCK - 18) // 2) // 3, (e - (ENDS - 18) // 2) // 3
        inside = block_row & (my >= 0) & (my < 6) & (mx >= 0) & (mx < 6)
        cell = np.zeros((PICKS, ENDS), bool)
        cell[inside] = MOTIF[np.clip(my, 0, 5).repeat(ENDS, 1)[inside], np.clip(mx, 0, 5).repeat(PICKS, 0)[inside]]
        # third shaft: ends with end % 4 == 2 (down on odd picks in plain weave) also lift on pattern picks
        shaft3 = (np.arange(ENDS) % 4 == 2)[None, :]
        pattern_pick = block_row & ((p % 2) == 1)
        lift = lift | (pattern_pick & shaft3)
        float_ = cell
        vis = np.where(float_, "gold", vis)
        kind = np.where(float_, 2, kind)
    return vis, lift, kind


def shafts_needed(lift):
    return len({tuple(col) for col in lift.T})


plain_vis, plain_lift, plain_kind = strip(0, False)
pat_vis, pat_lift, pat_kind = strip(0, True)

# [1] heddles: plain weave needs two, the pattern a third
check(1, "plain weave needs two shafts, the pattern a third", shafts_needed(plain_lift) == 2 and shafts_needed(pat_lift) == 3,
      f"distinct end columns in the drawdown: {shafts_needed(plain_lift)} for the warp-stripe strip, "
      f"{shafts_needed(pat_lift)} for the patterned strip")

# [2] plain weave alternates
alt = all(np.all(plain_lift[:, j][1:] != plain_lift[:, j][:-1]) for j in range(ENDS))
check(2, "every end goes over and under on alternate picks", alt and abs(plain_lift.mean() - 0.5) < 1e-9,
      f"each of {ENDS} ends changes side at every pick; {plain_lift.mean():.0%} of crossings lifted")

# [3] warp stripes run along the strip, weft blocks across it
warp_rows = plain_kind == 0
along = all(len(set(plain_vis[warp_rows[:, j], j])) == 1 for j in range(ENDS))
weft_rows = np.where(plain_kind[:, 0] == 1)[0]
across = all(len(set(plain_vis[i])) == 1 for i in weft_rows)
check(3, "warp stripes run along, weft blocks across", along and across,
      f"in warp-faced stretches every end keeps one colour down the strip; in {len(weft_rows)} weft-faced picks "
      f"every pick is one colour across")

# sew the cloth
cloth = []
for s in range(N_STRIPS):
    vis, lift, kind = strip(BLOCK if s % 2 else 0, patterned=(s % 3 != 1))
    cloth.append((vis, kind))
blocks = np.array([[int(cloth[s][1][j * BLOCK + 1, 0] != 0) for s in range(N_STRIPS)] for j in range(PICKS // BLOCK)])

# [4] checkerboard
cb = np.all(blocks[:, 1:] != blocks[:, :-1]) and np.all(blocks[1:] != blocks[:-1])
check(4, "shifting every other strip by a block gives a checkerboard", cb,
      f"{blocks.shape[0]} block rows x {N_STRIPS} strips: weft blocks alternate across every seam and along every strip")

# [5] block edges line up across seams
edges = [set(np.where(np.diff((cloth[s][1][:, 0] != 0).astype(int)) != 0)[0]) for s in range(N_STRIPS)]
check(5, "block edges meet at the seams", all(e == edges[0] for e in edges),
      f"all {N_STRIPS} strips change between warp- and weft-faced at the same {len(edges[0])} picks")

# [6] twelve strips make the sash
W = N_STRIPS * ENDS
check(6, "twelve strips of equal width", len(cloth) == 12 and all(c[0].shape == (PICKS, ENDS) for c in cloth),
      f"{len(cloth)} strips of {ENDS} ends each, {W} ends across the sewn cloth")

# [7] the pattern sits only in weft-faced blocks
pat_in_block = all(np.all(c[1][c[1] == 2] == 2) and not np.any((c[1] == 2) & (np.repeat(c[1][:, :1], ENDS, 1) == 0)) for c in cloth)
share_pat = np.mean([np.mean(c[1] == 2) for c in cloth])
check(7, "pattern wefts stay inside the weft blocks", pat_in_block and share_pat > 0,
      f"pattern floats cover {share_pat:.1%} of the cloth, all within weft-faced blocks")

# [8] warp colours mirror across each strip
mir = WARP == WARP[::-1]
check(8, "each strip's warp stripes mirror about its middle", mir,
      f"warp bands {' '.join(f'{c}' for c in dict.fromkeys(WARP))}... (6 gold, 3 green, 2 red, 2 gold, 2 red, 3 green, 6 gold) read the same from both edges")

# render
def rgb(vis):
    out = np.zeros(vis.shape + (3,))
    for k, c in PAL.items():
        out[vis == k] = c
    return out

def weave_texture(img, lift):
    """Darken the sunk thread at each crossing a little, to show the plain weave."""
    return img * np.where(lift[..., None], 1.0, 0.86)

strips = []
for s in range(N_STRIPS):
    vis, lift, kind = strip(BLOCK if s % 2 else 0, patterned=(s % 3 != 1))
    im = weave_texture(rgb(vis), lift)
    im = np.repeat(np.repeat(im, 2, 0), 2, 1)
    strips.append(im)
    strips.append(np.ones((im.shape[0], 1, 3)) * 0.35)        # seam
full = np.concatenate(strips[:-1], 1)
fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ax = fig.add_axes([0.02, 0.04, 0.5, 0.9]); ax.imshow(full[:560], interpolation="nearest"); ax.axis("off")
ax.set_title("twelve strips sewn edge to edge: warp stripes, weft blocks in a checkerboard", fontsize=11)
ax = fig.add_axes([0.55, 0.5, 0.2, 0.44]); ax.imshow(weave_texture(rgb(pat_vis), pat_lift)[30:110], interpolation="nearest")
ax.axis("off"); ax.set_title("one patterned strip, close up", fontsize=10)
ax = fig.add_axes([0.78, 0.5, 0.2, 0.44]); ax.imshow(pat_lift[30:110], cmap="gray_r", interpolation="nearest")
ax.axis("off"); ax.set_title(f"its lift plan: {shafts_needed(pat_lift)} shafts", fontsize=10)
ax = fig.add_axes([0.58, 0.08, 0.36, 0.32])
ax.imshow(blocks, cmap="Greys", interpolation="nearest", aspect="auto")
ax.set_xlabel("strip"); ax.set_ylabel("block row"); ax.set_title("weft-faced blocks (dark) across the strips", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
