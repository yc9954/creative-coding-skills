#!/usr/bin/env python3
"""Lorenz attractor: a continuous chaotic flow, drawn as a density, a twin test, a return map and a sweep.

    dx/dt = sigma (y - x),   dy/dt = x (rho - z) - y,   dz/dt = x y - beta z

Lorenz's values sigma = 10, rho = 28, beta = 8/3 give the butterfly. Unlike the Clifford / De Jong maps in
strange_attractor.py this is a flow: integrate it (RK4 here; the forward Euler step that many demos use
drifts), throw away the transient, then plot points or lines.

Facts the self-test checks, from the notes listed in references/sources.md:
  - equilibria: the origin, and C+- = (+-sqrt(beta (rho - 1)), +-sqrt(beta (rho - 1)), rho - 1) for rho > 1;
  - C+- lose stability in a Hopf bifurcation at rho_H = sigma (sigma + beta + 3) / (sigma - beta - 1),
    470/19 = 24.74 for Lorenz's sigma and beta;
  - the divergence of the flow is -(sigma + 1 + beta) everywhere, so every volume shrinks by
    exp(-(sigma + 1 + beta) t);
  - the equations are unchanged by (x, y, z) -> (-x, -y, z);
  - the Lyapunov (Kaplan-Yorke) dimension is 2.06 +- 0.01;
  - Lorenz plotted each maximum of z against the previous one and got a curve like the tent map.

  python3 lorenz.py --out lorenz.png
  python3 lorenz.py --single butterfly.png --rho 28     # one large density render
  python3 lorenz.py --selftest                            # 12 checks

Written from those notes; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
SIGMA, RHO, BETA = 10.0, 28.0, 8.0 / 3.0


# ---------------------------------------------------------------- the flow
def field(s, sigma=SIGMA, rho=RHO, beta=BETA):
    """Lorenz vector field; s has shape (..., 3); rho may broadcast against s[..., 0]."""
    x, y, z = s[..., 0], s[..., 1], s[..., 2]
    return np.stack([sigma * (y - x), x * (rho - z) - y, x * y - beta * z], axis=-1)


def rk4(s, dt, **p):
    k1 = field(s, **p)
    k2 = field(s + 0.5 * dt * k1, **p)
    k3 = field(s + 0.5 * dt * k2, **p)
    k4 = field(s + dt * k3, **p)
    return s + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)


def trajectory(s0, dt, n, **p):
    s = np.array(s0, float)
    out = np.empty((n + 1,) + s.shape)
    out[0] = s
    for i in range(n):
        s = rk4(s, dt, **p)
        out[i + 1] = s
    return out


def jacobian(s, sigma=SIGMA, rho=RHO, beta=BETA):
    x, y, z = s
    return np.array([[-sigma, sigma, 0.0], [rho - z, -1.0, -x], [y, x, -beta]])


def equilibria(sigma=SIGMA, rho=RHO, beta=BETA):
    pts = [np.zeros(3)]
    if rho > 1:
        q = math.sqrt(beta * (rho - 1))
        pts += [np.array([q, q, rho - 1]), np.array([-q, -q, rho - 1])]
    return pts


def hopf_rho(sigma=SIGMA, beta=BETA):
    return sigma * (sigma + beta + 3) / (sigma - beta - 1)


def max_real_eig_at_c(rho, sigma=SIGMA, beta=BETA):
    c = equilibria(sigma, rho, beta)[1]
    return float(np.linalg.eigvals(jacobian(c, sigma, rho, beta)).real.max())


# ---------------------------------------------------------------- tangent dynamics
def rk4_tangent(s, V, dt, **p):
    """One RK4 step of the flow together with dV/dt = J(s) V (V's columns are tangent vectors)."""
    def g(s_, V_):
        return field(s_, **p), jacobian(s_, **p) @ V_
    a1, b1 = g(s, V)
    a2, b2 = g(s + 0.5 * dt * a1, V + 0.5 * dt * b1)
    a3, b3 = g(s + 0.5 * dt * a2, V + 0.5 * dt * b2)
    a4, b4 = g(s + dt * a3, V + dt * b3)
    return s + dt / 6 * (a1 + 2 * a2 + 2 * a3 + a4), V + dt / 6 * (b1 + 2 * b2 + 2 * b3 + b4)


def lyapunov_spectrum(s0=(1.0, 1.0, 20.0), dt=0.01, transient=1000, steps=30000, **p):
    """Benettin's method: carry three tangent vectors, re-orthonormalise with QR every step, average log |R_ii|."""
    s = np.array(s0, float)
    for _ in range(transient):
        s = rk4(s, dt, **p)
    V = np.eye(3)
    acc = np.zeros(3)
    for _ in range(steps):
        s, V = rk4_tangent(s, V, dt, **p)
        V, R = np.linalg.qr(V)
        d = np.diag(R)
        acc += np.log(np.abs(d))
        V = V * np.sign(d)
    return acc / (steps * dt)


def kaplan_yorke(lams):
    lams = sorted(lams, reverse=True)
    total, j = 0.0, 0
    while j < len(lams) and total + lams[j] >= 0:
        total += lams[j]
        j += 1
    return j + total / abs(lams[j]) if j < len(lams) else float(j)


# ---------------------------------------------------------------- return map
def z_maxima(traj):
    """Local maxima of z along a sampled trajectory, refined with a parabola through three samples.
    Returns (z values, sign of x at each maximum)."""
    z = traj[:, 2]
    i = np.nonzero((z[1:-1] > z[:-2]) & (z[1:-1] >= z[2:]))[0] + 1
    a, b, c = z[i - 1], z[i], z[i + 1]
    den = a - 2 * b + c
    off = np.where(den != 0, 0.5 * (a - c) / np.where(den != 0, den, 1), 0.0)
    zmax = b - 0.25 * (a - c) * off
    return zmax, np.sign(traj[i, 0])


def sweep_maxima(rhos, dt=0.005, transient=6000, steps=8000, seed=0):
    """Integrate one trajectory per rho in parallel and collect the maxima of z / rho after a transient."""
    rng = np.random.default_rng(seed)
    rhos = np.asarray(rhos, float)
    s = np.stack([rng.uniform(-1, 1, len(rhos)), rng.uniform(-1, 1, len(rhos)), rhos * 0.5], -1)
    for _ in range(transient):
        s = rk4(s, dt, rho=rhos)
    zs = np.empty((steps, len(rhos)))
    for k in range(steps):
        s = rk4(s, dt, rho=rhos)
        zs[k] = s[:, 2]
    mid = zs[1:-1]
    peak = (mid > zs[:-2]) & (mid >= zs[2:])
    return [mid[peak[:, j], j] / rhos[j] for j in range(len(rhos))]


# ---------------------------------------------------------------- drawing
def tone(counts, colour):
    ref = np.percentile(counts[counts > 0], 99.5) if (counts > 0).any() else 1.0
    v = np.clip(counts / ref, 0, 1) ** 0.45
    rgb = np.array(BG, float)[None, None, :] * (1 - v[..., None]) + np.array(colour, float)[None, None, :] * v[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def density_xz(size, rho=RHO, n_starts=3000, steps=1500, dt=0.005, seed=0, colour=(245, 180, 90)):
    rng = np.random.default_rng(seed)
    s = np.stack([rng.uniform(-15, 15, n_starts), rng.uniform(-15, 15, n_starts), rng.uniform(5, 45, n_starts)], -1)
    for _ in range(600):
        s = rk4(s, dt, rho=rho)
    H = np.zeros((size, size))
    span = 0.82 * rho
    zlo, zhi = -0.02 * rho, 1.9 * rho
    for _ in range(steps):
        s = rk4(s, dt, rho=rho)
        px = ((s[:, 0] + span) / (2 * span) * (size - 1)).astype(int)
        py = ((zhi - s[:, 2]) / (zhi - zlo) * (size - 1)).astype(int)
        ok = (px >= 0) & (px < size) & (py >= 0) & (py < size)
        np.add.at(H, (py[ok], px[ok]), 1)
    return tone(H, colour)


def render(out, size=230):
    W, Hh = 1000, 340
    im = Image.new("RGB", (W, Hh), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Lorenz attractor: sigma 10, rho 28, beta 8/3, integrated with RK4", fill=(200, 200, 210))

    # 1. density of the x-z projection
    im.paste(density_xz(size), (20, 40))
    dr.text((20, 284), "x-z density, 4.5M points", fill=(180, 180, 190))

    # 2. twins started 1e-8 apart
    ox = 265
    dt, n = 0.01, 2500
    t1 = trajectory([1.0, 1.0, 20.0], dt, n)
    t2 = trajectory([1.0 + 1e-8, 1.0, 20.0], dt, n)
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    for tr, col in ((t1, (120, 190, 240)), (t2, (240, 120, 110))):
        xs = ox + np.arange(n + 1) / n * (size - 1)
        ys = 40 + size / 2 - tr[:, 0] / 22 * (size / 2 - 4)
        dr.line(list(zip(xs.tolist(), ys.tolist())), fill=col, width=1)
    dr.text((ox, 284), "x(t), two starts 1e-8 apart, 25 s", fill=(180, 180, 190))

    # 3. Lorenz return map
    ox = 510
    tr = trajectory([1.0, 1.0, 20.0], 0.005, 120000)[2000:]
    zm, _ = z_maxima(tr)
    lo, hi = 29.0, 49.0
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    dr.line([(ox, 40 + size - 1), (ox + size - 1, 40)], fill=(60, 62, 75))
    for u, v in zip(zm[:-1], zm[1:]):
        px = ox + (u - lo) / (hi - lo) * (size - 1)
        py = 40 + (hi - v) / (hi - lo) * (size - 1)
        dr.point((px, py), fill=(150, 230, 160))
    dr.text((ox, 284), "z max n+1 vs z max n (29..49)", fill=(180, 180, 190))

    # 4. rho sweep of z maxima / rho
    ox = 755
    rhos = np.linspace(20, 240, size)
    peaks = sweep_maxima(rhos)
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    for j, pk in enumerate(peaks):
        for v in pk:
            py = 40 + (2.0 - v) / (2.0 - 0.8) * (size - 1)
            if 40 <= py < 40 + size:
                dr.point((ox + j, py), fill=(200, 160, 240))
    dr.text((ox, 284), "z max / rho for rho 20..240", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    worst = max(float(np.abs(field(c)).max()) for c in equilibria())
    worst15 = max(float(np.abs(field(c, rho=15.0)).max()) for c in equilibria(rho=15.0))
    check("the origin and C+- = (+-sqrt(beta (rho - 1)), +-sqrt(beta (rho - 1)), rho - 1) are equilibria",
          worst < 1e-12 and worst15 < 1e-12, f"largest |f| at the three points {max(worst, worst15):.1e} for rho 28 and 15")

    lo_, hi_ = 20.0, 30.0
    for _ in range(60):
        mid = 0.5 * (lo_ + hi_)
        if max_real_eig_at_c(mid) < 0:
            lo_ = mid
        else:
            hi_ = mid
    rh = 0.5 * (lo_ + hi_)
    check("C+- lose stability at rho_H = sigma (sigma + beta + 3)/(sigma - beta - 1) = 470/19",
          abs(rh - 470 / 19) < 1e-9 and abs(hopf_rho() - 470 / 19) < 1e-12 and max_real_eig_at_c(24.5) < 0 < max_real_eig_at_c(25.0),
          f"eigenvalue bisection gives {rh:.10f}, 470/19 = {470 / 19:.10f}")

    rng = np.random.default_rng(3)
    s = np.array([1.0, 1.0, 20.0])
    for _ in range(300):
        s = rk4(s, 0.01)
    V = np.eye(3)
    for _ in range(500):
        s, V = rk4_tangent(s, V, 0.002)
    det = float(np.linalg.det(V))
    want = math.exp(-(SIGMA + 1 + BETA) * 1.0)
    check("every volume shrinks as exp(-(sigma + 1 + beta) t) (divergence -41/3)",
          abs(det / want - 1) < 1e-6, f"det of the 1 s tangent map (dt 0.002) {det:.8e} vs {want:.8e}")

    p = np.array([2.3, -4.1, 17.0])
    a = trajectory(p, 0.01, 3000)
    b = trajectory(p * np.array([-1, -1, 1]), 0.01, 3000)
    check("(x, y, z) -> (-x, -y, z) maps solutions to solutions", np.array_equal(a * np.array([-1, -1, 1]), b),
          "3000 RK4 steps agree bit for bit after the flip")

    s0 = trajectory([1.0, 1.0, 20.0], 0.01, 500)[-1]
    ref = trajectory(s0, 0.0002, 5000)[-1]
    dts = [0.01, 0.005, 0.0025, 0.00125]
    errs = [float(np.abs(trajectory(s0, d, int(round(1 / d)))[-1] - ref).max()) for d in dts]
    order = float(np.polyfit(np.log(dts), np.log(errs), 1)[0])
    check("RK4 error falls as dt^4 (forward Euler would be dt^1)", 3.7 < order < 4.3,
          f"fitted order {order:.2f} over dt 0.01..0.00125, 1 s from a point on the attractor")

    lams = lyapunov_spectrum()
    check("Lyapunov spectrum: one positive, one zero, one strongly negative, summing to -41/3",
          0.85 < lams[0] < 0.96 and abs(lams[1]) < 0.02 and abs(lams.sum() + SIGMA + 1 + BETA) < 1e-3,
          f"{lams[0]:.4f}, {lams[1]:.4f}, {lams[2]:.4f} per second, sum {lams.sum():.4f} (our measurement, 300 s)")

    D = kaplan_yorke(lams)
    check("Kaplan-Yorke dimension 2 + l1/|l3| matches the published 2.06 +- 0.01", abs(D - 2.06) <= 0.01, f"{D:.4f}")

    t1 = trajectory([1.0, 1.0, 20.0], 0.01, 3000)
    t2 = trajectory([1.0 + 1e-8, 1.0, 20.0], 0.01, 3000)
    sep = np.linalg.norm(t1 - t2, axis=1)
    k = np.nonzero(sep > 1.0)[0]
    t_sep = float(k[0] * 0.01) if len(k) else float("inf")
    pred = math.log(1.0 / 1e-8) / lams[0]
    check("starts 1e-8 apart separate by 1 in about ln(1e8)/l1 seconds", 0.5 * pred < t_sep < 2.0 * pred,
          f"separated at t = {t_sep:.2f} s, ln(1e8)/l1 = {pred:.1f} s")

    tr = trajectory([1.0, 1.0, 20.0], 0.005, 200000)[2000:]
    zm, sx = z_maxima(tr)
    u, v = zm[:-1], zm[1:]
    peak = float(u[np.argmax(v)])
    left, right = u < peak - 1.0, u > peak + 1.0
    sl = float(np.polyfit(u[left], v[left], 1)[0])
    sr = float(np.polyfit(u[right], v[right], 1)[0])
    bins = np.linspace(u.min(), u.max(), 61)
    idx = np.digitize(u, bins)
    spread = np.median([v[idx == j].std() for j in range(1, 61) if (idx == j).sum() > 4])
    check("successive z maxima lie on a thin tent-shaped curve with both slopes steeper than 1 (Lorenz map)",
          sl > 1 and sr < -1 and spread < 0.01 * (v.max() - v.min()),
          f"{len(zm)} maxima, cusp at z = {peak:.2f}, slopes {sl:.2f} and {sr:.2f}, median spread {spread:.3f}")

    switch = sx[1:] != sx[:-1]
    cuts = np.linspace(u.min(), u.max(), 400)
    acc = [float(((u > c) == switch).mean()) for c in cuts]
    best = int(np.argmax(acc))
    check("a z maximum above a cut-off predicts a switch of lobe at the next maximum",
          acc[best] > 0.9 and abs(cuts[best] - peak) < 2.0,
          f"cut z = {cuts[best]:.2f} predicts {acc[best] * 100:.1f}% of {len(switch)} switches; cusp at {peak:.2f} (our measurement)")

    ends = []
    for r in (0.5, 15.0):
        st = np.stack([rng.uniform(-20, 20, 200), rng.uniform(-20, 20, 200), rng.uniform(0, 40, 200)], -1)
        for _ in range(12000):
            st = rk4(st, 0.01, rho=r)
        eq = np.array(equilibria(rho=r))
        d = np.linalg.norm(st[:, None, :] - eq[None], axis=-1)
        ends.append((float(d.min(1).max()), np.bincount(d.argmin(1), minlength=len(eq))))
    check("below rho = 1 everything falls to the origin; at rho = 15 it settles on C+ or C-",
          ends[0][0] < 1e-6 and ends[1][0] < 1e-6 and ends[1][1][1] > 0 and ends[1][1][2] > 0 and ends[1][1][0] == 0,
          f"farthest from an equilibrium after 120 s: {ends[0][0]:.1e} (rho 0.5), {ends[1][0]:.1e} (rho 15); C+/C- hits {ends[1][1][1]}/{ends[1][1][2]}")

    A = np.asarray(render(f"{tmp}/lz_a.png"), float)
    B = np.asarray(render(f"{tmp}/lz_b.png"), float)
    sd = float(A.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A, B) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="lorenz.png")
    ap.add_argument("--single", help="write one large x-z density render here")
    ap.add_argument("--rho", type=float, default=RHO)
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        density_xz(a.size, rho=a.rho, n_starts=6000, steps=2500).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
