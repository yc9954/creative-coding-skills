"""Pixel art at fantasy-console resolution: downsample to 240x136 (TIC-80's screen), map to the
16-colour Sweetie 16 palette (TIC-80's default) with ordered 4x4 Bayer dithering between the two
nearest palette colours (in CIELAB), then upscale with nearest-neighbour. Checks size and palette.
Usage: python3 pixel_art_tic80.py --out pixel.png [--scale 4] [--no-dither]
"""
import argparse
import numpy as np
from PIL import Image
from testimage import make

SWEETIE16 = ["1a1c2c", "5d275d", "b13e53", "ef7d57", "ffcd75", "a7f070", "38b764", "257179",
             "29366f", "3b5dc9", "41a6f6", "73eff7", "f4f4f4", "94b0c2", "566c86", "333c57"]
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in SWEETIE16], np.float64)
W, H = 240, 136

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="pixel_art_tic80.png")
ap.add_argument("--scale", type=int, default=4); ap.add_argument("--no-dither", action="store_true")
a = ap.parse_args()

src = make(512)
crop = src.crop((0, 16, 512, 16 + 512 * H // W))                                       # 240:136 aspect
small = np.asarray(crop.resize((W, H), Image.BOX), np.float64)                         # area-average, no aliasing

def to_lab(rgb):  # sRGB 0..255 -> CIELAB (D65), so "nearest colour" is perceptual
    c = rgb / 255; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / [0.9505, 1, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

lab, pal_lab = to_lab(small), to_lab(PAL)
dist = ((lab[:, :, None, :] - pal_lab[None, None]) ** 2).sum(-1)       # H x W x 16
order = np.argsort(dist, -1); i1, i2 = order[..., 0], order[..., 1]
# Project the pixel onto the segment between its two nearest palette colours: t = how far along.
p1, p2 = pal_lab[i1], pal_lab[i2]
mix = np.clip(((lab - p1) * (p2 - p1)).sum(-1) / ((p2 - p1) ** 2).sum(-1), 0, 1)
bayer4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
thr = np.tile(bayer4, (H // 4 + 1, W // 4 + 1))[:H, :W]
idx = i1 if a.no_dither else np.where(mix > thr, i2, i1)
pix = PAL[idx].astype(np.uint8)
Image.fromarray(pix).resize((W * a.scale, H * a.scale), Image.NEAREST).save(a.out)

used = {tuple(c) for c in pix.reshape(-1, 3)}
pal_set = {tuple(int(v) for v in c) for c in PAL}
print({"example": "pixel_art_tic80", "size": f"{W}x{H}", "scale": a.scale, "colours_used": len(used),
       "all_in_palette": used <= pal_set, "dithered_px": round(float((idx != i1).mean()), 3)})
assert pix.shape == (H, W, 3) and used <= pal_set and len(used) <= 16
