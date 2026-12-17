#!/usr/bin/env python3
"""Photomosaic: rebuild a target image from many small tile images.

Pipeline (each step is a function below):
  1. tile pool    -- every tile is reduced to a signature: its mean colour, or a k x k grid of mean
                     colours (k = 3 keeps rough shape: a dark-top tile goes where the cell is dark on top).
  2. cells        -- cut the target into a grid; each cell gets the same kind of signature.
  3. matching     -- cost[cell, tile] = squared distance between signatures; then pick tiles:
                       nearest     every cell takes its best tile (tiles may repeat)
                       greedy      no repeats, cells filled in an order (extreme brightness first)
                       optimal     no repeats, minimum total cost: the assignment problem, solved here
                                   with the Hungarian / shortest-augmenting-path method (no scipy needed)
  4. colour fix   -- shift each tile so its mean equals the cell mean; where a pure shift would clip,
                     shift as far as possible, then scale (Finkelstein & Range's shift-and-scale idea),
                     blended by --correct in [0, 1] (0 = raw tiles, 1 = full fix).

Tiles and the target are generated here (small generative motifs and a synthetic scene), so the example
needs no photos. To use your own: load a folder of images, crop to squares, resize to the tile size, and
pass them as `tiles` (N, t, t, 3) floats in [0, 1].

  python3 photomosaic.py --out photomosaic.png      # target, nearest, optimal + signature, corrected, zoom
  python3 photomosaic.py --selftest                 # 10 checks
  python3 photomosaic.py --target my.jpg --tiles-dir my_tiles/ --cols 40 --out mine.png
"""
import argparse
import itertools
import os
import sys
import time
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- tiles and target (generated)


def hsv(h, s, v):
    h = h % 1.0
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    return [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]


def make_tiles(n, size=16, seed=1):
    """n small generative motifs: gradients, discs, stripes, checkers, half-splits, blobs."""
    rng = np.random.default_rng(seed)
    g = (np.arange(size) + 0.5) / size
    X, Y = np.meshgrid(g, g)
    out = np.empty((n, size, size, 3))
    for k in range(n):
        c1 = np.array(hsv(rng.random(), rng.random() ** 0.7, rng.random() ** 0.8))
        c2 = np.array(hsv(rng.random(), rng.random() ** 0.7, rng.random() ** 0.8))
        kind = k % 6
        if kind == 0:                                     # linear gradient at a random angle
            a = rng.random() * 2 * np.pi
            w = ((X - 0.5) * np.cos(a) + (Y - 0.5) * np.sin(a)) / 1.42 + 0.5
        elif kind == 1:                                   # disc
            cx, cy, r = rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.7), rng.uniform(0.15, 0.45)
            w = (np.hypot(X - cx, Y - cy) < r).astype(float)
        elif kind == 2:                                   # stripes
            a, f = rng.random() * np.pi, rng.integers(2, 5)
            w = (np.sin(2 * np.pi * f * (X * np.cos(a) + Y * np.sin(a))) > 0).astype(float)
        elif kind == 3:                                   # checker
            f = rng.integers(2, 5)
            w = ((np.floor(X * f) + np.floor(Y * f)) % 2).astype(float)
        elif kind == 4:                                   # half split
            a = rng.random() * 2 * np.pi
            w = (((X - 0.5) * np.cos(a) + (Y - 0.5) * np.sin(a)) > rng.uniform(-0.3, 0.3)).astype(float)
        else:                                             # soft blob from a few Gaussians
            w = np.zeros_like(X)
            for _ in range(3):
                cx, cy, s = rng.random(), rng.random(), rng.uniform(0.1, 0.3)
                w += np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2 * s * s))
            w = np.clip(w, 0, 1)
        out[k] = c1 * (1 - w[..., None]) + c2 * w[..., None]
    return out


