#!/usr/bin/env python3
"""Flow field with particle tracing (Tyler Hobbs style): a noise angle field, evenly spaced seeds,
bidirectional tracing that stops near earlier curves (occupancy grid), and a curated palette.
python3 flow_field.py --seed 7 --out flow.png"""
import argparse
import math
import numpy as np
from PIL import Image, ImageDraw


def make_perlin(rng):
    perm = np.concatenate([rng.permutation(256)] * 2)
    ang = rng.uniform(0, 2 * np.pi, 256)
    gx, gy = np.cos(ang), np.sin(ang)

    def noise(x, y):
        xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        xf, yf = x - xi, y - yi
        xi, yi = xi & 255, yi & 255
        u, v = xf ** 3 * (xf * (xf * 6 - 15) + 10), yf ** 3 * (yf * (yf * 6 - 15) + 10)
        g = lambda ix, iy, dx, dy: gx[perm[perm[ix] + iy]] * dx + gy[perm[perm[ix] + iy]] * dy
        a = g(xi, yi, xf, yf) + u * (g(xi + 1, yi, xf - 1, yf) - g(xi, yi, xf, yf))
        b = g(xi, yi + 1, xf, yf - 1) + u * (g(xi + 1, yi + 1, xf - 1, yf - 1) - g(xi, yi + 1, xf, yf - 1))
        return (a + v * (b - a)) * 1.4
    return noise


PAPER = (242, 235, 220)
PALETTE = [((27, 42, 73), 5), ((212, 72, 47), 3), ((233, 170, 52), 2), ((38, 120, 113), 3), ((20, 20, 22), 2)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="flow_field.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--sep", type=float, default=0.009, help="min distance between curves (fraction of width)")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    noise = make_perlin(rng)
    S = 2                                  # supersample factor for anti-aliasing
    W = a.size * S
    margin = 0.08 * W

    # 1) angle field on a coarse grid that extends 50% past the canvas (Hobbs' advice)
    res = int(0.005 * W) or 1
    gw = int(2 * W / res) + 1
    gy_, gx_ = np.mgrid[0:gw, 0:gw] * res - W / 2
    freq = 1.4 / W
    angle = noise(gx_ * freq, gy_ * freq) * math.pi * 1.6 + 0.4 * noise(gx_ * freq * 4 + 50, gy_ * freq * 4)
    zone = noise(gx_ * freq * 0.8 + 100, gy_ * freq * 0.8)   # low-freq field that picks colours by region
    zone = (np.argsort(np.argsort(zone, axis=None)) / zone.size).reshape(zone.shape)  # rank -> uniform [0,1)

    def field(x, y):
        i = min(max(int((x + W / 2) / res), 0), gw - 1)
        j = min(max(int((y + W / 2) / res), 0), gw - 1)
        return angle[j, i], zone[j, i]

    # 2) occupancy grid for collision tests; cell = separation distance
    sep = a.sep * W
    cw = int(W / sep) + 1
    occ = np.zeros((cw, cw), bool)
    step = 0.0025 * W

    def trace(x, y, direction):
        pts = []
        for _ in range(400):
            if not (margin <= x <= W - margin and margin <= y <= W - margin) or occ[int(y / sep), int(x / sep)]:
                break
            pts.append((x, y))
            th, _ = field(x, y)
            x += math.cos(th) * step * direction
            y += math.sin(th) * step * direction
        return pts

    # 3) seeds on a jittered grid (cheap stand-in for Poisson-disc), visited in random order
    seeds = [(i + rng.uniform(.2, .8), j + rng.uniform(.2, .8)) for i in range(cw) for j in range(cw)]
    order = rng.permutation(len(seeds))
    img = Image.new("RGB", (W, W), PAPER)
    dr = ImageDraw.Draw(img)
    colors = [c for c, _ in PALETTE]
    weights = np.array([w for _, w in PALETTE], float); weights /= weights.sum()
    cum = np.cumsum(weights)
    for k in order:
        x, y = seeds[k][0] * sep, seeds[k][1] * sep
        line = trace(x, y, -1)[::-1][:-1] + trace(x, y, 1)
        if len(line) < 12:
            continue
        for (px, py) in line:                                  # commit after tracing (self-collision safe)
            occ[int(py / sep), int(px / sep)] = True
        _, z = field(x, y)
        t = (z + rng.normal(0, 0.08)) % 1.0                    # colour zones + a little randomness
        col = colors[int(np.searchsorted(cum, t))]
        width = max(1, int(S * (1.0 + 2.5 * min(len(line), 300) / 300)))
        dr.line(line, fill=col, width=width, joint="curve")
    img = img.resize((a.size, a.size), Image.LANCZOS)
    img.save(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
