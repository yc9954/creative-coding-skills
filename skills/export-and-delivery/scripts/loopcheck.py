"""Check that a frame sequence loops seamlessly: the jump from the last frame back to the first
should be no bigger than a typical frame-to-frame step. Prints both and exits 1 if the seam is
more than --tol times the median step. usage: python3 loopcheck.py <frames-dir> [--tol 2.0]"""
import argparse, glob, os, sys
import numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('--tol', type=float, default=2.0); a = ap.parse_args()
files = sorted(glob.glob(os.path.join(a.dir, '*.png')))
if len(files) < 3: sys.exit(f'need at least 3 frames in {a.dir}')
# compare low-pass versions: thin moving strokes saturate a full-res difference
fr = [np.asarray(Image.open(f).convert('L').resize((48, 48), Image.BOX), float) for f in files]
steps = [np.abs(fr[i + 1] - fr[i]).mean() for i in range(len(fr) - 1)]
seam = np.abs(fr[0] - fr[-1]).mean()
med = float(np.median(steps))
print(f'{len(files)} frames  median step {med:.3f}  seam (last->first) {seam:.3f}  ratio {seam / max(med, 1e-9):.2f}')
if med > 0 and seam > a.tol * med: print('NOT seamless: last frame should be the one just BEFORE frame 0 (t = (n-1)/n)'); sys.exit(1)
print('seamless')
