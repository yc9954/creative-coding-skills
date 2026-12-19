#!/usr/bin/env python3
"""Prime spirals: the Ulam spiral, the Sacks spiral and Klauber's triangle.

Write the integers in a square spiral and mark the primes: they gather on diagonal, horizontal and
vertical lines (Ulam 1963; Wikipedia, "Ulam spiral"). Each such ray holds the values of a quadratic
4x^2 + bx + c (b even for 45-degree rays, odd for horizontal and vertical ones), and some quadratics are
far richer in primes than random numbers of the same size: for 4x^2 - 2x + 41 the Hardy-Littlewood
constant is about 6.6. Start the spiral at 41 and Euler's x^2 - x + 41 fills one diagonal with 40
consecutive primes, 1523 ... 41 ... 1601.

Sacks put n on an Archimedean spiral instead (radius sqrt n, one perfect square per turn); Klauber's
triangle (1932) puts row n = (n-1)^2 + 1 .. n^2 centred under the previous one.

  python3 prime_spirals.py --out prime_spirals.png
  python3 prime_spirals.py --single ulam.png --size 600 --start 41
  python3 prime_spirals.py --selftest              # 11 checks

Written from Wikipedia's "Ulam spiral" page; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- primes
def sieve(n):
    s = np.ones(n + 1, bool)
    s[:2] = False
    for p in range(2, int(n ** 0.5) + 1):
        if s[p]:
            s[p * p::p] = False
    return s


def is_prime(n):
    """Deterministic Miller-Rabin for n < 3.3e24."""
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
    for p in small:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in small:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


# ---------------------------------------------------------------- layouts
def ulam_coords(count):
    """Positions (x, y) of the 0-based index k on a square spiral: right, up, left, left, down, down, ..."""
    xy = np.zeros((count, 2), int)
    x = y = 0
    dx, dy = 1, 0
    run, k = 1, 1
    while k < count:
        for _ in range(2):
            for _ in range(run):
                if k >= count:
                    break
                x += dx
                y += dy
                xy[k] = (x, y)
                k += 1
            dx, dy = -dy, dx  # turn left (counter-clockwise)
        run += 1
    return xy


def ulam_grid(size, start=1):
    """size x size array of the numbers (centre = start), y pointing up."""
    xy = ulam_coords(size * size + 4 * size + 4)
    h = size // 2
    grid = np.zeros((size, size), np.int64)
    for k, (x, y) in enumerate(xy):
        if -h <= x < size - h and h - size < y <= h:
            grid[h - y, x + h] = start + k
    return grid


def sacks_xy(n):
    r = np.sqrt(n)
    th = 2 * math.pi * r
    return r * np.cos(th), r * np.sin(th)


def klauber_rows(rows):
    """Row k (1-based) holds (k-1)^2 + 1 .. k^2, centred: column offset j in -(k-1)..(k-1)."""
    out = {}
    for k in range(1, rows + 1):
        for j in range(-(k - 1), k):
            out[(k, j)] = (k - 1) ** 2 + k + j
    return out


# ---------------------------------------------------------------- measures
def hl_ratio(a, b, c, X):
    """Primes among f(x) = a x^2 + b x + c, x = 1..X, divided by the count expected for random numbers of
    the same size (sum of 1 / ln f). Tends to the Hardy-Littlewood constant, slowly."""
    hits = 0
    expect = 0.0
    for x in range(1, X + 1):
        f = a * x * x + b * x + c
        if f > 1:
            hits += is_prime(f)
            expect += 1 / math.log(f)
    return hits / expect, hits


def diagonal_excess(mask, grid):
    """Mean of (observed - expected)^2 / expected over the odd-valued 45-degree diagonals, where expected is
    the sum of 2 / ln n over the diagonal's cells (the density of primes among odd numbers). About 1 for
    random dots of that density; large when some diagonals are much richer than others."""
    n = mask.shape[0]
    stats = []
    for d in range(-(n - 40), n - 40):
        for m, g in ((mask, grid), (mask[::-1], grid[::-1])):
            obs, vals = np.diagonal(m, d), np.diagonal(g, d)
            if vals[0] % 2 == 1:  # the diagonal of odd numbers (every other one)
                exp = float((2 / np.log(np.maximum(vals, 3))).sum())
                stats.append((obs.sum() - exp) ** 2 / exp)
    return float(np.mean(stats))


# ---------------------------------------------------------------- render
def ulam_image(size, start, highlight=None, rand=None):
    g = ulam_grid(size, start)
    pr = sieve(int(g.max()))
    mask = pr[g] if rand is None else rand
    img = np.zeros((size, size, 3), np.uint8) + np.array(BG, np.uint8)
    img[mask] = (235, 225, 200)
    if highlight is not None:
        hl = np.isin(g, highlight) & mask
        img[hl] = (255, 120, 80)
    return Image.fromarray(img)


def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Prime spirals: primes cluster on lines that random dots do not", fill=(200, 200, 210))
    S, C = 230, 115  # Ulam panels: 115 x 115 cells at 2 pixels each
    up = lambda m: m.resize((S, S), Image.NEAREST)
    im.paste(up(ulam_image(C, 1)), (20, 40))
    dr.text((20, 284), "Ulam spiral from 1", fill=(180, 180, 190))
    euler = [x * x - x + 41 for x in range(-200, 200)]
    im.paste(up(ulam_image(C, 41, highlight=euler)), (265, 40))
    dr.text((265, 284), "from 41: x^2 - x + 41 in red", fill=(180, 180, 190))
    # Sacks spiral
    big = Image.new("RGB", (S * 2, S * 2), BG)
    bd = ImageDraw.Draw(big)
    N = 12000
    pr = sieve(N)
    n = np.arange(1, N + 1)
    xs, ys = sacks_xy(n)
    sc = S / (math.sqrt(N) * 1.05)
    eu = {x * x - x + 41 for x in range(0, 200)}
    for k in n[pr[n]]:
        X, Y = S + sc * xs[k - 1], S - sc * ys[k - 1]
        col = (255, 120, 80) if k in eu else (235, 225, 200)
        bd.ellipse([X - 1.6, Y - 1.6, X + 1.6, Y + 1.6], fill=col)
    im.paste(big.resize((S, S), Image.LANCZOS), (510, 40))
    dr.text((510, 284), "Sacks spiral (n at radius sqrt n)", fill=(180, 180, 190))
    # random dots, same density per cell, odd cells only
    g = ulam_grid(C, 1)
    rng = np.random.default_rng(seed)
    p = np.where(g % 2 == 1, 2 / np.log(np.maximum(g, 3)), 0)
    rand = rng.random(g.shape) < p
    im.paste(up(ulam_image(C, 1, rand=rand)), (755, 40))
    dr.text((755, 284), "random odd numbers, same density", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    xy = ulam_coords(10000)
    steps = np.abs(np.diff(xy, axis=0)).sum(1)
    uniq = len({tuple(p) for p in xy})
    odd_sq = all(tuple(xy[k * k - 1]) == ((k - 1) // 2, -((k - 1) // 2)) for k in range(1, 100, 2))
    check("square spiral: consecutive numbers are neighbours, no cell twice, odd squares on one diagonal",
          (steps == 1).all() and uniq == 10000 and odd_sq, f"10000 cells, odd squares 1, 9, 25 ... 9801 at (m, -m)")

    g41 = ulam_grid(81, 41)
    h = 40
    diag = [int(g41[h - t, h + t]) for t in range(-h, h + 1)]
    run = diag[h - 20: h + 21]
    sw, ne = None, None
    for t in range(1, 41):
        if g41[h + t, h - t] == 1523:
            sw = t
        if g41[h - t, h + t] == 1601:
            ne = t
    allp = all(is_prime(v) for v in diag[h - 19: h + 21])
    check("start at 41: the diagonal from 1523 (south-west) through 41 to 1601 (north-east) is 40 consecutive primes (page)",
          sw == 19 and ne == 20 and allp and set(diag[h - 19: h + 21]) == {x * x - x + 41 for x in range(1, 41)},
          f"1523 at {sw} cells south-west, 1601 at {ne} north-east, all 40 values prime and equal to x^2 - x + 41, x = 1..40")

    check("Euler's x^2 - x + 41 is prime for x = 1..40 and fails at 41", all(is_prime(x * x - x + 41) for x in range(1, 41)) and not is_prime(41 * 41),
          "41^2 = 1681 = 41 x 41")

    g = ulam_grid(201, 1)
    c = 100
    second = []
    parity = []
    for (dx, dy) in [(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 0), (0, 1), (-1, 0), (0, -1)]:
        v = np.array([g[c - dy * t, c + dx * t] for t in range(5, 60)], np.int64)
        d2 = np.diff(v, 2)
        b_par = (v[1] - v[0] - 4 * (2 * 5 + 1)) % 2  # f(t+1) - f(t) = 4(2t + 1) + b
        second.append(set(d2.tolist()))
        parity.append((dx != 0 and dy != 0, b_par))
    ok = all(s == {8} for s in second) and all((bp == 0) == diag_ for diag_, bp in parity)
    check("every ray from the centre is a quadratic 4x^2 + bx + c: b even on 45-degree rays, odd on horizontal and vertical ones (page)",
          ok, "second differences all 8 on 8 rays; b parity even on the 4 diagonal rays, odd on the 4 axis rays")

    xy = ulam_coords(200000)
    pr = sieve(200000)
    nums = np.arange(1, 200001)
    odd_primes = nums[pr[nums] & (nums > 2)]
    par = (xy[odd_primes - 1].sum(1) % 2)
    check("all primes except 2 lie on alternate diagonals (one colour of the checkerboard, page)", (par == 0).all(),
          f"{len(odd_primes)} odd primes up to 200000, all on cells with x + y even")

    ratio, hits = hl_ratio(4, -2, 41, 60000)
    check("4x^2 - 2x + 41 is about 6.6 times as rich in primes as random numbers its size (page's Hardy-Littlewood A)",
          6.0 < ratio < 7.2, f"{hits} primes for x = 1..60000, {ratio:.2f} times the 1/ln f expectation (our measurement)")

    r_plain, _ = hl_ratio(4, 0, 1, 60000)
    check("an ordinary diagonal (4x^2 + 1) is much poorer than the Euler-type one", r_plain < ratio / 2,
          f"4x^2 + 1: {r_plain:.2f} vs {ratio:.2f}")

    S = 601
    G = ulam_grid(S, 1)
    P = sieve(int(G.max()))[G]
    rng = np.random.default_rng(0)
    p = np.where(G % 2 == 1, 2 / np.log(np.maximum(G, 3)), 0)
    R = rng.random(G.shape) < p
    dp, drand = diagonal_excess(P, G), diagonal_excess(R, G)
    check("primes vary far more from diagonal to diagonal than random odd numbers of the same density",
          dp > 5 and drand < 2, f"(observed - expected)^2 / expected per odd diagonal: primes {dp:.1f}, random {drand:.2f} (our measurement)")

    xs, ys = sacks_xy(np.array([k * k for k in range(1, 60)], float))
    xe, ye = sacks_xy(np.array([x * x - x + 41 for x in range(3000, 4000)], float))
    target = -math.pi * 40.75
    check("Sacks spiral: squares on the positive x-axis, one per turn; Euler's values flatten to a horizontal line on the left",
          np.abs(ys).max() < 1e-6 and (xs > 0).all() and (xe < 0).all() and abs(ye[-1] - target) < 0.1 and np.ptp(ye[-200:]) < 0.1,
          f"Euler's y at x = 4000 is {ye[-1]:.3f}; -pi x 40.75 = {target:.3f} (our derivation from (x - 1/2)^2 + 40.75; the gap shrinks like 1/x^2)")

    kl = klauber_rows(60)
    rowok = all(sorted(v for (k, j), v in kl.items() if k == r) == list(range((r - 1) ** 2 + 1, r * r + 1)) for r in range(1, 61))
    colok = all(kl[(k, M - 1)] == k * k - k + M for M in range(1, 20) for k in range(M, 61))
    check("Klauber's triangle: row n holds (n-1)^2 + 1 .. n^2, and vertical lines are k^2 - k + M (page)", rowok and colok,
          "60 rows; column M - 1 right of centre equals k^2 - k + M; M = 41 is Euler's column")

    a = render(f"{tmp}/ps_a.png")
    b = render(f"{tmp}/ps_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="prime_spirals.png")
    ap.add_argument("--single", help="write one Ulam spiral here")
    ap.add_argument("--size", type=int, default=400)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        ulam_image(a.size, a.start).resize((a.size * 2, a.size * 2), Image.NEAREST).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
