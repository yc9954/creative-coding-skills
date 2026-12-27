"""Monotype: paint or wipe ink on a smooth plate, take one print, then a weaker ghost; trace monotypes; vs monoprints.

From the Wikipedia article on monotyping: drawing or painting on a smooth, non-absorbent surface; a monotype is a
unique print because most of the ink is removed in the first pressing; later reprintings (ghost prints) are weaker and
differ substantially; in the subtractive method the whole surface is inked and ink is removed with brushes or rags;
Castiglione made black-field monotypes by wiping ink away to get white and grey lines; in a trace monotype paper is
laid on an inked surface and drawn on from the back; a monoprint comes from a plate with permanent features that
persist from print to print, a monotype from a featureless plate; prints are taken with a press, brayer or baren, or by
rubbing with a spoon or fingers, which lets pressure be controlled selectively. Castiglione and Sallaert made
monotypes in the 1640s; Degas made more than 300.

Our model (own code, numpy + OpenCV): the plate holds an ink film; a print takes a share of the film that grows with
pressure (0.75 at full pressure, ours) and the paper darkens as 1 - exp(-3 x ink); what is left can be printed again.
Rags remove ink smoothly, brushes in streaks. Prints are mirror images of the plate.

Run: python3 monotype.py --out monotype.png      (numpy, OpenCV, matplotlib, a few seconds)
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
ap.add_argument("--out", default="monotype.png")
args = ap.parse_args()

H, W = 360, 480
rng = np.random.default_rng(5)
TAKE = 0.75
def roll_out(level=1.0, seed=0):
    r = np.random.default_rng(seed)
    streak = cv2.GaussianBlur(r.normal(0, 1, (H, 1)).astype(np.float32), (1, 0), 0, sigmaY=3)
    return np.clip(level * (1 + 0.06 * np.tile(streak, (1, W))), 0, None).astype(np.float32)
def print_plate(plate, pressure=1.0):
    take = TAKE * np.clip(pressure, 0, 1)
    moved = plate * take
    return (1 - np.exp(-3 * moved))[:, ::-1], plate - moved          # paper tone (mirrored), plate left behind
def stroke_mask(points, width):
    m = np.zeros((H, W), np.float32)
    cv2.polylines(m, [np.array(points, np.int32)], False, 1.0, int(width), cv2.LINE_AA)
    return m
def rag(plate, points, width=36, strength=0.85):
    m = cv2.GaussianBlur(stroke_mask(points, width), (0, 0), width / 3)
    return plate * (1 - strength * m / max(m.max(), 1e-6))
def brush(plate, points, width=22, strength=0.95, seed=1):
    """Bristles: streaks keyed on the distance from the stroke's centre line, so they follow the stroke."""
    centre = np.zeros((H, W), np.uint8)
    cv2.polylines(centre, [np.array(points, np.int32)], False, 255, 1, cv2.LINE_8)
    d = cv2.distanceTransform(255 - centre, cv2.DIST_L2, 3)
    r = np.random.default_rng(seed)
    hairs = r.random(int(width) * 4 + 4) > 0.45
    bristle = hairs[np.clip((d * 2).astype(int), 0, len(hairs) - 1)].astype(np.float32)
    m = (d <= width / 2).astype(np.float32)
    return plate * (1 - strength * m * bristle)
def view(x, s=1.0):
    return cv2.GaussianBlur(x.astype(np.float32), (0, 0), s)

# [1] most of the ink leaves in the first pressing; the ghost is weaker but the same picture
plate = roll_out()
plate = rag(plate, [(60, 300), (200, 180), (420, 220)], 40)
plate = brush(plate, [(50, 80), (430, 90)], 26)
first, rest = print_plate(plate)
ghost, rest2 = print_plate(rest)
third, _ = print_plate(rest2)
c = float(np.corrcoef(view(first, 2).ravel(), view(ghost, 2).ravel())[0, 1])
check(1, "the first pressing lifts most of the ink; the ghost print shows the same image much weaker, the third weaker still",
      rest.sum() < 0.5 * plate.sum() and third.mean() < ghost.mean() < 0.7 * first.mean() and c > 0.9,
      f"ink left after print 1: {rest.sum() / plate.sum():.2f}; mean tone 1st {first.mean():.3f}, ghost {ghost.mean():.3f}, 3rd {third.mean():.3f}; 1st-ghost correlation {c:.3f}")

