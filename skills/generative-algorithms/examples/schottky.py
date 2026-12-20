#!/usr/bin/env python3
"""Schottky groups: pair up circles with Moebius maps and draw the limit set ("Indra's pearls").

A Moebius map z -> (alpha z + beta)/(gamma z + delta) sends circles to circles. Take 2g disjoint circles and
g maps, each taking the outside of one circle onto the inside of its partner (Wikipedia, "Schottky group").
Every reduced word in the generators and their inverses (a, b, A = a^-1, B = b^-1, never a next to A) maps
the inside of one circle to a smaller disc nested inside the last one; the limit set is what is left as
the words grow. Mumford, Series and Wright's book Indra's Pearls draws it with a depth-first search over
the words, which is what `limit_discs` does (stop a branch when its disc is smaller than eps). When
neighbouring circles touch, the limit set closes up into a curve, "Indra's necklace".

  python3 schottky.py --out schottky.png
  python3 schottky.py --single pearls.png --kind kissing --size 900
  python3 schottky.py --selftest           # 12 checks

The kissing pair a = [[sqrt 2, 1], [1, sqrt 2]], b = [[sqrt 2, i], [-i, sqrt 2]] is the Indra's necklace
example quoted (from the book) in the University of Luxembourg student report listed in sources.md. The
pairing formula and everything else here is our derivation; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- Moebius maps
def mob(M, z):
    return (M[0, 0] * z + M[0, 1]) / (M[1, 0] * z + M[1, 1])


def inv(M):
    return np.array([[M[1, 1], -M[0, 1]], [-M[1, 0], M[0, 0]]], complex)


def normalise(M):
    return M / np.sqrt(np.linalg.det(M))


def circumcircle(p, q, r):
    ax, ay, bx, by, cx, cy = p.real, p.imag, q.real, q.imag, r.real, r.imag
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    c = complex(ux, uy)
    return c, abs(p - c)


def image_circle(M, c, r):
    """Image of the circle (c, r): map three points and take the circle through them."""
    pts = c + r * np.exp(1j * np.array([0.3, 2.4, 4.4]))
    w = mob(M, pts)
    return circumcircle(*w)


def image_disc(M, c, r):
    """Image of the closed disc: a disc (if the pole -delta/gamma is outside), returned as (centre, radius)."""
    cc, rr = image_circle(M, c, r)
    return cc, rr


def pairing(P, r, Q, s, turn=0.0):
    """Moebius map taking the circle (P, r) onto (Q, s), outside onto inside: z -> Q + s r e^{i turn}/(z - P)
    (our derivation). Normalised to determinant 1."""
    u = complex(math.cos(turn), math.sin(turn))
    return normalise(np.array([[Q, -Q * P + s * r * u], [1, -P]], complex))


def isometric_circles(M):
    """For M = [[a, b], [c, d]] (det 1): M maps the circle |c z + d| = 1 (centre -d/c, radius 1/|c|) onto
    |c z - a| = 1 (centre a/c), outside onto inside."""
    a, b, c, d = M.ravel()
    return (-d / c, 1 / abs(c)), (a / c, 1 / abs(c))


# ---------------------------------------------------------------- groups
def separated_group(r=0.68, turn_b=0.0):
    """Four disjoint circles of radius r at +-1, +-i; a pairs the left with the right, b the bottom with the top."""
    a = pairing(-1, r, 1, r)
    b = pairing(-1j, r, 1j, r, turn_b)
    circles = {"A": (-1, r), "a": (1, r), "B": (-1j, r), "b": (1j, r)}   # disc D[x] that word letter x lands in
    return {"a": a, "A": inv(a), "b": b, "B": inv(b)}, circles


def kissing_group():
    s2 = math.sqrt(2)
    a = np.array([[s2, 1], [1, s2]], complex)
    b = np.array([[s2, 1j], [-1j, s2]], complex)
    (ca, ra), (cA, rA) = isometric_circles(a)
    (cb, rb), (cB, rB) = isometric_circles(b)
    circles = {"a": (cA, rA), "A": (ca, ra), "b": (cB, rB), "B": (cb, rb)}
    return {"a": a, "A": inv(a), "b": b, "B": inv(b)}, circles


INVERSE = {"a": "A", "A": "a", "b": "B", "B": "b"}


def limit_discs(gens, discs, eps=0.01, max_depth=30, max_count=400000):
    """Depth-first search over reduced words. Returns a list of (word, centre, radius) leaves."""
    out = []
    stack = [(x, gens[x], discs[x]) for x in "abAB"]
    while stack:
        w, M, (c, r) = stack.pop()
        if r < eps or len(w) >= max_depth or len(out) + len(stack) > max_count:
            out.append((w, c, r))
            continue
        for y in "abAB":
            if y == INVERSE[w[-1]]:
                continue
            cy, ry = discs[y]
            cc, rr = image_disc(M, cy, ry)
            stack.append((w + y, M @ gens[y], (cc, rr)))
    return out


def words(n):
    if n == 0:
        return [""]
    out = []
    for w in words(n - 1):
        for y in "abAB":
            if w and y == INVERSE[w[-1]]:
                continue
            out.append(w + y)
    return out


def word_matrix(gens, w):
    M = np.eye(2, dtype=complex)
    for x in w:
        M = M @ gens[x]
    return M


def fixed_points(M):
    a, b, c, d = M.ravel()
    disc = np.sqrt((a - d) ** 2 + 4 * b * c)
    return ((a - d) + disc) / (2 * c), ((a - d) - disc) / (2 * c)


# ---------------------------------------------------------------- drawing
def ramp(t):
    k = np.array([0.0, 1 / 3, 2 / 3])
    v = 0.5 + 0.5 * np.cos(2 * math.pi * (t - k))
    return tuple(int(50 + 200 * x) for x in v)


def draw_discs(size, leaves, view, colour_by="first", fill=True, ss=3, min_px=0.6):
    S = size * ss
    im = Image.new("RGB", (S, S), BG)
    dr = ImageDraw.Draw(im)
    x0, y0, span = view
    sc = S / span
    col = {"a": 0.0, "b": 0.25, "A": 0.5, "B": 0.75}
    for w, c, r in sorted(leaves, key=lambda t: -t[2]):
        x, y = (c.real - x0) * sc, (y0 - c.imag) * sc
        rr = max(r * sc, min_px * ss)
        t = col[w[0]] + (0.08 * len(w) / 12 if colour_by == "depth" else 0)
        if fill:
            dr.ellipse([x - rr, y - rr, x + rr, y + rr], fill=ramp(t))
        else:
            dr.ellipse([x - rr, y - rr, x + rr, y + rr], outline=ramp(t), width=ss)
    return im.resize((size, size), Image.LANCZOS)


def overlay(size, gens, discs, leaves, view):
    """Faint outlines of the length-1 and length-2 discs under the filled limit-set discs."""
    rings = limit_discs(gens, discs, eps=0.0, max_depth=2) + [(x, c, r) for x, (c, r) in discs.items()]
    faint = np.asarray(draw_discs(size, rings, view, fill=False), float) * 0.45
    dots = np.asarray(draw_discs(size, leaves, view, min_px=1.4), float)
    return Image.fromarray(np.maximum(faint, dots).astype(np.uint8))


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Schottky groups: Moebius maps pair circles; nested images of discs shrink onto the limit set (Indra's pearls)",
            fill=(200, 200, 210))
    gens, discs = separated_group()
    shallow = [lf for lf in limit_discs(gens, discs, eps=0.0, max_depth=3)]
    im.paste(draw_discs(size, shallow + [(x, c, r) for x, (c, r) in discs.items()], (-1.9, 1.9, 3.8), fill=False), (20, 40))
    dr.text((20, 284), "radius 0.68: words of length 1-3", fill=(180, 180, 190))
    g1, d1 = separated_group(r=0.703)
    deep = limit_discs(g1, d1, eps=0.003)
    im.paste(overlay(size, g1, d1, deep, (-1.9, 1.9, 3.8)), (265, 40))
    dr.text((265, 284), f"radius 0.703: limit set, {len(deep)} discs", fill=(180, 180, 190))
    kg, kd = kissing_group()
    rings = [lf for lf in limit_discs(kg, kd, eps=0.0, max_depth=4)] + [(x, c, r) for x, (c, r) in kd.items()]
    pa = draw_discs(size, rings, (-2.6, 2.6, 5.2), fill=False)
    pb = draw_discs(size, limit_discs(kg, kd, eps=0.006), (-2.6, 2.6, 5.2))
    im.paste(Image.fromarray(np.maximum(np.asarray(pa), np.asarray(pb))), (510, 40))
    dr.text((510, 284), "kissing circles: Indra's necklace", fill=(180, 180, 190))
    gens2, discs2 = separated_group(r=0.705, turn_b=0.5)
    tw = limit_discs(gens2, discs2, eps=0.003)
    im.paste(overlay(size, gens2, discs2, tw, (-1.9, 1.9, 3.8)), (755, 40))
    dr.text((755, 284), "radius 0.705, b turned 0.5 rad", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    P, r, Q, s = 0.3 - 1.1j, 0.5, 1.2 + 0.4j, 0.7
    T = pairing(P, r, Q, s, 0.8)
    on = mob(T, P + r * np.exp(1j * rng.uniform(0, 2 * math.pi, 200)))
    outside = P + (r + rng.uniform(0.01, 5, 200)) * np.exp(1j * rng.uniform(0, 2 * math.pi, 200))
    check("the pairing map z -> Q + s r e^{it}/(z - P) takes circle (P, r) onto circle (Q, s), outside onto inside",
          np.abs(np.abs(on - Q) - s).max() < 1e-12 and (np.abs(mob(T, outside) - Q) < s).all(),
          f"on-circle error {np.abs(np.abs(on - Q) - s).max():.1e}, 200/200 outside points land inside (our derivation)")

    worst = 0.0
    for _ in range(30):
        M = normalise(rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2)))
        c, rr = complex(*rng.uniform(-2, 2, 2)), rng.uniform(0.2, 1.0)
        if abs(-M[1, 1] / M[1, 0] - c) - rr < 0.05 and abs(-M[1, 1] / M[1, 0] - c) > rr - 0.05:
            continue
        cc, r2 = image_circle(M, c, rr)
        w = mob(M, c + rr * np.exp(1j * np.linspace(0, 2 * math.pi, 400)))
        worst = max(worst, float(np.abs(np.abs(w - cc) - r2).max() / r2))
    check("Moebius maps send circles to circles", worst < 1e-9, f"400 points per circle, worst relative error {worst:.1e} over random maps")

    gens, discs = separated_group()
    tr = [complex(np.trace(gens[x])) for x in "ab"]
    fa = fixed_points(gens["a"])
    inside = [min(abs(f - discs[x][0]) - discs[x][1] for x in "aA") < 0 for f in fa]
    check("the generators are loxodromic (trace not in [-2, 2]) with one fixed point inside each of their two circles",
          all(abs(t) > 2 or abs(t.imag) > 1e-9 for t in tr) and all(inside),
          f"|trace| {abs(tr[0]):.3f} (purely imaginary) and {abs(tr[1]):.3f}; fixed points of a at {fa[0].real:.3f} and {fa[1].real:.3f}")

    counts = [len(words(n)) for n in range(1, 7)]
    check("there are 4 * 3^(n-1) reduced words of length n", counts == [4 * 3 ** (n - 1) for n in range(1, 7)], f"{counts}")

    ident = 0
    for w in words(6) + words(5) + words(4):
        M = word_matrix(gens, w)
        if np.allclose(M, np.eye(2)) or np.allclose(M, -np.eye(2)):
            ident += 1
    check("the group is free: no reduced word up to length 6 is the identity", ident == 0, f"{len(words(6)) + len(words(5)) + len(words(4))} words checked")

    nested = 0
    total = 0
    for w in words(4):
        M = word_matrix(gens, w[:-1])
        pc, pr = image_disc(word_matrix(gens, w[:-2]), *discs[w[-2]]) if len(w) > 1 else (None, None)
        cc, rr = image_disc(M, *discs[w[-1]])
        total += 1
        if abs(cc - pc) + rr <= pr + 1e-12:
            nested += 1
    check("each word's disc lies inside its parent's disc", nested == total, f"{nested} / {total} discs of length-4 words")

    leaves = limit_discs(gens, discs, eps=0.002)
    area = [sum(rr * rr for w, c, rr in limit_discs(gens, discs, eps=0.0, max_depth=n)) * math.pi for n in (2, 4, 6, 8)]
    check("the total area of the discs shrinks toward zero (the limit set has measure zero)", all(x > y for x, y in zip(area, area[1:])) and area[-1] < 0.05 * area[0],
          f"area at word length 2, 4, 6, 8: {', '.join(f'{x:.4f}' for x in area)}")

    pts = []
    for w in words(5):
        f = fixed_points(word_matrix(gens, w))
        pts += list(f)
    pts = np.array(pts)
    imgs = np.concatenate([mob(gens[x], pts) for x in "abAB"])
    cen = np.array([c for _, c, _ in leaves])
    rad = np.array([rr for _, _, rr in leaves])
    covered = np.mean([(np.abs(cen - p) <= rad + 1e-9).any() for p in pts])
    covered2 = np.mean([(np.abs(cen - p) <= rad + 1e-9).any() for p in imgs])
    check("fixed points of words lie in the limit set, and so do their images under every generator (the set is invariant)",
          covered == 1.0 and covered2 == 1.0, f"{len(pts)} fixed points of length-5 words and {len(imgs)} images, all inside leaf discs of size under 0.002")

    boxes = [2 ** k for k in range(4, 9)]
    lp = np.concatenate([c + rr * np.exp(1j * np.linspace(0, 2 * math.pi, 6, endpoint=False)) for _, c, rr in leaves])
    nb = [len(set(zip(np.floor((lp.real + 2) * b / 4).astype(int), np.floor((lp.imag + 2) * b / 4).astype(int)))) for b in boxes]
    dim = float(np.polyfit(np.log(boxes), np.log(nb), 1)[0])
    check("the limit set's box-counting dimension is between 0 and 1 for these well-separated circles", 0.2 < dim < 1.0,
          f"{dim:.3f} from {len(leaves)} discs under 0.002, boxes 16..256 across 4 units (our measurement)")

    kg, kd = kissing_group()
    comm = kg["a"] @ kg["b"] @ kg["A"] @ kg["B"]
    tangent = [abs(abs(kd[x][0] - kd[y][0]) - (kd[x][1] + kd[y][1])) for x, y in (("a", "b"), ("b", "A"), ("A", "B"), ("B", "a"))]
    check("Indra's necklace: neighbouring circles touch and the commutator a b A B is parabolic, trace -2",
          max(tangent) < 1e-12 and abs(np.trace(comm) + 2) < 1e-12, f"tangency gaps {max(tangent):.1e}, trace(abAB) = {complex(np.trace(comm)).real:.12f}")

    kl = limit_discs(kg, kd, eps=0.005)
    kc = np.array([c for _, c, _ in kl])
    kr = np.array([rr for _, _, rr in kl])
    off = np.abs(np.abs(kc) - 1.0)
    check("both maps keep the unit disc, so the necklace is the unit circle: every small disc touches |z| = 1 (our measurement)",
          float((off - kr).max()) < 1e-9, f"{len(kl)} discs, worst gap between disc and circle {float((off - kr).max()):.1e}")

    A = np.asarray(render(f"{tmp}/sk_a.png"), float)
    B = np.asarray(render(f"{tmp}/sk_b.png"), float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="schottky.png")
    ap.add_argument("--single", help="write one large limit set here")
    ap.add_argument("--kind", choices=["separated", "kissing"], default="separated")
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        if a.kind == "kissing":
            g, d = kissing_group()
            draw_discs(a.size, limit_discs(g, d, eps=0.002), (-2.6, 2.6, 5.2)).save(a.single)
        else:
            g, d = separated_group()
            draw_discs(a.size, limit_discs(g, d, eps=0.0015), (-1.9, 1.9, 3.8)).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
