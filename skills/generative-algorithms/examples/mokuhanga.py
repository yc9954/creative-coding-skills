"""Moku hanga: Japanese multi-block woodblock printing with kento registration and bokashi gradations.

Sources read: Wikipedia, Woodblock printing in Japan (one block per colour in nishiki-e, two kento carved in
the blocks, water-based inks with transparency, baren); MAU Art & Design Glossary, Kagi kento and hikitsuke
kento (L mark at the bottom right corner, straight mark along the bottom edge about two thirds across, the
paper's corner and bottom edge rest on them); Wikipedia, Bokashi (printing) (ichimonji bokashi: block wetted
with a cloth, ink on one end of the brush bleeds into a gradation about as wide as the brush; o-bokashi from
progressively narrower brushes; futa-iro with two inks on opposite ends; itabokashi from abraded block edges).
All numbers (edge roughness, carving error, thumb gaps, diffusion, pigment strengths) are ours.

Model
  ink      transparent water-based glazes: reflectance = paper x prod(10^-(k_i c_i)), so overprints multiply.
  kento    the sheet is a rigid rectangle with a rough cut edge; it slides down until its bottom edge rests on
           both marks and right until its edge touches the L; we solve that contact for every sheet and block.
  bokashi  ink placed on one end of a wet strip diffuses only where the block is wet (no-flux at the dry edge).
Run: python mokuhanga.py --out mokuhanga.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="mokuhanga.png"); args = ap.parse_args()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(7)

# ---------------- inks ----------------
PAPER = np.array([0.96, 0.94, 0.88])
INKS = {  # optical density per unit concentration in R, G, B (ours)
    "sumi":    np.array([2.2, 2.2, 2.1]),
    "prussian": np.array([1.2, 0.45, 0.12]),
    "yellow":  np.array([0.03, 0.10, 0.95]),
    "beni":    np.array([0.05, 0.95, 0.55]),
    "ochre":   np.array([0.12, 0.35, 0.75]),
}
def glaze(layers):
    """layers: list of (ink, concentration map). Transparent overprint."""
    shape = layers[0][1].shape
    dens = np.zeros(shape + (3,))
    for ink, c in layers: dens += c[..., None] * INKS[ink]
    return PAPER * 10 ** (-dens)
def opaque(layers):
    out = np.broadcast_to(PAPER, layers[0][1].shape + (3,)).copy()
    for ink, c in layers:
        col = PAPER * 10 ** (-INKS[ink]); a = np.clip(c, 0, 1)[..., None]
        out = out * (1 - a) + col * a
    return out

# ---------- 1: transparent glazes: order does not matter, yellow under blue gives green ----------
one = np.ones((1, 1))
yb, by = glaze([("yellow", one), ("prussian", one)]), glaze([("prussian", one), ("yellow", one)])
oyb, oby = opaque([("yellow", one), ("prussian", one)]), opaque([("prussian", one), ("yellow", one)])
g = yb[0, 0]
check(1, "water-based glazes multiply: yellow and Prussian blue print the same green in either order; opaque inks would not",
      np.abs(yb - by).max() < 1e-9 and g[1] > g[0] and g[1] > g[2] and np.abs(oyb - oby).max() > 0.2,
      f"glaze rgb {np.round(g, 2)}, order difference {np.abs(yb - by).max():.1e}; opaque order difference {np.abs(oyb - oby).max():.2f}")

# ---------------- kento registration ----------------
SW, SH = 380.0, 255.0          # oban sheet, mm (landscape)
L_ARM = 25.0                   # L mark arm length, mm (ours)
H_LEN = 20.0                   # straight mark length, mm (ours)
ROUGH = 0.04                   # cut-edge roughness, mm (ours)
def rough_edge(n, rng):
    e = np.cumsum(rng.normal(0, 1, n)); e -= np.linspace(e[0], e[-1], n)
    e = np.convolve(e, np.ones(9) / 9, "same"); return ROUGH * e / (e.std() + 1e-9)
class Sheet:
    def __init__(self, rng, square_err=0.0):
        self.xb = np.linspace(-SW, 0, 761)               # bottom edge, sheet coords, corner at (0, 0)
        self.rb = rough_edge(761, rng)                   # how far the edge sticks out downward
        self.yr = np.linspace(0, SH, 511)
        self.qr = rough_edge(511, rng) + square_err * self.yr / SH   # right edge sticks out to the right
def seat(sheet, s_frac=2 / 3, h_err=0.0, gap=(0.0, 0.0, 0.0)):
    """Rest the sheet on the L (corner) and the straight mark at s_frac of the width; returns (tx, ty, theta).
    h_err: straight mark carved this much above the line of the L's bottom arm. gap: thumb seating gaps."""
    xb, rb = sheet.xb, sheet.rb
    onL = xb >= -L_ARM
    xh = -s_frac * SW
    onH = np.abs(xb - xh) <= H_LEN / 2
    def tys(th):
        tl = -(xb[onL] * th - rb[onL]).min() + gap[0]
        thh = h_err - (xb[onH] * th - rb[onH]).min() + gap[1]
        return tl, thh
    lo, hi = -0.01, 0.01
    for _ in range(80):                                  # bisect on theta until both marks touch
        mid = (lo + hi) / 2; tl, thh = tys(mid)
        if tl > thh: lo = mid
        else: hi = mid
    th = (lo + hi) / 2; ty = max(tys(th))
    onV = sheet.yr <= L_ARM
    tx = -(sheet.qr[onV] - sheet.yr[onV] * th).max() - gap[2]
    return tx, ty, th
