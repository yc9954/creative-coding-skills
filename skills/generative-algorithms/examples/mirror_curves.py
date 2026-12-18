#!/usr/bin/env python3
"""Mirror curves: kolam, sona (lusona) and Celtic-knot line drawings around a grid of dots.

Take an a x b grid of cells with a dot in the middle of each cell. A light ray leaves the midpoint of a
cell edge at 45 degrees and runs to the next edge midpoint, around the dot. The outer border is a mirror,
so the ray bounces back in. Inside, the ray crosses straight over an edge unless a two-sided mirror sits
at its midpoint: either along the edge, or across it. Followed long enough the ray comes back to where it
started and closes a curve. Every diagonal step (four around each dot) is used exactly once, so the set
of closed curves is a complete line drawing: a Tamil sikku kolam if you round it and draw it in white on
the ground, a Chokwe sona if you trace it in sand, a Celtic knot if you weave it over and under.

Facts this file uses and checks (Jablan, Radovic, Sazdanovic and Zekovic, "Mirror-curves and knot
mosaics", arXiv:1106.3784; the "Mirror curves" pages of the Visual Mathematics journal at mi.sanu.ac.rs;
Wikipedia, "Kolam"):

  - with no inner mirrors an a x b grid gives gcd(a, b) separate curves (Gerdes);
  - a mirror at a crossing of two different curves joins them into one; a mirror at a crossing of a
    curve with itself either keeps the count or splits that curve into two;
  - so a single curve needs at least gcd(a, b) - 1 mirrors, and the grid has 2ab - a - b inner edges to
    put mirrors on;
  - kolams loop once around each dot and come back to the start; they are drawn symmetric.

Symmetric kolams (our measurement, random search in this file): mirrors placed in orbits of the 4 quarter
turns reach a single line on odd n x n grids; on even grids the search stops at 2 curves, and orbits of all
8 symmetries of the square (turns plus reflections) never get below n curves.

The over/under rule for the knot look (strand going up-right passes over on horizontal edges, under on
vertical ones) is our own; the self-test shows that it alternates along every curve, mirrors or not.

  python3 mirror_curves.py --out mirror_curves.png
  python3 mirror_curves.py --size 9 --svg kolam.svg        # one-line kolam with 4-fold turn symmetry (odd size)
  python3 mirror_curves.py --selftest                      # 11 checks

Written from those sources; no code copied.
"""
import argparse
import math
import random
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)

# Edge midpoints in doubled integer coordinates on an a x b grid (x: 0..2a, y: 0..2b):
#   horizontal edge midpoints (odd x, even y), vertical edge midpoints (even x, odd y);
#   cell (i, j) has its dot at (2i + 1, 2j + 1). A ray moves by (+-1, +-1) per step.


def inner_edges(a, b):
    out = [(2 * i + 1, 2 * j) for i in range(a) for j in range(1, b)]
    out += [(2 * i, 2 * j + 1) for i in range(1, a) for j in range(b)]
    return out


def all_steps(a, b):
    segs = set()
    for i in range(a):
        for j in range(b):
            B, T, L, R = (2 * i + 1, 2 * j), (2 * i + 1, 2 * j + 2), (2 * i, 2 * j + 1), (2 * i + 2, 2 * j + 1)
            for p, q in ((B, R), (R, T), (T, L), (L, B)):
                segs.add((min(p, q), max(p, q)))
    return segs


