#!/usr/bin/env python3
"""Circle inversion: Steiner chains, the Pappus chain and inverted pictures.

Inversion in the circle (c, k) sends a point p to c + k^2 (p - c) / |p - c|^2: points inside swap with
points outside, the circle itself stays put, circles go to circles (or lines when they pass through c),
tangency and angles survive. That makes it a tool for drawing: build an easy, symmetric picture (equal
circles rolling in a ring, circles stacked between two parallel lines) and invert it into a hard one.

  - Steiner chain: n circles in the ring between radii a and R, each touching both and its neighbours,
    close up when sin(pi m / n) = (R - a)/(R + a) (m = number of turns). Invert the ring and you get a
    chain between two non-concentric circles; by Steiner's porism it closes from any starting circle.
  - Pappus chain: in the arbelos (circles on AB, AC and CB), circles touching the AB and AC circles. An
    inversion at A turns those two circles into parallel lines, the chain into equal stacked circles, and
    proves that the n-th circle's centre sits n diameters above AB.

  python3 circle_inversion.py --out circle_inversion.png
  python3 circle_inversion.py --single steiner.png --n 9 --turns 1
  python3 circle_inversion.py --selftest              # 13 checks

Written from Wikipedia's Inversive geometry, Steiner chain and Pappus chain pages (their formulas did not
render, so the closed forms here are our derivation and the checks test them); no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- inversion
def invert_point(p, c, k):
    p = np.asarray(p, float)
    d = p - c
    return c + k * k * d / (d ** 2).sum(-1, keepdims=True)


def invert_circle(o, rho, c, k):
    """Image of the circle (o, rho) under inversion in (c, k); the circle must not pass through c.
    Returns (centre, radius). The image of a circle is a circle, but its centre is not the image of o."""
    o = np.asarray(o, float)
    d2 = float(((o - c) ** 2).sum())
    s = k * k / (d2 - rho * rho)
    return c + s * (o - c), abs(s) * rho


def circle_points(o, rho, n=720):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([o[0] + rho * np.cos(t), o[1] + rho * np.sin(t)], -1)


# ---------------------------------------------------------------- Steiner chains
def ring_ratio(n, m=1):
    """Outer / inner radius for which n equal circles close up in m turns (our derivation: the chain
    circles of radius q sit on the middle circle a + q, and sin(pi m / n) = q / (a + q))."""
    s = math.sin(math.pi * m / n)
    return (1 + s) / (1 - s)


def annular_chain(n, m=1, a=1.0, phase=0.0):
    s = math.sin(math.pi * m / n)
    q = a * s / (1 - s)
    R = a + 2 * q
    ang = phase + 2 * math.pi * m * np.arange(n) / n
    centres = (a + q) * np.stack([np.cos(ang), np.sin(ang)], -1)
    return a, R, centres, q


def general_chain(n, m=1, phase=0.0, c=np.array([0.42, 0.18]), k=1.0):
    """Invert the annular chain in a circle centred inside the inner circle. The inner circle becomes the big
    outer circle alpha, the outer circle becomes the small inner circle beta."""
    a, R, cs, q = annular_chain(n, m, phase=phase)
    O = np.zeros(2)
    alpha = invert_circle(O, a, c, k)
    beta = invert_circle(O, R, c, k)
    chain = [invert_circle(ci, q, c, k) for ci in cs]
    return alpha, beta, chain


# ---------------------------------------------------------------- Pappus chain
def pappus_chain(r, count, k=1.0):
    """Arbelos with A = (0, 0), B = (1, 0), C = (r, 0). Inversion at A in radius k sends the AB circle to the
    line x = k^2 and the AC circle to x = k^2 / r; the chain becomes circles of diameter D = k^2 (1/r - 1)
    stacked on the strip's midline, the CB circle (n = 0) centred on the x axis."""
    A = np.zeros(2)
    D = k * k * (1 / r - 1)
    xm = k * k * (1 + 1 / r) / 2
    return [invert_circle(np.array([xm, j * D]), D / 2, A, k) for j in range(count)]


# ---------------------------------------------------------------- drawing
class Canvas:
    def __init__(self, size, view, ss=3):
        self.ss = ss
        self.size = size
        self.im = Image.new("RGB", (size * ss, size * ss), BG)
        self.dr = ImageDraw.Draw(self.im)
        self.x0, self.y0, self.span = view

    def px(self, p):
        s = self.size * self.ss / self.span
        return ((p[0] - self.x0) * s, (self.y0 - p[1]) * s)

    def circle(self, o, rho, outline=None, fill=None, width=1):
        s = self.size * self.ss / self.span
        x, y = self.px(o)
        r = rho * s
        self.dr.ellipse([x - r, y - r, x + r, y + r], outline=outline, fill=fill, width=width * self.ss)

    def done(self):
        return self.im.resize((self.size, self.size), Image.LANCZOS)


