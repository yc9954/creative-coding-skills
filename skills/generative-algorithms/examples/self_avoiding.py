#!/usr/bin/env python3
"""Self-avoiding walks: lattice paths that never revisit a site.

Three tools for line art and for checking it:

  * exact enumeration: count every n-step self-avoiding walk (SAW) on the square lattice by depth-first
    search (fix the first step and multiply by 4);
  * growing SAW (a "myopic" ant): step to a random free neighbour until none is left; on the square
    lattice it is trapped after about 71 steps on average (Wikipedia, "Self-avoiding walk");
  * the pivot algorithm: pick a site on a walk, apply one of the 7 non-trivial lattice symmetries
    (rotations and reflections) to the part after it, keep the result if it still avoids itself. The
    proposal is symmetric, so the chain samples n-step SAWs uniformly, and long walks (thousands of steps)
    show the 3/4 growth law: their size grows like n^(3/4) instead of a random walk's n^(1/2).

  python3 self_avoiding.py --out self_avoiding.png
  python3 self_avoiding.py --single saw.png --steps 4000 --seed 3     # one long pivot-sampled walk
  python3 self_avoiding.py --selftest                                  # 11 checks

Written from Wikipedia's "Self-avoiding walk" page; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]
# the 8 symmetries of the square lattice as 2x2 integer matrices; index 0 is the identity
SYMS = [np.array(m) for m in ([[1, 0], [0, 1]], [[0, -1], [1, 0]], [[-1, 0], [0, -1]], [[0, 1], [-1, 0]],
                              [[1, 0], [0, -1]], [[-1, 0], [0, 1]], [[0, 1], [1, 0]], [[0, -1], [-1, 0]])]


# ---------------------------------------------------------------- exact enumeration
def count_saws(n):
    """Number of n-step SAWs from the origin (first step fixed to +x, times 4 by symmetry)."""
    if n == 0:
        return 1
    visited = {(0, 0), (1, 0)}

    def dfs(x, y, left):
        if left == 0:
            return 1
        total = 0
        for dx, dy in DIRS:
            p = (x + dx, y + dy)
            if p not in visited:
                visited.add(p)
                total += dfs(p[0], p[1], left - 1)
                visited.remove(p)
        return total
    return 4 * dfs(1, 0, n - 1)


def all_saws(n):
    out = []

    def dfs(path, seen):
        if len(path) == n + 1:
            out.append(list(path))
            return
        x, y = path[-1]
        for dx, dy in DIRS:
            p = (x + dx, y + dy)
            if p not in seen:
                seen.add(p)
                path.append(p)
                dfs(path, seen)
                path.pop()
                seen.remove(p)
    dfs([(0, 0)], {(0, 0)})
    return out


def trapped(path):
    seen = set(path)
    x, y = path[-1]
    return all((x + dx, y + dy) in seen for dx, dy in DIRS)


def shortest_trap():
    """Smallest number of steps after which a SAW can have no free neighbour, with one example."""
    n = 1
    while True:
        for w in all_saws(n):
            if trapped(w):
                return n, w
        n += 1


# ---------------------------------------------------------------- growing SAW
def growing_saw(rng, max_steps=100000):
    path = [(0, 0)]
    seen = {(0, 0)}
    while len(path) <= max_steps:
        x, y = path[-1]
        free = [(x + dx, y + dy) for dx, dy in DIRS if (x + dx, y + dy) not in seen]
        if not free:
            break
        p = free[rng.integers(len(free))]
        path.append(p)
        seen.add(p)
    return path


# ---------------------------------------------------------------- pivot algorithm
def pivot_step(walk, rng):
    """One pivot attempt on an (n+1, 2) int array; returns (walk, accepted)."""
    n = len(walk) - 1
    k = int(rng.integers(0, n))  # any site but the last; k = 0 turns the whole walk about the origin
    g = SYMS[int(rng.integers(1, 8))]
    tail = (walk[k + 1:] - walk[k]) @ g.T + walk[k]
    head = set(map(tuple, walk[:k + 1]))
    seen_tail = set()
    for p in map(tuple, tail):
        if p in head or p in seen_tail:
            return walk, False
        seen_tail.add(p)
    new = walk.copy()
    new[k + 1:] = tail
    return new, True


def pivot_sample(n, iters, rng, start=None):
    walk = np.array([(i, 0) for i in range(n + 1)]) if start is None else start
    acc = 0
    for _ in range(iters):
        walk, ok = pivot_step(walk, rng)
        acc += ok
    return walk, acc / max(iters, 1)


def is_saw(walk):
    w = [tuple(p) for p in np.asarray(walk)]
    steps_ok = all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(w, w[1:]))
    return steps_ok and len(set(w)) == len(w)


def end_to_end_sq(walk):
    d = np.asarray(walk[-1]) - np.asarray(walk[0])
    return float(d @ d)


def gyration_sq(walk):
    w = np.asarray(walk, float)
    return float(((w - w.mean(0)) ** 2).sum(1).mean())


def scaling_exponent(ns, rng, burn=None, samples=30, gap=None):
    """Fit log <R_e^2> = 2 nu log n + c from pivot samples."""
    means = []
    for n in ns:
        walk, _ = pivot_sample(n, burn or 20 * n, rng)
        vals = []
        for _ in range(samples):
            walk, _ = pivot_sample(n, gap or max(20, n // 2), rng, walk)
            vals.append(end_to_end_sq(walk))
        means.append(np.mean(vals))
    slope = np.polyfit(np.log(ns), np.log(means), 1)[0]
    return slope / 2, means


# ---------------------------------------------------------------- render
def draw_path(dr, pts, box, colour_fn, width=2):
    x0, y0, w, h = box
    P = np.asarray(pts, float)
    lo, hi = P.min(0), P.max(0)
    s = 0.88 * min(w, h) / max(1.0, float((hi - lo).max()))
    c = (lo + hi) / 2
    Q = (P - c) * s * np.array([1, -1]) + np.array([x0 + w / 2, y0 + h / 2])
    for i in range(len(Q) - 1):
        dr.line([tuple(Q[i]), tuple(Q[i + 1])], fill=colour_fn(i / max(1, len(Q) - 2)), width=width)
    return Q


def ramp(t):
    a = np.array([0.95, 0.55, 0.30]); b = np.array([0.35, 0.65, 0.95])
    c = (1 - t) * a + t * b
    return tuple(int(255 * v) for v in c)


def render(out, seed=0):
    rng = np.random.default_rng(seed)
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Self-avoiding walks on the square lattice", fill=(200, 200, 210))
    top, size = 40, 230
    # 1: all 100 four-step SAWs
    x0 = 20
    walks = all_saws(4)
    cell = size / 10
    for i, w in enumerate(walks):
        cx, cy = x0 + (i % 10) * cell, top + (i // 10) * cell
        draw_path(dr, w, (cx + 2, cy + 2, cell - 4, cell - 4), lambda t: (230, 200, 120), 1)
    dr.text((x0, 284), "all 100 four-step walks", fill=(180, 180, 190))
    # 2: growing SAW until trapped (pick a long one)
    x0 = 20 + 245
    best = max((growing_saw(rng) for _ in range(40)), key=len)
    Q = draw_path(dr, best, (x0, top, size, size), ramp, 2)
    dr.ellipse([Q[-1][0] - 4, Q[-1][1] - 4, Q[-1][0] + 4, Q[-1][1] + 4], outline=(255, 90, 90), width=2)
    dr.text((x0, 284), f"growing walk, trapped at {len(best) - 1}", fill=(180, 180, 190))
    # 3: pivot-sampled 3000-step SAW
    x0 = 20 + 2 * 245
    walk, _ = pivot_sample(3000, 6000, rng)
    draw_path(dr, walk, (x0, top, size, size), ramp, 1)
    dr.text((x0, 284), "pivot algorithm, 3000 steps", fill=(180, 180, 190))
    # 4: plain random walk of the same length for contrast
    x0 = 20 + 3 * 245
    rw = np.cumsum(np.array(DIRS)[rng.integers(0, 4, 3000)], 0)
    rw = np.vstack([[0, 0], rw])
    draw_path(dr, rw, (x0, top, size, size), ramp, 1)
    dr.text((x0, 284), "random walk, 3000 steps", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    counts = [count_saws(n) for n in range(11)]
    check("square-lattice SAW counts c_0..c_10 by exhaustive search, c_4 = 100 as on Wikipedia, each at most 3x the last",
          counts[4] == 100 and counts[:4] == [1, 4, 12, 36] and all(b <= a * 3 for a, b in zip(counts[1:], counts[2:])),
          ", ".join(map(str, counts)))

    brute = len(all_saws(6))
    check("first-step symmetry count matches listing every walk", brute == counts[6], f"listed {brute}, counted {counts[6]}")

    ratios = [counts[n] / counts[n - 1] for n in range(6, 11)]
    mu_est = math.sqrt(counts[10] / counts[8])
    check("growth per step c_n / c_(n-1) settles between 2.5 and 2.75 (connective constant)", 2.5 < mu_est < 2.75,
          "ratios " + ", ".join(f"{r:.3f}" for r in ratios) + f", sqrt(c_10/c_8) {mu_est:.3f} (our measurement)")

    n_trap, ex = shortest_trap()
    moves = {(0, 1): "up", (1, 0): "right", (0, -1): "down", (-1, 0): "left"}
    names = [moves[(b[0] - a[0], b[1] - a[1])] for a, b in zip(ex, ex[1:])]
    page = [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0), (2, -1), (1, -1), (1, 0)]
    check("shortest trapping walk: the page's move list (up, right, right, down, down, left, up) traps, and no shorter walk does",
          trapped(page) and n_trap == len(page) - 1,
          f"minimum {n_trap} moves, e.g. {' '.join(names)}; the page calls it six steps but lists seven moves")

    rng = np.random.default_rng(1)
    lens = np.array([len(growing_saw(rng)) - 1 for _ in range(4000)])
    se = lens.std() / math.sqrt(len(lens))
    check("growing walks are trapped after about 71 steps on average", abs(lens.mean() - 71) < 4 * se + 1,
          f"mean {lens.mean():.1f} +- {se:.1f} over 4000 walks, shortest {lens.min()}")

    straight = 0
    T = 40000
    for _ in range(T):
        p = growing_saw(rng, max_steps=4)
        straight += len(p) == 5 and len({b[0] - a[0] for a, b in zip(p, p[1:])}) == 1 and len({b[1] - a[1] for a, b in zip(p, p[1:])}) == 1
    walks4 = all_saws(4)
    saw_straight = sum(1 for w in walks4 if w[-1][0] ** 2 + w[-1][1] ** 2 == 16) / len(walks4)
    check("straight 4-step walk: 4/100 = 0.04 for uniform SAWs, 1/27 for growing walks", saw_straight == 0.04 and abs(straight / T - 1 / 27) < 0.004,
          f"uniform {saw_straight:.3f}, growing {straight / T:.4f} vs 1/27 = {1 / 27:.4f} (the page writes 1/81; three 1/3 choices give 1/27)")

    rng = np.random.default_rng(2)
    w, acc = pivot_sample(500, 5000, rng)
    check("pivot moves keep the walk self-avoiding", is_saw(w) and 0.05 < acc < 0.9,
          f"500 steps after 5000 attempts, acceptance {acc:.2f}")

    rng = np.random.default_rng(3)
    idx = {tuple(map(tuple, s)): i for i, s in enumerate(walks4)}
    hist = np.zeros(100)
    walk = np.array([(i, 0) for i in range(5)])
    for t in range(300000):
        walk, _ = pivot_step(walk, rng)
        if t % 5 == 0:  # thin the chain: neighbouring states are correlated
            hist[idx[tuple(map(tuple, walk))]] += 1
    exp = hist.sum() / 100
    chi = float(((hist - exp) ** 2 / exp).sum())
    check("pivot chain visits all 100 four-step walks about equally (uniform sampling)", (hist > 0).all() and chi < 140,
          f"chi-square {chi:.1f} on 99 degrees of freedom (99th percentile about 135), every 5th of 300000 states")

    rng = np.random.default_rng(4)
    nu, means = scaling_exponent([50, 100, 200, 400], rng)
    check("end-to-end size grows like n^(3/4) (vs n^(1/2) for a random walk)", 0.68 < nu < 0.82,
          f"fitted exponent {nu:.3f} from <R^2> " + ", ".join(f"{m:.0f}" for m in means))

    rng = np.random.default_rng(5)
    rg_saw = np.mean([gyration_sq(pivot_sample(400, 4000, rng)[0]) for _ in range(6)])
    rg_rw = np.mean([gyration_sq(np.vstack([[0, 0], np.cumsum(np.array(DIRS)[rng.integers(0, 4, 400)], 0)])) for _ in range(200)])
    check("a 400-step SAW spreads much wider than a random walk", rg_saw > 3 * rg_rw,
          f"mean squared radius of gyration {rg_saw:.0f} vs {rg_rw:.0f} (random walk theory 400/6 = {400 / 6:.0f})")

    a = render(f"{tmp}/saw_a.png")
    b = render(f"{tmp}/saw_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="self_avoiding.png")
    ap.add_argument("--single", help="write one pivot-sampled walk here")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        rng = np.random.default_rng(a.seed)
        walk, acc = pivot_sample(a.steps, 2 * a.steps, rng)
        im = Image.new("RGB", (900, 900), BG)
        draw_path(ImageDraw.Draw(im), walk, (0, 0, 900, 900), ramp, 2)
        im.save(a.single)
        print(f"wrote {a.single} (acceptance {acc:.2f})")
        return
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
