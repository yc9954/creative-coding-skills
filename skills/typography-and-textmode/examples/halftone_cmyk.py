"""CMYK halftone: separate RGB into C, M, Y, K (with partial grey-component replacement), then draw each
channel as a rotated grid of round dots whose AREA matches the ink coverage (radius ∝ sqrt).
Traditional screen angles C 15°, M 75°, Y 0°, K 45° spread the moiré into small rosettes.
Composite with multiply on white paper. Checks measured coverage per channel against the target.
Usage: python3 halftone_cmyk.py --out halftone.png
"""
import argparse
import numpy as np
from PIL import Image, ImageChops, ImageDraw
from testimage import make

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="halftone_cmyk.png"); ap.add_argument("--size", type=int, default=480)
ap.add_argument("--gcr", type=float, default=0.6, help="0 = no black ink, 1 = all grey to K")
ap.add_argument("--cell", type=float, default=6.0, help="screen period in output px (lpi = dpi / cell)")
a = ap.parse_args()
SS = 3                                                   # supersample for smooth dot edges

rgb = np.asarray(make(a.size), np.float64) / 255
k = a.gcr * (1 - rgb.max(-1))                            # grey-component replacement: part of the grey -> K
cmy = (1 - rgb - k[..., None]) / np.maximum(1 - k[..., None], 1e-6)
channels = {"C": (cmy[..., 0], 15, (0, 174, 239)), "M": (cmy[..., 1], 75, (236, 0, 140)),
            "Y": (cmy[..., 2], 0, (255, 242, 0)), "K": (k, 45, (35, 31, 32))}

def screen(cov, angle_deg, cell):
    """1-bit dot screen of coverage map cov (0..1), at output size * SS."""
    h, w = cov.shape; W, H = w * SS, h * SS
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    th = np.radians(angle_deg); u = np.array([np.cos(th), np.sin(th)]); v = np.array([-np.sin(th), np.cos(th)])
    c = cell * SS; n = int(np.hypot(W, H) / c) + 2
    centre = np.array([W / 2, H / 2])
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            p = centre + (i * u + j * v) * c
            if not (-c <= p[0] < W + c and -c <= p[1] < H + c): continue
            sx, sy = int(np.clip(p[0] / SS, 0, w - 1)), int(np.clip(p[1] / SS, 0, h - 1))
            val = cov[sy, sx]
            r = c * np.sqrt(val / np.pi)                 # dot area = val * cell area (until dots touch)
            r -= 0.5                                      # PIL's ellipse box is inclusive: +1 px diameter
            if r > 0.3: d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
    return im

paper = Image.new("RGB", (a.size * SS, a.size * SS), (250, 247, 240))
report = {}
for name, (cov, ang, ink) in channels.items():
    dots = screen(cov, ang, a.cell)
    layer = Image.new("RGB", dots.size, (255, 255, 255)); layer.paste(ink, mask=dots)
    paper = ImageChops.multiply(paper, layer)
    measured = np.asarray(dots, np.float64).mean() / 255
    report[name] = (round(float(cov.mean()), 3), round(float(measured), 3))
out = paper.resize((a.size * 2, a.size * 2), Image.LANCZOS)
out.save(a.out)
print({"example": "halftone_cmyk", "cell_px": a.cell, "coverage_target_vs_measured": report})
for name, (t, m) in report.items():                        # round dots overlap above ~78.5% coverage
    assert abs(t - m) < 0.02 + 0.05 * t, f"{name}: coverage {m} vs {t}"
