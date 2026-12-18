#!/usr/bin/env python3
"""Rose curves, Maurer roses and times-table circles (cardioid and friends as envelopes of chords).

Three small line-drawing ideas that share one trick: points on a circle or a rose, joined by straight
lines in a fixed arithmetic order.

  - Rose curve (rhodonea): r = cos(k theta). Integer k gives k petals when k is odd and 2k when k is
    even. For k = n/d in lowest terms there are n petals when n and d are both odd, otherwise 2n, and the
    curve closes after d pi / gcd(n, d) (nd odd) or 2 d pi / gcd(n, d) (otherwise). Irrational k never
    closes and fills the disc.
  - Maurer rose (Peter M. Maurer, "A Rose is a Rose...", American Mathematical Monthly, 1987): on the
    rose r = sin(n theta) take the 361 points at theta = 0, d, 2d, ..., 360 d DEGREES (not radians) and
    join them in order with 360 segments. The walk starts and ends at the origin, so it is closed.
  - Times table on a circle: N points on a circle, join point j to point m j mod N. The chords from angle
    phi to m phi have an envelope with m - 1 cusps: a cardioid for m = 2 (Cremona's construction on
    Wikipedia's Cardioid page), a nephroid-like curve for m = 3, and so on. The envelope point of the
    chord is (m P + Q) / (m + 1) with P = e^{i phi}, Q = e^{i m phi}; the self-test checks this against
    intersections of neighbouring chords (our derivation).

  python3 maurer_rose.py --out maurer_rose.png
  python3 maurer_rose.py --n 6 --d 71 --svg maurer.svg       # one Maurer rose as a single plotter path
  python3 maurer_rose.py --selftest                          # 11 checks

Written from Wikipedia's "Maurer rose", "Rose (mathematics)" and "Cardioid" articles; no code copied.
"""
import argparse
import colorsys
import math
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- rose curves
def rose_period(k):
    """Theta range that closes r = cos(k theta) for rational k (Fraction or int)."""
    k = Fraction(k)
    n, d = k.numerator, k.denominator
    return (d * math.pi) if (n * d) % 2 else (2 * d * math.pi)  # Fraction is already in lowest terms


def rose_petals(k):
    k = Fraction(k)
    n, d = k.numerator, k.denominator
    return n if (n % 2 and d % 2) else 2 * n


def rose(k, samples=4000, a=1.0):
    """(x, y) of r = a cos(k theta) over one closing period."""
    t = np.linspace(0, rose_period(k), samples + 1)
    r = a * np.cos(float(Fraction(k)) * t)
    return np.c_[r * np.cos(t), r * np.sin(t)]


# ---------------------------------------------------------------- Maurer rose
def maurer(n, d):
    """361 points of the Maurer rose (n, d): r = sin(n theta) at theta = 0, d, ..., 360 d degrees.

    Angles are reduced mod 360 in integers before the conversion to radians, so equal angles give
    bit-identical points."""
    deg = (np.arange(361) * d) % 360
    th = np.radians(deg)
    r = np.sin(np.radians((n * deg) % 360))
    return np.c_[r * np.cos(th), r * np.sin(th)]


# ---------------------------------------------------------------- times tables
def times_chords(N, m):
    """Chords (j, m j mod N) on N points of the unit circle; drops the ones that start and end at one point."""
    j = np.arange(N)
    k = (m * j) % N
    keep = k != j
    ang = 2 * np.pi * np.arange(N) / N
    P = np.c_[np.cos(ang), np.sin(ang)]
    return P[j[keep]], P[k[keep]]


def envelope(m, phi):
    """Envelope point of the chord from angle phi to m phi: (m P + Q) / (m + 1)."""
    P = np.exp(1j * phi)
    Q = np.exp(1j * m * phi)
    return (m * P + Q) / (m + 1)