def trace(a, b, mirrors):
    """All closed curves of an a x b grid. mirrors: {midpoint: 'c' (along the edge) or 'p' (across it)}.

    Returns a list of curves; each is the list of edge midpoints the ray passes, in order (closed)."""
    todo = all_steps(a, b)
    used = set()
    curves = []

    def turn(P, dx, dy):
        X, Y = P
        if Y % 2 == 0:  # on a horizontal edge
            m = "c" if Y in (0, 2 * b) else mirrors.get(P)
            return (dx, -dy) if m == "c" else (-dx, dy) if m == "p" else (dx, dy)
        m = "c" if X in (0, 2 * a) else mirrors.get(P)
        return (-dx, dy) if m == "c" else (dx, -dy) if m == "p" else (dx, dy)

    for s0 in sorted(todo):
        if s0 in used:
            continue
        p, q = s0
        dx, dy = (1 if q[0] > p[0] else -1), (1 if q[1] > p[1] else -1)
        start, P, pts = (p, dx, dy), p, []
        while True:
            Q = (P[0] + dx, P[1] + dy)
            s = (min(P, Q), max(P, Q))
            if s in used:
                raise RuntimeError("a step was used twice")
            used.add(s)
            pts.append(P)
            P = Q
            dx, dy = turn(P, dx, dy)
            if (P, dx, dy) == start:
                break
        curves.append(pts)
    if used != todo:
        raise RuntimeError("some steps were never reached")
    return curves


def owners(curves):
    own = {}
    for k, c in enumerate(curves):
        for P in c:
            own.setdefault(P, set()).add(k)
    return own


def join_all(a, b, rng, mirrors=None, max_mirrors=None):
    """Add mirrors only at crossings of two different curves until one curve is left."""
    mirrors = dict(mirrors or {})
    added = 0
    while True:
        cs = trace(a, b, mirrors)
        if len(cs) == 1 or (max_mirrors is not None and added >= max_mirrors):
            return mirrors, added
        own = owners(cs)
        cand = [e for e in inner_edges(a, b) if e not in mirrors and len(own[e]) == 2]
        e = rng.choice(cand)
        mirrors[e] = rng.choice("cp")
        added += 1


def orbit(n, P, mirror=False):
    """The midpoint P under the quarter turns of an n x n grid (centre (n, n) in doubled coords);
    with mirror=True also under its reflections (all 8 symmetries of the square)."""
    X, Y = P
    pts = {P}
    for _ in range(4):
        X, Y = 2 * n - Y, X
        pts.add((X, Y))
        if mirror:
            pts.add((2 * n - X, Y))
    return pts


def symmetric_kolam(n, seed=0, mirror=False, iters=3000):
    """Mirrors with 4-fold rotational symmetry (8-fold with mirror=True) on an n x n grid, searched to
    leave as few curves as possible: change a random orbit (add 'c', add 'p' or remove) and keep the change
    when the curve count does not go up. Returns (mirrors, number of curves)."""
    rng = random.Random(seed)
    orbits, seen = [], set()
    for e in inner_edges(n, n):
        if e not in seen:
            o = orbit(n, e, mirror)
            seen |= o
            orbits.append(sorted(o))
    mirrors = {}
    best = len(trace(n, n, mirrors))
    for _ in range(iters):
        if best == 1:
            break
        o, t = rng.choice(orbits), rng.choice("cpx")
        trial = dict(mirrors)
        for e in o:
            if t == "x":
                trial.pop(e, None)
            else:
                trial[e] = t
        k = len(trace(n, n, trial))
        if k <= best:
            mirrors, best = trial, k
    return mirrors, best


def crossings(a, b, mirrors, curve):
    """(midpoint, diagonal sign) for every crossing the curve passes straight through."""
    out = []
    n = len(curve)
    for k, P in enumerate(curve):
        X, Y = P
        if X in (0, 2 * a) or Y in (0, 2 * b) or P in mirrors:
            continue
        Q = curve[(k + 1) % n]
        out.append((P, (Q[0] - X) * (Q[1] - Y)))
    return out


def is_over(P, sign):
    """Our weave rule: the up-right strand (sign +1) is on top at horizontal edges, below at vertical ones."""
    return (P[1] % 2 == 0) == (sign > 0)


def chaikin(pts, it=3):
    P = np.asarray(pts, float)
    for _ in range(it):
        Q = 0.75 * P + 0.25 * np.roll(P, -1, 0)
        R = 0.25 * P + 0.75 * np.roll(P, -1, 0)
        P = np.empty((2 * len(Q), 2))
        P[0::2], P[1::2] = Q, R
    return P


def smooth_curve(curve):
    """Rounded kolam stroke in cell units (dot (i, j) sits at (i + 0.5, j + 0.5))."""
    return chaikin(np.asarray(curve, float) / 2.0, 3)


