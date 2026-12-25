"""Decorative mosaic: square tesserae that line up along chosen edges (after Hausner, Simulating Decorative
Mosaics, SIGGRAPH 2001).

Hausner packs square tiles that follow edges in a picture by changing the distance in a centroidal Voronoi
diagram: an ordinary CVT settles into hexagons, but if each site measures distance with a square metric
whose axes turn with a direction field, the cells become squares in curving rows. The direction field
comes from the distance to the feature edges (its gradient), so rows run parallel to every edge. Tiles keep
off the edges themselves, and each tile takes the mean colour of the picture under it. Hausner draws the
square cones on graphics hardware; we do the same z-buffer per site on the CPU, in a small window.

Everything here is our own code: a picture with sun, waves and sky, its region borders as the edges, the
distance and its gradient, Lloyd iterations with a rotated Chebyshev (L-infinity) metric limited to the
site's own region, and a grouted render. A Euclidean run from the same seeds is the control.

Run: python3 decorative_mosaic.py --out decorative_mosaic.png      (numpy + opencv + matplotlib, about 10 s)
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
ap.add_argument("--out", default="decorative_mosaic.png")
ap.add_argument("--tiles", type=int, default=800)
ap.add_argument("--iters", type=int, default=40)
args = ap.parse_args()

S = 360
yy, xx = np.mgrid[0:S, 0:S].astype(float)

# picture: regions and colours
label = np.zeros((S, S), np.int32)                         # 0 sky
wave1 = 225 + 14 * np.sin(xx / 34.0) + 6 * np.sin(xx / 13.0 + 1)
wave2 = 290 + 12 * np.sin(xx / 27.0 + 2)
label[yy > wave1] = 1                                       # sea
label[yy > wave2] = 2                                       # deep sea
sun = np.hypot(yy - 110, xx - 235) < 58
label[sun] = 3
label[np.hypot(yy - 110, xx - 235) < 30] = 4                # sun core
colours = {0: (0.53, 0.72, 0.86), 1: (0.13, 0.45, 0.62), 2: (0.07, 0.25, 0.42),
           3: (0.98, 0.72, 0.20), 4: (0.93, 0.35, 0.13)}
pic = np.zeros((S, S, 3))
for k, c in colours.items():
    pic[label == k] = c
pic[label == 0] *= (0.85 + 0.25 * (1 - yy[label == 0] / S))[:, None]

# feature edges = region borders; distance and direction field
edge = np.zeros((S, S), bool)
edge[:-1] |= label[:-1] != label[1:]
edge[:, :-1] |= label[:, :-1] != label[:, 1:]
dist = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 5)
gy, gx = np.gradient(cv2.GaussianBlur(dist, (0, 0), 1.5))
theta_field = np.arctan2(gy, gx)

side = math.sqrt(S * S / args.tiles)
rng = np.random.default_rng(2)
free = np.argwhere(~edge)
seeds = free[rng.choice(len(free), args.tiles, replace=False)].astype(float) + rng.uniform(-.4, .4, (args.tiles, 2))


def assign(seeds, square):
    """z-buffer of every site's cone over a window; returns tile id per pixel (-1 = none)."""
    zbuf = np.full((S, S), np.inf)
    ids = np.full((S, S), -1, np.int32)
    h = int(math.ceil(1.9 * side))
    for k, (sy, sx) in enumerate(seeds):
        iy, ix = int(round(sy)), int(round(sx))
        y0, y1, x0, x1 = max(iy - h, 0), min(iy + h + 1, S), max(ix - h, 0), min(ix + h + 1, S)
        dy, dx = yy[y0:y1, x0:x1] - sy, xx[y0:y1, x0:x1] - sx
        if square:
            th = theta_field[min(max(iy, 0), S - 1), min(max(ix, 0), S - 1)]
            c, s = math.cos(th), math.sin(th)
            d = np.maximum(np.abs(dx * c + dy * s), np.abs(-dx * s + dy * c))
        else:
            d = np.hypot(dx, dy)
        lab = label[min(max(iy, 0), S - 1), min(max(ix, 0), S - 1)]
        d = np.where((label[y0:y1, x0:x1] == lab) & ~edge[y0:y1, x0:x1], d, np.inf)
        z = zbuf[y0:y1, x0:x1]
        better = d < z
        z[better] = d[better]
        ids[y0:y1, x0:x1][better] = k
    return ids


def lloyd(seeds, square, iters):
    moves = []
    for _ in range(iters):
        ids = assign(seeds, square)
        m = ids >= 0
        cnt = np.bincount(ids[m], minlength=len(seeds))
        cy = np.bincount(ids[m], weights=yy[m], minlength=len(seeds))
        cx = np.bincount(ids[m], weights=xx[m], minlength=len(seeds))
        new = seeds.copy()
        ok = cnt > 0
        new[ok, 0], new[ok, 1] = cy[ok] / cnt[ok], cx[ok] / cnt[ok]
        moves.append(float(np.hypot(*(new - seeds).T).mean()))
        seeds = new
    return seeds, assign(seeds, square), moves


