"""Pinscreen (Alexeieff-Parker): a white board full of pins lit from the side; each pin pushed out casts a
shadow, so pins set to the right heights paint a grey picture, and animation is made frame by frame.

From the Wikipedia article: light from the side makes each pin cast a shadow; the screen gets darker the
farther the pins are pushed out and lighter the more they are pushed in, back to all white; one pin's shadow
is barely visible, only groups of pins give the chiaroscuro; frames are made one at a time, each a small change
of the last; the original screens had over a million pins, the NFB one 240,000.

Our model (own code): pins on a square grid of pitch c with shaft width d, light from the left at elevation e,
so a pin of height h throws a shadow d wide and s = h / tan(e) long to the right, across its own cell. Over a patch of equal pins
the dark share is (d/c) * min(1, s/c), which we invert to set heights from a target picture.

Run: python3 pinscreen.py --out pinscreen.png      (numpy + matplotlib, a few seconds)
"""
import argparse, math, sys, time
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
ap.add_argument("--out", default="pinscreen.png")
args = ap.parse_args()

C = 10           # pin pitch in render pixels
D = 9            # shadow width (pin shaft) in pixels
ELEV = math.radians(30)


def render(h, elev=ELEV):
    """h: (rows, cols) pin heights in pixels. Returns the lit board, 1 = white."""
    rows, cols = h.shape
    img = np.ones((rows * C, cols * C + 4 * C))
    s = np.round(h / math.tan(elev)).astype(int)
    smax = int(s.max()) if s.size else 0
    ys = np.arange(rows)[:, None] * C + (C - D) // 2
    xs = np.arange(cols)[None, :] * C           # the pin stands at the left edge of its cell
    for k in range(smax):
        on = s > k
        r, cidx = np.nonzero(on)
        for dy in range(D):
            img[ys[r, 0] + dy, xs[0, cidx] + k] = 0.0
    return img[:, :cols * C]


def cell_means(img):
    rows, cols = img.shape[0] // C, img.shape[1] // C
    return img[:rows * C, :cols * C].reshape(rows, C, cols, C).mean((1, 3))


def heights_for(grey, elev=ELEV):
    """Invert dark share (d/c) * min(1, s/c) = 1 - grey, keeping s <= c."""
    dark = np.clip(1 - grey, 0, D / C)
    s = dark / (D / C) * C
    return s * math.tan(elev)

# [1] one pin is hardly visible, a group is
one = np.zeros((9, 9)); one[4, 4] = 1.0 * C * math.tan(ELEV)
g1 = cell_means(render(one))
grp = np.zeros((9, 9)); grp[2:7, 2:7] = 1.0 * C * math.tan(ELEV)
g2 = cell_means(render(grp))
d1, d2 = 1 - g1[3:6, 3:6].mean(), 1 - g2[3:6, 3:6].mean()
check(1, "one pin's shadow is faint over its neighbourhood; a group reads as a dark patch", d1 < 0.15 and d2 > 0.8,
      f"mean darkness over a 3x3-pin patch: {d1:.3f} with one pin out, {d2:.3f} with all out")

# [2] uniform patches follow (d/c) * min(1, s/c)
errs = []
for sc in (0.2, 0.5, 0.8, 1.0, 2.0):       # whole-pixel shadow lengths
    h = np.full((12, 12), sc * C * math.tan(ELEV))
    m = cell_means(render(h))[3:9, 3:9].mean()
    pred = (D / C) * min(1.0, sc)
    errs.append(abs((1 - m) - pred))
check(2, "a patch of equal pins is as dark as (d/c) * min(1, s/c)", max(errs) < 0.01,
      f"largest error over s = 0.2c .. 2c: {max(errs):.4f} (shadows are whole pixels, so greys step by d/c^2 = {D / C ** 2:.2f})")

# [3] pins in: white; [4] darker the farther out
check(3, "all pins pushed in leaves a white screen", cell_means(render(np.zeros((10, 10)))).min() == 1.0,
      "lowest cell brightness with every pin flush: 1.0")
lev = [cell_means(render(np.full((10, 10), k * 0.1 * C * math.tan(ELEV))))[3:7, 3:7].mean() for k in range(11)]
check(4, "pushing pins out only darkens", all(b <= a for a, b in zip(lev, lev[1:])) and lev[-1] < lev[0],
      f"brightness from flush to s = c: {lev[0]:.2f} .. {lev[-1]:.3f}, never rising")

