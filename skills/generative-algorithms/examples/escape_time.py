#!/usr/bin/env python3
"""Escape-time fractals: Mandelbrot and Julia sets, the Burning Ship and Newton basins.

Iterate a map on every pixel and colour the pixel by what its orbit does.

  - Mandelbrot set: z_0 = 0, z_{n+1} = z_n^2 + c with c the pixel. Once |z| > 2 the orbit escapes, so
    pixels that pass the iteration limit are drawn as inside (usually black).
  - Julia set for a fixed c: z_0 is the pixel, same map. The filled Julia set is connected exactly when
    c is in the Mandelbrot set and is Cantor dust otherwise.
  - Burning Ship (Michelitsch and Rossler, 1992): take absolute values of the real and imaginary parts
    before squaring: x' = x^2 - y^2 + cx, y' = |2 x y| + cy. Usually drawn with the y axis flipped.
  - Newton basins: z' = z - p(z) / p'(z); colour by the root reached and the number of steps.

Colouring and speed-ups (Wikipedia, "Plotting algorithms for the Mandelbrot set"):

  - smooth iteration count: nu = n + 1 - log(log|z_n|) / log 2 with a large bailout (we use 2^16), so
    the colour bands blend instead of stepping;
  - histogram colouring: hue(i) = (pixels that escaped at count <= i) / (escaped pixels), so the
    palette spreads evenly whatever the iteration limit;
  - exterior distance estimate: carry dz/dc (dz' = 2 z dz + 1, dz_0 = 0) and use
    b = 2 |z| log|z| / |dz|; the true distance to the set lies between b / 4 and b. Good for thin
    filaments and crisp edges at any zoom;
  - interior tests: the main cardioid and the period-2 bulb have closed forms, so skip them;
  - periodicity checking: if z comes back to a point saved every 20 steps, it is inside; stop early.

Double precision runs out at a view width of about 1e-13 of the coordinates (pixels merge); deeper
zooms need perturbation from one high-precision reference orbit (not done here).

  python3 escape_time.py --out escape_time.png
  python3 escape_time.py --kind julia --c -0.123+0.745j --size 1200 --single julia.png
  python3 escape_time.py --selftest                         # 11 checks

Written from Wikipedia's "Plotting algorithms for the Mandelbrot set", "Julia set", "Burning Ship
fractal" and "Newton fractal" articles; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
BAIL = 2.0 ** 16  # large bailout: smooth count and distance estimate settle


def grid(center, width, W, H):
    """Complex plane points for a W x H image; width is the real extent, y points up."""
    h = width * H / W
    x = center.real + (np.arange(W) + 0.5 - W / 2) * width / W
    y = center.imag - (np.arange(H) + 0.5 - H / 2) * h / H
    return x[None, :] + 1j * y[:, None]


def in_cardioid_or_bulb(c):
    """Main cardioid or period-2 bulb (closed-form interior tests)."""
    x, y = c.real, c.imag
    q = (x - 0.25) ** 2 + y * y
    return (q * (q + (x - 0.25)) <= 0.25 * y * y) | ((x + 1) ** 2 + y * y <= 1 / 16)


def escape(c, z0=None, max_iter=500, kind="mandelbrot", bail=BAIL, deriv=True, period_check=False,
           skip_interior=False):
    """Iterate on a complex array. Returns dict with n (escape count, max_iter for inside), nu (smooth
    count, nan inside), de (distance estimate, 0 inside), inside (bool) and iters (total work done).

    kind: mandelbrot (z0 = 0, c = pixel), julia (z0 = pixel, c fixed), ship (Burning Ship, z0 = 0)."""
    shape = np.shape(c if kind != "julia" else z0)
    C = np.broadcast_to(np.asarray(c, complex), shape).ravel().copy()
    Z = np.zeros(C.size, complex) if z0 is None else np.asarray(z0, complex).ravel().copy()
    D = np.zeros(C.size, complex) if kind != "julia" else np.ones(C.size, complex)
    n = np.full(C.size, max_iter, np.int64)
    nu = np.full(C.size, np.nan)
    de = np.zeros(C.size)
    idx = np.arange(C.size)
    if skip_interior and kind == "mandelbrot":
        keep = ~in_cardioid_or_bulb(C)
        idx, Z, C, D = idx[keep], Z[keep], C[keep], D[keep]
    ref = Z.copy()
    iters = 0
    b2 = bail * bail
    err = np.seterr(over="ignore", invalid="ignore")  # dz/dc overflows on the boundary; those pixels stay
    for i in range(max_iter):
        if idx.size == 0:
            break
        iters += idx.size
        if deriv and kind == "mandelbrot":
            D = 2 * Z * D + 1
        elif deriv and kind == "julia":
            D = 2 * Z * D
        if kind == "ship":
            x, y = Z.real, Z.imag
            Z = (x * x - y * y + C.real) + 1j * (np.abs(2 * x * y) + C.imag)
        else:
            Z = Z * Z + C
        r2 = Z.real ** 2 + Z.imag ** 2
        out = r2 > b2
        if out.any():
            o = idx[out]
            n[o] = i + 1
            az = np.sqrt(r2[out])
            nu[o] = i + 2 - np.log(np.log(az)) / math.log(2)
            if deriv and kind != "ship":
                de[o] = 2 * az * np.log(az) / np.maximum(np.abs(D[out]), 1e-300)
        stay = ~out
        if period_check:
            same = np.abs(Z - ref) < 1e-13
            stay &= ~same  # orbit came back: inside, stop iterating it
            if (i + 1) % 20 == 0:
                ref = Z.copy()
        if not stay.all():
            idx, Z, C, D, ref = idx[stay], Z[stay], C[stay], D[stay], ref[stay]
    np.seterr(**err)
    inside = n == max_iter
    return dict(n=n.reshape(shape), nu=nu.reshape(shape), de=de.reshape(shape), inside=inside.reshape(shape),
                iters=iters)


def histogram_hue(n, inside, max_iter):
    """Histogram colouring: fraction of escaped pixels with count <= this pixel's count."""
    counts = np.bincount(n[~inside].ravel(), minlength=max_iter + 1).astype(float)
    cum = np.cumsum(counts) / max(1.0, counts.sum())
    h = cum[np.minimum(n, max_iter)]
    return np.where(inside, np.nan, h)


