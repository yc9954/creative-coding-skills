"""Image -> ASCII art. The character ramp is MEASURED from the bundled monospace font (ink coverage
of each glyph), not hand-typed, so tone steps are even. Cells are taller than wide, so the image is
sampled at the font's cell aspect. Edge-aware mode replaces strong-gradient cells with / | \\ - by
Sobel direction. Writes a .txt next to the PNG render. Checks the ramp, size and tone fidelity.
Usage: python3 ascii_art.py --out ascii.png [--cols 96] [--no-edges]
"""
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from testimage import make, FONT_MONO

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="ascii_art.png")
ap.add_argument("--cols", type=int, default=110); ap.add_argument("--gamma", type=float, default=1.8); ap.add_argument("--no-edges", action="store_true")
a = ap.parse_args()

PT = 14
font = ImageFont.truetype(FONT_MONO, PT)
cw = round(font.getlength("M")); ch = round(PT * 1.3)                       # cell size in px (tight leading)

def coverage(c):
    im = Image.new("L", (cw, ch), 0); ImageDraw.Draw(im).text((0, 0), c, font=font, fill=255)
    return np.asarray(im, np.float64).mean() / 255

CANDIDATES = " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
cov = {c: coverage(c) for c in CANDIDATES}
# Keep a ramp of ~16 glyphs with evenly spaced coverage: pick the closest glyph to each target level.
levels = np.linspace(0, max(cov.values()), 16)
ramp = []
for t in levels:
    c = min(cov, key=lambda k: abs(cov[k] - t))
    if c not in ramp: ramp.append(c)
ramp_cov = np.array([cov[c] for c in ramp]); ramp_cov /= ramp_cov.max()

img = make(512).convert("L")
rows = int(a.cols * img.height / img.width * cw / ch)                  # correct for tall cells
g = np.asarray(img.resize((a.cols, rows), Image.BOX), np.float64) / 255
g = ((g - g.min()) / (g.max() - g.min())) ** a.gamma                    # stretch + gamma: glyphs have few tones
# light glyphs on dark paper: brightness = ink coverage (for dark-on-light use 1 - g)
idx = np.abs(g[..., None] - ramp_cov[None, None, :]).argmin(-1)
chars = np.array(ramp)[idx]

if not a.no_edges:
    big = np.asarray(img.resize((a.cols * 4, rows * 4), Image.BOX), np.float64) / 255
    gx = np.zeros_like(big); gy = np.zeros_like(big)
    gx[1:-1, 1:-1] = (big[:-2, 2:] + 2 * big[1:-1, 2:] + big[2:, 2:]) - (big[:-2, :-2] + 2 * big[1:-1, :-2] + big[2:, :-2])
    gy[1:-1, 1:-1] = (big[2:, :-2] + 2 * big[2:, 1:-1] + big[2:, 2:]) - (big[:-2, :-2] + 2 * big[:-2, 1:-1] + big[:-2, 2:])
    mag = np.hypot(gx, gy).reshape(rows, 4, a.cols, 4).max((1, 3))
    ang = np.degrees(np.arctan2(gy, gx)).reshape(rows, 4, a.cols, 4).mean((1, 3)) % 180
    edge = mag > 1.2
    # gradient angle -> edge direction is perpendicular to it
    sym = np.select([(ang < 22.5) | (ang >= 157.5), ang < 67.5, ang < 112.5], ["|", "\\", "-"], "/")
    chars = np.where(edge, sym, chars)

text = "\n".join("".join(r) for r in chars)
open(a.out.rsplit(".", 1)[0] + ".txt", "w").write(text + "\n")
canvas = Image.new("L", (a.cols * cw + 24, rows * ch + 24), 12); d = ImageDraw.Draw(canvas)
for y, line in enumerate(text.splitlines()): d.text((12, 12 + y * ch), line, font=font, fill=235)
canvas.save(a.out)

# tone fidelity: re-measure the rendered text's brightness per cell vs the source tone
rend = np.asarray(canvas, np.float64)[12:12 + rows * ch, 12:12 + a.cols * cw].reshape(rows, ch, a.cols, cw).mean((1, 3))
r = float(np.corrcoef(rend.ravel(), g.ravel())[0, 1])
print({"example": "ascii_art", "cols": a.cols, "rows": rows, "cell_px": f"{cw}x{ch}", "ramp": "".join(ramp),
       "edge_cells": int((chars != np.array(ramp)[idx]).sum()), "tone_correlation": round(r, 3)})
assert len(text.splitlines()) == rows and all(len(l) == a.cols for l in text.splitlines())
assert np.all(np.diff([cov[c] for c in ramp]) > 0) and r > 0.8
