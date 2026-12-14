"""A DrawBot-API type poster: a weight ramp of one variable font, a ring of words set on circles and a
field of dots whose size follows a radial wave. Written against the plain DrawBot API, so the same file
should also run in the DrawBot app on macOS (not tested here); verify.sh runs it on drawbot-skia
(pip install drawbot-skia), a cross-platform subset of that API on Skia. Origin is bottom-left, units are points.

  python3 drawbot_poster.py --out poster.png        # also writes poster.pdf and poster.svg next to it
"""
import argparse, math, os

try:
    from drawBot import *                     # the DrawBot app on macOS (untested here)
    BACKEND = 'drawBot'
except ImportError:
    from drawbot_skia.drawbot import *        # drawbot-skia: a subset of the same API on Skia
    BACKEND = 'drawbot-skia'

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'fonts', 'SpaceGrotesk[wght].ttf')   # OFL, bundled with this skill
W, H = 595, 842                                                       # A4 in points


def poster():
    newDrawing()
    newPage(W, H)
    fill(0.07, 0.07, 0.09); rect(0, 0, W, H)

    # dot field: radius follows a wave travelling out from a point near the top right
    cx, cy, step = W * 0.72, H * 0.70, 17
    for gy in range(0, H + step, step):
        for gx in range(0, W + step, step):
            d = math.hypot(gx - cx, gy - cy)
            r = 1.2 + 4.2 * (0.5 + 0.5 * math.cos(d / 26.0)) * math.exp(-d / 420.0)
            fill(0.98, 0.42 + 0.3 * (gy / H), 0.25, 0.85)
            oval(gx - r, gy - r, 2 * r, 2 * r)

    # weight ramp: one line per weight of the variable font, 300 -> 700
    font(FONT, 46)
    for i, wght in enumerate(range(300, 701, 50)):
        fontVariations(wght=wght)
        fill(1, 1, 1, 0.35 + 0.65 * i / 8)
        text('DRAWBOT', (36, 70 + i * 44))
    fontVariations(resetVariations=True)

    # ring of letters: each glyph rotated to the tangent of a circle
    font(FONT, 15); fontVariations(wght=600); fill(0.95, 0.95, 0.9)
    words = 'NODEBOX - SHOEBOT - DRAWBOT - BASIL.JS - '
    for k, ch in enumerate(words):
        a = math.pi / 2 - k / len(words) * 2 * math.pi
        with savedState():
            translate(cx + 150 * math.cos(a), cy + 150 * math.sin(a))
            rotate(math.degrees(a) - 90)
            text(ch, (0, 0), align='center')

    # caption on a 12 pt baseline grid, right-aligned to the margin
    font(FONT, 10); fontVariations(wght=400); fill(0.75, 0.75, 0.72)
    for j, line in enumerate(['Python vector drawing', f'rendered with {BACKEND}', 'A4 portrait, points']):
        text(line, (W - 36, 60 - j * 12), align='right')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/drawbot_poster.png')
    a = ap.parse_args()
    poster()
    base = os.path.splitext(a.out)[0]
    for ext in ('.png', '.pdf', '.svg'):
        saveImage(base + ext)
    endDrawing()
    print(f'drawbot poster ({BACKEND}): {W}x{H} pt -> {base}.png/.pdf/.svg')
