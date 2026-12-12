#!/usr/bin/env python3
"""2D differential growth on a closed curve (after Jason Webb's morphogenesis notes): nodes are pulled toward
their neighbours' midpoint (attraction + alignment), pushed apart by nearby nodes (repulsion), long
edges are subdivided, and random edges are split to inject growth -> the loop buckles into
brain-coral folds.  Snapshots over time are filled from newest to oldest -> topographic growth rings.
Repulsion uses a numpy uniform-grid spatial hash, so thousands of nodes stay fast.
python3 differential_growth.py --seed 12 --out growth.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw


def neighbour_pairs(P, R, cap=10):
    """Uniform-grid spatial hash in numpy: for every node, up to `cap` candidates from each of the 9
    surrounding cells of size R.  Returns (i, j) index arrays of candidate pairs (O(N), no python loop)."""
    c = np.floor(P / R).astype(np.int64)
    key = c[:, 0] * 1_000_003 + c[:, 1]
    order = np.argsort(key)
    skey = key[order]
    I, J = [], []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            k = (c[:, 0] + dx) * 1_000_003 + (c[:, 1] + dy)
            lo, hi = np.searchsorted(skey, k, "left"), np.searchsorted(skey, k, "right")
            cand = lo[:, None] + np.arange(cap)[None]
            ok = cand < hi[:, None]
            I.append(np.repeat(np.arange(len(P)), cap)[ok.ravel()])
            J.append(order[np.minimum(cand, len(P) - 1)][ok])
    I, J = np.concatenate(I), np.concatenate(J)
    keep = I != J
    return I[keep], J[keep]


def step(P, rng, R, max_edge, grow_p):
    prev, nxt = np.roll(P, 1, 0), np.roll(P, -1, 0)
    attract = (prev + nxt) / 2 - P                                    # attraction + alignment
    I, J = neighbour_pairs(P, R)
    D = P[I] - P[J]
    d = np.sqrt((D ** 2).sum(1)) + 1e-9
    w = np.clip((R - d) / R, 0, None) / d
    repel = np.zeros_like(P)
    np.add.at(repel, I, D * w[:, None])                               # sum pushes per node
    move = 0.35 * attract + 0.25 * repel
    m = np.linalg.norm(move, axis=1, keepdims=True)
    P = P + move * np.minimum(1, 0.4 / (m + 1e-9))                    # clamp speed: keeps it stable
    # adaptive subdivision + random growth: insert a midpoint after node i
    e = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)
    split = (e > max_edge) | (rng.random(len(P)) < grow_p)
    if split.any():
        mids = (P + np.roll(P, -1, 0)) / 2
        out = np.empty((len(P) + split.sum(), 2))
        idx = np.arange(len(P)) + np.concatenate([[0], np.cumsum(split)[:-1]])
        out[idx] = P
        out[idx[split] + 1] = mids[split]
        P = out
    return P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=12)
    ap.add_argument("--out", default="differential_growth.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--max-nodes", type=int, default=6000)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    R, max_edge = 4.0, 1.6                               # repulsion radius > max edge length (important)
    th = np.linspace(0, 2 * np.pi, 100, endpoint=False)
    P = np.stack([np.cos(th), np.sin(th)], 1) * 20 + rng.normal(0, 0.3, (100, 2))
    snaps, it = [], 0
    while len(P) < a.max_nodes and it < 3000:
        P = step(P, rng, R, max_edge, grow_p=0.003)
        it += 1
        if it % 25 == 0:
            snaps.append(P.copy())
    snaps.append(P.copy())

    S = 2
    W = a.size * S
    allp = np.concatenate(snaps)
    lo, hi = allp.min(0), allp.max(0)
    sc = W * 0.84 / (hi - lo).max()
    off = W / 2 - (lo + hi) / 2 * sc
    img = Image.new("RGB", (W, W), (245, 239, 226))
    dr = ImageDraw.Draw(img)
    inner, outer = np.array([244, 197, 120]), np.array([34, 48, 78])   # young core warm, old rim dark
    for k in range(len(snaps) - 1, -1, -1):              # newest (largest) first, older rings on top
        t = k / max(len(snaps) - 1, 1)
        col = tuple(int(c) for c in inner + (outer - inner) * t)
        pts = [tuple(p) for p in snaps[k] * sc + off]
        dr.polygon(pts, fill=col, outline=(245, 239, 226), width=S)
    img.resize((a.size, a.size), Image.LANCZOS).save(a.out)
    print(f"{it} steps, {len(P)} nodes, {len(snaps)} rings -> wrote {a.out}")


if __name__ == "__main__":
    main()
