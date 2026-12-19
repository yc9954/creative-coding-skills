#!/usr/bin/env python3
"""Random walks: Brownian paths, Lévy flights, loop-erased walks and Wilson's maze.

A random walk is a path of random steps (The Nature of Code, ch. 0). How the steps are drawn sets the look:

  - Lattice or Gaussian steps: Brownian motion. The mean square distance from the start grows like n, so
    the typical distance like sqrt(n), and the path keeps going back over itself.
  - Lévy flight: isotropic directions, heavy-tailed step lengths (a Pareto tail, P(U > u) = u^-alpha for
    u >= 1, 0 < alpha < 2). Mostly small steps with rare long jumps; the variance of a step is infinite, and
    the distance grows like n^(1/alpha). For the same path length it visits more new ground, which is the
    foraging story on Wikipedia's page.
  - Accept-reject: to draw x with density proportional to f(x), draw x and r uniformly and keep x when
    r < f(x) / max f. The Nature of Code uses it for "longer steps are less likely" (here f(x) = x^2 too).
  - Loop-erased random walk: walk until you hit a target, then erase the loops in the order they were made.
    What is left is a self-avoiding path; in 2D its length grows like distance^(5/4) (Hausdorff dimension
    5/4, Wikipedia).
  - Wilson's algorithm: start a tree with one cell; from any cell not in the tree, run a loop-erased walk
    until it hits the tree, and add that path; repeat. The result is a uniform spanning tree: every
    spanning tree of the grid is equally likely. Drawn as corridors it is a maze with long winding paths and
    many short dead ends.

  python3 random_walks.py --out random_walks.png
  python3 random_walks.py --maze maze.png --size 60          # one Wilson maze
  python3 random_walks.py --selftest                         # 11 checks

Written from Wikipedia's "Loop-erased random walk" and "Lévy flight" pages and The Nature of Code,
chapter 0 (natureofcode.com); no code copied.
"""
import argparse
import math
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
DIRS = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)])


# ---------------------------------------------------------------- walks
def lattice_walks(walkers, steps, rng):
    d = DIRS[rng.integers(0, 4, (walkers, steps))]
    return np.cumsum(d, axis=1)


def gaussian_walk(steps, sigma, rng):
    return np.cumsum(rng.normal(0, sigma, (steps, 2)), axis=0)


def pareto_steps(n, alpha, rng, u_min=1.0):
    """Step lengths with P(U > u) = (u / u_min)^-alpha, by inverting the survival function."""
    return u_min * (1 - rng.random(n)) ** (-1 / alpha)


def levy_flight(steps, alpha, rng, u_min=1.0):
    L = pareto_steps(steps, alpha, rng, u_min)
    th = rng.uniform(0, 2 * math.pi, steps)
    return np.cumsum(np.stack([L * np.cos(th), L * np.sin(th)], 1), axis=0), L


def hill(x, k):
    """Hill estimator of the tail exponent from the k largest values."""
    s = np.sort(x)[::-1]
    return k / np.sum(np.log(s[:k] / s[k]))


def accept_reject(f, n, rng, fmax=1.0):
    out, tries = [], 0
    while len(out) < n:
        x = rng.random(4 * n)
        r = rng.random(4 * n)
        tries += len(x)
        out.extend(x[r < f(x) / fmax].tolist())
    return np.array(out[:n]), len(out) / tries


# ---------------------------------------------------------------- loop erasure and Wilson
def loop_erase(path):
    """Erase loops in chronological order: keep a stack, and when a cell repeats cut back to it."""
    pos = {}
    out = []
    for p in path:
        if p in pos:
            k = pos[p]
            for q in out[k + 1:]:
                del pos[q]
            del out[k + 1:]
        else:
            pos[p] = len(out)
            out.append(p)
    return out


