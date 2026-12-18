#!/usr/bin/env python3
"""Dragon curves: the Heighway dragon from paper folding, its tilings, the twindragon and the terdragon.

Fold a strip of paper in half n times, always the same way, and open every fold to a right angle: the
edge of the strip is the order-n Heighway dragon, 2^n unit steps. Turn k (k = 1 .. 2^n - 1) is the
regular paperfolding sequence: write k = m 2^j with m odd; turn one way if m = 1 (mod 4), the other way
if m = 3 (mod 4). So the whole curve is one line of numpy, no recursion and no L-system string.

Facts this file checks (Wikipedia 'Dragon curve' and 'Regular paperfolding sequence'; marked lines are
our measurement):
  - the fold-and-unfold construction (copy, append a turn, append the reversed copy with turns swapped)
    and the substitution 11->1101, 01->1001, 10->1100, 00->1000 give the same sequence as the
    lowest-set-bit rule; the word never has four equal symbols in a row.
  - the curve never uses a lattice edge twice; it touches itself at corners but never crosses.
  - start-to-end distance is sqrt(2)^n and the direction turns 45 degrees per order.
  - the enclosed area of the limit is 1/2 of the square on the start-to-end segment. The squares inside
    the order-n curve approach 2^n / 2 slowly; inside + boundary / 4 is already within 0.1% at n = 16
    (our measurement).
  - boundary edges grow by about 1.70 per order, so the boundary dimension is about 2 log2(1.70) = 1.53
    (our measurement; the ratio is still falling slowly at n = 16).
  - four dragons turned 90 degrees about their common start share no edge and cover every lattice edge
    near that point (our measurement).
  - twindragon L-system (90 degrees, axiom FX+FX+, X -> X+YF, Y -> FX-Y) closes into a loop; terdragon
    (120 degrees, F -> F+F-F) has 3^n steps and never repeats an edge.

  python3 dragon_curve.py --out dragon.png
  python3 dragon_curve.py --selftest      # 11 checks

Written from those two Wikipedia articles; no code copied.
"""
import argparse
import colorsys
import math
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
STEPS = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)])


def turns(n):
    """Paperfolding turns for k = 1 .. 2^n - 1: +1 (left) or -1 (right)."""
    k = np.arange(1, 2 ** n, dtype=np.int64)
    m = k // (k & -k)
    return np.where(m % 4 == 1, -1, 1)


def turns_by_folding(n):
    s = []
    for _ in range(n):
        s = s + [-1] + [-t for t in reversed(s)]
    return np.array(s)


def word_by_substitution(length):
    w = "11"
    rules = {"11": "1101", "01": "1001", "10": "1100", "00": "1000"}
    while len(w) < length:
        w = "".join(rules[w[i:i + 2]] for i in range(0, len(w), 2))
    return w[:length]


def dragon(n, rot=0):
    """Lattice points of the order-n dragon starting at the origin heading in direction rot (0..3)."""
    d = np.concatenate([[rot], (rot + np.cumsum(turns(n))) % 4])
    return np.vstack([[0, 0], np.cumsum(STEPS[d], 0)])


def edge_set(P):
    return {(min(a, b), max(a, b)) for a, b in zip(map(tuple, P[:-1]), map(tuple, P[1:]))}


def inside_and_boundary(P):
    """Unit squares the curve encloses (not reachable from outside without crossing it), and how many curve
    edges touch the outside."""
    E = edge_set(P)
    x0, y0 = P.min(0) - 1
    x1, y1 = P.max(0) + 1
    W, H = x1 - x0, y1 - y0
    ext = np.zeros((W, H), bool)
    ext[0, 0] = True
    q = deque([(0, 0)])
    while q:
        i, j = q.popleft()
        x, y = i + x0, j + y0
        for di, dj, wall in ((1, 0, ((x + 1, y), (x + 1, y + 1))), (-1, 0, ((x, y), (x, y + 1))),
                             (0, 1, ((x, y + 1), (x + 1, y + 1))), (0, -1, ((x, y), (x + 1, y)))):
            a, b = i + di, j + dj
            if 0 <= a < W and 0 <= b < H and not ext[a, b] and wall not in E:
                ext[a, b] = True
                q.append((a, b))
    bnd = 0
    for (xa, ya), (xb, yb) in E:
        sides = [(xa, ya), (xa, ya - 1)] if ya == yb else [(xa, ya), (xa - 1, ya)]
        bnd += any(0 <= sx - x0 < W and 0 <= sy - y0 < H and ext[sx - x0, sy - y0] for sx, sy in sides)
    return int((~ext).sum()), bnd


def lsystem(axiom, rules, n):
    s = axiom
    for _ in range(n):
        s = "".join(rules.get(c, c) for c in s)
    return s


