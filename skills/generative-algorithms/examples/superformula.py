#!/usr/bin/env python3
"""Gielis superformula (supershapes) in 2D and 3D.

    r(phi) = ( |cos(m phi / 4) / a|^n2 + |sin(m phi / 4) / b|^n3 ) ^ (-1 / n1)
    x = r cos phi, y = r sin phi

Johan Gielis (American Journal of Botany, 2003) generalised Lamé's superellipse this way. One formula
draws circles, polygons, stars, petals and starfish. In 3D (Paul Bourke's page), take two supershapes r1
(longitude theta in [-pi, pi]) and r2 (latitude phi in [-pi/2, pi/2]) and form their spherical product:

    x = r1(theta) cos theta * r2(phi) cos phi
    y = r1(theta) sin theta * r2(phi) cos phi
    z = r2(phi) sin phi

Gotchas this file measures:
  - keep the abs(): cos and sin go negative, and a negative base to a fractional power is NaN.
  - m = 4, n1 = n2 = n3 = n is the superellipse |x/a|^n + |y/b|^n = 1 exactly (n = 1 diamond, 2 ellipse,
    2/3 astroid, large n a rectangle).
  - r repeats every 2 pi / m only when n2 = n3 and a = b; otherwise every 4 pi / m. So with n2 != n3 an
    integer m gives m/2-fold symmetry (m = 6 looks 3-fold) and an odd m does not close in one turn
    (m = 5 needs 0..4 pi). For a rational m = p/q: Bourke's m = 7/6 needs 0..12 pi with n2 = n3, and
    0..24 pi with n2 != n3.
  - for sharp polygons people push n to the thousands; |cos|^n then underflows to 0 at the corners and r
    becomes infinite. Work in log space.

  python3 superformula.py --out superformula.png
  python3 superformula.py --selftest            # 12 checks
"""
import argparse
import math
import sys
import numpy as np
from PIL import Image, ImageDraw

TAU = 2 * math.pi


def superformula(phi, m, n1, n2, n3, a=1.0, b=1.0, use_abs=True):
    """Direct form, as usually written."""
    c = np.cos(m * phi / 4) / a
    s = np.sin(m * phi / 4) / b
    if use_abs:
        c, s = np.abs(c), np.abs(s)
    with np.errstate(all="ignore"):
        return (c ** n2 + s ** n3) ** (-1.0 / n1)


def superformula_log(phi, m, n1, n2, n3, a=1.0, b=1.0):
    """Same r computed in log space: safe for huge n (sharp polygons)."""
    with np.errstate(divide="ignore"):
        lc = n2 * np.log(np.abs(np.cos(m * phi / 4) / a))
        ls = n3 * np.log(np.abs(np.sin(m * phi / 4) / b))
    hi = np.maximum(lc, ls)
    lse = hi + np.log(np.exp(lc - hi) + np.exp(ls - hi))
    return np.exp(-lse / n1)


def curve(params, phi):
    r = superformula(phi, *params)
    return r * np.cos(phi), r * np.sin(phi)


def closes_at(params, turns_max=40, samples=64):
    """Smallest k such that r(phi + 2 pi k) = r(phi) on a sample of phi (the curve closes after k turns)."""
    phi = np.linspace(0, TAU, samples, endpoint=False) + 0.123
    r0 = superformula(phi, *params)
    for k in range(1, turns_max + 1):
        if np.allclose(superformula(phi + TAU * k, *params), r0, rtol=1e-9, atol=1e-12):
            return k
    return None


def polar_area(params, n=200000, span=TAU):
    phi = (np.arange(n) + 0.5) * span / n
    r = superformula(phi, *params)
    return float(0.5 * np.sum(r * r) * span / n)


def superellipse_area(a, b, n):
    return 4 * a * b * math.gamma(1 + 1 / n) ** 2 / math.gamma(1 + 2 / n)


