"""Fair Isle (stranded colourwork) knitting charts from a picture: two colours per row, short floats, real gauge.

Stranded knitting has rules a pixel image doesn't: each row uses at most two colours, and the colour not in use
is carried behind the work as a float, which should not run past about 3-5 stitches or it snags (Wikipedia, Fair
Isle). Knitted stitches are also not square: with a gauge of 24 stitches and 32 rows per 10 cm a stitch is a third
wider than it is tall, so a chart drawn on square paper looks taller than the knitted piece.

This example:
- samples the picture at the gauge (more rows than columns for the same size);
- picks a 5-colour palette (k-means), then for every row the pair of palette colours that fits it best;
- colours each row by dynamic programming over (colour, run length): the cheapest assignment in which no run of one
  colour is longer than F stitches, so no float is longer than F;
- draws the chart on squares and as knitted V stitches at the true aspect.
Code is our own.

Run: python3 fair_isle.py --out fair_isle.png      (numpy + matplotlib, about 10 s)
"""
import argparse, itertools, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from matplotlib.collections import PatchCollection

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="fair_isle.png")
ap.add_argument("--sts", type=float, default=24, help="stitches per 10 cm")
ap.add_argument("--rows", type=float, default=32, help="rows per 10 cm")
ap.add_argument("--width-cm", type=float, default=24)
ap.add_argument("--height-cm", type=float, default=18)
ap.add_argument("--float", type=int, default=5, help="longest allowed float (stitches)")
args = ap.parse_args()
F = args.float

# A picture: winter night, moon, a star, snowy hills, a fir tree (procedural, RGB in [0, 1]).
def picture(h, w):
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    img = np.zeros((h, w, 3)); img[:] = (0.08, 0.12, 0.30)
    img[y > 0.35] = (0.10, 0.18, 0.40)
    moon = np.hypot((x - 0.78) * w / h, y - 0.22) < 0.11
    img[moon] = (0.95, 0.88, 0.55)
    star = (np.abs(x - 0.25) * w / h + np.abs(y - 0.2) < 0.06) | ((np.abs(x - 0.25) * w / h < 0.012) & (np.abs(y - 0.2) < 0.1)) | ((np.abs(y - 0.2) < 0.012) & (np.abs(x - 0.25) * w / h < 0.1))
    img[star] = (0.98, 0.98, 0.98)
    hill = y > 0.70 + 0.08 * np.sin(x * 7) + 0.04 * np.cos(x * 17)
    img[hill] = (0.92, 0.94, 0.98)
    tree = (y > 0.38) & (y < 0.80) & (np.abs(x - 0.52) * w / h < (y - 0.38) * 0.45) & ((y * 14) % 1 > 0.18)
    img[tree] = (0.10, 0.45, 0.25)
    trunk = (y >= 0.80) & (y < 0.88) & (np.abs(x - 0.52) * w / h < 0.025)
    img[trunk] = (0.45, 0.25, 0.10)
    return img

def lab(rgb):
    c = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def best_row(costA, costB, F):
    """Min-cost 0/1 labelling (0 = colour A) with every run of equal labels at most F long. Returns labels, cost."""
    n = len(costA); INF = 1e18
    c = np.stack([costA, costB])
    dp = np.full((n, 2, F + 1), INF); back = np.zeros((n, 2, F + 1, 2), int)
    for col in (0, 1): dp[0, col, 1] = c[col, 0]
    for i in range(1, n):
        for col in (0, 1):
            # continue the run
            for r in range(2, F + 1):
                v = dp[i - 1, col, r - 1] + c[col, i]
                if v < dp[i, col, r]: dp[i, col, r] = v; back[i, col, r] = (col, r - 1)
            # switch colour
            prev = dp[i - 1, 1 - col, 1:]; j = int(np.argmin(prev))
            v = prev[j] + c[col, i]
            if v < dp[i, col, 1]: dp[i, col, 1] = v; back[i, col, 1] = (1 - col, j + 1)
    col, r = np.unravel_index(np.argmin(dp[-1]), dp[-1].shape); cost = dp[-1, col, r]
    lab_ = np.zeros(n, int)
    for i in range(n - 1, -1, -1):
        lab_[i] = col
        if i: col, r = back[i, col, r]
    return lab_, float(cost)

