#!/usr/bin/env python3
"""Two more chaotic flows beside Lorenz (lorenz.py): the Roessler band and Thomas' cyclically symmetric
attractor, with a period-doubling diagram and the dissipation-free "labyrinth" walk.

  Roessler:  x' = -y - z,   y' = x + a y,   z' = b + z (x - c)          a = b = 0.2, c = 5.7 (Roessler's values)
  Thomas:    x' = sin y - b x,   y' = sin z - b y,   z' = sin x - b z    b ~ 0.2 chaotic, b = 0 labyrinth chaos

Roessler's equilibria are x = (c +- sqrt(c^2 - 4 a b))/2, y = -x/a, z = x/a (Brown University AM34 notes);
with a = b = 0.1 the Poincare map has one point at c = 4 and a period-six orbit at c = 12.8 (Wikipedia). Thomas' system is
the same under x -> y -> z -> x, so its equilibria lie on x = y = z with b x = sin x; the origin loses
stability at b = 1, Hopf bifurcations happen at b = 0.329 and 0.1198, the divergence is -3 b, and with
b = 0 the motion wanders like Brownian motion with mean speed sqrt(3/2) (arXiv 2408.09525).

  python3 chaotic_flows.py --out chaotic_flows.png
  python3 chaotic_flows.py --single thomas.png --kind thomas --param 0.19
  python3 chaotic_flows.py --selftest        # 12 checks

Written from those sources; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- flows
def roessler(s, a=0.2, b=0.2, c=5.7):
    x, y, z = s[..., 0], s[..., 1], s[..., 2]
    return np.stack([-y - z, x + a * y, b + z * (x - c)], -1)


def roessler_jac(s, a=0.2, b=0.2, c=5.7):
    x, y, z = s
    return np.array([[0.0, -1.0, -1.0], [1.0, a, 0.0], [z, 0.0, x - c]])


def thomas(s, b=0.208186):
    x, y, z = s[..., 0], s[..., 1], s[..., 2]
    return np.stack([np.sin(y) - b * x, np.sin(z) - b * y, np.sin(x) - b * z], -1)


def thomas_jac(s, b=0.208186):
    x, y, z = s
    return np.array([[-b, math.cos(y), 0.0], [0.0, -b, math.cos(z)], [math.cos(x), 0.0, -b]])


def rk4(f, s, dt, **p):
    k1 = f(s, **p)
    k2 = f(s + 0.5 * dt * k1, **p)
    k3 = f(s + 0.5 * dt * k2, **p)
    k4 = f(s + dt * k3, **p)
    return s + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def run(f, s0, dt, n, **p):
    s = np.array(s0, float)
    out = np.empty((n + 1,) + s.shape)
    out[0] = s
    for i in range(n):
        s = rk4(f, s, dt, **p)
        out[i + 1] = s
    return out


def lyapunov(f, jac, s0, dt, transient, steps, **p):
    """Benettin: three tangent vectors carried with the RK4 step, QR every step."""
    s = np.array(s0, float)
    for _ in range(transient):
        s = rk4(f, s, dt, **p)
    V = np.eye(3)
    acc = np.zeros(3)
    for _ in range(steps):
        def g(s_, V_):
            return f(s_, **p), jac(s_, **p) @ V_
        a1, b1 = g(s, V)
        a2, b2 = g(s + 0.5 * dt * a1, V + 0.5 * dt * b1)
        a3, b3 = g(s + 0.5 * dt * a2, V + 0.5 * dt * b2)
        a4, b4 = g(s + dt * a3, V + dt * b3)
        s = s + dt / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
        V = V + dt / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
        V, R = np.linalg.qr(V)
        d = np.diag(R)
        acc += np.log(np.abs(d))
        V = V * np.sign(d)
    return acc / (steps * dt)


def maxima(series):
    i = np.nonzero((series[1:-1] > series[:-2]) & (series[1:-1] >= series[2:]))[0] + 1
    a, b, c = series[i - 1], series[i], series[i + 1]
    den = a - 2 * b + c
    off = np.where(den != 0, 0.5 * (a - c) / np.where(den != 0, den, 1), 0.0)
    return b - 0.25 * (a - c) * off


def roessler_equilibria(a=0.2, b=0.2, c=5.7):
    out = []
    for sg in (1, -1):
        x = (c + sg * math.sqrt(c * c - 4 * a * b)) / 2
        out.append(np.array([x, -x / a, x / a]))
    return out


def thomas_equilibria(b):
    """All x with b x = sin x (each gives the equilibrium (x, x, x)), by sign changes and bisection."""
    xs = np.linspace(-1 / max(b, 1e-9) - 1, 1 / max(b, 1e-9) + 1, 200001)
    g = b * xs - np.sin(xs)
    roots = []
    for i in np.nonzero(np.sign(g[:-1]) != np.sign(g[1:]))[0]:
        lo, hi = xs[i], xs[i + 1]
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if np.sign(b * mid - math.sin(mid)) == np.sign(b * lo - math.sin(lo)):
                lo = mid
            else:
                hi = mid
        roots.append(0.5 * (lo + hi))
    if not any(abs(r) < 1e-9 for r in roots):
        roots.append(0.0)
    return sorted(set(round(r, 12) for r in roots))


def thomas_hopf_points(xmax=20.0):
    """b where an equilibrium (x, x, x) has a complex pair crossing the axis. The Jacobian is -b I + cos(x) P
    (P the cyclic shift), eigenvalues -b + cos(x) w with w^3 = 1, so the pair's real part is -b - cos(x)/2:
    the crossing needs b = -cos(x)/2 (cos x < 0, as the paper says) together with b x = sin x, i.e.
    sin x + x cos(x)/2 = 0 (our derivation). Solve by bisection on a fine grid."""
    f = lambda x: math.sin(x) + 0.5 * x * math.cos(x)
    xs = np.linspace(0.1, xmax, 20000)
    out = []
    for x0, x1 in zip(xs[:-1], xs[1:]):
        if f(x0) * f(x1) < 0:
            lo, hi = x0, x1
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                if f(lo) * f(mid) <= 0:
                    hi = mid
                else:
                    lo = mid
            x = 0.5 * (lo + hi)
            if math.cos(x) < 0:
                out.append(-math.cos(x) / 2)
    return out


# ---------------------------------------------------------------- drawing
def splat(points, size, lo, hi):
    H = np.zeros((size, size))
    px = ((points[:, 0] - lo[0]) / (hi[0] - lo[0]) * (size - 1)).astype(int)
    py = ((hi[1] - points[:, 1]) / (hi[1] - lo[1]) * (size - 1)).astype(int)
    ok = (px >= 0) & (px < size) & (py >= 0) & (py < size)
    np.add.at(H, (py[ok], px[ok]), 1)
    return H


def tone(H, colour):
    ref = np.percentile(H[H > 0], 99.5) if (H > 0).any() else 1.0
    v = np.clip(H / ref, 0, 1) ** 0.45
    rgb = np.array(BG, float)[None, None] * (1 - v[..., None]) + np.array(colour, float)[None, None] * v[..., None]
    return Image.fromarray(rgb.astype(np.uint8))


def roessler_cloud(n_starts=2000, steps=3000, dt=0.02, seed=0, **p):
    rng = np.random.default_rng(seed)
    s = np.stack([rng.uniform(-5, 5, n_starts), rng.uniform(-5, 5, n_starts), rng.uniform(0, 1, n_starts)], -1)
    for _ in range(1500):
        s = rk4(roessler, s, dt, **p)
    pts = []
    for _ in range(steps):
        s = rk4(roessler, s, dt, **p)
        pts.append(s.copy())
    return np.concatenate(pts)


def thomas_cloud(b, n_starts=2000, steps=2500, dt=0.05, seed=0):
    rng = np.random.default_rng(seed)
    s = rng.uniform(-3, 3, (n_starts, 3))
    for _ in range(2000):
        s = rk4(thomas, s, dt, b=b)
    pts = []
    for _ in range(steps):
        s = rk4(thomas, s, dt, b=b)
        pts.append(s.copy())
    return np.concatenate(pts)


def roessler_sweep(cs, dt=0.02, transient=6000, steps=12000, a=0.1, b=0.1):
    """x maxima for many c at once (one trajectory per c); a = b = 0.1 as in Wikipedia's c sweep."""
    cs = np.asarray(cs, float)
    s = np.tile(np.array([1.0, 1.0, 0.0]), (len(cs), 1))
    for _ in range(transient):
        s = rk4(roessler, s, dt, a=a, b=b, c=cs)
    xs = np.empty((steps, len(cs)))
    for k in range(steps):
        s = rk4(roessler, s, dt, a=a, b=b, c=cs)
        xs[k] = s[:, 0]
    return [maxima(xs[:, j]) for j in range(len(cs))]