# [5] a target picture comes back
rows, cols = 72, 96
yy, xx = np.mgrid[0:rows, 0:cols]
r = np.hypot(xx - 48, yy - 34) / 26
target = np.where(r < 1, 0.25 + 0.7 * np.clip(1 - np.hypot(xx - 40, yy - 26) / 30, 0, 1), 0.92)   # a lit ball
target[60:, :] = 0.55 + 0.35 * (xx[60:, :] / cols)                                                # a floor ramp
target = np.clip(target, 1 - D / C, 1)
H = heights_for(target)
out = cell_means(render(H))
err = np.abs(out - target)[:, :-1]
check(5, "pins set from a picture paint it back", err.mean() < 0.02 and np.percentile(err, 99) < 0.06,
      f"mean error per pin {err.mean():.4f}, 99th percentile {np.percentile(err, 99):.4f} (darkest grey the "
      f"screen can make: {1 - D / C:.3f})")

# [6] lower light needs shorter pins
h30 = heights_for(np.array([0.6]), math.radians(30))[0]
h15 = heights_for(np.array([0.6]), math.radians(15))[0]
check(6, "with the light lower, shorter pins give the same grey", abs(h15 / h30 - math.tan(math.radians(15)) / math.tan(math.radians(30))) < 1e-12,
      f"pin height for grey 0.6: {h30:.2f} px at 30 degrees, {h15:.2f} px at 15 degrees "
      f"(ratio {h15 / h30:.3f} = tan 15 / tan 30)")

# [7] frame by frame: moving the ball 2 pins changes only pins near it
def frame(cx):
    t = np.full((rows, cols), 0.92)
    rr = np.hypot(xx - cx, yy - 34) / 18
    t[rr < 1] = 0.3
    return heights_for(np.clip(t, 1 - D / C, 1))
f0, f1 = frame(40), frame(42)
changed = np.abs(f1 - f0) > 1e-9
cy_, cx_ = np.nonzero(changed)
check(7, "the next frame changes only the pins where the figure moved", changed.mean() < 0.03 and np.abs(cx_ - 41).max() <= 20,
      f"{changed.sum()} of {changed.size} pins changed ({changed.mean():.1%}), all within {np.abs(cx_ - 41).max()} pins of the figure")

# [8] shadows smear edges away from the light: s <= c keeps it inside one pin, tall pins blur 3 pins
edge = np.full((10, 20), 0.0); edge[:, :10] = 1.0
def bleed(sc):
    im = render(edge * sc * C * math.tan(ELEV))
    m = cell_means(im)[5]
    return int(np.sum(m[10:] < 0.98))
b1, b3 = bleed(1.0), bleed(3.0)
check(8, "tall pins smear an edge away from the light", b1 == 0 and b3 == 2,
      f"pins past a black-to-white edge that pick up shadow: {b1} with s = c, {b3} with s = 3c")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#efece6")
a = fig.add_axes([0.02, 0.08, 0.46, 0.86]); a.imshow(out, cmap="gray", vmin=0, vmax=1, interpolation="bicubic"); a.axis("off")
a.set_title(f"{rows} x {cols} pins lit from the left at 30 degrees, seen from afar (light averaged per pin)", fontsize=11)
a = fig.add_axes([0.5, 0.55, 0.22, 0.38]); a.imshow(target, cmap="gray", vmin=0, vmax=1); a.axis("off"); a.set_title("target greys", fontsize=10)
a = fig.add_axes([0.75, 0.55, 0.22, 0.38]); a.imshow(H, cmap="viridis"); a.axis("off"); a.set_title("pin heights (px)", fontsize=10)
a = fig.add_axes([0.5, 0.08, 0.22, 0.38]); a.imshow(render(H)[250:360, 350:500], cmap="gray", vmin=0, vmax=1, interpolation="nearest")
a.axis("off"); a.set_title("close-up: each grey is a shadow length", fontsize=10)
a = fig.add_axes([0.78, 0.12, 0.19, 0.3])
a.plot(np.linspace(0, 1, 11), lev, "o-", color="#444"); a.set_xlabel("shadow length / pitch"); a.set_ylabel("brightness")
a.set_facecolor("#efece6"); a.set_title("pushing pins out", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