seeds_sq, ids_sq, mv = lloyd(seeds.copy(), True, args.iters)
seeds_eu, ids_eu, mv_eu = lloyd(seeds.copy(), False, args.iters)
N = len(seeds_sq)

# [1] no tile crosses an edge
straddle = 0
for k in range(N):
    labs = np.unique(label[ids_sq == k])
    straddle += len(labs) > 1
check(1, "no tile crosses a feature edge", straddle == 0,
      f"{straddle} of {N} tiles cover more than one region; edge pixels belong to no tile")

# [2] Lloyd settles
check(2, "Lloyd iterations settle", mv[-1] < 0.15 * mv[0],
      f"mean site move {mv[0]:.2f} px in the first iteration, {mv[-1]:.2f} px in iteration {len(mv)}")

# per-tile shape measures
border = cv2.dilate(edge.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
border[:2] = border[-2:] = True
border[:, :2] = border[:, -2:] = True


def tile_stats(ids, seeds):
    """For interior tiles: fill of the best square (fill ratio), its angle, area."""
    out = []
    order = np.argsort(ids.ravel())
    sid = ids.ravel()[order]
    starts = np.searchsorted(sid, np.arange(N))
    ends = np.searchsorted(sid, np.arange(N), side="right")
    py, px = (yy.ravel()[order], xx.ravel()[order])
    bflat = border.ravel()[order]
    angs = np.radians(np.arange(0, 90, 2))
    for k in range(N):
        a, b = starts[k], ends[k]
        if b - a < 10 or bflat[a:b].any():
            continue
        y_, x_ = py[a:b] - py[a:b].mean(), px[a:b] - px[a:b].mean()
        best = None
        for t in angs:
            u = x_ * math.cos(t) + y_ * math.sin(t)
            v = -x_ * math.sin(t) + y_ * math.cos(t)
            box = (u.max() - u.min() + 1) * (v.max() - v.min() + 1)
            if best is None or box < best[0]:
                best = (box, t)
        out.append((k, (b - a) / best[0], best[1], b - a))
    return out

st_sq, st_eu = tile_stats(ids_sq, seeds_sq), tile_stats(ids_eu, seeds_eu)
def near_rows(stats, sd):
    return [s[1] for s in stats if dist[int(sd[s[0]][0]), int(sd[s[0]][1])] < 2.2 * side]
fill_sq = np.median([s[1] for s in st_sq]); fill_eu = np.median([s[1] for s in st_eu])
nr_sq, nr_eu = np.median(near_rows(st_sq, seeds_sq)), np.median(near_rows(st_eu, seeds_eu))

# [3] squares, not hexagons
check(3, "the turned square metric makes tiles squarer than the control", nr_sq > nr_eu + 0.02 and fill_sq > fill_eu + 0.02,
      f"median share of its tightest bounding box that a tile fills, in the two rows next to the edges: {nr_sq:.2f} "
      f"with the square metric vs {nr_eu:.2f} Euclidean (hexagons); over all inner tiles {fill_sq:.2f} vs {fill_eu:.2f}, "
      f"(from random sites the tiles are only partly square; rows from two edges meet unevenly in between)")

# [4] rows follow edges
near = []
for k, fill, ang, area_ in st_sq:
    sy, sx = seeds_sq[k]
    d = dist[int(sy), int(sx)]
    if d < 1.6 * side:
        tang = theta_field[int(sy), int(sx)] + math.pi / 2
        diff = abs(((ang - tang) + math.pi / 4) % (math.pi / 2) - math.pi / 4)
        near.append(math.degrees(diff))
near_eu = []
for k, fill, ang, area_ in st_eu:
    sy, sx = seeds_eu[k]
    if dist[int(sy), int(sx)] < 1.6 * side:
        tang = theta_field[int(sy), int(sx)] + math.pi / 2
        near_eu.append(math.degrees(abs(((ang - tang) + math.pi / 4) % (math.pi / 2) - math.pi / 4)))
check(4, "tiles next to an edge line up with it", np.median(near) < 8 and np.median(near) < np.median(near_eu) - 5,
      f"median angle between a tile's sides and the nearby edge {np.median(near):.1f} degrees over {len(near)} "
      f"tiles ({np.median(near_eu):.1f} for the Euclidean control)")

# [5] first rows sit half a tile off the edge
dseed = np.array([dist[int(y_), int(x_)] for y_, x_ in seeds_sq])
first = dseed[dseed < side]
cv_first = np.std(first) / np.mean(first)
check(5, "the first row runs at an even distance from the edge", cv_first < 0.35 and abs(np.mean(first) - side / 2) < 0.3 * side,
      f"{len(first)} tiles of the first row sit {np.mean(first):.1f} px from the edge on average (half a tile is "
      f"{side / 2:.1f} px), spread {cv_first:.0%}")

# [6] even sizes
ids0 = assign(seeds, True)
areas0 = np.bincount(ids0[ids0 >= 0], minlength=N)
cv_after = np.std([s[3] for s in st_sq]) / np.mean([s[3] for s in st_sq])
cv_before = np.std(areas0[areas0 > 0]) / np.mean(areas0[areas0 > 0])
check(6, "Lloyd evens out the tile sizes", cv_after < 0.5 * cv_before,
      f"spread of tile areas {cv_before:.0%} from random sites, {cv_after:.0%} after Lloyd")

# render with grout and per-tile colour
mean_col = np.zeros((N, 3))
m = ids_sq >= 0
cnt = np.bincount(ids_sq[m], minlength=N)
for ch in range(3):
    mean_col[:, ch] = np.bincount(ids_sq[m], weights=pic[..., ch][m], minlength=N) / np.maximum(cnt, 1)
glaze = np.clip(mean_col * (1 + rng.normal(0, 0.05, (N, 1))), 0, 1)
same = np.ones((S, S), bool)
for dy, dx in ((0, -1), (-1, 0)):                      # one-pixel grout: compare with right and lower neighbour
    same &= np.roll(np.roll(ids_sq, dy, 0), dx, 1) == ids_sq
inner = m & same
grout = np.array([0.86, 0.84, 0.80])
img = np.ones((S, S, 3)) * grout
img[inner] = glaze[ids_sq[inner]]
shade = cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 0.8)
img = img * (0.88 + 0.12 * shade[..., None])

