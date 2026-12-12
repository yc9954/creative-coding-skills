#!/usr/bin/env python3
"""Tile every PNG in <outdir> (not seq/) into <outdir>/contact-sheet.png with captions."""
import sys, glob, os
from PIL import Image, ImageDraw
out = sys.argv[1]
files = [f for f in sorted(glob.glob(os.path.join(out, '*.png'))) if not f.endswith('contact-sheet.png')]
W, H, cols, cap = 320, 200, 4, 18
rows = (len(files) + cols - 1) // cols
sheet = Image.new('RGB', (W * cols, (H + cap) * rows), (20, 20, 24))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    x, y = (i % cols) * W, (i // cols) * (H + cap)
    im = Image.open(f).convert('RGB'); im.thumbnail((W, H))
    sheet.paste(im, (x + (W - im.width) // 2, y))
    d.text((x + 6, y + H + 3), os.path.basename(f)[:-4], fill=(220, 220, 225))
sheet.save(os.path.join(out, 'contact-sheet.png'))
print(f"contact sheet: {len(files)} images -> {os.path.join(out, 'contact-sheet.png')}")
