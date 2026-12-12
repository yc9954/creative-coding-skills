"""Textmode graphics: a character grid where every cell has a glyph, a foreground and a background
colour (the model behind textmode.js, ANSI art and PETSCII). Here a classic sine 'plasma' drives
all three, plus a framed title. Writes a PNG and an .ans file
(24-bit ANSI escapes: `cat plasma.ans` in a truecolour terminal). Frame t is deterministic.
Usage: python3 textmode_plasma.py --out plasma.png [--cols 80 --rows 36 --t 0]
"""
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from testimage import FONT_MONO

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="textmode_plasma.png")
ap.add_argument("--cols", type=int, default=80); ap.add_argument("--rows", type=int, default=36)
ap.add_argument("--t", type=float, default=0.0, help="time in frames; animate by stepping t")
a = ap.parse_args()

RAMP = " .:-=+*#%@"
font = ImageFont.truetype(FONT_MONO, 16)
CW, CH = round(font.getlength("M")), 20

y, x = np.mgrid[0:a.rows, 0:a.cols].astype(np.float64)
x2 = x * CW / CH                                          # square up the field for tall cells
t = a.t * 0.08
v = (np.sin(x2 / 3.5 + t) + np.sin((y + t * 3) / 3) + np.sin((x2 + y) / 6 + t)
     + np.sin(np.hypot(x2 - a.cols * 0.3 - 10 * np.sin(t), y - a.rows / 2) / 2.5))    # sum of 4 sines
v = (v - v.min()) / (v.max() - v.min())                   # use the full ramp every frame

STOPS = np.array([[0x1b, 0x1f, 0x3b], [0x3d, 0x5a, 0x80], [0x98, 0xc1, 0xd9], [0xee, 0x6c, 0x4d], [0xf9, 0xd5, 0x6e]]) / 255

def palette(u):  # piecewise-linear ramp through 5 stops (fg); bg is the same colour, much darker
    pos = np.linspace(0, 1, len(STOPS))
    return np.stack([np.interp(u, pos, STOPS[:, k]) for k in range(3)], -1)

fg = (palette(v) * 255).astype(np.uint8)
bg = (palette(1 - v) * 255 * 0.22).astype(np.uint8)
chars = np.array(list(RAMP))[np.minimum((v * len(RAMP)).astype(int), len(RAMP) - 1)]

# a framed title, centred: box-drawing glyphs on a solid background
title = " TEXTMODE "
w = len(title) + 2; r0, c0 = a.rows // 2 - 1, (a.cols - w) // 2
# Space Mono has no box-drawing (U+2500) glyphs, so use ASCII; with a CP437-style font use ┌─┐│└┘.
box = ["+" + "-" * (w - 2) + "+", "|" + title + "|", "+" + "-" * (w - 2) + "+"]
for i, line in enumerate(box):
    for j, ch in enumerate(line):
        chars[r0 + i, c0 + j] = ch; fg[r0 + i, c0 + j] = (245, 240, 230); bg[r0 + i, c0 + j] = (15, 12, 20)

img = Image.new("RGB", (a.cols * CW, a.rows * CH)); d = ImageDraw.Draw(img)
for r in range(a.rows):
    for c in range(a.cols):
        d.rectangle([c * CW, r * CH, (c + 1) * CW - 1, (r + 1) * CH - 1], fill=tuple(int(k) for k in bg[r, c]))
        d.text((c * CW, r * CH + 1), chars[r, c], font=font, fill=tuple(int(k) for k in fg[r, c]))
img.save(a.out)

with open(a.out.rsplit(".", 1)[0] + ".ans", "w") as f:
    for r in range(a.rows):
        f.write("".join(f"\x1b[38;2;{fg[r,c][0]};{fg[r,c][1]};{fg[r,c][2]}m\x1b[48;2;{bg[r,c][0]};{bg[r,c][1]};{bg[r,c][2]}m{chars[r,c]}"
                        for c in range(a.cols)) + "\x1b[0m\n")

from fontTools.ttLib import TTFont                         # check every glyph we drew exists in the font
cmap = TTFont(FONT_MONO).getBestCmap()
missing = sorted({ch for ch in chars.ravel() if ord(ch) not in cmap})
print({"example": "textmode_plasma", "grid": f"{a.cols}x{a.rows}", "cell_px": f"{CW}x{CH}", "png": f"{img.width}x{img.height}",
       "ramp_hist": {c: int((chars == c).sum()) for c in RAMP}, "glyphs_missing_in_font": missing})
assert img.size == (a.cols * CW, a.rows * CH) and chars.shape == (a.rows, a.cols)
assert all((chars == c).sum() > 0 for c in RAMP[1:]), "every ramp step should be used"
assert not missing, f"font lacks {missing}: Pillow would draw .notdef boxes"
