#!/usr/bin/env python3
"""Fail (exit 1) if any image is missing or (near-)blank. Usage: check_image.py img1.png [img2.png ...]
Prints size and grayscale standard deviation for each file."""
import sys
from PIL import Image, ImageStat
bad = 0
for p in sys.argv[1:]:
    try:
        im = Image.open(p); im.load()
        sd = ImageStat.Stat(im.convert('L')).stddev[0]
        ok = sd >= 3.0
        print(f"{'OK  ' if ok else 'BLANK'} {p} {im.size[0]}x{im.size[1]} stddev={sd:.1f}")
        bad += 0 if ok else 1
    except Exception as e:  # noqa: BLE001
        print(f"FAIL {p} {e}"); bad += 1
sys.exit(1 if bad else 0)
