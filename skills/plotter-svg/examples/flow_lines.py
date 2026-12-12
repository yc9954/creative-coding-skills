#!/usr/bin/env python3
"""Flow-field streamlines for a pen plotter: evenly spaced, non-touching lines, two pens.

python3 flow_lines.py --seed 7 --out flow_lines.svg
Lines are traced through a Perlin angle field from shuffled seed points; an occupancy grid keeps every
line `--sep` mm from the others (Jobard-Lefer style). Seeds are visited in random order, so the raw
plot order is chaotic -- the optimizer then removes most pen-up travel.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--out", default="flow_lines.svg")
ap.add_argument("--paper", default="a4")
ap.add_argument("--margin", type=float, default=18.0)
ap.add_argument("--sep", type=float, default=1.6, help="min distance between lines, mm (>= pen width x 3)")
ap.add_argument("--step", type=float, default=0.4)
a = ap.parse_args()

rng = np.random.default_rng(a.seed)
d = ps.Drawing(a.paper)
d.layer(1, "black", "#1b1b1b", 0.35)
d.layer(2, "red", "#c8341f", 0.35)
W, H, m = d.width, d.height, a.margin
noise = ps.make_perlin(a.seed)
zone = ps.make_perlin(a.seed + 99)
S = 1 / 70.0  # field scale: one noise unit = 70 mm

def angle(x, y):
    return noise(x * S, y * S) * math.pi * 1.4 + 0.25 * noise(x * S * 4, y * S * 4)

cell = a.sep / 2
gw, gh = int(W / cell) + 1, int(H / cell) + 1
occ = np.full((gw, gh), -1, np.int32)           # id of the line occupying each cell

def free(x, y, lid):
    i, j = int(x / cell), int(y / cell)
    r = 2
    blk = occ[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1]
    return not np.any((blk >= 0) & (blk != lid))

def trace(x, y, lid, sign):
    pts = []
    for _ in range(1500):
        if not (m <= x <= W - m and m <= y <= H - m) or not free(x, y, lid):
            break
        pts.append((x, y))
        t = angle(x, y)
        x, y = x + sign * a.step * math.cos(t), y + sign * a.step * math.sin(t)
        if len(pts) > 30 and math.hypot(x - pts[0][0], y - pts[0][1]) < a.step:  # closed orbit
            break
    return pts

seeds = rng.uniform((m, m), (W - m, H - m), (9000, 2))
lid = 0
for sx, sy in seeds:
    if not free(sx, sy, -2):
        continue
    back = trace(sx, sy, lid, -1)[::-1]
    fwd = trace(sx, sy, lid, +1)
    line = np.array(back[:-1] + fwd) if back else np.array(fwd)
    if len(line) < 2 or ps.length(line) < 6:
        continue
    for x, y in line:                            # commit only finished lines
        occ[int(x / cell), int(y / cell)] = lid
    line = ps.simplify(line, 0.02)
    z = zone(line[:, 0].mean() * S * 0.6, line[:, 1].mean() * S * 0.6)
    d.add(line, layer=2 if z > 0.28 else 1)
    lid += 1

res = d.save(a.out, simplify_tol=0.0)
print(json.dumps(res))
