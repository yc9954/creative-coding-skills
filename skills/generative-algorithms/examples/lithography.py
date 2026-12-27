"""Lithography: grease on a grained stone, water where there is no grease, ink only on grease; direct, offset and colour.

From the Wikipedia article on lithography: based on the immiscibility of oil and water; the image is drawn with a
greasy substance such as oil, fat or wax (a wax crayon); the stone is treated with weak acid and gum arabic so bare
areas attract water; the stone is kept wet, water stays only on the etched areas, and oil-based ink rolled on sticks
only to the drawing; printing straight onto paper gives a mirror image; Alois Senefelder invented it in Bavaria in
1796; Godefroy Engelmann's chromolithography (1837) used a separate stone for each colour, and keeping the colours
aligned was the main difficulty; offset lithography goes through a rubber blanket, so the print is not reversed;
modern plates have a brushed or roughened texture.

Our model (own code, numpy + OpenCV): the stone has a random grain height map. A crayon pressed with pressure p
leaves grease on every grain peak higher than 1 - p, so tone comes from how much of the grain the crayon reaches.
Etching makes the bare stone hold water; ink goes where there is grease and no water. Each transfer to another
surface mirrors the image.

Run: python3 lithography.py --out lithography.png      (numpy, OpenCV, Pillow, matplotlib, a few seconds)
"""
import argparse, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="lithography.png")
args = ap.parse_args()

H, W = 360, 480
rng = np.random.default_rng(2)
def grain(sigma=1.2, seed=2):
    g = cv2.GaussianBlur(np.random.default_rng(seed).random((H, W)).astype(np.float32), (0, 0), sigma)
    g = (g - g.min()) / (g.max() - g.min())
    r = np.argsort(np.argsort(g.ravel())).reshape(H, W)          # rank-normalise: heights uniform on [0, 1)
    return (r / r.size).astype(np.float32)
STONE = grain()
def crayon(pressure, stone=STONE):
    return stone > 1 - pressure                                  # grease on the grain peaks the crayon reaches
def etch(grease):
    return ~grease                                               # gum arabic and acid: bare stone takes water
def ink(grease, wet=True):
    water = etch(grease) if wet else np.zeros_like(grease)
    return grease & ~water if wet else np.ones_like(grease)     # dry stone: the roller inks everything
def transfer(img):
    return img[:, ::-1]                                          # pressing face to face mirrors left-right
def view(x, s=2.0):
    return cv2.GaussianBlur(x.astype(np.float32), (0, 0), s)

# [1] a crayon wedge: pressure rising left to right prints a smooth ramp once seen at a distance
gr = crayon(0.5)
ik = ink(gr)
ramp = np.tile(np.linspace(0, 1, W, dtype=np.float32), (H, 1))
profile = ink(crayon(ramp)).mean(0)                       # tone of each column, averaged down the wedge
ramp_err = float(np.abs(profile - ramp[0]).mean())
check(1, "a pressure wedge drawn on the grained stone prints a smooth tonal ramp that follows the pressure", ramp_err < 0.03,
      f"mean difference between column tone and pressure {ramp_err:.4f} over {W} columns")

# [2] crayon tone follows the grain: coverage equals the share of grain peaks above 1 - p
ps = np.linspace(0, 1, 21)
tones = np.array([crayon(p).mean() for p in ps])
cdf = np.array([(STONE > 1 - p).mean() for p in ps])
check(2, "pressing harder reaches more grain: tone rises with pressure and equals the grain's height distribution",
      np.all(np.diff(tones) >= 0) and np.allclose(tones, cdf) and abs(tones[10] - 0.5) < 0.01, f"tone at p = 0.25/0.5/0.75: {tones[5]:.3f}/{tones[10]:.3f}/{tones[15]:.3f}")

# [3] the water matters: rolled dry, the ink covers everything
dry = ink(gr, wet=False)
check(3, "oil and water: kept wet, ink lands only on the grease; rolled on a dry stone it sticks everywhere", dry.mean() == 1.0 and np.array_equal(ik, gr),
      f"inked share dry {dry.mean():.2f}, wet {ik.mean():.2f}")

# [4] a direct print is a mirror image; offset (stone -> blanket -> paper) is not
img = Image.new("L", (W, H), 0); d = ImageDraw.Draw(img)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
d.text((30, 110), "LITHO", fill=255, font=font)
drawing = np.asarray(img) > 128
stone_ink = ink(crayon(np.where(drawing, 0.97, 0.0)))
direct, offset = transfer(stone_ink), transfer(transfer(stone_ink))
def agree(a, b):
    return float((view(a) * view(b)).sum() / np.sqrt((view(a) ** 2).sum() * (view(b) ** 2).sum()))
check(4, "a direct print matches the mirrored drawing; an offset print (two transfers) matches the drawing itself",
      agree(direct, drawing[:, ::-1]) > 0.95 and agree(offset, drawing) > 0.95 and agree(direct, drawing) < 0.8,
      f"direct vs mirrored {agree(direct, drawing[:, ::-1]):.3f}, direct vs drawing {agree(direct, drawing):.3f}, offset vs drawing {agree(offset, drawing):.3f}")

# [5] a polished stone gives no crayon tones: all or nothing
flat = np.full((H, W), 0.5, np.float32)
levels_grain = len({round(float(crayon(p).mean()), 3) for p in ps})
levels_flat = len({round(float(crayon(p, flat).mean()), 3) for p in ps})
check(5, "grain is what makes crayon half-tones: a grained stone gives many tone levels, a polished one only two",
      levels_grain >= 20 and levels_flat == 2, f"distinct tones over 21 pressures: grained {levels_grain}, polished {levels_flat}")

