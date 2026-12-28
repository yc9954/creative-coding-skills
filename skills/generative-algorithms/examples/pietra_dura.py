"""Pietra dura: a picture fitted from cut stone, each piece cut from the part of a slab whose colour and veining
best match the shading it has to show.

Source read: Wikipedia, Pietra dura (inlay of cut, fitted and polished coloured stones, essentially stone
marquetry; joints nearly invisible; undersides grooved to interlock like a jigsaw and an encircling frame holding
everything taut; no grout, unlike mosaic; glued one by one to a green, white or black marble base; Rome in the
16th century, maturity in Florence, the Galleria di Lavori founded in 1588, now the Opificio delle Pietre Dure;
"opere di commessi"; parchin kari at the Taj Mahal; one Agra piece with 19,444 stones).

The source does not describe choosing where on a stone to cut each piece. That is the part we model: procedural
slabs (banded agate, malachite, veined black marble) and, for each piece, a masked template search over the slab
and over rotations for the patch that best matches the piece's target shading, with pieces from one slab not
allowed to overlap. Slab textures, the design and all numbers are ours.
Run: python pietra_dura.py --out pietra_dura.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="pietra_dura.png"); args = ap.parse_args()
FAILS = []
NCHECK = 6
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(9)

# ---------------- procedural slabs ----------------
S = 520
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
def noise(sig, amp=1.0):
    n = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), sig); return amp * n / (n.std() + 1e-9)
def banded(c0, c1, freq, warp, cx, cy):
    r = np.hypot(xx - cx, yy - cy) + warp * noise(40) + 0.4 * warp * noise(12)
    t = 0.5 + 0.5 * np.sin(r * freq)
    t = t ** 1.5
    return (c0[None, None] * (1 - t[..., None]) + c1[None, None] * t[..., None]).astype(np.float32)
agate = banded(np.array([0.55, 0.12, 0.06]), np.array([0.98, 0.72, 0.42]), 0.035, 30, 120, 160)
malachite = banded(np.array([0.02, 0.22, 0.12]), np.array([0.35, 0.78, 0.48]), 0.09, 14, 380, 300)
v = np.abs(np.sin((xx + yy) * 0.012 + 3 * noise(30) + noise(8)))
marble = np.stack([0.05 + 0.85 * (v < 0.06)] * 3, -1).astype(np.float32) * np.array([1, 1, 1.05], np.float32)
marble = np.clip(marble + 0.03 * noise(3)[..., None], 0, 1).astype(np.float32)
SLABS = {"agate": agate, "malachite": malachite, "marble": marble}

# ---------------- the design: a lit pomegranate-like fruit with a leaf on black marble ----------------
H = W = 260
gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
cxf, cyf, R = 130, 150, 78
fruit = (np.hypot(gx - cxf, gy - cyf) < R)
leaf_c = np.array([200, 70]); dx_, dy_ = gx - leaf_c[0], gy - leaf_c[1]
ang = np.radians(35); u = dx_ * np.cos(ang) + dy_ * np.sin(ang); w = -dx_ * np.sin(ang) + dy_ * np.cos(ang)
leaf = (u / 58) ** 2 + (w / (22 * (1 - (u / 60) ** 2 + 1e-3).clip(0, 1) ** 0.5 + 1e-3)) ** 2 < 1
leaf &= ~fruit
lab = np.zeros((H, W), np.int32)                                  # 0 background
a_f = np.degrees(np.arctan2(gy - cyf, gx - cxf)) % 360
lab[fruit] = 1 + (a_f[fruit] // 120).astype(int)                  # three fruit pieces
lab[leaf] = 4 + (w[leaf] > 0).astype(int)                         # two leaf halves
lab[(np.abs(gx - 135) < 5) & (gy > 55) & (gy < 75)] = 6           # stalk
nz = np.sqrt(np.clip(1 - ((gx - cxf) ** 2 + (gy - cyf) ** 2) / R ** 2, 0, 1))
light = np.clip(0.25 + 0.95 * ((-(gx - cxf) / R) * 0.45 + (-(gy - cyf) / R) * 0.55 + nz * 0.7), 0, 1.2)
target = np.zeros((H, W, 3), np.float32)
target[...] = 0.06
target[fruit] = (np.array([0.95, 0.45, 0.25]) * light[fruit, None]).clip(0, 1)
lshade = np.clip(0.55 + 0.45 * np.sign(w) * 0.6 + 0.004 * u, 0.2, 1.0)
target[leaf] = (np.array([0.20, 0.62, 0.35]) * lshade[leaf, None])
target[lab == 6] = (0.30, 0.18, 0.10)
STONE = {0: "marble", 1: "agate", 2: "agate", 3: "agate", 4: "malachite", 5: "malachite", 6: "agate"}

def rotations(img, angles):
    c = (S / 2, S / 2); out = []
    for a in angles:
        M = cv2.getRotationMatrix2D(c, a, 1.0)
        out.append(cv2.warpAffine(img, M, (S, S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT))
    return out
ANGLES = [0, 45, 90, 135, 180, 225, 270, 315]
ROT = {k: rotations(v_, ANGLES) for k, v_ in SLABS.items()}
used = {k: np.zeros((S, S), np.float32) for k in SLABS}     # stone already cut away, in each slab's own frame
def to_frame(img, a): return cv2.warpAffine(img, cv2.getRotationMatrix2D((S / 2, S / 2), a, 1.0), (S, S), flags=cv2.INTER_NEAREST)

def piece_search(pid, angles_idx, block_used=True):
    m = (lab == pid); ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    tmpl = target[y0:y1, x0:x1].astype(np.float32); mk = m[y0:y1, x0:x1].astype(np.float32)
    best = (np.inf, None)
    for ai in angles_idx:
        slab = ROT[STONE[pid]][ai]
        res = cv2.matchTemplate(slab, tmpl, cv2.TM_SQDIFF, mask=np.dstack([mk] * 3))
        if block_used:
            ov = cv2.matchTemplate(to_frame(used[STONE[pid]], ANGLES[ai]), mk, cv2.TM_CCORR)
            res = np.where(ov > 0.5, np.inf, res)
        i = np.unravel_index(np.argmin(res), res.shape)
        if res[i] < best[0]: best = (float(res[i]), (ai, i[0], i[1]))
    ai, py, px = best[1]
    patch = ROT[STONE[pid]][ai][py:py + (y1 - y0), px:px + (x1 - x0)]
    return best[0] / mk.sum(), (ai, py, px), (y0, y1, x0, x1), mk, patch

def random_err(pid, n=200):
    m = (lab == pid); ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    tmpl = target[y0:y1, x0:x1]; mk = m[y0:y1, x0:x1]; slab = SLABS[STONE[pid]]; e = []
    for _ in range(n):
        py, px = rng.integers(0, S - (y1 - y0)), rng.integers(0, S - (x1 - x0))
        e.append(float((((slab[py:py + y1 - y0, px:px + x1 - x0] - tmpl) ** 2).sum(-1))[mk].mean()))
    return float(np.mean(e))

# 1 and 2: matched vs random, with and without rotation
pieces = [1, 2, 3, 4, 5, 6, 0]
err_rand = {p: random_err(p) for p in pieces}
err_norot = {p: piece_search(p, [0], block_used=False)[0] for p in pieces}
check(1, "searching the slab for where to cut each piece beats cutting at random: the stone's own banding does the shading",
      all(err_norot[p] < 0.6 * err_rand[p] for p in pieces if p != 0),
      "mean squared colour error, searched vs random: " + ", ".join(f"piece {p} {err_norot[p]:.3f} vs {err_rand[p]:.3f}" for p in pieces if p != 0))
err_rot = {p: piece_search(p, range(len(ANGLES)), block_used=False)[0] for p in pieces}
check(2, "turning the stone as well (eight angles) finds an even better match for every piece",
      all(err_rot[p] <= err_norot[p] + 1e-9 for p in pieces) and sum(err_rot.values()) < 0.95 * sum(err_norot.values()),
      f"total error {sum(err_norot.values()):.3f} upright vs {sum(err_rot.values()):.3f} with rotations")

# 3 and 4: cut the real picture from shared slabs without overlap
final = np.zeros((H, W, 3), np.float32); cuts = []; err_final = {}
order = sorted(pieces, key=lambda p: -(lab == p).sum())        # big pieces get first pick of the stone
for p in order:
    e, (ai, py, px), (y0, y1, x0, x1), mk, patch = piece_search(p, range(len(ANGLES)), block_used=True)
    fp = np.zeros((S, S), np.float32); fp[py:py + y1 - y0, px:px + x1 - x0] = mk
    used[STONE[p]] = np.maximum(used[STONE[p]], (to_frame(fp, -ANGLES[ai]) > 0.5).astype(np.float32))
    final[y0:y1, x0:x1][mk > 0] = patch[mk > 0]; cuts.append((p, STONE[p], ai, py, px, mk)); err_final[p] = e
# count shared stone in the agate's own frame
ag = np.zeros((S, S), np.int32)
for p, st, ai, py, px, mk in cuts:
    if st != "agate": continue
    frame = np.zeros((S, S), np.float32); frame[py:py + mk.shape[0], px:px + mk.shape[1]] = mk
    M = cv2.getRotationMatrix2D((S / 2, S / 2), -ANGLES[ai], 1.0)
    ag += (cv2.warpAffine(frame, M, (S, S), flags=cv2.INTER_NEAREST) > 0.5).astype(np.int32)
shared = int((ag > 1).sum())
cost = sum(err_final.values()) / sum(err_rot.values()) - 1
check(3, "pieces cut from the same slab can't overlap; taking them in turn from one agate costs only a little match quality",
      shared == 0 and cost < 0.5, f"{sum(1 for c in cuts if c[1] == 'agate')} agate pieces, {shared} shared stone pixels; error up {cost:+.1%} vs each piece having the whole slab")

fr = fruit & (lab > 0)
lum = lambda a: a @ np.array([0.3, 0.59, 0.11], np.float32)
c_shade = float(np.corrcoef(lum(final)[fr], lum(target)[fr])[0, 1])
rand_img = target.copy()
for p in (1, 2, 3):
    m = lab == p; ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    py, px = rng.integers(0, S - (y1 - y0)), rng.integers(0, S - (x1 - x0))
    rand_img[y0:y1, x0:x1][m[y0:y1, x0:x1]] = agate[py:py + y1 - y0, px:px + x1 - x0][m[y0:y1, x0:x1]]
c_rand = float(np.corrcoef(lum(rand_img)[fr], lum(target)[fr])[0, 1])
check(4, "the chosen agate follows the fruit's light: its brightness correlates with the intended shading, a random cut doesn't",
      c_shade > 0.5 and c_shade > c_rand + 0.3, f"brightness correlation with the shading {c_shade:.2f} chosen vs {c_rand:.2f} random")

# 5. joints: the gap a cutting tolerance leaves, as a share of the picture
edges = np.zeros((H, W), bool); edges[:, 1:] |= lab[:, 1:] != lab[:, :-1]; edges[1:, :] |= lab[1:, :] != lab[:-1, :]
perim_px = int(edges.sum()); PX_MM = 0.5
gap = {g: perim_px * PX_MM * g / ((H * PX_MM) * (W * PX_MM)) for g in (0.05, 0.2, 0.5)}
check(5, "joints stay nearly invisible only with very fine fitting: the visible joint area grows with the cutting tolerance",
      gap[0.05] < 0.005 and gap[0.5] > 5 * gap[0.05],
      f"{perim_px * PX_MM:.0f} mm of joints in a {H * PX_MM:.0f} mm square: " + ", ".join(f"{g} mm gap shows {a:.2%}" for g, a in gap.items()))

# ---------------- render ----------------
img = final.copy()
img = np.clip(img * (0.92 + 0.08 * (1 - edges[..., None] * 0.0)), 0, 1)
hl = np.exp(-((gx - 100) ** 2 + (gy - 110) ** 2) / (2 * 30 ** 2)) * fruit
img = np.clip(img + 0.10 * hl[..., None], 0, 1)
frame = np.pad(img, ((12, 12), (12, 12), (0, 0)), constant_values=0.0)
frame[:12] = frame[-12:] = (0.62, 0.55, 0.42); frame[:, :12] = frame[:, -12:] = (0.62, 0.55, 0.42)
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#ebe7df")
ax = fig.add_axes([0.01, 0.10, 0.40, 0.82]); ax.imshow(frame); ax.set_title("pietra dura panel: fruit in agate, leaf in malachite, black marble ground", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.43, 0.55, 0.17, 0.38]); ax.imshow(target); ax.set_title("target shading", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.43, 0.10, 0.17, 0.38]); ax.imshow(np.clip(rand_img, 0, 1)); ax.set_title("same pieces cut at random", fontsize=8); ax.axis("off")
ag_show = agate.copy()
for p, st, ai, py, px, mk in cuts:
    if st != "agate": continue
    frm = np.zeros((S, S), np.float32); frm[py:py + mk.shape[0], px:px + mk.shape[1]] = mk
    M = cv2.getRotationMatrix2D((S / 2, S / 2), -ANGLES[ai], 1.0); fm = cv2.warpAffine(frm, M, (S, S)) > 0.5
    cnts, _ = cv2.findContours(fm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(ag_show, cnts, -1, (1.0, 1.0, 1.0), 3)
ax = fig.add_axes([0.62, 0.52, 0.17, 0.42]); ax.imshow(ag_show); ax.set_title("where the fruit pieces came from", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.81, 0.52, 0.17, 0.42]); ax.imshow(malachite); ax.set_title("malachite slab", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.65, 0.10, 0.32, 0.32]); ks = [p for p in pieces if p != 0]
xk = np.arange(len(ks)); ax.bar(xk - 0.25, [err_rand[p] for p in ks], 0.25, color="#bbb", label="random")
ax.bar(xk, [err_norot[p] for p in ks], 0.25, color="#c98a50", label="searched"); ax.bar(xk + 0.25, [err_rot[p] for p in ks], 0.25, color="#7a3a2a", label="searched + turned")
ax.set_xticks(xk); ax.set_xticklabels([f"piece {p}" for p in ks], fontsize=6); ax.set_ylabel("colour error", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(6, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
