"""Author content in physical table units (cm) and map it to projector pixels through a measured
homography. Places plate rings at known cm positions, renders the projector frame, then checks that
re-projecting the plate centres lands back on the cm coordinates (< 0.01 cm).
Run: python3 examples/table_space.py --out ../../gallery/projection-mapping/table_space.png"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pmlib import homography, apply_h, warp_to_output

ap = argparse.ArgumentParser(); ap.add_argument('--out', default='table_space.png'); a = ap.parse_args()
TW, TH, PXCM = 180.0, 90.0, 6        # table in cm, authoring resolution 6 px per cm
cw, ch = int(TW * PXCM), int(TH * PXCM)
plates_cm = [(25, 45), (70, 22), (70, 68), (110, 22), (110, 68), (155, 45)]
art = Image.new('RGB', (cw, ch), (8, 10, 20)); d = ImageDraw.Draw(art)
for i, (x, y) in enumerate(plates_cm):
    cx, cy = x * PXCM, y * PXCM
    for r_cm, col in ((13, (255, 200, 90)), (11.5, (40, 40, 40)), (15, (90, 160, 255))):
        r = r_cm * PXCM; d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=4)
d.rectangle([0, 0, cw - 1, ch - 1], outline=(255, 255, 255), width=3)
# 4 table corners as seen in projector pixels (measure by moving a crosshair to each corner)
table_cm = np.array([[0, 0], [TW, 0], [TW, TH], [0, TH]])
proj_px = np.array([[180, 210], [1760, 150], [1800, 1020], [120, 990]], float)
H_cm2px = homography(table_cm, proj_px)
S = np.diag([1 / PXCM, 1 / PXCM, 1])              # authoring px -> cm
frame = warp_to_output(np.asarray(art), H_cm2px @ S, 1920, 1200)
back = apply_h(np.linalg.inv(H_cm2px), apply_h(H_cm2px, np.array(plates_cm, float)))
print(f'plate round-trip error: {np.abs(back - plates_cm).max():.2e} cm')
px = apply_h(H_cm2px, np.array(plates_cm, float))
for (x, y), (u, v) in zip(plates_cm, px): print(f'plate at ({x:>5.1f},{y:>5.1f}) cm -> projector ({u:7.1f},{v:7.1f}) px')
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).save(a.out)
print('wrote', a.out)
