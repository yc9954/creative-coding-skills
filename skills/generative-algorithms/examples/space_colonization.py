#!/usr/bin/env python3
"""Space colonization (Runions et al., open venation): attractors fill a crown shape; every
attractor pulls its nearest node within the attraction distance; each pulled node grows one segment
toward the mean direction; attractors within the kill distance are removed.  Nearest-node data is
updated incrementally (only new nodes are tested), so it stays fast in numpy.  Branch thickness uses
the pipe model.  python3 space_colonization.py --seed 3 --out tree.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--out", default="space_colonization.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--attractors", type=int, default=3000)
    ap.add_argument("--seg", type=float, default=6.0, help="segment length (px at 1000 px)")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    n = a.size
    seg, attract_d, kill_d = a.seg, a.seg * 9, a.seg * 1.8     # kill < attract; ratios matter more than values

    # crown: union of a few random blobs above the trunk (asymmetry looks more natural)
    pts = []
    centers = [(n * 0.5 + rng.normal(0, n * 0.12), n * 0.38 + rng.normal(0, n * 0.06)) for _ in range(4)]
    while len(pts) < a.attractors:
        cx, cy = centers[rng.integers(len(centers))]
        r = n * 0.22 * np.sqrt(rng.random())
        th = rng.uniform(0, 2 * np.pi)
        x, y = cx + r * np.cos(th) * 1.3, cy + r * np.sin(th) * 0.8
        if 0.05 * n < x < 0.95 * n and 0.06 * n < y < 0.7 * n:
            pts.append((x, y))
    A = np.array(pts)
    nodes = [np.array([n * 0.5, n * 0.93])]
    parent = [-1]
    near_d = np.hypot(*(A - nodes[0]).T)                   # per-attractor nearest node distance + index
    near_i = np.zeros(len(A), int)
    alive = np.ones(len(A), bool)
    new_from = 0
    for _ in range(2000):
        if new_from < len(nodes):                          # incremental nearest-node update
            Nn = np.array(nodes[new_from:])
            d = np.hypot(A[:, None, 0] - Nn[None, :, 0], A[:, None, 1] - Nn[None, :, 1])
            j = d.argmin(1)
            better = d[np.arange(len(A)), j] < near_d
            near_d[better] = d[np.arange(len(A)), j][better]
            near_i[better] = j[better] + new_from
            new_from = len(nodes)
        alive &= near_d > kill_d                           # kill reached attractors
        act = alive & (near_d < attract_d)
        if not alive.any():
            break
        if not act.any():                                  # nothing in range yet: grow the trunk upward
            last = len(nodes) - 1
            nodes.append(nodes[last] + np.array([rng.normal(0, 0.15), -1.0]) * seg)
            parent.append(last)
            continue
        dirs = A[act] - np.array(nodes)[near_i[act]]
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        acc = np.zeros((len(nodes), 2))
        np.add.at(acc, near_i[act], dirs)
        grown = 0
        for i in np.nonzero(np.linalg.norm(acc, axis=1) > 1e-6)[0]:
            v = acc[i] / np.linalg.norm(acc[i]) + rng.normal(0, 0.08, 2)
            nodes.append(nodes[i] + v / np.linalg.norm(v) * seg)
            parent.append(i)
            grown += 1
        if grown == 0:
            break

    N = np.array(nodes)
    load = np.ones(len(N))                                 # pipe model: thickness ~ sqrt(#supported tips)
    for i in range(len(N) - 1, 0, -1):
        load[parent[i]] += load[i]
    thick = np.sqrt(load / load.max())
    S = 2
    img = Image.new("RGB", (n * S, n * S), (240, 233, 218))
    dr = ImageDraw.Draw(img)
    dr.ellipse([n * S * 0.62, n * S * 0.12, n * S * 0.82, n * S * 0.32], fill=(214, 77, 61))   # red sun
    ink = (28, 26, 30)
    for i in range(1, len(N)):
        w = S * (0.8 + 26 * thick[i] ** 1.2)
        p, q = N[parent[i]] * S, N[i] * S
        dr.line([tuple(p), tuple(q)], fill=ink, width=int(w))
        if w > 4:
            r = w / 2
            dr.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=ink)
    has_child = np.zeros(len(N), bool)
    has_child[[p for p in parent if p >= 0]] = True
    for i in np.nonzero(~has_child)[0]:                    # blossoms at tips
        if rng.random() < 0.5:
            r = S * rng.uniform(2, 5)
            x, y = N[i] * S
            dr.ellipse([x - r, y - r, x + r, y + r], fill=(222, 98, 104) if rng.random() < .8 else (247, 214, 190))
    dr.rectangle([0, int(n * S * 0.93), n * S, n * S], fill=ink)
    img.resize((n, n), Image.LANCZOS).save(a.out)
    print(f"{len(N)} nodes, {int(alive.sum())} attractors left -> wrote {a.out}")


if __name__ == "__main__":
    main()
