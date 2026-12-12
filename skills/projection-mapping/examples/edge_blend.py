"""Two-projector edge blend masks (Paul Bourke's curve + gamma compensation) and a numeric check:
in linear light the two projectors' contributions must sum to 1 everywhere in the overlap.
Run: python3 examples/edge_blend.py --out ../../gallery/projection-mapping/edge_blend.png"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pmlib import blend_weights

ap = argparse.ArgumentParser(); ap.add_argument('--out', default='edge_blend.png')
ap.add_argument('--gamma', type=float, default=2.2); ap.add_argument('--p', type=float, default=2.0)
a = ap.parse_args()

PW, OV = 1920, 384                  # each projector 1920 wide, 384 px overlap (20%)
x = np.linspace(0, 1, OV)
right_in = blend_weights(x, a.p, 0.5, a.gamma)          # right projector fades in
left_out = blend_weights(1 - x, a.p, 0.5, a.gamma)      # left projector fades out (mirror)
lin_sum = right_in ** a.gamma + left_out ** a.gamma     # what the eye sees (projector ~ gamma display)
print(f'linear-light sum over overlap: min {lin_sum.min():.6f} max {lin_sum.max():.6f}')
assert np.allclose(lin_sum, 1.0, atol=1e-9)
naive = x + (1 - x)                                     # linear ramp in pixel values ...
naive_light = x ** a.gamma + (1 - x) ** a.gamma         # ... gives a dark band
print(f'naive linear ramp dips to {naive_light.min():.3f} of full brightness (the classic dark seam)')

# masks as images: left projector alpha, right projector alpha (what you multiply your output by)
left = np.ones(PW); left[PW-OV:] = left_out
right = np.ones(PW); right[:OV] = right_in
total = PW * 2 - OV
canvas = Image.new('RGB', (960, 420), (12, 12, 16)); d = ImageDraw.Draw(canvas)
def plot(vals, xoff, color, y0=40, h=150):
    sx = 900 / total
    pts = [(30 + (xoff + i) * sx, y0 + h - v * h) for i, v in enumerate(vals) if i % 4 == 0]
    d.line(pts, fill=color, width=3)
plot(left, 0, (80, 180, 255)); plot(right, PW - OV, (255, 140, 60))
light = np.zeros(total); light[:PW] += left ** a.gamma; light[PW-OV:] += right ** a.gamma
plot(light, 0, (240, 240, 240), y0=230, h=150)
nl = np.zeros(total); nl[:PW] += np.r_[np.ones(PW-OV), 1-x] ** a.gamma; nl[PW-OV:] += np.r_[x, np.ones(PW-OV)] ** a.gamma
plot(nl, 0, (220, 60, 60), y0=230, h=150)
d.text((30, 10), f'top: blend masks (blue left, orange right) p={a.p} gamma={a.gamma}', fill=(220, 220, 220))
d.text((30, 395), 'bottom: perceived light. white = this blend (flat), red = naive linear ramp (dip)', fill=(220, 220, 220))
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
canvas.save(a.out)
np.save(os.path.splitext(a.out)[0] + '_right_ramp.npy', right_in)
print('wrote', a.out)
