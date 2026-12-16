#!/usr/bin/env python3
"""Flat-field + threshold before OCR, for light text on textured paper.

usage: flatten.py in.png out.png [--ratio 0.96]
Divides the median-filtered image by a heavily blurred copy (the paper's own brightness), so paper
becomes ~1.0 everywhere and ink becomes its ratio to the paper, then marks everything darker than
`ratio` as black. Tesseract's own global Otsu threshold drops words whose ink is close to the paper;
this keeps them (measured in check_ocr.py).
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

ratio = float(sys.argv[sys.argv.index("--ratio") + 1]) if "--ratio" in sys.argv else 0.96
g = Image.open(sys.argv[1]).convert("L")
a = np.asarray(g.filter(ImageFilter.MedianFilter(5)), dtype=np.float32)
bg = np.asarray(g.filter(ImageFilter.GaussianBlur(30)), dtype=np.float32)
r = a / np.maximum(bg, 1)
Image.fromarray(np.where(r < ratio, 0, 255).astype(np.uint8)).save(sys.argv[2])