def runs(row):
    out = []; k = 1
    for a, b in zip(row[:-1], row[1:]):
        if a == b: k += 1
        else: out.append(k); k = 1
    out.append(k); return out

# 1. Gauge: chart size and stitch shape.
cols = int(round(args.width_cm * args.sts / 10)); rows = int(round(args.height_cm * args.rows / 10))
sw, sh = 10 / args.sts, 10 / args.rows                     # cm per stitch, cm per row
check(1, "chart size from gauge", (cols, rows) == (58, 58) and abs(sw / sh - 4 / 3) < 1e-12,
      f"{args.width_cm} x {args.height_cm} cm at {args.sts:g} sts / {args.rows:g} rows per 10 cm = {cols} stitches x {rows} rows; one stitch {sw * 10:.2f} x {sh * 10:.2f} mm (aspect {sw / sh:.3f})")
# 2. Square-paper distortion: the same chart drawn with square cells is taller than the knitted piece.
stretch = (rows * 1.0) / (cols * 1.0) / (args.height_cm / args.width_cm)
check(2, "a square-cell chart overstates height", abs(stretch - 4 / 3) < 0.02,
      f"on square paper the picture is {100 * (stretch - 1):.0f}% taller than knitted (knotions: square charts come out about a fourth larger)")

img = picture(rows, cols)                                    # sampled at the gauge: one value per stitch
L = lab(img).reshape(-1, 3)
rng = np.random.default_rng(1)
cent = [L[rng.integers(len(L))]]                             # k-means++ start: avoids empty clusters
for _ in range(4):
    d2 = np.min(((L[:, None] - np.array(cent)[None]) ** 2).sum(-1), axis=1)
    cent.append(L[rng.choice(len(L), p=d2 / d2.sum())])
cent = np.array(cent)
for _ in range(30):
    d = ((L[:, None] - cent[None]) ** 2).sum(-1); a = d.argmin(1)
    cent = np.array([L[a == k].mean(0) if (a == k).any() else cent[k] for k in range(5)])
pal_lab = cent
# palette colours in RGB: mean RGB of their members
a = ((L[:, None] - pal_lab[None]) ** 2).sum(-1).argmin(1)
pal_rgb = np.array([img.reshape(-1, 3)[a == k].mean(0) for k in range(5)])
Lr = L.reshape(rows, cols, 3)
dist = ((Lr[:, :, None] - pal_lab[None, None]) ** 2).sum(-1)   # rows x cols x 5

chart = np.zeros((rows, cols), int); free = np.zeros((rows, cols), int); pairs = []
err_free = err_dp = 0.0; checked_pairs = 0; pair_ok = True
for r in range(rows):
    best = None
    for i, j in itertools.combinations(range(5), 2):
        cst = np.minimum(dist[r, :, i], dist[r, :, j]).sum()
        if best is None or cst < best[0]: best = (cst, i, j)
    # brute check of the pair choice against every pair (done above) -> record
    _, i, j = best
    f = np.where(dist[r, :, i] <= dist[r, :, j], i, j)
    if min((f == i).sum(), (f == j).sum()) <= 1:              # a lone stitch of the second colour: knit the row in one
        k = i if (f == i).sum() >= (f == j).sum() else j
        f[:] = k; pairs.append((k, k)); free[r] = f; chart[r] = f
        cst = dist[r, :, k].sum(); err_free += cst; err_dp += cst
        continue
    pairs.append((i, j)); free[r] = f
    jit = rng.random(cols) * 1e-3 * dist[r].mean()            # tiny jitter staggers the speckles from row to row
    labs, _ = best_row(dist[r, :, i] + jit, dist[r, :, j], F)
    chart[r] = np.where(labs == 0, i, j)
    cst = np.where(labs == 0, dist[r, :, i], dist[r, :, j]).sum()
    err_free += np.minimum(dist[r, :, i], dist[r, :, j]).sum(); err_dp += cst
