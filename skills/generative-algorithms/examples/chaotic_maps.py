#!/usr/bin/env python3
"""Two-dimensional chaotic maps: the Henon attractor (dissipative) and Chirikov's standard map (area-preserving),
drawn as point densities and phase portraits with KAM curves, islands and a chaotic sea.

  Henon:     x' = 1 - a x^2 + y,   y' = b x                 a = 1.4, b = 0.3 (the classical map)
  Standard:  p' = p + K sin x,     x' = x + p'  (mod 2 pi)   K = 0 integrable, K_g = 0.971635 last golden curve

Facts from the sources (Wikipedia "Henon map"; Chirikov and Shepelyansky, "Chirikov standard map",
Scholarpedia 3(3):3550): the Henon map contracts areas by |det J| = 0.3 everywhere, its attractor has
box-counting dimension 1.261 +- 0.003 and correlation dimension 1.21 +- 0.01; the standard map keeps area,
is time-reversible, loses its golden-mean invariant curve (rotation number (sqrt 5 - 1)/2) at
K_g = 0.971635, and for K > 4 spreads momentum with diffusion rate about K^2/2 and entropy about ln(K/2).

  python3 chaotic_maps.py --out chaotic_maps.png
  python3 chaotic_maps.py --single standard.png --kind standard --param 0.97
  python3 chaotic_maps.py --selftest        # 13 checks

Written from those sources; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
TAU = 2 * math.pi


# ---------------------------------------------------------------- maps
def henon(x, y, a=1.4, b=0.3):
    return 1 - a * x * x + y, b * x


def henon_inverse(x1, y1, a=1.4, b=0.3):
    x = y1 / b
    return x, x1 - 1 + a * x * x


def henon_jac(x, a=1.4, b=0.3):
    return np.array([[-2 * a * x, 1.0], [b, 0.0]])


def henon_fixed(a=1.4, b=0.3):
    """x = 1 - a x^2 + b x  ->  a x^2 + (1 - b) x - 1 = 0 (our algebra from the page's fixed-point equations)."""
    d = math.sqrt((1 - b) ** 2 + 4 * a)
    return [((-(1 - b) + s * d) / (2 * a), b * (-(1 - b) + s * d) / (2 * a)) for s in (1, -1)]


def standard(x, p, K):
    p1 = p + K * np.sin(x)
    return np.mod(x + p1, TAU), p1


def standard_inverse(x1, p1, K):
    x = np.mod(x1 - p1, TAU)
    return x, p1 - K * np.sin(x)


def henon_cloud(n_starts=6000, steps=800, seed=0, a=1.4, b=0.3):
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(-0.1, 0.1, n_starts), rng.uniform(-0.1, 0.1, n_starts)
    for _ in range(200):
        x, y = henon(x, y, a, b)
    out = np.empty((steps, 2, n_starts))
    for k in range(steps):
        x, y = henon(x, y, a, b)
        out[k, 0], out[k, 1] = x, y
    return out.transpose(0, 2, 1).reshape(-1, 2)


def box_dimension(pts, sizes):
    counts = []
    lo = pts.min(0)
    for s in sizes:
        idx = np.floor((pts - lo) / s).astype(np.int64)
        key = idx[:, 0] * 10_000_000 + idx[:, 1]
        counts.append(len(np.unique(key)))
    return float(-np.polyfit(np.log(sizes), np.log(counts), 1)[0]), counts


def correlation_dimension(pts, rs):
    d = np.sqrt(((pts[:, None, :] - pts[None, :, :]) ** 2).sum(-1))
    iu = np.triu_indices(len(pts), 1)
    d = d[iu]
    C = np.array([(d < r).mean() for r in rs])
    return float(np.polyfit(np.log(rs), np.log(C), 1)[0])


# ---------------------------------------------------------------- drawing
def tone(H, colour, gamma=0.45, pct=99.5):
    ref = np.percentile(H[H > 0], pct) if (H > 0).any() else 1.0
    v = np.clip(H / ref, 0, 1) ** gamma
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8))


def splat(pts, size, lo, hi):
    H = np.zeros((size, size))
    px = ((pts[:, 0] - lo[0]) / (hi[0] - lo[0]) * (size - 1)).astype(int)
    py = ((hi[1] - pts[:, 1]) / (hi[1] - lo[1]) * (size - 1)).astype(int)
    ok = (px >= 0) & (px < size) & (py >= 0) & (py < size)
    np.add.at(H, (py[ok], px[ok]), 1)
    return H


def hue(t):
    k = np.array([0.0, 1 / 3, 2 / 3])
    v = 0.5 + 0.5 * np.cos(TAU * (t - k))
    return (40 + 200 * v).astype(np.uint8)


