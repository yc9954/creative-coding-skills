#!/usr/bin/env python3
"""Shaded sphere drawn only with strokes: tone -> layered cross-hatching, cast shadow, simple occlusion.

python3 hatched_sphere.py --seed 3 --out hatched_sphere.svg
Plotters cannot fill, so darkness = line density. Each hatch layer covers the region darker than a
threshold; darker regions collect more directions (0, 1, 2, 3 passes). The shadow's hatch skips
the sphere's disc -- the simplest form of hidden-line removal: clip what is behind a nearer shape.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--out", default="hatched_sphere.svg")
ap.add_argument("--paper", default="a4")
ap.add_argument("--spacing", type=float, default=1.0, help="hatch spacing in mm (>= 2x pen width)")
a = ap.parse_args()

rng = np.random.default_rng(a.seed)
d = ps.Drawing(a.paper)
d.layer(1, "graphite", "#222222", 0.3)
d.layer(2, "blue", "#24508f", 0.3)
W, H = d.width, d.height
m = 18.0
cx, cy, R = W / 2, H * 0.40, W * 0.28
gy = cy + R                                           # ground contact line (sphere rests on it)
horizon = cy + R * 0.25
L = np.array([-0.55, -0.62, 0.56]); L /= np.linalg.norm(L)   # light from upper left, towards viewer
grain = ps.make_perlin(a.seed)

def in_disc(x, y):
    return (x - cx) ** 2 + (y - cy) ** 2 < R * R

def tone(x, y):
    """0 = black .. 1 = white: Lambert + ambient + bounce light; noise grain breaks up band edges."""
    nx, ny = (x - cx) / R, (y - cy) / R
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    rim = 0.15 * np.clip(-(nx * L[0] + ny * L[1]), 0, 1) * (1 - nz)
    return 0.08 + 0.85 * lam ** 0.8 + rim + 0.035 * grain(x * 0.15, y * 0.15)

bbox = (cx - R, cy - R, cx + R, cy + R)
passes = [(0.82, math.radians(38)), (0.58, math.radians(-38)), (0.36, math.radians(88)), (0.18, math.radians(10))]
for level, ang in passes:
    inside = lambda x, y, lv=level: in_disc(x, y) & (tone(x, y) < lv)  # noqa: E731
    d.add_many(ps.hatch_field(inside, bbox, a.spacing, ang, step=0.25, min_len=0.6,
                              offset=rng.uniform(0, a.spacing)), layer=1)
d.add(ps.circle(cx, cy, R), layer=1)

# cast shadow on the floor, away from the light; the sphere hides the part behind it
sx, sy, sw, sh = cx + R * 0.55, gy - R * 0.06, R * 1.0, R * 0.20
def ell(x, y):
    return ((x - sx) / sw) ** 2 + ((y - sy) / sh) ** 2
sb = (sx - sw, sy - sh, sx + sw, sy + sh)
d.add_many(ps.hatch_field(lambda x, y: (ell(x, y) < 1) & ~in_disc(x, y), sb, a.spacing, 0.0, step=0.25), layer=1)
d.add_many(ps.hatch_field(lambda x, y: (ell(x, y) < 0.5) & ~in_disc(x, y), sb, a.spacing, math.radians(60), step=0.25), layer=1)

# floor: lines in perspective (spacing grows towards the viewer), hidden behind sphere and shadow
k = np.arange(0, 60)
ys = horizon + 0.8 * k ** 1.5
for y in ys[ys < H - m]:
    seg = np.array([[m, y], [W - m, y]])
    keep = lambda x, yy: ~in_disc(x, yy) & (ell(x, yy) > 1.25)  # noqa: E731
    for piece in ps.clip_polyline(seg, keep, step=0.3):
        if ps.length(piece) > 1.0:
            d.add(piece, layer=2)

res = d.save(a.out)
print(json.dumps(res))