def chord_intersections(m, phi, h=1e-5):
    """Intersection of the chord at phi with the chord at phi + h (a numerical envelope)."""
    def line(f):
        P, Q = np.exp(1j * f), np.exp(1j * m * f)
        return P, Q - P
    P1, v1 = line(phi)
    P2, v2 = line(phi + h)
    # P1 + s v1 = P2 + t v2  ->  solve 2x2 with cross products
    cross = (v1.real * v2.imag - v1.imag * v2.real)
    w = P2 - P1
    s = (w.real * v2.imag - w.imag * v2.real) / cross
    return P1 + s * v1


# ---------------------------------------------------------------- drawing
def to_px(xy, S, ox, oy, scale):
    return [(ox + S / 2 + scale * x, oy + S / 2 - scale * y) for x, y in xy]


def hue(t, s=0.6, v=0.95):
    r, g, b = colorsys.hsv_to_rgb(t % 1.0, s, v)
    return int(255 * r), int(255 * g), int(255 * b)


def render(out, seed=0, n=6, d=71):
    W, H, S = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im, "RGBA")
    pan = [20 + i * 245 for i in range(4)]
    top = 40
    # 1 one Maurer rose over its rose
    sc = S * 0.47
    dr.line(to_px(np.c_[np.sin(n * np.linspace(0, 2 * np.pi, 2000)) * np.cos(np.linspace(0, 2 * np.pi, 2000)),
                        np.sin(n * np.linspace(0, 2 * np.pi, 2000)) * np.sin(np.linspace(0, 2 * np.pi, 2000))],
                  S, pan[0], top, sc), fill=(233, 120, 80, 255), width=2)
    dr.line(to_px(maurer(n, d), S, pan[0], top, sc), fill=(236, 220, 170, 170), width=1)
    # 2 a 3 x 3 grid of Maurer roses
    rng = np.random.default_rng(seed)
    cell = S / 3
    picks = [(2, 39), (3, 47), (4, 31), (5, 97), (7, 19), (6, 71), (8, 109), (3, 13), (5, 151)]
    order = rng.permutation(len(picks))
    for i, idx in enumerate(order):
        nn, dd = picks[idx]
        ox, oy = pan[1] + (i % 3) * cell, top + (i // 3) * cell
        pts = [(ox + cell / 2 + 0.44 * cell * x, oy + cell / 2 - 0.44 * cell * y) for x, y in maurer(nn, dd)]
        dr.line(pts, fill=hue(i / 9) + (200,), width=1)
    # 3 rational roses k = n/d
    ks = [Fraction(1, 2), Fraction(2, 3), Fraction(3, 4), Fraction(5, 4), Fraction(4, 5), Fraction(7, 3),
          Fraction(5, 6), Fraction(3, 7), Fraction(7, 8)]
    for i, k in enumerate(ks):
        ox, oy = pan[2] + (i % 3) * cell, top + (i // 3) * cell
        pts = [(ox + cell / 2 + 0.44 * cell * x, oy + cell / 2 - 0.44 * cell * y) for x, y in rose(k, 3000)]
        dr.line(pts, fill=hue(0.55 + i / 18, 0.45) + (230,), width=1)
    # 4 times table: N = 240, m = 2 (cardioid), each chord coloured by its start
    N, m = 240, 2
    P, Q = times_chords(N, m)
    for i in range(len(P)):
        a = to_px([P[i], Q[i]], S, pan[3], top, sc)
        dr.line(a, fill=hue(i / len(P), 0.55, 0.9) + (120,), width=1)
    dr.ellipse([pan[3] + S / 2 - sc, top + S / 2 - sc, pan[3] + S / 2 + sc, top + S / 2 + sc],
               outline=(90, 90, 105))
    labels = (f"Maurer rose n = {n}, d = {d} deg", "nine Maurer roses (n, d)",
              "roses r = cos(n/d theta)", f"times table x{m} on {N} points")
    for x, s in zip(pan, labels):
        dr.text((x, 284), s, fill=(200, 200, 210))
    dr.text((20, 14), "Maurer roses, rose curves and modular times tables", fill=(150, 150, 165))
    im.save(out)
    return im


def write_svg(path, n, d, size=180.0, margin=15.0):
    """One closed path (361 points) in millimetres, for a pen plotter."""
    pts = maurer(n, d)
    c = size / 2 + margin
    r = size / 2
    coords = " ".join(f"{c + r * x:.3f},{c - r * y:.3f}" for x, y in pts)
    total = size + 2 * margin
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}mm" height="{total}mm" '
           f'viewBox="0 0 {total} {total}"><polyline fill="none" stroke="black" stroke-width="0.3" '
           f'points="{coords}"/></svg>\n')
    with open(path, "w") as f:
        f.write(svg)
    return svg


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    def count_petals(k):
        t = np.linspace(0, rose_period(k), 200001)[:-1]
        r = np.abs(np.cos(float(Fraction(k)) * t))
        # a petal is a run of r > 0.5 between dips; count dips below 0.5 around the closed curve
        above = r > 0.5
        return int(np.sum(above & ~np.roll(above, 1)))

    # 1 integer k petals
    got = {k: count_petals(k) for k in range(1, 9)}
    ok = all(got[k] == (k if k % 2 else 2 * k) for k in got)
    check("r = cos(k theta): k petals for odd k, 2k for even k (k = 1..8)", ok,
          ", ".join(f"{k}:{v}" for k, v in got.items()))

    # 2 rational k: petals and the closing range
    ks = [Fraction(1, 2), Fraction(2, 3), Fraction(3, 4), Fraction(5, 4), Fraction(3, 5), Fraction(7, 3), Fraction(5, 6)]
    bad = []
    for k in ks:
        T = rose_period(k)
        kf = float(k)

        def pt(t):
            return np.array([math.cos(kf * t) * math.cos(t), math.cos(kf * t) * math.sin(t)])
        closes = np.allclose(pt(T), pt(0), atol=1e-9) and np.allclose(pt(T + 0.3), pt(0.3), atol=1e-9)
        earlier = [j for j in range(1, int(round(T / math.pi))) if np.allclose(pt(j * math.pi + 0.3), pt(0.3), atol=1e-9)
                   and np.allclose(pt(j * math.pi + 1.1), pt(1.1), atol=1e-9)]
        if not (closes and not earlier and count_petals(k) == rose_petals(k)):
            bad.append(str(k))
    check("k = n/d: closes after d pi / gcd or 2 d pi / gcd and not before; n or 2n petals", not bad,
          f"{len(ks)} values of k, failures: {bad or 'none'}")

    # 3 area: k odd -> pi/4, k even -> pi/2 (k petals of pi/(4k) each, or 2k of them)
    errs = []
    for k in range(1, 9):
        t = np.linspace(0, rose_period(k), 400001)
        area = 0.5 * np.trapezoid(np.cos(k * t) ** 2, t)
        want = math.pi / 4 if k % 2 else math.pi / 2
        errs.append(abs(area - want))
    check("rose area = petals x pi / (4k): pi/4 for odd k, pi/2 for even k", max(errs) < 1e-9,
          f"max error {max(errs):.1e} over k = 1..8")

    # 4 Maurer rose: 361 points, starts and ends at the origin
    P = maurer(6, 71)
    check("Maurer rose: 361 points, 360 segments, closed at the origin", P.shape == (361, 2) and
          np.allclose(P[0], 0) and np.allclose(P[-1], 0), f"first {P[0].round(12)}, last {P[-1].round(12)}")

    # 5 distinct vertices (our derivation): the angle k d mod 360 takes 360 / g values, g = gcd(d, 360);
    # angles where sin(n a) = 0 all land on the origin, and for odd n the angles a and a + 180 give the
    # same point (r -> -r), so those pairs merge when 180 is a multiple of g
    rows = []
    for n in (5, 6):
        for d in (1, 29, 36, 45, 71, 72, 90, 120, 97):
            Pm = maurer(n, d)
            uniq = len({(round(x, 9) + 0.0, round(y, 9) + 0.0) for x, y in Pm[:-1]})
            g = math.gcd(d, 360)
            zeros = sum(1 for a in range(0, 360, g) if (n * a) % 180 == 0)
            nonzero = 360 // g - zeros
            if n % 2 and 180 % g == 0:
                nonzero //= 2
            rows.append((n, d, uniq, nonzero + (1 if zeros else 0)))
    ok = all(u == w for _, _, u, w in rows)
    check("distinct vertices follow 360 / gcd(d, 360) (zeros merge at the origin, odd n pairs up)", ok,
          f"{len(rows)} (n, d) pairs; e.g. " + "; ".join(f"({n},{d}): {u}" for n, d, u, _ in rows[:5]))

    # 6 d = 1 traces the rose itself; the chord to the rose is small
    Pm = maurer(4, 1)
    mids = (Pm[1:] + Pm[:-1]) / 2
    t = np.linspace(0, 2 * np.pi, 20001)
    dense = np.c_[np.sin(4 * t) * np.cos(t), np.sin(4 * t) * np.sin(t)]
    dev = np.sqrt(((mids[:, None, :] - dense[None, :, :]) ** 2).sum(-1)).min(1)
    check("d = 1: the Maurer rose is the rose drawn with 1-degree steps", dev.max() < 0.01,
          f"chord midpoints lie within {dev.max():.4f} of the rose (radius 1)")

    # 7 (n, 360 - d) is the mirror image of (n, d) in the y axis (our derivation)
    A = maurer(5, 97)
    B = maurer(5, 263)
    check("(n, 360 - d) mirrors (n, d) across the y axis", np.allclose(B, A * [-1, 1], atol=1e-12),
          f"max difference {np.abs(B - A * [-1, 1]).max():.1e}")

    # 8 times-table envelope: (m P + Q)/(m + 1) matches intersections of neighbouring chords
    phi = np.linspace(0.05, 2 * np.pi - 0.05, 400)
    errs = {}
    for m in (2, 3, 4, 5):
        good = np.abs(np.sin((m - 1) * phi / 2)) > 0.05  # skip near-cusp chords of zero length
        e = np.abs(envelope(m, phi[good]) - chord_intersections(m, phi[good]))
        errs[m] = float(e.max())
    check("chord envelope = (m P + Q) / (m + 1), against neighbouring-chord intersections (our derivation)",
          max(errs.values()) < 1e-3, ", ".join(f"m={m}: {v:.1e}" for m, v in errs.items()))

    # 9 cusps: m - 1 of them, at radius (m - 1)/(m + 1); the curve touches the circle
    rows, ok = [], True
    for m in range(2, 8):
        t = np.linspace(0, 2 * np.pi, 200000, endpoint=False)
        E = envelope(m, t)
        speed = np.abs(np.gradient(E, t))
        loc = (speed < np.roll(speed, 1)) & (speed < np.roll(speed, -1)) & (speed < 1e-3)
        cusps = int(loc.sum())
        rmin, rmax = float(np.abs(E).min()), float(np.abs(E).max())
        ok &= cusps == m - 1 and abs(rmin - (m - 1) / (m + 1)) < 1e-6 and abs(rmax - 1) < 1e-6
        rows.append(f"x{m}: {cusps} cusps, r {rmin:.3f}..{rmax:.3f}")
    check("x m envelope: m - 1 cusps at radius (m-1)/(m+1), touching the circle (x2 = cardioid)", ok, "; ".join(rows))

    # 10 SVG: one closed polyline of 361 points
    svg = write_svg(f"{tmp}/maurer_test.svg", 6, 71)
    root = ET.fromstring(svg)
    pl = root.findall("{http://www.w3.org/2000/svg}polyline")
    pts = pl[0].get("points").split() if pl else []
    check("SVG: one polyline, 361 points, first = last", len(pl) == 1 and len(pts) == 361 and pts[0] == pts[-1],
          f"{len(pl)} polyline, {len(pts)} points")

    # 11 render
    a = render(f"{tmp}/mr_a.png")
    b = render(f"{tmp}/mr_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="maurer_rose.png")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--d", type=int, default=71)
    ap.add_argument("--svg", help="also write the (n, d) Maurer rose as one SVG path")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed, a.n, a.d)
    print(f"wrote {a.out}")
    if a.svg:
        write_svg(a.svg, a.n, a.d)
        print(f"wrote {a.svg}")


if __name__ == "__main__":
    main()