def place(pt, pose):
    tx, ty, th = pose; x, y = pt
    return np.array([tx + x * np.cos(th) - y * np.sin(th), ty + x * np.sin(th) + y * np.cos(th)])
CORNERS = [(-SW, SH), (-SW, 0), (0, SH), (-SW / 2, SH / 2)]
def misreg(p, q):
    return max(np.hypot(*(place(c, p) - place(c, q))) for c in CORNERS)

N_SHEETS, N_BLOCKS = 40, 6
CARVE = 0.03                    # kento carving error on each block, mm (ours)
GAP = 0.02                      # how far a thumb may fail to seat the sheet, mm (ours)
blocks = [dict(dx=rng.normal(0, CARVE), dy=rng.normal(0, CARVE), h=rng.normal(0, CARVE)) for _ in range(N_BLOCKS)]
def pose_on(sheet, b, s_frac=2 / 3, rng=rng):
    gp = tuple(np.abs(rng.normal(0, GAP, 3)))
    tx, ty, th = seat(sheet, s_frac, b["h"], gp)
    return (tx - b["dx"], ty - b["dy"], th)           # block carved with its kento shifted by (dx, dy)
sheets = [Sheet(rng) for _ in range(N_SHEETS)]
within, between_pos = [], []
poses0 = []
for sh in sheets:
    ps = [pose_on(sh, b) for b in blocks]
    poses0.append(ps[0])
    within += [misreg(ps[0], p) for p in ps[1:]]
ref = np.array([place((-SW / 2, SH / 2), p) for p in poses0])
between = float(np.hypot(*(ref - ref.mean(0)).T).max())
wmax = float(np.max(within))
# ---------- 2: registration is to the sheet's own edge ----------
check(2, "each sheet meets every colour block in the same place to within a fraction of a millimetre",
      wmax < 0.3,
      f"{N_SHEETS} sheets x {N_BLOCKS} blocks: worst block-to-block shift {wmax:.3f} mm, mean {np.mean(within):.3f} mm (centre of image moves {between:.3f} mm between sheets)")

