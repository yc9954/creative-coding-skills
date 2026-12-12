#!/usr/bin/env python3
"""Clifford / De Jong strange attractors rendered as density maps: iterate millions of points (many
orbits in parallel with numpy), histogram them, then log tone-map -- plotting points directly saturates.
  Clifford: x' = sin(a y) + c cos(a x),  y' = sin(b x) + d cos(b y)
  De Jong : x' = sin(a y) - cos(b x),    y' = sin(c x) - cos(d y)
python3 strange_attractor.py --kind clifford --seed 0 --out attractor.png"""
import argparse
import numpy as np
from PIL import Image

PARAMS = {   # parameter sets from Paul Bourke's pages
    "clifford": [(-1.4, 1.6, 1.0, 0.7), (1.6, -0.6, -1.2, 1.6), (1.7, 1.7, 0.6, 1.2), (1.5, -1.8, 1.6, 0.9),
                 (-1.7, 1.3, -0.1, -1.2), (-1.7, 1.8, -1.9, -0.4), (-1.8, -2.0, -0.5, -0.9)],
    "dejong": [(1.641, 1.902, 0.316, 1.525), (0.970, -1.899, 1.381, -1.506), (1.4, -2.3, 2.4, -2.1),
               (2.01, -2.53, 1.61, -0.33), (-2.7, -0.09, -0.86, -2.2), (-0.827, -1.637, 1.659, -0.943),
               (-2.24, 0.43, -0.65, -2.43), (-2, -2, -1.2, 2), (-0.709, 1.638, 0.452, 1.740)],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0, help="picks the parameter set (seed %% count) and jitter")
    ap.add_argument("--out", default="strange_attractor.png")
    ap.add_argument("--kind", choices=PARAMS, default="clifford")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--points", type=int, default=12_000_000)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    sets = PARAMS[a.kind]
    pa, pb, pc, pd = sets[a.seed % len(sets)]
    n = a.size
    orbits = 200_000
    x, y = rng.uniform(-1, 1, orbits), rng.uniform(-1, 1, orbits)
    hist = np.zeros(n * n, np.float64)
    vel = np.zeros(n * n, np.float64)
    steps = a.points // orbits
    pts = []
    for i in range(steps + 20):
        if a.kind == "clifford":
            nx, ny = np.sin(pa * y) + pc * np.cos(pa * x), np.sin(pb * x) + pd * np.cos(pb * y)
        else:
            nx, ny = np.sin(pa * y) - np.cos(pb * x), np.sin(pc * x) - np.cos(pd * y)
        speed = np.hypot(nx - x, ny - y)
        x, y = nx, ny
        if i < 20:                                  # warm-up: let orbits fall onto the attractor
            continue
        if i == 20:                                 # fix the view from the first settled batch
            lo = np.array([x.min(), y.min()]); hi = np.array([x.max(), y.max()])
            span = (hi - lo).max() * 1.08
            mid = (lo + hi) / 2
        px = ((x - mid[0]) / span + 0.5) * (n - 1)
        py = ((y - mid[1]) / span + 0.5) * (n - 1)
        idx = py.astype(np.int64).clip(0, n - 1) * n + px.astype(np.int64).clip(0, n - 1)
        hist += np.bincount(idx, minlength=n * n)
        vel += np.bincount(idx, weights=speed, minlength=n * n)
    hist = hist.reshape(n, n)
    v = np.where(hist > 0, vel.reshape(n, n) / np.maximum(hist, 1), 0)
    dens = np.log1p(hist) / np.log1p(hist.max())            # log tone-mapping
    dens = dens ** 0.85
    vn = np.clip(v / np.percentile(v[hist > 0], 98), 0, 1)
    # colour: hue from average orbit speed (IQ cosine palette), brightness from density
    col = 0.5 + 0.5 * np.cos(2 * np.pi * (0.6 * vn[..., None] + np.array([0.55, 0.65, 0.80])))
    bg = np.array([0.04, 0.04, 0.07])
    img = bg + (col * 1.15 - bg) * dens[..., None]
    img = np.clip(img + dens[..., None] ** 4 * 0.35, 0, 1)   # glow where density is very high
    Image.fromarray((img * 255).astype(np.uint8)).save(a.out)
    print(f"{a.kind} {pa, pb, pc, pd}: {steps * orbits:,} points -> wrote {a.out}")


if __name__ == "__main__":
    main()
