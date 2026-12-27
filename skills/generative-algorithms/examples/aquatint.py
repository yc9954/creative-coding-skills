"""Aquatint: tone from acid biting between rosin grains, built up with stop-out in stages, plus a sugar lift.

From the Wikipedia article on aquatint: a variant of etching that gives areas of tone rather than lines; powdered
rosin, acid resistant, is blown onto the plate in an aquatint box and fixed by controlled heating; the first bite of
30 seconds to 1 minute leaves the plate at about a 50% halftone, and more than thirty minutes should give a very dark
area; the artist bites again and again, progressively stopping out areas that have reached their tone, and areas
meant to stay white can be stopped out before any biting; biting for many hours (up to 24) is as dark as one hour,
but the deep etch gives raised ink; in a sugar lift, ink and melted sugar are brushed on, the plate is covered with
asphaltum, and warm water lifts the sugar so only the brushed areas are aquatinted. Jean-Baptiste Le Prince
publicised it; Goya made the greatest aquatint prints.

Our model (own code, numpy + OpenCV): rosin grains are random disks; acid bites exposed metal downwards at a steady
rate and creeps sideways under grains; ink held is 1 - exp(-depth / d0) per pixel, and the print is that ink blurred.
The bite rates are ours: we fit one constant so a 45 s bite prints 50%, then the 30 min and 24 h behaviour are
predictions checked against the page.

Run: python3 aquatint.py --out aquatint.png      (numpy, OpenCV, matplotlib, a few seconds)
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
ap.add_argument("--out", default="aquatint.png")
args = ap.parse_args()

H, W = 480, 640
def rosin(n_grains, radius=3, seed=0):
    """Grains settling from the box: n random disks, fused (heated) onto the plate."""
    r = np.random.default_rng(seed)
    g = np.zeros((H, W), np.uint8)
    for x, y in zip(r.integers(0, W, n_grains), r.integers(0, H, n_grains)):
        cv2.circle(g, (int(x), int(y)), radius, 1, -1)
    return g.astype(bool)

# [1] the box: covered fraction follows 1 - exp(-n a / A) for randomly settling grains
disk_area = float(cv2.circle(np.zeros((9, 9), np.uint8), (4, 4), 3, 1, -1).sum())
cover = {n: float(rosin(n).mean()) for n in (2000, 5000, 10000, 20000)}
pred = {n: 1 - np.exp(-n * disk_area / (H * W)) for n in cover}
check(1, "rosin cover after n grains follows 1 - exp(-n a / A)", all(abs(cover[n] - pred[n]) < 0.02 for n in cover),
      ", ".join(f"{n}: {cover[n]:.3f} vs {pred[n]:.3f}" for n in cover))

GROUND = rosin(31000, 1)                                # fine rosin, about 40% of the plate covered
DIST = cv2.distanceTransform(GROUND.astype(np.uint8), cv2.DIST_L2, 3)   # distance under a grain to bare metal
DIST = DIST * np.random.default_rng(1).uniform(0.3, 1.7, DIST.shape)    # grains fuse unevenly, so the acid creeps unevenly (ours)
D0 = 1.0
def bite(seconds, ground=GROUND, dist=DIST, rate=None, creep=None):
    """Depth after biting: bare metal bites at `rate` per second; acid creeps under grains at `creep` px per second."""
    rate = RATE if rate is None else rate; creep = CREEP if creep is None else creep
    t_reach = np.where(ground, dist / creep, 0.0)
    return rate * np.clip(seconds - t_reach, 0, None)
def tone(depth, sigma=3.0):
    return cv2.GaussianBlur(1 - np.exp(-depth / D0), (0, 0), sigma)

# [2] fit one constant: a 45 s first bite prints a 50% halftone
CREEP = 1 / 240.0                                      # our assumption: one pixel per four minutes under the rosin
lo, hi = 1e-5, 1.0
for _ in range(60):
    RATE = (lo * hi) ** 0.5
    if tone(bite(45)).mean() < 0.5: lo = RATE
    else: hi = RATE
t30, t60 = float(tone(bite(30)).mean()), float(tone(bite(60)).mean())
check(2, "with the bite rate fitted to 50% at 45 s, a 30 s and a 60 s bite bracket the page's 'about 50%'", 0.35 < t30 < 0.5 < t60 < 0.65,
      f"fitted rate {RATE:.4f} depth/s; tones 30 s {t30:.3f}, 45 s {float(tone(bite(45)).mean()):.3f}, 60 s {t60:.3f}")

# [3] prediction: thirty minutes is very dark
t1800 = float(tone(bite(1800)).mean())
check(3, "prediction: a 30 minute bite prints very dark", t1800 > 0.9, f"tone after 30 min {t1800:.3f}")

# [4] prediction: 24 hours is as dark as one hour, only much deeper
t1h, t24h = float(tone(bite(3600)).mean()), float(tone(bite(86400)).mean())
d1h, d24h = float(bite(3600).max()), float(bite(86400).max())
check(4, "prediction: 24 hours prints as dark as one hour, while the etch is about 24 times deeper (raised ink)", abs(t24h - t1h) < 0.01 and d24h / d1h > 20,
      f"tone 1 h {t1h:.4f}, 24 h {t24h:.4f}; deepest bite {d1h:.1f} vs {d24h:.1f}")

# [5] staged biting with stop-out: lighter areas stopped first; each area ends with the bite time its tone needs
times = np.unique(np.r_[np.geomspace(5, 1800, 40), 45.0])
curve = np.array([float(tone(bite(t)).mean()) for t in times])
def seconds_for(target):
    return float(np.interp(target, curve, times))
levels = [0.0, 0.25, 0.5, 0.7, 0.85, 0.95]             # 0 = stopped out before any bite (white)
need = [0 if L == 0 else seconds_for(L) for L in levels]
band = (np.arange(W) * len(levels) // W)[None, :].repeat(H, 0)
total = np.zeros((H, W)); schedule = []
order = np.argsort(need)
elapsed = 0.0
for i in order:                                         # bite in stages; after each stage stop out the finished band
    dt = need[i] - elapsed
    if dt > 0:
        schedule.append((round(dt, 1), [int(j) for j in order if need[j] >= need[i]]))
        elapsed = need[i]
    total[band == i] = elapsed
plate = np.zeros((H, W))
for i in range(len(levels)):
    m = band == i
    plate[m] = bite(total[m].max())[m]
printed = tone(plate)
got = [float(printed[40:-40, i * W // len(levels) + 20:(i + 1) * W // len(levels) - 20].mean()) for i in range(len(levels))]
check(5, "staged biting with progressive stop-out lands every band on its tone (first band stopped out before biting stays white)",
      all(abs(g - L) < 0.03 for g, L in zip(got, levels)) and got[0] < 1e-6,
      f"targets {levels} -> printed {[round(g, 3) for g, L in zip(got, levels)]}; {len(schedule)} immersions, stage lengths {[s[0] for s in schedule]} s")

# [6] grain size: a coarse rosin leaves more visible grain than a fine one at the same mean tone
grain = {}
for name, n, rad in (("coarse", 800, 8), ("fine", 31000, 1)):
    g = rosin(n, rad, seed=4); dd = cv2.distanceTransform(g.astype(np.uint8), cv2.DIST_L2, 3)
    ts = np.array([float(tone(bite(t, g, dd)).mean()) for t in times])
    p = tone(bite(np.interp(0.5, ts, times), g, dd), 2.0)[30:-30, 30:-30]
    grain[name] = (float(g.mean()), float(p.mean()), float(p.std()))
check(6, "at a 50% tone a coarse rosin shows more grain than a fine one", grain["coarse"][2] > 2 * grain["fine"][2] and all(abs(v[1] - 0.5) < 0.05 for v in grain.values()),
      ", ".join(f"{k}: cover {v[0]:.2f}, tone {v[1]:.2f}, grain std {v[2]:.3f}" for k, v in grain.items()))

# [7] sugar lift: only the brushed strokes are opened and aquatinted; the asphaltum keeps the rest white
strokes = np.zeros((H, W), np.uint8)
rs = np.random.default_rng(7)
for k in range(9):
    pts = np.cumsum(rs.normal(0, 14, (30, 2)), 0) + np.array([rs.uniform(80, W - 80), rs.uniform(80, H - 80)])
    cv2.polylines(strokes, [pts.astype(np.int32)], False, 1, int(rs.integers(6, 16)), cv2.LINE_AA)
open_ = strokes.astype(bool)
sugar = tone(np.where(open_, bite(seconds_for(0.85)), 0.0), 1.5)
inside, outside = float(sugar[cv2.erode(strokes, np.ones((5, 5), np.uint8)).astype(bool)].mean()), float(sugar[cv2.dilate(strokes, np.ones((15, 15), np.uint8)) == 0].max())
check(7, "sugar lift: the brushed strokes print dark and everything under the asphaltum prints white", inside > 0.7 and outside < 1e-6,
      f"mean tone inside strokes {inside:.3f}, max tone well outside {outside:.1e}")

# [8] the bite curve only climbs and then saturates: late minutes add almost nothing
first_min = float(np.interp(60, times, curve) - curve[0]); last10 = float(curve[-1] - np.interp(1200, times, curve))
check(8, "tone never falls with longer biting, and it saturates: the last ten minutes add under 1% while the first minute adds over 40%",
      np.all(np.diff(curve) >= -1e-9) and last10 < 0.01 and first_min > 0.4, f"first minute +{first_min:.3f}, from 20 to 30 min +{last10:.4f}")

# ---------- render: a staged-bite landscape with a sugar-lift tree ----------
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W], float)[:, None, None]
yy, xx = yy, xx
ridge1 = 0.55 + 0.08 * np.sin(9 * xx + 1) + 0.04 * np.sin(23 * xx)
ridge2 = 0.7 + 0.05 * np.sin(6 * xx + 3) + 0.03 * np.sin(31 * xx + 2)
zone = np.where(yy < 0.18 + 0.05 * np.sin(5 * xx), 0, np.where(yy < ridge1, 1, np.where(yy < ridge2, 3, 4)))
sun = (xx - 0.72) ** 2 * (W / H) ** 2 + (yy - 0.22) ** 2 < 0.07 ** 2
zone = np.where(sun, -1, zone)
lvl = {-1: 0.0, 0: 0.18, 1: 0.45, 3: 0.72, 4: 0.9}
art_plate = np.zeros((H, W))
for z, L in lvl.items():
    if L > 0:
        art_plate[zone == z] = bite(seconds_for(L))[zone == z]
tree = np.zeros((H, W), np.uint8)
cv2.line(tree, (150, 300), (160, 120), 1, 9, cv2.LINE_AA)
for a, l in ((-0.9, 70), (-0.3, 90), (0.4, 80), (1.0, 60)):
    cv2.line(tree, (157, 170), (int(157 + l * np.sin(a)), int(170 - l * np.cos(a))), 1, 4, cv2.LINE_AA)
art_plate = np.where(tree.astype(bool), bite(seconds_for(0.97)), art_plate)
art = 1 - tone(art_plate, 1.2)
fig = plt.figure(figsize=(16, 9), facecolor="#efe9dc")
ax = fig.add_axes([0.01, 0.05, 0.6, 0.88]); ax.imshow(art, cmap="gray", vmin=0, vmax=1); ax.set_axis_off()
ax.set_title("aquatint: sky, hills and ground bitten in stages, tree by sugar lift", fontsize=12)
a2 = fig.add_axes([0.63, 0.55, 0.16, 0.38]); a2.imshow(1 - printed, cmap="gray", vmin=0, vmax=1); a2.set_axis_off(); a2.set_title("stop-out steps", fontsize=10)
a3 = fig.add_axes([0.82, 0.55, 0.16, 0.38]); a3.imshow(~GROUND[100:160, 100:160], cmap="gray", interpolation="nearest"); a3.set_axis_off(); a3.set_title("rosin ground (black = grain)", fontsize=10)
a4 = fig.add_axes([0.67, 0.1, 0.3, 0.33]); a4.semilogx(times, curve, "o-"); a4.axhline(0.5, ls=":", color="#999"); a4.axvline(45, ls=":", color="#999")
a4.set_xlabel("bite time (s)"); a4.set_ylabel("printed tone"); a4.set_title("bite curve (fitted at 45 s, the rest predicted)", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
