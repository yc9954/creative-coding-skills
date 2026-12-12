#!/usr/bin/env python3
"""Rasterize an SVG to PNG on a solid background (cairosvg). Usage: svg2png.py in.svg out.png [width_px] [bg]"""
import sys
import cairosvg
from PIL import Image
import io

src, dst = sys.argv[1], sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
bg = sys.argv[4] if len(sys.argv) > 4 else '#ffffff'
png = cairosvg.svg2png(url=src, output_width=width)
im = Image.open(io.BytesIO(png)).convert('RGBA')
pad = width // 25                                  # margin so edge strokes are not clipped
out = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), bg)
out.alpha_composite(im, (pad, pad))
out.convert('RGB').save(dst)
print(f'rasterized {src} -> {dst} {out.size[0]}x{out.size[1]}')
