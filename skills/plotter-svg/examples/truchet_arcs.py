#!/usr/bin/env python3
"""Smith/Truchet quarter-circle tiles as nested arcs -- per-tile pieces merge into long continuous strands.

python3 truchet_arcs.py --seed 5 --out truchet_arcs.svg
Each tile draws `--strands` concentric arcs around two opposite corners. Arcs from neighbouring tiles
meet end-to-end, so `merge` (like `vpype linemerge`) fuses thousands of short arcs into a few hundred
closed and open strands: far fewer pen lifts, no visible joints, no double-inking at tile seams.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=5)
ap.add_argument("--out", default="truchet_arcs.svg")
ap.add_argument("--paper", default="a4")
ap.add_argument("--tile", type=float, default=12.0, help="tile size in mm")
ap.add_argument("--strands", type=int, default=4)
a = ap.parse_args()

rng = np.random.default_rng(a.seed)
d = ps.Drawing(a.paper)
d.layer(1, "ink", "#14213d", 0.35)
d.layer(2, "accent", "#e76f51", 0.5)
W, H, T = d.width, d.height, a.tile
cols, rows = int((W - 30) // T), int((H - 30) // T)
x0, y0 = (W - cols * T) / 2, (H - rows * T) / 2
# radii symmetric about T/2 (r and T - r both present) so strands meet across every tile edge
# whatever the neighbour's orientation; max radius < T*sqrt(2)/2 so the two corners never cross
g = T / (2 * a.strands + 1)
radii = [T / 2 + (k - (a.strands - 1) / 2) * g for k in range(a.strands)]
noise = ps.make_perlin(a.seed)
pieces = []
for i in range(cols):
    for j in range(rows):
        x, y = x0 + i * T, y0 + j * T
        flip = noise(i * 0.18, j * 0.18) + rng.normal(0, 0.35) > 0
        corners = [((x, y), 0.0), ((x + T, y + T), math.pi)] if flip else [((x + T, y), math.pi / 2), ((x, y + T), -math.pi / 2)]
        for (cx, cy), a0 in corners:
            for r in radii:
                pieces.append(ps.arc(cx, cy, r, a0, a0 + math.pi / 2, segments=12))

# frame and an accent: the strands passing through a random disc go to pen 2
fx, fy, fr = rng.uniform(W * 0.3, W * 0.7), rng.uniform(H * 0.3, H * 0.7), min(W, H) * 0.22
strands = ps.merge(pieces, tol=0.02)
for s in strands:
    c = s.mean(axis=0)
    d.add(s, layer=2 if math.hypot(c[0] - fx, c[1] - fy) < fr and len(s) < 400 else 1)
frame = ps.rect(x0, y0, cols * T, rows * T)
d.add(frame, layer=1)

# report the honest "before": the raw per-tile arcs in generation order
raw = ps.stats(pieces + [frame])
res = d.save(a.out)
res["before"] = {**raw, "note": "raw per-tile arcs + frame, before merge"}
res["penup_saved_pct"] = round(100 * (1 - res["after"]["penup_mm"] / raw["penup_mm"]), 1)
print(json.dumps(res))
