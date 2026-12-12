"""Deterministic test image shared by the raster examples (no photo or network needed).
A sky gradient, a sun, layered noisy hills and a large 'Aa' set in the bundled Space Grotesk.
Usage as a module: from testimage import make; img = make(512)   -> RGB PIL.Image
Run directly to save it: python3 testimage.py --out test.png
"""
import argparse
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_VAR = os.path.join(HERE, "fonts", "SpaceGrotesk[wght].ttf")
FONT_MONO = os.path.join(HERE, "fonts", "SpaceMono-Regular.ttf")


def grotesk(size, weight=700):
    f = ImageFont.truetype(FONT_VAR, size)
    f.set_variation_by_axes([weight])          # wght axis 300..700
    return f


def make(size=512, seed=3):
    rng = np.random.default_rng(seed)
    h = w = size
    y, x = np.mgrid[0:h, 0:w] / size
    sky = np.stack([0.98 - 0.5 * y, 0.62 - 0.3 * y + 0.2 * x * (1 - y), 0.35 + 0.55 * y], -1)
    sun = np.exp(-(((x - 0.7) ** 2 + (y - 0.32) ** 2) / 0.006))[..., None] * np.array([0.6, 0.45, 0.1])
    img = np.clip(sky + sun, 0, 1)
    # three hill layers from smoothed random walks, darker in front
    for k, (base, col) in enumerate([(0.55, (0.36, 0.30, 0.45)), (0.66, (0.22, 0.20, 0.32)), (0.78, (0.10, 0.09, 0.14))]):
        walk = np.cumsum(rng.normal(0, 1, w)); walk = np.convolve(walk - walk.mean(), np.ones(25) / 25, "same")
        ridge = base + 0.06 * walk / (np.abs(walk).max() + 1e-9)
        mask = y >= ridge[None, :]
        shade = 1 - 0.35 * (y - ridge[None, :]).clip(0, 0.3) / 0.3
        img[mask] = (np.array(col)[None, :] * shade[mask][:, None])
    im = Image.fromarray((img * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.text((size * 0.07, size * 0.04), "Aa", font=grotesk(int(size * 0.42)), fill=(250, 246, 235))
    return im.filter(ImageFilter.GaussianBlur(0.6))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="testimage.png"); ap.add_argument("--size", type=int, default=512)
    a = ap.parse_args(); make(a.size).save(a.out); print({"example": "testimage", "size": a.size})
