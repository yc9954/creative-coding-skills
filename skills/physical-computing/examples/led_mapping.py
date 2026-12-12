"""Pixel-maps a generative image onto physical LEDs: a 16x16 serpentine matrix and a 60-LED ring.
Samples the canvas at each LED's position, applies gamma, limits brightness to a power budget and
renders a preview PNG (canvas | matrix as wired | ring) plus the byte stream you would send."""
import argparse, math, sys, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import serpentine_xy, ring_xy, gamma_table, power_budget, limit_brightness

ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/led_mapping.png')
ap.add_argument('--frame', type=int, default=24); ap.add_argument('--ma-per-channel', type=float, default=20.0,
                help='mA per colour channel at full on: take it from your LED datasheet or measure it')
ap.add_argument('--psu-amps', type=float, default=4.0); a = ap.parse_args()

S = 256                                                    # the "canvas" a sketch would draw
y, x = np.mgrid[0:S, 0:S] / S
t = a.frame / 48 * 2 * math.pi
r = 0.5 + 0.5 * np.sin(10 * x + 3 * np.sin(4 * y + t))
g = 0.5 + 0.5 * np.sin(9 * y + 2 * np.cos(5 * x - t))
b = 0.5 + 0.5 * np.sin(14 * np.hypot(x - .5, y - .5) - 2 * t)
canvas = (np.dstack([r, g * .6, b]) * 255).astype(np.uint8)

def sample(px, py):                                        # bilinear-free nearest sample, clamped
    return canvas[min(S - 1, max(0, int(py))), min(S - 1, max(0, int(px)))]

W = H = 16
mat_xy = serpentine_xy(W, H)                               # LED index -> (col,row) as soldered
mat = [sample((cx + .5) * S / W, (cy + .5) * S / H) for cx, cy in mat_xy]
ring = [sample(px, py) for px, py in ring_xy(60, S / 2, S / 2, S * 0.42)]
gam = gamma_table(2.2)
leds = [tuple(gam[c] for c in p) for p in mat + ring]

amps, watts = power_budget(leds, a.ma_per_channel, 5.0, idle_ma_per_led=1.0)
k = limit_brightness(leds, a.ma_per_channel, a.psu_amps * 0.8, idle_ma_per_led=1.0)     # keep 20 % headroom on the supply
scaled = [tuple(int(c * k) for c in p) for p in leds]
amps2, _ = power_budget(scaled, a.ma_per_channel, 5.0, idle_ma_per_led=1.0)
full_white = power_budget([(255, 255, 255)] * len(leds), a.ma_per_channel, 5.0, 1.0)
print(f'{len(leds)} LEDs | full white {full_white[0]:.1f} A | this frame {amps:.2f} A ({watts:.1f} W) | '
      f'scale {k:.3f} -> {amps2:.2f} A under the {a.psu_amps * 0.8:.1f} A budget')
assert amps2 <= a.psu_amps * 0.8 + 1e-9
# the serpentine map must visit every cell exactly once, and neighbours in index are neighbours on the board
assert len(set(mat_xy)) == W * H and all(abs(mat_xy[i][0] - mat_xy[i + 1][0]) + abs(mat_xy[i][1] - mat_xy[i + 1][1]) == 1
                                         for i in range(W * H - 1))
stream = bytes(c for p in scaled for c in p)              # what goes to the controller (RGB order; check yours)
print(f'stream: {len(stream)} bytes per frame = {len(stream) // 3} pixels')

P = 512; img = Image.new('RGB', (P * 3 + 40, P + 20), (12, 12, 14)); d = ImageDraw.Draw(img)
img.paste(Image.fromarray(canvas).resize((P, P)), (10, 10))
cell = P / W
for i, (cx, cy) in enumerate(mat_xy):
    c = tuple(int(v) for v in mat[i]); x0, y0 = P + 20 + cx * cell, 10 + cy * cell
    d.ellipse([x0 + 4, y0 + 4, x0 + cell - 4, y0 + cell - 4], fill=c)
for i in range(W * H - 1):                                 # faint wiring path
    (x1, y1), (x2, y2) = mat_xy[i], mat_xy[i + 1]
    d.line([P + 20 + (x1 + .5) * cell, 10 + (y1 + .5) * cell, P + 20 + (x2 + .5) * cell, 10 + (y2 + .5) * cell],
           fill=(60, 60, 70), width=1)
for (px, py), c in zip(ring_xy(60, P / 2, P / 2, P * 0.42), ring):
    X, Y = 2 * P + 30 + px, 10 + py; d.ellipse([X - 9, Y - 9, X + 9, Y + 9], fill=tuple(int(v) for v in c))
img.save(a.out); print('wrote', a.out)