# ---------------------------------------------------------------- drawing
def draw_dots(dr, a, b, ox, oy, s, col=(150, 150, 165), r=2):
    for i in range(a):
        for j in range(b):
            x, y = ox + (i + 0.5) * s, oy + (j + 0.5) * s
            dr.ellipse([x - r, y - r, x + r, y + r], fill=col)


def panel_box(a, b, S):
    s = (S - 20) / max(a, b)
    return s, (S - a * s) / 2, (S - b * s) / 2


def render(out, seed=0):
    W, H, S = 1000, 340, 300
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    pan = (20, 350, 680)
    cols = [(233, 120, 80), (70, 160, 210), (236, 220, 170), (130, 190, 100), (200, 90, 150), (220, 190, 70)]
    # 1 no inner mirrors: gcd(4, 6) = 2 curves
    a, b = 6, 4
    s, ox, oy = panel_box(a, b, S)
    ox += pan[0]
    oy += 10
    for k, c in enumerate(trace(a, b, {})):
        pts = [(ox + x / 2 * s, oy + y / 2 * s) for x, y in np.asarray(c + c[:1], float)]
        dr.line(pts, fill=cols[k], width=3, joint="curve")
    draw_dots(dr, a, b, ox, oy, s)
    # 2 symmetric kolam, one rounded white line
    n = 9
    mir, _ = symmetric_kolam(n, seed)
    cs = trace(n, n, mir)
    s, ox, oy = panel_box(n, n, S)
    ox += pan[1]
    oy += 10
    for c in cs:
        P = smooth_curve(c)
        pts = [(ox + x * s, oy + y * s) for x, y in np.vstack([P, P[:1]])]
        dr.line(pts, fill=(240, 236, 225), width=3, joint="curve")
    draw_dots(dr, n, n, ox, oy, s, col=(240, 236, 225), r=3)
    n_kolam = len(cs)
    # 3 Celtic weave: random mirrors joined into one curve, drawn over and under
    rng = random.Random(seed + 7)
    a, b = 8, 6
    base = {e: rng.choice("cp") for e in rng.sample(inner_edges(a, b), 10)}
    mir3, _ = join_all(a, b, rng, base)
    cs3 = trace(a, b, mir3)
    s, ox, oy = panel_box(a, b, S)
    ox += pan[2]
    oy += 10

    def P2(x, y):
        return ox + x / 2 * s, oy + y / 2 * s
    band, edge = max(4, int(s * 0.28)), (14, 15, 20)
    for k, c in enumerate(cs3):
        pts = [P2(*p) for p in c + c[:1]]
        dr.line(pts, fill=edge, width=band + 4, joint="curve")
        dr.line(pts, fill=cols[(k + 2) % len(cols)], width=band, joint="curve")
    # redraw the over-strand through each crossing on top, with a dark rim
    for k, c in enumerate(cs3):
        n_ = len(c)
        for idx, P in enumerate(c):
            if P[0] in (0, 2 * a) or P[1] in (0, 2 * b) or P in mir3:
                continue
            Q, R = c[(idx + 1) % n_], c[idx - 1]
            sign = (Q[0] - P[0]) * (Q[1] - P[1])
            if not is_over(P, sign):
                continue
            A = P2(P[0] + 0.55 * (R[0] - P[0]), P[1] + 0.55 * (R[1] - P[1]))
            B = P2(P[0] + 0.55 * (Q[0] - P[0]), P[1] + 0.55 * (Q[1] - P[1]))
            dr.line([A, B], fill=edge, width=band + 4)
            dr.line([A, B], fill=cols[(k + 2) % len(cols)], width=band)
    labels = ("6 x 4 dots, no mirrors: gcd = 2 curves", f"9 x 9 kolam, 4-fold turn: {n_kolam} line",
              f"8 x 6 knot: {len(cs3)} curve, woven over/under")
    for x, t in zip(pan, labels):
        dr.text((x, 324), t, fill=(200, 200, 210))
    im.save(out)
    return im