# ---------- 3: the straight mark far from the L holds the angle better ----------
def worst(s_frac, nrep=30):
    r2 = np.random.default_rng(11); out = []
    for sh in sheets[:10]:
        for _ in range(nrep // 10):
            p = [pose_on(sh, b, s_frac, r2) for b in blocks[:3]]
            out.append(max(misreg(p[0], p[1]), misreg(p[0], p[2])))
    return float(np.mean(out))
w23, w16 = worst(2 / 3), worst(1 / 6)
check(3, "a straight mark two thirds across holds the sheet's angle better than one close to the L",
      w23 < 0.75 * w16, f"mean worst shift: mark at 2/3 {w23:.3f} mm, at 1/6 {w16:.3f} mm")

# ---------- 4: a straight mark off the L's line turns the sheet by h/s ----------
sh0 = Sheet(np.random.default_rng(5))
base_th = seat(sh0)[2]
hs = [0.1, 0.2, 0.4]
rot = [seat(sh0, 2 / 3, h)[2] - base_th for h in hs]
pred = [-h / (2 / 3 * SW) for h in hs]
far = [abs(r) * SW for r in rot]
check(4, "carving the straight mark off the line of the L's bottom arm rotates every print by about h / distance",
      all(abs(r - p) < 0.15 * abs(p) for r, p in zip(rot, pred)),
      ", ".join(f"h {h} mm: {np.degrees(r)*60:.2f} arcmin (pred {np.degrees(p)*60:.2f}), far edge moves {f:.2f} mm" for h, r, p, f in zip(hs, rot, pred, far)))

# ---------------- bokashi ----------------
def wet_diffuse(c, wet, steps, D=0.24):
    """explicit diffusion confined to the wet cells (no flux into dry block)"""
    c = c.copy(); w = np.asarray(wet, float)
    for _ in range(steps):
        p = np.pad(c, 1, mode="edge"); pw = np.pad(w, 1)
        flux = np.zeros_like(c)
        for sy, sx in ((0, 1), (2, 1), (1, 0), (1, 2)):
            nb = p[sy:sy + c.shape[0], sx:sx + c.shape[1]]
            nw = pw[sy:sy + c.shape[0], sx:sx + c.shape[1]]
            flux += nw * w * (nb - c)
        c += D * flux
    return c
def ichimonji(Hh, Ww, brush, load=1.0, wet_block=True, steps=None, rng=rng, edge=0):
    """brush drawn along x, its loaded end at row `edge`; rows grow away from the loaded end."""
    c = np.zeros((Hh, Ww)); bristles = 0.6 + 0.8 * rng.random(Ww)  # uneven bristle load along the stroke
    tip = max(2, int(0.12 * brush))
    c[edge:edge + tip, :] = load * bristles[None, :]
    if not wet_block:
        return c
    wet = np.zeros((Hh, Ww)); rows = np.arange(brush)
    wet[edge:edge + brush, :] = np.clip((brush - rows) / (0.4 * brush), 0, 1)[:, None]   # the cloth leaves less water toward the far side
    return wet_diffuse(c, wet, steps if steps is not None else int(0.35 * brush ** 2))
def width_10_90(prof):
    p = prof / prof.max(); i10 = np.argmax(p < 0.1); i90 = np.argmax(p < 0.9); return int(i10 - i90)
B = 40
wetb = ichimonji(120, 200, B); dryb = ichimonji(120, 200, B, wet_block=False)
pw, pd = wetb.mean(1), dryb.mean(1)
ww, wd = width_10_90(pw), width_10_90(pd)
streak_w = float(wetb[:B // 2].std(1).mean() / wetb[:B // 2].mean()); streak_d = float(dryb[:4].std(1).mean() / dryb[:4].mean())
check(5, "ichimonji bokashi: ink on one end of the brush, bled on a wetted block, grades over about the brush width and smooths the bristle streaks",
      0.5 * B <= ww <= 1.0 * B and ww > 4 * max(wd, 1) and streak_w < 0.3 * streak_d,
      f"10-90% width {ww} px for a {B} px brush (dry block {wd} px); streak contrast wet {streak_w:.3f} vs dry {streak_d:.3f}")

# ---------- 6: o-bokashi ----------
ob = sum(ichimonji(160, 200, b, load=0.5) for b in (120, 80, 40))
po = ob.mean(1); wo = width_10_90(po)
mono = bool(np.all(np.diff(po[:120]) <= 1e-9))
check(6, "o-bokashi: repeating the stroke with narrower brushes gives a wide, monotone gradation",
      wo > 2 * ww and mono, f"10-90% width {wo} px vs one {B} px pass {ww} px; monotone {mono}")

# ---------- 7: futa-iro bokashi ----------
Bf = 60
red = ichimonji(Bf, 100, Bf, load=0.9, rng=np.random.default_rng(1))
blue = ichimonji(Bf, 100, Bf, load=0.9, rng=np.random.default_rng(2))[::-1]
fut = glaze([("beni", red), ("prussian", blue)]).mean(1)
mid = fut[Bf // 2]
rb_ratio = fut[:, 0] / fut[:, 2]
check(7, "futa-iro bokashi: two inks from opposite ends of the brush turn from red to blue through a mixed middle",
      fut[2, 0] > fut[2, 2] and fut[-3, 2] > fut[-3, 0] and bool(np.all(np.diff(rb_ratio) < 1e-9)) and float(mid.max() - mid.min()) < 0.35,
      f"top rgb {np.round(fut[2], 2)}, middle {np.round(mid, 2)}, bottom {np.round(fut[-3], 2)}; red/blue ratio falls steadily")

# ---------- 8: itabokashi ----------
def printed_edge(ramp, rough_amp, seed):
    r = np.random.default_rng(seed)
    xs = np.arange(-40, 41, dtype=float)
    h = np.clip(1 - np.clip(xs, 0, None) / max(ramp, 1e-6), 0, 1) if ramp > 0 else (xs <= 0).astype(float)
    hrows = []
    for _ in range(60):
        sh = r.normal(0, rough_amp)
        hrows.append(np.interp(xs - sh, xs, h))
    hh = np.array(hrows)
    DELTA = 0.4                                          # baren reaches this far below the block face (ours)
    return np.clip((hh - (1 - DELTA)) / DELTA, 0, 1)
sharp, abr = printed_edge(0, 0.5, 3), printed_edge(25, 3.0, 3)
def trans(p):
    m = p.mean(0); return int(np.argmax(m < 0.1) - np.argmax(m < 0.9))
ts, ta = trans(sharp), trans(abr)
pred = 0.8 * 0.4 * 25                                  # heights 0.96 to 0.64 of the face lie on 80% of DELTA x ramp
check(8, "itabokashi: an abraded block edge prints a soft edge whose width is set by how far the baren reaches down the ramp",
      ta > 4 * max(ts, 1) and 0.8 * pred <= ta <= 1.6 * pred,
      f"10-90% edge {ta} px vs knife-cut edge {ts} px; ramp 25 px with baren reach 0.4 predicts {pred:.0f} px")

# ---------------- picture ----------------
Hp, Wp = 255, 380                                       # 1 px = 1 mm on an oban sheet
yy, xx = np.mgrid[0:Hp, 0:Wp].astype(float)
key = np.zeros((Hp, Wp), np.uint8)
hor = 150
mtn = np.c_[np.linspace(150, 300, 40), hor - 85 * np.exp(-((np.linspace(150, 300, 40) - 225) / 45) ** 2) * (1 - 0.15 * np.abs(np.sin(np.linspace(150, 300, 40) / 7)))]
cv2.polylines(key, [mtn.astype(np.int32)], False, 255, 1)
cv2.line(key, (0, hor), (Wp, hor), 255, 1)
for k in range(9):
    x0 = 20 + 42 * k; y0 = 175 + 18 * (k % 3)
    cv2.ellipse(key, (x0, y0), (16, 5), 0, 0, 180, 255, 1)      # wave crests
cv2.circle(key, (95, 60), 16, 255, 1)
land = np.zeros((Hp, Wp), np.uint8); cv2.fillPoly(land, [np.vstack([mtn, [[300, hor], [150, hor]]]).astype(np.int32)], 1)
sun = np.zeros((Hp, Wp), np.uint8); cv2.circle(sun, (95, 60), 15, 1, -1)
sky = ichimonji(hor, Wp, 70, load=1.1, rng=np.random.default_rng(4))
sky = np.pad(sky, ((0, Hp - hor), (0, 0)))
sea = ichimonji(Hp - hor, Wp, 60, load=0.8, rng=np.random.default_rng(5))[::-1]
sea = np.pad(sea, ((hor, 0), (0, 0)))
sunr = np.zeros((Hp, Wp)); sunr[:hor] = ichimonji(hor, Wp, 60, load=0.6, rng=np.random.default_rng(6))[::-1]
snow = (yy < hor - 55)
layers = [("yellow", 0.35 * sunr * (1 - land)), ("beni", 0.9 * sun.astype(float)),
          ("prussian", 0.45 * sky * (1 - sun) * (1 - land)), ("prussian", 0.5 * sea + 0.15 * (yy > hor)),
          ("ochre", 0.6 * land * (1 - snow)), ("prussian", 0.6 * land * (1 - snow) * np.clip((yy - (hor - 60)) / 60, 0, 1))]
def shift(img, pose_ref, pose):
    d = place((-SW / 2, SH / 2), pose) - place((-SW / 2, SH / 2), pose_ref)
    M = np.float32([[1, 0, d[0]], [0, 1, -d[1]]])
    return cv2.warpAffine(img.astype(np.float32), M, (Wp, Hp), flags=cv2.INTER_LINEAR)
ps = [pose_on(sheets[0], b) for b in blocks]
keyf = key.astype(float) / 255 * 1.2
good = glaze([(ink, shift(c, ps[0], ps[i % N_BLOCKS])) for i, (ink, c) in enumerate(layers)] + [("sumi", keyf)])
bad_rng = np.random.default_rng(9)
def by_eye(c):                                     # placing by eye: ours, 1.5 mm and 0.3 deg
    M = cv2.getRotationMatrix2D((Wp / 2, Hp / 2), bad_rng.normal(0, 0.3), 1.0); M[:, 2] += bad_rng.normal(0, 1.5, 2)
    return cv2.warpAffine(c.astype(np.float32), M, (Wp, Hp))
bad = glaze([(ink, by_eye(c)) for ink, c in layers] + [("sumi", keyf)])
stage1 = glaze([("sumi", keyf)]); stage2 = glaze([(i, (c > 0.05) * 0.5) for i, c in layers] + [("sumi", keyf)])

# ---------- render ----------
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); fig.patch.set_facecolor("#efe9dc")
ax = fig.add_axes([0.01, 0.36, 0.46, 0.58]); ax.imshow(np.clip(good, 0, 1)); ax.set_title("key block + 6 colour impressions, registered by kento", fontsize=9); ax.axis("off")
ax = fig.add_axes([0.49, 0.62, 0.15, 0.32]); ax.imshow(np.clip(stage1, 0, 1)); ax.set_title("key block", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.49, 0.33, 0.15, 0.30]); ax.imshow(np.clip(stage2, 0, 1)); ax.set_title("flat colours, no bokashi", fontsize=8); ax.axis("off")
ax = fig.add_axes([0.66, 0.36, 0.33, 0.58]); ax.imshow(np.clip(bad, 0, 1)); ax.set_title("same blocks placed by eye (1.5 mm, 0.3 deg)", fontsize=9); ax.axis("off")
ax = fig.add_axes([0.05, 0.06, 0.25, 0.22])
ax.add_patch(plt.Rectangle((-SW, 0), SW, SH, fill=False, lw=1))
ax.plot([-L_ARM, 0, 0], [0, 0, L_ARM], "r-", lw=3); xh = -2 / 3 * SW
ax.plot([xh - H_LEN / 2, xh + H_LEN / 2], [0, 0], "r-", lw=3)
ax.text(-12, 30, "kagi", fontsize=7, color="r"); ax.text(xh - 20, 10, "hikitsuke", fontsize=7, color="r")
ax.set_xlim(-SW - 10, 15); ax.set_ylim(-15, SH + 10); ax.set_aspect("equal"); ax.set_title("kento on the block", fontsize=8); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.37, 0.06, 0.25, 0.22])
ax.hist(within, bins=20, color="#4a6fa5"); ax.set_xlabel("block-to-block shift on one sheet (mm)", fontsize=7); ax.tick_params(labelsize=6)
ax = fig.add_axes([0.70, 0.06, 0.27, 0.22])
ax.plot(pw / pw.max(), label="ichimonji, wet block"); ax.plot(pd / pd.max(), label="dry block")
ax.plot(po / po.max(), label="o-bokashi"); ax.axvline(B, color="k", lw=0.5, ls=":")
ax.set_xlabel("distance from the loaded end (px)", fontsize=7); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
fig.savefig(args.out); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
check(9, "render is not blank", float(pix.std()) > 15, f"pixel std {pix.std():.1f}")
el = time.time() - T0
check(10, "runs in reasonable time", el < 300, f"{el:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
