"""Cyanotype: simulate sun printing on brushed sensitised paper: photograms of leaves and lace, a print from a
digital negative, washing, bleaching and tea toning.

From the Wikipedia article: ferric ammonium citrate plus potassium ferricyanide; UV light makes the insoluble
blue pigment Prussian blue; exposure from a few seconds in strong sun to 10-20 minutes on a dull day; a rinse
in water washes away the soluble iron salts; the process reverses light and dark, so a positive needs a
negative; the simplest print is a photogram of objects laid on the paper (Anna Atkins' botanical books);
bleaching lowers the blue, tannin (tea, coffee) tones it towards brown or black; Herschel, 1842.

Our model (own code): UV dose E = I * t * transmission; pigment density D = Dmax (1 - exp(-E / E0)) only
where the paper was coated; washing removes the yellow-green sensitiser; colour mixes paper white towards
Prussian blue by D / Dmax. An object standing off the paper casts a soft edge from the sun's width (about half
a degree, our assumption).

Run: python3 cyanotype.py --out cyanotype.png      (numpy + opencv + matplotlib, a few seconds)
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
ap.add_argument("--out", default="cyanotype.png")
args = ap.parse_args()

H, W = 360, 480
PAPER = np.array([0.96, 0.94, 0.88])
BLUE = np.array([0.06, 0.20, 0.45])          # Prussian blue, roughly
SENS = np.array([0.86, 0.86, 0.45])          # unexposed sensitiser, yellow-green
DMAX, E0 = 1.0, 1.0
rng = np.random.default_rng(4)


def coating():
    """Brushed coating: ragged edges and uneven strokes."""
    m = np.zeros((H, W))
    for y in range(30, H - 30, 18):
        jit = rng.normal(0, 6, 2)
        cv2.line(m, (int(25 + jit[0]), y), (int(W - 25 + jit[1]), y + int(rng.normal(0, 3))), float(rng.uniform(0.8, 1.0)), 22)
    m = cv2.GaussianBlur(m, (0, 0), 1.5)
    return np.clip(m, 0, 1)


def density(E, coat):
    return DMAX * (1 - np.exp(-E / E0)) * coat


def colour(D, tone=0.0, bleach=0.0):
    d = np.clip(D * (1 - bleach), 0, DMAX)[..., None] / DMAX
    ink = (1 - tone) * BLUE + tone * np.array([0.28, 0.22, 0.18])
    return PAPER * (1 - d) + ink * d


def leaf_mask(cx, cy, s, ang):
    m = np.zeros((H, W), np.uint8)
    cv2.ellipse(m, (cx, cy), (int(60 * s), int(22 * s)), ang, 0, 360, 255, -1)
    for k in range(-4, 5):
        a = math.radians(ang)
        px, py = cx + k * 12 * s * math.cos(a), cy + k * 12 * s * math.sin(a)
        cv2.line(m, (int(px), int(py)), (int(px + 26 * s * math.cos(a + 0.9)), int(py + 26 * s * math.sin(a + 0.9))), 0, 1)
    return m > 0


def transmission_photogram():
    T = np.ones((H, W))
    T[leaf_mask(150, 140, 1.0, 30)] = 0.0                    # opaque leaf
    T[leaf_mask(330, 200, 1.2, -20)] = 0.3                   # thin petal, translucent
    lace = (np.add.outer(np.sin(np.arange(H) / 3.0), np.sin(np.arange(W) / 3.0)) > 0.8)
    T[250:330, 60:220][lace[250:330, 60:220]] = 0.0          # lace strip
    return T


PX_PER_MM = 2.0                                  # the sheet is 240 x 180 mm


def soft(T, gap_mm, sun_deg=0.53):
    """Object whose edge sits gap_mm above the paper: the sun's disc blurs its shadow edge by gap * tan(angle)."""
    w = gap_mm * math.tan(math.radians(sun_deg)) * PX_PER_MM          # blur diameter in pixels
    if w < 0.05:
        return T
    ss = 8                                                           # supersample the disc kernel
    r = w / 2 * ss
    n = int(math.ceil(r)) * 2 + 1
    yy_, xx_ = np.mgrid[0:n, 0:n] - n // 2
    k = (np.hypot(xx_, yy_) <= r).astype(np.float32)
    k = cv2.resize(k, (max(1, n // ss) | 1, max(1, n // ss) | 1), interpolation=cv2.INTER_AREA)
    return cv2.filter2D(T.astype(np.float32), -1, k / k.sum(), borderType=cv2.BORDER_REPLICATE)

coat = coating()
T = transmission_photogram()
E = 3.0 * T
D = density(E, coat)

# [1] light makes blue, shade stays paper
leaf = leaf_mask(150, 140, 1.0, 30) & (coat > 0.95)
openc = (T == 1) & (coat > 0.95)
check(1, "sunlit coating turns blue, the leaf's shadow stays paper white", D[leaf].max() == 0 and D[openc].mean() > 0.9,
      f"density under the opaque leaf {D[leaf].max():.3f}, in open sun {D[openc].mean():.3f} (Dmax {DMAX})")

# [2] density saturates
e = np.array([0.5, 1, 2, 4, 8])
d = density(e, 1.0)
check(2, "longer exposure darkens less and less", np.all(np.diff(d) > 0) and np.all(np.diff(d / e) < 0) and d[-1] > 0.99,
      f"density at doses {[float(x) for x in e]}: {[round(float(x), 3) for x in d]}")

# [3] reciprocity: strong sun short = dull day long
sun, dull = 1.0, 0.01
t_sun = 3.0 / sun
check(3, "same dose, same blue: bright sun briefly or dull light for longer", density(sun * t_sun, 1) == density(dull * (t_sun * sun / dull), 1),
      f"light 100x dimmer needs 100x the time: {t_sun:.0f} units vs {t_sun * sun / dull:.0f} units for density {density(3.0, 1):.3f}")

# [4] negatives: a print reverses tones
yy, xx = np.mgrid[0:H, 0:W]
photo = 0.5 + 0.45 * np.sin(xx / 40.0) * np.cos(yy / 55.0)                # stand-in grey picture, 1 = light
neg = 1 - photo                                                          # digital negative: light areas opaque
Dpos = density(3.0 * neg, 1.0)
Dbad = density(3.0 * photo, 1.0)
lum_pos = colour(Dpos).mean(2)
r_pos = np.corrcoef(lum_pos.ravel(), photo.ravel())[0, 1]
r_bad = np.corrcoef(colour(Dbad).mean(2).ravel(), photo.ravel())[0, 1]
check(4, "printing through a negative gives a positive; the photo itself prints reversed", r_pos > 0.9 and r_bad < -0.9,
      f"print brightness vs picture: {r_pos:.3f} through the negative, {r_bad:.3f} straight from the picture")

# [5] washing: before the rinse the coating is yellow-green; after, unexposed coating is paper again
before = np.where(coat[..., None] > 0, (1 - coat[..., None]) * PAPER + coat[..., None] * SENS, PAPER)
before = before * (1 - (D / DMAX)[..., None]) + BLUE * (D / DMAX)[..., None]
after = colour(D)
check(5, "the rinse clears the sensitiser, leaving paper under the leaf", np.abs(after[leaf] - PAPER).max() < 1e-12 and
      np.abs(before[leaf] - PAPER).max() > 0.3,
      f"under the leaf: before washing off by {np.abs(before[leaf] - PAPER).max():.2f}, after {np.abs(after[leaf] - PAPER).max():.1e}")

# [6] translucent things give mid blue
petal = leaf_mask(330, 200, 1.2, -20) & (coat > 0.95)
check(6, "a translucent petal prints between paper and full blue", 0 < D[leaf].mean() + 0.1 < D[petal].mean() < D[openc].mean() - 0.1,
      f"density: opaque leaf {D[leaf].mean():.2f} < petal (30% light) {D[petal].mean():.2f} < open {D[openc].mean():.2f}")

# [7] bleach and tea
def hue_sat(c):
    hsv = cv2.cvtColor(c.reshape(1, 1, 3).astype(np.float32), cv2.COLOR_RGB2HSV)[0, 0]
    return hsv[0], hsv[1]
full = colour(np.array([[0.95]]))[0, 0]
bl = colour(np.array([[0.95]]), bleach=0.5)[0, 0]
tea = colour(np.array([[0.95]]), tone=0.8)[0, 0]
h0, s0 = hue_sat(full); hb, sb = hue_sat(bl); ht, st = hue_sat(tea)
check(7, "bleach pales the blue; tea moves it towards brown", np.mean(bl) > np.mean(full) + 0.2 and (ht < 60 or ht > 300) and 190 < h0 < 230,
      f"hue / brightness: plain {h0:.0f} deg, {np.mean(full):.2f}; bleached {hb:.0f} deg, {np.mean(bl):.2f}; tea-toned {ht:.0f} deg, {np.mean(tea):.2f}")

# [8] a leaf lifted off the paper prints a softer edge
def edge_width(gap):
    Tm = np.ones((80, 200)); Tm[:, :100] = 0
    Ds = density(3.0 * soft(Tm, gap), 1.0)[40]
    lo, hi = 0.1 * Ds.max(), 0.9 * Ds.max()
    return int(np.sum((Ds > lo) & (Ds < hi)))
w0, w2, w6 = edge_width(0), edge_width(200), edge_width(600)
check(8, "an object standing off the paper prints a softer edge, wider with the height", w0 <= 1 and w6 > 2 * w2 > w0,
      f"10-90% edge width {w0} px flat, {w2} px at 200 mm, {w6} px at 600 mm (sun about half a degree; {PX_PER_MM:.0f} px/mm)")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#ebe7df")
pg = colour(density(3.0 * T, coat))
a = fig.add_axes([0.02, 0.38, 0.4, 0.58]); a.imshow(pg); a.axis("off"); a.set_title("photogram: leaf, translucent petal, lace (washed)", fontsize=10)
a = fig.add_axes([0.44, 0.38, 0.26, 0.58]); a.imshow(np.clip(before, 0, 1)); a.axis("off"); a.set_title("just after exposure, before the rinse", fontsize=10)
a = fig.add_axes([0.72, 0.6, 0.26, 0.36]); a.imshow(colour(Dpos)); a.axis("off"); a.set_title("print through a digital negative", fontsize=10)
a = fig.add_axes([0.72, 0.2, 0.26, 0.36]); a.imshow(colour(density(3.0 * T, coat), tone=0.8)); a.axis("off"); a.set_title("toned in tea", fontsize=10)
a = fig.add_axes([0.06, 0.07, 0.25, 0.24])
ee = np.linspace(0, 8, 100); a.plot(ee, density(ee, 1.0), color="#1a3a73"); a.set_xlabel("UV dose (E / E0)"); a.set_ylabel("density")
a.set_facecolor("#ebe7df"); a.set_title("saturating exposure curve", fontsize=9)
a = fig.add_axes([0.38, 0.07, 0.28, 0.24])
for g, c in ((0, "#000"), (200, "#1a3a73"), (600, "#7a9cc6")):
    Tm = np.ones((80, 200)); Tm[:, :100] = 0
    a.plot(density(3.0 * soft(Tm, g), 1.0)[40], color=c, label=f"lifted {g} mm")
a.set_xlim(80, 120); a.legend(fontsize=8); a.set_facecolor("#ebe7df"); a.set_title("shadow edge of an object flat vs standing tall", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
