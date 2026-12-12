#!/usr/bin/env python3
"""Truchet tiling (Smith's quarter-circle variant) mixed with a 'crossing' tile. Every tile connects
the 4 edge midpoints, so any orientation choice keeps curves continuous. Bands are drawn outline-first
to read as woven tubes; each continuous strand (found with union-find over
edge-midpoint ports) gets one colour, so the eye can follow it.
python3 truchet.py --seed 6 --out truchet.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=6)
    ap.add_argument("--out", default="truchet.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--tiles", type=int, default=14, help="tiles per row")
    ap.add_argument("--cross", type=float, default=0.12, help="probability of a crossing tile")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    S = 2
    W = a.size * S
    m = int(W * 0.06)
    T = (W - 2 * m) / a.tiles
    band = T * 0.30
    outline = max(2, int(T * 0.05))
    bg, ink = (243, 236, 223), (30, 30, 36)
    img = Image.new("RGB", (W, W), bg)
    dr = ImageDraw.Draw(img)

    def arc(cx, cy, start, col):
        """Quarter circle of radius T/2 around a tile corner, as an outlined band."""
        for w, c in ((band + 2 * outline, ink), (band, col)):
            r = T / 2 + w / 2
            dr.arc([cx - r, cy - r, cx + r, cy + r], start, start + 90, fill=c, width=int(w))

    def bar(p, q, col):
        for w, c in ((band + 2 * outline, ink), (band, col)):
            dr.line([p, q], fill=c, width=int(w))

    # 1) choose tiles; each tile joins pairs of edge-midpoint "ports"
    nt = a.tiles
    H = lambda i, j: ("h", i, j)            # port on the top edge of tile (i, j)
    V = lambda i, j: ("v", i, j)            # port on the left edge of tile (i, j)
    tiles = {}
    for j in range(nt):
        for i in range(nt):
            top, bot, left, right = H(i, j), H(i, j + 1), V(i, j), V(i + 1, j)
            r = rng.random()
            if r < a.cross:
                tiles[i, j] = ("cross", [(left, right), (top, bot)][:: 1 if rng.random() < .5 else -1])
            elif r < a.cross + (1 - a.cross) / 2:
                tiles[i, j] = ("A", [(top, left), (bot, right)])
            else:
                tiles[i, j] = ("B", [(top, right), (bot, left)])
    # 2) union-find over ports -> every continuous strand gets one colour
    parent = {}

    def find(p):
        parent.setdefault(p, p)
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p
    for _, pairs in tiles.values():
        for p, q in pairs:
            parent[find(p)] = find(q)
    palette = [(233, 111, 81), (42, 157, 143), (38, 70, 83), (233, 196, 106), (244, 162, 97)]
    strand_col = {}

    def colour(port):
        root = find(port)
        if root not in strand_col:
            strand_col[root] = palette[int(rng.integers(len(palette)))]
        return strand_col[root]
    # 3) draw
    for (i, j), (kind, pairs) in tiles.items():
        x, y = m + i * T, m + j * T
        if kind == "cross":                    # first pair drawn underneath -> woven look
            for p, q in pairs:
                if p[0] == "v":
                    bar((x, y + T / 2), (x + T, y + T / 2), colour(p))
                else:
                    bar((x + T / 2, y), (x + T / 2, y + T), colour(p))
        elif kind == "A":                      # arcs around top-left and bottom-right corners
            arc(x, y, 0, colour(pairs[0][0]))
            arc(x + T, y + T, 180, colour(pairs[1][0]))
        else:                                  # arcs around top-right and bottom-left corners
            arc(x + T, y, 90, colour(pairs[0][0]))
            arc(x, y + T, 270, colour(pairs[1][0]))
    # crop overhanging outlines to a clean frame
    frame = Image.new("RGB", (W, W), bg)
    frame.paste(img.crop((m, m, W - m, W - m)), (m, m))
    ImageDraw.Draw(frame).rectangle([m, m, W - m, W - m], outline=ink, width=outline * 2)
    frame.resize((a.size, a.size), Image.LANCZOS).save(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