def phase_portrait(size, K, n_orbits=160, steps=700, seed=1):
    """Many orbits of the standard map on the torus, each in its own colour (later orbits drawn on top)."""
    rng = np.random.default_rng(seed)
    x = rng.uniform(0, TAU, n_orbits)
    p = rng.uniform(0, TAU, n_orbits)
    img = np.zeros((size, size, 3), np.uint8) + np.array(BG, np.uint8)
    cols = np.stack([hue(i / n_orbits) for i in range(n_orbits)])
    for _ in range(steps):
        x, p = standard(x, p, K)
        pm = np.mod(p, TAU)
        px = (x / TAU * (size - 1)).astype(int)
        py = ((1 - pm / TAU) * (size - 1)).astype(int)
        img[py, px] = cols
    return Image.fromarray(img)


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "2D chaotic maps: Henon attractor (area shrinks by 0.3 per step) and Chirikov's standard map (area kept)",
            fill=(200, 200, 210))
    pts = henon_cloud()
    S = size * 2
    im.paste(tone(splat(pts, S, (-1.5, -0.45), (1.5, 0.45)), (240, 180, 100), 0.4, 80).resize((size, size), Image.LANCZOS), (20, 40))
    dr.text((20, 284), "Henon a 1.4, b 0.3 (y stretched 3.3x)", fill=(180, 180, 190))
    big = henon_cloud(n_starts=20000, steps=1500)
    im.paste(tone(splat(big, S, (0.55, 0.16), (0.75, 0.21)), (240, 180, 100), 0.4, 80).resize((size, size), Image.LANCZOS), (265, 40))
    dr.text((265, 284), "zoom: strands within strands", fill=(180, 180, 190))
    im.paste(phase_portrait(S, 0.971635).resize((size, size), Image.LANCZOS), (510, 40))
    dr.text((510, 284), "standard map, K = 0.9716 (golden curve)", fill=(180, 180, 190))
    im.paste(phase_portrait(S, 2.0).resize((size, size), Image.LANCZOS), (755, 40))
    dr.text((755, 284), "K = 2: chaotic sea with islands", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    xs = rng.uniform(-1.5, 1.5, 200)
    dets = [np.linalg.det(henon_jac(x)) for x in xs]
    check("Henon: det J = -b = -0.3 everywhere, so every step shrinks area by 0.3", max(abs(d + 0.3) for d in dets) < 1e-12,
          f"worst |det + 0.3| {max(abs(d + 0.3) for d in dets):.1e} at 200 points")

    fx = henon_fixed()
    r = max(abs(henon(x, y)[0] - x) + abs(henon(x, y)[1] - y) for x, y in fx)
    check("Henon fixed points from a x^2 + (1 - b) x - 1 = 0, y = b x", r < 1e-14, f"{fx[0][0]:.6f}, {fx[0][1]:.6f} and {fx[1][0]:.6f}, {fx[1][1]:.6f}; residual {r:.1e}")

    x0, y0 = rng.uniform(-1, 1, 1000), rng.uniform(-0.3, 0.3, 1000)
    x1, y1 = henon(x0, y0)
    xb, yb = henon_inverse(x1, y1)
    check("the Henon map is invertible (a diffeomorphism)", max(np.abs(xb - x0).max(), np.abs(yb - y0).max()) < 1e-12,
          f"round trip {max(np.abs(xb - x0).max(), np.abs(yb - y0).max()):.1e}")

    pts = henon_cloud(n_starts=20000, steps=500)
    dimb, counts = box_dimension(pts, [2.0 ** -k for k in range(4, 10)])
    check("box-counting dimension of the attractor about 1.261 (Wikipedia: 1.261 +- 0.003)", abs(dimb - 1.261) < 0.03,
          f"{dimb:.3f} from {len(pts)} points, boxes 1/16 .. 1/512 (our measurement; finite samples bias it)")

    sub = pts[rng.choice(len(pts), 4000, replace=False)]
    dimc = correlation_dimension(sub, np.logspace(-2.7, -1.0, 8))
    check("correlation dimension about 1.21 (Wikipedia: 1.21 +- 0.01)", abs(dimc - 1.21) < 0.05, f"{dimc:.3f} from 4000 points (Grassberger-Procaccia, our measurement)")

    x, y = 0.1, 0.1
    for _ in range(1000):
        x, y = henon(x, y)
    V = np.eye(2)
    acc = np.zeros(2)
    N = 200000
    for _ in range(N):
        V = henon_jac(x) @ V
        x, y = henon(x, y)
        V, R = np.linalg.qr(V)
        d = np.diag(R)
        acc += np.log(np.abs(d))
        V = V * np.sign(d)
    lam = acc / N
    check("Henon Lyapunov exponents sum to ln 0.3 = -1.204; the largest is positive",
          abs(lam.sum() - math.log(0.3)) < 1e-9 and 0.38 < lam[0] < 0.46, f"{lam[0]:.4f}, {lam[1]:.4f}, sum {lam.sum():.6f} (our measurement)")

    xa, ya = 0.1, 0.1
    for _ in range(2000):
        xa, ya = henon(xa, ya, a=0.2)
    fp = henon_fixed(a=0.2)[0]
    check("with small a the orbit settles on the fixed point", abs(xa - fp[0]) + abs(ya - fp[1]) < 1e-9, f"a = 0.2: lands on ({fp[0]:.6f}, {fp[1]:.6f})")

    h = 1e-6
    worst = 0.0
    for K in (0.5, 2.0, 7.0):
        for _ in range(50):
            x, p = rng.uniform(0, TAU), rng.uniform(-3, 3)
            X, P = np.array([x + h, x - h, x, x]), np.array([p, p, p + h, p - h])
            ap = P + K * np.sin(X)                      # same map, x left unwrapped for differencing
            ax = X + ap
            J = np.array([[(ax[0] - ax[1]) / (2 * h), (ax[2] - ax[3]) / (2 * h)], [(ap[0] - ap[1]) / (2 * h), (ap[2] - ap[3]) / (2 * h)]])
            worst = max(worst, abs(np.linalg.det(J) - 1))
    check("the standard map keeps area: det J = 1", worst < 1e-6, f"worst |det - 1| {worst:.1e} by finite differences at K = 0.5, 2, 7")

    x0, p0 = rng.uniform(0, TAU, 1000), rng.uniform(-5, 5, 1000)
    x, p = x0, p0
    for _ in range(20):
        x, p = standard(x, p, 1.5)
    for _ in range(20):
        x, p = standard_inverse(x, p, 1.5)
    err = max(np.abs(np.angle(np.exp(1j * (x - x0)))).max(), np.abs(p - p0).max())
    check("the standard map is time-reversible: 20 steps forward and 20 back return the start", err < 1e-8, f"worst error {err:.1e} over 1000 starts (50 steps: rounding grows chaotically to ~4e-4)")

    spread = {}
    for K in (0.9, 1.2):
        xx, pp = rng.uniform(0, TAU, 400), rng.uniform(0.2, 0.6, 400)
        lo = pp.copy()
        hi_ = pp.copy()
        for _ in range(20000):
            xx, pp = standard(xx, pp, K)
            np.maximum(hi_, pp, out=hi_)
            np.minimum(lo, pp, out=lo)
        spread[K] = float((hi_ - lo).max())
    check("below K_g = 0.9716 invariant curves fence momentum in; above it orbits cross whole periods",
          spread[0.9] < TAU and spread[1.2] > 2 * TAU, f"largest momentum range over 20000 steps: {spread[0.9]:.2f} at K = 0.9, {spread[1.2]:.2f} at K = 1.2 (our measurement)")

    K = 11.62
    xx, pp = rng.uniform(0, TAU, 20000), rng.uniform(0, TAU, 20000)
    p_start = pp.copy()
    n = 2000
    for _ in range(n):
        xx, pp = standard(xx, pp, K)
    D = float(((pp - p_start) ** 2).mean() / n)
    check("for large K momentum diffuses at about K^2/2 (checked at K = 11.62, where the J2 correction vanishes)",
          abs(D / (K * K / 2) - 1) < 0.1, f"D = {D:.1f} vs K^2/2 = {K * K / 2:.1f}; at K = 10 and 20 the ratio is about 0.65 and 1.37 (our measurement)")

    x, p = 1.0, 0.5
    V = np.eye(2)
    acc = 0.0
    K = 10.0
    for _ in range(100000):
        J = np.array([[1 + K * math.cos(x), 1.0], [K * math.cos(x), 1.0]])
        V = J @ V
        p = p + K * math.sin(x)
        x = (x + p) % TAU
        V, R = np.linalg.qr(V)
        acc += math.log(abs(R[0, 0]))
        V = V * np.sign(np.diag(R))
    lyap = acc / 100000
    check("for K > 4 the Lyapunov exponent (= KS entropy here) is about ln(K/2)", abs(lyap - math.log(K / 2)) < 0.05,
          f"K = 10: {lyap:.4f} vs ln 5 = {math.log(5):.4f}")

    a1 = np.asarray(render(f"{tmp}/cm_a.png"), float)
    b1 = np.asarray(render(f"{tmp}/cm_b.png"), float)
    sd = float(a1.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(a1, b1) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="chaotic_maps.png")
    ap.add_argument("--single", help="write one large picture here")
    ap.add_argument("--kind", choices=["henon", "standard"], default="standard")
    ap.add_argument("--param", type=float, help="K for the standard map, a for Henon")
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        if a.kind == "standard":
            phase_portrait(a.size, a.param if a.param is not None else 0.971635, n_orbits=300, steps=1500).save(a.single)
        else:
            pts = henon_cloud(n_starts=20000, steps=1000, a=a.param or 1.4)
            tone(splat(pts, a.size, (-1.5, -0.45), (1.5, 0.45)), (240, 180, 100)).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
