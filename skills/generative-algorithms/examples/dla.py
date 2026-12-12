#!/usr/bin/env python3
"""Diffusion-limited aggregation: random walkers stick when they touch the cluster -> Brownian tree.
Thousands of walkers move at once (numpy), spawn just outside the cluster radius and respawn if they
stray too far.  Particles are coloured by attachment order.  python3 dla.py --seed 2 --out dla.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--out", default="dla.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--grid", type=int, default=600)
    ap.add_argument("--particles", type=int, default=20000)
    ap.add_argument("--walkers", type=int, default=800)
    ap.add_argument("--stickiness", type=float, default=0.6, help="<1 gives denser, furrier branches")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    n = a.grid
    c = n // 2
    cluster = np.zeros((n, n), bool)
    near = np.zeros((n, n), bool)          # cluster dilated by one cell (8-neighbourhood)
    order, parent = [], []                  # (x, y) in attachment order + index of the cell it stuck to
    index = {}

    def add(x, y):
        p = -1
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            if (x + dx, y + dy) in index:
                p = index[(x + dx, y + dy)]
                break
        index[(x, y)] = len(order)
        parent.append(p)
        cluster[y, x] = True
        near[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2] = True
        order.append((x, y))

    add(c, c)
    rmax = 1.0

    def spawn(m):
        th = rng.uniform(0, 2 * np.pi, m)
        r = rmax + 6
        return (c + r * np.cos(th)).astype(int), (c + r * np.sin(th)).astype(int)

    wx, wy = spawn(a.walkers)
    moves = np.array([[1, 0], [-1, 0], [0, 1], [0, -1]])
    while len(order) < a.particles and rmax < n / 2 - 12:
        # keep walker density low: too many walkers at once fills the core solid (not diffusion-limited)
        k = min(a.walkers, int(4 + 2.5 * rmax))
        if wx.size < k:
            sx, sy = spawn(k - wx.size)
            wx, wy = np.concatenate([wx, sx]), np.concatenate([wy, sy])
        wx, wy = wx[:k], wy[:k]
        d = moves[rng.integers(0, 4, wx.size)]
        wx = np.clip(wx + d[:, 0], 0, n - 1)
        wy = np.clip(wy + d[:, 1], 0, n - 1)
        hit = near[wy, wx] & ~cluster[wy, wx] & (rng.random(wx.size) < a.stickiness)
        for x, y in zip(wx[hit], wy[hit]):
            if not cluster[y, x]:
                add(int(x), int(y))
                rmax = max(rmax, np.hypot(x - c, y - c))
        far = hit | (np.hypot(wx - c, wy - c) > rmax + 20)   # stuck or lost walkers respawn
        if far.any():
            wx[far], wy[far] = spawn(int(far.sum()))

    S = 2
    W = a.size * S
    img = Image.new("RGB", (W, W), (14, 16, 24))
    dr = ImageDraw.Draw(img)
    pts = np.array(order, float)
    lo, hi = pts.min(0), pts.max(0)
    scale = W * 0.86 / (hi - lo).max()                     # fit bounding box, then centre it
    P = (pts - (lo + hi) / 2) * scale + W / 2
    t = np.arange(len(pts)) / max(len(pts) - 1, 1)
    # cosine palette (IQ): a + b*cos(2*pi*(c*t + d))
    pal = 0.5 + 0.5 * np.cos(2 * np.pi * (0.75 * t[:, None] + np.array([0.0, 0.10, 0.20])))
    pal = ((0.15 + 0.85 * pal) * 255).astype(int)
    r = scale * 0.45
    for i in range(len(P)):
        col = tuple(pal[i])
        if parent[i] >= 0:                                  # bond to the cell it stuck to
            dr.line([tuple(P[i]), tuple(P[parent[i]])], fill=col, width=max(1, int(r * 1.4)))
        X, Y = P[i]
        dr.ellipse([X - r, Y - r, X + r, Y + r], fill=col)
    img.resize((a.size, a.size), Image.LANCZOS).save(a.out)
    print(f"{len(order)} particles, radius {rmax:.0f} cells -> wrote {a.out}")


if __name__ == "__main__":
    main()