def make_target(w, h):
    """A synthetic scene: sky gradient, sun, two hill ridges, a lake with a reflection."""
    x = (np.arange(w) + 0.5) / w
    y = (np.arange(h) + 0.5) / h
    X, Y = np.meshgrid(x, y)
    img = np.zeros((h, w, 3))
    sky_top, sky_low = np.array([0.10, 0.12, 0.35]), np.array([0.98, 0.62, 0.35])
    t = np.clip(Y / 0.62, 0, 1)[..., None]
    img[:] = sky_top * (1 - t) + sky_low * t
    sun = np.hypot((X - 0.68) * w / h, Y - 0.40) < 0.11
    img[sun] = [1.0, 0.93, 0.62]
    ridge1 = 0.50 + 0.06 * np.sin(7 * X + 1) + 0.03 * np.sin(23 * X)
    ridge2 = 0.58 + 0.04 * np.sin(5 * X + 4) + 0.02 * np.sin(31 * X + 2)
    img[Y > ridge1] = [0.30, 0.18, 0.35]
    img[Y > ridge2] = [0.12, 0.10, 0.20]
    lake = Y > 0.72
    rows = np.clip(((2 * 0.72 - y) * h).astype(int), 0, h - 1)
    img[lake] = (0.55 * img[rows][lake] + 0.45 * np.array([0.05, 0.10, 0.25]))
    return np.clip(img, 0, 1)


# ---------------------------------------------------------------- signatures and cost


def signature(blocks, k=1):
    """blocks (N, t, t, 3) -> (N, k*k*3): mean colour of each of k x k sub-squares."""
    n, t = blocks.shape[0], blocks.shape[1]
    edges = np.linspace(0, t, k + 1).round().astype(int)
    parts = [blocks[:, edges[i]:edges[i + 1], edges[j]:edges[j + 1]].mean((1, 2))
             for i in range(k) for j in range(k)]
    return np.concatenate(parts, 1)


def cut_cells(target, cols, tile):
    h, w = target.shape[:2]
    rows = int(round(cols * h / w))
    img = np.asarray(Image.fromarray((target * 255).astype(np.uint8)).resize((cols * tile, rows * tile),
                                                                             Image.LANCZOS)) / 255.0
    cells = img.reshape(rows, tile, cols, tile, 3).transpose(0, 2, 1, 3, 4).reshape(-1, tile, tile, 3)
    return img, cells, rows


def cost_matrix(cell_sig, tile_sig):
    a2 = (cell_sig ** 2).sum(1)[:, None]
    b2 = (tile_sig ** 2).sum(1)[None, :]
    return np.maximum(a2 + b2 - 2 * cell_sig @ tile_sig.T, 0)


# ---------------------------------------------------------------- matching


def match_nearest(C):
    return C.argmin(1)


def match_greedy(C, brightness):
    """No repeats; cells far from mid-grey go first (they have the fewest good tiles)."""
    order = np.argsort(-np.abs(brightness - 0.5))
    used = np.zeros(C.shape[1], bool)
    out = np.empty(C.shape[0], int)
    for i in order:
        row = np.where(used, np.inf, C[i])
        j = int(row.argmin())
        out[i], used[j] = j, True
    return out


def match_optimal(C):
    """Minimum-cost assignment of n rows to distinct columns (n <= m): Hungarian method with
    potentials and shortest augmenting paths, O(n^2 m), inner loops vectorised with numpy."""
    n, m = C.shape
    if n > m:
        raise ValueError("need at least as many tiles as cells for a no-repeat mosaic")
    INF = np.inf
    u = np.zeros(n + 1)
    v = np.zeros(m + 1)
    p = np.zeros(m + 1, int)             # p[j] = row (1-based) assigned to column j, 0 = free
    way = np.zeros(m + 1, int)
    Cp = np.zeros((n + 1, m + 1))
    Cp[1:, 1:] = C
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = np.full(m + 1, INF)
        used = np.zeros(m + 1, bool)
        while True:
            used[j0] = True
            i0 = p[j0]
            cur = Cp[i0, 1:] - u[i0] - v[1:]
            free = ~used[1:]
            better = free & (cur < minv[1:])
            minv[1:][better] = cur[better]
            way[1:][better] = j0
            cand = np.where(free, minv[1:], INF)
            j1 = int(cand.argmin()) + 1
            delta = cand[j1 - 1]
            uj = np.flatnonzero(used)
            u[p[uj]] += delta
            v[uj] -= delta
            minv[1:][free] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    out = np.empty(n, int)
    cols = np.flatnonzero(p[1:]) + 1
    out[p[cols] - 1] = cols - 1
    return out


