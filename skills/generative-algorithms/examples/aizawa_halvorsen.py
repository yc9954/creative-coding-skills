#!/usr/bin/env python3
"""Two popular strange attractors for generative art, the Halvorsen flow (three-fold, cyclically symmetric) and
the Aizawa / Langford flow (a spinning, apple-cored torus that turns chaotic), plus a circulant flow's
equilibria as a check on published numbers.

  Halvorsen:  x' = -a x - 4 y - 4 z - y^2   (and cyclically: x -> y -> z -> x)        a = 1.4 (or 1.3)
  Aizawa:     x' = (z - b) x - d y,  y' = d x + (z - b) y,
              z' = c + a z - z^3/3 - (x^2 + y^2)(1 + e z) + f z x^3      a .95  b .7  c .6  d 3.5  e .25  f .1

From the sources: MathWorld "Halvorsen System" (cyclic symmetry, invariant line x = y = z with u' = -(a + 8) u - u^2,
divergence -3a, a = 1.3 from (-6.4, 0, 0), Sprott's "Elegant Chaos"); Martinuzzi and Kantz, arXiv 2603.15155
(Halvorsen a = 1.4 with lambda_max about 0.696 as a rough proxy; Aizawa a = 0.95, b = 0.7, c = 0.6, d = 3.5,
e = 0.25, f = 0.1); MathWorld "Langford System" (the same equations, also called the Aizawa system; r' = (z - b) r
and theta' = d in polar form, the z axis invariant, a torus at a = 0.8 and chaos at 0.95, from (0.1, 0, 0));
Rajagopal, Nazarimehr, Jafari and Sprott, IJBC 35(14) 2540004 (2025): a circulant flow x' = a x + b (y + z) y z + c y z
with a = -1/18, b = c = -1, origin eigenvalues -0.0556 (x3), an equilibrium at (0.2131, 0.2131, -1.1654) with
eigenvalues -0.3594 and 0.0964 +- 0.3785 i.

  python3 aizawa_halvorsen.py --out aizawa_halvorsen.png
  python3 aizawa_halvorsen.py --single aizawa.png --kind aizawa
  python3 aizawa_halvorsen.py --selftest      # 11 checks

Written from those sources; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
AIZ = dict(a=0.95, b=0.7, c=0.6, d=3.5, e=0.25, f=0.1)


def halvorsen(s, a=1.4):
    x, y, z = s
    return np.array([-a * x - 4 * y - 4 * z - y * y, -a * y - 4 * z - 4 * x - z * z, -a * z - 4 * x - 4 * y - x * x])


def halvorsen_J(s, a=1.4):
    x, y, z = s
    return np.array([[-a, -4 - 2 * y, -4], [-4, -a, -4 - 2 * z], [-4 - 2 * x, -4, -a]])


def aizawa(s, p=AIZ):
    x, y, z = s
    return np.array([(z - p["b"]) * x - p["d"] * y,
                     p["d"] * x + (z - p["b"]) * y,
                     p["c"] + p["a"] * z - z ** 3 / 3 - (x * x + y * y) * (1 + p["e"] * z) + p["f"] * z * x ** 3])


def aizawa_J(s, p=AIZ):
    x, y, z = s
    return np.array([[z - p["b"], -p["d"], x],
                     [p["d"], z - p["b"], y],
                     [-2 * x * (1 + p["e"] * z) + 3 * p["f"] * z * x * x, -2 * y * (1 + p["e"] * z),
                      p["a"] - z * z - p["e"] * (x * x + y * y) + p["f"] * x ** 3]])


def aizawa_div(s, p=AIZ):
    return np.trace(aizawa_J(s, p))


def circulant(s, a=-1 / 18, b=-1.0, c=-1.0):
    x, y, z = s
    return np.array([a * x + b * (y + z) * y * z + c * y * z,
                     a * y + b * (z + x) * z * x + c * z * x,
                     a * z + b * (x + y) * x * y + c * x * y])


def circulant_J(s, a=-1 / 18, b=-1.0, c=-1.0):
    x, y, z = s
    return np.array([[a, b * (2 * y * z + z * z) + c * z, b * (y * y + 2 * y * z) + c * y],
                     [b * (z * z + 2 * z * x) + c * z, a, b * (2 * z * x + x * x) + c * x],
                     [b * (2 * x * y + y * y) + c * y, b * (x * x + 2 * x * y) + c * x, a]])


def rk4(f, s, h):
    k1 = f(s)
    k2 = f(s + h / 2 * k1)
    k3 = f(s + h / 2 * k2)
    k4 = f(s + h * k3)
    return s + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def lyapunov(f, J, s, h, T, burn, extra=None):
    """Spectrum by RK4 on the state plus tangent matrix, QR every step. extra(s) is averaged too."""
    for _ in range(int(burn / h)):
        s = rk4(f, s, h)
    Q = np.eye(3)
    acc = np.zeros(3)
    tot = 0.0
    n = int(T / h)

    def F(Y):
        st = Y[:3]
        return np.r_[f(st), (J(st) @ Y[3:].reshape(3, 3)).ravel()]
    for _ in range(n):
        Y = rk4(F, np.r_[s, Q.ravel()], h)
        s = Y[:3]
        Q, R = np.linalg.qr(Y[3:].reshape(3, 3))
        acc += np.log(np.abs(np.diag(R)))
        if extra is not None:
            tot += extra(s)
    return acc / (n * h), (tot / n if extra is not None else None)


def cloud(kind, n=1500, steps=2500, h=0.01, seed=1, a=None):
    """Many starts integrated together (vectorised RK4); returns the points after a burn-in."""
    rng = np.random.default_rng(seed)
    if kind == "halvorsen":
        S = np.array([-6.4, 0.0, 0.0])[:, None] + rng.normal(0, 0.5, (3, n))
        f = lambda s: halvorsen(s, a or 1.4)
        h = 0.005
    else:
        p = dict(AIZ, a=a or AIZ["a"])
        S = np.array([0.1, 0.0, 0.0])[:, None] + rng.normal(0, 0.05, (3, n))
        f = lambda s: aizawa(s, p)
    out = []
    for i in range(steps):
        S = rk4(f, S, h)
        if i > steps // 3 and i % 2 == 0:
            out.append(S.copy())
    return np.concatenate(out, axis=1)


def density(u, v, size, extent):
    u0, u1, v0, v1 = extent
    ix = ((u - u0) / (u1 - u0) * size).astype(int)
    iy = ((v1 - v) / (v1 - v0) * size).astype(int)
    m = (ix >= 0) & (ix < size) & (iy >= 0) & (iy < size)
    H = np.zeros((size, size))
    np.add.at(H, (iy[m], ix[m]), 1)
    return H


def tone(H, colour, gamma=0.5):
    v = np.clip(np.log1p(H) / np.log1p(np.percentile(H[H > 0], 99.5)), 0, 1) ** gamma
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8))


def fit(u, v, pad=0.05):
    lo_u, hi_u = np.percentile(u, [0.2, 99.8])
    lo_v, hi_v = np.percentile(v, [0.2, 99.8])
    span = max(hi_u - lo_u, hi_v - lo_v) * (1 + 2 * pad)
    cu, cv = (lo_u + hi_u) / 2, (lo_v + hi_v) / 2
    return (cu - span / 2, cu + span / 2, cv - span / 2, cv + span / 2)


def panels(size=230):
    P = cloud("halvorsen")
    e1 = np.array([1, -1, 0]) / math.sqrt(2)
    e2 = np.array([1, 1, -2]) / math.sqrt(6)
    u, v = e1 @ P, e2 @ P
    A = cloud("aizawa")
    T = cloud("aizawa", a=0.8)
    return [(u, v, (240, 180, 90), "Halvorsen a 1.4, down (1,1,1)"),
            (A[0], A[2], (120, 200, 240), "Aizawa a 0.95, side (x, z)"),
            (A[0], A[1], (150, 220, 140), "Aizawa a 0.95, top (x, y)"),
            (T[0], T[2], (200, 130, 230), "Aizawa a 0.8: a torus")]


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Halvorsen (three-fold cyclic symmetry) and Aizawa / Langford (torus that turns chaotic)", fill=(200, 200, 210))
    for k, (u, v, col, lab) in enumerate(panels(size)):
        ox = 20 + 245 * k
        im.paste(tone(density(u, v, size, fit(u, v)), col), (ox, 40))
        dr.text((ox, 284), lab, fill=(180, 180, 190))
    im.save(out)
    return im


def newton(f, J, s, it=50):
    for _ in range(it):
        s = s - np.linalg.solve(J(s), f(s))
    return s


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    cyc = lambda s: np.array([s[1], s[2], s[0]])
    worst = max(float(np.abs(halvorsen(cyc(s)) - cyc(halvorsen(s))).max()) for s in rng.normal(0, 3, (50, 3)))
    s0 = np.array([-6.4, 0.0, 0.0])
    s1 = cyc(s0)
    a_, b_ = s0.copy(), s1.copy()
    for _ in range(400):
        a_, b_ = rk4(halvorsen, a_, 0.005), rk4(halvorsen, b_, 0.005)
    check("Halvorsen cyclic symmetry", worst < 1e-12 and np.abs(cyc(a_) - b_).max() < 1e-12,
          f"f(cycle s) = cycle f(s) to {worst:.0e}; a cycled start gives the cycled orbit after t = 2 ({np.abs(cyc(a_) - b_).max():.0e})")

    a = 1.4
    eq = [np.full(3, 0.0), np.full(3, -(a + 8))]
    r_eq = max(float(np.abs(halvorsen(e)).max()) for e in eq)
    s = np.full(3, -2.0)
    for _ in range(400):
        s = rk4(halvorsen, s, 0.005)
    u = -2.0
    for _ in range(400):
        u = rk4(lambda w: -(a + 8) * w - w * w, u, 0.005)
    check("Halvorsen invariant line x = y = z", r_eq < 1e-12 and np.ptp(s) < 1e-12 and abs(s[0] - u) < 1e-12,
          f"equilibria 0 and -(a + 8) = {-(a + 8):.1f} (residual {r_eq:.0e}); an orbit on the line stays there and follows u' = -(a + 8) u - u^2 ({abs(s[0] - u):.0e})")

    lam, _ = lyapunov(halvorsen, halvorsen_J, s0.copy(), 0.005, 250, 20)
    ky = 2 + (lam[0] + lam[1]) / abs(lam[2])
    check("Halvorsen a = 1.4 exponents", lam[0] > 0.5 and abs(lam[1]) < 0.01 and abs(lam.sum() + 3 * a) < 1e-6,
          f"{lam[0]:.4f}, {lam[1]:.4f}, {lam[2]:.4f}; sum {lam.sum():.6f} = -3a (MathWorld divergence); arXiv 2603.15155 gives about 0.696 "
          f"as a rough proxy; Kaplan-Yorke dimension {ky:.3f} (our measurement)")

    lam13, _ = lyapunov(lambda q: halvorsen(q, 1.3), lambda q: halvorsen_J(q, 1.3), s0.copy(), 0.005, 150, 20)
    check("Halvorsen a = 1.3 from (-6.4, 0, 0) (MathWorld)", lam13[0] > 0.5 and abs(lam13.sum() + 3.9) < 1e-6,
          f"exponents {lam13[0]:.4f}, {lam13[1]:.4f}, {lam13[2]:.4f}, sum {lam13.sum():.6f} = -3.9")

    worst_r = worst_t = 0.0
    for s in rng.normal(0, 1, (50, 3)):
        x, y, z = s
        dx, dy, _ = aizawa(s)
        r = math.hypot(x, y)
        rdot = (x * dx + y * dy) / r
        tdot = (x * dy - y * dx) / (r * r)
        worst_r = max(worst_r, abs(rdot - (z - AIZ["b"]) * r))
        worst_t = max(worst_t, abs(tdot - AIZ["d"]))
    check("Aizawa polar form (MathWorld Langford)", worst_r < 1e-12 and worst_t < 1e-12,
          f"r' = (z - b) r to {worst_r:.0e}, theta' = d = 3.5 to {worst_t:.0e}: every orbit turns at the same rate")

    s = np.array([0.0, 0.0, 0.3])
    for _ in range(3000):
        s = rk4(aizawa, s, 0.01)
    roots = np.roots([-1 / 3, 0, AIZ["a"], AIZ["c"]])
    stable = [r.real for r in roots if abs(r.imag) < 1e-12 and AIZ["a"] - r.real ** 2 < 0]
    check("Aizawa z axis is invariant", abs(s[0]) < 1e-300 + 1e-12 and abs(s[1]) < 1e-12 and any(abs(s[2] - r) < 1e-6 for r in stable),
          f"x = y = 0 stays 0; on the axis z' = c + a z - z^3/3 and the orbit settles at z = {s[2]:.6f}, a stable root of that cubic (our derivation)")

    def rot(v, t):
        c, s_ = math.cos(t), math.sin(t)
        return np.array([c * v[0] - s_ * v[1], s_ * v[0] + c * v[1], v[2]])
    d0 = []
    for fval in (0.0, 0.1):
        p = dict(AIZ, f=fval)
        q1, q2 = np.array([0.3, 0.1, 0.2]), rot(np.array([0.3, 0.1, 0.2]), 1.0)
        for _ in range(300):
            q1, q2 = rk4(lambda w: aizawa(w, p), q1, 0.01), rk4(lambda w: aizawa(w, p), q2, 0.01)
        d0.append(float(np.abs(rot(q1, 1.0) - q2).max()))
    check("the f z x^3 term breaks rotational symmetry", d0[0] < 1e-12 and d0[1] > 1e-4,
          f"rotating the start by 1 rad rotates the orbit when f = 0 ({d0[0]:.0e}); with f = 0.1 they differ by {d0[1]:.1e} after t = 3 (our check)")

    lam95, mdiv = lyapunov(aizawa, aizawa_J, np.array([0.1, 0.0, 0.0]), 0.01, 500, 50, extra=aizawa_div)
    p8 = dict(AIZ, a=0.8)
    lam80, _ = lyapunov(lambda w: aizawa(w, p8), lambda w: aizawa_J(w, p8), np.array([0.1, 0.0, 0.0]), 0.01, 500, 50)
    check("Aizawa: chaos at a = 0.95, torus at a = 0.8 (MathWorld)", lam95[0] > 0.05 and abs(lam80[0]) < 0.01 and abs(lam80[1]) < 0.01,
          f"a = 0.95: {lam95[0]:.4f}, {lam95[1]:.4f}, {lam95[2]:.4f}; a = 0.8: {lam80[0]:.4f}, {lam80[1]:.4f}, {lam80[2]:.4f} (two zeros = a torus)")

    check("Aizawa exponents sum to the mean divergence", abs(lam95.sum() - mdiv) < 5e-3,
          f"sum {lam95.sum():.4f} vs time-averaged trace of J {mdiv:.4f} (divergence varies along the orbit, unlike Halvorsen's)")

    J0 = np.linalg.eigvals(circulant_J(np.zeros(3)))
    e5 = newton(circulant, circulant_J, np.array([0.2131, 0.2131, -1.1654]))
    ev = np.sort_complex(np.linalg.eigvals(circulant_J(e5)))
    want = np.sort_complex(np.array([-0.3594, 0.0964 + 0.3785j, 0.0964 - 0.3785j]))
    imgs = [cyc(e5), cyc(cyc(e5))]
    check("circulant flow table (Rajagopal et al. 2025)", np.allclose(J0, -1 / 18) and np.abs(e5 - [0.2131, 0.2131, -1.1654]).max() < 5e-5
          and np.abs(ev - want).max() < 5e-4 and all(np.abs(circulant(m)).max() < 1e-12 for m in imgs),
          f"origin eigenvalues {J0[0].real:.4f} x3; Newton puts equilibrium 5 at ({e5[0]:.5f}, {e5[1]:.5f}, {e5[2]:.5f}) with eigenvalues "
          f"{ev[0].real:.4f}, {ev[2].real:.4f} +- {abs(ev[2].imag):.4f} i; its two cyclic images are equilibria too")

    a1 = np.asarray(render(f"{tmp}/ah_a.png"), float)
    b1 = np.asarray(render(f"{tmp}/ah_b.png"), float)
    sd = float(a1.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(a1, b1) and sd > 10, f"stddev {sd:.1f}")
    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="aizawa_halvorsen.png")
    ap.add_argument("--single", help="write one large picture here")
    ap.add_argument("--kind", choices=["halvorsen", "aizawa"], default="aizawa")
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        u, v, col, _ = panels()[0 if a.kind == "halvorsen" else 1]
        tone(density(u, v, a.size, fit(u, v)), col).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
