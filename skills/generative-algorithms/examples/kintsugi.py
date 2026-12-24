"""Kintsugi: break a plate with impact cracks, then mend it with gold seams, a gold fill and a patch.

Kintsugi mends broken pottery with urushi lacquer dusted or mixed with powdered gold. Its styles include the
crack (hibi: gold along the joins), the piece method (kake: a missing area built up wholly in gold) and the
joint call (yobitsugi: a similar but non-matching fragment set in its place). A blow on a brittle plate or
pane gives radial cracks out from the impact point and concentric cracks around it, and a crack stops when
it meets a crack that was already there, which is how glass analysts tell which of two impacts came later.

Our model (own code, written from those descriptions):
- cracks are traced pixel by pixel on a raster. Radial cracks leave the impact point with a slowly
  wandering heading; concentric cracks run around the impact from one radial to the next with a wobble that
  fades at both ends. A crack stops at the rim or when it touches another crack, and we record which;
- a second, later impact is traced after the first, so its cracks end on the older ones;
- shards are the 4-connected pieces of the plate left between crack pixels (cv2.connectedComponents);
- the mend: gold seams of varying width along every crack, one small shard lost and filled with gold, one
  shard replaced by a fragment of a different glaze.

Run: python3 kintsugi.py --out kintsugi.png      (numpy + opencv + matplotlib, about 5 s)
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
ap.add_argument("--out", default="kintsugi.png")
args = ap.parse_args()

S = 520
C = (S - 1) / 2
R = 240.0                                     # plate radius in pixels
rng = np.random.default_rng(4)
yy, xx = np.mgrid[0:S, 0:S].astype(float)
disc = np.hypot(yy - C, xx - C) <= R

label = np.zeros((S, S), np.int32)            # crack id per pixel, 0 = none
cracks = {}                                   # id -> dict(impact, kind, pts, end, hit)


def trace(cid, impact, kind, points, ignore, ignore_px):
    """Walk through a list of float points, writing crack cid. Stop at the rim or on touching another crack.
    `ignore` are crack ids that do not stop us during the first `ignore_px` pixels (where we start)."""
    pts, end, hit = [], "open", None
    last = None
    for (py, px) in points:
        iy, ix = int(round(py)), int(round(px))
        if (iy, ix) == last:
            continue
        if not (0 <= iy < S and 0 <= ix < S) or not disc[iy, ix]:
            end = "rim"; break
        nb = label[max(iy - 1, 0):iy + 2, max(ix - 1, 0):ix + 2]
        others = set(np.unique(nb)) - {0, cid}
        if len(pts) < ignore_px:
            others -= set(ignore)
        if others:
            end, hit = "crack", sorted(others)[0]
            pts.append((iy, ix)); label[iy, ix] = cid
            break
        pts.append((iy, ix)); label[iy, ix] = cid
        last = (iy, ix)
    cracks[cid] = dict(impact=impact, kind=kind, pts=pts, end=end, hit=hit)


def impact_cracks(impact, cy, cx, K, radii, next_id):
    radial_ids = []
    base = rng.uniform(0, 2 * np.pi)
    for k in range(K):
        th = base + 2 * np.pi * k / K + rng.normal(0, 0.18)
        pts, y, x = [], cy, cx
        for _ in range(2000):
            pts.append((y, x))
            th += rng.normal(0, 0.035)
            y += 0.5 * np.sin(th); x += 0.5 * np.cos(th)
        trace(next_id, impact, "radial", pts, list(radial_ids), 6)
        radial_ids.append(next_id); next_id += 1
    # order radials by heading so arcs join neighbours
    def heading(cid):
        p = cracks[cid]["pts"]
        q = p[min(12, len(p) - 1)]
        return np.arctan2(q[0] - cy, q[1] - cx)
    radial_ids.sort(key=heading)
    for r in radii:
        for k in range(K):
            a, b = radial_ids[k], radial_ids[(k + 1) % K]
            pa, pb = np.array(cracks[a]["pts"], float), np.array(cracks[b]["pts"], float)
            da, db = np.hypot(pa[:, 0] - cy, pa[:, 1] - cx), np.hypot(pb[:, 0] - cy, pb[:, 1] - cx)
            if da.max() < r or db.max() < r or rng.random() > 0.8:
                continue
            p0, p1 = pa[np.argmin(np.abs(da - r))], pb[np.argmin(np.abs(db - r))]
            t0 = np.arctan2(p0[0] - cy, p0[1] - cx)
            t1 = np.arctan2(p1[0] - cy, p1[1] - cx)
            dt = (t1 - t0) % (2 * np.pi)
            if dt > np.pi:                 # neighbours should be less than half a turn apart
                continue
            n = int(r * dt * 3) + 4
            s = np.linspace(0, 1, n)
            r0, r1 = np.hypot(*(p0 - [cy, cx])), np.hypot(*(p1 - [cy, cx]))
            wob = 0.05 * r * np.sin(np.pi * s) * np.sin(2 * np.pi * s * rng.uniform(0.5, 1.2) + rng.uniform(0, 6))
            rad = r0 + (r1 - r0) * s + wob
            ang = t0 + dt * s
            pts = list(zip(cy + rad * np.sin(ang), cx + rad * np.cos(ang)))
            trace(next_id, impact, "concentric", pts, [a], 4)
            next_id += 1
    return next_id


nid = impact_cracks(1, C + 20, C + 30, 9, [45, 95, 160], 1)
nid = impact_cracks(2, C - 85, C - 110, 6, [30, 62], nid)
crack = label > 0

# [1] radials start at their impact
starts = {1: (C + 20, C + 30), 2: (C - 85, C - 110)}
rad = [c for c in cracks.values() if c["kind"] == "radial"]
ok1 = all(np.hypot(c["pts"][0][0] - starts[c["impact"]][0], c["pts"][0][1] - starts[c["impact"]][1]) < 1.5 for c in rad)
n1 = sum(1 for c in rad if c["impact"] == 1); n2 = len(rad) - n1
check(1, "radial cracks leave the impact points", ok1,
      f"{n1} radials from the first impact and {n2} from the second all start within 1.5 px of their impact")

# [2] every crack ends at the rim or on another crack
ends = [c["end"] for c in cracks.values()]
ok2 = all(e in ("rim", "crack") for e in ends)
check(2, "no crack stops in the middle of the plate", ok2,
      f"{len(cracks)} cracks: {ends.count('rim')} end at the rim, {ends.count('crack')} on an older crack, "
      f"{ends.count('open')} loose")

# [3] the order of impacts can be read back
two_on_one = sum(1 for c in cracks.values() if c["impact"] == 2 and c["end"] == "crack" and cracks[c["hit"]]["impact"] == 1)
one_on_two = sum(1 for c in cracks.values() if c["impact"] == 1 and c["end"] == "crack" and cracks[c["hit"]]["impact"] == 2)
inferred = "second impact later" if two_on_one > 0 and one_on_two == 0 else "unclear"
check(3, "the later impact's cracks end on the earlier ones", inferred == "second impact later",
      f"{two_on_one} cracks of the second impact stop on cracks of the first, {one_on_two} the other way: "
      f"read back as '{inferred}'")

# [4] concentric cracks stay near their radius
devs = []
for c in cracks.values():
    if c["kind"] == "concentric" and len(c["pts"]) > 10:
        p = np.array(c["pts"], float)
        d = np.hypot(p[:, 0] - starts[c["impact"]][0], p[:, 1] - starts[c["impact"]][1])
        devs.append(d.std() / d.mean())
conc = sum(1 for c in cracks.values() if c["kind"] == "concentric")
check(4, "concentric cracks circle the impact", len(devs) >= 10 and max(devs) < 0.15,
      f"{conc} concentric cracks; their distance to the impact varies by at most {max(devs):.1%} of its mean")

# shards
open_ = (disc & ~crack).astype(np.uint8)
nlab, shard = cv2.connectedComponents(open_, connectivity=4)
areas = np.bincount(shard.ravel())[1:]
crumbs = np.isin(shard, 1 + np.nonzero(areas < 20)[0])   # slivers where radials meet: they become gold
crack = crack | crumbs
open_ = (disc & ~crack).astype(np.uint8)
nlab, shard = cv2.connectedComponents(open_, connectivity=4)
areas = np.bincount(shard.ravel())[1:]
keep = np.arange(1, nlab)

# [5] shards add up and are smallest near the impact
cent = np.array([[yy[shard == k].mean(), xx[shard == k].mean()] for k in keep])
dist1 = np.hypot(cent[:, 0] - starts[1][0], cent[:, 1] - starts[1][1])
near_med = np.median(areas[dist1 < 70]) if (dist1 < 70).any() else 0
far_med = np.median(areas[dist1 > 160])
ok5 = areas.sum() + (crack & disc).sum() == disc.sum() and near_med < far_med
check(5, "shards cover the plate and are smallest near the blow", ok5,
      f"{nlab - 1} shards ({crumbs.sum()} px of slivers under 20 px turned to gold); shard area + crack area = plate area exactly; median shard near the first impact "
      f"{near_med:.0f} px vs {far_med:.0f} px far from it")

# [6] the crack network is one piece of gold
nc, cl = cv2.connectedComponents(crack.astype(np.uint8), connectivity=8)
check(6, "every seam joins the rest", nc - 1 == 1,
      f"crack pixels form {nc - 1} connected network (both impacts joined where the later cracks stopped)")

# the mend
wnoise = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 6)
wnoise /= wnoise.std()
seam = cv2.dilate(crack.astype(np.uint8), np.ones((3, 3), np.uint8))
wide = cv2.dilate(seam, np.ones((3, 3), np.uint8)) & (wnoise > 0.3)
seam = (seam | wide).astype(bool) & disc
small = [k for k in keep if 250 < areas[k - 1] < 900]
lost = min(small, key=lambda k: dist1[k - 1]) if small else keep[np.argmin(areas)]
mid = [k for k in keep if 2500 < areas[k - 1] < 9000 and k != lost]
cand = [k for k in mid if np.hypot(cent[k - 1, 0] - C, cent[k - 1, 1] - C) > 150] or mid
patch = cand[0]
gold = seam | (shard == lost)

# glazes
r = np.hypot(yy - C, xx - C) / R
grain = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 1.2)
celadon = np.array([0.58, 0.74, 0.67])
glaze = celadon * (1.02 - 0.12 * r ** 3)[..., None] + 0.02 * grain[..., None]
rim = (r > 0.93) & disc
glaze[rim] *= 0.86
iron = np.array([0.52, 0.29, 0.17])
speck = (cv2.GaussianBlur(rng.random((S, S)).astype(np.float32), (0, 0), 0.8) > 0.62)
patch_glaze = iron * (1.0 - 0.1 * r)[..., None] + 0.03 * grain[..., None]
patch_glaze[speck] *= 0.6
img = np.ones((S, S, 3)) * np.array([0.94, 0.92, 0.88])
img[disc] = glaze[disc]
pm = shard == patch
img[pm] = patch_glaze[pm]
dist = cv2.distanceTransform(gold.astype(np.uint8), cv2.DIST_L2, 3)
shine = 0.78 + 0.35 * np.clip(dist / 2.5, 0, 1) - 0.12 * np.clip(dist / 6, 0, 1) + 0.05 * wnoise
goldc = np.array([0.86, 0.66, 0.26])
img[gold] = np.clip(goldc * shine[gold][:, None], 0, 1)

# [7] kake: the lost shard is all gold
lost_px = shard == lost
check(7, "the lost piece is filled wholly with gold", gold[lost_px].all(),
      f"a {lost_px.sum()} px shard near the blow is built up in gold; gold covers {gold[disc].mean():.1%} of the plate")

# [8] yobitsugi: the patch fits the hole exactly but its glaze differs
def lab(c):
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = lin @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])
inside = pm & ~gold
other = disc & ~pm & ~gold
dE = np.linalg.norm(lab(img[inside].mean(0)) - lab(img[other].mean(0)))
ring_ = cv2.dilate(pm.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~pm
sealed = (ring_ & disc & ~crack).sum()
check(8, "the joint-call patch fills its hole with another glaze", sealed == 0 and dE > 15,
      f"patch of {pm.sum()} px is bounded only by cracks and the rim ({sealed} px of its border touch glaze), so it "
      f"sits wholly inside gold seams; glaze Delta E {dE:.0f} from the plate")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ex = np.ones((S, S, 3)) * np.array([0.94, 0.92, 0.88])
for k in keep:
    if k == lost:
        continue
    m = shard == k
    d = np.array([cent[k - 1, 0] - C, cent[k - 1, 1] - C])
    off = (d / (np.linalg.norm(d) + 1e-9) * (4 + 10 * np.linalg.norm(d) / R)).round().astype(int)
    ys, xs = np.nonzero(m)
    ys2, xs2 = np.clip(ys + off[0], 0, S - 1), np.clip(xs + off[1], 0, S - 1)
    ex[ys2, xs2] = glaze[ys, xs]
ax = fig.add_axes([0.01, 0.2, 0.3, 0.68]); ax.imshow(ex); ax.axis("off")
ax.set_title(f"broken: {nlab - 1} shards from two blows (one shard lost)", fontsize=11)
ax = fig.add_axes([0.32, 0.04, 0.42, 0.9]); ax.imshow(np.clip(img, 0, 1)); ax.axis("off")
ax.set_title("mended: gold seams (hibi), gold fill (kake), iron-glaze patch (yobitsugi)", fontsize=11)
net = np.ones((S, S, 3)) * np.array([0.94, 0.92, 0.88])
net[disc] = [0.97, 0.96, 0.93]
net[label > 0] = [0.2, 0.35, 0.6]
net[(label > 0) & np.isin(label, [c for c, v in cracks.items() if v["impact"] == 2])] = [0.75, 0.25, 0.2]
ax = fig.add_axes([0.75, 0.42, 0.24, 0.48]); ax.imshow(net); ax.axis("off")
for c in cracks.values():
    if c["end"] == "crack" and c["impact"] == 2:
        ax.plot(c["pts"][-1][1], c["pts"][-1][0], "o", ms=3, color="black")
ax.set_title("cracks by impact (blue first, red later);\ndots: later cracks stopping on older ones", fontsize=9)
ax = fig.add_axes([0.79, 0.08, 0.19, 0.27])
ax.scatter(dist1, areas, s=8, color="#4a6fa5"); ax.set_yscale("log")
ax.set_xlabel("shard distance from first impact (px)", fontsize=8); ax.set_ylabel("shard area (px)", fontsize=8)
ax.set_facecolor("#efe9dd"); ax.tick_params(labelsize=7)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
