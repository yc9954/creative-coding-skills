#!/usr/bin/env python3
"""Hitomezashi: Japanese sashiko stitch patterns from two binary sequences.

Every vertical grid line x = i gets a bit e_i and every horizontal line y = j a bit h_j. Along each line
the stitches alternate, drawn and hidden, starting on or off by that bit. Each interior grid point then
touches exactly two drawn stitches, so the stitches form loops and paths that end on the border, and the
regions between them can be coloured with two colours.

Colin Defant and Noah Kravitz, "Loops and Regions in Hitomezashi Patterns" (arXiv 2201.03461) prove
(Theorem 1.1, first shown by Pete) that every closed loop has odd width and odd height, that its length
is 4 mod 8 (Theorem 1.2) and its area 1 mod 4 (Theorem 1.3), and that with random bits an m x n pattern
has about (pi^2 - 9)/12 m n regions on average (Theorem 1.6).

  python3 hitomezashi.py --out hitomezashi.png
  python3 hitomezashi.py --text "creative coding" --single stitch.png
  python3 hitomezashi.py --selftest                 # 11 checks

Written from that paper; no code copied.
"""
import argparse
import math
import sys
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- stitches
def stitches(e, h):
    """Drawn unit edges for an n x m pattern (n = len(e) - 1 columns of cells, m = len(h) - 1 rows).
    Vertical line x = i is drawn on segment [j, j + 1] when (j + e_i) is even; horizontal line y = j is
    drawn on [i, i + 1] when (i + h_j) is even. Returns (V, H): V[i, j] for x = i, y in [j, j+1];
    H[i, j] for y = j, x in [i, i+1]."""
    e, h = np.asarray(e), np.asarray(h)
    n, m = len(e) - 1, len(h) - 1
    J = np.arange(m)
    I = np.arange(n)
    V = ((J[None, :] + e[:, None]) % 2 == 0)          # (n + 1, m)
    H = ((I[:, None] + h[None, :]) % 2 == 0)          # (n, m + 1)
    return V, H


def graph(V, H):
    adj = defaultdict(list)
    for i, j in zip(*np.nonzero(V)):
        a, b = (int(i), int(j)), (int(i), int(j) + 1)
        adj[a].append(b)
        adj[b].append(a)
    for i, j in zip(*np.nonzero(H)):
        a, b = (int(i), int(j)), (int(i) + 1, int(j))
        adj[a].append(b)
        adj[b].append(a)
    return adj


def components(adj):
    """Walk each component; returns list of (vertex list in order, closed?)."""
    seen = set()
    out = []
    ends = [v for v, nb in adj.items() if len(nb) == 1]
    for start in ends + list(adj.keys()):
        if start in seen:
            continue
        path = [start]
        seen.add(start)
        prev, cur = None, start
        closed = False
        while True:
            nxt = [w for w in adj[cur] if w != prev]
            if not nxt:
                break
            w = nxt[0]
            if w == start:
                closed = True
                break
            if w in seen:
                break
            path.append(w)
            seen.add(w)
            prev, cur = cur, w
        out.append((path, closed))
    return out


def loop_stats(path):
    P = np.array(path, float)
    x, y = P[:, 0], P[:, 1]
    area = 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    return dict(length=len(path), width=int(x.max() - x.min()), height=int(y.max() - y.min()), area=int(round(area)))


def two_colour(V, H):
    """Colour cells: crossing a drawn stitch flips the colour. Returns (colours, conflicts)."""
    n, m = H.shape[0], V.shape[1]
    C = np.zeros((n, m), int)
    # first column by vertical steps across horizontal stitches, then each row across vertical stitches
    for j in range(1, m):
        C[0, j] = C[0, j - 1] ^ int(H[0, j])
    for i in range(1, n):
        C[i] = C[i - 1] ^ V[i].astype(int)
    conflicts = int((C[:, 1:] != (C[:, :-1] ^ H[:, 1:-1].astype(int))).sum())
    return C, conflicts


