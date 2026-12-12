#!/usr/bin/env python3
"""Text-free geometric piece: a grid of nested, progressively disordered squares (after Vera Molnar's
"(Des)Ordres" idea), with a few bands hatched in a second pen.

python3 geometric_grid.py --seed 4 --out geometric_grid.svg
Disorder grows with distance from a focus cell. Every square is a closed path, so re-looping
(start each closed path at the vertex nearest the pen) helps the optimizer; hatched cells use
`hatch_polygon` with an outer and an inner square (even-odd rule leaves the hole empty).
Generated in raster order already, so the optimizer saves less here than on shuffled input.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=4)
ap.add_argument("--out", default="geometric_grid.svg")
ap.add_argument("--paper", default="a4")
ap.add_argument("--cols", type=int, default=7)
ap.add_argument("--nest", type=int, default=9, help="squares per cell")
a = ap.parse_args()

rng = np.random.default_rng(a.seed)
d = ps.Drawing(a.paper)
d.layer(1, "black", "#1d1d1b", 0.3)
d.layer(2, "red", "#d1495b", 0.3)
W, H = d.width, d.height
cell = (W - 40) / a.cols
rows = int((H - 40) // cell)
ox, oy = (W - a.cols * cell) / 2, (H - rows * cell) / 2
fi, fj = rng.integers(1, a.cols - 1), rng.integers(1, rows - 1)
maxd = math.hypot(a.cols, rows)

for i in range(a.cols):
    for j in range(rows):
        cx, cy = ox + (i + 0.5) * cell, oy + (j + 0.5) * cell
        chaos = (math.hypot(i - fi, j - fj) / maxd) ** 1.3 * 1.6
        squares = {}
        for k in range(a.nest):
            if rng.random() < 0.12 * chaos:                    # some squares go missing
                continue
            s = cell * 0.46 * (1 - k / a.nest)
            jit = rng.normal(0, chaos * s * 0.07, (4, 2))       # jitter relative to size
            sq = np.array([[-s, -s], [s, -s], [s, s], [-s, s]]) + jit + (cx, cy)
            sq = ps.rotate(sq, rng.normal(0, 0.06 * chaos), cx, cy)
            sq = np.vstack([sq, sq[:1]])
            d.add(sq, layer=1)
            squares[k] = sq
        if (i == fi and j == fj) or rng.random() < 0.08:          # hatch a band between two squares
            ks = sorted(squares)
            if len(ks) >= 4:
                outer, hole = squares[ks[1]], squares[ks[len(ks) // 2]]
                ang = math.pi / 4 * (1 if (i + j) % 2 else -1)
                d.add_many(ps.hatch_polygon([outer, hole], 0.7, ang), layer=2)  # even-odd: hole stays empty

res = d.save(a.out)
print(json.dumps(res))
