#!/usr/bin/env python3
"""The Ikeda map: light going round a nonlinear optical ring cavity, one turn per step. Each turn the field is
rotated by an angle that depends on its intensity, shrunk by the loss u and topped up by the laser.

  z' = 1 + u z exp(i t),  t = 0.4 - phi / (1 + |z|^2)
  x' = 1 + u_x (x cos t - y sin t),   y' = u_y (x sin t + y cos t)

From the sources: Wikipedia "Ikeda map" (Kensuke Ikeda, 1979, a model of light in a nonlinear optical resonator;
code with phi = 6 and u = 0.9 for the classic spiral attractor); Oliveira, "Mapping Chaos: Bifurcation Patterns
and Shrimp Structures in the Ikeda Map" (arXiv 2408.11254, CC BY 4.0): separate losses u_x, u_y, det J = u_x u_y
(area-preserving only at u_x = u_y = 1), a period-doubling cascade in u_x at u_y = 0.6 from (0.2, 0.3) with a
table of bifurcation points converging on Feigenbaum's delta 4.6692, Lyapunov-coloured (u_x, u_y) planes with
shrimp-shaped periodic windows.

Findings recorded by the checks: the paper's text gives phi = 0.6, but only phi = 6 (Wikipedia's value)
produces any period doubling there, and its Table 1 skips the 4 -> 8 doubling at u_x = 0.654509, which is why
two of its delta estimates read 3.22 and 26.07.

  python3 ikeda.py --out ikeda.png
  python3 ikeda.py --single ikeda_big.png --u 0.9
  python3 ikeda.py --selftest      # 11 checks

Written from those sources; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
PHI = 6.0
TABLE1 = [0.32219134277600003, 0.58704813585000004, 0.66935671651200002, 0.67251446796299996,
          0.67319265127999994, 0.67333793272200004]


def step(x, y, ux, uy, phi=PHI):
    t = 0.4 - phi / (1 + x * x + y * y)
    c, s = np.cos(t), np.sin(t)
    return 1 + ux * (x * c - y * s), uy * (x * s + y * c)


def jac(x, y, ux, uy, phi=PHI):
    r2 = x * x + y * y
    t = 0.4 - phi / (1 + r2)
    c, s = math.cos(t), math.sin(t)
    k = 2 * phi / (1 + r2) ** 2
    a, b = -x * s - y * c, x * c - y * s
    return np.array([[ux * (c + a * k * x), ux * (-s + a * k * y)],
                     [uy * (s + b * k * x), uy * (c + b * k * y)]])


def lyapunov(ux, uy, n=40000, burn=2000, x=0.2, y=0.3, phi=PHI):
    for _ in range(burn):
        x, y = step(x, y, ux, uy, phi)
    Q = np.eye(2)
    acc = np.zeros(2)
    for _ in range(n):
        Q, R = np.linalg.qr(jac(x, y, ux, uy, phi) @ Q)
        acc += np.log(np.abs(np.diag(R)))
        x, y = step(x, y, ux, uy, phi)
    return acc / n


def lyap_grid(uxs, uys, n=600, burn=400):
    """Largest exponent over a grid, all points at once (tangent vector renormalised each step)."""
    UX, UY = np.meshgrid(uxs, uys)
    x = np.full(UX.shape, 0.2)
    y = np.full(UX.shape, 0.3)
    for _ in range(burn):
        x, y = step(x, y, UX, UY)
    vx, vy = np.ones_like(x), np.zeros_like(x)
    acc = np.zeros_like(x)
    for _ in range(n):
        r2 = x * x + y * y
        t = 0.4 - PHI / (1 + r2)
        c, s = np.cos(t), np.sin(t)
        k = 2 * PHI / (1 + r2) ** 2
        a, b = -x * s - y * c, x * c - y * s
        wx = UX * ((c + a * k * x) * vx + (-s + a * k * y) * vy)
        wy = UY * ((s + b * k * x) * vx + (c + b * k * y) * vy)
        nrm = np.hypot(wx, wy)
        acc += np.log(nrm)
        vx, vy = wx / nrm, wy / nrm
        x, y = step(x, y, UX, UY)
    return acc / n


def periodic_orbit(v, ux, uy, p):
    """Newton on f^p(v) = v; returns the point and the eigenvalues of D f^p there."""
    for _ in range(60):
        x, y = v
        M = np.eye(2)
        for _ in range(p):
            M = jac(x, y, ux, uy) @ M
            x, y = step(x, y, ux, uy)
        F = np.array([x, y]) - v
        if np.abs(F).max() < 1e-14:
            break
        v = v - np.linalg.solve(M - np.eye(2), F)
    x, y = v
    M = np.eye(2)
    for _ in range(p):
        M = jac(x, y, ux, uy) @ M
        x, y = step(x, y, ux, uy)
    return v, np.linalg.eigvals(M)


def settle(ux, uy, n, x=0.2, y=0.3, phi=PHI):
    for _ in range(n):
        x, y = step(x, y, ux, uy, phi)
    return np.array([x, y])


def period_of(ux, uy, phi=PHI, n=30000):
    x, y = settle(ux, uy, n, phi=phi)
    pts = []
    for _ in range(140):
        x, y = step(x, y, ux, uy, phi)
        pts.append((x, y))
    pts = np.array(pts)
    for p in (1, 2, 4, 8, 16, 32, 64):
        if np.abs(pts[p:] - pts[:-p]).max() < 1e-7:
            return p
    return 0


def flip_point(p, lo, hi, uy=0.6):
    """u_x in (lo, hi) where the period-p orbit's real multiplier passes -1 (it doubles to 2p there)."""
    v0 = settle(lo, uy, 100000)
    a, b = lo, hi
    for _ in range(45):
        m = 0.5 * (a + b)
        start = settle(m, uy, 8000, *v0)
        v, ev = periodic_orbit(start, m, uy, p)
        real = np.all(np.abs(ev.imag) < 1e-9)
        if real and ev.real.min() < -1:
            b = m
        else:
            a = m
    return 0.5 * (a + b)


