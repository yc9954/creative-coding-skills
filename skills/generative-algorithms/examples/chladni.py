#!/usr/bin/env python3
"""Chladni figures: sand on a vibrating plate gathers on the nodal lines (where the plate does not move).

Square plate (the formula Paul Bourke and the Wolfram ChladniFigure function use, side L):
  u(x, y) = cos(n pi x / L) cos(m pi y / L) - cos(m pi x / L) cos(n pi y / L)     ("-" variant)
            cos(n pi x / L) cos(m pi y / L) + cos(m pi x / L) cos(n pi y / L)     ("+" variant)
Each product is a mode of a square membrane with free (Neumann) edges; (n, m) and (m, n) share the
frequency ~ n^2 + m^2, so any mix of the two is a mode too, and the mix draws the figure. (A real plate obeys
the biharmonic equation; this is the usual membrane stand-in.)
Circular plate fixed at the rim (drum): u = J_n(z_nk r / R) cos(n theta), z_nk the k-th zero of J_n.

Sand: particles take random steps whose size is the local |u|, so they jitter until they land where
|u| is small. That is the whole trick; no physics of bouncing grains is needed.

  python3 chladni.py --out chladni.png        # 8 square figures + 4 circular, sand rendering
  python3 chladni.py --selftest               # 10 checks
  python3 chladni.py --n 3 --m 7 --sign + --out one.png
"""
import argparse
import functools
import sys
from collections import deque
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- modes


def square_mode(x, y, n, m, sign=-1, L=1.0):
    a, b = np.pi * n / L, np.pi * m / L
    return np.cos(a * x) * np.cos(b * y) + sign * np.cos(b * x) * np.cos(a * y)


def bessel_j(n, x, steps=400):
    """J_n(x) from Bessel's integral (1/pi) int_0^pi cos(n t - x sin t) dt, midpoint rule (no scipy needed)."""
    x = np.asarray(x, float)
    t = (np.arange(steps) + 0.5) * np.pi / steps
    return np.cos(n * t - x[..., None] * np.sin(t)).mean(-1)


@functools.lru_cache(maxsize=None)
def bessel_zero(n, k):
    """k-th positive zero of J_n: scan for sign changes, then bisect."""
    xs = np.linspace(0.01, 60, 6000)
    v = bessel_j(n, xs)
    idx = np.nonzero(np.sign(v[:-1]) * np.sign(v[1:]) < 0)[0]
    lo, hi = xs[idx[k - 1]], xs[idx[k - 1] + 1]
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if np.sign(bessel_j(n, mid)) == np.sign(bessel_j(n, lo)):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def circle_mode(x, y, n, k, R=1.0):
    """Mode of a disc fixed at the rim; 0 outside the disc."""
    r = np.hypot(x, y)
    th = np.arctan2(y, x)
    z = bessel_zero(n, k)
    u = bessel_j(n, z * np.minimum(r, R) / R) * np.cos(n * th)
    return np.where(r <= R, u, 0.0)

# ---------------------------------------------------------------- sand


def sand(field, count=20000, steps=150, step=0.03, seed=0, bounds=(0.0, 1.0), inside=None):
    """Random walk with step size proportional to |field| (normalised); returns final positions."""
    rng = np.random.default_rng(seed)
    lo, hi = bounds
    p = rng.uniform(lo, hi, (count, 2))
    if inside is not None:
        p = p[inside(p[:, 0], p[:, 1])]
    G = 512                                                  # sample |field| once, then look it up bilinearly
    g = np.linspace(lo, hi, G)
    A = np.abs(field(g[None, :], g[:, None]))
    A /= A.max()
    for _ in range(steps):
        fx = (p[:, 0] - lo) / (hi - lo) * (G - 1)
        fy = (p[:, 1] - lo) / (hi - lo) * (G - 1)
        ix = np.clip(fx.astype(int), 0, G - 2)
        iy = np.clip(fy.astype(int), 0, G - 2)
        u, v = fx - ix, fy - iy
        a = (A[iy, ix] * (1 - u) * (1 - v) + A[iy, ix + 1] * u * (1 - v)
             + A[iy + 1, ix] * (1 - u) * v + A[iy + 1, ix + 1] * u * v)
        q = p + rng.normal(0, 1, p.shape) * (step * (hi - lo)) * a[:, None]
        q = np.where(q < lo, 2 * lo - q, q)                  # reflect at the edges
        q = np.where(q > hi, 2 * hi - q, q)
        if inside is not None:
            ok = inside(q[:, 0], q[:, 1])
            q[~ok] = p[~ok]                                  # a grain that would leave the disc stays put
        p = q
    return p

