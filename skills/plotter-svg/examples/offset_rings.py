#!/usr/bin/env python3
"""Concentric, noise-wobbled rings around three offset centres -- one pen per layer (CMY-style overprint).

python3 offset_rings.py --seed 11 --out offset_rings.svg
Three ring families overlap and make moire where they cross. Each family is its own Inkscape layer
("1 cyan", "2 magenta", "3 yellow"), so AxiDraw / NextDraw plot them in order and pause for a pen
change, and vpype keeps them apart (`--attr stroke` / layer ids). Rings are clipped to a circular
window; draw lighter inks first so darker ones are not smeared.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=11)
ap.add_argument("--out", default="offset_rings.svg")
ap.add_argument("--paper", default="a4")
ap.add_argument("--gap", type=float, default=2.6, help="ring spacing in mm")
a = ap.parse_args()

rng = np.random.default_rng(a.seed)
d = ps.Drawing(a.paper)
pens = [(1, "yellow", "#e9b308"), (2, "magenta", "#d6336c"), (3, "cyan", "#1c7ed6")]
W, H = d.width, d.height
wx, wy, wr = W / 2, H / 2, W * 0.40                       # circular window
noise = ps.make_perlin(a.seed)
inside = lambda x, y: (x - wx) ** 2 + (y - wy) ** 2 < wr * wr  # noqa: E731

for n, (lid, name, color) in enumerate(pens):
    d.layer(lid, name, color, 0.4)
    ang = 2 * math.pi * n / 3 + rng.uniform(-0.4, 0.4)
    cx, cy = wx + wr * 0.42 * math.cos(ang), wy + wr * 0.42 * math.sin(ang)
    t = np.linspace(0, 2 * np.pi, 721)
    for k, r in enumerate(np.arange(a.gap, wr * 0.98, a.gap)):
        wob = 1 + 0.10 * noise(np.cos(t) * 1.3 + n * 7, np.sin(t) * 1.3 + r * 0.02)   # seamless in t
        ring = np.stack([cx + r * wob * np.cos(t), cy + r * wob * np.sin(t)], 1)
        ring[-1] = ring[0]
        if np.all(inside(ring[:, 0], ring[:, 1])):
            d.add(ring, layer=lid)
        else:
            for piece in ps.clip_polyline(ring, inside, step=0.5):
                d.add(ps.simplify(piece, 0.01), layer=lid)
    order = rng.permutation(len(d.layers[lid]["paths"]))      # generation order is rarely plot order
    d.layers[lid]["paths"] = [d.layers[lid]["paths"][i] for i in order]
d.layer(4, "black frame", "#111111", 0.5)
d.add(ps.circle(wx, wy, wr + 2.5), layer=4)

res = d.save(a.out)
print(json.dumps(res))
