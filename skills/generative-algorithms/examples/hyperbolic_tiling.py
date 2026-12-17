#!/usr/bin/env python3
"""Regular hyperbolic tilings {p,q} in the Poincare disc (Escher's Circle Limit look), per pixel, numpy.

A {p,q} tiling (q regular p-gons at every vertex) is hyperbolic when (p-2)(q-2) > 4. Split each p-gon into
2p right triangles with angles pi/p (polygon centre), pi/q (vertex) and pi/2 (edge midpoint). The whole
tiling is that one triangle reflected over and over in its three sides. With the centre at the origin the
sides are: the real axis, the ray at angle pi/p, and a circle orthogonal to the unit circle (a geodesic)
through the edge midpoint M on the real axis.
  cosh(OM) = cos(pi/q) / sin(pi/p)     -> Euclidean t = tanh(OM / 2)
  circle centre c = (1 + t^2) / (2 t),  radius R = c - t     (so c^2 = 1 + R^2: orthogonal to the rim)
Per pixel: keep reflecting the point into that triangle (mirror y, mirror the pi/p ray, invert in the
circle) and count the moves; the parity gives the two-colour triangle pattern, the inversions count how
many polygon edges were crossed, and the final distance to the circle draws the polygon edges.

  python3 hyperbolic_tiling.py --out hyperbolic_tiling.png    # {7,3}, {5,4}, {4,5}, {3,8} + a panned {7,3}
  python3 hyperbolic_tiling.py --selftest                     # 10 checks
  python3 hyperbolic_tiling.py --p 6 --q 4 --size 1000 --out tiling.png
"""
import argparse
import math
import sys
import numpy as np
from PIL import Image, ImageDraw


def triangle(p, q):
    if (p - 2) * (q - 2) <= 4:
        raise ValueError(f"{{{p},{q}}} is not hyperbolic: (p-2)(q-2) = {(p - 2) * (q - 2)} <= 4")
    om = math.acosh(math.cos(math.pi / q) / math.sin(math.pi / p))
    t = math.tanh(om / 2)
    c = (1 + t * t) / (2 * t)
    return t, c, c - t


def hdist(z, w):
    """Hyperbolic distance in the Poincare disc (curvature -1)."""
    return np.arccosh(1 + 2 * np.abs(z - w) ** 2 / ((1 - np.abs(z) ** 2) * (1 - np.abs(w) ** 2)))


def mobius(z, a):
    """Disc isometry moving 0 to a."""
    return (z + a) / (1 + np.conj(a) * z)


def fold(z, p, q, max_iter=400):
    """Reflect every point into the fundamental triangle. Returns (z_folded, reflections, inversions, done)."""
    t, c, R = triangle(p, q)
    z = np.array(z, complex)
    refl = np.zeros(z.shape, int)
    inv = np.zeros(z.shape, int)
    rot = np.exp(2j * math.pi / p)
    ang = math.pi / p
    for _ in range(max_iter):
        moved = np.zeros(z.shape, bool)
        m = z.imag < 0                                       # mirror 1: the real axis
        z[m] = np.conj(z[m])
        refl += m
        moved |= m
        m = np.angle(z) > ang                                # mirror 2: the ray at angle pi/p
        z[m] = rot * np.conj(z[m])
        refl += m
        moved |= m
        d = z - c                                            # mirror 3: the geodesic circle (inversion)
        m = np.abs(d) < R
        z[m] = c + R * R / np.conj(d[m])
        refl += m
        inv += m
        moved |= m
        if not moved.any():
            return z, refl, inv, True
    return z, refl, inv, False


def vertex(p, q):
    """Where the pi/p ray meets the circle: a vertex of the central polygon."""
    _, c, R = triangle(p, q)
    e = complex(math.cos(math.pi / p), math.sin(math.pi / p))
    # |s e - c| = R  ->  s^2 - 2 s c cos(pi/p) + c^2 - R^2 = 0, take the smaller root
    b = c * math.cos(math.pi / p)
    s = b - math.sqrt(b * b - (c * c - R * R))
    return s * e


def central_polygon(p, q):
    V = vertex(p, q)
    return [V * np.exp(2j * math.pi * k / p) for k in range(p)]


def reflect_in_geodesic(z, a, b):
    """Reflect z (array) in the geodesic through disc points a, b (circle through a, b, 1/conj(a))."""
    a2 = 1 / np.conj(a)
    # circumcentre of a, b, a2
    ax, ay, bx, by, cx, cy = a.real, a.imag, b.real, b.imag, a2.real, a2.imag
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-14:                                       # geodesic through the origin: a straight line
        u = (b - a) / abs(b - a)
        return a + u * np.conj((z - a) / u)
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    o = complex(ux, uy)
    r2 = abs(a - o) ** 2
    return o + r2 / np.conj(z - o)


