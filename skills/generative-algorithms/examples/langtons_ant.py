#!/usr/bin/env python3
"""Langton's ant, multi-colour ants (rule strings like LLRR) and turmites.

An ant sits on a grid of white cells, facing up. Every step it reads the colour under it, turns, changes
that colour and moves one cell forward:

  - Langton's ant ("RL"): on white turn 90 degrees clockwise, on black turn counter-clockwise; flip the
    colour; step forward.
  - Turk and Propp's multi-colour ants: a rule string with one letter per colour, e.g. "LLRR". On colour c
    turn by letter c (L or R), then set the cell to colour c + 1 (mod the number of colours).
  - Turmites: the same idea with an internal state, i.e. a 2D Turing machine. A table indexed by
    (state, colour) gives (colour to write, turn, next state). Turns are relative: N (none), R, U (180
    degrees), L. An ant is a one-state turmite.

Facts this file uses and checks (Wikipedia, "Langton's ant" and "Turmite"):

  - from an all-white grid, Langton's ant makes simple, often symmetric patterns for a few hundred
    steps, then a pseudo-random blob until step 9,977, then a "highway" that repeats every 104 steps
    for ever. The self-test finds both numbers from the ant's own turn sequence.
  - the trajectory is always unbounded, whatever the starting cells (the Cohen-Kong theorem); that every
    finite start ends in a highway is observed, not proved.
  - rule strings made of pairs of equal letters (read cyclically, e.g. LLRR, RLLR) give patterns that
    become symmetric again and again; LRRRRRLLR fills a square around itself; RRLLLRLLLRRR builds a
    filled triangle that grows and moves after about 15,900 steps; LLRRRLRLRLLR makes a convoluted
    highway.
  - relative turmites are isotropic: rotating the starting direction rotates the whole drawing.

The stepping loop is plain Python over a flat bytearray (a few million steps per second on CPython in
our runs), so it runs anywhere; numpy is used only to look at the result.

  python3 langtons_ant.py --out langtons_ant.png
  python3 langtons_ant.py --rule LRRRRRLLR --steps 200000 --out square.png
  python3 langtons_ant.py --selftest             # 11 checks

Written from those two pages; no code copied.
"""
import argparse
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
DX = (0, 1, 0, -1)  # directions 0 = up, 1 = right, 2 = down, 3 = left; y grows downwards
DY = (-1, 0, 1, 0)
TURN = {"N": 0, "R": 1, "U": 2, "L": 3}  # added to the direction, so R is clockwise on screen


def ant_table(rule):
    """Rule string -> one-state turmite table: colour c turns by rule[c] and becomes c + 1 mod k."""
    rule = rule.upper()
    if len(rule) < 2 or any(ch not in "LR" for ch in rule):
        raise ValueError("an ant rule is 2 or more letters L / R, e.g. RL or LLRR")
    k = len(rule)
    return [[((c + 1) % k, TURN[rule[c]], 0) for c in range(k)]]


