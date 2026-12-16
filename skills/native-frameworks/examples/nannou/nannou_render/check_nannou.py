#!/usr/bin/env python3
"""Checks a nannou_render screenshot (see src/main.rs).

usage: check_nannou.py a.png b.png c.png
  a.png, b.png: seed 7 rendered twice; c.png: seed 8.
Checks: size, not blank, the four calibration squares sit where nannou's coordinates put them
(origin at the window centre, +y up), the spiral fills the radius main.rs predicts, the dot count
is close to 600, four dot colours match Color::hsl, the same seed gives identical pixels and another seed does not.
"""
import colorsys
import math
import sys

from PIL import Image

W, H = 640, 480
fails = 0


def check(ok, msg):
    global fails
    print(("OK   " if ok else "FAIL ") + msg)
    if not ok:
        fails += 1


def load(p):
    im = Image.open(p).convert("RGB")
    if im.size != (W, H):  # a HiDPI screenshot would be scaled; compare at window size
        im = im.resize((W, H), Image.NEAREST)
    return im


a, b, c = (load(p) for p in sys.argv[1:4])
check(Image.open(sys.argv[1]).size[0] >= W, f"size {Image.open(sys.argv[1]).size}")
px = a.load()
bg = px[5, 5]
check(max(bg) < 30, f"background is dark {bg}")

# calibration squares: nannou (x, y) -> pixel (W/2 + x, H/2 - y)
marks = {"red": (200, 150, (1, 0, 0)), "green": (-200, 150, (0, 1, 0)),
         "blue": (-200, -150, (0, 0, 1)), "white": (200, -150, (1, 1, 1))}
for name, (x, y, want) in marks.items():
    cx, cy = W // 2 + x, H // 2 - y
    pix = [px[cx + dx, cy + dy] for dx in (-8, 0, 8) for dy in (-8, 0, 8)]
    good = all(all((v > 200) if w else (v < 60) for v, w in zip(p, want)) for p in pix)
    # the square is 24 px: 14 px from centre must already be background
    edge = all(max(px[cx + dx, cy + dy]) < 30 for dx, dy in ((14, 0), (-14, 0), (0, 14), (0, -14)))
    check(good and edge, f"{name} square at pixel ({cx},{cy}) = nannou ({x},{y}): {px[cx, cy]}")


def mask(im):
    p = im.load()
    out = set()
    for y in range(H):
        for x in range(W):
            if max(p[x, y]) > 40:
                out.add((x, y))
    return out


m = mask(a)
spiral = {(x, y) for x, y in m if math.hypot(x - W / 2, y - H / 2) < 232}
rmax = max(math.hypot(x - W / 2, y - H / 2) for x, y in spiral)
# outermost dot: r = 9*sqrt(599) = 220.3 plus a dot radius of 2..5 px
check(220 <= rmax <= 228, f"spiral outer radius {rmax:.1f} px (220.3 + dot radius predicted)")
# dot colours: Color::hsl(hue_degrees, 0.7, 0.55) with hue = i/600 + 0.55 turns; centre pixel of dot i
for i in (0, 150, 300, 599):
    ang = math.radians(i * 137.50776)
    r = 9 * math.sqrt(i)
    cx, cy = round(W / 2 + r * math.cos(ang)), round(H / 2 - r * math.sin(ang))
    h = (i / 600 + 0.55) % 1.0
    want = tuple(round(255 * v) for v in colorsys.hls_to_rgb(h, 0.55, 0.7))
    got = px[cx, cy]
    check(max(abs(u - v) for u, v in zip(got, want)) <= 3, f"dot {i} at ({cx},{cy}) colour {got}, HSL model {want}")

# count dots: 4-connected components of lit pixels inside the spiral
seen, comps = set(), 0
for p0 in spiral:
    if p0 in seen:
        continue
    comps += 1
    stack = [p0]
    seen.add(p0)
    while stack:
        x, y = stack.pop()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q in spiral and q not in seen:
                seen.add(q)
                stack.append(q)
check(450 <= comps <= 600, f"{comps} separate dots (600 drawn; touching ones merge near the centre)")

same = a.tobytes() == b.tobytes()
check(same, "seed 7 twice: identical pixels")
diff = sum(1 for u, v in zip(a.tobytes(), c.tobytes()) if u != v)
check(diff > 3000, f"seed 8 differs from seed 7 in {diff} channel values")
sys.exit(1 if fails else 0)
