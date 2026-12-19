#!/usr/bin/env python3
"""Rosette groups and kaleidoscopes: mandala symmetry around a point.

A pattern that keeps a centre fixed has one of two kinds of symmetry (Wikipedia, "Point groups in two
dimensions", which calls them rosette groups): C_n, the n rotations (orbifold n.), or D_n, those
rotations plus n mirror lines at angles k pi / n (orbifold *n.). D_1 (one mirror) and C_2 (a half-turn)
both have two elements but are different patterns. Only n = 1, 2, 3, 4 and 6 also fit a lattice.

A two-mirror kaleidoscope with the mirrors at 180/n degrees shows 2n copies of the wedge between them:
its picture has D_n symmetry. Brewster's treatise used 45, 36 and 30 degrees (8, 10 and 12 images) and
his patent called 18, 20 and 22.5 degrees the most pleasing (Wikipedia, "Kaleidoscope"). With three
mirrors the triangle's reflections fill the plane: 60-60-60, 90-45-45 and 90-60-30.

  python3 rosettes.py --out rosettes.png
  python3 rosettes.py --group D --n 8 --single mandala.png
  python3 rosettes.py --selftest              # 11 checks

Written from those two Wikipedia pages; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- groups
def rot(t):
    return np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])


def mirror(t):
    """Reflection in the line through the origin at angle t."""
    return np.array([[math.cos(2 * t), math.sin(2 * t)], [math.sin(2 * t), -math.cos(2 * t)]])


def group(kind, n):
    els = [rot(2 * math.pi * k / n) for k in range(n)]
    if kind == "D":
        els += [mirror(math.pi * k / n) for k in range(n)]
    return els


def closure(gens, limit=200):
    els = [np.eye(2)]
    frontier = list(els)
    while frontier and len(els) < limit:
        new = []
        for a in frontier:
            for g in gens:
                c = g @ a
                if not any(np.allclose(c, e, atol=1e-9) for e in els):
                    els.append(c)
                    new.append(c)
        frontier = new
    return els


# ---------------------------------------------------------------- symmetric patterns
def random_field(seed, kmax=9, bumps=4):
    rng = np.random.default_rng(seed)
    K = np.arange(1, kmax + 1)
    coef = (rng.normal(size=(kmax, bumps)) + 1j * rng.normal(size=(kmax, bumps))) / K[:, None] ** 0.7
    centres = rng.uniform(0.15, 0.95, bumps)
    widths = rng.uniform(0.08, 0.22, bumps)
    return K, coef, centres, widths


def field(x, y, w):
    K, coef, c, s = w
    r = np.hypot(x, y)
    ph = np.arctan2(y, x)
    radial = np.exp(-((r[..., None] - c) / s) ** 2)                     # (..., bumps)
    ang = np.exp(1j * ph[..., None] * K)                                # (..., kmax)
    return np.real(np.einsum("...k,kb,...b->...", ang, coef, radial))


def symmetric(kind, n, x, y, w):
    out = np.zeros(np.broadcast(x, y).shape)
    G = group(kind, n)
    for g in G:
        out = out + field(g[0, 0] * x + g[0, 1] * y, g[1, 0] * x + g[1, 1] * y, w)
    return out / len(G)


# ---------------------------------------------------------------- kaleidoscopes
def fold_two_mirrors(phi, n):
    """Map any angle into the wedge [0, pi/n] between two mirrors at 0 and pi/n."""
    w = math.pi / n
    p = np.mod(phi, 2 * w)
    return np.where(p > w, 2 * w - p, p)


def mirror_orbit(theta, limit=400):
    """Distinct images of a generic point under two mirrors theta apart (stops at `limit`)."""
    G = closure([mirror(0.0), mirror(theta)], limit)
    p = np.array([math.cos(0.3 * theta), math.sin(0.3 * theta)])
    pts = []
    for g in G:
        q = g @ p
        if not any(np.allclose(q, r, atol=1e-7) for r in pts):
            pts.append(q)
    return len(pts), len(G)


def triangle(angles_deg):
    """Triangle with the given angles (A at the origin, B on the x axis)."""
    A, B, C = [math.radians(a) for a in angles_deg]
    c = 1.0
    b = c * math.sin(B) / math.sin(C)
    return np.array([[0.0, 0.0], [c, 0.0], [b * math.cos(A), b * math.sin(A)]])


def reflect_across(p, a, b):
    d = (b - a) / np.linalg.norm(b - a)
    v = p - a
    return a + 2 * (v @ d) * d - v


def fold_triangle(p, T, rng=None, max_steps=500):
    """Reflect p across any edge it lies outside of until it is inside T. With rng, pick among the
    violated edges at random (tests whether the result depends on the order)."""
    p = np.array(p, float)
    for step in range(max_steps):
        bad = []
        for i in range(3):
            a, b, c = T[i], T[(i + 1) % 3], T[(i + 2) % 3]
            n = np.array([-(b - a)[1], (b - a)[0]])
            if (p - a) @ n * ((c - a) @ n) < -1e-12:
                bad.append((a, b))
        if not bad:
            return p, step
        a, b = bad[int(rng.integers(len(bad)))] if rng is not None else bad[0]
        p = reflect_across(p, a, b)
    return p, max_steps


# ---------------------------------------------------------------- render
def colourise(F):
    F = (F - F.mean()) / (F.std() + 1e-12)
    t = 0.5 + 0.5 * np.tanh(0.9 * F)
    bands = 0.5 + 0.5 * np.cos(6 * F)
    a = np.array([0.10, 0.12, 0.22]); b = np.array([0.95, 0.70, 0.35]); c = np.array([0.35, 0.75, 0.85])
    col = a + (b - a) * t[..., None] + (c - b) * (t * (1 - t))[..., None] * 2
    col = col * (0.75 + 0.25 * bands[..., None])
    return (np.clip(col, 0, 1) * 255).astype(np.uint8)


def rosette_image(kind, n, size, seed=0):
    xs = (np.arange(size) + 0.5) / size * 2 - 1
    X, Y = np.meshgrid(xs, -xs)
    F = symmetric(kind, n, X, Y, random_field(seed))
    img = colourise(F)
    img[np.hypot(X, Y) > 1] = BG
    return Image.fromarray(img)


def source_texture(x, y, seed=3):
    w = random_field(seed, kmax=5, bumps=3)
    return field(x * 1.3 + 0.4, y * 1.3 + 0.2, w) + 0.6 * np.sin(9 * x + 4 * y)


def kaleidoscope_image(n, size, seed=3):
    xs = (np.arange(size) + 0.5) / size * 2 - 1
    X, Y = np.meshgrid(xs, -xs)
    r, ph = np.hypot(X, Y), np.arctan2(Y, X)
    f = fold_two_mirrors(ph, n)
    img = colourise(source_texture(r * np.cos(f), r * np.sin(f), seed))
    img[r > 1] = BG
    return Image.fromarray(img)


def triangle_image(angles, size, seed=5):
    T = triangle(angles) * 0.25
    xs = (np.arange(size) + 0.5) / size - 0.5
    pts = np.stack(np.meshgrid(xs, -xs), -1).reshape(-1, 2)
    folded = np.array([fold_triangle(p, T)[0] for p in pts])
    F = source_texture(folded[:, 0] * 4, folded[:, 1] * 4, seed).reshape(size, size)
    return Image.fromarray(colourise(F))


def render(out, seed=0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Rosette groups and kaleidoscopes: C_n, D_n, two and three mirrors", fill=(200, 200, 210))
    im.paste(rosette_image("C", 5, 230, seed + 1), (20, 40))
    dr.text((20, 284), "C5: five rotations, no mirrors", fill=(180, 180, 190))
    im.paste(rosette_image("D", 6, 230, seed + 2), (265, 40))
    dr.text((265, 284), "D6: six rotations, six mirrors", fill=(180, 180, 190))
    im.paste(kaleidoscope_image(8, 230), (510, 40))
    dr.text((510, 284), "two mirrors at 22.5 deg: 16 images", fill=(180, 180, 190))
    im.paste(triangle_image((90, 60, 30), 230), (755, 40))
    dr.text((755, 284), "three mirrors 90-60-30: plane filled", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    sizes = {(k, n): len(closure(group(k, n)[1:2] + group(k, n)[n:n + 1] if k == "D" else group(k, n)[1:2]))
             for k in "CD" for n in range(1, 9)}
    ok = all(sizes[("C", n)] == n and sizes[("D", n)] == 2 * n for n in range(1, 9))
    check("C_n closes with n elements and D_n (one rotation + one mirror) with 2n (page: orders n and 2n)", ok,
          ", ".join(f"C{n} {sizes[('C', n)]}/D{n} {sizes[('D', n)]}" for n in (1, 2, 3, 6, 8)))

    mir = [g for g in group("D", 6) if np.linalg.det(g) < 0]
    angles = sorted(round(math.degrees(math.atan2(*(np.linalg.eigh(g)[1][:, 1][::-1]))) % 180, 6) for g in mir)
    check("D_n has n mirror lines at angles k pi / n (page)", len(mir) == 6 and np.allclose(angles, [0, 30, 60, 90, 120, 150]),
          f"D6 mirrors at {angles} degrees")

    rng = np.random.default_rng(0)
    x, y = rng.uniform(-1, 1, 800), rng.uniform(-1, 1, 800)
    w = random_field(7)
    worst = 0.0
    for kind in "CD":
        for n in (1, 2, 3, 5, 6, 8):
            a = symmetric(kind, n, x, y, w)
            for g in group(kind, n):
                b = symmetric(kind, n, g[0, 0] * x + g[0, 1] * y, g[1, 0] * x + g[1, 1] * y, w)
                worst = max(worst, float(np.abs(a - b).max()))
    check("each rosette pattern is unchanged by every element of its group", worst < 1e-10, f"largest change {worst:.1e} over 12 groups")

    extra = 0
    for kind in "CD":
        for n in (2, 3, 4, 5, 6):
            a = symmetric(kind, n, x, y, w)
            tests = [rot(2 * math.pi / (2 * n))] + ([mirror(0.123)] if kind == "C" else []) + [mirror(math.pi / (2 * n))] * (kind == "D")
            for g in tests:
                b = symmetric(kind, n, g[0, 0] * x + g[0, 1] * y, g[1, 0] * x + g[1, 1] * y, w)
                extra += float(np.abs(a - b).max()) < 1e-6
    check("no extra symmetry: C_n patterns have no mirror, neither kind has 2n-fold rotation", extra == 0,
          f"{extra} unexpected symmetries in 20 tests")

    d1 = symmetric("D", 1, x, y, w)
    c2 = symmetric("C", 2, x, y, w)
    d1_mirror = float(np.abs(d1 - symmetric("D", 1, x, -y, w)).max())
    c2_mirror = float(np.abs(c2 - symmetric("C", 2, x, -y, w)).max())
    d1_turn = float(np.abs(d1 - symmetric("D", 1, -x, -y, w)).max())
    c2_turn = float(np.abs(c2 - symmetric("C", 2, -x, -y, w)).max())
    check("D_1 and C_2 both have 2 elements but differ: one mirror vs a half-turn (page)",
          d1_mirror < 1e-10 and c2_turn < 1e-10 and d1_turn > 0.01 and c2_mirror > 0.01,
          f"D1 mirror {d1_mirror:.0e} turn {d1_turn:.2f}; C2 turn {c2_turn:.0e} mirror {c2_mirror:.2f}")

    ph = rng.uniform(-math.pi, math.pi, 2000)
    inv = 0.0
    for n in (3, 6, 8):
        f = fold_two_mirrors(ph, n)
        for g in group("D", n):
            v = np.stack([np.cos(ph), np.sin(ph)])
            gv = g @ v
            inv = max(inv, float(np.abs(fold_two_mirrors(np.arctan2(gv[1], gv[0]), n) - f).max()))
    in_wedge = all(((fold_two_mirrors(ph, n) >= 0) & (fold_two_mirrors(ph, n) <= math.pi / n + 1e-12)).all() for n in (3, 6, 8))
    check("kaleidoscope folding maps every angle into the mirrors' wedge and gives D_n symmetry", inv < 1e-9 and in_wedge,
          f"fold(g . p) = fold(p) for all of D3, D6, D8, error {inv:.1e}")

    brewster = {deg: mirror_orbit(math.radians(deg))[0] for deg in (45, 36, 30, 22.5, 20, 18)}
    check("two mirrors at 180/n degrees show 2n images: Brewster's 45, 36, 30 -> 8, 10, 12 and 22.5, 20, 18 -> 16, 18, 20",
          brewster == {45: 8, 36: 10, 30: 12, 22.5: 16, 20: 18, 18: 20},
          ", ".join(f"{k} deg -> {v}" for k, v in brewster.items()) + " (image counts our derivation; angles from the page)")

    n_odd, _ = mirror_orbit(math.radians(50))
    check("a mirror angle that does not divide 180 (50 deg) gives more images than 360/50, overlapping the wedge",
          n_odd > 360 / 50 + 1, f"50 deg: {n_odd} distinct images (36 = 2 x 18, since 50/180 = 5/18), not 7.2 (our measurement)")

    rng = np.random.default_rng(1)
    results = {}
    for angs in [(60, 60, 60), (90, 45, 45), (90, 60, 30), (70, 60, 50)]:
        T = triangle(angs)
        diff = 0.0
        steps = 0
        for _ in range(150):
            p = rng.uniform(-6, 6, 2)
            a, s1 = fold_triangle(p, T, rng)
            b, s2 = fold_triangle(p, T, rng)
            diff = max(diff, float(np.abs(a - b).max()))
            steps = max(steps, s1, s2)
        results[angs] = (diff, steps)
    good = all(results[a][0] < 1e-9 for a in [(60, 60, 60), (90, 45, 45), (90, 60, 30)])
    bad = results[(70, 60, 50)][0] > 1e-3
    whole = {a: all(abs(180 / x - round(180 / x)) < 1e-12 for x in a) for a in results}
    check("three-mirror triangles 60-60-60, 90-45-45, 90-60-30 (page) fold every point the same way whatever the order; 70-60-50 does not",
          good and bad and whole[(60, 60, 60)] and whole[(90, 45, 45)] and whole[(90, 60, 30)] and not whole[(70, 60, 50)],
          "differences " + ", ".join(f"{'-'.join(map(str, a))} {results[a][0]:.1e}" for a in results)
          + "; the working three have every angle 180/k with whole k (our derivation)")

    cryst = [n for n in range(1, 13) if abs(2 * math.cos(2 * math.pi / n) - round(2 * math.cos(2 * math.pi / n))) < 1e-12]
    check("only n = 1, 2, 3, 4, 6 rotations fit a lattice (page: crystallographic restriction)", cryst == [1, 2, 3, 4, 6],
          f"n with integer trace 2 cos(2 pi / n) for n <= 12: {cryst}")

    a = render(f"{tmp}/ros_a.png")
    b = render(f"{tmp}/ros_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="rosettes.png")
    ap.add_argument("--group", choices=["C", "D"], default="D")
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--single", help="write one rosette here")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        rosette_image(a.group, a.n, 900, a.seed).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