def walk_until(start, stop, rng, nbrs):
    path = [start]
    p = start
    while not stop(p):
        nb = nbrs(p)
        p = nb[int(rng.integers(len(nb)))]
        path.append(p)
    return path


def grid_nbrs(W, H):
    def nb(p):
        x, y = p
        out = []
        if x > 0:
            out.append((x - 1, y))
        if x < W - 1:
            out.append((x + 1, y))
        if y > 0:
            out.append((x, y - 1))
        if y < H - 1:
            out.append((x, y + 1))
        return out
    return nb


def wilson(W, H, rng, root=None):
    """Uniform spanning tree of the W x H grid as a parent map (root -> None).
    Uses Wilson's 'last exit' form: walk, remembering only the last direction left from each cell, which
    is the loop-erased path once the walk hits the tree."""
    in_tree = np.zeros((H, W), bool)
    parent = {}
    root = root or (int(rng.integers(W)), int(rng.integers(H)))
    in_tree[root[1], root[0]] = True
    parent[root] = None
    nb = grid_nbrs(W, H)
    order = [(x, y) for y in range(H) for x in range(W)]
    for start in order:
        if in_tree[start[1], start[0]]:
            continue
        nxt = {}
        p = start
        while not in_tree[p[1], p[0]]:
            n = nb(p)
            q = n[int(rng.integers(len(n)))]
            nxt[p] = q
            p = q
        p = start
        while not in_tree[p[1], p[0]]:
            in_tree[p[1], p[0]] = True
            parent[p] = nxt[p]
            p = nxt[p]
    return parent, root


def tree_edges(parent):
    return {frozenset((a, b)) for a, b in parent.items() if b is not None}


def lerw_to_radius(R, rng):
    """Loop-erased walk from the origin until it first reaches distance R (Euclidean)."""
    p = (0, 0)
    path = [p]
    while p[0] * p[0] + p[1] * p[1] < R * R:
        d = DIRS[int(rng.integers(4))]
        p = (p[0] + int(d[0]), p[1] + int(d[1]))
        path.append(p)
    return loop_erase(path), path


# ---------------------------------------------------------------- spanning tree count (Kirchhoff)
def grid_tree_count(W, H):
    n = W * H
    L = np.zeros((n, n))
    for y in range(H):
        for x in range(W):
            i = y * W + x
            for dx, dy in ((1, 0), (0, 1)):
                if x + dx < W and y + dy < H:
                    j = (y + dy) * W + x + dx
                    L[i, i] += 1
                    L[j, j] += 1
                    L[i, j] -= 1
                    L[j, i] -= 1
    return int(round(np.linalg.det(L[1:, 1:])))


# ---------------------------------------------------------------- drawing
def hue(t, s=0.75, v=0.95):
    import colorsys
    return tuple(int(255 * c) for c in colorsys.hsv_to_rgb(t % 1, s, v))