def supershape_mesh(p1, p2, nu=96, nv=48, log=False):
    """Vertices (nv+1, nu, 3) of the 3D supershape; theta wraps, phi runs pole to pole."""
    f = superformula_log if log else superformula
    th = np.linspace(-math.pi, math.pi, nu, endpoint=False)
    ph = np.linspace(-math.pi / 2, math.pi / 2, nv + 1)
    r1 = f(th, *p1)
    r2 = f(ph, *p2)
    T, P = np.meshgrid(th, ph)
    R1, R2 = np.meshgrid(r1, r2)
    x = R1 * np.cos(T) * R2 * np.cos(P)
    y = R1 * np.sin(T) * R2 * np.cos(P)
    z = R2 * np.sin(P)
    return np.stack([x, y, z], -1)


def mesh_tris(V):
    nv1, nu, _ = V.shape
    tris = []
    for i in range(nv1 - 1):
        for j in range(nu):
            j2 = (j + 1) % nu
            a, b, c, d = V[i, j], V[i, j2], V[i + 1, j2], V[i + 1, j]
            tris.append((a, b, c))
            tris.append((a, c, d))
    return np.array(tris)


def mesh_volume(V):
    t = mesh_tris(V)
    return float(abs(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()) / 6)


# ---------------------------------------------------------------- render

BG = (14, 15, 20)


