"""Corner-pin a content image onto 4 measured projector-space points (keystone/table correction).
Also prints the CSS matrix3d for the same pin, so a browser page can do it live.
Run: python3 examples/corner_pin.py --out ../../gallery/projection-mapping/corner_pin.png"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pmlib import homography, apply_h, warp_to_output, css_matrix3d

ap = argparse.ArgumentParser(); ap.add_argument('--out', default='corner_pin.png'); a = ap.parse_args()

# content: 800x500 test card (grid + circles reveal any non-projective error)
W, H = 800, 500
card = Image.new('RGB', (W, H), (18, 18, 24)); d = ImageDraw.Draw(card)
for x in range(0, W + 1, 50): d.line([(x, 0), (x, H)], fill=(70, 160, 220) if x % 200 else (240, 240, 240), width=2)
for y in range(0, H + 1, 50): d.line([(0, y), (W, y)], fill=(70, 160, 220) if y % 200 else (240, 240, 240), width=2)
d.ellipse([W/2-150, H/2-150, W/2+150, H/2+150], outline=(255, 120, 60), width=6)
d.rectangle([0, 0, W-1, H-1], outline=(255, 255, 0), width=6)

# corners clicked on the projector output (1280x800), order TL TR BR BL
dst = np.array([[230, 140], [1090, 95], [1180, 700], [140, 640]], float)
src = np.array([[0, 0], [W, 0], [W, H], [0, H]], float)
Hm = homography(src, dst)
err = np.abs(apply_h(Hm, src) - dst).max()
print(f'corner reprojection max error: {err:.2e} px')
assert err < 1e-6
out = warp_to_output(np.asarray(card), Hm, 1280, 800)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(a.out)
print('css:', css_matrix3d(Hm))
print('wrote', a.out)