def turtle(s, angle_steps):
    """Draw F as a unit step; + and - turn by one step of 360/angle_steps degrees. Returns float points
    and integer direction indices, so lattice edges can be compared exactly."""
    d, pts, keys = 0, [(0.0, 0.0)], [tuple([0] * angle_steps)]
    unit = [(math.cos(2 * math.pi * k / angle_steps), math.sin(2 * math.pi * k / angle_steps)) for k in range(angle_steps)]
    ipos = [0] * angle_steps
    for c in s:
        if c == "F":
            ipos[d] += 1
            x = pts[-1][0] + unit[d][0]
            y = pts[-1][1] + unit[d][1]
            pts.append((x, y))
            keys.append(tuple(ipos))
        elif c == "+":
            d = (d + 1) % angle_steps
        elif c == "-":
            d = (d - 1) % angle_steps
    return np.array(pts), keys


def tri_key(ip):
    """Integer point on the triangular lattice from step counts in the 3 directions (120 degrees)."""
    a, b, c = ip
    return (a - c, b - c)


def colours(n, hue0):
    return [tuple(int(255 * v) for v in colorsys.hsv_to_rgb((hue0 + 0.35 * t) % 1, 0.65, 0.95))
            for t in np.linspace(0, 1, n)]


def draw_path(d, P, ox, oy, s, cols, width=1):
    Q = [(ox + x * s, oy - y * s) for x, y in P]
    step = max(1, len(Q) // len(cols))
    for i in range(len(Q) - 1):
        d.line([Q[i], Q[i + 1]], fill=cols[min(i // step, len(cols) - 1)], width=width)


def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    hue = (0.55 + 0.13 * seed) % 1
    # 1: order-14 dragon, coloured along its length
    P = dragon(14)
    lo, hi = P.min(0), P.max(0)
    s = 290 / (hi - lo).max()
    draw_path(d, P - lo, 25, 315, s, colours(64, hue))
    # 2: four order-12 dragons around one point
    fours = [(230, 180, 70), (40, 110, 160), (220, 70, 90), (90, 170, 120)]
    s2 = 2.0   # the four order-12 dragons span -74..74 lattice units
    for r in range(4):
        draw_path(d, dragon(12, r), 500, 170, s2, [fours[r]])
    # 3: terdragon order 6 and twindragon order 9
    pts, _ = turtle(lsystem("F", {"F": "F+F-F"}, 6), 3)
    lo, hi = pts.min(0), pts.max(0)
    s3 = 140 / (hi - lo).max()
    Q = [(690 + (x - lo[0]) * s3, 160 - (y - lo[1]) * s3) for x, y in pts]
    d.line(Q, fill=(220, 200, 160), width=1)
    tw, _ = turtle(lsystem("FX+FX+", {"X": "X+YF", "Y": "FX-Y"}, 9), 4)
    lo, hi = tw.min(0), tw.max(0)
    s4 = 150 / (hi - lo).max()
    Q = [(800 + (x - lo[0]) * s4, 318 - (y - lo[1]) * s4) for x, y in tw]
    d.line(Q, fill=(150, 120, 220), width=1)
    d.text((25, 324), "Heighway dragon, order 14", fill=(200, 200, 210))
    d.text((355, 324), "four dragons around one point", fill=(200, 200, 210))
    d.text((690, 175), "terdragon", fill=(200, 200, 210))
    d.text((700, 324), "twindragon", fill=(200, 200, 210))
    im.save(out)
    return im


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 three constructions of the turn sequence agree
    n = 12
    t = turns(n)
    fold = turns_by_folding(n)
    w = word_by_substitution(len(t))
    sub = np.where(np.array(list(w)) == "1", -1, 1)
    check("lowest-set-bit rule = folding = substitution", np.array_equal(t, fold) and np.array_equal(t, sub),
          f"{len(t)} turns; first 15 as R/L: {''.join('R' if v < 0 else 'L' for v in t[:15])}")

    # 2 never four equal symbols in a row
    runs = max(len(r) for r in "".join("1" if v < 0 else "0" for v in turns(16)).replace("10", "1 0").replace("01", "0 1").split())
    check("paperfolding word: at most 3 equal symbols in a row", runs == 3, f"longest run {runs} in 65535 turns")

    # 3 every edge used once, 2^n steps
    ok = all(len(edge_set(dragon(k))) == 2 ** k for k in range(1, 17))
    check("no lattice edge is used twice", ok, "orders 1..16, edges = 2^n each")

    # 4 touches but never crosses: at a twice-visited point the two passes do not interleave
    P = dragon(14)
    first, cross, doubles = {}, 0, 0
    for i in range(1, len(P) - 1):
        key = tuple(P[i])
        if key in first:
            doubles += 1
            j = first[key]
            a = [tuple(P[j - 1] - P[j]), tuple(P[j + 1] - P[j])]
            b = [tuple(P[i - 1] - P[i]), tuple(P[i + 1] - P[i])]
            order = {tuple(v): k for k, v in enumerate(STEPS)}
            sa = sorted(order[v] for v in a)
            inside = [sa[0] < order[v] < sa[1] for v in b]
            cross += inside[0] != inside[1]
        else:
            first[key] = i
    max_visits = max(np.unique(P, axis=0, return_counts=True)[1])
    check("touches itself at corners but never crosses", cross == 0 and max_visits == 2,
          f"{doubles} points visited twice, 0 visited 3+ times, {cross} crossings")

    # 5 end point: distance sqrt(2)^n, turning 45 degrees per order
    ends = [dragon(k)[-1] for k in range(1, 13)]
    dist_ok = all(abs(math.hypot(*e) - 2 ** (k / 2)) < 1e-9 for k, e in zip(range(1, 13), ends))
    angs = [round(math.degrees(math.atan2(e[1], e[0]))) % 360 for e in ends[:8]]
    check("start-to-end distance sqrt(2)^n, direction turns 45 degrees per order", dist_ok and
          all((a2 - a1) % 360 in (45, 315) for a1, a2 in zip(angs, angs[1:])), f"angles for orders 1..8: {angs}")

    # 6 area -> 1/2: inside squares + boundary / 4 against 2^n / 2
    rows = []
    for k in (10, 13, 16):
        ins, bnd = inside_and_boundary(dragon(k))
        rows.append((k, ins / 2 ** k, (ins + bnd / 4) / 2 ** k, bnd))
    check("enclosed area tends to 1/2 (inside + boundary/4 within 0.5%)", abs(rows[-1][2] - 0.5) < 0.0025
          and rows[0][1] < rows[1][1] < rows[2][1] < 0.5,
          "; ".join(f"n={k}: inside {a:.3f}, corrected {c:.4f}" for k, a, c, _ in rows))

    # 7 boundary growth -> dimension about 1.52
    b14 = inside_and_boundary(dragon(14))[1]
    b15 = inside_and_boundary(dragon(15))[1]
    b16 = rows[-1][3]
    ratio = b16 / b15
    dim = 2 * math.log2(ratio)
    check("boundary grows ~1.70x per order: dimension ~1.53 (our measurement)", 1.6 < ratio < 1.75 and b15 / b14 > ratio,
          f"boundary edges {b14}, {b15}, {b16}; last ratio {ratio:.4f} -> dimension {dim:.3f}")

    # 8 four dragons about one point: disjoint and covering every edge near it
    k = 12
    sets = [edge_set(dragon(k, r)) for r in range(4)]
    disjoint = sum(len(s) for s in sets) == len(set().union(*sets))
    union = set().union(*sets)
    R = 12
    near = {((x, y), (x + 1, y)) for x in range(-R, R) for y in range(-R, R + 1) if x * x + y * y < 100} | \
           {((x, y), (x, y + 1)) for x in range(-R, R + 1) for y in range(-R, R) if x * x + y * y < 100}
    check("four dragons around a point: no shared edge, every nearby edge covered (our measurement)",
          disjoint and near <= union, f"{len(union)} edges; all {len(near)} edges within radius 10 of the start covered")

    # 9 twindragon closes into a loop and never repeats an edge
    s = lsystem("FX+FX+", {"X": "X+YF", "Y": "FX-Y"}, 10)
    pts, keys = turtle(s, 4)
    ik = [(a - c, b - dd) for a, b, c, dd in keys]
    E = {(min(p, q), max(p, q)) for p, q in zip(ik[:-1], ik[1:])}
    check("twindragon L-system closes and uses each edge once", ik[-1] == (0, 0) and len(E) == len(ik) - 1,
          f"{len(ik) - 1} steps, ends where it started")

    # 10 terdragon: 3^n steps, end at sqrt(3)^n, no repeated edge
    s = lsystem("F", {"F": "F+F-F"}, 7)
    pts, keys = turtle(s, 3)
    tk = [tri_key(k_) for k_ in keys]
    E = {(min(p, q), max(p, q)) for p, q in zip(tk[:-1], tk[1:])}
    check("terdragon: 3^n steps, end at sqrt(3)^n, no repeated edge", len(tk) - 1 == 3 ** 7 and len(E) == 3 ** 7
          and abs(np.linalg.norm(pts[-1]) - 3 ** 3.5) < 1e-6, f"{3 ** 7} steps, end distance {np.linalg.norm(pts[-1]):.3f}")

    # 11 render
    A_ = np.asarray(render(f"{tmp}/dr_a.png"), float)
    B_ = np.asarray(render(f"{tmp}/dr_b.png"), float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="dragon_curve.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
