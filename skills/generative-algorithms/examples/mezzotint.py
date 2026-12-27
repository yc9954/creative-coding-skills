"""Mezzotint: rock a plate until it prints solid black, then scrape and burnish it back towards white.

From the Wikipedia article on mezzotint: an intaglio process, the first to give half-tones without line- or dot-based
techniques such as hatching or stipple; the plate is roughened with thousands of little dots by a rocker, a steel
tool about five inches wide with 45 to 120 teeth per inch, rocked forward to raise burrs, turned and rocked again
until it would print a solid black; the usual method works from dark to light (subtractive), smoothing areas with
scraper and burnisher to lighten them; the pits hold ink when the face is wiped, completely smoothed areas print white;
perhaps one or two hundred good impressions, with plates refreshed by more rocker work; invented by Ludwig von Siegen,
whose earliest known mezzotint dates from 1642 and who worked additively.

Our model (own code, numpy + OpenCV): a plate is a depth map. Each rocker pass stamps rows of tooth pits along one
direction with a little hand jitter; depth adds up. The print seen
at a distance is the ink map blurred. Scraping multiplies the depth by the target tone; each impression wears the
burr by a small fraction (our own wear rate, not from the source). Ink held is 1 - exp(-depth), so deep pits
saturate; that makes the scraper's tone curve non-linear, and we calibrate it with a step wedge.

Run: python3 mezzotint.py --out mezzotint.png      (numpy, OpenCV, matplotlib, a few seconds)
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
ap.add_argument("--out", default="mezzotint.png")
args = ap.parse_args()

H, W = 600, 800
DPI = 600                                            # plate pixels per inch in our model
rng = np.random.default_rng(3)

def rock(depth, angle, tpi=90, row_step=None, jitter=0.6, amount=0.6):
    """One pass of the rocker at `angle` degrees: teeth spaced DPI/tpi px, rows every `row_step` px."""
    s = DPI / tpi; r = row_step or s
    c, si = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    R = int(np.hypot(H, W) / 2) + 4
    u, v = np.meshgrid(np.arange(-R, R, r), np.arange(-R, R, s))
    x = W / 2 + u * c - v * si + rng.normal(0, jitter, u.shape)
    y = H / 2 + u * si + v * c + rng.normal(0, jitter, u.shape)
    keep = (x >= 0) & (x < W) & (y >= 0) & (y < H)
    hits = np.zeros((H, W), np.float32)
    np.add.at(hits, (y[keep].astype(int), x[keep].astype(int)), 1.0)
    size = int(round(s)) | 1                                   # a tooth's pit about as wide as the tooth spacing
    pit = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size)).astype(np.float32)
    return depth + amount * cv2.filter2D(hits, -1, pit, borderType=cv2.BORDER_CONSTANT)
def ink(depth):
    """Ink held: pits fill up, so ink saturates with depth (our model)."""
    return 1 - np.exp(-depth)
def ground(passes, tpi=90, seed=3):
    global rng
    rng = np.random.default_rng(seed)
    d = np.zeros((H, W), np.float32)
    for k in range(passes):
        d = rock(d, 180.0 * k / max(passes, 1) + rng.uniform(0, 5), tpi)
    return d
def view(ink, sigma=4.0):
    return cv2.GaussianBlur(ink, (0, 0), sigma)

# [1] coverage after n passes follows 1 - (1 - p)^n, as if passes were independent
cov = [float((ground(n) > 0).mean()) for n in range(1, 7)]
p1 = cov[0]; pred = [1 - (1 - p1) ** n for n in range(1, 7)]
check(1, "pitted area after n passes tracks 1 - (1 - p)^n from the first pass", max(abs(a - b) for a, b in zip(cov, pred)) < 0.08,
      f"measured {[round(c, 3) for c in cov]} vs predicted {[round(c, 3) for c in pred]}")

# [2] rocking until the plate prints a solid black
dark = [float(view(ink(ground(n))).mean()) for n in (2, 4, 8, 16)]
full = ground(16)
check(2, "more passes in turned directions drive the printed tone to solid black", np.all(np.diff(dark) > 0) and dark[-1] > 0.95,
      f"mean ink after 2/4/8/16 passes: {[round(d, 3) for d in dark]}")

# [3] a completely smoothed area holds no ink and prints white
smoothed = full.copy(); smoothed[200:400, 300:500] = 0
check(3, "an area burnished flat holds no ink: it prints white", float(ink(smoothed)[220:380, 320:480].max()) == 0.0 and float(view(ink(smoothed))[250:350, 350:450].max()) < 1e-3,
      f"max ink in the burnished square {float(view(ink(smoothed))[250:350, 350:450].max()):.1e}")

yy, xx = np.mgrid[0:H, 0:W]; yy = yy / H; xx = xx / W
target = np.clip(0.5 + 0.45 * np.cos(6 * xx) * np.sin(4 * yy), 0, 1).astype(np.float32)   # darkness 0..1
# [4] dark to light: scraping by a naive linear amount misses the tones; a step wedge calibrates the scraper
scrape_levels = np.linspace(0, 1, 21)
wedge = np.array([float(view(ink(full * f))[50:-50, 50:-50].mean()) for f in scrape_levels])   # tone kept vs fraction of burr kept
def calibrated(t_):
    return np.interp(t_, wedge, scrape_levels)
naive = view(ink(full * target)); cal = view(ink(full * calibrated(target)))
err_naive = float(np.abs(naive - view(target))[20:-20, 20:-20].mean()); err_cal = float(np.abs(cal - view(target))[20:-20, 20:-20].mean())
corr = float(np.corrcoef(cal[20:-20, 20:-20].ravel(), view(target)[20:-20, 20:-20].ravel())[0, 1])
check(4, "scraping by the target tone directly prints too dark; a measured step wedge fixes the tone curve", err_cal < 0.03 and err_naive > 3 * err_cal and corr > 0.99,
      f"mean tone error naive {err_naive:.3f}, calibrated {err_cal:.3f} (correlation {corr:.4f}); wedge: keeping 20% of the burr still prints {wedge[4]:.2f}")

# [5] tone without lines: the rocked ground has no strong direction, hatching of the same tone does
def anisotropy(img):
    F = np.abs(np.fft.fftshift(np.fft.fft2(img - img.mean()))) ** 2
    fy, fx = np.mgrid[-H // 2:H // 2, -W // 2:W // 2]
    ang = (np.degrees(np.arctan2(fy, fx)) % 180).astype(int) // 10
    e = np.bincount(ang.ravel(), F.ravel(), 18)
    return float(e.max() / e.mean())
half = ink(full * calibrated(0.5))
hatch = np.zeros((H, W), np.float32)
for x0 in range(0, W, 8):
    hatch[:, x0:x0 + 4] = 1.0
a_mezz, a_hatch = anisotropy(half), anisotropy(hatch)
check(5, "a mid-tone mezzotint has no dominant direction, unlike hatching at the same mean tone", a_hatch > 5 * a_mezz,
      f"peak/mean energy over 18 angle bins: mezzotint {a_mezz:.2f}, hatching {a_hatch:.2f} (tones {float(half.mean()):.2f} / {float(hatch.mean()):.2f})")

# [6] a finer rocker (more teeth per inch) gives a smoother mid-tone at the same viewing distance
grain = {}
for tpi in (45, 120):
    g = ground(16, tpi=tpi)
    w_ = np.array([float(view(ink(g * f))[50:-50, 50:-50].mean()) for f in scrape_levels])
    m = ink(g * np.interp(0.5, w_, scrape_levels))
    v = view(m, 3.0)[50:-50, 50:-50]
    grain[tpi] = (float(v.std()), float(v.mean()))
check(6, "scraped to a 50% tone, a 120-teeth-per-inch ground shows less grain than a 45 one", grain[120][0] < 0.5 * grain[45][0] and all(abs(g[1] - 0.5) < 0.05 for g in grain.values()),
      f"tone std after blur: 45 tpi {grain[45][0]:.3f} (mean {grain[45][1]:.2f}), 120 tpi {grain[120][0]:.3f} (mean {grain[120][1]:.2f})")

# [7] wear and refresh: deep pits hold the darks for a while, then the tone fades; re-rocking restores it
WEAR = 0.01                                        # our assumed loss of burr depth per impression
plate = full.copy(); tones = []
for imp in range(300):
    tones.append(float(view(ink(plate)).mean())); plate = plate * (1 - WEAR)
fade10 = next((i for i, t_ in enumerate(tones) if t_ < 0.9 * tones[0]), None)
refreshed = float(view(ink(plate + ground(8, seed=9))).mean())
lin20 = 1 - (1 - WEAR) ** 20
check(7, "with saturated pits the darks barely change for the first 20 impressions, fade later, and come back after re-rocking",
      tones[0] - tones[20] < 0.01 and fade10 is not None and refreshed > 0.95 * tones[0],
      f"loss after 20 prints {tones[0] - tones[20]:.4f} (a linear ink model would lose {lin20:.3f}); 10% lighter after {fade10} prints at our wear rate {WEAR}; {refreshed:.2f} after a refresh")

# [8] additive (von Siegen) versus subtractive: rock more passes where darker; tones come in whole-pass steps
pass_tone = [0.0] + [float(view(ink(ground(n, seed=11)))[50:-50, 50:-50].mean()) for n in range(1, 17)]
need = np.abs(target[..., None] - np.array(pass_tone)[None, None, :]).argmin(-1)      # passes per pixel
add = np.zeros((H, W), np.float32)
rng = np.random.default_rng(11)
for k in range(16):
    add = add + (rock(np.zeros((H, W), np.float32), 180.0 * k / 16 + rng.uniform(0, 5)) * (need > k))
add_print = view(ink(add))
corr_add = float(np.corrcoef(add_print[20:-20, 20:-20].ravel(), view(target)[20:-20, 20:-20].ravel())[0, 1])
err_add = float(np.abs(add_print - view(target))[20:-20, 20:-20].mean())
check(8, "the additive order (more passes where darker) follows the image too, but its whole-pass steps leave a larger tone error",
      corr_add > 0.95 and err_add > err_cal, f"pass tones {[round(x, 2) for x in pass_tone[:6]]}...; correlation additive {corr_add:.4f} vs subtractive {corr:.4f}; mean error {err_add:.3f} vs {err_cal:.3f}")

# ---------- render: a lit sphere and a pear-ish shape scraped out of a black ground ----------
X, Y = np.meshgrid(np.linspace(-1.6, 1.6, W), np.linspace(-1.2, 1.2, H))
r2 = (X + 0.5) ** 2 + (Y + 0.05) ** 2
nz = np.sqrt(np.clip(0.55 ** 2 - r2, 0, None)) / 0.55
light = np.clip(((X + 0.5) / 0.55 * -0.5 + (Y + 0.05) / 0.55 * -0.5 + nz * 0.7), 0, 1)
pear = ((X - 0.75) / 0.42) ** 2 + ((Y - 0.15 + 0.25 * np.clip(-(Y - 0.15), 0, None)) / 0.6) ** 2
light2 = np.clip(1 - pear, 0, 1) ** 0.6 * np.clip(0.6 - 0.5 * (X - 0.75) - 0.4 * Y, 0, 1)
bright = np.where(r2 < 0.55 ** 2, light, np.where(pear < 1, light2, 0.05 + 0.08 * (Y + 1.2)))
art_plate = ground(16, seed=5) * calibrated(1 - bright.astype(np.float32))
art = 1 - view(ink(art_plate), 1.2)
fig = plt.figure(figsize=(16, 9), facecolor="#efe9dc")
ax = fig.add_axes([0.01, 0.05, 0.6, 0.9]); ax.imshow(art, cmap="gray", vmin=0, vmax=1); ax.set_axis_off()
ax.set_title("mezzotint: rocked to black, then scraped towards light", fontsize=12)
for i, (img, t) in enumerate([(ground(1), "1 rocker pass"), (ground(4), "4 passes"), (full, "16 passes: solid black ground")]):
    a2 = fig.add_axes([0.63 + i * 0.12, 0.62, 0.11, 0.3]); a2.imshow(1 - ink(img[250:330, 350:430]), cmap="gray", vmin=0, vmax=1, interpolation="nearest"); a2.set_axis_off(); a2.set_title(t, fontsize=9)
a3 = fig.add_axes([0.66, 0.12, 0.3, 0.38]); a3.plot(range(1, 301), tones, label="wear (our rate)"); a3.axhline(0.9 * tones[0], ls="--", color="#a33")
a3.set_xlabel("impression"); a3.set_ylabel("mean ink in the darks"); a3.set_title("plate wear over impressions", fontsize=10); a3.legend(fontsize=8)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