def hue(t):
    t = t % 1.0
    k = np.array([0.0, 1 / 3, 2 / 3])
    v = 0.5 + 0.5 * np.cos(2 * math.pi * (t - k))
    return tuple(int(40 + 200 * x) for x in v)


def inverted_picture(size, c=np.array([0.0, 0.0]), k=1.0, span=3.2):
    """Pull a checkerboard of 0.25 squares back through the inversion: pixel q shows the square under
    invert(q). Tiles shrink toward c and the straight grid lines come out as circles through c."""
    xs = np.linspace(-span / 2, span / 2, size)
    X, Y = np.meshgrid(xs, -xs)
    P = invert_point(np.stack([X, Y], -1), c, k)
    i = np.floor(P[..., 0] / 0.25).astype(np.int64) + np.floor(P[..., 1] / 0.25).astype(np.int64)
    rad = np.hypot(X - c[0], Y - c[1])
    t = np.clip(np.log(rad / k + 1e-9) / 3 + 0.5, 0, 1)
    a = np.array((235, 120, 90), float)
    b = np.array((70, 140, 225), float)
    col = a[None, None] * (1 - t[..., None]) + b[None, None] * t[..., None]
    rgb = np.where((i % 2 == 0)[..., None], col, np.array((24, 26, 34), float)[None, None])
    return Image.fromarray(rgb.astype(np.uint8))