def draw_path(pts, size, ss=3, width=1.0, colours=None, fit=None, bg=BG):
    S = size * ss
    im = Image.new("RGB", (S, S), bg)
    dr = ImageDraw.Draw(im)
    P = np.asarray(pts, float)
    lo, hi = (P.min(0), P.max(0)) if fit is None else fit
    span = float(max(hi - lo)) or 1.0
    sc = S * 0.92 / span
    off = (S - (hi - lo) * sc) / 2
    Q = (P - lo) * sc + off
    Q[:, 1] = S - Q[:, 1]
    n = len(Q)
    seg = max(1, n // 400)
    for i in range(0, n - 1, seg):
        part = [tuple(q) for q in Q[i:i + seg + 1]]
        col = colours(i / n) if colours else (220, 220, 230)
        if len(part) > 1:
            dr.line(part, fill=col, width=max(1, int(width * ss)))
    return im.resize((size, size), Image.LANCZOS)


def draw_maze(parent, W, H, size, root):
    cell = size // W
    S = cell * W
    im = np.zeros((S, S, 3), np.uint8)
    im[:] = (24, 22, 30)
    # depth from root for colour
    depth = {}

    def dep(p):
        stack = []
        while p not in depth and parent[p] is not None:
            stack.append(p)
            p = parent[p]
        d = depth.get(p, 0)
        for q in reversed(stack):
            d += 1
            depth[q] = d
        return d
    depth[root] = 0
    for p in parent:
        dep(p)
    dmax = max(depth.values())
    w = max(1, int(cell * 0.62))
    o = (cell - w) // 2
    for p, q in parent.items():
        x, y = p
        col = np.array(hue(0.62 - 0.55 * depth[p] / dmax, 0.6, 0.95))
        im[y * cell + o:y * cell + o + w, x * cell + o:x * cell + o + w] = col
        if q is not None:
            x0, x1 = sorted((p[0], q[0]))
            y0, y1 = sorted((p[1], q[1]))
            im[y0 * cell + o:y1 * cell + o + w, x0 * cell + o:x1 * cell + o + w] = col
    return Image.fromarray(im)


def render(out, seed=0):
    W, H, P = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Random walks", fill=(200, 200, 210))
    rng = np.random.default_rng(seed)
    g = gaussian_walk(20000, 1.0, rng)
    p1 = draw_path(g, P, width=0.35, colours=lambda t: hue(0.55 + 0.35 * t, 0.6, 0.95))
    rng = np.random.default_rng(seed + 1)
    lf, _ = levy_flight(8000, 1.6, rng)
    p2 = draw_path(lf, P, width=0.35, colours=lambda t: hue(0.05 + 0.1 * t, 0.7, 1.0))
    rng = np.random.default_rng(seed + 2)
    lerw, raw = lerw_to_radius(60, rng)
    R = np.array(raw, float)
    fit = (R.min(0), R.max(0))
    base = draw_path(R, P, width=0.4, colours=lambda t: (105, 105, 125), fit=fit)
    top = draw_path(np.array(lerw, float), P, width=0.9, colours=lambda t: hue(0.3 + 0.4 * t, 0.7, 1.0), fit=fit,
                    bg=(0, 0, 0))
    m = np.asarray(top).sum(-1) > 0
    b = np.asarray(base).copy()
    b[m] = np.asarray(top)[m]
    p3 = Image.fromarray(b)
    rng = np.random.default_rng(seed + 3)
    parent, root = wilson(46, 46, rng)
    p4 = draw_maze(parent, 46, 46, 230, root).resize((P, P), Image.NEAREST)
    labels = ("Brownian: 20000 Gaussian steps", "Levy flight, alpha 1.6", "loop-erased walk (raw walk grey)",
              "Wilson maze: uniform spanning tree")
    for i, (p, s) in enumerate(zip((p1, p2, p3, p4), labels)):
        x = 20 + i * 245
        im.paste(p, (x, 40))
        dr.text((x, 284), s, fill=(200, 200, 210))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)

    # 1 mean square displacement
    X = lattice_walks(4000, 400, rng)
    msd = (X ** 2).sum(-1).mean(0)
    r1 = msd[[99, 199, 399]] / np.array([100, 200, 400])
    G = np.cumsum(rng.normal(0, 0.7, (4000, 400, 2)), axis=1)
    r2 = (G ** 2).sum(-1).mean(0)[399] / (2 * 0.49 * 400)
    check("Brownian walks: mean square distance = n (lattice), 2 sigma^2 n (Gaussian)",
          np.all(np.abs(r1 - 1) < 0.05) and abs(r2 - 1) < 0.05,
          "lattice <r^2>/n at n = 100, 200, 400: " + ", ".join(f"{v:.3f}" for v in r1) + f"; Gaussian {r2:.3f}")

    # 2 displacement exponents
    ns = np.array([100, 300, 1000, 3000])
    meds_b, meds_l = [], []
    for n in ns:
        b = np.cumsum(rng.normal(0, 1, (1500, n, 2)), axis=1)[:, -1]
        meds_b.append(np.median(np.hypot(*b.T)))
        L = pareto_steps(1500 * n, 1.5, rng).reshape(1500, n)
        th = rng.uniform(0, 2 * math.pi, (1500, n))
        end = np.stack([(L * np.cos(th)).sum(1), (L * np.sin(th)).sum(1)], 1)
        meds_l.append(np.median(np.hypot(*end.T)))
    eb = np.polyfit(np.log(ns), np.log(meds_b), 1)[0]
    el = np.polyfit(np.log(ns), np.log(meds_l), 1)[0]
    check("typical distance grows like n^(1/2) for Brownian and n^(1/alpha) for a Levy flight",
          abs(eb - 0.5) < 0.03 and abs(el - 1 / 1.5) < 0.05,
          f"fitted exponents {eb:.3f} (want 0.5) and {el:.3f} (want {1 / 1.5:.3f}) from median distances (our measurement)")

    # 3 heavy tail
    L = pareto_steps(400000, 1.5, rng)
    a_hat = hill(L, 4000)
    _, Ls = levy_flight(5000, 1.5, np.random.default_rng(3))
    share = Ls.max() / Ls.sum()
    check("Levy steps have a Pareto tail; one jump can be a big share of the whole path",
          abs(a_hat - 1.5) < 0.08 and share > 0.05,
          f"Hill estimate of alpha {a_hat:.3f} (true 1.5); the longest of 5000 steps is {100 * share:.0f}% of the path length")

    # 4 accept-reject
    x, rate = accept_reject(lambda t: t * t, 200000, rng)
    xs = np.sort(x)
    ks = float(np.max(np.abs(np.arange(1, len(xs) + 1) / len(xs) - xs ** 3)))
    check("accept-reject draws x with density 3x^2 and keeps a third of the tries",
          ks < 0.01 and abs(rate - 1 / 3) < 0.01, f"KS distance to x^3 {ks:.4f}; acceptance {rate:.3f}")

    # 5 loop erasure
    nb = grid_nbrs(30, 30)
    ok = True
    for t in range(200):
        r = np.random.default_rng(100 + t)
        path = walk_until((15, 15), lambda p: p[0] in (0, 29) or p[1] in (0, 29), r, nb)
        e = loop_erase(path)
        adj = all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(e, e[1:]))
        it = iter(path)
        subseq = all(any(q == p for q in it) for p in e)
        ok &= len(set(e)) == len(e) and e[0] == path[0] and e[-1] == path[-1] and adj and subseq
    check("loop erasure leaves a self-avoiding path from start to end, taken from the walk in order", ok,
          "200 walks from the centre of a 30 x 30 grid to its edge")

    # 6 Wilson gives a spanning tree
    parent, root = wilson(40, 40, np.random.default_rng(5))
    E = tree_edges(parent)
    # connected: every node reaches the root
    reach = True
    for p in parent:
        q, steps = p, 0
        while parent[q] is not None and steps < 2000:
            q, steps = parent[q], steps + 1
        reach &= q == root
    adj = all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in (tuple(e) for e in E))
    check("Wilson's algorithm returns a spanning tree", len(parent) == 1600 and len(E) == 1599 and reach and adj,
          f"{len(parent)} cells, {len(E)} edges (cells - 1), every cell reaches the root, all edges between neighbours")

    # 7 uniform over all spanning trees
    W3 = 3
    count = grid_tree_count(W3, W3)
    rr = np.random.default_rng(7)
    trials = count * 250
    seen = Counter()
    for t in range(trials):
        par, _ = wilson(W3, W3, rr, root=(0, 0))
        seen[frozenset(tree_edges(par))] += 1
    exp = trials / count
    chi2 = sum((seen.get(k, 0) - exp) ** 2 / exp for k in seen) + (count - len(seen)) * exp
    df = count - 1
    check("every spanning tree is equally likely (Kirchhoff count and chi-square)",
          count == 192 and len(seen) == count and abs(chi2 - df) < 5 * math.sqrt(2 * df),
          f"3 x 3 grid has {count} spanning trees (matrix-tree theorem); {trials} draws hit all {len(seen)}, "
          f"chi-square {chi2:.0f} for {df} degrees of freedom")

    # 8 LERW dimension 5/4
    Rs = np.array([8, 16, 32, 64])
    lens = []
    for R in Rs:
        ls = [len(lerw_to_radius(int(R), np.random.default_rng(1000 * int(R) + k))[0]) - 1 for k in range(60)]
        lens.append(np.mean(ls))
    dim = np.polyfit(np.log(Rs), np.log(lens), 1)[0]
    check("loop-erased walk length grows like distance^(5/4)", abs(dim - 1.25) < 0.07,
          f"mean length to radius 8, 16, 32, 64: " + ", ".join(f"{v:.0f}" for v in lens)
          + f"; fitted exponent {dim:.3f} (Wikipedia: dimension 5/4; our measurement)")

    # 9 Wilson maze vs depth-first maze: many more dead ends
    deg = Counter()
    for a, b in (tuple(e) for e in E):
        deg[a] += 1
        deg[b] += 1
    ust_leaves = sum(1 for p in parent if deg[p] == 1) / len(parent)
    # recursive backtracker on the same grid
    rr = np.random.default_rng(8)
    seen_c = {(0, 0)}
    stack = [(0, 0)]
    dfs_deg = Counter()
    nbf = grid_nbrs(40, 40)
    while stack:
        p = stack[-1]
        free = [q for q in nbf(p) if q not in seen_c]
        if free:
            q = free[int(rr.integers(len(free)))]
            seen_c.add(q)
            dfs_deg[p] += 1
            dfs_deg[q] += 1
            stack.append(q)
        else:
            stack.pop()
    dfs_leaves = sum(1 for p in seen_c if dfs_deg[p] == 1) / len(seen_c)
    check("a Wilson maze has far more short dead ends than a depth-first maze", ust_leaves > 2 * dfs_leaves,
          f"dead-end cells: {100 * ust_leaves:.1f}% (Wilson) vs {100 * dfs_leaves:.1f}% (recursive backtracker) on 40 x 40 (our measurement)")

    # 10 Levy flights cover more new ground for the same path length
    cells_b, cells_l = [], []
    for k in range(20):
        r = np.random.default_rng(500 + k)
        b = np.cumsum(r.normal(0, 1, (6000, 2)), 0)
        lf, Lk = levy_flight(6000, 1.5, r)
        target = float(np.hypot(*np.diff(b, axis=0).T).sum())
        cut = int(np.searchsorted(np.cumsum(Lk), target))
        cells_b.append(len({(int(x), int(y)) for x, y in np.floor(b / 2)}))
        cells_l.append(len({(int(x), int(y)) for x, y in np.floor(lf[:max(cut, 2)] / 2)}))
    ratio = np.mean(cells_l) / np.mean(cells_b)
    check("for the same path length a Levy flight visits more distinct cells than a Brownian walk",
          ratio > 1.15, f"distinct 2 x 2 cells visited: {np.mean(cells_l):.0f} vs {np.mean(cells_b):.0f} ({ratio:.2f}x; our measurement)")

    # 11 render
    a = render(f"{tmp}/rw_a.png")
    b = render(f"{tmp}/rw_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="random_walks.png")
    ap.add_argument("--maze", help="write one Wilson maze here")
    ap.add_argument("--size", type=int, default=50, help="maze cells per side")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.maze:
        parent, root = wilson(a.size, a.size, np.random.default_rng(a.seed))
        draw_maze(parent, a.size, a.size, a.size * 14, root).save(a.maze)
        print(f"wrote {a.maze}")
        return
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
