"""Magic lantern: projecting a painted slide through a lens, phantasmagoria on rails, chromatrope discs, dissolving views.

Source read: Wikipedia, Magic lantern (light source, concave mirror behind it, a glass slide inserted upside down
because a single lens inverts the picture, objective lens focused so the slide is sharp on the screen; candles and
oil lamps, the Argand lamp in the 1790s, limelight in the 1820s at roughly 6,000 to 8,000 lumens, the arc lamp in
the 1860s; 4 inch circular copper-plate sliders; slip, lever, pulley and rack slides; the chromatrope, two painted
glass discs counter-rotating into geometric patterns, around 1844; dissolving views, one image dimmed as a matching
one brightens, made easier by biunial lanterns; phantasmagoria with lanterns on rails or wheels behind the screen,
changing image size and position; a 648 sq ft screen at the Royal Polytechnic).

The source gives no focal lengths or distances. Our models: a thin-lens ray trace; refocusing as the lantern moves;
screen brightness from fixed flux spread over the image; chromatrope discs as two counter-rotating spiral
transmissions whose product carries a radial term; a dissolve with irises opened linearly in area or in diameter.
Focal length, distances and patterns are ours.
Run: python magic_lantern.py --out magic_lantern.png
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="magic_lantern.png"); args = ap.parse_args()
FAILS = []
NCHECK = 5
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok: FAILS.append(k)
rng = np.random.default_rng(1)

F = 200.0                        # mm, our objective focal length
APERT = 25.0                     # mm lens radius
SLIDE_R = 2 * 25.4               # the source's 4 inch circular slide, radius in mm

def focus(screen_dist):
    """Slide distance behind the lens that puts it in focus on a screen screen_dist in front (thin lens)."""
    return 1 / (1 / F - 1 / screen_dist)

def trace(obj_xy, d_o, d_i, n=400):
    """Rays from a slide point through random lens points; returns the hit points on the screen."""
    r = APERT * np.sqrt(rng.random(n)); a = 2 * np.pi * rng.random(n)
    lens = np.stack([r * np.cos(a), r * np.sin(a)], 1)
    slope = (lens - obj_xy) / d_o                 # direction before the lens (per mm along the axis)
    slope_after = slope - lens / F                # thin lens: deflection -h/f
    return lens + slope_after * d_i

# 1. inversion and magnification by ray tracing
d_i = 4000.0; d_o = focus(d_i)
pts = [np.array([20.0, 0.0]), np.array([0.0, 35.0]), np.array([-30.0, -10.0])]
hits = [trace(p, d_o, d_i).mean(0) for p in pts]
spread = max(float(trace(p, d_o, d_i).std(0).max()) for p in pts)
M_trace = np.mean([h[0] / p[0] if abs(p[0]) > 1 else h[1] / p[1] for h, p in zip(hits, pts)])
check(1, "a single lens turns the slide upside down and enlarges it by d_i / d_o, which is why slides go in inverted",
      abs(M_trace + d_i / d_o) / (d_i / d_o) < 0.01 and spread < 1.0,
      f"screen at {d_i / 1000:.0f} m, slide {d_o:.1f} mm behind a {F:.0f} mm lens: traced magnification {M_trace:.2f}, thin-lens -d_i/d_o = {-d_i / d_o:.2f}; "
      f"rays from one slide point land within {spread:.2f} mm (in focus); a {2 * SLIDE_R / 25.4:.0f} in slide becomes {2 * SLIDE_R * d_i / d_o / 1000:.2f} m across")

# 2. phantasmagoria: the lantern rolls back on its rails, the picture grows and dims as 1 / M^2
res2 = []
for D in (2000.0, 4000.0, 8000.0):
    do = focus(D); M = D / do
    n = 20000; r = SLIDE_R * np.sqrt(rng.random(n)); a = 2 * np.pi * rng.random(n)
    obj = np.stack([r * np.cos(a), r * np.sin(a)], 1)
    lens = APERT * np.sqrt(rng.random((n, 1))) * np.stack([np.cos(2 * np.pi * rng.random(n)), np.sin(2 * np.pi * rng.random(n))], 1)
    hit = lens + ((lens - obj) / do - lens / F) * D
    rad = np.hypot(hit[:, 0], hit[:, 1]); inside = rad < 0.5 * SLIDE_R * M
    illum = inside.sum() / (np.pi * (0.5 * SLIDE_R * M) ** 2)       # rays per mm^2 in the central half
    res2.append((D, do, M, illum))
ratio = res2[0][3] / res2[2][3]; Mratio = (res2[2][2] / res2[0][2]) ** 2
check(2, "rolling the lantern back on its rails (and refocusing) makes the ghost bigger and dimmer: brightness falls as 1 / M^2",
      abs(ratio / Mratio - 1) < 0.08 and res2[2][1] < res2[0][1],
      "; ".join(f"{D / 1000:.0f} m: slide at {do:.1f} mm, M {M:.1f}" for D, do, M, _ in res2) + f"; brightness 2 m / 8 m = {ratio:.1f}, (M ratio)^2 = {Mratio:.1f}")

# 3. chromatrope: two counter-rotating spiral discs; their product carries rings that run outward
N = 360; yy, xx = (np.mgrid[0:N, 0:N] - N / 2 + 0.5) * (2 * SLIDE_R / N)
rr = np.hypot(xx, yy); th = np.arctan2(yy, xx)
K, Q = 6, 0.5                                    # six spiral arms, 0.5 rad per mm of radius (ours)
def chromatrope(phi):
    a = 0.5 + 0.5 * np.cos(K * (th - phi) + Q * rr); b = 0.5 + 0.5 * np.cos(K * (th + phi) - Q * rr)
    return a * b * (rr < SLIDE_R)
def radial(img, nb=120):
    bins = (rr / SLIDE_R * nb).astype(int); ok = bins < nb
    return np.bincount(bins[ok], img[ok], nb) / np.maximum(np.bincount(bins[ok], minlength=nb), 1)
phis = np.linspace(0, 0.08, 9); profs = [radial(chromatrope(p)) for p in phis]
rbin = SLIDE_R / 120
rc = (np.arange(120) + 0.5) * rbin
def ring_phase(prof):
    """Phase of the radial ring term cos(2 Q r - psi), fitted over the inner slide."""
    sel = (rc > 8) & (rc < 45); p = prof[sel] - prof[sel].mean()
    return np.arctan2((p * np.sin(2 * Q * rc[sel])).sum(), (p * np.cos(2 * Q * rc[sel])).sum())
ph = np.unwrap([ring_phase(p) for p in profs]); sh = ph / (2 * Q)          # crest radius shift in mm
speed = np.polyfit(phis, sh, 1)[0]
pred = 2 * K / (2 * Q)
check(3, "the chromatrope's counter-rotating spirals multiply into rings that stream outward: K arms and Q rad/mm give a ring speed of K/Q mm per radian",
      abs(speed / pred - 1) < 0.1, f"measured {speed:.1f} mm per radian of turn, predicted K / Q = {pred:.1f}")

# 4. dissolving views: irises opened in step by area keep the screen steady; opened by diameter it dips
t = np.linspace(0, 1, 101)
area_mix = (1 - t) + t                                  # iris areas linear: always sums to one
diam_mix = (1 - t) ** 2 + t ** 2                        # iris diameters linear: area is the square
check(4, "a dissolve keeps the screen steady only if the two irises trade light by area; opening them linearly by diameter dims the middle of the change",
      np.ptp(area_mix) < 1e-9 and diam_mix.min() < 0.55, f"brightness at mid-dissolve: {area_mix[50]:.2f} by area vs {diam_mix[50]:.2f} by diameter")

# ---------------- render ----------------
S = 320
gy, gx = np.mgrid[0:S, 0:S] / S
day = np.zeros((S, S, 3)); day[...] = (0.55, 0.75, 0.95); day[gy > 0.62] = (0.35, 0.60, 0.30)
cv2.circle(day, (240, 70), 28, (1.0, 0.92, 0.55), -1, cv2.LINE_AA)
house = np.array([[90, 200], [150, 150], [210, 200], [210, 250], [90, 250]], np.int32); cv2.fillPoly(day, [house], (0.75, 0.40, 0.30), cv2.LINE_AA)
night = day * np.array([0.18, 0.22, 0.45]); cv2.circle(night, (240, 70), 22, (0.95, 0.95, 0.85), -1, cv2.LINE_AA)
cv2.rectangle(night, (140, 205), (160, 230), (1.0, 0.85, 0.35), -1)
for _ in range(60): cv2.circle(night, (int(rng.integers(0, S)), int(rng.integers(0, 170))), 1, (1, 1, 1), -1)
circle = (np.hypot(gx - 0.5, gy - 0.5) < 0.48)[..., None]
vign = np.clip(1.15 - 1.3 * np.hypot(gx - 0.5, gy - 0.5), 0, 1)[..., None]
warm = np.array([1.0, 0.9, 0.7])
def screen(img): return np.clip(img * circle * vign * warm, 0, 1)
fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor="#141210")
ax = fig.add_axes([0.01, 0.30, 0.36, 0.64]); ax.imshow(screen(day)); ax.set_title("4 in slide on the screen (slide inserted upside down)", fontsize=8, color="w"); ax.axis("off")
for i, tt in enumerate((0.0, 0.5, 1.0)):
    ax = fig.add_axes([0.39 + i * 0.105, 0.62, 0.1, 0.32]); ax.imshow(screen((1 - tt) * day + tt * night)); ax.set_title(f"dissolve {tt:.0%}", fontsize=7, color="w"); ax.axis("off")
cols = np.array([[0.9, 0.2, 0.2], [0.2, 0.5, 0.95], [0.95, 0.85, 0.2]])
for i, p in enumerate((0.0, 0.15, 0.3)):
    c = chromatrope(p)
    a_ = 0.5 + 0.5 * np.cos(K * (th - p) + Q * rr); b_ = 0.5 + 0.5 * np.cos(K * (th + p) - Q * rr)
    rgb = np.clip(np.stack([a_, b_, c * 2], -1) * (rr < SLIDE_R)[..., None], 0, 1) * warm
    ax = fig.add_axes([0.39 + i * 0.105, 0.28, 0.1, 0.30]); ax.imshow(rgb); ax.set_title(f"chromatrope, turn {p:.2f} rad", fontsize=7, color="w"); ax.axis("off")
ax = fig.add_axes([0.73, 0.60, 0.25, 0.32]); Ds = np.linspace(1500, 9000, 100); Ms = Ds / np.array([focus(d) for d in Ds])
ax.plot(Ds / 1000, 1 / Ms ** 2 / (1 / Ms[0] ** 2), color="#f0c060"); ax.set_xlabel("lantern to screen (m)", fontsize=7, color="w"); ax.set_ylabel("relative brightness", fontsize=7, color="w")
ax.tick_params(labelsize=6, colors="w"); ax.set_title("phantasmagoria on rails: dimmer as it grows", fontsize=8, color="w")
ax = fig.add_axes([0.73, 0.12, 0.25, 0.32]); ax.plot(t, area_mix, color="#f0c060", label="irises by area"); ax.plot(t, diam_mix, color="#c06030", label="irises by diameter")
ax.set_ylim(0, 1.1); ax.set_xlabel("dissolve progress", fontsize=7, color="w"); ax.set_ylabel("screen brightness", fontsize=7, color="w"); ax.legend(fontsize=6); ax.tick_params(labelsize=6, colors="w")
ax.set_title("dissolving views", fontsize=8, color="w")
ax = fig.add_axes([0.06, 0.06, 0.28, 0.18]); ax.plot(np.arange(120) * rbin, profs[0], color="#f0c060", label="turn 0"); ax.plot(np.arange(120) * rbin, profs[-1], color="#c06030", label=f"turn {phis[-1]:.2f}")
ax.set_xlabel("radius on the slide (mm)", fontsize=7, color="w"); ax.legend(fontsize=6); ax.tick_params(labelsize=6, colors="w"); ax.set_title(f"chromatrope rings move out at {speed:.0f} mm/rad", fontsize=8, color="w")
fig.savefig(args.out, facecolor=fig.get_facecolor()); plt.close(fig)
pix = cv2.imread(args.out, cv2.IMREAD_GRAYSCALE)
el = time.time() - T0
check(5, "render is not blank and runs in reasonable time", float(pix.std()) > 15 and el < 300, f"pixel std {pix.std():.1f}, {el:.0f} s")
print(f"{NCHECK - len(FAILS)}/{NCHECK} checks passed")
sys.exit(1 if FAILS else 0)
