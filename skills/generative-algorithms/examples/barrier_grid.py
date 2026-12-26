"""Barrier-grid animation (scanimation) and the parallax barrier: interleaved strips seen through a striped mask.

From the Wikipedia article on barrier-grid animation and stereography: several images are cut into strips and
interleaved; moving a grid of barriers relative to the interleaved image shows each image in turn (Spiegel's
"magic moving pictures" patent of 1906, the Ombro-Cinema toy of 1921, Rufus Butler Seder's Scanimation books from
2007, Sarcone's kinegrams); a barrier grid set at the right distance in front of an image lets each eye see only
its own strips (Ives' parallax stereogram, 1901-1903).

Our model (own code): picture column x belongs to frame floor(x / s) mod N; the mask has transparent slits of width
w every N*s pixels at offset o. We measure what shows through, what goes wrong with a half-strip offset, a wide
slit and a 1% pitch error, and ray-trace a two-view parallax barrier to find where each eye's rays land.

Run: python3 barrier_grid.py --out barrier_grid.png      (numpy + matplotlib, a few seconds)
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
ap.add_argument("--out", default="barrier_grid.png")
args = ap.parse_args()

N, S, W, H = 6, 4, 576, 240                                    # frames, strip width (px), picture size
def frames():
    """A spinning six-armed pinwheel next to a bouncing ball, N frames."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    out = []
    for k in range(N):
        a = 2 * np.pi * k / N / 6
        cx, cy = 150, 120
        ang = np.arctan2(yy - cy, xx - cx) - a; rr = np.hypot(xx - cx, yy - cy)
        wheel = (rr < 100) & (np.cos(6 * ang) > 0.3) & (rr > 15)
        by = 200 - 150 * abs(np.sin(np.pi * k / N))
        ball = np.hypot(xx - 420, yy - by) < 32
        out.append((wheel | ball).astype(float))
    return np.array(out)
