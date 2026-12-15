"""Lightform-style "scan -> projector-view image -> vision-assisted masks -> effects" workflow, simulated.

Lightform (closed in 2022) put a camera next to the projector, projected visible structured light, and
turned the projector-camera correspondence into a *projector image*: the scene's colour and depth as the
projector sees it. Content drawn on that image lands on the objects with no corner-pinning, and vision tools
work on it directly (magic-wand masks from colour + depth, Canny edges for the "TRON" glow effect).
This script rebuilds that pipeline from scratch on a ray-cast tabletop scene, so every step can be checked
against ground truth:
  1. Gray-code scan: camera captures of the projected bit-planes (pmlib), decoded per camera pixel
  2. triangulation with the calibrated projector/camera pair -> depth
  3. projector image: colour and depth scattered into projector pixels, holes filled
  4. magic wand (region growing on colour + depth continuity) from one seed click per object
  5. Canny edges on the projector image (colour + depth)
  6. effects authored in projector space, "projected" back onto the scene and seen by the camera
Negative control: masks drawn on the camera photo and mapped through a wall-only homography (classic
corner-pin thinking, no depth) land off the near objects because of projector-camera parallax.
With a real rig: replace `capture()` with camera grabs of the same patterns, and K/B with your calibration.
Run: python3 examples/lightform_scan.py --out ../../gallery/projection-mapping/lightform_scan.png"""
import argparse, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pmlib import graycode_patterns, graycode_decode, homography, apply_h

ap = argparse.ArgumentParser(); ap.add_argument('--out', default='lightform_scan.png'); ap.add_argument('--seed', type=int, default=3)
a = ap.parse_args(); rng = np.random.default_rng(a.seed)

# ---- rig: projector at the origin, camera B metres to its right, both looking down +Z (y points down) ----
PW, PH, CW, CH = 256, 160, 320, 240
KP = dict(f=260.0, cx=PW / 2, cy=PH / 2); KC = dict(f=300.0, cx=CW / 2, cy=CH / 2); B = 0.35
CAM = np.array([B, 0.0, 0.0])

# ---- scene: back wall, two boxes, a ball. id 0 = nothing ----
BOXES = {1: (np.array([-0.75, -0.25, 2.1]), np.array([-0.15, 0.45, 2.6]), np.array([0.85, 0.35, 0.25])),
         2: (np.array([0.20, -0.05, 2.4]), np.array([0.85, 0.55, 2.8]), np.array([0.30, 0.55, 0.85]))}
BALL = (3, np.array([0.05, -0.40, 2.0]), 0.22, np.array([0.90, 0.85, 0.40]))
WALL_Z = 3.0

def wall_albedo(p):  # faint vertical stripes so the wall has texture
    return np.where((np.floor(p[..., :1] * 6) % 2) == 0, 0.66, 0.46) * np.array([0.9, 0.9, 1.0])

def trace(o, d):
    """Rays o + t d (N,3). Returns t, id, albedo (N,3)."""
    n = len(d); t = np.full(n, np.inf); ids = np.zeros(n, int); alb = np.zeros((n, 3))
    tw = (WALL_Z - o[:, 2]) / d[:, 2]; hit = tw > 0
    t[hit] = tw[hit]; ids[hit] = 4; alb[hit] = wall_albedo(o[hit] + tw[hit, None] * d[hit])
    for k, (lo, hi, col) in BOXES.items():
        with np.errstate(divide='ignore', invalid='ignore'):
            t1 = (lo - o) / d; t2 = (hi - o) / d
        tn = np.nanmax(np.minimum(t1, t2), axis=1); tf = np.nanmin(np.maximum(t1, t2), axis=1)
        h = (tn <= tf) & (tn > 1e-6) & (tn < t)
        t[h] = tn[h]; ids[h] = k; alb[h] = col
    k, c, r, col = BALL
    oc = o - c; bq = (oc * d).sum(1); cq = (oc * oc).sum(1) - r * r; disc = bq * bq - (d * d).sum(1) * cq
    tb = (-bq - np.sqrt(np.maximum(disc, 0))) / (d * d).sum(1)
    h = (disc > 0) & (tb > 1e-6) & (tb < t)
    t[h] = tb[h]; ids[h] = k; alb[h] = col
    return t, ids, alb

def rays(K, w, h):
    ys, xs = np.mgrid[0:h, 0:w]
    d = np.stack([(xs + 0.5 - K['cx']) / K['f'], (ys + 0.5 - K['cy']) / K['f'], np.ones_like(xs, float)], -1).reshape(-1, 3)
    return d

