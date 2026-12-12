#!/usr/bin/env python3
"""Circle packing by random placement + maximal radius: for each candidate centre the largest
radius that touches neither an existing circle nor the border is computed; candidates below a
minimum are rejected.  Sizes follow a power law (few big, many small) which reads as "natural".
python3 circle_packing.py --seed 11 --out packing.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

PALETTE = ["#264653", "#2a9d8f", "#e9c46a", "#f4a261", "#e76f51", "#f1e9da"]


def hex2rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", default="circle_packing.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--attempts", type=int, default=60000)
    ap.add_argument("--gap", type=float, default=3.0, help="min gap between circles (px)")
    ap.add_argument("--rmin", type=float, default=3.0)
    ap.add_argument("--rmax", type=float, default=150.0)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    n = a.size
    margin = 0.06 * n
    cx, cy, cr = np.empty(0), np.empty(0), np.empty(0)
    # batch candidates: test 256 at a time vectorised, accept the best one per batch (greedy, big-first)
    batch = 256
    for _ in range(a.attempts // batch):
        px = rng.uniform(margin, n - margin, batch)
        py = rng.uniform(margin, n - margin, batch)
        border = np.minimum.reduce([px - margin, n - margin - px, py - margin, n - margin - py])
        if cr.size:
            d = np.hypot(px[:, None] - cx[None], py[:, None] - cy[None]) - cr[None] - a.gap
            r = np.minimum(border, d.min(1))
        else:
            r = border
        r = np.minimum(r, a.rmax)
        # accept every candidate in the batch that is valid w.r.t. the others accepted before it
        for i in np.argsort(-r):
            if r[i] < a.rmin:
                break
            if cr.size:
                dd = np.hypot(px[i] - cx, py[i] - cy) - cr - a.gap
                ri = min(r[i], dd.min())
            else:
                ri = r[i]
            if ri >= a.rmin:
                cx, cy, cr = np.append(cx, px[i]), np.append(cy, py[i]), np.append(cr, ri)
    S = 2
    img = Image.new("RGB", (n * S, n * S), hex2rgb("#1b1b1e"))
    dr = ImageDraw.Draw(img)
    cols = [hex2rgb(h) for h in PALETTE]
    for x, y, r in zip(cx * S, cy * S, cr * S):
        # concentric rings inside big circles: detail scales with size (visual hierarchy)
        rings = max(1, int(r / (14 * S)))
        base = int(rng.integers(len(cols)))
        for k in range(rings):
            rr = r * (1 - k / rings)
            col = cols[(base + k) % len(cols)] if rings > 1 else cols[base]
            dr.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col)
    img.resize((n, n), Image.LANCZOS).save(a.out)
    print(f"{len(cr)} circles -> wrote {a.out}")


if __name__ == "__main__":
    main()