F = frames()
X = np.arange(W)
owner = (X // S) % N
inter = F[owner, :, X].T                                       # interlaced picture: column x from frame owner[x]

def mask(offset, slit=S, pitch=N * S):
    return (((X - offset) % pitch) < slit).astype(float)

# [1] interlace bookkeeping
check(1, "every frame owns exactly 1/N of the columns, in runs of s", all(np.sum(owner == k) == W // N for k in range(N)) and np.all(np.diff(np.flatnonzero(np.diff(owner))) == S),
      f"{N} frames x {W // N} columns each, strips of {S} px")

# [2] offset k*s shows frame k and nothing else
errs = []
for k in range(N):
    m = mask(k * S).astype(bool)
    errs.append(np.abs(inter[:, m] - F[k][:, m]).max())
check(2, "with the mask moved k strips, every visible pixel belongs to frame k", max(errs) == 0, f"largest error over {N} positions {max(errs):.0f}")

# [3] the price: only 1/N of the light comes through
check(3, "the mask lets through 1/N of the picture", abs(mask(0).mean() - 1 / N) < 1e-12, f"open fraction {mask(0).mean():.4f} = 1/{N}")

# [4, 5] what goes wrong: a half-strip offset and a slit wider than a strip
def mix(offset, slit):
    m = mask(offset, slit).astype(bool)
    return np.bincount(owner[m], minlength=N) / m.sum()
half = mix(S // 2, S); wide = mix(0, S * 3 // 2)
check(4, "a half-strip offset shows two frames half and half", np.allclose(sorted(half)[-2:], [0.5, 0.5]), f"frame shares {np.round(half, 3)}")
check(5, "a slit 1.5 strips wide lets a third of the view come from the next frame", np.isclose(wide.max(), 2 / 3) and np.isclose(sorted(wide)[-2], 1 / 3), f"frame shares {np.round(wide, 3)}")

# [6] sliding the mask one strip at a time plays the frames in order, sliding back plays them backwards
def seen(offset):
    m = mask(offset).astype(bool)
    return int(np.bincount(owner[m], minlength=N).argmax())
fwd = [seen(o) for o in range(0, 2 * N * S, S)]
back = [seen(o) for o in range(2 * N * S, 0, -S)]
check(6, "sliding one strip at a time plays 0..N-1 and loops; sliding back reverses", fwd == list(range(N)) * 2 and back == [((2 * N - i) % N) for i in range(2 * N)],
      f"forward {fwd}; back {back}")

# [7] a 1% pitch error makes moire bands: the frame on show drifts across the picture
eps = 0.01
big = np.arange(20000)
own_big = (big // S) % N
pitch = N * S * (1 + eps)
slit_start = np.arange(0, big[-1], pitch)
show = np.array([own_big[int(round(x0)) + S // 2] for x0 in slit_start[:-1]])
changes = np.flatnonzero(np.diff(show) != 0)
period_meas = np.diff(slit_start[changes]).mean() * N
period_pred = N * S / eps
check(7, "a 1% pitch error turns the picture into bands that cycle through all frames every N*s/eps px", abs(period_meas / period_pred - 1) < 0.05,
      f"one full cycle every {period_meas:.0f} px vs {period_pred:.0f} predicted")

# [8] parallax barrier for two views: gap g = p*D/e, slit pitch 2p*D/(D+g)
p, e, D = 0.3, 65.0, 500.0                                     # strip pitch (mm), eye spacing, viewing distance
g = p * D / e
b = 2 * p * D / (D + g)
def landing(eye_x, dist, n=4000, half_width=200):
    """Rays from the eye through each slit centre to the image plane; return which view's strip they hit."""
    slits = (np.arange(-n // 2, n // 2) + 0.5) * b
    ok = np.abs(slits) < half_width                             # a 400 mm wide screen
    x_img = eye_x + (slits[ok] - eye_x) * (dist + g) / dist
    return (np.floor(x_img / p) % 2).astype(int)              # 0 = left-eye strip, 1 = right-eye strip
good = (landing(-e / 2, D) == 1).mean(), (landing(e / 2, D) == 0).mean()
far = (landing(-e / 2, 1.3 * D) == 1).mean()
side = (landing(-e / 2 + e, D) == 1).mean()
check(8, "at the design spot each eye sees only its own strips; 30% farther back the screen edges cross over; a head moved one eye-width sideways sees the views swapped", min(good) == 1.0 and 0.3 < far < 0.95 and side == 0.0,
      f"gap {g:.2f} mm, slit pitch {b:.4f} mm (2p = {2 * p}); left eye on its strips: {good[0]:.0%} at {D:.0f} mm, {far:.0%} at {1.3 * D:.0f} mm, {side:.0%} moved {e:.0f} mm sideways")

# ---------- render ----------
fig = plt.figure(figsize=(16, 9), facecolor="#f1ece2")
ax = fig.add_axes([0.02, 0.62, 0.3, 0.33]); ax.imshow(inter, cmap="gray_r", aspect="auto"); ax.set_axis_off(); ax.set_title(f"interlaced picture ({N} frames, {S} px strips)", fontsize=10)
ax = fig.add_axes([0.34, 0.62, 0.3, 0.33]); ax.imshow(np.tile(1 - mask(0), (H, 1)), cmap="gray_r", aspect="auto", vmin=0, vmax=1); ax.set_axis_off(); ax.set_title("the mask: one slit per 6 strips", fontsize=10)
for k in range(N):
    m = mask(k * S)
    view = np.where(m[None, :] > 0, 1 - inter, 0.18)
    ax = fig.add_axes([0.02 + (k % 3) * 0.105, 0.33 - (k // 3) * 0.27, 0.1, 0.25])
    ax.imshow(view, cmap="gray", aspect="auto", vmin=0, vmax=1); ax.set_axis_off(); ax.set_title(f"mask moved {k} strips", fontsize=8)
ax = fig.add_axes([0.34, 0.06, 0.3, 0.5])
mk = (np.arange(W) % (N * S * 1.03)) < S
ax.imshow(np.where(mk[None, :], 1 - inter, 0.18), cmap="gray", aspect="auto"); ax.set_axis_off()
ax.set_title("mask with a 3% pitch error: moire bands", fontsize=10)
ax = fig.add_axes([0.68, 0.08, 0.3, 0.84])
for j, y0 in enumerate(np.arange(-14, 14) * p):
    ax.plot([0, 0], [y0, y0 + p], color="#c43b2f" if (j % 2) else "#2f5fa8", lw=6, solid_capstyle="butt")
for j in range(-7, 8):
    sc = (j + 0.5) * b
    ax.plot([g, g], [sc + b / 4, sc + 3 * b / 4], color="k", lw=3, solid_capstyle="butt")   # bar between two slits
for ex, col in ((-e / 2, "#c43b2f"), (e / 2, "#2f5fa8")):
    for j in range(-3, 4):
        sc = (j + 0.5) * b
        xi = ex + (sc - ex) * (D + g) / D
        ax.plot([g, 0], [sc, xi], color=col, lw=0.8)
ax.set_xlim(-0.3, g + 0.6); ax.set_ylim(-2.4, 2.4); ax.set_xlabel("distance from the picture (mm)"); ax.set_ylabel("position (mm)")
ax.set_title("parallax barrier: rays from the left eye (red) land on red strips,\nfrom the right eye (blue) on blue strips", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