def project(K, p):  # 3D points (in projector frame, origin at device) -> pixel coords
    return np.stack([K['f'] * p[:, 0] / p[:, 2] + K['cx'], K['f'] * p[:, 1] / p[:, 2] + K['cy']], 1)

# ---- ground truth from both viewpoints ----
dc = rays(KC, CW, CH); tc, idc, albc = trace(np.repeat(CAM[None], len(dc), 0), dc)
P = CAM + tc[:, None] * dc                                  # 3D point behind each camera pixel
pp = project(KP, P)                                         # where the projector would hit it
tvis, _, _ = trace(np.zeros_like(P), P / np.linalg.norm(P, axis=1, keepdims=True))
lit = np.abs(tvis - np.linalg.norm(P, axis=1)) < 1e-3       # not in the projector's shadow
inside = (pp[:, 0] >= 0) & (pp[:, 0] < PW) & (pp[:, 1] >= 0) & (pp[:, 1] < PH) & lit
dp = rays(KP, PW, PH); tp, idp, albp = trace(np.zeros_like(dp), dp)
gt_depth_p = (tp * dp[:, 2]).reshape(PH, PW); gt_id_p = idp.reshape(PH, PW)

def capture(proj_img):
    """What the camera sees when the projector shows proj_img (HxW or HxWx3, 0..255)."""
    img = proj_img if proj_img.ndim == 3 else np.repeat(proj_img[..., None], 3, 2)
    light = np.zeros((len(P), 3))
    xi = np.clip(pp[:, 0].astype(int), 0, PW - 1); yi = np.clip(pp[:, 1].astype(int), 0, PH - 1)
    light[inside] = img[yi[inside], xi[inside]] / 255.0
    out = 255 * albc * (0.12 + 0.88 * light)                 # ambient + projector light
    return out.reshape(CH, CW, 3)

# ---- 1. scan ----
pats = graycode_patterns(PW, PH)
caps = [capture(p[3].astype(float)).mean(2) + rng.normal(0, 2.5, (CH, CW)) for p in pats]
col, row, valid = graycode_decode(caps, pats, min_contrast=12)
valid &= (col < PW) & (row < PH)
truth_ok = inside.reshape(CH, CW)
dec_err = np.hypot(col - pp[:, 0].reshape(CH, CW) + 0.5, row - pp[:, 1].reshape(CH, CW) + 0.5)
print(f'scan: {len(pats)} patterns, decoded {valid.sum()} of {truth_ok.sum()} lit camera pixels, '
      f'median decode error {np.median(dec_err[valid]):.2f} px, false decodes in shadow {int((valid & ~truth_ok).sum())}')

# ---- 2. triangulation: X/Z from the projector column, (X-B)/Z from the camera column ----
ys, xs = np.nonzero(valid)
a_p = (col[ys, xs] + 0.5 - KP['cx']) / KP['f']; b_c = (xs + 0.5 - KC['cx']) / KC['f']
Z = B / np.maximum(a_p - b_c, 1e-6)
white = capture(np.full((PH, PW), 255.0))
# ---- 3. projector image: scatter colour + depth into projector pixels, average, fill holes ----
acc = np.zeros((PH, PW, 5)); cnt = np.zeros((PH, PW))
np.add.at(acc, (row[ys, xs], col[ys, xs]), np.c_[white[ys, xs] / 255.0, Z, np.ones_like(Z)])
cnt = acc[..., 4]; have = cnt > 0
scan = np.where(have[..., None], acc[..., :4] / np.maximum(cnt, 1)[..., None], 0)
for _ in range(6):                                          # fill small holes from neighbours
    miss = ~have
    if not miss.any(): break
    s = np.zeros_like(scan); c = np.zeros((PH, PW))
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        sh = np.roll(np.roll(scan, dy, 0), dx, 1); hv = np.roll(np.roll(have, dy, 0), dx, 1)
        s += sh * hv[..., None]; c += hv
    fill = miss & (c > 0); scan[fill] = s[fill] / c[fill][:, None]; have = have | fill
rgb_p, depth_p = scan[..., :3], scan[..., 3]
cover = have & (gt_id_p > 0)
derr = np.abs(depth_p - gt_depth_p)[have & (gt_id_p > 0)]
print(f'projector image: {have.mean() * 100:.1f}% of projector pixels have data, depth error median {np.median(derr) * 1000:.1f} mm, '
      f'95th pct {np.percentile(derr, 95) * 1000:.1f} mm')

