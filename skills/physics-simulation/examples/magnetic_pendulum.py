#!/usr/bin/env python3
"""Magnetic pendulum: a bob swings over three magnets and stops over one of them; colour each start by the
magnet it ends at and the basins come out with fractal borders.

    x'' = -w^2 x - a x' - sum_i (x - x_i) / D_i^3,    D_i = sqrt((x - x_i)^2 + (y - y_i)^2 + d^2)

(the same for y). The tip is pulled back to the centre (spring / small-angle gravity), loses speed to
friction and is pulled toward each magnet with an inverse-square force, d being the height of the bob
above the magnet plane. Parameters from Wagemakers et al., "Basins of Attraction: A Dynamical Zoo"
(arXiv 2504.01580, Fig. 7): a = 0.2, w = 0.5, d = 0.3, magnets at (1, 0), (-1/2, +-sqrt(3)/2). The HMC
report on the same system (Mathematica NDSolve, t up to 100) colours each start by the nearest magnet at
the end; the Yale fractal-geometry lab page says the boundary has the Wada property (every boundary point
of two basins is also on the boundary of the third).

  python3 magnetic_pendulum.py --out magnetic_pendulum.png       # render + 12 checks (exit 1 on failure)
  python3 magnetic_pendulum.py --single basins.png --size 900     # one large basin map

Written from those descriptions; no code copied (the paper's companion code is MIT but was not opened).
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
ALPHA, OMEGA, D = 0.2, 0.5, 0.3
MAGNETS = np.array([[1.0, 0.0], [-0.5, math.sqrt(3) / 2], [-0.5, -math.sqrt(3) / 2]])
COLOURS = np.array([(230, 90, 80), (240, 200, 90), (80, 150, 230)], float)


# ---------------------------------------------------------------- dynamics
def accel(p, v, alpha=ALPHA, omega=OMEGA, d=D, mags=MAGNETS):
    """p, v: (n, 2). Returns the acceleration (n, 2)."""
    a = -omega ** 2 * p - alpha * v
    for mx, my in mags:
        dx, dy = p[:, 0] - mx, p[:, 1] - my
        inv = (dx * dx + dy * dy + d * d) ** -1.5
        a[:, 0] -= dx * inv
        a[:, 1] -= dy * inv
    return a


def rk4(p, v, dt, **k):
    a1 = accel(p, v, **k)
    p2, v2 = p + 0.5 * dt * v, v + 0.5 * dt * a1
    a2 = accel(p2, v2, **k)
    p3, v3 = p + 0.5 * dt * v2, v + 0.5 * dt * a2
    a3 = accel(p3, v3, **k)
    p4, v4 = p + dt * v3, v + dt * a3
    a4 = accel(p4, v4, **k)
    return (p + dt / 6 * (v + 2 * v2 + 2 * v3 + v4), v + dt / 6 * (a1 + 2 * a2 + 2 * a3 + a4))


def energy(p, v, omega=OMEGA, d=D, mags=MAGNETS):
    E = 0.5 * (v ** 2).sum(-1) + 0.5 * omega ** 2 * (p ** 2).sum(-1)
    for mx, my in mags:
        E -= 1.0 / np.sqrt((p[..., 0] - mx) ** 2 + (p[..., 1] - my) ** 2 + d * d)
    return E


def path(p0, v0, T, dt, **k):
    p, v = np.array([p0], float), np.array([v0], float)
    n = int(round(T / dt))
    P = np.empty((n + 1, 2))
    V = np.empty((n + 1, 2))
    P[0], V[0] = p[0], v[0]
    for i in range(n):
        p, v = rk4(p, v, dt, **k)
        P[i + 1], V[i + 1] = p[0], v[0]
    return P, V


def rest_points(**k):
    """Equilibria near each magnet by Newton's method on the static force."""
    out = []
    for m in k.get("mags", MAGNETS):
        p = np.array(m, float) * 0.9
        for _ in range(60):
            f = accel(p[None], np.zeros((1, 2)), **k)[0]
            J = np.empty((2, 2))
            h = 1e-6
            for j in range(2):
                e = np.zeros(2)
                e[j] = h
                J[:, j] = (accel((p + e)[None], np.zeros((1, 2)), **k)[0] - accel((p - e)[None], np.zeros((1, 2)), **k)[0]) / (2 * h)
            p = p - np.linalg.solve(J, f)
        out.append(p)
    return np.array(out)