def run(table, steps, size=256, start=None, d=0, grid=None, state=0, trace=False):
    """Run a turmite for `steps` steps on a size x size grid (no wrap-around; raises if it leaves).

    table[state][colour] = (write, turn, next_state). Returns a dict with the grid (bytearray, row-major),
    the ant's x, y, direction and state, and with trace=True the direction after every step plus the
    positions (step 0 included)."""
    W = size
    g = bytearray(W * W) if grid is None else grid
    x, y = (W // 2, W // 2) if start is None else start
    k = len(table[0])
    flat = [table[s][c] for s in range(len(table)) for c in range(k)]
    s = state
    dirs = bytearray(steps) if trace else None
    xs = np.empty(steps + 1, np.int64) if trace else None
    ys = np.empty(steps + 1, np.int64) if trace else None
    if trace:
        xs[0], ys[0] = x, y
    for t in range(steps):
        p = y * W + x
        w, turn, s2 = flat[s * k + g[p]]
        d = (d + turn) & 3
        g[p] = w
        s = s2
        x += DX[d]
        y += DY[d]
        if not (0 <= x < W and 0 <= y < W):
            raise ValueError(f"the ant left the {W} x {W} grid at step {t + 1}; use a larger --size")
        if trace:
            dirs[t] = d
            xs[t + 1], ys[t + 1] = x, y
    return dict(grid=g, x=x, y=y, d=d, state=s, dirs=dirs, xs=xs, ys=ys, size=W)


def run_back(rule, steps, r):
    """Undo `steps` steps of an ant (one state) in place: step back, restore the colour, undo the turn."""
    k = len(rule)
    turns = [TURN[ch] for ch in rule.upper()]
    g, W, x, y, d = r["grid"], r["size"], r["x"], r["y"], r["d"]
    for _ in range(steps):
        x -= DX[d]
        y -= DY[d]
        p = y * W + x
        c = (g[p] - 1) % k
        g[p] = c
        d = (d - turns[c]) & 3
    r.update(x=x, y=y, d=d)
    return r


def as_array(r):
    W = r["size"]
    return np.frombuffer(bytes(r["grid"]), np.uint8).reshape(W, W)


def turns_of(r):
    """Relative turn taken at each step (0..3), from the trace of directions."""
    D = np.frombuffer(bytes(r["dirs"]), np.uint8).astype(int)
    return np.diff(np.r_[0, D]) % 4


def highway(r, period_max=200):
    """Onset of the eventual periodic turn sequence, its smallest period and the shift per period."""
    T = turns_of(r)
    n = len(T)
    best = None
    for p in range(1, period_max + 1):
        bad = np.nonzero(T[: n - p] != T[p:])[0]
        onset = int(bad[-1]) + 1 if len(bad) else 0
        if onset < n - 3 * p:  # the repeat must be seen at least three times
            best = (onset, p)
            break
    if best is None:
        return None
    onset, p = best
    dx = int(r["xs"][onset + p] - r["xs"][onset])
    dy = int(r["ys"][onset + p] - r["ys"][onset])
    return onset, p, dx, dy


def crop(A):
    ys, xs = np.nonzero(A)
    if not len(ys):
        return A[:0, :0]
    return A[ys.min(): ys.max() + 1, xs.min(): xs.max() + 1]


def symmetric(A):
    """Does the coloured part equal one of its mirror images or rotations (colours must match)?"""
    B = crop(A)
    if B.size == 0:
        return False
    cands = [np.fliplr(B), np.flipud(B), np.rot90(B, 2)]
    if B.shape[0] == B.shape[1]:
        cands += [B.T, np.rot90(B, 1), np.rot90(B, 3), np.rot90(B.T, 2)]
    return any(np.array_equal(B, C) for C in cands)


def symmetric_steps(rule, steps, size=128):
    """Steps (1..steps) after which an ant's drawing is symmetric."""
    tab = ant_table(rule)
    r = dict(grid=bytearray(size * size), x=size // 2, y=size // 2, d=0)
    out = []
    for t in range(1, steps + 1):
        r = run(tab, 1, size=size, start=(r["x"], r["y"]), d=r["d"], grid=r["grid"])
        if symmetric(as_array(r)):
            out.append(t)
    return out


def palette(k):
    """k colours: dark background for colour 0, then a warm-to-cool ramp."""
    base = np.array([[236, 220, 170], [233, 120, 80], [200, 70, 110], [120, 80, 170],
                     [70, 120, 200], [60, 170, 170], [120, 190, 100], [220, 190, 70]], float)
    cols = [np.array(BG, float) + 10]
    for i in range(1, k):
        cols.append(base[(i - 1) % len(base)])
    return np.array(cols, np.uint8)


def picture(A, k, S, pad=3, ant=None):
    B = crop(A)
    if ant is not None:  # keep the ant inside the frame
        ys, xs = np.nonzero(A)
        y0, y1 = min(ys.min(), ant[1]), max(ys.max(), ant[1])
        x0, x1 = min(xs.min(), ant[0]), max(xs.max(), ant[0])
        B = A[y0: y1 + 1, x0: x1 + 1]
    h, w = B.shape
    n = max(h, w) + 2 * pad
    Z = np.zeros((n, n), np.uint8)
    Z[(n - h) // 2:(n - h) // 2 + h, (n - w) // 2:(n - w) // 2 + w] = B
    img = Image.fromarray(palette(k)[Z]).resize((S, S), Image.NEAREST)
    im = Image.new("RGB", (S, S), BG)
    im.paste(img, (0, 0))
    return im


def render(out, seed=0, rule=None, steps=None, size=1024):
    if rule:  # one big panel of a chosen ant
        r = run(ant_table(rule), steps or 20000, size=size)
        im = picture(as_array(r), len(rule), 600)
        ImageDraw.Draw(im).text((8, 584), f"{rule.upper()}, {steps or 20000} steps", fill=(200, 200, 210))
        im.save(out)
        return im
    W, H, S = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    panels = []
    # 1 Langton's ant: blob, then the highway heading off diagonally
    r = run(ant_table("RL"), 11000, size=256)
    panels.append((picture(as_array(r), 2, S), "RL (Langton), 11000 steps: highway"))
    # 2 LLRR at a symmetric moment
    t_sym = max(symmetric_steps("LLRR", 2400, size=96))
    r = run(ant_table("LLRR"), t_sym, size=256)
    panels.append((picture(as_array(r), 4, S), f"LLRR, step {t_sym} (symmetric)"))
    # 3 LRRRRRLLR fills a square
    r = run(ant_table("LRRRRRLLR"), 150000, size=size)
    panels.append((picture(as_array(r), 9, S), "LRRRRRLLR, 150000 steps: square"))
    # 4 RRLLLRLLLRRR: the growing triangle
    r = run(ant_table("RRLLLRLLLRRR"), 60000, size=size)
    panels.append((picture(as_array(r), 12, S), "RRLLLRLLLRRR, 60000: triangle"))
    for k, (p, s) in enumerate(panels):
        im.paste(p, (20 + k * 245, 40))
        d.text((20 + k * 245, 284), s, fill=(200, 200, 210))
    d.text((20, 14), "Langton's ant and Turk-Propp multi-colour ants from an empty grid", fill=(150, 150, 165))
    im.save(out)
    return im


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 the rule, by hand: four right turns on white draw a 2x2 black square and bring the ant home
    r = run(ant_table("RL"), 4, size=16)
    A = as_array(r)
    ok = A.sum() == 4 and A[8:10, 8:10].all() and (r["x"], r["y"], r["d"]) == (8, 8, 0)
    check("first 4 steps of RL: 2x2 black square, ant back at the start facing up", ok,
          f"black cells {int(A.sum())}, ant at {(r['x'] - 8, r['y'] - 8)} facing {r['d']}")

    # 2-3 the highway: onset and period found from the turn sequence alone
    r = run(ant_table("RL"), 12000, size=256, trace=True)
    hw = highway(r)
    onset, per, dx, dy = hw
    check("RL from blank: periodic from step 9977 (Wikipedia: chaos until 9,977 steps)", onset == 9977,
          f"turn sequence repeats from step {onset}")
    check("highway period 104 steps, shifting 2 cells diagonally per period (shift: our measurement)",
          per == 104 and abs(dx) == 2 and abs(dy) == 2, f"smallest period {per}, shift ({dx}, {dy})")

    # 4 reversibility: run 11000 steps back and the grid is empty again
    r = run(ant_table("RL"), 11000, size=256)
    black = sum(r["grid"])
    run_back("RL", 11000, r)
    ok = sum(r["grid"]) == 0 and (r["x"], r["y"], r["d"]) == (128, 128, 0)
    check("the ant is reversible: 11000 steps back clear the grid", ok,
          f"{black} black cells -> {sum(r['grid'])}; ant at {(r['x'] - 128, r['y'] - 128)} facing {r['d']}")

    # 5 unbounded from random starts (Cohen-Kong); every run here escaped (our measurement)
    esc = []
    W, c = 512, 256
    for sd in range(10):
        rng = np.random.default_rng(sd)
        G = np.zeros((W, W), np.uint8)
        G[c - 20:c + 21, c - 20:c + 21] = rng.integers(0, 2, (41, 41))
        r = dict(grid=bytearray(G.tobytes()), x=c, y=c, d=0)
        t = 0
        while max(abs(r["x"] - c), abs(r["y"] - c)) < 60 and t < 200000:
            r = run(ant_table("RL"), 250, size=W, start=(r["x"], r["y"]), d=r["d"], grid=r["grid"])
            t += 250
        esc.append(t)
    check("RL on 10 random 41x41 patches: the ant always gets 60 cells away (our measurement)",
          max(esc) < 200000, f"steps (to the nearest 250): {esc}")

    # 6 paired-letter rules come back to symmetry again and again; RL and RLR stop (our measurement)
    N = 3000
    sy = {rule: symmetric_steps(rule, N, size=96) for rule in ("LLRR", "RLLR", "RL", "RLR")}
    late = {rule: sum(t > 1000 for t in v) for rule, v in sy.items()}
    ok = late["LLRR"] > 20 and late["RLLR"] > 20 and late["RL"] == 0 and late["RLR"] == 0
    check("LLRR and RLLR keep turning symmetric; RL and RLR not after step 1000 (our measurement)", ok,
          "symmetric moments in steps 1001..%d: " % N + ", ".join(f"{k} {v}" for k, v in late.items()))

    # 7 LRRRRRLLR fills a square
    r = run(ant_table("LRRRRRLLR"), 200000, size=1024)
    B = crop(as_array(r))
    h, w = B.shape
    fill = float((B > 0).mean())
    check("LRRRRRLLR after 200000 steps: a square, almost all coloured (our measurement)",
          abs(h - w) <= 0.05 * max(h, w) and fill > 0.95, f"{h} x {w} cells, {100 * fill:.1f}% coloured")

    # 8 colour = number of visits mod k
    rule = "RRLLLRLLLRRR"
    r = run(ant_table(rule), 20000, size=512, trace=True)
    visits = np.zeros(512 * 512, np.int64)
    np.add.at(visits, r["ys"][:-1] * 512 + r["xs"][:-1], 1)
    ok = np.array_equal(np.frombuffer(bytes(r["grid"]), np.uint8), visits % len(rule))
    check("every cell's colour is its visit count mod the number of colours", ok,
          f"{rule}, 20000 steps, {int((visits > 0).sum())} cells visited")

    # 9 relative turmites are isotropic: starting to the right rotates the drawing by 90 degrees
    rng = np.random.default_rng(3)
    n_ok = tried = found = 0
    while found < 5 and tried < 500:
        tried += 1
        tab = [[(int(rng.integers(0, 2)), int(rng.integers(0, 4)), int(rng.integers(0, 2))) for _c in range(2)]
               for _s in range(2)]
        a = as_array(run(tab, 1000, size=2001, d=0))  # big enough for a straight run
        if min(crop(a).shape) < 8:  # skip tables that draw nothing, a dot or a line
            continue
        found += 1
        b = as_array(run(tab, 1000, size=2001, d=1))
        ya, xa = np.nonzero(a)
        rot = {(-(y - 1000), x - 1000, int(a[y, x])) for y, x in zip(ya, xa)}  # (dx, dy) -> (-dy, dx)
        yb, xb = np.nonzero(b)
        got = {(x - 1000, y - 1000, int(b[y, x])) for y, x in zip(yb, xb)}
        n_ok += rot == got
    check("5 random 2-state 2-colour turmites: facing right = facing up turned 90 degrees", found == 5 and n_ok == 5,
          f"{n_ok}/{found} match cell for cell ({tried} random tables tried, the rest drew a dot or a line)")

    # 10 speed
    t0 = time.time()
    run(ant_table("LRRRRRLLR"), 1_000_000, size=1024)
    dt = time.time() - t0
    check("1,000,000 steps in under 10 s of plain Python", dt < 10, f"{dt:.2f} s")

    # 11 render
    a = render(f"{tmp}/ant_a.png")
    b = render(f"{tmp}/ant_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="langtons_ant.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rule", help="draw one ant, e.g. RL, LLRR, LRRRRRLLR")
    ap.add_argument("--steps", type=int)
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed, a.rule, a.steps, a.size)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