# ---------------------------------------------------------------- colour correction


def correct(tile, target_mean, amount=1.0):
    """Move tile's mean to target_mean per channel without clipping: shift, and where the shift alone
    would leave [0, 1], shift as far as fits and scale about the clipping end (shift-and-scale)."""
    out = tile.copy()
    for c in range(3):
        x = tile[..., c]
        mu, goal = x.mean(), target_mean[c]
        d = goal - mu
        if d >= 0:
            room = 1 - x.max()                            # pure shift fits?
            if d <= room:
                y = x + d
            else:                                         # shift to touch 1, then scale toward 1
                y = x + room
                m2 = y.mean()
                s = (1 - goal) / max(1 - m2, 1e-12)
                y = 1 - (1 - y) * s
        else:
            room = x.min()
            if -d <= room:
                y = x + d
            else:                                         # shift to touch 0, then scale toward 0
                y = x - room
                m2 = y.mean()
                s = goal / max(m2, 1e-12)
                y = y * s
        out[..., c] = x + amount * (y - x)
    return np.clip(out, 0, 1)


# ---------------------------------------------------------------- assemble


def assemble(tiles, choice, rows, cols, cells=None, amount=0.0):
    t = tiles.shape[1]
    out = np.empty((rows * t, cols * t, 3))
    for idx, j in enumerate(choice):
        r, c = divmod(idx, cols)
        tl = tiles[j]
        if amount > 0:
            tl = correct(tl, cells[idx].mean((0, 1)), amount)
        out[r * t:(r + 1) * t, c * t:(c + 1) * t] = tl
    return out


def mosaic(target, tiles, cols, k=3, method="optimal", amount=0.0):
    t = tiles.shape[1]
    img, cells, rows = cut_cells(target, cols, t)
    C = cost_matrix(signature(cells, k), signature(tiles, k))
    if method == "nearest":
        ch = match_nearest(C)
    elif method == "greedy":
        ch = match_greedy(C, cells.mean((1, 2, 3)))
    else:
        ch = match_optimal(C)
    return assemble(tiles, ch, rows, cols, cells, amount), img, ch, C


def mse(a, b):
    return float(((a - b) ** 2).mean())