def bifurcation_points():
    """Brackets: each from the previous point to just past the next one, found by a coarse period scan."""
    brackets = [(1, 0.2, 0.40), (2, 0.40, 0.62), (4, 0.62, 0.665), (8, 0.6660, 0.6710),
                (16, 0.67150, 0.67290), (32, 0.67295, 0.67330)]
    return [flip_point(p, lo, hi) for p, lo, hi in brackets]


def attractor_density(u=0.9, size=230, n=400, starts=4000, seed=1, extent=(-0.6, 1.9, -2.4, 1.1)):
    rng = np.random.default_rng(seed)
    x, y = rng.normal(0, 1, starts), rng.normal(0, 1, starts)
    H = np.zeros((size, size))
    x0, x1, y0, y1 = extent
    for i in range(n):
        x, y = step(x, y, u, u)
        if i > 50:
            ix = ((x - x0) / (x1 - x0) * size).astype(int)
            iy = ((y1 - y) / (y1 - y0) * size).astype(int)
            m = (ix >= 0) & (ix < size) & (iy >= 0) & (iy < size)
            np.add.at(H, (iy[m], ix[m]), 1)
    return H


def tone(H, colour, gamma=0.45):
    v = np.clip(np.log1p(H) / np.log1p(np.percentile(H[H > 0], 99.5)), 0, 1) ** gamma
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8))


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Ikeda map: light in a lossy ring cavity, z' = 1 + u z exp(i (0.4 - 6 / (1 + |z|^2)))", fill=(200, 200, 210))
    im.paste(tone(attractor_density(0.9, size), (240, 180, 90)), (20, 40))
    dr.text((20, 284), "attractor, u = 0.9", fill=(180, 180, 190))

    uxs = np.linspace(0.3, 0.8, size)
    x = np.full(size, 0.2)
    y = np.full(size, 0.3)
    B = np.zeros((size, size))
    for i in range(1500):
        x, y = step(x, y, uxs, 0.6)
        if i >= 1100:
            iy = ((1.9 - x) / (1.9 + 0.1) * size).astype(int)
            m = (iy >= 0) & (iy < size)
            np.add.at(B, (iy[m], np.arange(size)[m]), 1)
    im.paste(tone(B, (150, 220, 140), 0.35), (265, 40))
    dr.text((265, 284), "x vs u_x 0.30-0.80 (u_y 0.6)", fill=(180, 180, 190))

    g = np.linspace(0.5, 1.0, size)
    L = lyap_grid(g, g)[::-1]
    pos = np.clip(L / 0.4, 0, 1)
    neg = np.clip(-L / 0.6, 0, 1)
    rgb = np.zeros((size, size, 3))
    rgb += neg[..., None] * np.array([230, 120, 70])[None, None]
    rgb += pos[..., None] * np.array([90, 150, 240])[None, None]
    rgb += (1 - np.maximum(pos, neg))[..., None] * np.array(BG)[None, None]
    im.paste(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), (510, 40))
    dr.text((510, 284), "Lyapunov, u_x, u_y 0.5-1 (blue chaos)", fill=(180, 180, 190))

    ox = 755
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    rng = np.random.default_rng(4)
    pts = rng.normal(0, 4, (60, 2))
    for k, (x0, y0) in enumerate(pts):
        xs, ys = [x0], [y0]
        x, y = x0, y0
        for _ in range(25):
            x, y = step(x, y, 0.9, 0.9)
            xs.append(x)
            ys.append(y)
        col = (120 + (k * 37) % 120, 160 + (k * 53) % 90, 220 - (k * 29) % 100)
        P = [(ox + (a + 6) / 12 * size, 40 + (6 - b) / 12 * size) for a, b in zip(xs, ys)]
        for (a0, b0), (a1, b1) in zip(P[:-1], P[1:]):
            if ox <= a0 < ox + size and ox <= a1 < ox + size and 40 <= b0 < 40 + size and 40 <= b1 < 40 + size:
                dr.line([(a0, b0), (a1, b1)], fill=col)
    dr.text((ox, 284), "60 starts drawn in, 25 steps each", fill=(180, 180, 190))
    im.save(out)
    return im


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    z = rng.normal(0, 1.5, 200) + 1j * rng.normal(0, 1.5, 200)
    zc = 1 + 0.9 * z * np.exp(1j * (0.4 - PHI / (1 + np.abs(z) ** 2)))
    xr, yr = step(z.real, z.imag, 0.9, 0.9)
    e = float(np.abs(zc - (xr + 1j * yr)).max())
    check("complex and real forms agree", e < 1e-14, f"z' = 1 + u z e^(it) vs the x, y form: {e:.1e}")

    worst_fd = worst_det = 0.0
    for x, y in rng.normal(0, 1.2, (50, 2)):
        for ux, uy in ((0.9, 0.9), (0.95, 0.85), (0.7, 0.8), (1.0, 1.0)):
            J = jac(x, y, ux, uy)
            h = 1e-6
            Jn = np.column_stack([(np.array(step(x + h, y, ux, uy)) - np.array(step(x - h, y, ux, uy))) / (2 * h),
                                  (np.array(step(x, y + h, ux, uy)) - np.array(step(x, y - h, ux, uy))) / (2 * h)])
            worst_fd = max(worst_fd, float(np.abs(J - Jn).max()))
            worst_det = max(worst_det, abs(np.linalg.det(J) - ux * uy))
    check("det J = u_x u_y (paper)", worst_fd < 1e-6 and worst_det < 1e-12,
          f"Jacobian vs finite differences {worst_fd:.1e}; |det J - u_x u_y| <= {worst_det:.1e} over 200 points and 4 loss pairs, so u_x = u_y = 1 keeps area")

    lam = lyapunov(0.9, 0.9)
    ky = 1 + lam[0] / abs(lam[1])
    check("u = 0.9 attractor is chaotic", lam[0] > 0.3 and abs(lam.sum() - 2 * math.log(0.9)) < 1e-9,
          f"exponents {lam[0]:.4f}, {lam[1]:.4f}, sum {lam.sum():.10f} = 2 ln 0.9; Kaplan-Yorke dimension {ky:.3f} (our measurement)")

    P = [period_of(u, 0.6) for u in (0.30, 0.40, 0.62, 0.66, 0.671, 0.6729, 0.67325)]
    check("period doubling in u_x at u_y = 0.6", P == [1, 2, 4, 8, 16, 32, 64],
          f"attractor periods at u_x = 0.30, 0.40, 0.62, 0.66, 0.671, 0.6729, 0.67325: {P}")

    P06 = [period_of(u, 0.6, phi=0.6) for u in (0.30, 0.50, 0.66, 0.673)]
    check("phi = 0.6 as printed gives no cascade", P06 == [1, 1, 1, 1],
          f"periods {P06} with phi = 0.6, so the paper's figures need phi = 6 (Wikipedia's value; our finding)")

    b = bifurcation_points()
    m1 = abs(b[0] - TABLE1[0])
    m2 = abs(b[1] - TABLE1[1])
    shifted = max(abs(b[k] - TABLE1[k - 1]) for k in (3, 4, 5))
    check("Table 1 values reproduced", m1 < 1e-7 and m2 < 1e-7 and shifted < 1e-7,
          f"flip points {', '.join(f'{v:.8f}' for v in b)}; rows 1-2 within {max(m1, m2):.1e}, rows 3-5 equal our 4th-6th within {shifted:.1e}")

    check("Table 1 skips the 4 -> 8 doubling", abs(b[2] - 0.654509) < 1e-6 and period_of(0.650, 0.6) == 4 and period_of(0.660, 0.6) == 8,
          f"the period-4 orbit flips at u_x = {b[2]:.6f}: period 4 at 0.650, 8 at 0.660, yet the table's 'period 8' row is at {TABLE1[2]:.5f}")

    d = [(b[k + 1] - b[k]) / (b[k + 2] - b[k + 1]) for k in range(len(b) - 2)]
    check("Feigenbaum delta", abs(d[-1] - 4.6692) < 0.02 and all(3 < v < 5 for v in d),
          "ratios " + ", ".join(f"{v:.3f}" for v in d) + " -> 4.6692 (the table's 3.22 and 26.07 come from the missing point)")

    g = np.linspace(0.5, 1.0, 41)
    L = lyap_grid(g, g, n=800, burn=600)
    frac = float((L > 0.01).mean())
    lp = lyap_grid(np.array([0.6]), np.array([0.6]), n=3000, burn=2000)[0, 0]
    lc = lyap_grid(np.array([0.9]), np.array([0.9]), n=3000, burn=2000)[0, 0]
    check("Lyapunov plane has periodic windows and chaos", 0.05 < frac < 0.95 and lp < 0 and lc > 0,
          f"{frac * 100:.0f}% of a 41 x 41 grid over u_x, u_y in [0.5, 1] is chaotic; (0.6, 0.6) {lp:.3f}, (0.9, 0.9) {lc:.3f}")

    x, y = rng.normal(0, 30, 5000), rng.normal(0, 30, 5000)
    for _ in range(60):
        x, y = step(x, y, 0.9, 0.9)
    r = float(np.hypot(x - 1, y).max())
    check("everything falls into a bounded disc", r <= 9.5,
          f"after 60 steps 5000 starts from radius ~30 lie within {r:.3f} of 1: |z' - 1| = u |z| <= u (|z - 1| + 1), so the radius settles to u/(1 - u) = 9 (our derivation)")

    a1 = np.asarray(render(f"{tmp}/ik_a.png"), float)
    b1 = np.asarray(render(f"{tmp}/ik_b.png"), float)
    sd = float(a1.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(a1, b1) and sd > 10, f"stddev {sd:.1f}")
    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="ikeda.png")
    ap.add_argument("--single", help="write one large attractor picture here")
    ap.add_argument("--u", type=float, default=0.9)
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        tone(attractor_density(a.u, a.size, starts=20000), (240, 180, 90)).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
