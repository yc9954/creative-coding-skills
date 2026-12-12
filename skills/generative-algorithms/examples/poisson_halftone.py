#!/usr/bin/env python3
"""Bridson's fast Poisson-disc sampling (SIGGRAPH 2007) used as an organic halftone screen: every
sample becomes a dot whose radius encodes the tone of a shaded sphere. Even spacing without the
grid look and without random clumps.  python3 poisson_halftone.py --seed 8 --out halftone.png"""
import argparse
import math
import numpy as np
from PIL import Image, ImageDraw


def poisson_disc(w, h, r, rng, k=30):
    """Bridson: background grid of cell r/sqrt(2) (<=1 sample per cell), active list, k annulus tries."""
    cell = r / math.sqrt(2)
    gw, gh = int(w / cell) + 1, int(h / cell) + 1
    grid = -np.ones((gh, gw), int)
    pts = [(rng.uniform(0, w), rng.uniform(0, h))]
    grid[int(pts[0][1] / cell), int(pts[0][0] / cell)] = 0
    active = [0]
    while active:
        i = active[rng.integers(len(active))]
        px, py = pts[i]
        for _ in range(k):
            ang, rad = rng.uniform(0, 2 * math.pi), r * math.sqrt(rng.uniform(1, 4))  # uniform in annulus [r, 2r]
            x, y = px + rad * math.cos(ang), py + rad * math.sin(ang)
            if not (0 <= x < w and 0 <= y < h):
                continue
            gx, gy = int(x / cell), int(y / cell)
            ok = True
            for yy in range(max(gy - 2, 0), min(gy + 3, gh)):
                for xx in range(max(gx - 2, 0), min(gx + 3, gw)):
                    j = grid[yy, xx]
                    if j >= 0 and (pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2 < r * r:
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                grid[gy, gx] = len(pts)
                active.append(len(pts))
                pts.append((x, y))
                break
        else:
            active.remove(i)                    # k failures -> retire this sample
    return np.array(pts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=8)
    ap.add_argument("--out", default="poisson_halftone.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--r", type=float, default=0.0075, help="min sample distance (fraction of width)")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    S = 2
    W = a.size * S
    r = a.r * W
    pts = poisson_disc(W, W, r, rng)

    # tone field: a lit sphere (Lambert) with a ring shadow, on a darker sky with a soft gradient
    cx, cy, R = W * 0.47, W * 0.52, W * 0.30
    L = np.array([-0.55, -0.6, 0.58]); L /= np.linalg.norm(L)
    dx, dy = (pts[:, 0] - cx) / R, (pts[:, 1] - cy) / R
    inside = dx ** 2 + dy ** 2 < 1
    nz = np.sqrt(np.clip(1 - dx ** 2 - dy ** 2, 0, 1))
    lambert = np.clip(dx * L[0] + dy * L[1] + nz * L[2], 0, 1)
    sky = 0.015 + 0.05 * pts[:, 1] / W + (rng.random(len(pts)) < 0.012) * 0.5   # faint + a few 'stars'
    tone = np.where(inside, 0.10 + 0.90 * lambert ** 0.9, sky)
    # tilted ring: an ellipse band in front of the planet's lower half
    ex, ey = (pts[:, 0] - cx) / (R * 1.75), (pts[:, 1] - cy - 0.15 * (pts[:, 0] - cx)) / (R * 0.35)
    e = ex ** 2 + ey ** 2
    ring = (e > 0.55) & (e < 1.0) & ~(inside & (ey < 0))
    tone = np.where(ring, 0.35 + 0.45 * np.abs(np.sin(e * 14)), tone)   # banded ring

    img = Image.new("RGB", (W, W), (18, 22, 40))
    dr = ImageDraw.Draw(img)
    ink = np.array([246, 226, 190])
    for (x, y), t, rg in zip(pts, tone, ring):
        rad = 0.55 * r * min(t, 1.0) ** 0.5           # dot area ~ tone
        if rad < 0.35 * S:
            continue
        col = np.array([236, 120, 92]) if rg else ink
        dr.ellipse([x - rad, y - rad, x + rad, y + rad], fill=tuple(int(c) for c in col))
    img.resize((a.size, a.size), Image.LANCZOS).save(a.out)
    print(f"{len(pts)} Poisson samples -> wrote {a.out}")


if __name__ == "__main__":
    main()