def tile_layers(p, q, layers=5):
    """Breadth-first: reflect tiles across their edges; count new tiles per layer (deduplicated by centre)."""
    first = (0j, np.array(central_polygon(p, q)))
    seen = [0j]
    frontier = [first]
    counts = [1]
    for _ in range(layers):
        nxt = []
        for c0, vs in frontier:
            for k in range(p):
                a, b = vs[k], vs[(k + 1) % p]
                nc = complex(reflect_in_geodesic(np.array([c0]), a, b)[0])
                arr = np.array(seen)
                if (hdist(arr, nc) < 1e-3).any():
                    continue
                seen.append(nc)
                nxt.append((nc, reflect_in_geodesic(vs, a, b)))
        counts.append(len(nxt))
        frontier = nxt
    return counts


def disc_grid(n, pan=0j, zoom=1.0):
    g = (np.arange(n) + 0.5) / n * 2 - 1
    z = (g[None, :] + 1j * g[::-1, None]) / zoom
    inside = np.abs(z) < 0.999
    w = np.where(inside, z, 0)
    if pan:
        w = mobius(w, pan)
    return w, inside


PALETTES = {
    "ink": [(28, 36, 60), (225, 214, 190), (90, 130, 170), (200, 120, 80), (60, 90, 120), (240, 200, 120)],
}


def render_tiling(p, q, n=420, pan=0j, palette="ink"):
    z, inside = disc_grid(n, pan)
    zf, refl, inv, _ = fold(z, p, q)
    t, c, R = triangle(p, q)
    pal = np.array(PALETTES[palette], float)
    base = pal[2 + inv % 4]                                  # polygon colour by edges crossed
    shade = np.where(refl % 2 == 0, 1.0, 0.82)               # the 2p triangles inside each polygon
    rgb = base * shade[..., None]
    # polygon edges: hyperbolic distance from the folded point to the circle, scaled to pixels
    conf = (1 - np.abs(z) ** 2) / 2                          # Euclidean size of one hyperbolic unit / 2
    de = (np.abs(zf - c) - R) / (1 - np.abs(zf) ** 2) * 2    # approx hyperbolic distance to the edge
    width_px = de * conf * n / 2
    line = np.clip(1.6 - width_px, 0, 1)
    rgb = rgb * (1 - line[..., None]) + pal[1] * line[..., None]
    rgb[~inside] = pal[0]
    return Image.fromarray(rgb.astype(np.uint8))


def render(out, seed=None):
    S, gap = 320, 10
    sets = [(7, 3, 0j), (5, 4, 0j), (4, 5, 0j), (3, 8, 0j), (7, 3, 0.55 + 0.25j)]
    W = len(sets) * S + (len(sets) + 1) * gap
    canvas = Image.new("RGB", (W, S + 44), (16, 18, 28))
    dr = ImageDraw.Draw(canvas)
    for i, (p, q, pan) in enumerate(sets):
        x0 = gap + i * (S + gap)
        canvas.paste(render_tiling(p, q, S, pan), (x0, gap))
        dr.text((x0, S + gap + 8), f"{{{p},{q}}}" + (" panned by a disc isometry" if pan else ""), fill=(190, 190, 205))
    canvas.save(out)

# ---------------------------------------------------------------- self-test