# ---------------------------------------------------------------- measures


def nodal_domains(u):
    """Count 4-connected regions of constant sign (zeros join neither)."""
    s = np.sign(u).astype(int)
    seen = np.zeros(u.shape, bool)
    count = 0
    H, W = u.shape
    for i in range(H):
        for j in range(W):
            if seen[i, j] or s[i, j] == 0:
                continue
            count += 1
            q = deque([(i, j)])
            seen[i, j] = True
            while q:
                a, b = q.popleft()
                for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    c, d = a + da, b + db
                    if 0 <= c < H and 0 <= d < W and not seen[c, d] and s[c, d] == s[i, j]:
                        seen[c, d] = True
                        q.append((c, d))
    return count


def neumann_laplacian(u, h):
    """5-point Laplacian with mirrored ghost cells (zero normal derivative at the edges)."""
    P = np.pad(u, 1, mode="reflect")
    return (P[2:, 1:-1] + P[:-2, 1:-1] + P[1:-1, 2:] + P[1:-1, :-2] - 4 * u) / h ** 2

# ---------------------------------------------------------------- render


def plate_image(pts, px, lo, hi, tint, disc=False):
    img = np.zeros((px, px), float)
    ij = np.clip(((pts - lo) / (hi - lo) * (px - 1)).round().astype(int), 0, px - 1)
    np.add.at(img, (ij[:, 1], ij[:, 0]), 1.0)
    img = np.clip(img / 3.0, 0, 1) ** 0.6
    base = np.full((px, px, 3), (22, 24, 34), float)
    if disc:
        yy, xx = np.mgrid[:px, :px]
        c = (px - 1) / 2
        base[np.hypot(yy - c, xx - c) > c] = (12, 12, 18)
    rgb = base * (1 - img[..., None]) + np.array(tint, float) * img[..., None]
    return Image.fromarray(rgb.astype(np.uint8))


def render(out, seed=None):
    seed = 0 if seed is None else seed
    S, gap = 180, 10
    squares = [(1, 2, -1), (1, 4, -1), (2, 5, -1), (3, 5, +1), (3, 7, -1), (4, 7, +1), (2, 9, -1), (5, 8, +1)]
    circles = [(2, 1), (3, 2), (1, 3), (5, 2)]
    cols = 6
    rows = 2
    W = cols * S + (cols + 1) * gap
    canvas = Image.new("RGB", (W, rows * (S + 30) + gap + 10), (10, 10, 16))
    dr = ImageDraw.Draw(canvas)
    tiles = [("sq", *t) for t in squares] + [("ci", *t) for t in circles]
    for idx, t in enumerate(tiles):
        r, c = divmod(idx, cols)
        x0, y0 = gap + c * (S + gap), gap + r * (S + 30)
        if t[0] == "sq":
            _, n, m, sg = t
            pts = sand(lambda x, y: square_mode(x, y, n, m, sg), count=24000, seed=seed + idx)
            im = plate_image(pts, S, 0, 1, (240, 225, 190))
            label = f"square n {n}, m {m}, {'+' if sg > 0 else '-'}"
        else:
            _, n, k = t
            inside = lambda x, y: np.hypot(x, y) <= 1.0
            pts = sand(lambda x, y: circle_mode(x, y, n, k), count=24000, seed=seed + idx,
                       bounds=(-1.0, 1.0), inside=inside)
            im = plate_image(pts, S, -1, 1, (190, 220, 245), disc=True)
            label = f"disc J{n}, zero {k}"
        canvas.paste(im, (x0, y0))
        dr.text((x0, y0 + S + 6), label, fill=(170, 170, 185))
    canvas.save(out)


