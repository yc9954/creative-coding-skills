#!/usr/bin/env python3
"""Lissajous knots: three cosines with different frequencies, closed into a knot.

    x = cos(nx t + px),  y = cos(ny t + py),  z = cos(nz t + pz),  0 <= t < 2 pi

With nx, ny, nz pairwise coprime and generic phases the curve never meets itself, so it is a knot
(Wikipedia, "Lissajous knot"). Its top view is a planar Lissajous figure, and every crossing of that
figure becomes an over- or under-pass decided by z. Replacing cos with a triangle wave gives the same
knot as a billiard path bouncing inside a cube.

This file also turns any sampled closed curve into a knot diagram (projection crossings, arcs,
crossing signs) and computes its Alexander polynomial from the Alexander matrix, so the page's
claims can be checked: with all frequencies odd the polynomial is a perfect square, with one even it
is a square mod 2, and the Arf invariant is always 0 (|Delta(-1)| = +-1 mod 8), which rules out the
trefoil and the figure-eight knot.

  python3 lissajous_knots.py --out lissajous_knots.png
  python3 lissajous_knots.py --freq 3 2 7 --phase 0.7 0.2 0 --single k327.png
  python3 lissajous_knots.py --freq 3 2 5 --alexander       # print the diagram and its polynomial
  python3 lissajous_knots.py --selftest                     # 11 checks

Written from Wikipedia's "Lissajous knot" page; the Alexander-matrix rule is the standard one from knot
theory texts (checked here on knots with known polynomials). No code copied.
"""
import argparse
import math
import sys
from fractions import Fraction

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- curves
def lissajous(freq, phase, n=1600, wave="cos"):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    cols = []
    for f, p in zip(freq, phase):
        a = f * t + p
        if wave == "cos":
            cols.append(np.cos(a))
        else:  # triangle wave with the same period and peaks as cos: 1 at 0, -1 at pi
            u = np.mod(a, 2 * math.pi) / math.pi
            cols.append(1 - 2 * np.minimum(u, 2 - u))
    return np.stack(cols, 1)


def torus_knot(p, q, n=1200):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = 2 + np.cos(q * t)
    return np.stack([r * np.cos(p * t), r * np.sin(p * t), -np.sin(q * t)], 1)


def figure_eight(n=1200):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = 2 + np.cos(2 * t)
    return np.stack([r * np.cos(3 * t), r * np.sin(3 * t), np.sin(4 * t)], 1)


def circle(n=200):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([np.cos(t), np.sin(t), 0 * t], 1)


def min_self_distance(P, skip=6):
    """Smallest distance between samples at least `skip` apart along the closed curve."""
    n = len(P)
    best = np.inf
    for i in range(0, n, 1):
        d = np.linalg.norm(P - P[i], axis=1)
        j = np.arange(n)
        gap = np.minimum(np.abs(j - i), n - np.abs(j - i))
        d = d[gap >= skip]
        best = min(best, float(d.min()))
    return best


# ---------------------------------------------------------------- knot diagram
def crossings(P):
    """Crossings of the xy projection of a closed polyline.
    Returns a list of (pos_over, pos_under, sign); positions are segment index + fraction."""
    n = len(P)
    A, B = P[:, :2], np.roll(P[:, :2], -1, 0)
    D = B - A
    out = []
    for i in range(n):
        j = np.arange(i + 2, n)
        if i == 0:
            j = j[j != n - 1]
        if len(j) == 0:
            continue
        d1, d2 = D[i], D[j]
        den = d1[0] * d2[:, 1] - d1[1] * d2[:, 0]
        w = A[j] - A[i]
        s = (w[:, 0] * d2[:, 1] - w[:, 1] * d2[:, 0]) / np.where(den == 0, np.nan, den)
        u = (w[:, 0] * d1[1] - w[:, 1] * d1[0]) / np.where(den == 0, np.nan, den)
        hit = (s >= 0) & (s < 1) & (u >= 0) & (u < 1)
        for k in np.nonzero(hit)[0]:
            jj = int(j[k])
            zi = P[i, 2] + s[k] * (P[(i + 1) % n, 2] - P[i, 2])
            zj = P[jj, 2] + u[k] * (P[(jj + 1) % n, 2] - P[jj, 2])
            if zi > zj:
                over, under, To, Tu = i + s[k], jj + u[k], d1, D[jj]
            else:
                over, under, To, Tu = jj + u[k], i + s[k], D[jj], d1
            sign = 1 if To[0] * Tu[1] - To[1] * Tu[0] > 0 else -1
            out.append((float(over), float(under), sign))
    return out