# ---------------------------------------------------------------- render


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def render(out, seed=1):
    tiles = make_tiles(2400, 16, seed)
    target = make_target(640, 480)
    cols = 30
    panels = []
    m_near, img, _, _ = mosaic(target, tiles, cols, k=1, method="nearest")
    panels.append((img, "target (generated scene)"))
    panels.append((m_near, "mean colour, repeats allowed"))
    m_opt, _, _, _ = mosaic(target, tiles, cols, k=3, method="optimal")
    panels.append((m_opt, "3x3 signature, each of 2400 tiles at most once"))
    m_fix, _, _, _ = mosaic(target, tiles, cols, k=3, method="optimal", amount=0.7)
    panels.append((m_fix, "same + 70% colour shift-and-scale"))
    H, W = m_fix.shape[:2]
    crop = m_fix[H // 4: H // 4 + H // 3, W // 2: W // 2 + W // 3]
    crop = np.asarray(to_img(crop).resize((W, H), Image.NEAREST)) / 255.0
    panels.append((crop, "zoom: the tiles are small motifs"))
    pad, lab = 10, 22
    sheet = Image.new("RGB", (pad + len(panels) * (W + pad), pad + H + lab), (16, 18, 28))
    dr = ImageDraw.Draw(sheet)
    for i, (a, label) in enumerate(panels):
        x0 = pad + i * (W + pad)
        sheet.paste(to_img(a), (x0, pad))
        dr.text((x0, pad + H + 6), label, fill=(170, 170, 185))
    sheet.save(out)
    print(f"wrote {out}")


# ---------------------------------------------------------------- self-test


def selftest():
    res = []

    def check(name, ok, detail):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    rng = np.random.default_rng(7)
    tiles = make_tiles(600, 16, 3)
    target = make_target(480, 360)

    # 1. cost matrix equals the direct squared distance, nearest equals brute force
    a, b = rng.random((50, 27)), rng.random((80, 27))
    C = cost_matrix(a, b)
    D = ((a[:, None] - b[None]) ** 2).sum(-1)
    check("cost and nearest", np.abs(C - D).max() < 1e-12 and (match_nearest(C) == D.argmin(1)).all(),
          f"cost vs direct max {np.abs(C - D).max():.1e}; nearest agrees on 50 of 50 rows")

    # 2. signature k=1 is the mean colour; finer signatures sum back to it
    s1, s3 = signature(tiles[:20], 1), signature(tiles[:20], 4)
    back = s3.reshape(20, 16, 3).mean(1)
    check("signatures", np.abs(s1 - tiles[:20].mean((1, 2))).max() < 1e-12 and np.abs(back - s1).max() < 1e-12,
          f"k=1 vs mean {np.abs(s1 - tiles[:20].mean((1, 2))).max():.1e}; 4x4 parts average back to it "
          f"{np.abs(back - s1).max():.1e}")

    # 3. optimal assignment equals brute force over all permutations (small square problems)
    worst = 0.0
    for trial in range(20):
        n = 6
        Cs = rng.random((n, n + trial % 3))
        best = min(sum(Cs[i, pp[i]] for i in range(n)) for pp in itertools.permutations(range(Cs.shape[1]), n))
        got = match_optimal(Cs)
        worst = max(worst, abs(Cs[np.arange(n), got].sum() - best))
        assert len(set(got.tolist())) == n
    check("optimal = brute force", worst < 1e-12,
          f"20 random problems 6x6..6x8 vs every permutation: cost gap max {worst:.1e}")

    # 4. on a real mosaic: optimal <= greedy, both no-repeat, nearest is the lower bound
    img, cells, rows = cut_cells(target, 24, 16)
    C = cost_matrix(signature(cells, 3), signature(tiles, 3))
    t0 = time.time()
    o = match_optimal(C)
    to = time.time() - t0
    g = match_greedy(C, cells.mean((1, 2, 3)))
    nr = match_nearest(C)
    idx = np.arange(C.shape[0])
    co, cg, cn = C[idx, o].sum(), C[idx, g].sum(), C[idx, nr].sum()
    check("no-repeat matching", len(set(o.tolist())) == len(o) == len(set(g.tolist())) and cn <= co <= cg,
          f"{len(o)} cells, 600 tiles: total cost nearest {cn:.2f} (repeats {len(nr) - len(set(nr.tolist()))}) "
          f"<= optimal {co:.2f} ({to:.1f} s) <= greedy {cg:.2f}")

    # 5. a random swap never improves the optimal assignment (local check of optimality)
    worse = 0
    for _ in range(2000):
        i, j = rng.integers(0, len(o), 2)
        if C[i, o[j]] + C[j, o[i]] < C[i, o[i]] + C[j, o[j]] - 1e-12:
            worse += 1
        k = int(rng.integers(0, C.shape[1]))
        if k not in set(o.tolist()) and C[i, k] < C[i, o[i]] - 1e-12:
            worse += 1
    check("optimal is swap-stable", worse == 0, f"2000 random pair swaps and free-tile swaps: {worse} improve it")

    # 6. the 3x3 signature keeps shape: lower pixel error than mean-colour matching
    m1, _, _, _ = mosaic(target, tiles, 24, k=1, method="optimal")
    m3, _, _, _ = mosaic(target, tiles, 24, k=3, method="optimal")
    e1, e3 = mse(m1, img), mse(m3, img)
    check("signature beats mean colour", e3 < 0.9 * e1, f"pixel MSE mean colour {e1:.4f}, 3x3 signature {e3:.4f}")

    # 7. colour correction: mean hits the target exactly when amount = 1, stays in [0, 1], and a pure
    #    shift keeps the tile's contrast
    errs, ok_range = [], True
    for _ in range(300):
        tl = tiles[rng.integers(0, len(tiles))]
        goal = rng.random(3)
        y = correct(tl, goal, 1.0)
        errs.append(np.abs(y.mean((0, 1)) - goal).max())
        ok_range &= y.min() >= 0 and y.max() <= 1
    tl = 0.3 + 0.2 * tiles[0]
    y = correct(tl, tl.mean((0, 1)) + 0.05, 1.0)
    shift_ok = np.abs(y.std((0, 1)) - tl.std((0, 1))).max() < 1e-12
    check("colour shift-and-scale", max(errs) < 1e-9 and ok_range and shift_ok,
          f"mean error max {max(errs):.1e} over 300 random tiles and goals; all in [0, 1]; "
          f"pure shift keeps std (diff {np.abs(y.std((0, 1)) - tl.std((0, 1))).max():.0e})")

    # 8. correction lowers error, monotonically in the amount
    es = [mse(mosaic(target, tiles, 24, k=3, method="optimal", amount=a)[0], img) for a in (0, 0.3, 0.6, 1.0)]
    check("correction helps", all(es[i + 1] < es[i] for i in range(3)),
          "pixel MSE at amount 0 / 0.3 / 0.6 / 1: " + " / ".join(f"{e:.4f}" for e in es))

    # 9. the mosaic reads as the target: cell means correlate far above a random-tile control
    t = 16
    cm = lambda a: a.reshape(rows, t, 24, t, 3).mean((1, 3)).ravel()
    r_opt = np.corrcoef(cm(m3), cm(img))[0, 1]
    rnd = assemble(tiles, rng.permutation(len(tiles))[:len(o)], rows, 24)
    r_rnd = np.corrcoef(cm(rnd), cm(img))[0, 1]
    mfix, _, _, _ = mosaic(target, tiles, 24, k=3, method="optimal", amount=0.6)
    r_fix = np.corrcoef(cm(mfix), cm(img))[0, 1]
    pool_err = [C[:, :npool][idx, match_optimal(C[:, :npool])].sum() for npool in (450, 525, 600)]
    check("reads as the target", r_opt > 0.75 and r_fix > 0.95 and abs(r_rnd) < 0.3
          and pool_err[0] >= pool_err[1] >= pool_err[2],
          f"cell-mean correlation raw {r_opt:.3f}, with 60% correction {r_fix:.3f}, random tiles {r_rnd:.3f}; "
          f"optimal cost with 450 / 525 / 600 tiles " + " / ".join(f"{e:.2f}" for e in pool_err))

    # 10. render is deterministic and not blank
    a1, _, _, _ = mosaic(target, make_tiles(600, 16, 3), 24, k=3, method="optimal", amount=0.6)
    a2, _, _, _ = mosaic(target, make_tiles(600, 16, 3), 24, k=3, method="optimal", amount=0.6)
    sd = float((a1.mean(2) * 255).std())
    check("render", np.array_equal(a1, a2) and sd > 20, f"identical twice, grey stddev {sd:.1f}")

    print(f"{sum(res)}/{len(res)} checks passed")
    return all(res)


# ---------------------------------------------------------------- CLI


def load_tiles(folder, size):
    out = []
    for name in sorted(os.listdir(folder)):
        try:
            im = Image.open(os.path.join(folder, name)).convert("RGB")
        except Exception:
            continue
        s = min(im.size)
        l, t = (im.width - s) // 2, (im.height - s) // 2
        out.append(np.asarray(im.crop((l, t, l + s, t + s)).resize((size, size), Image.LANCZOS)) / 255.0)
    return np.array(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="photomosaic.png")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--target")
    ap.add_argument("--tiles-dir")
    ap.add_argument("--cols", type=int, default=40)
    ap.add_argument("--tile", type=int, default=16)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--method", choices=["nearest", "greedy", "optimal"], default="optimal")
    ap.add_argument("--correct", type=float, default=0.5)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.target:
        tgt = np.asarray(Image.open(a.target).convert("RGB")) / 255.0
        tl = load_tiles(a.tiles_dir, a.tile) if a.tiles_dir else make_tiles(4000, a.tile, a.seed)
        meth = a.method
        rows = int(round(a.cols * tgt.shape[0] / tgt.shape[1]))
        if meth != "nearest" and len(tl) < a.cols * rows:
            print(f"{len(tl)} tiles < {a.cols * rows} cells: using nearest (repeats allowed)")
            meth = "nearest"
        m, _, _, _ = mosaic(tgt, tl, a.cols, a.k, meth, a.correct)
        to_img(m).save(a.out)
        print(f"wrote {a.out}")
    else:
        render(a.out, a.seed)