def write_svg(path, n, seed=0, cell=10.0, margin=10.0):
    """Symmetric kolam on n x n dots: one closed path per curve plus small circles for the dots (mm)."""
    cs = trace(n, n, symmetric_kolam(n, seed)[0])
    size = n * cell + 2 * margin
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}mm" height="{size}mm" viewBox="0 0 {size} {size}">',
             '<g id="line" fill="none" stroke="black" stroke-width="0.4">']
    for c in cs:
        P = smooth_curve(c) * cell + margin
        d = "M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in P) + " Z"
        parts.append(f'<path d="{d}"/>')
    parts.append('</g><g id="dots" fill="none" stroke="black" stroke-width="0.4">')
    for i in range(n):
        for j in range(n):
            parts.append(f'<circle cx="{margin + (i + 0.5) * cell:.3f}" cy="{margin + (j + 0.5) * cell:.3f}" r="0.6"/>')
    parts.append("</g></svg>\n")
    svg = "\n".join(parts)
    with open(path, "w") as f:
        f.write(svg)
    return svg, len(cs)


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 gcd rule
    bad = [(a, b) for a in range(1, 13) for b in range(1, 13) if len(trace(a, b, {})) != math.gcd(a, b)]
    check("no inner mirrors: an a x b grid gives gcd(a, b) curves (a, b = 1..12)", not bad,
          f"144 grids, mismatches: {bad or 'none'}")

    # 2 every step used once, every curve closed, 4ab steps in all
    rng = random.Random(1)
    ok, total = True, 0
    for _ in range(60):
        a, b = rng.randint(1, 9), rng.randint(1, 9)
        inner = inner_edges(a, b)
        mir = {e: rng.choice("cp") for e in rng.sample(inner, rng.randint(0, len(inner)))}
        cs = trace(a, b, mir)  # raises if a step repeats or is missed
        steps = sum(len(c) for c in cs)
        closed = all(abs(c[0][0] - c[-1][0]) == 1 and abs(c[0][1] - c[-1][1]) == 1 for c in cs)
        ok &= steps == 4 * a * b and closed
        total += steps
    check("random mirror sets: every diagonal step used exactly once, all curves closed", ok,
          f"60 grids up to 9 x 9, {total} steps traced")

    # 3 mirror rule at crossings
    rng = random.Random(2)
    tally = {}
    for _ in range(400):
        a, b = rng.randint(2, 8), rng.randint(2, 8)
        inner = inner_edges(a, b)
        mir = {e: rng.choice("cp") for e in rng.sample(inner, rng.randint(0, len(inner) // 3))}
        cs = trace(a, b, mir)
        own = owners(cs)
        free = [e for e in inner if e not in mir]
        if not free:
            continue
        e = rng.choice(free)
        m2 = dict(mir)
        m2[e] = rng.choice("cp")
        key = ("two curves" if len(own[e]) == 2 else "one curve", len(trace(a, b, m2)) - len(cs))
        tally[key] = tally.get(key, 0) + 1
    ok = set(tally) <= {("two curves", -1), ("one curve", 0), ("one curve", 1)} and len(tally) == 3
    check("a mirror joins two different curves; at a self-crossing it keeps or splits", ok,
          ", ".join(f"{k[0]} {k[1]:+d}: {v}" for k, v in sorted(tally.items())))

    # 4 one curve with exactly gcd - 1 mirrors
    rows = []
    rng = random.Random(3)
    for a, b in ((4, 6), (6, 9), (8, 12), (12, 12), (10, 15)):
        mir, added = join_all(a, b, rng)
        rows.append((a, b, added, math.gcd(a, b) - 1, len(trace(a, b, mir))))
    ok = all(add == want and k == 1 for _, _, add, want, k in rows)
    check("joining at crossings of different curves: one curve after gcd(a, b) - 1 mirrors", ok,
          "; ".join(f"{a}x{b}: {add} mirrors" for a, b, add, _, _ in rows))

    # 5 inner edge count = 2ab - a - b
    ok = all(len(inner_edges(a, b)) == 2 * a * b - a - b for a in range(1, 10) for b in range(1, 10))
    check("places for inner mirrors = 2ab - a - b", ok, "a, b = 1..9")

    # 6 the weave alternates over, under, over along every curve (our rule)
    rng = random.Random(4)
    curves_seen = fails = 0
    for _ in range(200):
        a, b = rng.randint(2, 9), rng.randint(2, 9)
        inner = inner_edges(a, b)
        mir = {e: rng.choice("cp") for e in rng.sample(inner, rng.randint(0, len(inner) // 2))}
        for c in trace(a, b, mir):
            ov = [is_over(P, sg) for P, sg in crossings(a, b, mir, c)]
            curves_seen += 1
            fails += len(ov) > 1 and any(ov[i] == ov[(i + 1) % len(ov)] for i in range(len(ov)))
    check("weave rule alternates over/under along every curve, with mirrors (our rule)", fails == 0,
          f"{curves_seen} curves on 200 random grids, {fails} with two overs or two unders in a row")

    # 7 rounded kolam line keeps clear of the dots
    mir, _ = symmetric_kolam(9, 0)
    dmin = 9.0
    for c in trace(9, 9, mir):
        P = smooth_curve(c)
        dots = np.floor(P).clip(0, 8) + 0.5  # the dot of the cell the point is in is the nearest one
        dmin = min(dmin, float(np.hypot(*(P - dots).T).min()))
    check("rounded (Chaikin) kolam line stays at least 0.25 cell from every dot", dmin >= 0.25,
          f"closest approach {dmin:.3f} cell (straight steps: 0.354)")

    # 8 the kolam: one line, unchanged by a quarter turn
    n = 9
    cs = trace(n, n, mir)
    segs = {(min(c[k], c[(k + 1) % len(c)]), max(c[k], c[(k + 1) % len(c)])) for c in cs for k in range(len(c))}

    def rot(P):
        return (2 * n - P[1], P[0])
    r_segs = {tuple(sorted((rot(p), rot(q)))) for p, q in segs}
    mir_ok = all(mir.get(rot(P)) == t for P, t in mir.items())
    check("9 x 9 kolam: one closed line around all 81 dots, mirrors and line unchanged by a quarter turn",
          len(cs) == 1 and mir_ok and r_segs == segs, f"{len(mir)} mirrors, {len(cs)} curve, {len(segs)} steps")

    # 9 which symmetric kolams can be one line (our measurement, random search)
    odd = [symmetric_kolam(m, sd)[1] for m in (5, 7, 9) for sd in range(4)]
    even = [symmetric_kolam(m, 0, iters=800)[1] for m in (6, 8)]
    d4 = [symmetric_kolam(m, 0, mirror=True, iters=800)[1] for m in (5, 7)]
    ok = all(k == 1 for k in odd) and min(even) >= 2 and d4 == [5, 7]
    check("4-fold turn: odd sizes reach one line, even sizes stop at 2; adding reflections stays at n "
          "(our measurement)", ok, f"odd 5/7/9: {odd}; even 6/8: {even}; with reflections 5/7: {d4}")

    # 10 SVG: one path per curve, one circle per dot
    svg, k = write_svg(f"{tmp}/kolam_test.svg", 7, 0)
    root = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"
    paths = root.findall(f".//{ns}path")
    circles = root.findall(f".//{ns}circle")
    check("SVG: one closed path per curve and a circle per dot", len(paths) == k and len(circles) == 49 and
          all(p.get("d").endswith("Z") for p in paths), f"{len(paths)} path(s), {len(circles)} dots")

    # 11 render
    a_ = render(f"{tmp}/mc_a.png")
    b_ = render(f"{tmp}/mc_b.png")
    A_, B_ = np.asarray(a_, float), np.asarray(b_, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="mirror_curves.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--size", type=int, default=9, help="dots per side for --svg")
    ap.add_argument("--svg", help="also write a symmetric kolam as SVG paths")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")
    if a.svg:
        _, k = write_svg(a.svg, a.size, a.seed)
        print(f"wrote {a.svg} ({k} line(s))")


if __name__ == "__main__":
    main()