# ---- 4. magic wand: grow from a click while colour stays close to the seed and depth stays continuous ----
def wand(seed, col_tol=0.12, step_tol=0.08):
    sy, sx = seed; ref = rgb_p[sy, sx]
    ok = have & (np.linalg.norm(rgb_p - ref, axis=2) < col_tol)
    m = np.zeros((PH, PW), bool); m[sy, sx] = True
    while True:
        grow = m.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = np.roll(np.roll(m, dy, 0), dx, 1); nd = np.roll(np.roll(depth_p, dy, 0), dx, 1)
            grow |= nb & ok & (np.abs(depth_p - nd) < step_tol)
        if (grow == m).all(): return m
        m = grow

def seed_of(k):  # one "click" per object: the projector pixel nearest the object's centroid
    yy, xx = np.nonzero(gt_id_p == k); return int(np.median(yy)), int(np.median(xx))
masks = {k: wand(seed_of(k)) for k in (1, 2, 3)}
iou = {k: (masks[k] & (gt_id_p == k)).sum() / (masks[k] | (gt_id_p == k)).sum() for k in masks}
print('magic wand IoU vs ground truth: ' + ', '.join(f'{n} {iou[k]:.3f}' for k, n in ((1, 'orange box'), (2, 'blue box'), (3, 'ball'))))

# ---- 5. Canny edges on the projector image ----
def blur(x):
    k = np.array([1, 4, 6, 4, 1]) / 16.0
    x = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, x)
    return np.apply_along_axis(lambda c: np.convolve(c, k, 'same'), 0, x)
def canny(img, lo, hi):
    g = blur(img); p = np.pad(g, 1, mode='edge')
    gx = (p[1:-1, 2:] - p[1:-1, :-2]) * 2 + (p[:-2, 2:] - p[:-2, :-2]) + (p[2:, 2:] - p[2:, :-2])
    gy = (p[2:, 1:-1] - p[:-2, 1:-1]) * 2 + (p[2:, :-2] - p[:-2, :-2]) + (p[2:, 2:] - p[:-2, 2:])
    mag = np.hypot(gx, gy); ang = (np.round(np.arctan2(gy, gx) / (np.pi / 4)) % 4).astype(int)
    m = np.pad(mag, 1); nms = np.zeros_like(mag)
    for k, (dy, dx) in enumerate(((0, 1), (1, 1), (1, 0), (1, -1))):
        a1 = m[1 + dy:1 + dy + PH, 1 + dx:1 + dx + PW]; a2 = m[1 - dy:1 - dy + PH, 1 - dx:1 - dx + PW]
        sel = (ang == k) & (mag >= a1) & (mag >= a2); nms[sel] = mag[sel]
    strong = nms >= hi; weak = nms >= lo; e = strong
    while True:
        g2 = e.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): g2 |= np.roll(np.roll(e, dy, 0), dx, 1) & weak
        if (g2 == e).all(): return e
        e = g2
lum = rgb_p.mean(2); dn = (depth_p - depth_p[have].min()) / np.ptp(depth_p[have])
edges = canny(lum, 0.08, 0.2) | canny(dn * 2.0, 0.12, 0.3)
bound = np.zeros((PH, PW), bool)
gt_alb_p = albp.reshape(PH, PW, 3)
for dy, dx in ((0, 1), (1, 0)):   # true edges = object outlines plus albedo (texture) changes, both are what Canny should find
    bound |= (gt_id_p != np.roll(np.roll(gt_id_p, dy, 0), dx, 1)) | (np.abs(gt_alb_p - np.roll(np.roll(gt_alb_p, dy, 0), dx, 1)).sum(2) > 0.02)
bound[:, -1] = bound[-1, :] = False
def near(mask, r=2):
    out = mask.copy()
    for _ in range(r):
        o2 = out.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): o2 |= np.roll(np.roll(out, dy, 0), dx, 1)
        out = o2
    return out
inner = ~near(~have, 2)            # no edges where the scan has no data (camera-occluded spots)
edges &= inner; bound &= inner
edge_prec = (edges & near(bound)).sum() / max(edges.sum(), 1); edge_rec = (bound & near(edges)).sum() / bound.sum()
print(f'Canny edges: {edges.sum()} px, {edge_prec * 100:.1f}% within 2 px of a true object or texture edge, {edge_rec * 100:.1f}% of true edges found')

# ---- 6. effects in projector space, then "project" and look with the camera ----
FX = {1: (255, 60, 40), 2: (40, 255, 120), 3: (255, 40, 255)}
def effect_frame(phase=0.0):
    out = np.zeros((PH, PW, 3))
    yy, xx = np.mgrid[0:PH, 0:PW]
    for k, c in FX.items():
        stripes = 0.55 + 0.45 * np.sin((xx + yy) * 0.25 - phase)
        out[masks[k]] = np.array(c) * stripes[masks[k], None]
    glow = 0.5 + 0.5 * np.sin(np.hypot(xx - PW / 2, yy - PH / 2) * 0.3 - phase * 2)   # TRON-style travelling glow
    out[edges] = np.array([90, 230, 255]) * (0.4 + 0.6 * glow[edges, None])
    return out