def alexander_matrix_rows(P):
    cr = crossings(P)
    m = len(cr)
    if m == 0:
        return m, []
    unders = sorted(range(m), key=lambda c: cr[c][1])
    under_pos = [cr[c][1] for c in unders]
    # arc a runs from under-pass a - 1 to under-pass a (cyclically); index arcs by the under-pass that ends them
    def arc_at(pos):
        k = int(np.searchsorted(under_pos, pos))
        return k % m
    rows = []
    for rank, c in enumerate(unders):
        over, under, sign = cr[c]
        i_in = rank % m               # arc that ends at this under-pass
        j_out = (rank + 1) % m        # arc that starts here
        k = arc_at(over)
        rows.append((k, i_in, j_out, sign))
    return m, rows


def det_int(M):
    """Exact integer determinant (Bareiss)."""
    M = [list(r) for r in M]
    n = len(M)
    if n == 0:
        return 1
    sign, prev = 1, 1
    for k in range(n - 1):
        if M[k][k] == 0:
            sw = next((r for r in range(k + 1, n) if M[r][k] != 0), None)
            if sw is None:
                return 0
            M[k], M[sw] = M[sw], M[k]
            sign = -sign
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                M[i][j] = (M[i][j] * M[k][k] - M[i][k] * M[k][j]) // prev
        prev = M[k][k]
    return sign * M[n - 1][n - 1]


def alexander(P):
    """Alexander polynomial (list of integer coefficients, lowest first), normalised: no t^k factor,
    positive lowest coefficient."""
    m, rows = alexander_matrix_rows(P)
    if m <= 1:
        return [1]

    def at(t):
        M = [[0] * m for _ in range(m)]
        for r, (k, i, j, sign) in enumerate(rows):
            M[r][k] += 1 - t
            if sign > 0:
                M[r][i] += t
                M[r][j] -= 1
            else:
                M[r][i] -= 1
                M[r][j] += t
        return det_int([row[:-1] for row in M[:-1]])

    xs = list(range(2, m + 3))
    ys = [at(x) for x in xs]
    # Lagrange interpolation with exact fractions
    coef = [Fraction(0)] * len(xs)
    for a, (xa, ya) in enumerate(zip(xs, ys)):
        basis = [Fraction(1)]
        den = 1
        for b, xb in enumerate(xs):
            if b == a:
                continue
            basis = [Fraction(0)] + basis
            for q in range(len(basis) - 1):
                basis[q] -= xb * basis[q + 1]
            den *= xa - xb
        for q in range(len(basis)):
            coef[q] += ya * basis[q] / den
    c = [int(v) for v in coef]
    assert all(v.denominator == 1 for v in coef)
    while c and c[-1] == 0:
        c.pop()
    while c and c[0] == 0:
        c.pop(0)
    if not c:
        return [0]
    if c[0] < 0:
        c = [-v for v in c]
    return c


def poly_str(c):
    terms = []
    for i, v in enumerate(c):
        if v == 0:
            continue
        mon = "" if i == 0 else ("t" if i == 1 else f"t^{i}")
        num = "" if (abs(v) == 1 and i > 0) else str(abs(v))
        terms.append(("-" if v < 0 else "+") + num + mon)
    s = "".join(terms)
    return s[1:] if s.startswith("+") else s


def poly_eval(c, t):
    return sum(v * t ** i for i, v in enumerate(c))


def poly_sqrt(c):
    """Integer polynomial f with f*f == c (or -c), else None."""
    for sgn in (1, -1):
        d = [sgn * v for v in c]
        if len(d) % 2 == 0 or d[-1] <= 0:
            continue
        lead = math.isqrt(d[-1])
        if lead * lead != d[-1]:
            continue
        deg = (len(d) - 1) // 2
        f = [Fraction(0)] * (deg + 1)
        f[deg] = Fraction(lead)
        for k in range(deg - 1, -1, -1):
            # coefficient of t^(deg + k) in f^2
            s = sum(f[i] * f[deg + k - i] for i in range(k + 1, deg + 1) if 0 <= deg + k - i <= deg)
            f[k] = (Fraction(d[deg + k]) - s) / (2 * f[deg])
        sq = np.convolve([float(v) for v in f], [float(v) for v in f])
        if all(v.denominator == 1 for v in f) and np.allclose(sq, d):
            return [int(v) for v in f]
    return None


def square_mod2(c):
    odd = [v % 2 for v in c[1::2]]
    even = [v % 2 for v in c[0::2]]
    return not any(odd) or not any(even)


def arf(c):
    d = abs(poly_eval(c, -1))
    return 0 if d % 8 in (1, 7) else 1


# ---------------------------------------------------------------- render
def view(P, yaw=0.5, pitch=0.6):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    R = np.array([[cy, -sy, 0], [sy * cp, cy * cp, -sp], [sy * sp, cy * sp, cp]])
    return P @ R.T