def iim_julia(c, n_points, seed=0, burn=30):
    """Inverse iteration: z -> +-sqrt(z - c), sign at random. Points gather on the Julia set (but reach
    some parts of it very slowly)."""
    rng = np.random.default_rng(seed)
    z = rng.uniform(-1, 1, 2000) + 1j * rng.uniform(-1, 1, 2000)
    out = []
    steps = burn + -(-n_points // z.size)
    for s in range(steps):
        z = np.sqrt(z - c) * np.where(rng.random(z.size) < 0.5, 1, -1)
        if s >= burn:
            out.append(z)
    return np.concatenate(out)[:n_points]


def newton(z, coeffs, max_iter=60, a=1.0, tol=1e-9):
    """Newton (relaxation a) on polynomial coeffs (highest first). Returns final z and steps to converge
    (max_iter if it never settles)."""
    p = np.poly1d(coeffs)
    dp = p.deriv()
    Z = np.asarray(z, complex).copy()
    steps = np.full(Z.shape, max_iter)
    done = np.zeros(Z.shape, bool)
    for i in range(max_iter):
        with np.errstate(all="ignore"):
            step = a * p(Z) / dp(Z)
        step = np.where(np.isfinite(step), step, 0)
        Z = np.where(done, Z, Z - step)
        fresh = (~done) & (np.abs(step) < tol)
        steps[fresh] = i
        done |= fresh
    return Z, steps


def root_index(Z, roots, tol=1e-6):
    """Index of the root each final z sits on, -1 if none."""
    d = np.abs(np.asarray(Z)[..., None] - np.asarray(roots))
    return np.where(d.min(-1) < tol, d.argmin(-1), -1)


# ---------------------------------------------------------------- colour
def cosine_palette(t, phase=(0.0, 0.1, 0.2), freq=1.0):
    t = np.asarray(t)[..., None]
    return 0.5 + 0.5 * np.cos(2 * math.pi * (freq * t + np.asarray(phase)))


def shade_exterior(res, width, W, scale=0.12, phase=(0.0, 0.1, 0.2), period=24.0):
    """Smooth-count palette darkened near the set by the distance estimate (crisp filaments)."""
    nu = np.nan_to_num(res["nu"], nan=0.0)
    col = cosine_palette(np.sqrt(np.maximum(nu, 0)) / math.sqrt(period), phase)
    px = width / W
    d = np.clip(res["de"] / (scale * px * 8), 0, 1) ** 0.5
    col = col * np.where(res["inside"], 0, d)[..., None]
    col[res["inside"]] = 0.02
    return (np.clip(col, 0, 1) * 255).astype(np.uint8)


def shade_ship(res, period=8.0):
    nu = np.nan_to_num(res["nu"], nan=0.0)
    col = cosine_palette(np.sqrt(np.maximum(nu, 0)) / math.sqrt(period), (0.55, 0.45, 0.3))
    col[res["inside"]] = 0.02
    return (np.clip(col, 0, 1) * 255).astype(np.uint8)


def shade_newton(Z, steps, roots, max_iter):
    k = root_index(Z, roots)
    base = np.array([[0.93, 0.42, 0.32], [0.35, 0.72, 0.62], [0.42, 0.52, 0.93], [0.9, 0.8, 0.4]])
    col = base[np.where(k < 0, 3, k) % 4] * (1 - 0.75 * (np.minimum(steps, 30) / 30.0) ** 0.6)[..., None]
    col[k < 0] = 0.02
    return (np.clip(col, 0, 1) * 255).astype(np.uint8)


def downsample(img, ss):
    h, w = img.shape[0] // ss, img.shape[1] // ss
    return img.reshape(h, ss, w, ss, 3).mean((1, 3)).astype(np.uint8)


VIEWS = {
    "mandelbrot": (-0.65 + 0j, 3.0),
    "julia": (0j, 3.1),
    "ship": (-1.755 - 0.035j, 0.12),
    "newton": (0j, 3.0),
}
RABBIT = -0.123 + 0.745j  # a c in the Mandelbrot set's period-3 bulb (the "Douady rabbit" Julia set)


def panel(kind, size, c=RABBIT, max_iter=500, ss=2):
    cen, w = VIEWS[kind]
    g = grid(cen, w, size * ss, size * ss)
    if kind == "mandelbrot":
        img = shade_exterior(escape(g, max_iter=max_iter, skip_interior=True, period_check=True), w, size * ss)
    elif kind == "julia":
        img = shade_exterior(escape(c, z0=g, max_iter=max_iter, kind="julia"), w, size * ss, phase=(0.55, 0.4, 0.25))
    elif kind == "ship":
        img = shade_ship(escape(g, max_iter=max_iter, kind="ship", deriv=False))[::-1]  # drawn flipped
    else:
        roots = np.roots([1, 0, 0, -1])
        Z, st = newton(g, [1, 0, 0, -1])
        img = shade_newton(Z, st, roots, 60)
    return downsample(np.ascontiguousarray(img), ss)


def render(out, seed=0, size=230, max_iter=500):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    pan = [20 + i * 245 for i in range(4)]
    top = 40
    for x, kind in zip(pan, ("mandelbrot", "julia", "ship", "newton")):
        im.paste(Image.fromarray(panel(kind, size, max_iter=max_iter)), (x, top))
    dr = ImageDraw.Draw(im)
    labels = ("Mandelbrot: smooth count + distance", "Julia c = -0.123 + 0.745i",
              "Burning Ship (y flipped)", "Newton basins of z^3 - 1")
    for x, s in zip(pan, labels):
        dr.text((x, 284), s, fill=(200, 200, 210))
    dr.text((20, 14), "Escape-time fractals", fill=(150, 150, 165))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def components(mask):
    """Number of 8-connected components and the size of the largest (simple flood fill)."""
    lab = np.zeros(mask.shape, np.int32)
    H, W = mask.shape
    k, sizes = 0, []
    for j0, i0 in zip(*np.nonzero(mask)):
        if lab[j0, i0]:
            continue
        k += 1
        stack, cnt = [(j0, i0)], 0
        lab[j0, i0] = k
        while stack:
            j, i = stack.pop()
            cnt += 1
            for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                a, b = j + dj, i + di
                if 0 <= a < H and 0 <= b < W and mask[a, b] and not lab[a, b]:
                    lab[a, b] = k
                    stack.append((a, b))
        sizes.append(cnt)
    return k, max(sizes) if sizes else 0


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 known points
    inside_c = [0, -1, -2, 1j, -0.75, -0.123 + 0.745j, 0.25, -1.75]
    outside_c = [0.26, 1, -2.01, 0.5 + 0.5j, 1j + 0.05, -0.75 + 0.1j]
    r_in = escape(np.array(inside_c, complex), max_iter=5000)
    r_out = escape(np.array(outside_c, complex), max_iter=5000)
    ok = r_in["inside"].all() and not r_out["inside"].any()
    check("known points: 0, -1, -2, i, -0.75, the rabbit c, 0.25 (cusp), -1.75 stay; 0.26, 1, -2.01, "
          "0.5 + 0.5i, 0.05 + i, -0.75 + 0.1i escape", ok,
          f"escape counts {r_out['n'].tolist()} (5000-step limit)")

    # 2 smooth count: no bands, independent of the bailout
    ray = 0.3 + np.linspace(0.0, 1.5, 4000) * 1j + 0.2
    a = escape(ray, max_iter=2000, bail=2.0 ** 8)
    b = escape(ray, max_iter=2000, bail=2.0 ** 16)
    ok_pts = ~a["inside"] & ~b["inside"]
    jump_n = float(np.abs(np.diff(b["n"][ok_pts])).max())
    jump_nu = float(np.abs(np.diff(b["nu"][ok_pts])).max())
    shift = b["nu"][ok_pts] - a["nu"][ok_pts]
    spread = float(shift.max() - shift.min())
    ok = jump_nu < 0.25 and jump_n >= 1 and spread < 0.02
    check("smooth count nu = n + 1 - log2(log|z|): steps between neighbours shrink, and changing the "
          "bailout only shifts nu by a constant", ok,
          f"largest neighbour step {jump_n:.0f} (integer) vs {jump_nu:.3f} (smooth); bailout 2^8 -> 2^16 shift "
          f"{shift.mean():.3f} +- {spread / 2:.4f} (our measurement)")

    # 3 distance estimate brackets the true distance
    rng = np.random.default_rng(3)
    z = (1 + rng.uniform(0.001, 1.0, 3000)) * np.exp(2j * np.pi * rng.random(3000))
    b0 = escape(0j, z0=z, max_iter=200, kind="julia")["de"]
    near0 = np.abs(z) - 1 < 0.25
    r0 = ((np.abs(z) - 1) / b0)[near0]  # c = 0: filled Julia set is the unit disc
    z = rng.uniform(-3, 3, 3000) + 1j * rng.uniform(-3, 3, 3000)
    z = z[np.abs(z.imag) > 1e-3]
    true2 = np.hypot(np.maximum(np.abs(z.real) - 2, 0), z.imag)  # c = -2: the segment [-2, 2]
    b2 = escape(-2 + 0j, z0=z, max_iter=200, kind="julia")["de"]
    r2 = (true2 / b2)[true2 < 0.25]  # the b/4 bound holds near the set; far out it loosens
    W = 1200  # Mandelbrot: a membership grid misses thin filaments, so its distance is only an upper bound
    g = grid(-0.5 + 0j, 3.0, W, W)
    M = escape(g, max_iter=1500, deriv=False, skip_interior=True)["inside"]
    pts = g[~M][::997]
    near = escape(pts, max_iter=1500)
    keep = ~near["inside"]
    pts, bm = pts[keep], near["de"][keep]
    inside_pts = g[M]
    grid_d = np.array([np.abs(inside_pts - q).min() for q in pts])
    ok = (r0.min() >= 0.25 and r0.max() <= 1 and r2.min() >= 0.24 and r2.max() <= 1
          and np.all(bm / 4 <= grid_d + 3.0 / W))
    check("distance estimate b = 2|z| log|z| / |dz|: exact distance between b/4 and b (Julia c = 0 disc, "
          "c = -2 segment, points within 0.25); Mandelbrot b/4 never above the grid distance", ok,
          f"true/b {r0.min():.3f}..{r0.max():.3f} (disc), {r2.min():.3f}..{r2.max():.3f} (segment, 0.24 allows finite-iteration error); "
          f"{len(pts)} Mandelbrot points")

    # 4 interior tests and periodicity checking
    rng = np.random.default_rng(1)
    c = rng.uniform(-2.0, 0.5, 200_000) + 1j * rng.uniform(-1.2, 1.2, 200_000)
    flag = in_cardioid_or_bulb(c)
    plain = escape(c, max_iter=2000, deriv=False)
    fast = escape(c, max_iter=2000, deriv=False, skip_interior=True, period_check=True)
    share = flag.sum() / plain["inside"].sum()
    ok = (plain["inside"][flag].all() and np.array_equal(plain["inside"], fast["inside"])
          and fast["iters"] < 0.2 * plain["iters"])
    check("cardioid/bulb test and periodicity checking: same set, far fewer iterations", ok,
          f"closed forms catch {share:.1%} of inside points; work {fast['iters'] / plain['iters']:.1%} of plain "
          "(our measurement)")

    # 5 Julia sets: connected for c in M, dust outside
    g = grid(0j, 3.2, 300, 300)
    ins, outs = [-0.123 + 0.745j, -1.0, 0.2 + 0.3j], [0.5 + 0.5j, -0.8 + 0.4j, -1.3 + 0.1j]
    member = escape(np.array(ins + outs), max_iter=20000, deriv=False)["inside"]
    stats = []
    for cj in ins:
        m = escape(cj, z0=g, max_iter=800, kind="julia", deriv=False)["inside"]
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)  # close pinch points
        k, big = components(m)
        stats.append(big / max(1, m.sum()))
    dust = [escape(cj, z0=g, max_iter=800, kind="julia", deriv=False)["inside"].mean() for cj in outs]
    ok = member[:3].all() and not member[3:].any() and min(stats) > 0.97 and max(dust) < 0.001
    check("filled Julia sets: one piece for c in the Mandelbrot set, nothing left for c outside", ok,
          "largest piece holds " + ", ".join(f"{v:.3f}" for v in stats) + " of inside pixels "
          f"(after a 1-pixel dilation, since pinch points split a pixel grid); outside c leave {max(dust):.4f} of pixels")

    # 6 inverse iteration lands on the Julia set boundary
    cj = -0.123 + 0.745j
    P = iim_julia(cj, 20000, seed=2)
    n = 400
    gg = grid(0j, 3.2, n, n)
    m = escape(cj, z0=gg, max_iter=800, kind="julia", deriv=False)["inside"]
    i = np.clip(((P.real + 1.6) / 3.2 * n).astype(int), 2, n - 3)
    j = np.clip(((1.6 - P.imag) / 3.2 * n).astype(int), 2, n - 3)
    both = np.mean([m[jj - 2:jj + 3, ii - 2:ii + 3].any() and (~m[jj - 2:jj + 3, ii - 2:ii + 3]).any()
                    for jj, ii in zip(j, i)])
    fwd = np.abs((P[1:] ** 2 + cj) - P[:-1])  # forward map undoes the step
    check("inverse iteration z -> +-sqrt(z - c) puts points on the edge of the filled Julia set",
          both > 0.97, f"{both:.1%} of 20000 points have inside and outside pixels within 2 pixels")

    # 7 Burning Ship
    g = grid(-0.5 + 0j, 3.6, 360, 360)
    ship = escape(g, max_iter=300, kind="ship", deriv=False)["inside"]
    mand = escape(g, max_iter=300, deriv=False)["inside"]
    mand_sym = np.array_equal(mand, mand[::-1])
    ship_asym = float((ship != ship[::-1]).mean())
    xs = np.linspace(-2.2, 0.5, 2701)
    real_ship = escape(xs + 0j, max_iter=2000, kind="ship", deriv=False)["inside"]
    real_mand = escape(xs + 0j, max_iter=2000, deriv=False)["inside"]
    ok = mand_sym and ship_asym > 0.05 and np.array_equal(real_ship, real_mand)
    check("Burning Ship: not mirror-symmetric like the Mandelbrot set, same slice on the real axis "
          "[-2, 0.25]", ok, f"{ship_asym:.1%} of pixels differ from the mirror image; real slice "
          f"{xs[real_ship].min():.3f}..{xs[real_ship].max():.3f}")

    # 8 Newton basins of z^3 - 1
    g = grid(0j, 3.0, 300, 300)
    Z, st = newton(g, [1, 0, 0, -1])
    roots = np.roots([1, 0, 0, -1])
    k = root_index(Z, roots)
    disc = np.abs(g) < 1.45  # a disc keeps the 3-fold symmetry that a square frame breaks
    cnt = np.bincount(k[disc & (k >= 0)], minlength=3) / disc.sum()
    edge = (k != np.roll(k, 1, 0)) | (k != np.roll(k, 1, 1))
    edge[0, :] = edge[:, 0] = False
    jj, ii = np.nonzero(edge[3:-3, 3:-3])
    three = np.mean([len(set(k[a:a + 7, b:b + 7].ravel()) - {-1}) == 3 for a, b in zip(jj, ii)])
    ok = (k >= 0).mean() > 0.999 and np.ptp(cnt) < 0.01 and three > 0.9
    check("Newton on z^3 - 1: three equal basins; where two basins meet, the third is next to them",
          ok, f"basin shares {np.round(cnt, 4).tolist()}; {three:.1%} of boundary pixels see all three "
              "within 3 pixels (our measurement)")

    # 9 Newton can fail: z^3 - 2z + 2 has a 0 -> 1 -> 0 cycle
    Z0, _ = newton(np.array([0j]), [1, 0, -2, 2], max_iter=1)
    Z1, _ = newton(np.array([1 + 0j]), [1, 0, -2, 2], max_iter=1)
    g = grid(0j, 0.4, 200, 200)
    Z, st = newton(g, [1, 0, -2, 2], max_iter=200)
    k = root_index(Z, np.roots([1, 0, -2, 2]))
    stuck = float((k < 0).mean())
    ok = abs(Z0[0] - 1) < 1e-12 and abs(Z1[0]) < 1e-12 and stuck > 0.2
    check("Newton on z^3 - 2z + 2: 0 -> 1 -> 0 cycle, and an open set around 0 never reaches a root",
          ok, f"{stuck:.1%} of a 0.4-wide square around 0 still not at a root after 200 steps")

    # 10 histogram colouring spreads the palette whatever the limit
    g = grid(-0.65 + 0j, 3.0, 400, 400)
    hs = []
    for mi in (200, 2000):
        r = escape(g, max_iter=mi, deriv=False)
        hs.append(histogram_hue(r["n"], r["inside"], mi))
    both_out = np.isfinite(hs[0]) & np.isfinite(hs[1])
    diff = float(np.abs(hs[0][both_out] - hs[1][both_out]).mean())
    q = np.nanpercentile(hs[1], [25, 50, 75])
    ok = diff < 0.02 and abs(q[1] - 0.5) < 0.15
    check("histogram colouring: hue barely moves when the iteration limit goes 200 -> 2000; quartiles "
          "spread out", ok, f"mean hue change {diff:.4f}; quartiles {np.round(q, 2).tolist()}")

    # 11 render
    a_ = render(f"{tmp}/et_a.png", size=230, max_iter=300)
    b_ = render(f"{tmp}/et_b.png", size=230, max_iter=300)
    A_, B_ = np.asarray(a_, float), np.asarray(b_, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="escape_time.png")
    ap.add_argument("--kind", choices=list(VIEWS), default="mandelbrot")
    ap.add_argument("--c", type=complex, default=RABBIT, help="Julia parameter")
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--max-iter", type=int, default=500)
    ap.add_argument("--single", help="write one square panel of --kind here")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, max_iter=a.max_iter)
    print(f"wrote {a.out}")
    if a.single:
        Image.fromarray(panel(a.kind, a.size, c=a.c, max_iter=a.max_iter)).save(a.single)
        print(f"wrote {a.single}")


if __name__ == "__main__":
    main()
