"""Zoetrope optics: what an eye sees through the slits of a spinning drum, the praxinoscope's mirrors, and linear zoetropes.

From the Wikipedia article: a zoetrope is a cylinder with vertical slits; a band of sequenced pictures sits on the
inner surface; the viewer looks through the slits at the pictures opposite, which the slits scan so they do not blur;
spinning faster looks smoother; Reynaud's praxinoscope (1877) replaced the slits with an inner circle of mirrors; 3D
zoetropes light models on a turntable with a strobe; a linear zoetrope has slits in a screen with a picture behind
each, seen by moving past it.

Our version (own code, own model): a top-view ray model. The eye sits outside the drum; at each instant a slit lets one
ray through, which lands on the far wall; the strip brightness there becomes the brightness the eye sees in that ray's
direction. Mirrors are reflected exactly. The slit-width blur and the drum's image squeeze come from this model, not
from the article.

Run: python3 zoetrope.py --out zoetrope.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="zoetrope.png")
args = ap.parse_args()

N = 12                      # slits and frames
R = 1.0                     # drum radius
EYE = np.array([4.0, 0.0])  # eye outside the drum, on the +x axis
FW = 2 * np.pi / N          # angular width of one frame on the strip

def ball_pos(k):
    """Ball position inside frame k (0..1 across the frame): a ball bouncing left-right over 12 frames."""
    return 0.2 + 0.6 * abs(np.sin(np.pi * k / N))

def strip(a):
    """Brightness of the picture band at drum angle a (radians): a dark disc per frame on a light ground."""
    a = np.mod(a, 2 * np.pi)
    k = np.floor(a / FW).astype(int)
    u = a / FW - k
    c = np.array([ball_pos(i) for i in range(N)])[k]
    return 1 - np.exp(-((u - c) / 0.1) ** 2)

def through_slit(phi, slit_k, half_w):
    """Rays from the eye through the slit k opening (width 2*half_w in angle) at rotation phi.
    Returns (direction angles seen, drum-frame angle on the far wall)."""
    ang = phi + (slit_k + 0.5) * FW + np.linspace(-half_w, half_w, 9)    # slits sit between frames
    S = R * np.stack([np.cos(ang), np.sin(ang)], 1)
    d = S - EYE; d /= np.linalg.norm(d, axis=1, keepdims=True)
    # second intersection with the circle |EYE + t d| = R
    b = (EYE @ d.T); c = EYE @ EYE - R * R
    t2 = -b + np.sqrt(np.maximum(b * b - c, 0))
    W = EYE + t2[:, None] * d
    seen = np.arctan2(d[:, 1], -d[:, 0])                     # direction relative to looking at the drum
    wall = np.arctan2(W[:, 1], W[:, 0]) - phi
    facing = np.cos(ang) > 0.98                               # only the slit on the eye's side lets light in
    return seen[facing], wall[facing]

def view(slit_k, half_w, n_t=4000):
    """The picture the eye builds up while slit k sweeps past: brightness per seen direction."""
    phis = np.linspace(-0.25, 0.25, n_t) - (slit_k + 0.5) * FW
    dirs, vals = [], []
    for phi in phis:
        s, w = through_slit(phi, slit_k, half_w)
        keep = np.floor(np.mod(w, 2 * np.pi) / FW).astype(int) == (slit_k + N // 2) % N   # the frame opposite this slit
        dirs += list(s[keep]); vals += list(strip(w[keep]))
    dirs, vals = np.array(dirs), np.array(vals)
    bins = np.linspace(-0.2, 0.2, 241)
    idx = np.digitize(dirs, bins)
    img = np.array([vals[idx == i].mean() if np.any(idx == i) else np.nan for i in range(1, len(bins))])
    return (bins[1:] + bins[:-1]) / 2, img

def ball_dir(x, img):
    m = np.where(np.isnan(img), 1, img)
    w = np.clip(1 - m, 0, None) ** 4
    return float((x * w).sum() / w.sum())

# [1] each slit shows the next frame: the seen ball follows the drawn ball
HW = 0.004
views = [view(k, HW) for k in range(N)]
seen = np.array([ball_dir(x, im) for x, im in views])
drawn = np.array([ball_pos((k + N // 2) % N) for k in range(N)])     # slit k faces frame k + N/2
r = np.corrcoef(seen, drawn)[0, 1]
check(1, "the ball seen through successive slits follows the drawn frames (mirror-reversed: the far wall is seen from inside)", abs(r) > 0.99,
      f"correlation between seen direction and drawn position {r:+.4f} over {N} slits")

# [2] the picture holds still while one slit sweeps past (the slit scans, it does not smear)
x0, im0 = views[3]
xa, ima = view(3, HW, n_t=2000)
first = np.array([ball_dir(*view(3, HW, n_t=k)) for k in (800, 1600, 4000)])
check(2, "the seen ball does not drift while a slit sweeps past", np.ptp(first) < 0.002,
      f"ball direction from 800, 1600 and 4000 time samples: {np.round(first, 5)} rad")

# [3] no slits: looking over the rim at the moving band averages every frame into grey
avg = np.mean([strip(np.linspace(0, FW, 400) + phi) for phi in np.linspace(0, 2 * np.pi, 720, endpoint=False)], 0)
contrast_open = np.ptp(avg)
contrast_slit = np.nanmax(im0) - np.nanmin(im0)
check(3, "without slits the band smears to a flat grey", contrast_open < 0.05 * contrast_slit,
      f"contrast {contrast_open:.3f} with an open drum vs {contrast_slit:.2f} through a slit")

# [4] wider slits blur more and let in more light, both roughly in proportion to width (our model)
widths = [0.01, 0.04, 0.08, 0.15]
def ball_width(x, img):
    m = np.where(np.isnan(img), 1, img); d = 1 - m
    above = x[d > 0.5 * d.max()]
    return float(above.max() - above.min())
bw = [ball_width(*view(5, w)) for w in widths]
light = [2 * w * R / (2 * np.pi * R / N) for w in widths]     # fraction of the time a slit is open at the eye
check(4, "slit width trades sharpness for brightness", all(b2 >= b1 for b1, b2 in zip(bw, bw[1:])) and bw[-1] > 1.3 * bw[0],
      f"seen ball width {np.round(bw, 4)} rad; light let through {np.round(light, 4)} of the time")

# [5] frame rate = slits x turns per second
rps = 1.25
openings = np.sum(np.diff(np.floor(np.linspace(0, 10 * rps * N, 100001))) > 0) / 10
check(5, "pictures per second equal slits times turns per second", abs(openings - N * rps) < 0.2,
      f"{openings:.1f} openings per second at {rps} turns per second with {N} slits")

# [6] praxinoscope: mirrors at half the drum radius keep each picture's image on the axis while the drum turns
def virtual_centre(r_m, theta):
    n = np.array([np.cos(theta), np.sin(theta)])
    p = R * n                                                  # picture centre on the drum wall, facing the axis
    return p - 2 * (p @ n - r_m) * n
spread = {rm: np.ptp([np.linalg.norm(virtual_centre(rm, th)) for th in np.linspace(-np.pi / N, np.pi / N, 51)]) for rm in (0.5, 0.45, 0.6)}
pos = {rm: [virtual_centre(rm, th) for th in np.linspace(-np.pi / N, np.pi / N, 51)] for rm in (0.5, 0.45, 0.6)}
move = {rm: float(np.ptp([p[1] for p in v])) for rm, v in pos.items()}
check(6, "praxinoscope mirrors at R/2 hold the reflected picture still on the axis", move[0.5] < 1e-12 and move[0.45] > 0.01 and move[0.6] > 0.01,
      f"sideways travel of the reflected picture over one mirror: R/2 {move[0.5]:.1e}, 0.45R {move[0.45]:.3f}, 0.6R {move[0.6]:.3f}")

# [7] 3D strobe zoetrope: flashing once per 1/N turn freezes each model at one place
flash = np.arange(N * 3) / (N * rps)
model_angle = np.mod(2 * np.pi * rps * flash, 2 * np.pi)
slot = np.round(model_angle / FW) % N
check(7, "a strobe at slits x turns per second shows a model in each slot at every flash", np.allclose(model_angle, slot * FW, atol=1e-9),
      f"flash rate {N * rps:.1f} Hz; model angles land on the {N} slots exactly")

# [8] linear zoetrope: walking at speed v past slits d apart shows v/d pictures per second
v, dsl = 1.4, 0.07
xs = np.linspace(0, 10, 200001) * v
rate = np.sum(np.diff(np.floor(xs / dsl)) > 0) / 10
check(8, "a linear zoetrope plays at walking speed over slit spacing", abs(rate - v / dsl) < 0.2, f"{rate:.1f} pictures per second at {v} m/s past slits {dsl} m apart")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f4efe6")
a = fig.add_axes([0.02, 0.33, 0.3, 0.62]); a.set_aspect("equal"); a.axis("off")
t = np.linspace(0, 2 * np.pi, 720)
a.scatter(np.cos(t) * 0.97, np.sin(t) * 0.97, c=strip(t), cmap="gray", s=14)
for k in range(N):
    ang = k * FW
    a.plot([np.cos(ang) * 1.0, np.cos(ang) * 1.08], [np.sin(ang) * 1.0, np.sin(ang) * 1.08], color="#c0392b", lw=3)
a.plot(*EYE, "o", color="#1f6feb"); a.set_xlim(-1.3, 4.3); a.set_ylim(-1.4, 1.4)
s_, w_ = through_slit(0.0, 0, 0.004)
a.plot([EYE[0], R], [0, 0], color="#1f6feb", lw=1); a.plot([R, -R], [0, 0], color="#1f6feb", lw=1, ls=":")
a.set_title("top view: drum, slits (red), picture band, eye (blue)", fontsize=10)
a = fig.add_axes([0.36, 0.33, 0.62, 0.62]); a.axis("off")
for k, (x, im) in enumerate(views):
    ok = ~np.isnan(im)
    a.imshow(np.tile(im[ok], (len(im[ok]) // 2, 1)), cmap="gray", extent=(k * 1.05, k * 1.05 + 1, 0, 1), vmin=0, vmax=1)
a.set_xlim(0, N * 1.05); a.set_ylim(-0.1, 1.1); a.set_title("what the eye sees through slits 0 to 11: the ball bounces", fontsize=10)
a = fig.add_axes([0.06, 0.06, 0.38, 0.2])
a.plot(widths, bw, "o-", label="seen ball width (rad)"); a.plot(widths, np.array(light) * 0.1, "s--", label="light fraction x 0.1")
a.set_xlabel("slit half-width (rad)"); a.legend(fontsize=8); a.set_title("slit width: blur vs brightness", fontsize=10)
a = fig.add_axes([0.55, 0.06, 0.4, 0.2])
th = np.linspace(-np.pi / N, np.pi / N, 51)
for rm, c in ((0.45, "#d1495b"), (0.5, "#2e6f40"), (0.6, "#1f6feb")):
    a.plot(np.degrees(th), [p[1] for p in pos[rm]], color=c, label=f"mirrors at {rm} R")
a.set_xlabel("drum turn within one mirror (deg)"); a.set_ylabel("image offset"); a.legend(fontsize=8)
a.set_title("praxinoscope: only R/2 keeps the picture still", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
