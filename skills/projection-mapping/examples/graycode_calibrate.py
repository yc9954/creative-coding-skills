"""Simulated structured-light calibration: project Gray-code patterns, "capture" them with a virtual
camera that sees the projector through an unknown homography plus blur and noise, decode, and fit the
camera->projector homography with RANSAC. Prints the recovery error against ground truth.
With a real rig, replace `capture()` with your camera grab (same order as `patterns`).
Run: python3 examples/graycode_calibrate.py --out ../../gallery/projection-mapping/graycode.png"""
import argparse, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pmlib import graycode_patterns, graycode_decode, ransac_homography, apply_h, warp_to_output

ap = argparse.ArgumentParser(); ap.add_argument('--out', default='graycode.png'); ap.add_argument('--seed', type=int, default=1)
a = ap.parse_args(); rng = np.random.default_rng(a.seed)
PW, PH = 256, 160          # projector resolution (small for speed; algorithm is resolution independent)
CW, CH = 320, 240          # camera resolution
pats = graycode_patterns(PW, PH)
print(f'{len(pats)} patterns for {PW}x{PH} (cols {int(np.ceil(np.log2(PW)))} bits, rows {int(np.ceil(np.log2(PH)))} bits, plus inverses)')

# ground truth: camera pixel -> projector pixel
cam_corners = np.array([[40, 30], [290, 20], [300, 215], [25, 225]], float)
proj_corners = np.array([[0, 0], [PW, 0], [PW, PH], [0, PH]], float)
from pmlib import homography
H_cp_true = homography(cam_corners, proj_corners)
H_pc = np.linalg.inv(H_cp_true)

def capture(img):
    im = warp_to_output(img.astype(float), H_pc, CW, CH, background=0)[..., 0]
    im = 0.15 * 255 + 0.7 * im            # ambient light + reduced contrast
    k = np.array([1, 2, 1]) / 4.0
    im = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, im)
    im = np.apply_along_axis(lambda c: np.convolve(c, k, 'same'), 0, im)
    return im + rng.normal(0, 4, im.shape)

caps = [capture(p[3]) for p in pats]
col, row, valid = graycode_decode(caps, pats, min_contrast=15)
valid &= (col < PW) & (row < PH)
ys, xs = np.nonzero(valid)
print(f'decoded {valid.sum()} camera pixels ({valid.mean()*100:.1f}% of frame)')
idx = rng.choice(len(xs), min(4000, len(xs)), replace=False)
cam_pts = np.c_[xs[idx], ys[idx]].astype(float)
proj_pts = np.c_[col[ys[idx], xs[idx]], row[ys[idx], xs[idx]]].astype(float) + 0.5  # pixel centres
H_est, inl = ransac_homography(cam_pts, proj_pts, iters=300, thresh=2.0, seed=a.seed)
grid = np.array([[x, y] for x in np.linspace(60, 280, 8) for y in np.linspace(50, 200, 6)])
e = np.linalg.norm(apply_h(H_est, grid) - apply_h(H_cp_true, grid), axis=1)
print(f'inliers {inl.mean()*100:.1f}%  homography error vs truth: mean {e.mean():.3f} px, max {e.max():.3f} px')
assert e.mean() < 1.0, 'calibration error too high'

# visual: decoded column map (hue) | row map | one captured pattern
def norm(v, m): return (np.where(valid, v / m, 0) * 255).astype(np.uint8)
vis = np.concatenate([norm(col, PW), norm(row, PH), np.clip(caps[2], 0, 255).astype(np.uint8)], 1)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
Image.fromarray(vis).resize((vis.shape[1] * 2, vis.shape[0] * 2), Image.NEAREST).save(a.out)
print('wrote', a.out)