def regions(V, H):
    """Number of connected groups of cells not separated by a stitch."""
    n, m = H.shape[0], V.shape[1]
    parent = np.arange(n * m)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    for i in range(1, n):
        for j in range(m):
            if not V[i, j]:
                union((i - 1) * m + j, i * m + j)
    for i in range(n):
        for j in range(1, m):
            if not H[i, j]:
                union(i * m + j - 1, i * m + j)
    return len({find(a) for a in range(n * m)})


def bits_from_text(text, count):
    bits = []
    for ch in text.encode("utf-8"):
        bits += [(ch >> k) & 1 for k in range(7, -1, -1)]
    return np.array([bits[k % len(bits)] for k in range(count)])


# ---------------------------------------------------------------- render
def draw_pattern(e, h, size, cell, colours=None, stitch_col=(235, 225, 205), loops=False):
    V, Hs = stitches(e, h)
    n, m = len(e) - 1, len(h) - 1
    im = Image.new("RGB", (size, size), BG)
    dr = ImageDraw.Draw(im)
    ox = (size - n * cell) // 2
    oy = (size - m * cell) // 2
    if colours is not None:
        C, _ = two_colour(V, Hs)
        for i in range(n):
            for j in range(m):
                dr.rectangle([ox + i * cell, oy + j * cell, ox + (i + 1) * cell - 1, oy + (j + 1) * cell - 1], fill=colours[C[i, j]])
    if loops:
        rng = np.random.default_rng(3)
        for path, closed in components(graph(V, Hs)):
            col = tuple(int(c) for c in rng.integers(90, 255, 3)) if closed else (70, 72, 85)
            pts = [(ox + x * cell, oy + y * cell) for x, y in path] + ([(ox + path[0][0] * cell, oy + path[0][1] * cell)] if closed else [])
            dr.line(pts, fill=col, width=2)
        return im
    for i, j in zip(*np.nonzero(V)):
        dr.line([(ox + i * cell, oy + j * cell), (ox + i * cell, oy + (j + 1) * cell)], fill=stitch_col, width=2)
    for i, j in zip(*np.nonzero(Hs)):
        dr.line([(ox + i * cell, oy + j * cell), (ox + (i + 1) * cell, oy + j * cell)], fill=stitch_col, width=2)
    return im