def render(out, seed=4):
    rng = np.random.default_rng(seed)
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    phi = np.linspace(0, TAU, 1500)

    # left: a 3 x 3 grid of 2D supershapes, the first ones from Bourke's families, the rest seeded
    fams = [(5, 1, 1, 1), (5, 0.3, 0.3, 0.3), (6, 40, 10, 10), (5, 0.2, 1.7, 1.7), (8, 60, 55, 30), (3, 0.5, 0.5, 0.5)]
    for _ in range(3):
        fams.append((int(rng.integers(2, 13)), float(rng.uniform(0.2, 3)), float(rng.uniform(0.3, 3)),
                     float(rng.uniform(0.3, 3))))
    for i, p in enumerate(fams):
        cx, cy = 60 + 110 * (i % 3), 60 + 110 * (i // 3)
        k = closes_at(p) or 1
        x, y = curve(p, np.linspace(0, TAU * k, 1500 * k))     # odd m with n2 != n3 needs two turns
        sc = 46 / max(np.abs(x).max(), np.abs(y).max())
        col = tuple(int(150 + 100 * math.sin(i * 0.9 + k * 2.1)) for k in range(3))
        dr.line(list(zip(cx + sc * x, cy - sc * y)), fill=col, width=2)

    dr.text((14, 2), "2D supershapes", fill=(210, 210, 220))

    # middle: superellipses n = 0.5, 2/3, 1, 2, 2.5, 4, 20 (m = 4, a = b = 1)
    cx, cy, sc = 500, 170, 120
    for k, n in enumerate([0.5, 2 / 3, 1, 2, 2.5, 4, 20]):
        x, y = curve((4, n, n, n), phi)
        col = (90 + 22 * k, 140 + 12 * k, 255 - 20 * k)
        dr.line(list(zip(cx + sc * x, cy - sc * y)), fill=col, width=2)
    dr.text((410, 12), "superellipses n = 1/2 .. 20", fill=(210, 210, 220))

    # right: a shaded 3D supershape (painter's algorithm)
    V = supershape_mesh((7, 0.2, 1.7, 1.7), (7, 0.2, 1.7, 1.7), nu=120, nv=60)
    V = V / np.abs(V).max()
    ax, ay = 0.55, 0.5
    Rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    Ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    t = mesh_tris(V) @ (Ry @ Rx).T
    nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ln = np.linalg.norm(nrm, axis=1)
    keep = ln > 1e-12
    t, nrm, ln = t[keep], nrm[keep], ln[keep]
    nrm /= ln[:, None]
    light = np.array([0.4, 0.6, 0.7]) / np.linalg.norm([0.4, 0.6, 0.7])
    shade = np.abs(nrm @ light)
    order = np.argsort(t[:, :, 2].mean(1))
    cx, cy, sc = 840, 175, 140
    for i in order:
        tri = t[i]
        g = 0.18 + 0.82 * shade[i]
        col = (int(255 * g), int(170 * g), int(90 * g))
        dr.polygon([(cx + sc * v[0], cy - sc * v[1]) for v in tri], fill=col)
    dr.text((700, 12), "3D supershape m = 7", fill=(210, 210, 220))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    phi = np.linspace(0, TAU, 4001)

    # 1 circles
    e0 = float(np.abs(superformula(phi, 0, 1, 1, 1) - 1).max())
    e4 = float(np.abs(superformula(phi, 4, 2, 2, 2) - 1).max())
    check("m = 0 and (m = 4, n = 2) are unit circles", e0 < 1e-12 and e4 < 1e-12, f"max |r - 1| {e0:.0e}, {e4:.0e}")

    # 2 superellipse identity, several n and axes
    worst = 0.0
    for n, a, b in [(0.5, 1, 1), (2 / 3, 1, 1), (1, 1, 1), (2.5, 1.2, 1.0), (4, 2, 1), (20, 1, 1)]:
        x, y = curve((4, n, n, n, a, b), phi)
        worst = max(worst, float(np.abs(np.abs(x / a) ** n + np.abs(y / b) ** n - 1).max()))
    check("m = 4, n1 = n2 = n3 = n is the superellipse |x/a|^n + |y/b|^n = 1", worst < 1e-9,
          f"worst residual {worst:.0e} over n = 1/2, 2/3, 1, 2.5, 4, 20")

    # 3 area by the polar integral = gamma formula (Piet Hein's n = 2.5, a/b = 6/5) and pi ab
    A1 = polar_area((4, 2.5, 2.5, 2.5, 1.2, 1.0))
    G1 = superellipse_area(1.2, 1.0, 2.5)
    A2 = polar_area((4, 2, 2, 2, 2.0, 1.0))
    A3 = polar_area((4, 1, 1, 1))
    ok = abs(A1 - G1) < 1e-6 and abs(A2 - 2 * math.pi) < 1e-6 and abs(A3 - 2) < 1e-6
    check("area from 1/2 int r^2 dphi matches 4ab G(1+1/n)^2 / G(1+2/n)", ok,
          f"n 2.5, 6:5 {A1:.6f} vs {G1:.6f}; ellipse 2x1 {A2:.6f} vs 2pi; diamond {A3:.6f} vs 2")

    # 4 integer m: m-fold only when n2 = n3; otherwise the period is 4pi/m and odd m needs two turns
    pe = (5, 0.4, 1.7, 1.7)
    e_eq = float(np.abs(superformula(phi + TAU / 5, *pe) - superformula(phi, *pe)).max())
    p5 = (5, 0.4, 1.3, 2.1)
    p6 = (6, 0.4, 1.3, 2.1)
    e5 = float(np.abs(superformula(phi + TAU / 5, *p5) - superformula(phi, *p5)).max())
    e6a = float(np.abs(superformula(phi + TAU / 6, *p6) - superformula(phi, *p6)).max())
    e6b = float(np.abs(superformula(phi + TAU / 3, *p6) - superformula(phi, *p6)).max())
    e_mir = float(np.abs(superformula(-phi, *p5) - superformula(phi, *p5)).max())
    k5, k6, k5e = closes_at(p5), closes_at(p6), closes_at(pe)
    check("integer m is m-fold only when n2 = n3; with n2 != n3 the period is 4pi/m",
          e_eq < 1e-12 and e5 > 0.1 and e6a > 0.1 and e6b < 1e-12 and e_mir < 1e-12 and (k5e, k5, k6) == (1, 2, 1),
          f"m = 5, n2 = n3: turn 2pi/5 off by {e_eq:.0e}; n2 != n3: m = 5 off by {e5:.2f} and closes after {k5} turns, "
          f"m = 6 is 3-fold (2pi/6 off {e6a:.2f}, 2pi/3 off {e6b:.0e}); always mirror-symmetric ({e_mir:.0e})")

    # 5 rational m: closing length depends on n2 = n3
    k_eq = closes_at((7 / 6, 0.3, 0.3, 0.3))
    k_ne = closes_at((7 / 6, 0.3, 0.3, 0.6))
    k16 = closes_at((1 / 6, 0.3, 0.3, 0.3))
    check("m = 7/6 closes after 6 turns (0..12pi) when n2 = n3, 12 turns otherwise",
          k_eq == 6 and k_ne == 12 and k16 == 6,
          f"7/6 with n2 = n3: {k_eq} turns; 7/6 with n2 != n3: {k_ne} turns; 1/6: {k16} turns (Bourke: 12 pi)")

    # 6 abs is required
    r_bad = superformula(phi, 5, 1, 0.5, 0.5, use_abs=False)
    frac = float(np.isnan(r_bad).mean())
    check("without abs() a fractional n2 turns half the curve into NaN", frac > 0.4 and not np.isnan(superformula(phi, 5, 1, 0.5, 0.5)).any(),
          f"{frac:.0%} of samples NaN without abs, 0 with it")

    # 7 huge n: direct form blows up at the corners, log form doesn't
    n = 4000
    r_dir = superformula(phi, 4, n, n, n)
    r_log = superformula_log(phi, 4, n, n, n)
    inf = int(np.isinf(r_dir).sum())
    x, y = r_log * np.cos(phi), r_log * np.sin(phi)
    sq = float(np.abs(np.maximum(np.abs(x), np.abs(y)) - 1).max())
    mid = (1500, 2000)
    agree = float(np.abs(r_dir[:mid[0]][np.isfinite(r_dir[:mid[0]])] - r_log[:mid[0]][np.isfinite(r_dir[:mid[0]])]).max())
    check("n = 4000 square: direct form gives inf at the corners, log space stays on the square",
          inf > 0 and np.isfinite(r_log).all() and sq < 2e-3 and agree < 1e-4,
          f"{inf} infinite samples direct, 0 in log space; max(|x|,|y|) off 1 by {sq:.1e}; forms agree to {agree:.0e} where finite")

    # 8 Bourke's starfish: lowering n1 pinches the arms
    ratios = []
    for n1 in (0.5, 0.2, 0.1, 0.05, 0.02):
        r = superformula(phi, 5, n1, 1.7, 1.7)
        ratios.append(float(r.max() / r.min()))
    check("starfish m = 5, n2 = n3 = 1.7: arms grow as n1 drops", all(b > a for a, b in zip(ratios, ratios[1:])),
          "max/min radius " + ", ".join(f"{q:.3g}" for q in ratios) + " for n1 = 0.5, 0.2, 0.1, 0.05, 0.02")

    # 9 3D: unit sphere volume
    Vs = supershape_mesh((0, 1, 1, 1), (0, 1, 1, 1), nu=192, nv=96)
    rad = float(np.abs(np.linalg.norm(Vs, axis=-1) - 1).max())
    vol = mesh_volume(Vs)
    check("3D with two circles is the unit sphere", rad < 1e-12 and abs(vol - 4 / 3 * math.pi) < 0.01,
          f"radius error {rad:.0e}, mesh volume {vol:.4f} vs 4/3 pi {4 / 3 * math.pi:.4f}")

    # 10 3D: two squares make a cube
    Vc = supershape_mesh((4, 200, 200, 200), (4, 200, 200, 200), nu=192, nv=96, log=True)
    linf = np.abs(Vc).max(-1)
    vc = mesh_volume(Vc)
    check("3D with two squares (n = 200) is close to the cube [-1, 1]^3",
          float(np.abs(linf - 1).max()) < 0.01 and abs(vc - 8) < 0.15,
          f"max-norm of every vertex 1 +- {float(np.abs(linf - 1).max()):.4f}, volume {vc:.3f} vs 8")

    # 11 3D: closed and watertight-ish (seam vertices coincide, poles collapse to points)
    V = supershape_mesh((7, 0.2, 1.7, 1.7), (7, 0.2, 1.7, 1.7))
    pole_spread = max(float(np.ptp(V[0, :, :2], axis=0).max()), float(np.ptp(V[-1, :, :2], axis=0).max()))
    vol7 = mesh_volume(V)
    vol7b = mesh_volume(supershape_mesh((7, 0.2, 1.7, 1.7), (7, 0.2, 1.7, 1.7), nu=192, nv=96))
    check("3D starfish mesh closes at the poles and its volume settles with resolution",
          pole_spread < 1e-12 and abs(vol7 - vol7b) / vol7b < 0.05,
          f"pole x/y spread {pole_spread:.0e}; volume {vol7:.4f} at 96x48 vs {vol7b:.4f} at 192x96")

    # 12 render twice
    a = render(f"{tmp}/sf_a.png")
    b = render(f"{tmp}/sf_b.png")
    A, B = np.asarray(a, float), np.asarray(b, float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="superformula.png")
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
