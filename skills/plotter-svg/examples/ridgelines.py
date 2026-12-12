#!/usr/bin/env python3
"""Stacked ridgelines ("Unknown Pleasures" style) with horizon-buffer hidden-line removal.

python3 ridgelines.py --seed 2 --out ridgelines.svg
A plotter draws every line you give it, so a nearer ridge must *remove* the parts of farther ridges
it covers (an SVG fill would not hide anything on paper). Ridges are processed front (bottom of
page) to back; a horizon buffer keeps the highest point drawn so far at each x, and only the parts of a
ridge above it survive. Same idea as `vpype occult`, specialised to height fields.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=2)
ap.add_argument("--out", default="ridgelines.svg")
ap.add_argument("--paper", default="a4")
ap.add_argument("--lines", type=int, default=64)
ap.add_argument("--amp", type=float, default=38.0, help="max peak height in mm")
a = ap.parse_args()

rng = np.random.default_rng(a.seed)
d = ps.Drawing(a.paper)
d.layer(1, "black", "#111111", 0.35)
W, H = d.width, d.height
x0, x1, ytop, ybot = W * 0.18, W * 0.82, H * 0.22, H * 0.80
xs = np.linspace(x0, x1, 500)
u = (xs - x0) / (x1 - x0)
noise = ps.make_perlin(a.seed)
env = np.exp(-((u - 0.5) / 0.16) ** 2)                  # peaks live in the middle band
horizon = np.full_like(xs, np.inf)                       # smallest y drawn so far (page y grows down)
ridges = []
for k in range(a.lines - 1, -1, -1):                     # front (bottom) to back (top)
    base = ytop + (ybot - ytop) * k / (a.lines - 1)
    n = sum(noise(xs * 0.07 * 2 ** o + k * 0.5, k * 0.23 + o * 13) / 2 ** o for o in range(3))
    bumps = np.clip(n + 0.25, 0, None) ** 1.6 + 0.04 * rng.normal(size=1)
    y = base - a.amp * env * bumps - 1.2 * env * np.abs(noise(xs * 0.9, k * 3.1))
    vis = y < horizon - 1e-6
    horizon = np.minimum(horizon, y)
    edges = np.diff(np.concatenate([[0], vis.astype(np.int8), [0]]))
    for s, e in zip(np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0]):
        if e - s >= 2:
            ridges.append(np.stack([xs[s:e], y[s:e]], 1))
rng.shuffle(ridges)                                      # pretend the generator emitted them unordered
d.add_many([ps.simplify(r, 0.02) for r in ridges], layer=1)

res = d.save(a.out)
print(json.dumps(res))
