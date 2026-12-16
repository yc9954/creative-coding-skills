#!/usr/bin/env python3
"""Lenia: continuous cellular automata (Bert Chan) in numpy, with an FFT convolution.

The world A holds values in [0, 1]. Each step:
    U = K * A                      (K: a smooth ring kernel of radius R, summing to 1)
    A = clip(A + dt * G(U), 0, 1)  (G: a bell-shaped growth map with centre mu, width sigma; dt = 1/T)

Kernel shell (Chan 2019): K_S(r) = beta[floor(B r)] * K_C(B r mod 1) with the exponential core
K_C(r) = exp(4 - 1 / (r (1 - r))), r = distance / R, B = len(beta). Growth: G(u) = 2 exp(-(u-mu)^2 / 2 sigma^2) - 1.

There is no copied creature data here: the moving "glider" in the render is grown from a smooth
random seed (seed 354) and was found with `--search`, which tries seeds and keeps the ones whose mass
stays constant while their centre moves.

  python3 lenia.py --out lenia.png       # 5-panel render (about 5 s)
  python3 lenia.py --selftest            # 10 checks (about 15 s)
  python3 lenia.py --search 300          # try 300 seeds at mu 0.15, sigma 0.015 and list gliders
"""
import argparse
import sys
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- core


def kernel_shell(n, R, beta=(1.0,)):
    """Kernel on an n x n grid, centred at index (n//2, n//2), normalised to sum 1."""
    y, x = np.ogrid[-(n // 2):n - n // 2, -(n // 2):n - n // 2]
    r = np.sqrt(x * x + y * y) / R
    B = len(beta)
    br = B * r
    ring = np.minimum(br.astype(int), B - 1)
    rr = br % 1.0
    core = np.where((rr > 0) & (rr < 1), np.exp(4 - 1 / np.clip(rr * (1 - rr), 1e-12, None)), 0.0)
    ks = np.where(r < 1, np.asarray(beta, float)[ring] * core, 0.0)
    return ks / ks.sum()


def kernel_fft(n, R, beta=(1.0,)):
    return np.fft.fft2(np.fft.ifftshift(kernel_shell(n, R, beta)))


def growth(u, mu, sigma):
    return 2.0 * np.exp(-(u - mu) ** 2 / (2 * sigma * sigma)) - 1.0


def potential(A, KF):
    return np.real(np.fft.ifft2(np.fft.fft2(A) * KF))


def run(A, KF, mu=0.15, sigma=0.015, T=10, steps=1):
    for _ in range(steps):
        A = np.clip(A + growth(potential(A, KF), mu, sigma) / T, 0.0, 1.0)
    return A


def centre(A):
    """Centre of mass on a torus (circular mean per axis)."""
    H, W = A.shape
    cy = np.angle((A.sum(1) * np.exp(2j * np.pi * np.arange(H) / H)).sum()) * H / (2 * np.pi)
    cx = np.angle((A.sum(0) * np.exp(2j * np.pi * np.arange(W) / W)).sum()) * W / (2 * np.pi)
    return np.array([cy, cx])


def wrap(d, n):
    return (d + n / 2) % n - n / 2


def smooth_seed(seed, n=64):
    """A smooth random blob in the middle of an n x n world (low-passed noise times a cone)."""
    rng = np.random.default_rng(seed)
    w = np.zeros((n, n))
    c = n // 2
    w[c - 8:c + 8, c - 8:c + 8] = rng.standard_normal((16, 16))
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    sm = np.real(np.fft.ifft2(np.fft.fft2(w) * np.exp(-(fx * fx + fy * fy) * (n / rng.uniform(5, 12)) ** 2)))
    sm = (sm - sm.min()) / (np.ptp(sm) + 1e-9)
    yy, xx = np.mgrid[:n, :n]
    cone = np.clip(1 - np.hypot(yy - c, xx - c) / rng.uniform(8, 14), 0, 1)
    return np.clip(sm ** rng.uniform(1, 3) * cone * rng.uniform(0.6, 1.5), 0, 1)


def grow_glider(seed=354, sigma=0.015, n=64, R=13, settle=400):
    return run(smooth_seed(seed, n), kernel_fft(n, R), 0.15, sigma, 10, settle)


def motion(A, KF, mu=0.15, sigma=0.015, T=10, steps=10, reps=20):
    """Per-step speed (mean, std over reps) and relative mass spread while moving."""
    n = A.shape[0]
    vs, ms = [], []
    for _ in range(reps):
        c = centre(A)
        A = run(A, KF, mu, sigma, T, steps)
        vs.append(np.hypot(*wrap(centre(A) - c, n)) / steps)
        ms.append(A.sum())
    return float(np.mean(vs)), float(np.std(vs)), float(np.std(ms) / np.mean(ms)), A


def soup(seed, n=128, patches=6):
    rng = np.random.default_rng(seed)
    A = np.zeros((n, n))
    for _ in range(patches):
        cy, cx = rng.integers(0, n - 40, 2)
        s = int(rng.integers(20, 40))
        A[cy:cy + s, cx:cx + s] = rng.random((s, s))
    return A


def components(M):
    """8-connected components of a boolean array on a torus -> (label array, count)."""
    lab = np.zeros(M.shape, int)
    H, W = M.shape
    k = 0
    for y, x in zip(*np.nonzero(M)):
        if lab[y, x]:
            continue
        k += 1
        lab[y, x] = k
        stack = [(y, x)]
        while stack:
            a, b = stack.pop()
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    c, d = (a + da) % H, (b + db) % W
                    if M[c, d] and not lab[c, d]:
                        lab[c, d] = k
                        stack.append((c, d))
    return lab, k

# ---------------------------------------------------------------- Game of Life as a Lenia


def life_as_lenia(A):
    """One Lenia step with R = T = 1: 3x3 kernel (centre 1/2, Moore ring 1, sum 8.5) and a
    rectangular growth map, +1 on [mu - sigma, mu + sigma] with mu 0.35, sigma 0.07, else -1."""
    n = sum(np.roll(np.roll(A, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
            if (dy, dx) != (0, 0))
    u = (n + 0.5 * A) / 8.5
    g = np.where(np.abs(u - 0.35) <= 0.07, 1.0, -1.0)
    return np.clip(A + g, 0, 1)


def life_reference(A):
    n = sum(np.roll(np.roll(A, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
            if (dy, dx) != (0, 0))
    return ((n == 3) | ((A == 1) & (n == 2))).astype(float)

# ---------------------------------------------------------------- search


def search(count, sigma=0.015, start=0, quiet=False):
    n, KF = 64, kernel_fft(64, 13)
    found = []
    for seed in range(start, start + count):
        A = run(smooth_seed(seed, n), KF, 0.15, sigma, 10, 300)
        m1 = A.sum()
        if m1 < 5 or m1 > 0.15 * n * n:
            continue
        v, _, _, A2 = motion(A, KF, 0.15, sigma, 10, steps=10, reps=10)   # short hops, no wrap-around
        if abs(A2.sum() - m1) / m1 < 0.02 and v > 0.05:
            found.append((seed, round(float(m1), 1)))
            if not quiet:
                print(f"seed {seed}: glider, mass {m1:.1f}")
    return found

# ---------------------------------------------------------------- render


def colour(v):
    """Dark blue -> teal -> warm white ramp for values in [0, 1]."""
    v = np.clip(v, 0, 1)[..., None]
    a = np.array([10, 12, 28.0])
    b = np.array([30, 150, 160.0])
    c = np.array([255, 236, 200.0])
    lo = a + (b - a) * np.clip(v * 2, 0, 1)
    out = np.where(v < 0.5, lo, b + (c - b) * np.clip(v * 2 - 1, 0, 1))
    return out.astype(np.uint8)


def render(path):
    P = 240
    W, H = 5 * P + 6 * 8, P + 70
    img = Image.new("RGB", (W, H), (14, 14, 22))
    dr = ImageDraw.Draw(img)

    def x0(i):
        return 8 + i * (P + 8)

    def put(i, arr, title, note=""):
        img.paste(Image.fromarray(arr).resize((P, P), Image.NEAREST), (x0(i), 30))
        dr.text((x0(i), 8), title, fill=(230, 230, 230))
        if note:
            dr.text((x0(i), P + 38), note, fill=(160, 160, 175))

    # 1. kernel (two-ring beta to show the shell) with its radial profile drawn over it
    ks = kernel_shell(64, 26, (1.0, 0.5))
    put(0, colour(ks / ks.max()), "kernel K, R 26, beta (1, 1/2)", "orange: K along a radius")
    prof = ks[32, 32:58] / ks.max()
    pts = [(x0(0) + P / 2 + i * P / 64, 30 + P - 6 - p * 70) for i, p in enumerate(prof)]
    dr.line(pts, fill=(255, 130, 80), width=2)

    # 2. growth map
    put(1, np.full((4, 4, 3), 14, np.uint8), "growth G(u), mu 0.15, sigma 0.015", "u from 0 to 0.3; G from -1 to 1")
    us = np.linspace(0, 0.3, 400)
    pts = [(x0(1) + 6 + u / 0.3 * (P - 12), 30 + 6 + (1 - (growth(u, 0.15, 0.015) + 1) / 2) * (P - 12)) for u in us]
    dr.line([(x0(1), 30 + P / 2), (x0(1) + P, 30 + P / 2)], fill=(70, 70, 90))
    dr.line([(x0(1) + P / 2, 30), (x0(1) + P / 2, 30 + P)], fill=(70, 70, 90))
    dr.line(pts, fill=(120, 220, 200), width=2)

    # 3. glider trail on a 128 x 128 torus, cropped around its path
    n = 128
    A = np.zeros((n, n))
    A[32:96, 32:96] = grow_glider()
    KF = kernel_fft(n, 13)
    c0 = centre(A)
    trail = np.zeros((n, n))
    for _ in range(10):
        trail = np.maximum(trail * 0.8, A)
        A = run(A, KF, steps=8)
    mid = (c0 + wrap(centre(A) - c0, n) / 2).round().astype(int)
    view = np.roll(np.roll(np.maximum(trail * 0.6, A), n // 2 - mid[0], 0), n // 2 - mid[1], 1)[32:96, 32:96]
    put(2, colour(view), "glider grown from seed 354", "every 8 steps; 0.615 px/step at R 13")

    # 4. niche map: where the glider lives in (mu, sigma)
    mus = np.linspace(0.11, 0.18, 8)
    sigmas = np.linspace(0.011, 0.025, 8)
    G0 = grow_glider()
    KF64 = kernel_fft(64, 13)
    m0 = G0.sum()
    cell = np.zeros((8, 8, 3), np.uint8)
    for i, sg in enumerate(sigmas[::-1]):
        for j, mu in enumerate(mus):
            m = run(G0, KF64, mu, sg, 10, 300).sum()
            cell[i, j] = (60, 60, 80) if m < 1 else ((240, 200, 120) if m > 2 * m0 else (40, 200, 170))
    put(3, cell, "same glider, other mu / sigma", "mu 0.11->0.18 right, sigma 0.011->0.025 up")
    dr.text((x0(3), P + 52), "teal lives, gold grows, grey dies", fill=(200, 200, 210))

    # 5. soups at three mu values, one strip each
    KF128 = kernel_fft(128, 13)
    put(4, np.full((4, 4, 3), 14, np.uint8), "random soups after 300 steps", "mu 0.10 | 0.15 | 0.20 (empty)")
    for k, mu in enumerate((0.10, 0.15, 0.20)):
        S = run(soup(0), KF128, mu, 0.015, 10, 300)
        strip = Image.fromarray(colour(S[:, 20:96])).resize((76, P), Image.NEAREST)
        img.paste(strip, (x0(4) + k * 82, 30))
    img.save(path)


# ---------------------------------------------------------------- self-test


def selftest():
    checks = []

    def check(name, ok, detail):
        checks.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    # 1. kernel shape
    ks = kernel_shell(64, 13)
    prof = ks[32, 32:48]
    peak = int(np.argmax(prof))
    outside = ks[np.hypot(*np.mgrid[-32:32, -32:32]) >= 13].max()
    k2 = kernel_shell(64, 26, (1.0, 0.5))[32, 32:58]
    p1, p2 = int(np.argmax(k2[:13])), 13 + int(np.argmax(k2[13:]))
    ratio = k2[p2] / k2[p1]
    check("kernel", abs(ks.sum() - 1) < 1e-12 and ks[32, 32] == 0 and outside == 0 and peak in (6, 7)
          and p1 in (6, 7) and p2 in (19, 20) and abs(ratio - 0.5) < 0.05,
          f"sum {ks.sum():.12f}, centre {ks[32, 32]}, max outside R {outside}, ring peak at r={peak} (R 13); "
          f"beta (1, 1/2) at R 26: peaks r={p1}, {p2}, height ratio {ratio:.3f}")

    # 2. growth map
    g = growth(np.array([0.15, 0.105, 0.195, 0.0, 1.0]), 0.15, 0.015)
    check("growth map", g[0] == 1 and np.all(g[1:3] < -0.97) and g.min() >= -1,
          f"G(mu) {g[0]}, G(mu +- 3 sigma) {g[1]:.4f}, G(0) {g[3]:.4f}")

    # 3. FFT convolution equals a direct circular convolution
    rng = np.random.default_rng(0)
    A = rng.random((32, 32))
    k = np.fft.ifftshift(kernel_shell(32, 5))
    direct = np.zeros_like(A)
    for dy, dx in zip(*np.nonzero(k)):
        direct += k[dy, dx] * np.roll(np.roll(A, dy, 0), dx, 1)
    err = np.abs(direct - potential(A, kernel_fft(32, 5))).max()
    check("FFT convolution", err < 1e-12, f"max difference to direct sum {err:.2e}")

    # 4. Game of Life is the R = T = 1 case
    L = (rng.random((48, 48)) < 0.35).astype(float)
    a, b, same = L.copy(), L.copy(), True
    for _ in range(100):
        a, b = life_as_lenia(a), life_reference(b)
        same &= bool(np.array_equal(a, b))
    check("Game of Life as Lenia", same and a.sum() > 0,
          f"100 steps on 48 x 48 identical to B3/S23, {int(a.sum())} cells alive at the end")

    # 5. rotation and mirror symmetry
    S = soup(3, 96)
    KF96 = kernel_fft(96, 13)
    base = run(S, KF96, steps=60)
    rot = run(np.rot90(S), KF96, steps=60)
    mir = run(S[:, ::-1], KF96, steps=60)
    e_rot, e_mir = np.abs(np.rot90(base) - rot).max(), np.abs(base[:, ::-1] - mir).max()
    check("rotation and mirror", e_rot < 1e-6 and e_mir < 1e-6 and base.sum() > 10,
          f"60 steps of a soup, rotated by 90 deg: max error {e_rot:.1e}; mirrored: {e_mir:.1e}")

    # 6. the glider keeps its mass and moves at a steady speed
    KF = kernel_fft(64, 13)
    G0 = grow_glider()
    v, vsd, mcv, _ = motion(G0, KF)
    check("glider", 0.5 < v < 0.7 and vsd < 0.01 and mcv < 0.01 and 50 < G0.sum() < 100,
          f"mass {G0.sum():.1f}, speed {v:.3f} px/step (std {vsd:.4f}), mass spread {mcv * 100:.2f}% over 200 steps")

    # 7. three seeds at three sigmas grow into the same creature (same speed per R, near mass)
    rows = []
    for seed, s in ((354, 0.015), (149, 0.016), (642, 0.017)):
        Gs = grow_glider(seed, s)
        vv, _, _, _ = motion(Gs, KF, sigma=s, reps=10)
        rows.append((vv, Gs.sum()))
    vs, ms = np.array(rows).T
    check("same creature from 3 seeds", np.ptp(vs) / vs.mean() < 0.06 and np.ptp(ms) / ms.mean() < 0.1,
          "speed " + ", ".join(f"{x:.3f}" for x in vs) + " px/step; mass " + ", ".join(f"{x:.1f}" for x in ms))

    # 8. it lives only in a narrow band of mu and sigma
    def fate(mu, s):
        return run(G0, KF, mu, s, 10, 500).sum()
    m0 = G0.sum()
    f = {k: fate(*k) for k in ((0.15, 0.015), (0.17, 0.015), (0.11, 0.015), (0.15, 0.013), (0.15, 0.025))}
    ok = (abs(f[(0.15, 0.015)] - m0) < 0.03 * m0 and f[(0.17, 0.015)] < 1 and f[(0.11, 0.015)] > 5 * m0
          and f[(0.15, 0.013)] < 1 and f[(0.15, 0.025)] > 5 * m0)
    check("niche", ok, "mass after 500 steps: " + ", ".join(f"mu {k[0]} sigma {k[1]}: {v:.0f}" for k, v in f.items()))

    # 9. scaled up 1.5x and 2x (with R scaled too) it is the same creature: speed per R and mass * f^2
    out = []
    v13, _, _, _ = motion(G0, KF, reps=5, steps=20)
    for fct, R in ((1.5, 19.5), (2.0, 26.0)):
        n = int(64 * fct)
        B = np.clip(np.asarray(Image.fromarray(G0.astype(np.float32), "F").resize((n, n), Image.BILINEAR), float), 0, 1)
        K2 = kernel_fft(n, R)
        B = run(B, K2, steps=200)
        vb, _, _, B = motion(B, K2, reps=5, steps=20)
        out.append((fct, vb / R, B.sum() / (m0 * fct * fct)))
    ok = all(abs(x[1] / (v13 / 13) - 1) < 0.02 and abs(x[2] - 1) < 0.03 for x in out)
    check("scale", ok, f"speed/R at R 13: {v13 / 13:.4f}; " +
          "; ".join(f"x{x[0]}: speed/R {x[1]:.4f}, mass / (m0 f^2) {x[2]:.3f}" for x in out))

    # 10. the time step matters: this creature survives T 5..35 but not T 40
    life = {T: run(G0, KF, T=T, steps=40 * T).sum() for T in (5, 20, 35, 40)}
    check("time step", all(abs(life[T] - m0) < 0.05 * m0 for T in (5, 20, 35)) and life[40] < 1,
          "mass after 40 time units: " + ", ".join(f"T {T}: {v:.1f}" for T, v in life.items()))

    # soup regimes (reported, used in the render)
    KF128 = kernel_fft(128, 13)
    for mu in (0.10, 0.15, 0.20):
        S = run(soup(0), KF128, mu, 0.015, 10, 300)
        lab, k = components(S > 0.1)
        sizes = np.bincount(lab.ravel(), weights=S.ravel())[1:] if k else np.array([0.0])
        print(f"      soup mu {mu}: {k} pieces, median mass {np.median(sizes):.0f}, total {S.sum():.0f}")

    print(f"{sum(checks)}/{len(checks)} checks passed")
    return all(checks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="lenia.png")
    ap.add_argument("--seed", type=int, default=None, help="unused; the render is fixed (seed 354 glider)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--search", type=int, default=0, help="try this many seeds and list gliders")
    ap.add_argument("--sigma", type=float, default=0.015)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.search:
        found = search(a.search, a.sigma)
        print(f"{len(found)} gliders in {a.search} seeds")
        sys.exit(0)
    render(a.out)
    print("wrote", a.out)
