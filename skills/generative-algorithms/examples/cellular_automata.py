#!/usr/bin/env python3
"""Three cellular automata on numpy grids (toroidal):
  cyclic     : N states; a cell advances to state+1 if >= threshold neighbours already have it
               -> debris, then droplets, then self-organising spiral 'demons' (Griffeath).
               Classic: 14 states, threshold 1, von Neumann neighbourhood, ~1000+ steps.
  life       : Conway B3/S23; rendered as a heat-map of how long ago each cell was alive.
  elementary : Wolfram 1D rule (30, 90, 110 ...) unrolled top-to-bottom.
python3 cellular_automata.py --mode cyclic --seed 1 --out ca.png"""
import argparse
import numpy as np
from PIL import Image


MOORE = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]
VON_NEUMANN = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def neighbours_equal(G, target, hood):
    """How many neighbours (in `hood`) have value equal to target[y, x]."""
    c = np.zeros(G.shape, np.int8)
    for dx, dy in hood:
        c += np.roll(np.roll(G, dy, 0), dx, 1) == target
    return c


def cyclic(n, steps, states, threshold, rng, hood=VON_NEUMANN):
    G = rng.integers(0, states, (n, n))
    for _ in range(steps):
        nxt = (G + 1) % states
        G = np.where(neighbours_equal(G, nxt, hood) >= threshold, nxt, G)
    return G / states


def life(n, steps, rng):
    G = rng.random((n, n)) < 0.32
    last = np.full((n, n), -10**6)
    for t in range(steps):
        cnt = sum(np.roll(np.roll(G, dy, 0), dx, 1).astype(np.int8)
                  for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy)
        G = (cnt == 3) | (G & (cnt == 2))
        last[G] = t
    age = steps - 1 - last
    return np.where(age < 10**5, np.exp(-age / 60.0), 0.0)        # 1 = alive now, fades with time


def elementary(n, rule, rng, random_init=False):
    table = np.array([(rule >> i) & 1 for i in range(8)], np.uint8)
    row = rng.integers(0, 2, n).astype(np.uint8) if random_init else np.zeros(n, np.uint8)
    if not random_init:
        row[n // 2] = 1
    out = np.empty((n, n), np.uint8)
    for y in range(n):
        out[y] = row
        row = table[(np.roll(row, 1) << 2) | (row << 1) | np.roll(row, -1)]
    return out.astype(float)


def palette(t, c, d):
    """IQ cosine palette with a = b = 0.5."""
    return 0.5 + 0.5 * np.cos(2 * np.pi * (np.asarray(c) * t[..., None] + np.asarray(d)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="cellular_automata.png")
    ap.add_argument("--mode", choices=["cyclic", "life", "elementary"], default="cyclic")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--cells", type=int, default=250)
    ap.add_argument("--rule", type=int, default=30)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    if a.mode == "cyclic":
        v = cyclic(a.cells, 1200, states=14, threshold=1, rng=rng)
        col = palette(v, [1.0, 1.0, 1.0], [0.00, 0.10, 0.20])     # c = 1 -> palette wraps seamlessly
    elif a.mode == "life":
        v = life(a.cells, 400, rng)
        col = np.clip(palette(v * 0.55 + 0.55, [1.0, 1.0, 0.5], [0.80, 0.90, 0.30]) * v[..., None] ** 0.6, 0, 1)
        col = col * 0.92 + np.array([0.04, 0.04, 0.07]) * (1 - v[..., None])
    else:
        v = elementary(a.cells, a.rule, rng)
        col = np.where(v[..., None] > 0, [0.12, 0.13, 0.20], [0.95, 0.91, 0.84])
        col = col + (v[..., None] > 0) * np.linspace(0, 0.5, a.cells)[:, None, None] * [0.75, 0.25, 0.1]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
    img.resize((a.size, a.size), Image.NEAREST).save(a.out)     # crisp cells
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
