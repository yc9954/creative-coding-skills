#!/usr/bin/env python3
"""Integer sequences as pictures: Recaman arcs, a Thue-Morse turtle that draws the Koch curve, and Collatz
(3n + 1) orbits as a branching coral and a stopping-time scatter.

  - Recaman (OEIS A005132): a(0) = 0; a(n) = a(n-1) - n if that is non-negative and new, else a(n-1) + n.
    Draw each jump as a semicircle over the number line, alternating above and below.
  - Thue-Morse: t(n) = parity of the number of 1 bits of n (0 1 1 0 1 0 0 1 ...). As turtle commands
    (0: step forward, 1: turn 60 degrees) it draws a curve that converges to the Koch curve.
  - Collatz: n -> n/2 if even, 3n + 1 if odd. Trace each orbit backwards from 1, bending one way on even
    values and the other way on odd ones, and the orbits share their trunks like seaweed.

  python3 integer_sequences.py --out integer_sequences.png
  python3 integer_sequences.py --single recaman.png --kind recaman --terms 120
  python3 integer_sequences.py --selftest             # 12 checks

Facts checked come from OEIS A005132 and Wikipedia's Thue-Morse and Collatz pages; the drawings and the
coral bend angles are our own choices. No code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- sequences
def recaman(n):
    """First n terms; membership is tracked in a bytearray that doubles when a term outgrows it."""
    seen = bytearray(4 * n + 16)
    a = [0]
    seen[0] = 1
    cur = 0
    for k in range(1, n):
        nxt = cur - k
        if nxt < 0 or seen[nxt]:
            nxt = cur + k
        if nxt >= len(seen):
            seen.extend(bytearray(len(seen)))
        seen[nxt] = 1
        a.append(nxt)
        cur = nxt
    return a


def thue_morse(n):
    """By bit-count parity."""
    i = np.arange(n, dtype=np.uint64)
    c = np.zeros(n, np.uint64)
    while i.any():
        c += i & np.uint64(1)
        i >>= np.uint64(1)
    return (c & np.uint64(1)).astype(np.uint8)


def thue_morse_doubling(n):
    t = np.zeros(1, np.uint8)
    while len(t) < n:
        t = np.concatenate([t, 1 - t])
    return t[:n]


def thue_morse_morphism(n):
    t = [0]
    while len(t) < n:
        t = [b for x in t for b in ((0, 1) if x == 0 else (1, 0))]
    return np.array(t[:n], np.uint8)


def turtle(bits, turn=math.pi / 3):
    """0: step forward one unit; 1: turn by `turn`. Returns the visited points."""
    pts = [(0.0, 0.0)]
    x = y = 0.0
    turns = 0
    period = round(2 * math.pi / turn) if abs(2 * math.pi / turn - round(2 * math.pi / turn)) < 1e-12 else None
    for b in bits:
        if b == 0:
            h = turns * turn          # recompute the heading from an integer count; summing turn drifts
            x += math.cos(h)
            y += math.sin(h)
            pts.append((x, y))
        else:
            turns = (turns + 1) % period if period else turns + 1
    return np.array(pts)


def collatz_orbit(n):
    out = [n]
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        out.append(n)
    return out


def stopping_times(N):
    """Total stopping time (steps to reach 1) for 1..N-1, memoised on values below N."""
    st = np.zeros(N, np.int64)
    for n in range(2, N):
        k, m = 0, n
        path = []
        while m >= n:
            path.append(m)
            m = m // 2 if m % 2 == 0 else 3 * m + 1
            k += 1
        st[n] = k + st[m]
    return st


# ---------------------------------------------------------------- drawing
def recaman_arcs(dr, a, ox, oy, w, h, colour_fn):
    lo, hi = min(a), max(a)
    s = (w - 4) / (hi - lo)
    mid = oy + h / 2
    for k in range(1, len(a)):
        x0, x1 = sorted((a[k - 1], a[k]))
        r = (x1 - x0) * s / 2
        cx = ox + 2 + ((x0 + x1) / 2 - lo) * s
        box = [cx - r, mid - r, cx + r, mid + r]
        if k % 2:
            dr.arc(box, 180, 360, fill=colour_fn(k / len(a)), width=1)
        else:
            dr.arc(box, 0, 180, fill=colour_fn(k / len(a)), width=1)


def fit(pts, size, pad=8):
    lo = pts.min(0)
    span = (pts.max(0) - lo).max()
    s = (size - 2 * pad) / span
    q = (pts - lo) * s + pad
    q[:, 1] = size - q[:, 1]
    off = (size - (pts.max(0) - lo) * s - 2 * pad) / 2
    q[:, 0] += off[0]
    q[:, 1] -= off[1]
    return q


def ramp(t):
    t = min(max(t, 0.0), 1.0)
    a = np.array((240, 190, 90))
    b = np.array((90, 160, 240))
    c = np.array((200, 90, 200))
    v = a + (b - a) * (2 * t) if t < 0.5 else b + (c - b) * (2 * t - 1)
    return tuple(int(x) for x in v)


def coral(nmax=4000, step=1.0, even_turn=0.13, odd_turn=-0.26):
    """Our design: walk each orbit from 1 back to n, turning by even_turn on even values and odd_turn on odd
    ones (Harriss-style). Shared tails of orbits draw the same segments, so trunks thicken."""
    segs = []
    for n in range(2, nmax):
        orb = collatz_orbit(n)[::-1]
        x = y = 0.0
        hd = math.pi / 2
        pts = [(x, y)]
        for v in orb[1:]:
            hd += even_turn if v % 2 == 0 else odd_turn
            x += step * math.cos(hd)
            y += step * math.sin(hd)
            pts.append((x, y))
        segs.append(np.array(pts))
    return segs


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Integer sequences as pictures: Recaman arcs, Thue-Morse turtle, Collatz coral and stopping times",
            fill=(200, 200, 210))

    a = recaman(66)
    panel = Image.new("RGB", (size * 3, size * 3), BG)
    recaman_arcs(ImageDraw.Draw(panel), a, 0, 0, size * 3, size * 3, ramp)
    im.paste(panel.resize((size, size), Image.LANCZOS), (20, 40))
    dr.text((20, 284), "Recaman, first 66 jumps as arcs", fill=(180, 180, 190))

    pts = fit(turtle(thue_morse(4 ** 6)), size * 3, 24)
    panel = Image.new("RGB", (size * 3, size * 3), BG)
    pd = ImageDraw.Draw(panel)
    n = len(pts)
    for i in range(0, n - 1, 8):
        pd.line([tuple(p) for p in pts[i:i + 9]], fill=ramp(i / n), width=3)
    im.paste(panel.resize((size, size), Image.LANCZOS), (265, 40))
    dr.text((265, 284), "Thue-Morse turtle: 0 step, 1 turn 60", fill=(180, 180, 190))

    segs = coral(3000)
    allp = np.concatenate(segs)
    lo = allp.min(0)
    span = (allp.max(0) - lo).max()
    S = size * 3
    sc = (S - 30) / span
    acc = np.zeros((S, S))
    for sg in segs:
        q = (sg - lo) * sc + 15
        for (x0, y0), (x1, y1) in zip(q[:-1], q[1:]):
            m = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            xs = np.linspace(x0, x1, m).astype(int)
            ys = (S - 1 - np.linspace(y0, y1, m)).astype(int)
            ok = (xs >= 0) & (xs < S) & (ys >= 0) & (ys < S)
            acc[ys[ok], xs[ok]] += 1
    v = np.clip(np.log1p(acc) / np.log1p(np.percentile(acc[acc > 0], 90)), 0, 1) ** 0.6
    rgb = np.array(BG, float) * (1 - v[..., None]) + np.array((120, 230, 180), float) * v[..., None]
    im.paste(Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.LANCZOS), (510, 40))
    dr.text((510, 284), "Collatz orbits 2..2999 traced from 1", fill=(180, 180, 190))

    st = stopping_times(20000)
    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    top = st.max()
    for n_ in range(2, 20000):
        x = ox + 1 + (n_ / 20000) * (size - 3)
        y = 40 + size - 2 - st[n_] / top * (size - 4)
        dr.point((x, y), fill=ramp(st[n_] / top))
    dr.text((ox, 284), f"steps to reach 1 for n < 20000 (max {top})", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def overlap_free(t):
    """No factor x w x w x (x a letter): for every period p, no run of 2p + 1 positions with t[i] = t[i + p]."""
    n = len(t)
    for p in range(1, n // 2 + 1):
        eq = (t[:-p] == t[p:]).astype(np.int32)
        run = 0
        for v in eq:
            run = run + 1 if v else 0
            if run >= p + 1:
                return False
    return True


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    oeis = [0, 1, 3, 6, 2, 7, 13, 20, 12, 21, 11, 22, 10, 23, 9, 24, 8, 25, 43, 62, 42, 63, 41, 18, 42, 17, 43, 16, 44, 15,
            45, 14, 46, 79, 113, 78, 114, 77, 39, 78]
    a = recaman(40)
    check("Recaman: the first 40 terms match OEIS A005132", a == oeis, f"{a[:12]} ...")

    a = recaman(30)
    first = None
    seen = {}
    for i, v in enumerate(a):
        if v in seen:
            first = (v, seen[v], i)
            break
        seen[v] = i
    check("Recaman is not a permutation: the first repeated term is 42 = a(20) = a(24)", first == (42, 20, 24), f"first repeat {first}")

    big = recaman(10 ** 6)
    present = np.zeros(max(big) + 1, bool)
    present[big] = True
    missing = int(np.argmin(present))
    check("the smallest number still missing after 10^6 terms is below 852655, and 852655 itself has not appeared",
          missing < 852655 and not present[852655],
          f"smallest missing after 10^6 terms: {missing} (our measurement); OEIS says 852655 is still missing after 10^612 terms")

    n = 2 ** 14
    t1, t2, t3 = thue_morse(n), thue_morse_doubling(n), thue_morse_morphism(n)
    k = np.arange(n)
    rec = np.all(t1[2 * k[: n // 2]] == t1[k[: n // 2]]) and np.all(t1[2 * k[: n // 2] + 1] == 1 - t1[k[: n // 2]])
    check("Thue-Morse: bit-count parity, complement doubling and the 0 -> 01, 1 -> 10 morphism agree, and t(2n) = t(n), t(2n+1) = 1 - t(n)",
          np.array_equal(t1, t2) and np.array_equal(t1, t3) and rec, "".join(map(str, t1[:32])) + f" ... ({n} terms)")

    t = thue_morse(1024)
    check("Thue-Morse has no overlap x w x w x, so no cube www either (first 1024 terms)", overlap_free(t),
          "every period p checked for a run of p + 1 matches")
    s = "".join(map(str, t[:200]))
    pos = s.find("010010")
    check("the square 010 010 first appears starting at the 16th bit", pos + 1 == 16, f"found at bit {pos + 1} (1-based)")

    ok = True
    sums = []
    for kk in range(1, 6):
        N = 2 ** (kk + 1)
        tt = thue_morse(N)
        idx = np.arange(N, dtype=object)
        for j in range(kk + 1):
            s0 = sum(int(i) ** j for i in idx[tt == 0])
            s1 = sum(int(i) ** j for i in idx[tt == 1])
            ok &= s0 == s1
        sums.append(N)
    check("Prouhet-Tarry-Escott: splitting 0..2^(k+1)-1 by Thue-Morse gives equal sums of j-th powers for j <= k",
          ok and [i for i in range(8) if thue_morse(8)[i] == 0] == [0, 3, 5, 6], f"k = 1..5 (N = {sums}); 0 + 3 + 5 + 6 = 1 + 2 + 4 + 7")

    dist = [float(np.linalg.norm(turtle(thue_morse(4 ** j))[-1])) for j in range(3, 10)]
    exact = all(abs(d - (3 ** (j - 1) - 3) / 2) < 1e-6 for d, j in zip(dist, range(3, 10)))
    check("the Thue-Morse turtle grows like the Koch curve: 4x more symbols, about 3x farther from the start",
          exact and abs(dist[-1] / dist[-2] - 3) < 0.01,
          f"end-point distance after 4^j symbols, j = 3..9: {', '.join(f'{d:.0f}' for d in dist)} = (3^(j-1) - 3)/2, ratio -> {dist[-1] / dist[-2]:.4f} (our measurement)")

    o = collatz_orbit(27)
    odd = sum(1 for v in o[:-1] if v % 2)
    check("Collatz: 27 takes 111 steps, 41 of them through odd numbers, peaking at 9232",
          len(o) - 1 == 111 and max(o) == 9232 and odd == 41, f"{len(o) - 1} steps, {odd} odd, max {max(o)}")

    st = stopping_times(10 ** 6)
    want = {10: (9, 19), 100: (97, 118), 1000: (871, 178), 10 ** 4: (6171, 261), 10 ** 5: (77031, 350), 10 ** 6: (837799, 524)}
    got = {lim: (int(np.argmax(st[:lim])), int(st[:lim].max())) for lim in want}
    check("the longest stopping times below 10, 100, ..., 10^6 are at 9, 97, 871, 6171, 77031 and 837799 (Wikipedia's table)",
          got == want, ", ".join(f"{v[0]}:{v[1]}" for v in got.values()))
    check("every start below 10^6 reaches 1 (no other cycle)", int((st[2:] > 0).sum()) == 10 ** 6 - 2,
          f"{10 ** 6 - 2} starts, mean {st[2:].mean():.1f} steps")

    A = np.asarray(render(f"{tmp}/is_a.png"), float)
    B = np.asarray(render(f"{tmp}/is_b.png"), float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="integer_sequences.png")
    ap.add_argument("--single", help="write one large picture here")
    ap.add_argument("--kind", choices=["recaman", "thue-morse", "coral"], default="recaman")
    ap.add_argument("--terms", type=int, default=120)
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        S = a.size
        img = Image.new("RGB", (S, S), BG)
        d = ImageDraw.Draw(img)
        if a.kind == "recaman":
            recaman_arcs(d, recaman(a.terms), 0, 0, S, S, ramp)
        elif a.kind == "thue-morse":
            pts = fit(turtle(thue_morse(4 ** 6)), S, 20)
            d.line([tuple(p) for p in pts], fill=(240, 200, 120), width=1)
        else:
            segs = coral(min(a.terms * 25, 6000))
            allp = np.concatenate(segs)
            lo = allp.min(0)
            sc = (S - 20) / (allp.max(0) - lo).max()
            for sg in segs:
                q = (sg - lo) * sc + 10
                d.line([(x, S - y) for x, y in q], fill=(120, 230, 180), width=1)
        img.save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
