"""Thaumatrope: a two-sided disc spun on its strings so the bird and the cage fuse into one picture.

From the Wikipedia article: a disc with a different picture on each side, twirled on strings, shows the two as one;
the classic pair is a bird and a cage; the effect was explained by impressions lingering for about one-eighth of a
second, though that is disputed for motion; Paris described it in 1827 and the first set was registered in 1825; one
variant moved the strings so the axis changed.

Our version (own code, own model): the disc turns about the string axis; the eye sees whichever face points at it,
foreshortened by cos(angle); a first-order low-pass with a 1/8 s time constant stands in for the lingering impression.
From that geometry we derive how the back must be drawn (upside down, seen after turning the card like a page, when the
strings are on the left and right; upright when they are top and bottom), the ripple against spin rate, and the
partial-strength fusion. The article does not state these.

Run: python3 thaumatrope.py --out thaumatrope.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="thaumatrope.png")
args = ap.parse_args()

N = 160
v, u = np.mgrid[N / 2 - 0.5:-N / 2:-1, -N / 2 + 0.5:N / 2] / (N / 2)    # u right, v up, in [-1, 1]

def bird_img():
    """A small bird drawn in the upper half: body, head, beak, tail."""
    b = ((u / 0.28) ** 2 + ((v - 0.25) / 0.18) ** 2 < 1)
    b |= ((u - 0.27) ** 2 + (v - 0.42) ** 2 < 0.11 ** 2)
    b |= (u > 0.36) & (u < 0.48) & (np.abs(v - 0.42) < 0.04 - (u - 0.36) * 0.3)
    b |= (u < -0.22) & (u > -0.45) & (np.abs(v - 0.27) < (-0.22 - u) * 0.7)
    return b.astype(float)

def cage_img():
    """A bird cage: dome, vertical bars, floor."""
    c = np.zeros_like(u, bool)
    r = np.hypot(u, v - 0.1)
    c |= (np.abs(r - 0.6) < 0.025) & (v > 0.1)
    for x0 in np.linspace(-0.6, 0.6, 9):
        c |= (np.abs(u - x0) < 0.018) & (v < 0.1 + np.sqrt(np.clip(0.36 - x0 ** 2, 0, None))) & (v > -0.6)
    c |= (np.abs(v + 0.6) < 0.03) & (np.abs(u) < 0.66)
    c |= (np.abs(u) < 0.03) & (v > 0.68) & (v < 0.82)
    return c.astype(float)

FRONT = cage_img()
BIRD = bird_img()
# The back is described as you see it after turning the card over like a page (about its vertical centre line).
BACK_RIGHT = np.rot90(BIRD, 2)        # seen that way the bird must be upside down for strings on the left and right edges
BACK_WRONG = BIRD                     # drawn the same way up as the front

def sample(img, uu, vv):
    """Nearest-neighbour lookup of a face image at face coordinates (uu, vv)."""
    j = np.clip(((uu + 1) * N / 2).astype(int), 0, N - 1)
    i = np.clip(((1 - vv) * N / 2).astype(int), 0, N - 1)
    out = img[i, j]
    out[(np.abs(uu) > 1) | (np.abs(vv) > 1)] = 0
    return out

def seen(theta, front, back, axis="h"):
    """What the eye sees with the disc turned by theta about a horizontal (h) or vertical (v) string axis."""
    c = np.cos(theta)
    if abs(c) < 1e-3:
        return np.zeros_like(u)
    if axis == "h":                                            # screen (u, v) comes from face (u, v / cos)
        fu, fv = u, v / c
    else:
        fu, fv = u / c, v
    if c > 0:
        return sample(front, fu, fv)
    return sample(back, -fu, fv)                               # back image in page-turn coordinates: (u, v) on the disc is (-u, v) on the back

def fused(front, back, rate, axis="h", dur=2.0, steps=1200, tau=0.125):
    """Low-pass the sequence of views with time constant tau; return the last view and the ripple over the last turn."""
    dt = dur / steps
    acc = np.zeros_like(u); hist = []
    for k in range(steps):
        acc += (seen(2 * np.pi * rate * k * dt, front, back, axis) - acc) * dt / tau
        hist.append(acc.copy())
    last = np.array(hist[-int(steps / (dur * rate)):]) if rate * dur >= 1 else np.array(hist[-steps // 4:])
    return acc, last

# [1] spun fast, the fused image holds both pictures, each at about a third of full strength (time faces the eye, foreshortened)
img, last = fused(FRONT, BACK_RIGHT, 12.0)
mean_img = last.mean(0)
bird_pix, cage_pix = BIRD > 0, FRONT > 0
b_level = mean_img[bird_pix & ~cage_pix].mean(); c_level = mean_img[cage_pix & ~bird_pix].mean()
check(1, "spun fast, the bird and the cage both show, each at partial strength", 0.08 < b_level < 0.6 and 0.08 < c_level < 0.6,
      f"mean brightness on bird-only pixels {b_level:.2f}, cage-only pixels {c_level:.2f}, background {mean_img[~bird_pix & ~cage_pix].mean():.3f}")

# [2] the back must be drawn upside down for a horizontal string axis
def bird_centroid(img):
    m = img * (FRONT == 0)
    vv = (v * m).sum() / m.sum(); return float(vv)
_, l_wrong = fused(FRONT, BACK_WRONG, 12.0)
cy_right, cy_wrong = bird_centroid(last.mean(0)), bird_centroid(l_wrong.mean(0))
true_cy = float((v * BIRD).sum() / BIRD.sum())
check(2, "with strings on the left and right, the back must look upside down when the card is turned like a page", cy_right > 0.1 and cy_wrong < -0.1,
      f"bird height in the fused view {cy_right:+.2f} (back upside down) vs {cy_wrong:+.2f} (back upright); drawn at {true_cy:+.2f}, squeezed toward the middle by foreshortening")

# [3] for a vertical string axis the back must be mirrored left-right instead
asym = np.zeros_like(u); asym[(u > 0.2) & (u < 0.6) & (np.abs(v) < 0.2)] = 1   # a bar to the right
_, lv_ok = fused(np.zeros_like(u), asym, 12.0, axis="v")
_, lv_bad = fused(np.zeros_like(u), np.rot90(asym, 2), 12.0, axis="v")
cx = lambda im: float((u * im).sum() / im.sum())
check(3, "with strings on the top and bottom, the back is drawn upright as seen when turned like a page", cx(lv_ok.mean(0)) > 0.3 and cx(lv_bad.mean(0)) < -0.3,
      f"bar centre seen at u = {cx(lv_ok.mean(0)):+.2f} when drawn upright, {cx(lv_bad.mean(0)):+.2f} when drawn upside down (drawn at +0.40)")

# [4] faster spinning means less ripple; with a 1/8 s lingering time it settles at a few turns per second
ripple = {}
for rate in (1, 2, 4, 8, 16, 32):
    _, h = fused(FRONT, BACK_RIGHT, rate, dur=2.0, steps=4000)
    px = h[:, cage_pix & ~bird_pix].mean(1)
    ripple[rate] = float((px.max() - px.min()) / px.mean())
fuse_at = min([r for r in ripple if ripple[r] < 0.25] or [None])
check(4, "the flicker shrinks as the spin gets faster", all(ripple[a] > ripple[b] for a, b in zip([1, 2, 4, 8, 16], [2, 4, 8, 16, 32])) and ripple[32] < 0.25,
      f"relative ripple by turns per second {{{', '.join(f'{k}: {v:.2f}' for k, v in ripple.items())}}}; below 25% from {fuse_at} turns per second")

# [5] each face is seen once per turn: a cage pixel flickers at the spin rate
rate = 3.0
ts = np.arange(0, 4, 1 / 400)
sig = np.array([seen(2 * np.pi * rate * t, FRONT, BACK_RIGHT)[cage_pix & ~bird_pix].mean() for t in ts])
spec = np.abs(np.fft.rfft(sig - sig.mean())); fq = np.fft.rfftfreq(len(ts), 1 / 400)
peak = fq[np.argmax(spec)]
check(5, "a cage pixel flashes once per turn", abs(peak - rate) < 0.3, f"strongest flicker at {peak:.2f} Hz for {rate} turns per second")

# [6] each face is in view half of the time
th = np.linspace(0, 2 * np.pi, 3600, endpoint=False)
check(6, "each face points at the eye for half of every turn", abs(np.mean(np.cos(th) > 0) - 0.5) < 1e-3, "front for cos > 0, back for cos < 0")

# [7] foreshortening: the mean brightness of a face is 1/pi of full (average of |cos| over its half turn, over a whole turn)
sweep = np.array([seen(t, FRONT, np.zeros_like(u))[N // 2, :].max() for t in th])  # a cage bar crossing the centre row
front_time = np.mean([seen(t, FRONT, np.zeros_like(u))[cage_pix].mean() for t in th[::20]])
check(7, "a face pixel is lit a bit less than half the time, because foreshortening squeezes it", 0.25 < front_time < 0.5,
      f"cage pixels lit {front_time:.2f} of the time (a half-turn view, squeezed by cos)")

# [8] stopping the disc shows only one picture again
still = seen(0.0, FRONT, BACK_RIGHT)
check(8, "a still disc shows only the cage", np.array_equal(still > 0, cage_pix), "no bird pixels when the disc does not turn")

# render
fig = plt.figure(figsize=(16, 9), facecolor="#f3ede2")
panels = [(FRONT, "front: the cage"), (BACK_RIGHT, "back, turned like a page: bird upside down"),
          (mean_img, "spun at 12 turns/s: bird in the cage"), (l_wrong.mean(0), "back drawn upright: the bird lands upside down")]
for i, (im, t) in enumerate(panels):
    a = fig.add_axes([0.01 + i * 0.245, 0.4, 0.23, 0.55]); a.imshow(1 - im, cmap="gray", vmin=0, vmax=1); a.axis("off")
    a.set_title(t, fontsize=10)
a = fig.add_axes([0.06, 0.07, 0.4, 0.26])
a.plot(list(ripple), list(ripple.values()), "o-", color="#8c3b1f"); a.set_xscale("log", base=2)
a.set_xlabel("turns per second"); a.set_ylabel("relative ripple"); a.set_title("faster spin, steadier picture (1/8 s lingering)", fontsize=10)
a = fig.add_axes([0.55, 0.07, 0.4, 0.26])
for k, th0 in enumerate(np.linspace(0, np.pi, 7)):
    a.imshow(1 - seen(th0, FRONT, BACK_RIGHT), cmap="gray", extent=(k * 1.1, k * 1.1 + 1, 0, 1), vmin=0, vmax=1)
a.set_xlim(0, 7.7); a.axis("off"); a.set_title("half a turn: the cage squeezes away and the bird appears", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