def basins(starts, T=80.0, dt=0.03, tol=0.05, **k):
    """Release every start from rest; return (magnet index or -1, settle time). A start counts as settled once it
    is within tol of a rest point with speed below tol, and stops being integrated."""
    rp = rest_points(**k)
    n = len(starts)
    p = np.array(starts, float)
    v = np.zeros_like(p)
    idx = np.arange(n)
    who = np.full(n, -1)
    when = np.full(n, np.nan)
    t = 0.0
    for _ in range(int(round(T / dt))):
        p, v = rk4(p, v, dt, **k)
        t += dt
        dist = np.linalg.norm(p[:, None, :] - rp[None], axis=-1)
        near = dist.argmin(1)
        done = (dist.min(1) < tol) & (np.linalg.norm(v, axis=1) < tol)
        if done.any():
            who[idx[done]] = near[done]
            when[idx[done]] = t
            keep = ~done
            p, v, idx = p[keep], v[keep], idx[keep]
            if len(idx) == 0:
                break
    return who, when


def grid(cx, cy, half, n):
    xs = cx + np.linspace(-half, half, n)
    ys = cy + np.linspace(half, -half, n)
    X, Y = np.meshgrid(xs, ys)
    return np.stack([X.ravel(), Y.ravel()], -1)


# ---------------------------------------------------------------- drawing
def basin_image(who, when, n, shade=True):
    w = who.reshape(n, n)
    rgb = np.zeros((n, n, 3)) + np.array(BG, float)
    ok = w >= 0
    rgb[ok] = COLOURS[w[ok]]
    if shade:
        t = when.reshape(n, n)
        f = np.where(ok, 1.0 - 0.55 * np.clip((np.nan_to_num(t) - 5) / 40, 0, 1), 1.0)
        rgb = rgb * f[..., None] + np.array(BG, float) * (1 - f[..., None])
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def to_px(p, cx, cy, half, size, ox, oy):
    return (ox + (p[0] - cx + half) / (2 * half) * (size - 1), oy + (cy + half - p[1]) / (2 * half) * (size - 1))


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Magnetic pendulum: three magnets, damping 0.2, spring 0.5^2, height 0.3; colour = magnet it stops over",
            fill=(200, 200, 210))
    half = 2.0
    who, when = basins(grid(0, 0, half, size))
    im.paste(basin_image(who, when, size), (20, 40))
    for m in MAGNETS:
        x, y = to_px(m, 0, 0, half, size, 20, 40)
        dr.ellipse([x - 3, y - 3, x + 3, y + 3], outline=(250, 250, 250))
    dr.text((20, 284), "basins over [-2, 2]^2, darker = slower", fill=(180, 180, 190))

    t = np.nan_to_num(when.reshape(size, size), nan=80.0)
    v = np.clip(t / np.percentile(t, 99), 0, 1) ** 0.7
    g = (np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array((235, 235, 240), float)[None, None] * v[..., None])
    im.paste(Image.fromarray(g.astype(np.uint8)), (265, 40))
    dr.text((265, 284), "time to settle (brighter = longer)", fill=(180, 180, 190))

    # zoom into the 29-pixel window of the basin map with the most colour changes between neighbours
    wmap = who.reshape(size, size)
    edges = (wmap[1:, :-1] != wmap[:-1, :-1]).astype(int) + (wmap[:-1, 1:] != wmap[:-1, :-1])
    best, bc = -1, (0, 0)
    for r0 in range(0, size - 30, 4):
        for c0 in range(0, size - 30, 4):
            e = int(edges[r0:r0 + 29, c0:c0 + 29].sum())
            if e > best:
                best, bc = e, (r0 + 14, c0 + 14)
    step = 2 * half / (size - 1)
    cx, cy, zh = -half + bc[1] * step, half - bc[0] * step, 14 * step
    zw, zt = basins(grid(cx, cy, zh, size))
    im.paste(basin_image(zw, zt, size, shade=False), (510, 40))
    dr.text((510, 284), f"zoom x{half / zh:.0f} at ({cx:.2f}, {cy:.2f})", fill=(180, 180, 190))
    bx0, by0 = to_px((cx - zh, cy + zh), 0, 0, half, size, 20, 40)
    bx1, by1 = to_px((cx + zh, cy - zh), 0, 0, half, size, 20, 40)
    dr.rectangle([bx0, by0, bx1, by1], outline=(250, 250, 250))

    small = basin_image(who, when, size, shade=False)
    small = Image.blend(small, Image.new("RGB", small.size, BG), 0.72)
    im.paste(small, (755, 40))
    for k, s0 in enumerate([(1.8, 1.6), (-1.9, -0.4), (0.3, -1.9)]):
        P, _ = path(s0, (0, 0), 40, 0.01)
        pts = [to_px(q, 0, 0, half, size, 755, 40) for q in P[::3]]
        end = int(np.linalg.norm(rest_points()[None] - P[-1][None], axis=-1).argmin())
        dr.line(pts, fill=tuple(int(c) for c in COLOURS[end]), width=1)
        dr.ellipse([pts[0][0] - 2, pts[0][1] - 2, pts[0][0] + 2, pts[0][1] + 2], fill=(250, 250, 250))
    dr.text((755, 284), "three released bobs, 40 s each", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- checks
def run_checks(out):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rp = rest_points()
    f = accel(rp, np.zeros_like(rp))
    lam = []
    for p in rp:
        J = np.zeros((4, 4))
        J[0, 2] = J[1, 3] = 1
        h = 1e-6
        for j in range(2):
            e = np.zeros(2)
            e[j] = h
            J[2:, j] = (accel((p + e)[None], np.zeros((1, 2)))[0] - accel((p - e)[None], np.zeros((1, 2)))[0]) / (2 * h)
        J[2, 2] = J[3, 3] = -ALPHA
        lam.append(np.linalg.eigvals(J).real.max())
    check("one stable rest point near each magnet, pulled toward the centre by the spring",
          np.abs(f).max() < 1e-12 and max(lam) < 0 and all(np.linalg.norm(rp, axis=1) < 1),
          f"|force| {np.abs(f).max():.1e}, rest radius {np.linalg.norm(rp[0]):.4f} (magnet at 1), largest real part {max(lam):.3f}")

    P, V = path((1.7, 1.3), (0, 0), 30, 0.002, alpha=0.0)
    E = energy(P, V)
    drift = float(np.abs(E - E[0]).max())
    check("without friction the energy |v|^2/2 + w^2 |x|^2/2 - sum 1/D_i is conserved", drift < 1e-7, f"drift {drift:.1e} over 30 s at dt 0.002")

    P, V = path((1.7, 1.3), (0, 0), 30, 0.005)
    E = energy(P, V)
    dE = np.diff(E)
    pred = -ALPHA * 0.5 * ((V[1:] ** 2).sum(1) + (V[:-1] ** 2).sum(1)) * 0.005
    check("with friction the energy only falls, at rate a |v|^2",
          dE.max() <= 1e-12 and np.abs(dE - pred).max() < 1e-4 * np.abs(dE).max() + 1e-9,
          f"largest step change {dE.max():.1e}, worst mismatch with -a |v|^2 dt {np.abs(dE - pred).max():.1e}")

    s0 = path((1.2, 0.9), (0, 0), 1.0, 0.001)
    p0, v0 = s0[0][-1], s0[1][-1]
    ref = path(p0, v0, 1.0, 0.0002)[0][-1]
    dts = [0.02, 0.01, 0.005, 0.0025]
    errs = [float(np.abs(path(p0, v0, 1.0, d)[0][-1] - ref).max()) for d in dts]
    order = float(np.polyfit(np.log(dts), np.log(errs), 1)[0])
    check("RK4 error falls as dt^4", 3.7 < order < 4.3, f"fitted order {order:.2f} over dt 0.02..0.0025")

    n = 120
    who, when = basins(grid(0, 0, 2.0, n))
    frac = np.bincount(who[who >= 0], minlength=3) / who.size
    check("every start from rest within [-2, 2]^2 stops over a magnet", (who >= 0).all() and np.nanmax(when) < 80,
          f"{(who >= 0).sum()} / {who.size} settled, slowest {np.nanmax(when):.1f} s")
    check("the three basins are equally big (3-fold symmetry)", np.abs(frac - 1 / 3).max() < 0.02,
          f"fractions {frac[0]:.3f} {frac[1]:.3f} {frac[2]:.3f}")

    rng = np.random.default_rng(5)
    pts = rng.uniform(-2, 2, (3000, 2))
    c, s = math.cos(2 * math.pi / 3), math.sin(2 * math.pi / 3)
    rot = pts @ np.array([[c, s], [-s, c]])
    a, _ = basins(pts)
    b, _ = basins(rot)
    m, _ = basins(pts * np.array([1, -1]))
    agree_r = float(((a + 1) % 3 == b).mean())
    swap = np.array([0, 2, 1])
    agree_m = float((swap[a] == m).mean())
    check("turning a start by 120 degrees turns its magnet; mirroring in the x axis swaps magnets 2 and 3",
          agree_r > 0.97 and agree_m > 0.97, f"{agree_r * 100:.1f}% and {agree_m * 100:.1f}% of 3000 random starts agree")

    w = who.reshape(n, n)
    sample = rng.choice(n * n, 400, replace=False)
    starts = grid(0, 0, 2.0, n)[sample]
    P0 = np.array(starts, float)
    V0 = np.zeros_like(P0)
    for _ in range(int(round(120 / 0.03))):
        P0, V0 = rk4(P0, V0, 0.03)
    final = np.linalg.norm(P0[:, None, :] - rp[None], axis=-1).argmin(1)
    check("the stopping rule (within 0.05 of a rest point, speed under 0.05) gives the same magnet as running on to 120 s",
          np.array_equal(final, who[sample]), f"{(final == who[sample]).sum()} / 400 agree")

    epss = [0.04, 0.02, 0.01, 0.005, 0.0025, 0.00125]
    rng_u = np.random.default_rng(11)
    base = rng_u.uniform(-2, 2, (4000, 2))
    wb, _ = basins(base)
    fe = []
    for e in epss:
        ang = rng_u.uniform(0, 2 * math.pi, len(base))
        w1, _ = basins(base + e * np.stack([np.cos(ang), np.sin(ang)], -1))
        fe.append(float((w1 != wb).mean()))
    slope, icpt = np.polyfit(np.log(epss), np.log(fe), 1)
    resid = np.log(fe) - (slope * np.log(epss) + icpt)
    r2 = 1 - resid.var() / np.log(fe).var()
    dim = 2 - slope
    check("uncertainty exponent: the share of starts whose magnet changes under a nudge eps falls as a power of eps",
          r2 > 0.95 and 0.2 < slope < 1.0 and dim > 1.0,
          f"exponent {slope:.3f} (R^2 {r2:.3f}), boundary dimension 2 - exponent = {dim:.3f} (our measurement, 4000 starts)")

    pairs = np.argwhere(w[:, :-1] != w[:, 1:])
    rng2 = np.random.default_rng(9)
    pick = pairs[rng2.choice(len(pairs), size=min(80, len(pairs)), replace=False)]
    xs = np.linspace(-2, 2, n)
    ys = np.linspace(2, -2, n)
    found = 0
    for (r_, c_) in pick:
        lo = np.array([xs[c_], ys[r_]])
        hi = np.array([xs[c_ + 1], ys[r_]])
        ca, cb = w[r_, c_], w[r_, c_ + 1]
        third = ({0, 1, 2} - {ca, cb}).pop()
        hit = False
        for _ in range(8):
            seg = lo[None] + np.linspace(0, 1, 17)[:, None] * (hi - lo)[None]
            ws, _ = basins(seg)
            if (ws == third).any():
                hit = True
                break
            k = int(np.nonzero(ws != ws[0])[0][0])
            lo, hi = seg[k - 1], seg[k]
        found += hit
    check("Wada test: between two neighbouring starts with different magnets, zooming in finds the third magnet",
          found >= 0.9 * len(pick), f"third basin found on {found} / {len(pick)} segments within 8 zooms of 16x (our measurement)")

    rp2 = rest_points(d=0.6)
    check("raising the bob (d 0.3 -> 0.6) weakens the magnets: rest points move toward the centre",
          np.linalg.norm(rp2[0]) < np.linalg.norm(rp[0]), f"rest radius {np.linalg.norm(rp[0]):.4f} -> {np.linalg.norm(rp2[0]):.4f}")

    A = np.asarray(render(out), float)
    B = np.asarray(render("/tmp/mp_b.png"), float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="magnetic_pendulum.png")
    ap.add_argument("--single", help="write one large basin map here")
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true", help="same as a normal run: render and check")
    a = ap.parse_args()
    if a.single:
        who, when = basins(grid(0, 0, 2.0, a.size))
        basin_image(who, when, a.size).save(a.single)
        print(f"wrote {a.single}")
        return
    ok = run_checks(a.out)
    print(f"wrote {a.out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