# [7] grout share
g = 1 - inner.mean()
check(7, "grout takes a fair share", 0.08 < g < 0.35, f"grout and edge gaps cover {g:.0%} of the picture")

# [8] colour fidelity seen from afar
def lab(c):
    c = np.clip(c, 0, 1)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = lin @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
tiles_only = np.where(inner[..., None], img, pic)
far = cv2.GaussianBlur(tiles_only.astype(np.float32), (0, 0), 4)
ref = cv2.GaussianBlur(pic.astype(np.float32), (0, 0), 4)
dE = float(np.linalg.norm(lab(far) - lab(ref), axis=-1).mean())
check(8, "the mosaic keeps the picture's colours", dE < 6,
      f"mean Delta E {dE:.1f} between tiles (glaze jitter 5%) and the picture after a 4 px blur")

fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ax = fig.add_axes([0.30, 0.04, 0.42, 0.9]); ax.imshow(np.clip(img, 0, 1)); ax.axis("off")
ax.set_title(f"{N} tesserae in rows along the edges (turned square metric, {args.iters} Lloyd steps)", fontsize=11)
ax = fig.add_axes([0.02, 0.52, 0.25, 0.42]); ax.imshow(pic); ax.contour(edge, [0.5], colors="k", linewidths=0.6)
ax.axis("off"); ax.set_title("picture and feature edges", fontsize=10)
ax = fig.add_axes([0.02, 0.06, 0.25, 0.42])
ax.imshow(dist, cmap="magma"); ax.quiver(xx[::18, ::18], yy[::18, ::18], np.cos(theta_field[::18, ::18]),
                                          np.sin(theta_field[::18, ::18]), color="w", scale=30)
ax.axis("off"); ax.set_title("distance to edges and its direction field", fontsize=10)
eu = np.ones((S, S, 3)) * grout
same_e = np.ones((S, S), bool)
for dy, dx in ((0, -1), (-1, 0)):
    same_e &= np.roll(np.roll(ids_eu, dy, 0), dx, 1) == ids_eu
ie = (ids_eu >= 0) & same_e
eu[ie] = (np.arange(N)[:, None] * [0.37, 0.61, 0.83] % 1 * 0.5 + 0.3)[ids_eu[ie]]
sq = np.ones((S, S, 3)) * grout
sq[inner] = (np.arange(N)[:, None] * [0.37, 0.61, 0.83] % 1 * 0.5 + 0.3)[ids_sq[inner]]
ax = fig.add_axes([0.74, 0.52, 0.24, 0.42]); ax.imshow(eu[180:300, 0:120]); ax.axis("off")
ax.set_title(f"Euclidean CVT: hexagons (fill {fill_eu:.2f})", fontsize=10)
ax = fig.add_axes([0.74, 0.06, 0.24, 0.42]); ax.imshow(sq[180:300, 0:120]); ax.axis("off")
ax.set_title(f"turned square metric: squarer, in rows (fill {fill_sq:.2f})", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