def render(out, size=230):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Roessler and Thomas flows: RK4, many starts splatted, a period-doubling sweep and the b = 0 labyrinth walk",
            fill=(200, 200, 210))
    S = size * 2
    pts = roessler_cloud()
    im.paste(tone(splat(pts[:, :2], S, (-11, -12), (13, 12)), (240, 170, 90)).resize((size, size), Image.LANCZOS), (20, 40))
    dr.text((20, 284), "Roessler a = b = 0.2, c = 5.7 (x-y)", fill=(180, 180, 190))

    cs = np.linspace(2.0, 18.0, size)
    peaks = roessler_sweep(cs)
    ox = 265
    dr.rectangle([ox, 40, ox + size - 1, 40 + size - 1], outline=(40, 42, 52))
    for j, pk in enumerate(peaks):
        for v in pk:
            py = 40 + size - 1 - (v - 0.0) / 32.0 * (size - 1)
            if 40 <= py < 40 + size:
                dr.point((ox + j, py), fill=(140, 210, 240))
    dr.text((ox, 284), "x maxima, a = b = 0.1, c = 2 .. 18", fill=(180, 180, 190))

    tp = thomas_cloud(0.19)
    im.paste(tone(splat(tp[:, [0, 2]], S, (-5, -5), (5, 5)), (150, 230, 160)).resize((size, size), Image.LANCZOS), (510, 40))
    dr.text((510, 284), "Thomas b = 0.19 (x-z)", fill=(180, 180, 190))

    walk = run(thomas, [0.1, 0.0, -0.1], 0.05, 40000, b=0.0)
    q = walk[:, :2]
    lo, hi = q.min(0), q.max(0)
    span = (hi - lo).max()
    panel = Image.new("RGB", (S, S), BG)
    pd = ImageDraw.Draw(panel)
    sc = (S - 20) / span
    off = (span - (hi - lo)) / 2 * sc
    pp = [(10 + off[0] + (x - lo[0]) * sc, S - 10 - off[1] - (y - lo[1]) * sc) for x, y in q[::2]]
    n = len(pp)
    for i in range(0, n - 1, 50):
        t = i / n
        pd.line(pp[i:i + 51], fill=(int(220 - 120 * t), int(120 + 60 * t), int(90 + 160 * t)), width=2)
    im.paste(panel.resize((size, size), Image.LANCZOS), (755, 40))
    dr.text((755, 284), "Thomas b = 0: 2000 s labyrinth walk", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    eq = roessler_equilibria()
    r = max(float(np.abs(roessler(e)).max()) for e in eq)
    check("Roessler equilibria x = (c +- sqrt(c^2 - 4ab))/2, y = -x/a, z = x/a", r < 1e-12,
          f"{eq[1].round(4)} and {eq[0].round(3)}, largest |f| {r:.1e}")

    def clusters(m, tol=0.05):
        v = np.sort(m)
        return int(1 + (np.diff(v) > tol).sum())
    counts = {}
    for c in (4.0, 6.0, 12.8):
        tr = run(roessler, [1, 1, 0], 0.01, 100000, a=0.1, b=0.1, c=c)[50000:]
        counts[c] = clusters(maxima(tr[:, 0]))
    check("with a = b = 0.1 the Poincare map has one point at c = 4 and a period-six orbit at c = 12.8 (Wikipedia)",
          counts[4.0] == 1 and counts[12.8] == 6, f"distinct x maxima after 500 s: c = 4 -> {counts[4.0]}, c = 6 -> {counts[6.0]} (period doubled), c = 12.8 -> {counts[12.8]}")

    tr = run(roessler, [1, 1, 0], 0.01, 300000)[20000:]
    m = maxima(tr[:, 0])
    u, v = m[:-1], m[1:]
    top = u[np.argmax(v)]
    bins = np.linspace(u.min(), u.max(), 41)
    idx = np.digitize(u, bins)
    spread = np.median([v[idx == j].std() for j in range(1, 41) if (idx == j).sum() > 3])
    left = np.polyfit(u[u < top - 0.5], v[u < top - 0.5], 1)[0]
    right = np.polyfit(u[u > top + 0.5], v[u > top + 0.5], 1)[0]
    check("successive x maxima at c = 5.7 lie on a thin one-humped curve (unimodal map)",
          left > 0 and right < 0 and spread < 0.02 * (v.max() - v.min()),
          f"{len(m)} maxima, hump at x = {top:.2f}, slopes {left:.2f} / {right:.2f}, median spread {spread:.3f} (our measurement)")

    lam = lyapunov(roessler, roessler_jac, [1, 1, 0], 0.02, 2000, 40000)
    xmean = float(tr[:, 0].mean())
    check("Roessler Lyapunov spectrum: one small positive, one zero, one strongly negative, summing to a + <x> - c",
          0.03 < lam[0] < 0.15 and abs(lam[1]) < 0.01 and lam[2] < -3 and abs(lam.sum() - (0.2 + xmean - 5.7)) < 0.05,
          f"{lam[0]:.4f}, {lam[1]:.4f}, {lam[2]:.3f} per s; sum {lam.sum():.3f} vs a + <x> - c = {0.2 + xmean - 5.7:.3f} (our measurement, 800 s)")

    ok = [len(thomas_equilibria(b)) for b in (1.5, 1.01, 0.5, 0.2)]
    resid = max(abs(b * x - math.sin(x)) for b in (0.5, 0.2) for x in thomas_equilibria(b))
    check("Thomas equilibria lie on x = y = z with b x = sin x: only the origin for b > 1, three below 1",
          ok[0] == 1 and ok[1] == 1 and ok[2] == 3 and ok[3] == 3 and resid < 1e-12, f"counts at b = 1.5, 1.01, 0.5, 0.2: {ok}, residual {resid:.1e}")

    w = np.exp(2j * math.pi * np.arange(3) / 3)
    for b in (1.05, 0.95):
        ev = np.linalg.eigvals(thomas_jac(np.zeros(3), b))
        if b > 1:
            above = ev.real.max()
        else:
            below = ev.real.max()
    check("the origin loses stability at b = 1 (pitchfork): its largest eigenvalue is 1 - b",
          above < 0 < below and abs(above - (1 - 1.05)) < 1e-12, f"largest real part {above:.3f} at b = 1.05, {below:.3f} at b = 0.95")

    hp = thomas_hopf_points()
    near = [min(abs(h - t) for h in hp) for t in (0.329, 0.1198)]
    check("Hopf bifurcations at b = 0.329 and b = 0.1198 (arXiv 2408.09525)", max(near) < 0.001,
          f"complex pair crossing found at b = {', '.join(f'{h:.4f}' for h in hp)} (our scan)")

    p = np.array([0.3, -1.2, 2.1])
    A = run(thomas, p, 0.05, 2000)
    B = run(thomas, p[[1, 2, 0]], 0.05, 2000)
    check("cyclic symmetry: shifting x -> y -> z on the start shifts the whole trajectory", np.array_equal(A[:, [1, 2, 0]], B),
          "2000 RK4 steps agree bit for bit")

    lt = lyapunov(thomas, thomas_jac, [0.1, 0.0, -0.1], 0.05, 2000, 60000, b=0.1)
    check("Thomas at b = 0.1: exponents sum to the divergence -3b; the largest is near the paper's 0.076",
          abs(lt.sum() + 0.3) < 1e-6 and 0.05 < lt[0] < 0.10, f"{lt[0]:.4f}, {lt[1]:.4f}, {lt[2]:.4f}; sum {lt.sum():.6f} (paper: 0.076285, 0.00048699, -0.37677)")

    walk = run(thomas, [0.1, 0.0, -0.1], 0.05, 100000, b=0.0)
    vel = thomas(walk, b=0.0)
    rms = float(np.sqrt((vel ** 2).sum(1).mean()))
    check("b = 0 (no dissipation): the root-mean-square speed is sqrt(3/2) = 1.2247 and the walk spreads out",
          abs(rms - math.sqrt(1.5)) < 0.03 and np.abs(walk[-1]).max() > 3 * math.pi, f"rms speed {rms:.4f} over 5000 s; final distance {np.linalg.norm(walk[-1]):.1f}")

    zx = []
    for b in (0.18, 0.19, 0.2):
        tt = run(thomas, [0.1, 0.0, -0.1], 0.05, 20000, b=b)[4000:]
        zx.append(float(np.abs(tt).max()))
    check("Thomas trajectories stay bounded while b > 0 (dissipation -3b)", max(zx) < 6, f"largest |coordinate| at b = 0.18, 0.19, 0.2: {', '.join(f'{z:.2f}' for z in zx)}")

    a1 = np.asarray(render(f"{tmp}/cf_a.png"), float)
    b1 = np.asarray(render(f"{tmp}/cf_b.png"), float)
    sd = float(a1.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(a1, b1) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="chaotic_flows.png")
    ap.add_argument("--single", help="write one large density render here")
    ap.add_argument("--kind", choices=["roessler", "thomas"], default="thomas")
    ap.add_argument("--param", type=float, help="c for Roessler, b for Thomas")
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        if a.kind == "roessler":
            pts = roessler_cloud(n_starts=4000, c=a.param or 5.7)
            img = tone(splat(pts[:, :2], a.size, (-11, -12), (13, 12)), (240, 170, 90))
        else:
            pts = thomas_cloud(a.param if a.param is not None else 0.19, n_starts=4000)
            img = tone(splat(pts[:, [0, 2]], a.size, (-5, -5), (5, 5)), (150, 230, 160))
        img.save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
