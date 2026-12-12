"""1-bit dithering three ways: Floyd-Steinberg (serpentine, in linear light), Atkinson, and ordered
(Bayer 8x8). Output: a 2x2 sheet [grey original | FS / Atkinson | Bayer]. Checks that FS keeps the
mean linear brightness, measures how Atkinson (which drops 1/4 of the error) adds contrast, and
validates the Bayer map.
Usage: python3 dithering.py --out dither.png
"""
import argparse
import numpy as np
from PIL import Image
from testimage import make

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="dithering.png"); ap.add_argument("--size", type=int, default=384)
a = ap.parse_args()

def to_linear(s):  # sRGB 0..1 -> linear light
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)

def floyd_steinberg(lin):
    img = lin.astype(np.float64).copy(); h, w = img.shape
    for y in range(h):
        rev = y % 2 == 1                                   # serpentine: alternate direction, mirror kernel
        xs = range(w - 1, -1, -1) if rev else range(w); s = -1 if rev else 1
        for x in xs:
            old = img[y, x]; new = 1.0 if old >= 0.5 else 0.0; img[y, x] = new; e = old - new
            if 0 <= x + s < w: img[y, x + s] += e * 7 / 16
            if y + 1 < h:
                if 0 <= x - s < w: img[y + 1, x - s] += e * 3 / 16
                img[y + 1, x] += e * 5 / 16
                if 0 <= x + s < w: img[y + 1, x + s] += e * 1 / 16
    return img

def atkinson(lin):
    img = lin.astype(np.float64).copy(); h, w = img.shape
    for y in range(h):
        for x in range(w):
            old = img[y, x]; new = 1.0 if old >= 0.5 else 0.0; img[y, x] = new; e = (old - new) / 8
            for dx, dy in ((1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):   # 6 x 1/8: only 3/4 of the error
                if 0 <= x + dx < w and y + dy < h: img[y + dy, x + dx] += e
    return img

def bayer(n):  # recursive index matrix, values 0..n*n-1
    m = np.array([[0, 2], [3, 1]])
    while m.shape[0] < n: m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return m

def ordered(lin, n=8):
    m = (bayer(n) + 0.5) / (n * n)                         # thresholds strictly inside (0, 1)
    h, w = lin.shape
    return (lin > np.tile(m, (h // n + 1, w // n + 1))[:h, :w]).astype(np.float64)

grey = np.asarray(make(a.size).convert("L"), np.float64) / 255
lin = to_linear(grey)
fs, at, od = floyd_steinberg(lin), atkinson(lin), ordered(lin)

sheet = np.ones((2 * a.size + 12, 2 * a.size + 12)) * 0.5
for (r, c), im in zip([(0, 0), (0, 1), (1, 0), (1, 1)], [grey, fs, at, od]):
    sheet[r * (a.size + 12):r * (a.size + 12) + a.size, c * (a.size + 12):c * (a.size + 12) + a.size] = im
big = np.kron(sheet, np.ones((2, 2)))                       # 2x nearest-neighbour so the dots survive viewing
Image.fromarray((big * 255).astype(np.uint8)).save(a.out)

# A ramp tells the story better than a photo: signed tone error per 16-column block (2048 px each).
ramp = np.tile(np.linspace(0, 1, 256), (128, 1))
block_err = lambda f: (f(ramp).mean(0) - ramp.mean(0)).reshape(16, 16).mean(1)
fs_err, at_err, od_err = (float(np.abs(block_err(f)).max()) for f in (floyd_steinberg, atkinson, ordered))
b8 = bayer(8)
stats = {"example": "dithering", "size": a.size,
         "mean_linear": round(float(lin.mean()), 4), "fs": round(float(fs.mean()), 4), "atkinson": round(float(at.mean()), 4),
         "bayer": round(float(od.mean()), 4), "ramp_block_err_max": {"fs": round(fs_err, 4), "atkinson": round(at_err, 4), "bayer": round(od_err, 4)}, "bayer8_is_permutation": bool(sorted(b8.ravel()) == list(range(64)))}
print(stats)
assert set(np.unique(fs)) <= {0.0, 1.0} and set(np.unique(at)) <= {0.0, 1.0}
assert abs(fs.mean() - lin.mean()) < 0.005, "Floyd-Steinberg should preserve mean linear brightness"
assert abs(od.mean() - lin.mean()) < 0.01 and fs_err < 0.006 and at_err > 3 * fs_err and stats["bayer8_is_permutation"]
