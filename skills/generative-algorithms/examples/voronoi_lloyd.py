#!/usr/bin/env python3
"""Voronoi cells from random seeds, relaxed with Lloyd's algorithm (move each seed to its cell's
centroid, repeat) -> even, organic "stained glass".  Cells are found by brute-force nearest-seed
labelling on a pixel grid (fine up to a few thousand seeds).  python3 voronoi_lloyd.py --seed 5"""
import argparse
import numpy as np
from PIL import Image


def label(seeds, w, h, chunk=65536):
    """Index of the nearest seed for every pixel centre (exact discrete Voronoi diagram)."""
    ys, xs = np.mgrid[0:h, 0:w]
    P = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1).astype(np.float32)
    S = seeds.astype(np.float32)
    s2 = (S ** 2).sum(1)
    out = np.empty(len(P), np.int32)
    for i in range(0, len(P), chunk):      # |p-s|^2 = |p|^2 - 2 p.s + |s|^2 ; |p|^2 is constant per row
        p = P[i:i + chunk]
        out[i:i + chunk] = np.argmin(s2[None, :] - 2 * p @ S.T, axis=1)
    return out.reshape(h, w)


def lloyd(seeds, w, h, iters, density=None):
    """Move seeds to (optionally density-weighted) cell centroids. With a density map this is
    Secord's weighted Voronoi stippling: cells shrink where density is high."""
    ys, xs = np.mgrid[0:h, 0:w]
    wgt = np.ones(w * h) if density is None else density.ravel()
    for _ in range(iters):
        lab = label(seeds, w, h).ravel()
        cnt = np.bincount(lab, wgt, len(seeds))
        cx = np.bincount(lab, wgt * (xs.ravel() + 0.5), len(seeds))
        cy = np.bincount(lab, wgt * (ys.ravel() + 0.5), len(seeds))
        ok = cnt > 0
        seeds[ok] = np.stack([cx[ok] / cnt[ok], cy[ok] / cnt[ok]], 1)
    return seeds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out", default="voronoi_lloyd.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--cells", type=int, default=420)
    ap.add_argument("--iters", type=int, default=12, help="Lloyd iterations (0 = raw random Voronoi)")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    n = a.size
    # density bias: more seeds toward a focal point (composition: one area of detail, calm elsewhere)
    focus = rng.uniform(0.3, 0.7, 2) * n
    pts = rng.uniform(0, n, (a.cells * 3, 2))
    d = np.hypot(*(pts - focus).T) / n
    keep = rng.random(len(pts)) < np.exp(-d * 3.0)
    seeds = pts[keep][:a.cells].copy()
    lo = 0.25                                          # relax on a low-res grid (fast), render full-res
    m = int(n * lo)
    yy, xx = np.mgrid[0:m, 0:m] / lo
    density = 0.15 + np.exp(-np.hypot(xx - focus[0], yy - focus[1]) / n * 6.0)
    seeds = lloyd(seeds * lo, m, m, a.iters, density) / lo

    lab = label(seeds, n, n)
    # palette chosen by smooth position-based value + jitter -> colour regions, not confetti
    pal = np.array([[38, 70, 83], [42, 157, 143], [233, 196, 106], [244, 162, 97], [231, 111, 81],
                    [240, 234, 214]], float)
    v = (np.sin(seeds[:, 0] / n * 3.1 + 1.3) + np.cos(seeds[:, 1] / n * 2.3)) * 0.25 + 0.5
    idx = np.clip((v + rng.normal(0, 0.12, len(seeds))) * len(pal), 0, len(pal) - 1).astype(int)
    cols = pal[idx] * rng.uniform(0.9, 1.08, (len(seeds), 1))
    img = cols[lab]
    # cell borders = pixels whose right/down neighbour belongs to another cell
    edge = np.zeros((n, n), bool)
    edge[:, :-1] |= lab[:, 1:] != lab[:, :-1]
    edge[:-1, :] |= lab[1:, :] != lab[:-1, :]
    edge = edge | np.roll(edge, 1, 0) | np.roll(edge, 1, 1)          # thicken to ~3 px
    img[edge] = [24, 26, 30]
    # radial shading from each seed: brighter centres give a soft, glassy depth
    ys, xs = np.mgrid[0:n, 0:n]
    dist = np.hypot(xs - seeds[lab, 0], ys - seeds[lab, 1])
    img *= (1.08 - 0.25 * np.clip(dist / (n / np.sqrt(len(seeds)) * 0.8), 0, 1))[..., None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(a.out)
    print(f"{len(seeds)} cells, {a.iters} Lloyd iterations -> wrote {a.out}")


if __name__ == "__main__":
    main()
