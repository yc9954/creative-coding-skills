"""Batik: wax-resist dyeing in layers, light dye to dark, with crackle.

Batik keeps dye off cloth with wax. The maker waxes what should stay white, dyes the cloth, waxes what
should keep that first colour, dyes again in a darker bath, and so on; boiling the wax off at the end
shows every layer. Each bath dyes over the ones before, so the order runs from the lightest dye to the
darkest (a turquoise bath over yellow gives green). Wax drawn by hand with a canting (batik tulis) wobbles;
wax printed with a copper stamp (batik cap) repeats exactly. Wax with more paraffin cracks when the cloth
is handled, and the last bath runs into the cracks as fine dark veins (crackle); beeswax alone does not
crack.

Our model (written from that description, no code taken from anywhere):
- cloth colour = cloth white * exp(-A) per linear RGB channel, where A is the summed absorbance of the
  baths a pixel was open to (a Beer-Lambert style subtractive mix);
- wax layers are masks built from a kawung-like motif of four petals around a dot in each cell;
- crackle: after the last waxing the wax splits into plates. Plates are cells of a warped Voronoi diagram
  whose seed density grows with the paraffin share; pixels on plate borders inside the wax take part of
  the last bath.

Run: python3 batik.py --out batik.png      (numpy + matplotlib, about 15 s)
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
ap.add_argument("--out", default="batik.png")
args = ap.parse_args()

S, P = 360, 60                      # cloth size and motif period in pixels
CLOTH = np.array([0.96, 0.94, 0.88])
DYES = {                            # absorbance per linear R, G, B
    "yellow": np.array([0.03, 0.12, 1.40]),
    "turquoise": np.array([1.50, 0.20, 0.12]),
    "soga brown": np.array([1.10, 1.70, 2.40]),
}
CRACK_DYE = 0.55                    # share of the last bath that gets through a crack


def to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)


def lab(lin):
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = lin @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def motif(style, rng):
    """Masks (outline, petal fill, ring) for a kawung-like repeat. style 'cap' stamps one tile everywhere
    with a 1 px registration slip per stamp; 'tulis' redraws every petal by hand with its own wobble."""
    y, x = np.mgrid[0:S, 0:S].astype(float)
    ci, cj = (y // P).astype(int), (x // P).astype(int)
    n = S // P
    if style == "cap":
        slip = rng.integers(-1, 2, size=(n, n, 2)).astype(float)
        jit = np.zeros((n, n, 4, 6))
    else:
        slip = np.zeros((n, n, 2))
        jit = rng.normal(0, 1, size=(n, n, 4, 6))
    ly = y - ci * P - P / 2 - slip[ci, cj, 0]
    lx = x - cj * P - P / 2 - slip[ci, cj, 1]
    outline = np.zeros((S, S), bool)
    fill = np.zeros((S, S), bool)
    for k in range(4):
        ang = np.pi / 4 + k * np.pi / 2 + 0.06 * jit[ci, cj, k, 0]
        a = 13.0 * (1 + 0.06 * jit[ci, cj, k, 1])
        b = 7.0 * (1 + 0.08 * jit[ci, cj, k, 2])
        w = 1.6 * (1 + 0.25 * jit[ci, cj, k, 3]).clip(0.5, 2)
        cx = 15.5 * np.cos(ang) + 1.2 * jit[ci, cj, k, 4]
        cy = 15.5 * np.sin(ang) + 1.2 * jit[ci, cj, k, 5]
        u = (lx - cx) * np.cos(ang) + (ly - cy) * np.sin(ang)
        v = -(lx - cx) * np.sin(ang) + (ly - cy) * np.cos(ang)
        r = np.sqrt((u / a) ** 2 + (v / b) ** 2)
        outline |= np.abs(r - 1) * b < w
        fill |= r < 1
    rr = np.hypot(lx, ly)
    outline |= rr < 3.2                                    # centre dot stays white
    ring = (np.abs(rr - 27.5) < 2.4)                       # ring that keeps the green
    return outline, fill & ~outline, ring & ~outline & ~fill


def cracks(wax, paraffin, rng):
    """Crack pixels: borders of warped Voronoi plates inside the wax. No paraffin, no plates."""
    nseed = int(round(900 * paraffin ** 2))
    if nseed < 2:
        return np.zeros_like(wax)
    y, x = np.mgrid[0:S, 0:S].astype(float)
    # warp the plane so plate borders wander like real cracks
    wy = y + 3.0 * np.sin(x / 9.0 + 1.3) + 2.0 * np.sin((x + y) / 5.0)
    wx = x + 3.0 * np.sin(y / 11.0 + 0.4) + 2.0 * np.sin((x - y) / 6.0)
    seeds = []                                   # plates have a least size: reject seeds closer than 7 px
    while len(seeds) < nseed:
        q = rng.uniform(0, S, size=2)
        if all((q[0] - t[0]) ** 2 + (q[1] - t[1]) ** 2 > 49 for t in seeds):
            seeds.append(q)
    seeds = np.array(seeds)
    pts = np.stack([wy.ravel(), wx.ravel()], 1)
    best = np.full((pts.shape[0], 2), np.inf)
    for s0 in range(0, nseed, 128):
        d = ((pts[:, None, :] - seeds[None, s0:s0 + 128, :]) ** 2).sum(-1)
        both = np.concatenate([best, d], 1)
        best = np.partition(both, 1, axis=1)[:, :2]
    d1, d2 = np.sqrt(best.min(1)), np.sqrt(best.max(1))
    edge = (d2 - d1 < 0.8).reshape(S, S)
    return edge & wax


def dye(layers, order, crack_mask=None):
    """layers[k] is the wax present during bath k (cumulative). Returns linear RGB cloth."""
    A = np.zeros((S, S, 3))
    for k, name in enumerate(order):
        open_ = ~layers[k]
        A[open_] += DYES[name]
        if crack_mask is not None and k == len(order) - 1:
            A[crack_mask & layers[k]] += CRACK_DYE * DYES[name]
    return CLOTH * np.exp(-A)


rng = np.random.default_rng(11)
outline, fill, ring = motif("cap", rng)
wax1 = outline
wax2 = wax1 | fill
wax3 = wax2 | ring
order = ["yellow", "turquoise", "soga brown"]
layers = [wax1, wax2, wax3]
crack = cracks(wax3, 0.6, np.random.default_rng(3))
final = dye(layers, order, crack)
plain = dye(layers, order)

# [1] wax resists exactly
white = wax1 & ~crack
check(1, "wax keeps the cloth undyed", np.allclose(final[white], CLOTH),
      f"{white.sum()} pixels waxed before the first bath and not cracked are exactly the cloth colour")

# [2] overdyeing mixes subtractively
yel = (wax2 & ~wax1 & ~crack)
grn = (wax3 & ~wax2 & ~crack)
cy, cg = to_srgb(final[yel][0]), to_srgb(final[grn][0])
ok2 = cy[0] > cy[2] + 0.4 and cy[1] > cy[2] + 0.4 and cg[1] > cg[0] + 0.2 and cg[1] > cg[2] + 0.1
check(2, "turquoise over yellow gives green", ok2,
      f"petals kept after the yellow bath read sRGB {np.round(cy, 2)}, the ring kept after turquoise "
      f"reads {np.round(cg, 2)}")

# [3] light to dark
dark_first = dye(layers, ["soga brown", "turquoise", "yellow"])
L_ok = lab(plain)
L_bad = lab(dark_first)
classes = [wax1, wax2 & ~wax1, wax3 & ~wax2, ~wax3]
spread_ok = min(np.linalg.norm(L_ok[a].mean(0) - L_ok[b].mean(0)) for i, a in enumerate(classes) for b in classes[i + 1:])
spread_bad = min(np.linalg.norm(L_bad[a].mean(0) - L_bad[b].mean(0)) for i, a in enumerate(classes) for b in classes[i + 1:])
y_on_white = np.linalg.norm(lab(CLOTH * np.exp(-DYES["yellow"])) - lab(CLOTH))
y_on_brown = np.linalg.norm(lab(CLOTH * np.exp(-DYES["soga brown"] - DYES["yellow"])) - lab(CLOTH * np.exp(-DYES["soga brown"])))
check(3, "dyeing light to dark keeps the layers apart", spread_ok > 1.5 * spread_bad and y_on_white > 2 * y_on_brown,
      f"closest two of the four wax zones Delta E {spread_ok:.1f} apart light-first vs {spread_bad:.1f} dark-first; "
      f"a yellow bath shifts white cloth by {y_on_white:.1f} but brown cloth by only {y_on_brown:.1f}")

# [4] one tone per layer
uniq = np.unique(np.round(final[~crack], 6), axis=0)
check(4, "three baths give four tones", len(uniq) == 4,
      f"{len(uniq)} distinct colours outside the cracks (cloth white, yellow, green, brown)")

# [5] crackle grows with paraffin
fracs = []
plates = []
for p in (0.0, 0.3, 0.6, 0.9):
    c = cracks(wax3, p, np.random.default_rng(3))
    fracs.append(c.sum() / wax3.sum())
    plates.append(int(round(900 * p ** 2)))
ok5 = fracs[0] == 0 and all(fracs[i] < fracs[i + 1] for i in range(3))
check(5, "more paraffin, more crackle", ok5,
      "crack share of the wax " + ", ".join(f"{f:.1%}" for f in fracs) + " at paraffin 0 / 0.3 / 0.6 / 0.9 "
      "(beeswax alone: none)")

# [6] cracks stay in the wax and are thin
outside = (crack & ~wax3).sum()
# a vein is thin if few crack pixels have crack all around them (3 x 3)
core = crack.copy()
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        core &= np.roll(np.roll(crack, dy, 0), dx, 1)
thick = core.sum() / max(crack.sum(), 1)
check(6, "cracks are thin veins inside the wax", outside == 0 and thick < 0.05,
      f"{outside} crack pixels outside the wax; only {thick:.1%} of crack pixels have crack on all 8 sides")

# [7] cap repeats, tulis wobbles
def repeat_score(mask):
    m = mask.astype(float)
    for ax_ in (0, 1):                      # 5 px box blur, so a 1 px stamp slip still counts as a repeat
        m = sum(np.roll(m, d, ax_) for d in range(-2, 3)) / 5
    m = m - m.mean()
    sh = np.roll(np.roll(m, P, 0), P, 1)
    return float((m * sh).sum() / (m * m).sum())
o_cap, _, _ = motif("cap", np.random.default_rng(5))
o_tul, _, _ = motif("tulis", np.random.default_rng(5))
rc, rt = repeat_score(o_cap), repeat_score(o_tul)
check(7, "stamped wax repeats, hand-drawn wax does not", rc > rt + 0.15,
      f"overlap of the wax outline with itself one motif period away: cap {rc:.2f}, tulis {rt:.2f}")

# [8] crackle shows
dE_crack_white = float(np.linalg.norm(lab(final[crack & wax1]).mean(0) - lab(CLOTH)))
check(8, "crackle veins are visible on the light zones", dE_crack_white > 20,
      f"cracks through the white wax sit Delta E {dE_crack_white:.0f} from the cloth")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#efe9dd")
ax = fig.add_axes([0.30, 0.08, 0.42, 0.84])
ax.imshow(to_srgb(final), interpolation="nearest"); ax.axis("off")
ax.set_title("batik cap: wax, yellow, wax, turquoise, wax, crumple, soga brown, wax boiled off", fontsize=11)
stages = [
    ("wax 1 on cloth", np.where(wax1[..., None], [0.85, 0.75, 0.45], CLOTH)),
    ("after yellow + wax 2", np.where(wax2[..., None], [0.85, 0.75, 0.45], dye([wax1], ["yellow"]))),
    ("after turquoise + wax 3", np.where(wax3[..., None], [0.85, 0.75, 0.45], dye([wax1, wax2], ["yellow", "turquoise"]))),
    ("dark bath first (wrong order)", dark_first),
]
for k, (t, im) in enumerate(stages):
    ax = fig.add_axes([0.02 + (k % 2) * 0.135, 0.52 - (k // 2) * 0.44, 0.125, 0.4])
    ax.imshow(to_srgb(np.asarray(im, float))[:180, :180], interpolation="nearest"); ax.axis("off"); ax.set_title(t, fontsize=9)
for k, p in enumerate((0.0, 0.3, 0.6, 0.9)):
    c = cracks(wax3, p, np.random.default_rng(3))
    im = dye(layers, order, c)
    ax = fig.add_axes([0.745 + (k % 2) * 0.125, 0.52 - (k // 2) * 0.44, 0.115, 0.4])
    ax.imshow(to_srgb(im)[90:210, 90:210], interpolation="nearest"); ax.axis("off")
    ax.set_title(f"paraffin {p:.1f}: {fracs[k]:.1%} cracked", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt_ = time.time() - T0
check(10, "runs in reasonable time", rt_ < 300, f"{rt_:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