def render_one(out, n, m, sign, seed=0):
    pts = sand(lambda x, y: square_mode(x, y, n, m, sign), count=60000, seed=seed)
    plate_image(pts, 600, 0, 1, (240, 225, 190)).save(out)

# ---------------------------------------------------------------- self-test


def selftest():
    res = []

    def check(name, ok, detail):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    g = np.linspace(0, 1, 201)
    X, Y = np.meshgrid(g, g)

    # 1. swapping n and m flips the sign of the "-" figure; n = m gives nothing
    a = square_mode(X, Y, 2, 5)
    b = square_mode(X, Y, 5, 2)
    z = square_mode(X, Y, 3, 3)
    check("symmetry", np.abs(a + b).max() < 1e-12 and np.abs(z).max() < 1e-12,
          f"u(2,5) + u(5,2) max {np.abs(a + b).max():.1e}; u(3,3) max {np.abs(z).max():.1e} (blank, as Bourke says)")

    # 2. the "-" figure always has the diagonal x = y as a nodal line; "+" has x + y = L when n + m is odd
    dia = square_mode(g, g, 3, 7)
    anti = square_mode(g, 1 - g, 3, 6, +1)
    check("diagonals", np.abs(dia).max() < 1e-12 and np.abs(anti).max() < 1e-12,
          f"'-' (3,7) on x = y: {np.abs(dia).max():.1e}; '+' (3,6) on x + y = 1: {np.abs(anti).max():.1e}")

    # 3. each figure is a membrane eigenfunction: discrete Laplacian / u = -pi^2 (n^2 + m^2), free edges
    h = 1 / 400
    gg = np.linspace(0, 1, 401)
    XX, YY = np.meshgrid(gg, gg)
    errs = []
    for n, m in ((1, 2), (3, 5), (4, 7)):
        u = square_mode(XX, YY, n, m)
        lap = neumann_laplacian(u, h)
        lam = -(lap * u).sum() / (u * u).sum()
        errs.append(abs(lam / (np.pi ** 2 * (n * n + m * m)) - 1))
    check("membrane modes", max(errs) < 2e-3,
          "Rayleigh quotient vs pi^2 (n^2 + m^2) with mirrored edges, relative error "
          + " / ".join(f"{e:.1e}" for e in errs) + " for (1,2) (3,5) (4,7)")

    # 4. free edges: normal derivative 0 on all four sides
    u = square_mode(XX, YY, 3, 5)
    one = lambda a, b, c: np.abs(-3 * a + 4 * b - c).max() / (2 * h)   # second-order one-sided slope
    dn = max(one(u[:, 0], u[:, 1], u[:, 2]), one(u[:, -1], u[:, -2], u[:, -3]),
             one(u[0], u[1], u[2]), one(u[-1], u[-2], u[-3]))
    inner = np.abs(np.diff(u, axis=1)).max() / h
    check("free edges", dn < 0.01 * inner, f"largest slope across an edge {dn:.3f} vs {inner:.1f} inside")

    # 5. the domain counter: sin(n pi x) sin(m pi y) has exactly n x m nodal domains
    cnt = [nodal_domains(np.sin(n * np.pi * (X[1:-1, 1:-1] + 1e-9)) * np.sin(m * np.pi * (Y[1:-1, 1:-1] + 1e-9)))
           for n, m in ((1, 1), (2, 3), (4, 5))]
    check("domain counter", cnt == [1, 6, 20], f"sin-product domains (1,1) (2,3) (4,5): {cnt}")

    # 6. Chladni figures have more nodal domains as the mode number rises
    dom = [nodal_domains(square_mode(X, Y, n, m) + 1e-9) for n, m in ((1, 2), (2, 5), (3, 7), (4, 9))]
    check("domains grow", all(dom[i] < dom[i + 1] for i in range(3)),
          f"nodal domains of (1,2) (2,5) (3,7) (4,9): {dom}")

    # 7. Bessel functions and zeros (known values J0: 2.404826, 5.520078; J1: 3.831706)
    z = [bessel_zero(0, 1), bessel_zero(0, 2), bessel_zero(1, 1)]
    ref = [2.404825557695773, 5.520078110286311, 3.8317059702075125]
    jv = float(bessel_j(0, 1.0))
    check("Bessel", max(abs(p - q) for p, q in zip(z, ref)) < 1e-9 and abs(jv - 0.7651976865579666) < 1e-12,
          f"zeros {z[0]:.9f} {z[1]:.9f} {z[2]:.9f} (tables 2.404825558 5.520078110 3.831705970); J0(1) = {jv:.12f}")

    # 8. disc mode: zero on the rim, k - 1 nodal circles inside, 2n nodal diameters
    th = np.linspace(0, 2 * np.pi, 721)
    rim = np.abs(circle_mode(np.cos(th) * 0.999999, np.sin(th) * 0.999999, 3, 2)).max()
    rr = np.linspace(0.001, 0.998, 4000)
    radial = circle_mode(rr, 0 * rr, 3, 2)
    circles = int((np.sign(radial[:-1]) * np.sign(radial[1:]) < 0).sum())
    ring = circle_mode(0.5 * np.cos(th[:-1] + 0.01), 0.5 * np.sin(th[:-1] + 0.01), 3, 2)
    diam = int((np.sign(ring) != np.sign(np.roll(ring, 1))).sum())
    check("disc mode", rim < 1e-5 and circles == 1 and diam == 6,
          f"J3, 2nd zero: |u| on the rim {rim:.1e}, {circles} nodal circle inside, {diam} sign changes round a ring (3 diameters)")

    # 9. sand settles on the nodes: mean |u| at the grains falls far below a uniform scatter
    f = lambda x, y: square_mode(x, y, 3, 7)
    amp = np.abs(f(X, Y)).max()
    unif = np.abs(f(*np.random.default_rng(1).uniform(0, 1, (20000, 2)).T)).mean() / amp
    pts = sand(f, count=20000, seed=1)
    after = np.abs(f(pts[:, 0], pts[:, 1])).mean() / amp
    pts0 = sand(lambda x, y: np.ones(np.broadcast(x, y).shape), count=20000, seed=1)       # control: same walk, flat amplitude
    ctrl = np.abs(f(pts0[:, 0], pts0[:, 1])).mean() / amp
    check("sand on nodes", after < 0.15 * unif and abs(ctrl / unif - 1) < 0.05,
          f"mean |u| / max at the grains: uniform {unif:.3f}, after 150 steps {after:.4f}, "
          f"same walk without the plate {ctrl:.3f}")

    # 10. more steps, cleaner lines; seeds repeat
    a50 = np.abs(f(*sand(f, count=8000, steps=50, seed=2).T)).mean() / amp
    a300 = np.abs(f(*sand(f, count=8000, steps=300, seed=2).T)).mean() / amp
    same = np.array_equal(sand(f, count=500, seed=3), sand(f, count=500, seed=3))
    check("settling", a300 < a50 and same, f"mean |u| / max after 50 steps {a50:.4f}, after 300 {a300:.4f}; same seed identical")

    print(f"{sum(res)}/{len(res)} checks passed")
    return all(res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="chladni.png")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--n", type=int)
    ap.add_argument("--m", type=int)
    ap.add_argument("--sign", choices=["+", "-"], default="-")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.n is not None and a.m is not None:
        render_one(a.out, a.n, a.m, 1 if a.sign == "+" else -1, a.seed or 0)
    else:
        render(a.out, a.seed)
    print("wrote", a.out)