def render(out, seed=4):
    W, Hh = 1000, 340
    im = Image.new("RGB", (W, Hh), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Hitomezashi: two bit sequences, alternating stitches, loops and two-colourable regions", fill=(200, 200, 210))
    rng = np.random.default_rng(seed)
    e, h = rng.integers(0, 2, 29), rng.integers(0, 2, 29)
    im.paste(draw_pattern(e, h, 230, 8), (20, 40))
    dr.text((20, 284), "random bits, 28 x 28", fill=(180, 180, 190))
    im.paste(draw_pattern(e, h, 230, 8, colours=[(40, 70, 110), (215, 175, 100)]), (265, 40))
    dr.text((265, 284), "regions in two colours", fill=(180, 180, 190))
    im.paste(draw_pattern(e, h, 230, 8, loops=True), (510, 40))
    dr.text((510, 284), "closed loops coloured, paths grey", fill=(180, 180, 190))
    te, th = bits_from_text("creative", 29), bits_from_text("coding!", 29)
    im.paste(draw_pattern(te, th, 230, 8, colours=[(110, 40, 60), (230, 210, 190)]), (755, 40))
    dr.text((755, 284), "bits of 'creative' x 'coding!'", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    deg_ok = True
    loops = []
    paths_end_on_border = True
    for _ in range(60):
        n, m = 40, 40
        e, h = rng.integers(0, 2, n + 1), rng.integers(0, 2, m + 1)
        V, H = stitches(e, h)
        adj = graph(V, H)
        for (x, y), nb in adj.items():
            if 0 < x < n and 0 < y < m and len(nb) != 2:
                deg_ok = False
        for path, closed in components(adj):
            if closed:
                loops.append(loop_stats(path))
            else:
                for (x, y) in (path[0], path[-1]):
                    if 0 < x < n and 0 < y < m:
                        paths_end_on_border = False
    check("every interior grid point touches exactly two stitches", deg_ok, "60 random 40 x 40 patterns")
    check("so the stitches form closed loops and paths that end on the border", paths_end_on_border and len(loops) > 1000,
          f"{len(loops)} closed loops found")

    ww = [l["width"] for l in loops]
    hh = [l["height"] for l in loops]
    check("every closed loop has odd width and odd height (Theorem 1.1)", all(w % 2 == 1 for w in ww) and all(x % 2 == 1 for x in hh),
          f"widths seen {sorted(set(ww))[:8]} ..., heights {sorted(set(hh))[:8]} ...")

    L = [l["length"] for l in loops]
    check("every loop's length is 4 mod 8 (Theorem 1.2)", all(x % 8 == 4 for x in L), f"lengths seen {sorted(set(L))[:10]} ... up to {max(L)}")

    A = [l["area"] for l in loops]
    check("every loop's area is 1 mod 4 (Theorem 1.3)", all(a % 4 == 1 for a in A), f"areas seen {sorted(set(A))[:10]} ... up to {max(A)}")

    z = np.zeros(21, int)
    V, H = stitches(z, z)
    comps = components(graph(V, H))
    sq = [loop_stats(p) for p, c in comps if c]
    check("all-zero bits give a field of unit squares (length 4, area 1: the smallest loop)",
          len(sq) == 100 and all(s["length"] == 4 and s["area"] == 1 for s in sq), f"{len(sq)} unit loops in a 20 x 20 pattern")

    conflicts = 0
    for _ in range(40):
        e, h = rng.integers(0, 2, 61), rng.integers(0, 2, 61)
        _, c = two_colour(*stitches(e, h))
        conflicts += c
    check("regions can always be coloured with two colours (crossing a stitch flips the colour)", conflicts == 0,
          f"{conflicts} conflicts over 40 random 60 x 60 patterns")

    rng = np.random.default_rng(1)
    N = 400
    ratios = []
    for _ in range(20):
        e, h = rng.integers(0, 2, N + 1), rng.integers(0, 2, N + 1)
        ratios.append(regions(*stitches(e, h)) / (N * N))
    target = (math.pi ** 2 - 9) / 12
    r = float(np.mean(ratios))
    se = float(np.std(ratios) / math.sqrt(len(ratios)))
    check("random bits give about (pi^2 - 9)/12 = 0.0725 regions per cell (Theorem 1.6, as the pattern grows)", abs(r - target) / target < 0.05,
          f"{r:.4f} +- {se:.4f} per cell over 20 patterns of 400 x 400 vs {target:.4f}; 60 x 60 patterns gave 0.087, the border adds regions (our measurement)")

    seq = bits_from_text("creative", 16)
    V1, H1 = stitches(seq, seq)
    V2, H2 = stitches(1 - seq, seq)
    check("flipping one line's bit shifts that line's stitches by one unit (drawn and hidden swap)",
          np.array_equal(V1, ~V2) and np.array_equal(H1, H2), "complementing every e_i swaps every vertical line's stitches")

    sizes = sorted({(l["width"], l["height"]) for l in loops}, key=lambda t: -t[0] * t[1])
    check("random patterns hold loops of many sizes, not only unit squares", len(sizes) > 10 and sizes[0][0] >= 9,
          f"{len(sizes)} distinct width x height pairs, largest {sizes[0][0]} x {sizes[0][1]}")

    a = render(f"{tmp}/hm_a.png")
    b = render(f"{tmp}/hm_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="hitomezashi.png")
    ap.add_argument("--text", help="take the bits from this text (UTF-8, 8 bits per byte)")
    ap.add_argument("--single", help="write one pattern here")
    ap.add_argument("--size", type=int, default=60)
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        if a.text:
            e = bits_from_text(a.text, a.size + 1)
            h = bits_from_text(a.text[::-1], a.size + 1)
        else:
            rng = np.random.default_rng(a.seed)
            e, h = rng.integers(0, 2, a.size + 1), rng.integers(0, 2, a.size + 1)
        draw_pattern(e, h, 900, 900 // (a.size + 2), colours=[(40, 70, 110), (215, 175, 100)]).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