def draw_knot(dr, P, box, yaw=0.5, pitch=0.6, width=4, cube=False):
    x0, y0, w, h = box
    V = view(P, yaw, pitch)
    s = 0.42 * min(w, h) / 1.75
    cx, cy = x0 + w / 2, y0 + h / 2
    if cube:
        corners = np.array([[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], float)
        Cv = view(corners, yaw, pitch)
        for a in range(8):
            for b in range(a + 1, 8):
                if np.abs(corners[a] - corners[b]).sum() == 2:
                    dr.line([(cx + s * Cv[a, 0], cy - s * Cv[a, 1]), (cx + s * Cv[b, 0], cy - s * Cv[b, 1])], fill=(60, 64, 80), width=1)
    n = len(V)
    order = np.argsort(V[:, 2] + np.roll(V[:, 2], -1))  # far first (smaller depth = farther)
    zmin, zmax = V[:, 2].min(), V[:, 2].max()
    def seg(i):
        j = (i + 1) % n
        return [(cx + s * V[i, 0], cy - s * V[i, 1]), (cx + s * V[j, 0], cy - s * V[j, 1])]

    def colour(i):
        tz = (V[i, 2] - zmin) / (zmax - zmin + 1e-9)
        col = (0.55 + 0.45 * np.cos(2 * math.pi * (i / n + np.array([0.0, 0.33, 0.67])))) * (0.45 + 0.55 * tz)
        return tuple(int(255 * v) for v in col)

    drawn = np.zeros(n, bool)
    for i in order:
        dr.line(seg(i), fill=BG, width=width + 4)  # dark rim makes over-passes read as gaps
        drawn[i] = True
        for k in (i - 1, i, i + 1):  # repaint neighbours the rim just covered
            k %= n
            if drawn[k]:
                dr.line(seg(k), fill=colour(k), width=width)


KNOTS = [((3, 2, 5), (0.7, 0.2, 0.0), "cos"), ((3, 2, 7), (0.7, 0.2, 0.0), "cos"),
         ((3, 5, 7), (0.3, 0.9, 0.1), "cos"), ((3, 2, 5), (0.7, 0.2, 0.0), "tri")]


def render(out):
    W, H, S = 1000, 340, 2  # draw at 2x and shrink for smooth lines
    big = Image.new("RGB", (W * S, H * S), BG)
    bd = ImageDraw.Draw(big)
    for i, (f, p, wave) in enumerate(KNOTS):
        x0 = 20 + i * 245
        draw_knot(bd, lissajous(f, p, 2400, wave), (x0 * S, 40 * S, 230 * S, 230 * S), width=3 * S, cube=(wave == "tri"))
    im = big.resize((W, H), Image.LANCZOS)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Lissajous knots: x = cos(nx t + px), y = cos(ny t + py), z = cos(nz t + pz)", fill=(200, 200, 210))
    for i, (f, p, wave) in enumerate(KNOTS):
        label = f"({f[0]}, {f[1]}, {f[2]})" + (" billiard in a cube" if wave == "tri" else "")
        dr.text((20 + i * 245, 284), label, fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    known = {
        "unknot": (circle(), [1]),
        "trefoil (2,3)": (torus_knot(2, 3), [1, -1, 1]),
        "figure-eight": (figure_eight(), [1, -3, 1]),
        "torus (2,5)": (torus_knot(2, 5), [1, -1, 1, -1, 1]),
        "torus (3,4)": (torus_knot(3, 4, 2000), [1, -1, 0, 1, 0, -1, 1]),
    }
    got = {k: alexander(P) for k, (P, _) in known.items()}
    ok = all(got[k] == v for k, (_, v) in known.items())
    check("Alexander polynomial from a diagram matches standard values on 5 known knots", ok,
          ", ".join(f"{k} {poly_str(got[k])}" for k in known))

    coprime = [(3, 2, 5), (3, 2, 7), (3, 5, 7), (2, 3, 5), (5, 2, 7), (3, 4, 5)]
    ph = (0.7, 0.2, 0.0)
    dists = [min_self_distance(lissajous(f, ph, 900)) for f in coprime]
    check("pairwise coprime frequencies with generic phases give a curve that never meets itself",
          min(dists) > 0.02, f"closest approach {min(dists):.3f} over {len(coprime)} triples")

    bad = min_self_distance(lissajous((2, 4, 3), ph, 1200))
    check("frequencies sharing a factor (2, 4, 3) make the curve cross itself", bad < 0.01,
          f"closest approach {bad:.4f}")

    t = np.linspace(0, 2 * math.pi, 400, endpoint=False)
    P = lissajous((3, 5, 7), ph, 400)
    sym_odd = float(np.abs(np.roll(P, -200, 0) + P).max())
    Q = lissajous((3, 2, 5), ph, 400)
    R = np.roll(Q, -200, 0)
    sym_even = float(np.abs(R - Q * np.array([-1, 1, -1])).max())
    check("all-odd frequencies: point reflection r(t + pi) = -r(t); one even: 180-degree turn about that axis",
          sym_odd < 1e-12 and sym_even < 1e-12, f"errors {sym_odd:.1e} (3,5,7) and {sym_even:.1e} (3,2,5)")

    counts = {}
    for f in [(3, 2, 5), (3, 2, 7), (3, 5, 7), (2, 3, 5), (5, 2, 7)]:
        counts[f] = (len(crossings(lissajous(f, ph, 2400))), 2 * f[0] * f[1] - f[0] - f[1])
    check("top-view crossings = 2 nx ny - nx - ny", all(a == b for a, b in counts.values()),
          ", ".join(f"{f} {a}" for f, (a, b) in counts.items()) + " (our count)")

    polys = {f: alexander(lissajous(f, ph, 2400)) for f in [(3, 2, 5), (3, 2, 7), (2, 3, 7), (5, 2, 7), (3, 4, 5)]}
    nontriv = sum(len(c) > 1 for c in polys.values())
    check("Alexander polynomials of Lissajous knots are knot polynomials: Delta(1) = +-1 and symmetric",
          all(abs(poly_eval(c, 1)) == 1 and c == c[::-1] for c in polys.values()) and nontriv >= 3,
          "; ".join(f"{f}: {poly_str(c)}" for f, c in polys.items()))

    odd_cases = [(f, q) for f in [(3, 5, 7), (5, 3, 7), (3, 7, 5), (7, 3, 5), (5, 7, 3), (3, 5, 11), (5, 3, 11), (3, 5, 13), (5, 7, 9)]
                 for q in [(0.7, 0.2, 0.1), (0.3, 0.9, 0.1)]]
    odd_polys = {fq: alexander(lissajous(fq[0], fq[1], 3000)) for fq in odd_cases}
    roots = {fq: poly_sqrt(c) for fq, c in odd_polys.items()}
    distinct = sorted({tuple(r) for r in roots.values() if r and len(r) > 1}, key=len)
    check("all-odd frequencies: Alexander polynomial is a perfect square (page)",
          all(r is not None for r in roots.values()) and sum(len(c) > 1 for c in odd_polys.values()) >= 10,
          f"{len(odd_cases)} knots (9 triples x 2 phase sets), {sum(len(c) > 1 for c in odd_polys.values())} non-trivial; roots "
          + ", ".join(poly_str(list(r)) for r in distinct))

    check("one even frequency: Alexander polynomial is a square mod 2 (page)", all(square_mod2(c) for c in polys.values()),
          "odd-power coefficients even or even-power ones even, after removing t^k, for all 5")

    dets = {f: abs(poly_eval(c, -1)) for f, c in list(polys.items()) + list(odd_polys.items())}
    tref, fig8 = abs(poly_eval(got["trefoil (2,3)"], -1)), abs(poly_eval(got["figure-eight"], -1))
    check("Arf invariant 0 for every Lissajous knot (det = +-1 mod 8); trefoil and figure-eight have Arf 1",
          all(d % 8 in (1, 7) for d in dets.values()) and arf(got["trefoil (2,3)"]) == 1 and arf(got["figure-eight"]) == 1,
          "dets " + ", ".join(str(d) for d in dets.values()) + f"; trefoil {tref}, figure-eight {fig8}")

    tri = {f: alexander(lissajous(f, ph, 2400, "tri")) for f in [(3, 2, 5), (3, 2, 7)]}
    check("triangle waves (billiard knot in a cube) give the same knot polynomial as cosines",
          all(tri[f] == polys[f] for f in tri), "; ".join(f"{f}: {poly_str(c)}" for f, c in tri.items()))

    a = render(f"{tmp}/lk_a.png")
    b = render(f"{tmp}/lk_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="lissajous_knots.png")
    ap.add_argument("--freq", type=int, nargs=3, default=[3, 2, 5])
    ap.add_argument("--phase", type=float, nargs=3, default=[0.7, 0.2, 0.0])
    ap.add_argument("--wave", choices=["cos", "tri"], default="cos")
    ap.add_argument("--single", help="write one knot here")
    ap.add_argument("--alexander", action="store_true", help="print crossings and the Alexander polynomial")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.alexander:
        P = lissajous(a.freq, a.phase, 2400, a.wave)
        c = alexander(P)
        print(f"{len(crossings(P))} crossings in the top view; Alexander polynomial {poly_str(c)}; "
              f"determinant {abs(poly_eval(c, -1))}; Arf {arf(c)}")
        return
    if a.single:
        im = Image.new("RGB", (900, 900), BG)
        draw_knot(ImageDraw.Draw(im), lissajous(a.freq, a.phase, 3000, a.wave), (0, 0, 900, 900), width=8, cube=a.wave == "tri")
        im.save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
