#!/usr/bin/env python3
"""Weaving drafts: threading x tie-up x treadling -> drawdown, plus colour-and-weave.

A loom lifts warp ends in groups (shafts). The draft says which shaft each end is threaded on
(threading), which shafts each treadle lifts (tie-up) and which treadles each weft pick uses (treadling).
The drawdown is the cloth those choices make: a cell is 1 (warp on top, drawn black) when the end's shaft
is tied to a treadle used for that pick (rising shed). Running it backwards (fabric analysis) recovers a
draft from any drawdown: each distinct column pattern is a shaft and each distinct row pattern a treadle.

Structures (Wikipedia "Weaving", "Twill", "Satin weave"): plain weave 1/1; twill a/b = a up, b down,
stepping one end each pick, needs a + b shafts; n-harness satin = one interlacing per n ends (4HS over 3
under 1, 5HS over 4 under 1, 8HS over 7 under 1). Colour the cell by whichever thread is on top and a 2/2
twill with four dark and four light threads in warp and weft becomes houndstooth.

  python3 weaving.py --out weaving.png
  python3 weaving.py --structure satin --n 8 --single satin8.png
  python3 weaving.py --selftest            # 11 checks

Written from Wikipedia's Weaving, Twill, Satin weave and Houndstooth pages, Handwoven's "Learn to read a
simple multi-shaft draft" and the University of Arizona "Fabric Analysis" notes; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- drafts
def drawdown(threading, tieup, treadling):
    """threading: shaft per end (len E); tieup: bool [shafts, treadles]; treadling: list of treadle sets per pick.
    Returns bool [picks, ends], True = warp up (rising shed)."""
    th = np.asarray(threading)
    D = np.zeros((len(treadling), len(th)), bool)
    for p, treads in enumerate(treadling):
        lifted = np.zeros(tieup.shape[0], bool)
        for t in treads:
            lifted |= tieup[:, t]
        D[p] = lifted[th]
    return D


def straight(n, length):
    return [i % n for i in range(length)]


def point(n, length):
    """Point (herringbone / diamond) order: 0 1 .. n-1 n-2 .. 1 0 1 .."""
    period = list(range(n)) + list(range(n - 2, 0, -1))
    return [period[i % len(period)] for i in range(length)]


def twill_tieup(a, b, direction=+1):
    """Shafts a + b; treadle t lifts a consecutive shafts starting at t (Z: +1) or -t (S: -1)."""
    n = a + b
    T = np.zeros((n, n), bool)
    for t in range(n):
        for k in range(a):
            T[(direction * t + k) % n, t] = True
    return T


def satin_tieup(n, move, warp_faced=False):
    """One interlacing per row: treadle t lifts shaft (t * move) mod n (weft-faced), or all but it."""
    T = np.zeros((n, n), bool)
    for t in range(n):
        T[(t * move) % n, t] = True
    return ~T if warp_faced else T


def weave(structure, ends=32, picks=32, a=2, b=2, n=5, move=2, direction=+1, order="straight"):
    if structure == "plain":
        T = np.eye(2, dtype=bool)
        k = 2
    elif structure == "twill":
        T = twill_tieup(a, b, direction)
        k = a + b
    elif structure == "satin":
        T = satin_tieup(n, move)
        k = n
    else:
        raise ValueError(structure)
    seq = straight if order == "straight" else point
    return drawdown(seq(k, ends), T, [[t] for t in seq(k, picks)])


def analyse(D):
    """Fabric analysis: distinct columns -> shafts, distinct rows -> treadles, tie-up from row patterns."""
    cols = {}
    threading = []
    for e in range(D.shape[1]):
        key = D[:, e].tobytes()
        threading.append(cols.setdefault(key, len(cols)))
    rows = {}
    treadling = []
    for p in range(D.shape[0]):
        key = D[p].tobytes()
        if key not in rows:
            rows[key] = len(rows)
        treadling.append([rows[key]])
    T = np.zeros((len(cols), len(rows)), bool)
    th = np.array(threading)
    for key, t in rows.items():
        r = np.frombuffer(key, dtype=bool)
        for s in range(len(cols)):
            T[s, t] = r[th == s][0]
    return threading, T, treadling


def floats(D):
    """Longest run of the same value along rows (weft floats or warp-over runs) and columns, cyclic."""
    best = 0
    for M in (D, D.T):
        for row in M:
            r = np.concatenate([row, row])
            run = cur = 1
            for i in range(1, len(r)):
                cur = cur + 1 if r[i] == r[i - 1] else 1
                run = max(run, cur)
            best = max(best, min(run, len(row)))
    return best


def diagonal_direction(D):
    """+1 if the twill line rises to the right (Z) when drawn with pick 0 at the bottom, -1 if to the left (S)."""
    up = D[::-1]  # pick 0 at the bottom
    right = np.mean(up[:-1, 1:] == up[1:, :-1])   # cell one row up and one end right has the same value
    left = np.mean(up[:-1, :-1] == up[1:, 1:])    # one row up and one end left
    return 1 if right > left else -1


def regular_satin(D):
    """One interlacing in every row and every column, and no two interlacings touching (8-neighbourhood, cyclic)."""
    P, E = D.shape
    per_row = D.sum(1)
    per_col = D.sum(0)
    if per_row.min() != per_row.max() or per_col.min() != per_col.max():
        return False
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if (dy, dx) != (0, 0) and (D & np.roll(np.roll(D, dy, 0), dx, 1)).any():
                return False
    return True


def colour_and_weave(D, warp_colours, weft_colours):
    """Colour of each cell = colour of the thread on top."""
    E, P = D.shape[1], D.shape[0]
    wc = np.array([warp_colours[e % len(warp_colours)] for e in range(E)])
    fc = np.array([weft_colours[p % len(weft_colours)] for p in range(P)])
    return np.where(D[..., None], wc[None, :, :], fc[:, None, :])


# ---------------------------------------------------------------- render
def cloth_image(C, D, cell):
    """Draw each cell as a short thread segment with a shaded edge, so the weave reads as cloth."""
    P, E = D.shape
    img = np.zeros((P * cell, E * cell, 3), float)
    u = (np.arange(cell) + 0.5) / cell
    shade = 0.55 + 0.45 * np.sin(math.pi * u)
    for p in range(P):
        for e in range(E):
            c = np.asarray(C[p, e], float)
            if D[p, e]:   # warp on top: runs vertically, shade across x
                tile = c[None, None, :] * shade[None, :, None] * np.ones((cell, 1, 1))
            else:         # weft on top: runs horizontally, shade across y
                tile = c[None, None, :] * shade[:, None, None] * np.ones((1, cell, 1))
            img[p * cell:(p + 1) * cell, e * cell:(e + 1) * cell] = tile
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def draft_image(threading, T, treadling, D, cell=6):
    """Handwoven layout: threading top left, tie-up top right, treadling right, drawdown below threading."""
    S, R = T.shape
    E, P = len(threading), len(treadling)
    W, H = (E + 1 + R) * cell, (S + 1 + P) * cell
    im = Image.new("RGB", (W, H), (235, 232, 222))
    dr = ImageDraw.Draw(im)
    ink = (30, 30, 40)

    def sq(x, y, on):
        dr.rectangle([x * cell, y * cell, (x + 1) * cell - 1, (y + 1) * cell - 1], fill=ink if on else None, outline=(170, 168, 160))
    for e, s in enumerate(threading):          # read right to left, shaft 1 at the bottom
        for k in range(S):
            sq(E - 1 - e, S - 1 - k, k == s)
    for s in range(S):
        for t in range(R):
            sq(E + 1 + t, S - 1 - s, T[s, t])
    for p, ts in enumerate(treadling):
        for t in range(R):
            sq(E + 1 + t, S + 1 + p, t in ts)
    for p in range(P):
        for e in range(E):
            sq(E - 1 - e, S + 1 + p, D[p, e])
    return im


def render(out):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Weaving drafts: threading x tie-up x treadling -> cloth", fill=(200, 200, 210))
    # 1: a draft for a 2/2 twill on 4 shafts
    th = straight(4, 16)
    T = twill_tieup(2, 2)
    tr = [[t] for t in straight(4, 16)]
    D = drawdown(th, T, tr)
    d_img = draft_image(th, T, tr, D, cell=10)
    im.paste(d_img, (20 + (230 - d_img.width) // 2, 40 + (230 - d_img.height) // 2))
    dr.text((20, 284), "2/2 twill draft", fill=(180, 180, 190))
    # 2: 5-harness satin, warp-faced
    D = ~weave("satin", 23, 23, n=5, move=2)
    C = colour_and_weave(D, [(210, 170, 90)], [(120, 60, 90)])
    im.paste(cloth_image(C, D, 10).resize((230, 230), Image.LANCZOS), (265, 40))
    dr.text((265, 284), "5-harness satin (move 2)", fill=(180, 180, 190))
    # 3: houndstooth
    D = weave("twill", 32, 32, a=2, b=2)
    dark, light = (28, 28, 34), (232, 226, 210)
    C = colour_and_weave(D, [dark] * 4 + [light] * 4, [dark] * 4 + [light] * 4)
    im.paste(cloth_image(C, D, 7).resize((230, 230), Image.LANCZOS), (510, 40))
    dr.text((510, 284), "houndstooth: 2/2 twill, 4 dark 4 light", fill=(180, 180, 190))
    # 4: diamond twill: point threading and point treadling
    D = drawdown(point(8, 46), twill_tieup(3, 5), [[t] for t in point(8, 46)])
    C = colour_and_weave(D, [(60, 110, 170)], [(230, 200, 120)])
    im.paste(cloth_image(C, D, 5).resize((230, 230), Image.LANCZOS), (755, 40))
    dr.text((755, 284), "diamond twill: point threading", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 drawdown rule, checked by hand against the Arizona example's logic
    th = [0, 1, 2, 3]
    T = np.zeros((4, 1), bool)
    T[[0, 1, 2], 0] = True
    row = drawdown(th, T, [[0]])[0]
    check("drawdown cell = warp up when the end's shaft is tied to the pick's treadle (rising shed)",
          row.tolist() == [True, True, True, False], "treadle tied to shafts 1-3 lifts ends 1-3 and leaves end 4 down, row 1110 as in the notes")

    # 2 plain weave
    D = weave("plain", 20, 20)
    _, Ta, _ = analyse(D)
    check("plain weave 1/1: every cell alternates with its neighbours, 2 shafts", (D[:, 1:] != D[:, :-1]).all() and (D[1:] != D[:-1]).all() and Ta.shape[0] == 2,
          f"shafts recovered {Ta.shape[0]}, longest float {floats(D)}")

    # 3 twill shaft counts
    rows = []
    ok = True
    for a, b in [(2, 1), (3, 1), (2, 2), (3, 2), (1, 3), (4, 3)]:
        E = 6 * (a + b)
        D = weave("twill", E, E, a=a, b=b)
        sh = analyse(D)[1].shape[0]
        ups = set(D.sum(1).tolist())
        step = all(np.array_equal(np.roll(D[p], 1), D[p + 1]) for p in range(E - 1))
        ok &= sh == a + b and ups == {6 * a} and step
        rows.append(f"{a}/{b} {sh}")
    check("twill a/b needs a + b shafts, lifts a of every a + b ends, steps one end per pick (page)", ok, ", ".join(rows))

    # 4 warp-faced vs weft-faced
    f31 = weave("twill", 40, 40, a=3, b=1).mean()
    f13 = weave("twill", 40, 40, a=1, b=3).mean()
    f22 = weave("twill", 40, 40, a=2, b=2).mean()
    check("3/1 twill is warp-faced, 1/3 weft-faced, 2/2 even-sided", abs(f31 - 0.75) < 1e-9 and abs(f13 - 0.25) < 1e-9 and abs(f22 - 0.5) < 1e-9,
          f"warp on the face {f31:.2f}, {f13:.2f}, {f22:.2f}")

    # 5 S and Z, and the back reverses the diagonal
    Z = weave("twill", 30, 30, a=2, b=1, direction=+1)
    S = weave("twill", 30, 30, a=2, b=1, direction=-1)
    back = ~Z[:, ::-1]   # seen from behind: left-right mirror, warp and weft swap sides
    dirs = (diagonal_direction(Z), diagonal_direction(S), diagonal_direction(back))
    check("Z twill rises to the right, S to the left, and the back of a Z twill reads as S (page)",
          dirs == (1, -1, -1), f"diagonal directions {dirs} (+1 = rising right with pick 1 at the bottom)")

    # 6 satins
    sat = {}
    for n in (5, 8):
        D = weave("satin", n * 6, n * 6, n=n, move=2 if n == 5 else 3)
        inter = D.sum(1)
        pts = np.argwhere(D)
        touching = any(abs(p[0] - q[0]) <= 1 and min(abs(p[1] - q[1]), D.shape[1] - abs(p[1] - q[1])) <= 1
                       for i, p in enumerate(pts) for q in pts[i + 1:] if abs(p[0] - q[0]) <= 1)
        sat[n] = (set(inter.tolist()), floats(~D), touching, analyse(D)[1].shape[0])
    ok = all(sat[n][0] == {6} and sat[n][1] == n - 1 and not sat[n][2] and sat[n][3] == n for n in sat)
    check("5- and 8-harness satin: one interlacing per n ends, floats over n - 1 (page: 4 and 7), interlacings never touch",
          ok, ", ".join(f"{n}HS floats {sat[n][1]}, shafts {sat[n][3]}" for n in sat))

    # 7 which moves make a regular satin
    good = {}
    for n in range(4, 11):
        good[n] = [m for m in range(1, n) if regular_satin(weave("satin", 4 * n, 4 * n, n=n, move=m))]
    rule = all(good[n] == [m for m in range(2, n - 1) if math.gcd(m, n) == 1] for n in good)
    check("woven out, only moves coprime to n other than +-1 give a regular satin: none for 4 or 6 shafts",
          rule and good[4] == [] and good[6] == [],
          ", ".join(f"{n}: {good[n] or 'none'}" for n in good) + " (every move tried; the page's 4-harness crowfoot satin is irregular)")

    # 8 houndstooth
    D = weave("twill", 32, 32, a=2, b=2)
    dark, light = (0, 0, 0), (255, 255, 255)
    order = [dark] * 4 + [light] * 4
    C = colour_and_weave(D, order, order)[..., 0] > 0
    solid = striped = 0
    for by in range(0, 32, 4):
        for bx in range(0, 32, 4):
            blk = C[by:by + 4, bx:bx + 4]
            same = (by // 4) % 2 == (bx // 4) % 2
            if same:
                solid += blk.all() or (~blk).all()
            else:
                diag = any(all(len(set(np.diagonal(m, k).tolist())) == 1 for k in range(-3, 4)) for m in (blk, blk[:, ::-1]))
                striped += diag and 0 < blk.mean() < 1
    period = np.array_equal(C, np.roll(C, 8, 0)) and np.array_equal(C, np.roll(C, 8, 1))
    check("2/2 twill with 4 dark / 4 light in warp and weft: solid checks alternate with diagonally striped ones (houndstooth)",
          solid == 32 and striped == 32 and period, f"{solid} solid and {striped} striped 4x4 blocks out of 64, repeat 8 x 8")

    # 9 fabric analysis round trip
    rng = np.random.default_rng(0)
    th = rng.integers(0, 8, 40).tolist()
    T = rng.random((8, 8)) < 0.5
    tr = [[int(t)] for t in rng.integers(0, 8, 40)]
    D = drawdown(th, T, tr)
    th2, T2, tr2 = analyse(D)
    D2 = drawdown(th2, T2, tr2)
    check("fabric analysis recovers a draft that weaves the same cloth, with no more shafts than the original",
          np.array_equal(D, D2) and T2.shape[0] <= 8 and T2.shape[1] <= 8,
          f"random 8-shaft 8-treadle draft, recovered {T2.shape[0]} shafts and {T2.shape[1]} treadles")

    # 10 point threading: herringbone / diamond symmetry
    D = drawdown(point(8, 29), twill_tieup(3, 5), [[t] for t in point(8, 29)])
    mirror = np.array_equal(D[:, :15], D[:, 14:][:, ::-1])
    vmirror = np.array_equal(D[:15], D[14:][::-1])
    holds = all(D[p].any() and not D[p].all() for p in range(D.shape[0])) and all(D[:, e].any() and not D[:, e].all() for e in range(D.shape[1]))
    check("point threading and treadling give a diamond: mirror-symmetric both ways, and every thread interlaces",
          mirror and vmirror and holds, "mirrored about end 15 and pick 15; every row and column has both warp and weft on top")

    a = render(f"{tmp}/wv_a.png")
    b = render(f"{tmp}/wv_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="weaving.png")
    ap.add_argument("--structure", choices=["plain", "twill", "satin"], default="twill")
    ap.add_argument("--a", type=int, default=2)
    ap.add_argument("--b", type=int, default=2)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--move", type=int, default=2)
    ap.add_argument("--single", help="write one cloth here")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        D = weave(a.structure, 48, 48, a=a.a, b=a.b, n=a.n, move=a.move)
        C = colour_and_weave(D, [(60, 110, 170)], [(230, 200, 120)])
        cloth_image(C, D, 12).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
