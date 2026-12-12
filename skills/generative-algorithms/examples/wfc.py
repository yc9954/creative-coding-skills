#!/usr/bin/env python3
"""Wave Function Collapse, simple tiled model with edge sockets. Tiles are pipe pieces described by
which of their 4 edges (N,E,S,W) connect; neighbours must agree on the shared edge. Dead-end tiles
are excluded and the border is closed, so contradictions can happen -> restart (simplest recovery).
Loop: pick lowest-entropy cell -> collapse (weighted) -> propagate constraints -> repeat.
python3 wfc.py --seed 9 --out wfc.png"""
import argparse
import math
import numpy as np
from PIL import Image, ImageDraw

DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]          # N E S W as (dx, dy)
OPP = [2, 3, 0, 1]


def tileset():
    tiles, weights = [], []
    for mask in range(16):
        k = bin(mask).count("1")
        if k == 1:
            continue                                   # no dead ends
        t = tuple((mask >> d) & 1 for d in range(4))
        straight = t in ((1, 0, 1, 0), (0, 1, 0, 1))
        tiles.append(t)
        weights.append({0: 3.0, 2: 1.0 if straight else 2.2, 3: 0.12, 4: 0.10}[k])   # tune the look here
    return tiles, np.array(weights)


def run(n, tiles, w, rng):
    T = len(tiles)
    sock = np.array(tiles)                              # (T, 4)
    dom = np.ones((n, n, T), bool)
    for y in range(n):                                  # closed border: no connection leaves the grid
        for x in range(n):
            for d, (dx, dy) in enumerate(DIRS):
                if not (0 <= x + dx < n and 0 <= y + dy < n):
                    dom[y, x] &= sock[:, d] == 0
    logw = np.log(w)

    def propagate(stack):
        while stack:
            x, y = stack.pop()
            for d, (dx, dy) in enumerate(DIRS):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < n and 0 <= ny < n):
                    continue
                offered = np.unique(sock[dom[y, x], d])               # sockets this cell can present
                keep = dom[ny, nx] & np.isin(sock[:, OPP[d]], offered)
                if keep.sum() < dom[ny, nx].sum():
                    if not keep.any():
                        return False                                  # contradiction
                    dom[ny, nx] = keep
                    stack.append((nx, ny))
        return True

    if not propagate([(x, y) for y in range(n) for x in range(n)]):
        return None
    while True:
        cnt = dom.sum(2)
        if (cnt == 1).all():
            return dom.argmax(2)
        sw = dom @ w                                                     # Shannon entropy with weights
        ent = np.log(sw) - (dom @ (w * logw)) / sw
        ent = np.where(cnt > 1, ent + rng.uniform(0, 1e-3, ent.shape), np.inf)
        y, x = np.unravel_index(np.argmin(ent), ent.shape)
        p = w * dom[y, x]
        t = rng.choice(T, p=p / p.sum())
        dom[y, x] = False
        dom[y, x, t] = True
        if not propagate([(x, y)]):
            return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=9)
    ap.add_argument("--out", default="wfc.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--grid", type=int, default=24)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    tiles, w = tileset()
    for attempt in range(1, 51):
        grid = run(a.grid, tiles, w, rng)
        if grid is not None:
            break
    else:
        raise SystemExit("WFC failed 50 times")
    n = a.grid
    # colour each connected pipe network (union-find over cells)
    parent = list(range(n * n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for y in range(n):
        for x in range(n):
            t = tiles[grid[y, x]]
            if t[1] and x + 1 < n:
                parent[find(y * n + x)] = find(y * n + x + 1)
            if t[2] and y + 1 < n:
                parent[find(y * n + x)] = find((y + 1) * n + x)
    pal = [(239, 71, 111), (255, 209, 102), (6, 214, 160), (17, 138, 178), (247, 140, 107)]
    comp_col = {}
    S = 2
    W = a.size * S
    m = W * 0.06
    C = (W - 2 * m) / n
    img = Image.new("RGB", (W, W), (16, 18, 26))
    dr = ImageDraw.Draw(img)
    def piece(x, y, t, col, wdt):
        cx, cy = m + (x + 0.5) * C, m + (y + 0.5) * C
        on = [d for d in range(4) if t[d]]
        if len(on) == 2 and (on[1] - on[0]) % 2 == 1:          # corner -> quarter arc around tile corner
            d0, d1 = on
            kx = cx + (DIRS[d0][0] + DIRS[d1][0]) * C / 2
            ky = cy + (DIRS[d0][1] + DIRS[d1][1]) * C / 2
            r = C / 2 + wdt / 2
            start = math.degrees(math.atan2(cy - ky, cx - kx)) - 45
            dr.arc([kx - r, ky - r, kx + r, ky + r], start, start + 90, fill=col, width=int(wdt))
            return
        for d in on:
            dx, dy = DIRS[d]
            dr.line([(cx, cy), (cx + dx * C / 2, cy + dy * C / 2)], fill=col, width=int(wdt))
        if len(on) > 2:
            r = wdt / 2
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)

    for frac, light in ((0.40, 0.0), (0.12, 0.45)):              # pipe body, then highlight stripe
        for y in range(n):
            for x in range(n):
                t = tiles[grid[y, x]]
                if any(t):
                    base = comp_col.setdefault(find(y * n + x), pal[int(rng.integers(len(pal)))])
                    col = tuple(int(c + (255 - c) * light) for c in base)
                    piece(x, y, t, col, C * frac)
    img.resize((a.size, a.size), Image.LANCZOS).save(a.out)
    print(f"solved on attempt {attempt} -> wrote {a.out}")


if __name__ == "__main__":
    main()