# [6] chromolithography: one stone per colour; misregistration shows as colour fringes that grow with the shift
yy, xx = np.mgrid[0:H, 0:W]
shapes = {"yellow": (xx - 190) ** 2 + (yy - 180) ** 2 < 110 ** 2, "red": (xx - 290) ** 2 + (yy - 160) ** 2 < 95 ** 2, "blue": (np.abs(xx - 240) < 120) & (np.abs(yy - 260) < 50)}
INKS = {"yellow": np.array([0.05, 0.1, 0.9]), "red": np.array([0.05, 0.85, 0.7]), "blue": np.array([0.85, 0.5, 0.05])}   # absorbance in R, G, B (ours)
def chromo(shift):
    A = np.zeros((H, W, 3))
    for k, (name, m) in enumerate(shapes.items()):
        st = ink(crayon(np.where(m, 0.9, 0.0), grain(1.2, 10 + k)))
        dx = int(round(shift * np.cos(2.1 * k))); dy = int(round(shift * np.sin(2.1 * k)))
        st = np.roll(np.roll(st, dy, 0), dx, 1)
        A += view(transfer(st), 1.5)[..., None] * INKS[name]
    return np.exp(-1.6 * A)
ref = chromo(0)
err = {s: float(np.abs(chromo(s) - ref).mean()) for s in (0, 2, 5, 10)}
check(6, "one stone per colour: perfect registration reproduces the design, and colour error grows with every pixel of misregistration",
      err[0] == 0 and err[2] < err[5] < err[10], ", ".join(f"shift {s} px: {e:.4f}" for s, e in err.items()))

# [7] a solid area drawn with full grease prints solid, the crayon's half pressure prints about half
solid = float(view(ink(crayon(1.0)))[50:-50, 50:-50].mean()); half = float(view(ink(crayon(0.5)))[50:-50, 50:-50].mean())
check(7, "full grease prints solid; half pressure prints about half", solid == 1.0 and abs(half - 0.5) < 0.02, f"solid {solid:.3f}, half pressure {half:.3f}")

# [8] coarser grain gives coarser texture at the same tone
tex = {}
for name, s in (("fine", 0.8), ("coarse", 3.0)):
    tex[name] = float(view(crayon(0.5, grain(s)), 1.5)[20:-20, 20:-20].std())
check(8, "at the same half tone a coarse-grained stone shows more texture than a fine one", tex["coarse"] > 2 * tex["fine"],
      f"texture std after a small blur: fine grain {tex['fine']:.3f}, coarse grain {tex['coarse']:.3f}")

# ---------- render ----------
r2 = ((xx - 240) / 170.0) ** 2 + ((yy - 190) / 150.0) ** 2
lightx = np.clip(0.55 + 0.45 * ((xx - 200) / 170.0) * -1 + 0.35 * ((yy - 140) / 150.0), 0, 1)
pressure = np.where(r2 < 1, 0.15 + 0.8 * lightx * np.sqrt(np.clip(1 - r2, 0, 1)) ** 0.3, 0.05 + 0.1 * (yy / H))
stone_art = ink(crayon(pressure, grain(1.0, 7)))
fig = plt.figure(figsize=(16, 9), facecolor="#f3efe6")
ax = fig.add_axes([0.01, 0.5, 0.32, 0.44]); ax.imshow(1 - view(transfer(stone_art), 1.6), cmap="gray", vmin=0, vmax=1); ax.set_axis_off(); ax.set_title("crayon on grained stone, printed", fontsize=11)
ax = fig.add_axes([0.34, 0.5, 0.32, 0.44]); ax.imshow(1 - view(direct, 0.8), cmap="gray", vmin=0, vmax=1); ax.set_axis_off(); ax.set_title("direct print: mirrored", fontsize=11)
ax = fig.add_axes([0.67, 0.5, 0.32, 0.44]); ax.imshow(1 - view(offset, 0.8), cmap="gray", vmin=0, vmax=1); ax.set_axis_off(); ax.set_title("offset via blanket: reads right", fontsize=11)
ax = fig.add_axes([0.01, 0.03, 0.32, 0.44]); ax.imshow(np.clip(ref, 0, 1)); ax.set_axis_off(); ax.set_title("chromolithograph, three stones in register", fontsize=11)
ax = fig.add_axes([0.34, 0.03, 0.32, 0.44]); ax.imshow(np.clip(chromo(10), 0, 1)); ax.set_axis_off(); ax.set_title("the same, 10 px out of register", fontsize=11)
ax = fig.add_axes([0.71, 0.1, 0.26, 0.3]); ax.plot(ps, tones, "o-", label="grained stone"); ax.plot(ps, [crayon(p, flat).mean() for p in ps], "s--", label="polished stone")
ax.set_xlabel("crayon pressure"); ax.set_ylabel("tone"); ax.legend(fontsize=8); ax.set_title("crayon tone curve", fontsize=10)
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

sd = float(np.asarray(Image.open(args.out).convert("L"), float).std())
check(9, "render is not blank", sd > 15, f"pixel std {sd:.1f}")
rt = time.time() - T0
check(10, "runs in reasonable time", rt < 300, f"{rt:.0f} s")
print(f"{10 - len(FAILS)}/10 checks passed")
sys.exit(1 if FAILS else 0)