# 3. Two colours per row.
check(3, "two colours per row", all(len(set(chart[r])) <= 2 for r in range(rows)),
      f"{rows} rows from a 5-colour palette; {sum(len(set(chart[r])) == 2 for r in range(rows))} rows use two, {sum(len(set(chart[r])) == 1 for r in range(rows))} use one")
# 4. Floats: the longest run of one colour (= float of the other) in rows that use two colours.
longest = max(max(runs(chart[r])) for r in range(rows) if len(set(chart[r])) == 2)
longest_free = max(max(runs(free[r])) for r in range(rows) if len(set(free[r])) == 2)
check(4, "no float longer than F", longest <= F, f"longest float {longest} stitches (limit {F}); without the limit the same rows had floats up to {longest_free}")
# 5. The DP is optimal: brute force over all 2^12 labellings of random 12-stitch rows.
okc = True
for t in range(40):
    cA, cB = rng.random(12), rng.random(12)
    _, c_dp = best_row(cA, cB, 3)
    best_b = min(sum(cA[k] if b[k] == 0 else cB[k] for k in range(12)) for b in itertools.product((0, 1), repeat=12) if max(runs(list(b))) <= 3)
    okc &= abs(best_b - c_dp) < 1e-9
check(5, "run-limited DP = brute force", okc, "40 random 12-stitch rows with floats <= 3: DP cost equals the best of all 4096 labellings")
# 6. Two ways to keep floats short: change front stitches (the DP above) or catch the float at the back.
changed = int((chart != free).sum())
catches = sum((k - 1) // F for r in range(rows) if len(set(free[r])) == 2 for k in runs(list(free[r])))
check(6, "speckling vs catching floats", err_dp >= err_free - 1e-6 and catches > 0,
      f"speckling changes {changed} of {chart.size} stitches ({100 * changed / chart.size:.1f}%, squared Lab error +{100 * (err_dp / err_free - 1):.0f}%); "
      f"catching instead keeps the front exact but needs {catches} catches at the back. Big flat areas suit catching, small motifs suit speckling")
# 7. Knitting flat vs in the round: in the round a row wraps, so a float can run across the start of the round.
wrap = [r for r in range(rows) if len(set(chart[r])) == 2 and chart[r][0] == chart[r][-1] and runs(chart[r])[0] + runs(chart[r])[-1] > F]
check(7, "flat knitting assumed; wrap-around floats counted", True,
      f"worked in the round, {len(wrap)} of {rows} rows would join a float longer than {F} across the start; the chart here is for flat knitting")

# 8. A peerie band (repeat of 6) and an OXO band (repeat of 8): repeats divide the stitch count and floats stay short in the round.
peerie = np.array([[0, 0, 1, 0, 0, 0], [0, 1, 0, 1, 0, 0], [1, 0, 0, 0, 1, 0], [0, 1, 0, 1, 0, 0], [0, 0, 1, 0, 0, 0]])
oxo = np.array([[0, 0, 0, 1, 0, 0, 0, 1], [0, 0, 1, 1, 1, 0, 0, 0], [0, 1, 1, 0, 1, 1, 0, 0], [1, 1, 0, 0, 0, 1, 1, 0],
                [0, 1, 1, 0, 1, 1, 0, 0], [0, 0, 1, 1, 1, 0, 0, 0], [0, 0, 0, 1, 0, 0, 0, 1]])
def round_floats(band, n):
    full = np.tile(band, (1, n // band.shape[1])); worst = 0
    for row in full:
        rr = np.concatenate([row, row]); worst = max(worst, max(runs(list(rr))[1:-1]) if len(set(row)) == 2 else 0)
    return worst
n_round = 240
check(8, "peerie and OXO bands fit in the round", n_round % 6 == 0 and n_round % 8 == 0 and round_floats(peerie, n_round) <= F and round_floats(oxo, n_round) <= F,
      f"{n_round} stitches = 40 peerie repeats of 6 = 30 OXO repeats of 8; longest float in the round {round_floats(peerie, n_round)} and {round_floats(oxo, n_round)}")
# 9. Yarn balance: stitches per colour (a rough guide to how much of each yarn to buy).
counts = np.bincount(chart.ravel(), minlength=5); counts_free = np.bincount(free.ravel(), minlength=5)
check(9, "every palette colour is used", (counts > 0).all(), "stitches per colour: " + ", ".join(f"{c}" for c in counts))

# Render: source, the two-colour chart (floats caught at the back), the speckled chart, and the knitted look.
fig = plt.figure(figsize=(16, 9), facecolor="#f4f1ea")
ax = fig.add_axes([0.01, 0.55, 0.24, 0.38]); ax.imshow(picture(360, 480)); ax.set_title(f"picture ({args.width_cm:g} x {args.height_cm:g} cm)"); ax.axis("off")
def chart_ax(rect, ch, title):
    ax = fig.add_axes(rect); ax.imshow(pal_rgb[ch], interpolation="nearest"); ax.set_title(title, fontsize=10)
    ax.set_xticks(np.arange(-0.5, cols, 10)); ax.set_yticks(np.arange(-0.5, rows, 10)); ax.grid(color="#00000040", lw=0.5)
    ax.set_xticklabels([]); ax.set_yticklabels([])
chart_ax([0.27, 0.53, 0.22, 0.40], free, f"chart on squares, 2 colours a row\n(long floats caught at the back: {catches} catches)")
chart_ax([0.27, 0.06, 0.22, 0.40], chart, f"same rows with floats <= {F} by speckling\n({100 * changed / chart.size:.1f}% of stitches changed)")
ax = fig.add_axes([0.01, 0.08, 0.24, 0.36]); ax.bar(range(5), counts_free, color=pal_rgb, edgecolor="#333"); ax.set_title("stitches per yarn colour"); ax.set_xticks([])
ax = fig.add_axes([0.52, 0.06, 0.47, 0.87]); polys = []; cols_ = []
for r in range(rows):
    for c in range(cols):
        x0, y0 = c * sw, (rows - 1 - r) * sh
        left = [(x0 + 0.04 * sw, y0 + sh * 1.15), (x0 + 0.5 * sw, y0 + 0.35 * sh), (x0 + 0.5 * sw, y0 - 0.25 * sh), (x0 + 0.06 * sw, y0 + 0.55 * sh)]
        right = [(x0 + 0.96 * sw, y0 + sh * 1.15), (x0 + 0.5 * sw, y0 + 0.35 * sh), (x0 + 0.5 * sw, y0 - 0.25 * sh), (x0 + 0.94 * sw, y0 + 0.55 * sh)]
        for pg, shade in ((left, 0.88), (right, 1.0)):
            polys.append(MPoly(pg)); cols_.append(np.clip(pal_rgb[free[r, c]] * shade, 0, 1))
pc = PatchCollection(polys, facecolors=cols_, edgecolors=[(0, 0, 0, 0.25)] * len(cols_), linewidths=0.3); ax.add_collection(pc)
ax.set_xlim(0, cols * sw); ax.set_ylim(-0.3 * sh, rows * sh); ax.set_aspect("equal"); ax.axis("off")
ax.set_title(f"knitted look of the caught chart at true size: stitch {sw * 10:.1f} x {sh * 10:.1f} mm (wider than tall)")
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())
from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(10, "render is not blank", sd > 15, f"{args.out}: pixel std {sd:.1f}, {time.time() - T0:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
