"""Pixel sorting (after Kim Asendorf): along each row (or column), find intervals whose brightness
lies inside [lo, hi], and sort the pixels of each interval by brightness. Pixels outside stay put,
so edges hold while bright/dark regions smear. Checks that every interval ends up monotonic and that
the set of pixels in each row is unchanged (sorting only permutes).
Usage: python3 pixel_sort.py --out sorted.png [--lo 0.25 --hi 0.85 --vertical]
"""
import argparse
import numpy as np
from PIL import Image
from testimage import make

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="pixel_sort.png"); ap.add_argument("--size", type=int, default=512)
ap.add_argument("--lo", type=float, default=0.30); ap.add_argument("--hi", type=float, default=0.92)
ap.add_argument("--vertical", action="store_true"); ap.add_argument("--reverse", action="store_true")
a = ap.parse_args()

src = np.asarray(make(a.size), np.uint8)
img = src.transpose(1, 0, 2).copy() if a.vertical else src.copy()
luma = img @ np.array([0.2126, 0.7152, 0.0722]) / 255   # Rec. 709 weights on the stored values

intervals = []
for y in range(img.shape[0]):
    mask = (luma[y] >= a.lo) & (luma[y] <= a.hi)
    edges = np.flatnonzero(np.diff(np.r_[0, mask.astype(np.int8), 0]))   # run starts/ends
    for s, e in zip(edges[::2], edges[1::2]):
        if e - s < 2: continue
        order = np.argsort(luma[y, s:e], kind="stable")
        if a.reverse: order = order[::-1]
        img[y, s:e] = img[y, s:e][order]
        intervals.append((y, s, e))
out = img.transpose(1, 0, 2) if a.vertical else img
Image.fromarray(np.concatenate([src, np.full((a.size, 8, 3), 20, np.uint8), out], 1)).save(a.out)

# checks
l2 = img @ np.array([0.2126, 0.7152, 0.0722]) / 255
mono = all(np.all(np.diff(l2[y, s:e]) * (-1 if a.reverse else 1) >= -1e-12) for y, s, e in intervals)
same = all(np.array_equal(np.sort(img[y].view([("", np.uint8)] * 3), axis=0),
                          np.sort((src.transpose(1, 0, 2) if a.vertical else src)[y].view([("", np.uint8)] * 3), axis=0))
           for y in range(img.shape[0]))
moved = float((out != src).any(-1).mean())
print({"example": "pixel_sort", "intervals": len(intervals), "mean_len": round(float(np.mean([e - s for _, s, e in intervals])), 1),
       "pixels_moved": round(moved, 3), "monotonic_runs": mono, "row_multisets_equal": same})
assert mono and same and 0.05 < moved < 0.95