# [2] dark field: wiping a fully inked plate leaves white and grey lines in black
field = roll_out()
wiped = rag(field, [(80, 180), (400, 180)], 30, strength=0.6)
wiped = brush(wiped, [(80, 260), (400, 260)], 18, strength=1.0)
pf, _ = print_plate(wiped)
pf = pf[:, ::-1]
bg = float(pf[60:100, 100:380].mean()); grey = float(pf[175:186, 150:330].mean()); white = float(pf[252:269, 150:330].mean(1).min())
check(2, "dark field: untouched plate prints near black, a light rag wipe prints grey, a firm brush wipe prints near white in streaks",
      bg > 0.85 and white < 0.15 and white < grey < bg, f"field {bg:.2f}, rag line {grey:.2f}, lightest brush streak {white:.2f}")

# [3] brush wipes carry bristle streaks along the stroke; rag wipes are smooth
def streakiness(img, rows, cols):
    patch = img[rows, cols]
    return float(patch.std(0).mean()), float(patch.std(1).mean())      # variation down columns vs along rows
sb = streakiness(pf, slice(250, 271), slice(150, 330)); sr = streakiness(pf, slice(170, 191), slice(150, 330))
check(3, "a brush wipe varies across the stroke (streaks) but little along it; a rag wipe is smoother across",
      sb[0] > 3 * sb[1] and sb[0] > sr[0], f"brush: across {sb[0]:.3f} vs along {sb[1]:.3f}; rag across {sr[0]:.3f}")

# [4] trace monotype: draw on the back of paper laid on an inked plate
light = roll_out(0.35, seed=3)
draw = np.zeros((H, W), np.float32)
t = np.linspace(0, 1, 400)
pts = np.c_[240 + 170 * np.sin(2 * np.pi * t) * np.cos(np.pi * t), 180 + 120 * np.sin(4 * np.pi * t) * 0.8].astype(np.int32)
cv2.polylines(draw, [pts], False, 1.0, 3, cv2.LINE_AA)
hand = view(np.zeros((H, W), np.float32) + (np.hypot(*np.meshgrid(np.arange(W) - 300, np.arange(H) - 260)) < 60), 25) * 0.25   # a resting hand
pressure = np.clip(draw + hand + 0.02, 0, 1)
trace, _ = print_plate(light, pressure)
trace = trace[:, ::-1]
on_line = float(trace[draw > 0.5].mean()); off_line = float(trace[(view(draw, 4) < 0.01) & (hand < 0.01)].mean()); smudge = float(trace[(hand > 0.15) & (draw < 0.01)].mean())
check(4, "trace monotype: the drawn line prints dark, the rest of the sheet stays light, and a resting hand leaves a faint smudge",
      on_line > 5 * off_line and off_line < smudge < on_line, f"line {on_line:.3f}, untouched paper {off_line:.3f}, under the hand {smudge:.3f}")

# [5] monoprint vs monotype: permanent plate features repeat across prints, painted parts do not
etched = np.zeros((H, W), np.float32)
for y in range(40, H - 40, 28):
    cv2.line(etched, (40, y), (W - 40, y + 20), 1.0, 2, cv2.LINE_AA)
prints = []
for k in range(4):
    painted = roll_out(0.0)
    rr = np.random.default_rng(100 + k)
    for _ in range(6):
        c0 = rr.integers(40, [W - 40, H - 40]); cv2.circle(painted, (int(c0[0]), int(c0[1])), int(rr.integers(20, 60)), float(rr.uniform(0.4, 1.0)), -1)
    plate_k = np.maximum(painted, etched * 1.2)
    prints.append(print_plate(plate_k)[0][:, ::-1])
lines = etched > 0.5; paint_only = view(etched, 3) < 0.01
rep_lines = np.mean([np.corrcoef(prints[0][lines], p[lines])[0, 1] for p in prints[1:]]) if lines.sum() else 0
rep_paint = np.mean([np.corrcoef(prints[0][paint_only], p[paint_only])[0, 1] for p in prints[1:]])
check(5, "monoprint: the etched lines print the same every time; the freshly painted parts differ from print to print",
      float(prints[0][lines].mean()) > 0.9 and all(float(p[lines].mean()) > 0.9 for p in prints) and rep_paint < 0.5,
      f"etched lines inked in every print (min {min(float(p[lines].mean()) for p in prints):.2f}); painted areas correlate {rep_paint:.2f} between prints")