names = names_ = {1: 'orange box', 2: 'blue box', 3: 'ball'}
fx = effect_frame(0.0); seen = capture(fx)
idc2 = idc.reshape(CH, CW)
def precision(frame):
    """For each effect colour, how much of the light it puts on the scene lands on its own object."""
    res = {}
    xi = np.clip(pp[:, 0].astype(int), 0, PW - 1).reshape(CH, CW); yi = np.clip(pp[:, 1].astype(int), 0, PH - 1).reshape(CH, CW)
    src = np.zeros((CH, CW), int); ins = inside.reshape(CH, CW)
    for k in FX: src[ins & frame[k][yi, xi]] = k
    for k in FX: hitk = src == k; res[k] = (hitk & (idc2 == k)).sum() / max(hitk.sum(), 1)
    return res
prec_scan = precision(masks)
# negative control: draw each mask on the camera photo (perfectly, from ground truth) and corner-pin it to the
# projector with the homography of the back wall only, i.e. a flat-surface assumption
wall_pts = np.array([[-1.2, -0.8, WALL_Z], [1.2, -0.8, WALL_Z], [1.2, 0.8, WALL_Z], [-1.2, 0.8, WALL_Z]])
H_cp = homography(project(KC, wall_pts - CAM), project(KP, wall_pts))
gy_, gx_ = np.mgrid[0:PH, 0:PW]; back = apply_h(np.linalg.inv(H_cp), np.c_[gx_.ravel() + 0.5, gy_.ravel() + 0.5])
bx = np.clip(back[:, 0].astype(int), 0, CW - 1); by = np.clip(back[:, 1].astype(int), 0, CH - 1)
naive = {k: (idc2[by, bx] == k).reshape(PH, PW) for k in FX}
prec_naive = precision(naive)
iou_naive = {k: (naive[k] & (gt_id_p == k)).sum() / (naive[k] | (gt_id_p == k)).sum() for k in FX}
print('mask IoU in projector space, scan vs wall corner-pin: ' + ', '.join(f'{names_[k]} {iou[k]:.3f} vs {iou_naive[k]:.3f}' for k in FX))
print('light on the right object, scan masks:   ' + ', '.join(f'{names[k]} {prec_scan[k] * 100:.1f}%' for k in FX))
print('light on the right object, wall corner-pin: ' + ', '.join(f'{names[k]} {prec_naive[k] * 100:.1f}%' for k in FX))

# ---- assertions ----
assert valid.sum() > 0.85 * truth_ok.sum(), 'too few camera pixels decoded'
assert np.median(dec_err[valid]) < 1.0, 'decode error too large'
assert np.median(derr) < 0.03 and np.percentile(derr, 95) < 0.08, 'depth from triangulation too far off'
assert min(iou.values()) > 0.85, f'magic wand IoU too low {iou}'
assert edge_prec > 0.75 and edge_rec > 0.6, 'edges do not follow the objects'
assert min(prec_scan.values()) > 0.95, f'scan-based effects miss their objects {prec_scan}'
assert all(iou_naive[k] < iou[k] - 0.1 for k in (1, 3)), 'negative control: the wall corner-pin should miss the near objects'
print('lightform-style pipeline: all checks passed')

# ---- gallery: camera photo | projector image (colour) | depth + masks + edges | projected effect seen by the camera ----
def tile(img, w=320, h=240):
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); return im.resize((w, h), Image.NEAREST)
dvis = np.zeros((PH, PW, 3)); dvis[have] = (1 - dn[have, None]) * np.array([200, 200, 210]) + 30
for k, c in FX.items(): dvis[masks[k]] = 0.5 * dvis[masks[k]] + 0.5 * np.array(c)
dvis[edges] = [255, 255, 255]
seen_after = capture(effect_frame(1.6))
# last panel: the naive corner-pin masks, lit in their colours, to show the parallax miss
nv = np.zeros((PH, PW, 3))
for k, c in FX.items(): nv[naive[k]] = c
panels = [tile(white), tile(rgb_p * 255), tile(dvis), tile(seen), tile(seen_after), tile(capture(nv))]
sheet = Image.new('RGB', (3 * 320 + 16, 2 * 240 + 8), 'white')
for i, p in enumerate(panels): sheet.paste(p, ((i % 3) * 328, (i // 3) * 248))
sheet.save(a.out)
print(f'wrote {a.out}')