def chain_view(n=9, m=1):
    (A, ra), _, _ = general_chain(n, m)
    return (A[0] - 1.05 * ra, A[1] + 1.05 * ra, 2.1 * ra)


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Circle inversion: p -> c + k^2 (p - c)/|p - c|^2 keeps circles and tangency, so easy pictures invert into hard ones",
            fill=(200, 200, 210))

    a, R, cs, q = annular_chain(9)
    cv = Canvas(size, (-R * 1.05, R * 1.05, 2.1 * R))
    cv.circle((0, 0), R, outline=(200, 200, 210), width=2)
    cv.circle((0, 0), a, outline=(200, 200, 210), width=2)
    for i, ci in enumerate(cs):
        cv.circle(ci, q, outline=hue(i / 9), width=2)
    im.paste(cv.done(), (20, 40))
    dr.text((20, 284), "9 equal circles close up in the ring", fill=(180, 180, 190))

    cv = Canvas(size, chain_view())
    for j, ph in enumerate(np.linspace(0, 2 * math.pi / 9, 6, endpoint=False)):
        alpha, beta, chain = general_chain(9, phase=ph)
        for i, (o, r) in enumerate(chain):
            cv.circle(o, r, outline=hue(j / 6 + 0.05 * i / 9), width=1)
    cv.circle(*alpha, outline=(220, 220, 230), width=2)
    cv.circle(*beta, outline=(220, 220, 230), width=2)
    im.paste(cv.done(), (265, 40))
    dr.text((265, 284), "inverted: 6 starts, every chain closes", fill=(180, 180, 190))

    cv = Canvas(size, (-0.02, 0.8, 1.04))
    r = 0.62
    cv.circle((0.5, 0), 0.5, outline=(220, 220, 230), width=2)
    cv.circle((r / 2, 0), r / 2, outline=(220, 220, 230), width=2)
    for j, (o, rr) in enumerate(pappus_chain(r, 14)):
        cv.circle(o, rr, outline=hue(0.55 + j / 14), fill=None, width=2)
    img = cv.done()
    ImageDraw.Draw(img).rectangle([0, int(size * 0.8 / 1.04) + 1, size, size], fill=BG)
    im.paste(img, (510, 40))
    dr.text((510, 284), "Pappus chain in the arbelos, AC/AB 0.62", fill=(180, 180, 190))

    im.paste(inverted_picture(size, c=np.array([0.11, 0.07]), k=0.9), (755, 40))
    dr.text((755, 284), "checkerboard seen through an inversion", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    c, k = np.array([0.3, -0.2]), 1.7
    P = rng.uniform(-5, 5, (2000, 2))
    back = invert_point(invert_point(P, c, k), c, k)
    d = np.linalg.norm(P - c, axis=1) * np.linalg.norm(invert_point(P, c, k) - c, axis=1)
    check("inverting twice gives the point back, and |cp| |cp'| = k^2", np.abs(back - P).max() < 1e-12 and np.abs(d - k * k).max() < 1e-12,
          f"round trip {np.abs(back - P).max():.1e}, |cp||cp'| - k^2 {np.abs(d - k * k).max():.1e}")

    worst = 0.0
    for _ in range(50):
        o = rng.uniform(-3, 3, 2)
        rho = rng.uniform(0.1, 2.0)
        if abs(np.linalg.norm(o - c) - rho) < 0.05:
            continue
        no, nr = invert_circle(o, rho, c, k)
        img = invert_point(circle_points(o, rho), c, k)
        worst = max(worst, float(np.abs(np.linalg.norm(img - no, axis=1) - nr).max() / nr))
    check("a circle missing the centre goes to a circle; centre c + s (o - c), radius |s| rho, s = k^2/(|o - c|^2 - rho^2)",
          worst < 1e-10, f"720 image points per circle, worst relative distance error {worst:.1e} over 50 circles (our derivation)")

    o = c + np.array([0.9, 0.4])
    rho = float(np.linalg.norm(o - c))
    t = np.linspace(0.1, 2 * math.pi - 0.1, 500)
    pts = np.stack([o[0] + rho * np.cos(t), o[1] + rho * np.sin(t)], -1)
    pts = pts[np.linalg.norm(pts - c, axis=1) > 1e-3]
    img = invert_point(pts, c, k)
    u = (o - c) / rho
    off = (img - c) @ u
    check("a circle through the centre goes to a straight line, parallel to its tangent at the centre",
          float(off.std()) < 1e-9 and abs(off.mean() - k * k / (2 * rho)) < 1e-9,
          f"distance along the circle's axis {off.mean():.6f} for every image point (spread {off.std():.1e}) vs k^2/(2 rho) = {k * k / (2 * rho):.6f}")

    oo = c + np.array([2.0, 1.1])
    rr = math.sqrt(float(((oo - c) ** 2).sum()) - k * k)
    img = invert_point(circle_points(oo, rr), c, k)
    check("a circle crossing the inversion circle at right angles maps onto itself",
          float(np.abs(np.linalg.norm(img - oo, axis=1) - rr).max()) < 1e-12, f"radius {rr:.4f}, image points stay on it")

    p0 = np.array([1.1, 0.7])
    ang = []
    for _ in range(30):
        t1, t2 = rng.uniform(0, math.pi, 2)
        h = 1e-6
        e1, e2 = np.array([math.cos(t1), math.sin(t1)]), np.array([math.cos(t2), math.sin(t2)])
        f0 = invert_point(p0, c, k)
        g1 = (invert_point(p0 + h * e1, c, k) - f0) / h
        g2 = (invert_point(p0 + h * e2, c, k) - f0) / h
        before = math.atan2(e1[0] * e2[1] - e1[1] * e2[0], e1 @ e2)
        after = math.atan2(g1[0] * g2[1] - g1[1] * g2[0], g1 @ g2)
        ang.append(abs(before + after))
    z = rng.normal(size=4) + 1j * rng.normal(size=4)
    w = np.array([complex(*invert_point([q.real, q.imag], np.zeros(2), 1.0)) for q in z])
    cr = lambda a_: (a_[0] - a_[2]) * (a_[1] - a_[3]) / ((a_[0] - a_[3]) * (a_[1] - a_[2]))
    check("angles keep their size and flip their sign; the cross ratio goes to its complex conjugate (z -> 1/conj z)",
          max(ang) < 1e-5 and abs(cr(w) - np.conj(cr(z))) < 1e-12,
          f"worst angle sum {max(ang):.1e} rad over 30 pairs, cross ratio {cr(z):.4f} -> {cr(w):.4f}")

    p = rng.uniform(-3, 3, (500, 2))
    r1, r2 = 0.8, 1.9
    twice = invert_point(invert_point(p, c, r1), c, r2)
    check("two inversions in concentric circles make a dilation by (r2/r1)^2",
          np.abs(twice - (c + (r2 / r1) ** 2 * (p - c))).max() < 1e-12, f"factor {(r2 / r1) ** 2:.4f}")

    gaps = []
    for n, m in [(5, 1), (9, 1), (12, 1), (7, 2), (11, 3)]:
        a, R, cs, q = annular_chain(n, m)
        nb = np.linalg.norm(cs - np.roll(cs, -1, 0), axis=1)
        gaps.append(float(np.abs(nb - 2 * q).max()))
        gaps.append(abs(R / a - ring_ratio(n, m)))
        gaps.append(float(np.abs(np.linalg.norm(cs, axis=1) - (a + q)).max()))
    check("ring closure: n equal circles close in m turns when R/a = (1 + sin(pi m/n)) / (1 - sin(pi m/n))", max(gaps) < 1e-12,
          f"(n, m) = (5,1) (9,1) (12,1) (7,2) (11,3): worst neighbour gap {max(gaps):.1e} (our derivation; ratio 9/1 = {ring_ratio(9):.4f})")

    worst = 0.0
    ell = []
    tan_fit = []
    for ph in np.linspace(0, 1, 20):
        alpha, beta, chain = general_chain(9, phase=ph)
        (A, ra), (B, rb) = alpha, beta
        for i in range(9):
            (o1, q1), (o2, q2) = chain[i], chain[(i + 1) % 9]
            worst = max(worst, abs(np.linalg.norm(o1 - o2) - (q1 + q2)))
            worst = max(worst, abs(np.linalg.norm(o1 - A) - (ra - q1)), abs(np.linalg.norm(o1 - B) - (rb + q1)))
            ell.append(np.linalg.norm(o1 - A) + np.linalg.norm(o1 - B))
            tan_fit.append(o1 + (o2 - o1) * q1 / (q1 + q2))
    check("Steiner's porism: after inversion the chain closes from every one of 20 starting angles",
          worst < 1e-10, f"worst tangency error {worst:.1e} (neighbours, outer circle inside, inner circle outside)")
    check("the chain circles' centres lie on an ellipse with foci at the two given centres, distance sum r_alpha + r_beta",
          np.ptp(ell) < 1e-10 and abs(ell[0] - (ra + rb)) < 1e-10, f"sum {ell[0]:.10f} vs r_alpha + r_beta {ra + rb:.10f}, spread {np.ptp(ell):.1e}")

    T = np.array(tan_fit)
    Am = np.column_stack([2 * T, np.ones(len(T))])
    sol, *_ = np.linalg.lstsq(Am, (T ** 2).sum(1), rcond=None)
    cen, rad = sol[:2], math.sqrt(sol[2] + (sol[:2] ** 2).sum())
    check("all touching points between neighbouring chain circles lie on one circle",
          float(np.abs(np.linalg.norm(T - cen, axis=1) - rad).max()) < 1e-9,
          f"{len(T)} touching points over 20 chains, worst distance from the fitted circle {float(np.abs(np.linalg.norm(T - cen, axis=1) - rad).max()):.1e}")

    hn = []
    tang = 0.0
    for r in (0.3, 0.5, 0.62, 0.8):
        ch = pappus_chain(r, 12)
        big, small = (np.array([0.5, 0.0]), 0.5), (np.array([r / 2, 0.0]), r / 2)
        cb = (np.array([(1 + r) / 2, 0.0]), (1 - r) / 2)
        tang = max(tang, abs(np.linalg.norm(ch[0][0] - cb[0]) - abs(ch[0][1] - cb[1])))
        for j, (o, rr) in enumerate(ch):
            hn.append(abs(o[1] - j * 2 * rr) / rr)
            tang = max(tang, abs(np.linalg.norm(o - big[0]) - (big[1] - rr)), abs(np.linalg.norm(o - small[0]) - (small[1] + rr)))
            if j:
                tang = max(tang, abs(np.linalg.norm(o - ch[j - 1][0]) - (rr + ch[j - 1][1])))
    check("Pappus chain: every circle touches the AB circle inside, the AC circle outside and its neighbour",
          tang < 1e-12, f"worst tangency error {tang:.1e} for AC/AB = 0.3, 0.5, 0.62, 0.8, 12 circles each")
    check("the n-th circle's centre is n diameters above AB (Pappus)", max(hn) < 1e-9, f"worst |h_n - n d_n| / r_n {max(hn):.1e}")

    A_ = np.asarray(render(f"{tmp}/ci_a.png"), float)
    B_ = np.asarray(render(f"{tmp}/ci_b.png"), float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="circle_inversion.png")
    ap.add_argument("--single", help="write one large inverted Steiner chain here")
    ap.add_argument("--n", type=int, default=9)
    ap.add_argument("--turns", type=int, default=1)
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        if math.gcd(a.n, a.turns) != 1 or 2 * a.turns >= a.n:
            sys.exit("--n and --turns need gcd 1 and 2 * turns < n")
        cv = Canvas(a.size, chain_view(a.n, a.turns))
        for j, ph in enumerate(np.linspace(0, 2 * math.pi / a.n, 12, endpoint=False)):
            alpha, beta, chain = general_chain(a.n, a.turns, phase=ph)
            for i, (o, r) in enumerate(chain):
                cv.circle(o, r, outline=hue(j / 12), width=1)
        cv.circle(*alpha, outline=(220, 220, 230), width=2)
        cv.circle(*beta, outline=(220, 220, 230), width=2)
        cv.done().save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