# [6] spoon rubbing: selective pressure gives selective tone
uniform = roll_out(0.6, seed=8)
press = np.tile(np.linspace(0.2, 1.0, W, dtype=np.float32), (H, 1))
rubbed, _ = print_plate(uniform, press)
prof = rubbed[:, ::-1].mean(0)
check(6, "rubbing harder on one side of the sheet prints that side darker", np.all(np.diff(view(prof[None, :], 3)[0][10:-10]) > -1e-4) and prof[-20:].mean() > 2 * prof[:20].mean(),
      f"tone at light end {prof[:20].mean():.3f}, at hard end {prof[-20:].mean():.3f}")

# [7] prints are mirror images of the plate
asym8 = np.zeros((H, W), np.uint8); cv2.putText(asym8, "Degas", (40, 220), cv2.FONT_HERSHEY_SIMPLEX, 4.0, 255, 18); asym = asym8.astype(np.float32) / 255
pa, _ = print_plate(asym)
mir = float(np.corrcoef(view(pa).ravel(), view(asym[:, ::-1]).ravel())[0, 1]); unm = float(np.corrcoef(view(pa).ravel(), view(asym).ravel())[0, 1])
check(7, "the print is a mirror image of what was painted on the plate", mir > 0.95 and unm < 0.5, f"print vs mirrored plate {mir:.3f}, vs plate as painted {unm:.3f}")

# [8] heavier ink saturates: doubling a thick film barely darkens the print
tones = {lvl: float(print_plate(roll_out(lvl))[0].mean()) for lvl in (0.25, 0.5, 1.0, 2.0, 4.0)}
check(8, "paper darkening saturates: going from a thin to a medium film darkens a lot, doubling a thick film hardly at all",
      tones[0.5] - tones[0.25] > 10 * (tones[4.0] - tones[2.0]), ", ".join(f"film {k}: {v:.3f}" for k, v in tones.items()))

# ---------- render: a dark-field monotype landscape and its ghost ----------
art = roll_out(1.1, seed=11)
for k, y in enumerate(range(40, 170, 10)):
    art = rag(art, [(0, y + 6 * np.sin(k)), (W // 2, y + 4 * np.cos(k)), (W, y - 5)], 26, strength=0.22 + 0.05 * k)
art = rag(art, [(330, 80), (345, 84)], 50, strength=0.97)                     # moon
xs = np.linspace(0, W, 80)
art = rag(art, np.c_[xs, 205 + 30 * np.sin(xs / 70.0) + 12 * np.sin(xs / 23.0)], 14, strength=0.5)   # far ridge, lighter
for k in range(14):
    x0 = 20 + 33 * k + 6 * np.sin(3 * k)
    art = brush(art, [(x0, 345), (x0 + 12 * np.sin(k), 300 - 12 * (k % 3)), (x0 + 22 * np.cos(k), 262 - 10 * (k % 4))], 9, strength=0.9, seed=30 + k)  # grass
p1, left = print_plate(art); p2, _ = print_plate(left)
fig = plt.figure(figsize=(16, 9), facecolor="#efe9dc")
for i, (im, ttl) in enumerate([(p1, "dark-field monotype (one good print)"), (p2, "ghost print from what was left"), (trace, "trace monotype (drawn from the back)")]):
    ax = fig.add_axes([0.01 + (i % 2) * 0.33, 0.5 - (i // 2) * 0.47, 0.32, 0.44]); ax.imshow(1 - im, cmap="gray", vmin=0, vmax=1); ax.set_axis_off(); ax.set_title(ttl, fontsize=11)
ax = fig.add_axes([0.34, 0.03, 0.32, 0.44]); ax.imshow(1 - prints[0], cmap="gray", vmin=0, vmax=1); ax.set_axis_off(); ax.set_title("monoprint: etched lines + fresh paint", fontsize=11)
ax = fig.add_axes([0.71, 0.55, 0.26, 0.35]); ax.bar(["1st", "ghost", "3rd"], [first.mean(), ghost.mean(), third.mean()], color=["#333", "#777", "#aaa"])
ax.set_ylabel("mean tone"); ax.set_title("prints from one inking", fontsize=10)
ax = fig.add_axes([0.71, 0.1, 0.26, 0.32]); ax.plot(list(tones), list(tones.values()), "o-"); ax.set_xscale("log"); ax.set_xlabel("ink film"); ax.set_ylabel("print tone"); ax.set_title("saturation", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

from PIL import Image
sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