def selftest():
    res = []

    def check(name, ok, detail):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    # 1. only hyperbolic symbols are accepted
    bad = []
    for p, q in ((4, 4), (6, 3), (3, 6), (5, 3)):
        try:
            triangle(p, q)
        except ValueError:
            bad.append((p, q))
    ok = [(p, q) for p, q in ((7, 3), (4, 5), (3, 7), (5, 4)) if triangle(p, q)]
    check("hyperbolic only", len(bad) == 4 and len(ok) == 4, f"rejected {bad} (Euclidean or spherical), accepted {ok}")

    # 2. the mirror circle is a geodesic (orthogonal to the rim) and meets the real axis at a right angle
    errs = []
    for p, q in ((7, 3), (5, 4), (3, 8)):
        t, c, R = triangle(p, q)
        errs.append(abs(c * c - 1 - R * R))
    check("geodesic mirror", max(errs) < 1e-12, f"|c^2 - 1 - R^2| max {max(errs):.1e} for {{7,3}} {{5,4}} {{3,8}}")

    # 3. the triangle's angle at the vertex is pi/q
    angs = []
    for p, q in ((7, 3), (5, 4), (4, 6)):
        _, c, R = triangle(p, q)
        V = vertex(p, q)
        ray = complex(math.cos(math.pi / p), math.sin(math.pi / p))
        tang = 1j * (V - c)                                  # circle tangent at V
        a = abs(math.atan2((tang / ray).imag, (tang / ray).real))
        a = min(a, math.pi - a)
        angs.append(abs(a - math.pi / q))
    check("vertex angle", max(angs) < 1e-12, f"|angle - pi/q| max {max(angs):.1e} for {{7,3}} {{5,4}} {{4,6}}")

    # 4. vertex distance matches hyperbolic trigonometry: cosh(OV) = cot(pi/p) cot(pi/q)
    e = []
    for p, q in ((7, 3), (5, 4), (4, 6)):
        V = vertex(p, q)
        e.append(abs(math.cosh(hdist(0j, V)) - 1 / (math.tan(math.pi / p) * math.tan(math.pi / q))))
    check("vertex distance", max(e) < 1e-10, f"cosh(OV) vs cot(pi/p)cot(pi/q): error max {max(e):.1e}")

    # 5. the inversion is a hyperbolic isometry
    rng = np.random.default_rng(0)
    _, c, R = triangle(7, 3)
    z = rng.uniform(0, 0.9, 400) * np.exp(1j * rng.uniform(0, 2 * np.pi, 400))
    w = rng.uniform(0, 0.9, 400) * np.exp(1j * rng.uniform(0, 2 * np.pi, 400))
    iz, iw = c + R * R / np.conj(z - c), c + R * R / np.conj(w - c)
    err = np.abs(hdist(iz, iw) - hdist(z, w)).max()
    inside = np.abs(iz).max() < 1
    check("inversion is an isometry", err < 1e-9 and inside, f"distance change max {err:.1e} over 400 pairs; images stay in the disc")

    # 6. every pixel folds into the triangle
    zz, ins = disc_grid(300)
    zf, refl, inv, done = fold(zz, 7, 3)
    zfi = zf[ins]
    in_tri = (zfi.imag >= -1e-12) & (np.angle(zfi) <= math.pi / 7 + 1e-12) & (np.abs(zfi - c) >= R - 1e-12)
    check("fold terminates", done and in_tri.all(),
          f"{ins.sum()} pixels of {{7,3}} folded in at most {refl[ins].max()} reflections; all end in the triangle")

    # 7. Gauss-Bonnet: area of the fundamental triangle = pi - pi/p - pi/q - pi/2
    n = 1200
    zz, ins = disc_grid(n, zoom=1.0)
    for p, q in ((7, 3),):
        _, c2, R2 = triangle(p, q)
        tri = ins & (zz.imag >= 0) & (np.angle(zz) <= math.pi / p) & (np.abs(zz - c2) >= R2)
        dA = (2 / n) ** 2
        area = (4 / (1 - np.abs(zz[tri]) ** 2) ** 2).sum() * dA
    want = math.pi - math.pi / 7 - math.pi / 3 - math.pi / 2
    check("triangle area", abs(area / want - 1) < 0.01,
          f"{{7,3}} triangle measured {area:.5f}, Gauss-Bonnet {want:.5f} (heptagon area {14 * want:.4f})")

    # 8. the colouring has q-fold symmetry about a vertex and p-fold about the centre
    zz, ins = disc_grid(200)
    pts = zz[ins & (np.abs(zz) < 0.85)]
    V = vertex(7, 3)
    par = lambda z: fold(z, 7, 3)[1] % 2
    base = par(pts)
    rot_c = par(pts * np.exp(2j * math.pi / 7))
    local = mobius(pts, -V)                                  # move V to 0, rotate, move back
    rot_v = par(mobius(local * np.exp(2j * math.pi / 3), V))
    agree_c, agree_v = (base == rot_c).mean(), (base == rot_v).mean()
    check("rotational symmetry", agree_c > 0.995 and agree_v > 0.99,
          f"triangle colours agree after a 2pi/7 turn about the centre: {agree_c:.4f}; after 2pi/3 about a vertex: {agree_v:.4f}")

    # 9. polygons grow exponentially: breadth-first layers of tiles across edges
    lay = tile_layers(7, 3, 5)
    ratio = [lay[i + 1] / lay[i] for i in range(1, len(lay) - 1)]
    check("exponential growth", lay[1] == 7 and all(r > 2.3 for r in ratio[1:]) and abs(ratio[-1] - ratio[-2]) < 0.05,
          f"{{7,3}} tiles per layer {lay}, growth ratios " + " ".join(f"{r:.3f}" for r in ratio)
          + f" (golden ratio squared {((1 + 5 ** 0.5) / 2) ** 2:.3f})")

    # 10. panning by an isometry keeps the pattern (only moves it) and renders repeat
    a = render_tiling(7, 3, 160, 0.3 + 0.1j)
    b = render_tiling(7, 3, 160, 0.3 + 0.1j)
    sd = np.asarray(a.convert("L"), float).std()
    check("render", np.array_equal(np.asarray(a), np.asarray(b)) and sd > 10,
          f"panned {{7,3}} renders identically twice, grey stddev {sd:.1f}")

    print(f"{sum(res)}/{len(res)} checks passed")
    return all(res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="hyperbolic_tiling.png")
    ap.add_argument("--seed", type=int, default=None, help="unused; the render is fixed")
    ap.add_argument("--p", type=int)
    ap.add_argument("--q", type=int)
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.p and a.q:
        if (a.p - 2) * (a.q - 2) <= 4:
            sys.exit(f"{{{a.p},{a.q}}} is not hyperbolic: need (p-2)(q-2) > 4, e.g. {{7,3}} {{5,4}} {{4,5}} {{3,8}}")
        render_tiling(a.p, a.q, a.size).save(a.out)
    else:
        render(a.out)
    print("wrote", a.out)
