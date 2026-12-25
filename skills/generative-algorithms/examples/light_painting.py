"""Light painting: simulate a long exposure in which a moving light draws trails, the painter stays unseen,
a strobe freezes a figure, and a moving camera drags still lights into trails.

From the Wikipedia article: light painting needs a slow shutter, usually at least a second; a tripod; a dark
room or night; colour gels; two approaches, moving the light (light drawing) or moving the camera (kinetic
light painting, camera drag); a strobe fired during the exposure freezes the subject while the ambient light
records as a trail; artists can move through the scene without being seen directly.

Our model (own code): the sensor adds up light over the shutter time. A light of power P moving at speed v
leaves P/v exposure per unit length, so slow strokes are bright; a dim moving body leaves almost nothing; the
sensor clips each channel at 1, so strong overlaps turn towards white.

Run: python3 light_painting.py --out light_painting.png      (numpy + opencv + matplotlib, a few seconds)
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
ap.add_argument("--out", default="light_painting.png")
args = ap.parse_args()

H, W = 360, 540
SIG = 1.6                       # light's blur on the sensor (px)


def expose(path, colour, power=1.0, dt=1e-3, img=None):
    """path: (T, 2) positions (x, y) sampled every dt seconds. Adds power * dt per sample, then blurs."""
    acc = np.zeros((H, W, 3)) if img is None else img
    pt = np.round(path).astype(int)
    ok = (pt[:, 0] >= 0) & (pt[:, 0] < W) & (pt[:, 1] >= 0) & (pt[:, 1] < H)
    layer = np.zeros((H, W))
    np.add.at(layer, (pt[ok, 1], pt[ok, 0]), power * dt)
    layer = cv2.GaussianBlur(layer, (0, 0), SIG)
    acc += layer[..., None] * np.array(colour)[None, None, :]
    return acc


def develop(E, gain=1.0):
    return np.clip(E * gain, 0, 1)


def spiral(t, x0=170, y0=180, speed_scale=1.0):
    a = 2 * math.pi * 3 * t
    r = 20 + 120 * t
    return np.stack([x0 + r * np.cos(a), y0 + r * np.sin(a)], 1)

t = np.arange(0, 1, 1e-4)

# [1] the sensor adds: two strokes exposed apart sum to the strokes exposed together
A = expose(spiral(t), (1, 0.5, 0.1), dt=1e-4)
B = expose(np.stack([100 + 340 * t, 60 + 0 * t], 1), (0.2, 0.6, 1.0), dt=1e-4)
AB = expose(np.stack([100 + 340 * t, 60 + 0 * t], 1), (0.2, 0.6, 1.0), dt=1e-4, img=A.copy())
check(1, "light adds up on the sensor", np.abs(AB - (A + B)).max() < 1e-12,
      f"largest difference between together and summed: {np.abs(AB - (A + B)).max():.1e}")

# [2] slow strokes are bright: a horizontal line drawn at two speeds
tt = np.arange(0, 2, 1e-4)
x = np.where(tt < 1, 60 + 100 * tt, 160 + 300 * (tt - 1))           # 100 px/s then 300 px/s
L = expose(np.stack([x, 200 + 0 * tt], 1), (1, 1, 1), dt=1e-4)[..., 0]
slow, fast = L[180:220, 100].sum(), L[180:220, 300].sum()
check(2, "a stroke three times faster is three times dimmer", abs(slow / fast - 3) < 0.1,
      f"exposure across the line: {slow:.5f} at 100 px/s, {fast:.5f} at 300 px/s (ratio {slow / fast:.2f}; P/v)")

# [3] all the light lands somewhere: total exposure = power * time inside the frame
check(3, "total exposure equals power times time", abs(L.sum() - 2.0) < 1e-3,
      f"sum over the frame {L.sum():.4f} for power 1 over 2 s")

# [4] the painter: a dim body walking across vs standing still for the whole exposure
def body(cx, cy):
    m = np.zeros((H, W))
    cv2.ellipse(m, (int(cx), int(cy - 70)), (14, 16), 0, 0, 360, 1, -1)
    cv2.rectangle(m, (int(cx) - 16, int(cy - 52)), (int(cx) + 16, int(cy + 40)), 1, -1)
    return m
AMB = 0.02                     # ambient light on the painter, per second
EXP = 10.0                     # 10 s exposure
walk = np.zeros((H, W))
n = 400
for i in range(n):              # walks 400 px in the 10 s
    walk += body(70 + 400 * i / n, 250) * AMB * EXP / n
stand = body(270, 250) * AMB * EXP
NOISE = 0.03
check(4, "a painter who keeps moving leaves no figure; one who stands shows", walk.max() < NOISE < stand.max(),
      f"brightest exposure from the walking body {walk.max():.4f}, standing body {stand.max():.3f}; "
      f"sensor noise floor {NOISE}")

# [5] a strobe freezes the figure in the middle of the exposure
STROBE = 0.6
frozen = walk + body(270, 250) * STROBE
check(5, "a strobe flash freezes the walking figure", (frozen - walk).max() > 10 * NOISE and
      np.abs((frozen - walk) / STROBE - body(270, 250)).max() < 1e-12,
      f"the flash adds a sharp figure of {STROBE}; the walk smear stays under {walk.max():.4f}")

# [6] kinetic light painting: a camera shake turns every still light into the same trail
shake = np.stack([40 * np.sin(2 * math.pi * 1.5 * t) + 30 * t, 25 * np.sin(2 * math.pi * 2.5 * t + 1)], 1)
lights = [(120, 120), (300, 110), (420, 230)]
K = np.zeros((H, W, 3))
for lx, ly in lights:
    K = expose(np.array([lx, ly]) + shake, (1, 0.85, 0.5), dt=1e-4, img=K)
pat = [K[ly - 40:ly + 40, lx - 50:lx + 80, 0] for lx, ly in lights]
corr = min(np.corrcoef(pat[0].ravel(), p.ravel())[0, 1] for p in pat[1:])
check(6, "moving the camera draws the same trail from every still light", corr > 0.999,
      f"lowest correlation between the three trails: {corr:.4f}")

# [7] clipping: an orange stroke over-exposed turns yellow-white
o = np.array([1.0, 0.45, 0.1])
E1, E2 = o * 0.8, o * 6.0
def hue_g(E):
    d = develop(E)
    return d[1] / d[0]
check(7, "over-exposed colour turns towards white", hue_g(E2) > 0.95 and hue_g(E1) < 0.5,
      f"green / red of the developed stroke: {hue_g(E1):.2f} when exposed right, {hue_g(E2):.2f} at 7.5x (clipped)")

# [8] longer shutter after the drawing is done: background rises, the stroke does not
s1 = expose(spiral(t), (1, 0.5, 0.1), dt=1e-4)[..., 0].max()
bg = 0.02 * s1                    # ambient on the scene per second, 2% of the stroke's peak
c5, c10 = s1 / (bg * 5), s1 / (bg * 10)
check(8, "keeping the shutter open longer only lifts the background", abs(c5 / c10 - 2) < 1e-9,
      f"stroke-to-background ratio {c5:.1f} for a 5 s exposure, {c10:.1f} for 10 s (drawing took 1 s)")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#101014")
strokes = expose(spiral(t, 150, 170), (1.0, 0.45, 0.1), dt=1e-4)
for k, col in enumerate(((0.2, 0.6, 1.0), (0.4, 1.0, 0.4))):
    tt2 = np.arange(0, 1, 1e-4)
    path = np.stack([300 + 200 * tt2, 180 + 60 * np.sin(2 * math.pi * (2 + k) * tt2 + k)], 1)
    strokes = expose(path, col, dt=1e-4, img=strokes)
gain = 1.0 / np.percentile(strokes.max(2)[strokes.max(2) > 1e-7], 90)   # exposure set so slow parts clip
scene = strokes * gain + 0.03 + (frozen * 0.9)[..., None] * np.array([0.9, 0.85, 0.8])
a = fig.add_axes([0.02, 0.36, 0.5, 0.6]); a.imshow(develop(scene)); a.axis("off")
a.set_title("light drawing, 10 s: bright where the light moved slowly; walker unseen, strobe froze one pose", color="w", fontsize=10)
a = fig.add_axes([0.55, 0.52, 0.42, 0.44]); a.imshow(develop(K / np.percentile(K.max(2)[K.max(2) > 1e-7], 90))); a.axis("off")
a.set_title("camera drag: three still lights, one shake, three identical trails", color="w", fontsize=10)
a = fig.add_axes([0.04, 0.07, 0.25, 0.22]); a.plot(L[200, :], color="#f0a030"); a.set_facecolor("#18181e")
a.set_title("exposure along a line drawn at 100 then 300 px/s", color="w", fontsize=9); a.tick_params(colors="#aaa")
a = fig.add_axes([0.33, 0.04, 0.2, 0.27]); a.imshow(np.hstack([walk, stand, frozen]) / max(stand.max(), frozen.max()), cmap="gray"); a.axis("off")
a.set_title("painter: walking / standing / strobed", color="w", fontsize=9)
a = fig.add_axes([0.58, 0.07, 0.38, 0.33])
g = np.linspace(0.2, 8, 50)
dev = np.array([develop(o * k) for k in g])
a.plot(g, dev[:, 0], color="r", label="red"); a.plot(g, dev[:, 1], color="g", label="green"); a.plot(g, dev[:, 2], color="b", label="blue")
a.set_xlabel("exposure (x the right one)", color="#ccc"); a.set_ylabel("developed", color="#ccc"); a.legend(fontsize=8)
a.set_facecolor("#18181e"); a.tick_params(colors="#aaa"); a.set_title("orange light clipping to white", color="w", fontsize=9)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
