"""Elastic disk collisions with a uniform-grid broadphase: impulse response, positional de-overlap,
mass ~ r^2. Starting from identical speeds, the speed distribution relaxes to 2D Maxwell-Boltzmann
(Rayleigh). Checks kinetic-energy conservation and the distance to the Rayleigh CDF.
Usage: python3 collisions.py --out collisions.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

W, H, N, DT, STEPS, CELL = 900, 600, 420, 1 / 120, 3000, 24.0


def broadphase(p, r):
    """Candidate pairs from a uniform grid: each disk is binned by centre; check 3x3 neighbour cells."""
    cx, cy = (p[:, 0] // CELL).astype(int), (p[:, 1] // CELL).astype(int)
    key = cx * 1000 + cy
    order = np.argsort(key, kind='stable')
    pairs = []
    buckets = {}
    for idx in order:
        buckets.setdefault(key[idx], []).append(idx)
    for (k, members) in buckets.items():
        x, y = divmod(k, 1000)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                other = buckets.get((x + dx) * 1000 + y + dy)
                if other is None:
                    continue
                for i in members:
                    for j in other:
                        if i < j:
                            pairs.append((i, j))
    return np.array(pairs, dtype=int).reshape(-1, 2)


def collide(p, v, r, m):
    pr = broadphase(p, r)
    i, j = pr[:, 0], pr[:, 1]
    d = p[j] - p[i]
    dist = np.linalg.norm(d, axis=1)
    hit = dist < r[i] + r[j]
    for a, b, dd, L in zip(i[hit], j[hit], d[hit], dist[hit]):   # sequential impulses
        n = dd / L
        vrel = (v[b] - v[a]) @ n
        if vrel < 0:                              # approaching: exchange normal impulse (e = 1)
            J = -2 * vrel / (1 / m[a] + 1 / m[b])
            v[a] -= J / m[a] * n
            v[b] += J / m[b] * n
        pen = r[a] + r[b] - L                     # de-overlap by inverse mass (no energy change)
        p[a] -= n * pen * m[b] / (m[a] + m[b])
        p[b] += n * pen * m[a] / (m[a] + m[b])


def walls(p, v, r):
    for ax, hi in ((0, W), (1, H)):
        lo_hit, hi_hit = p[:, ax] < r, p[:, ax] > hi - r
        v[lo_hit, ax] = np.abs(v[lo_hit, ax]); v[hi_hit, ax] = -np.abs(v[hi_hit, ax])
        p[:, ax] = np.clip(p[:, ax], r, hi - r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='collisions.png')
    a = ap.parse_args()
    rng = np.random.default_rng(3)
    r = rng.uniform(5, 11, N)
    m = r ** 2
    gx, gy = np.meshgrid(np.linspace(20, W - 20, 28), np.linspace(20, H - 20, 15))
    p = np.stack([gx.ravel(), gy.ravel()], 1)[:N] + rng.normal(0, 1, (N, 2))
    th = rng.uniform(0, 2 * np.pi, N)
    v = 120 * np.stack([np.cos(th), np.sin(th)], 1)   # same speed for everyone
    v /= np.sqrt(m / m.mean())[:, None]               # ... same kinetic energy per disk
    ke0 = 0.5 * (m * (v ** 2).sum(1)).sum()
    for _ in range(STEPS):
        p += DT * v
        collide(p, v, r, m)
        walls(p, v, r)
    ke = 0.5 * (m * (v ** 2).sum(1)).sum()
    # 2D equipartition: per-disk KE e is exponential with mean kT -> compare empirical vs 1 - exp(-e/kT)
    e = np.sort(0.5 * m * (v ** 2).sum(1))
    cdf_emp = np.arange(1, N + 1) / N
    ks = np.abs(cdf_emp - (1 - np.exp(-e / e.mean()))).max()
    print(f'elastic disks: {N} disks, {STEPS} steps')
    print(f'  kinetic energy drift |dKE|/KE0 = {abs(ke - ke0) / ke0:.2e}')
    print(f'  KS distance to Boltzmann (exponential KE) = {ks:.3f} (initial state: {1 - np.exp(-1):.3f})')
    assert abs(ke - ke0) / ke0 < 1e-9 and ks < 0.1
    S = 2
    im = Image.new('RGB', (W * S, H * S), (16, 18, 26))
    d = ImageDraw.Draw(im)
    sp = np.linalg.norm(v, axis=1)
    t = np.clip(sp / np.percentile(sp, 98), 0, 1)
    for (x, y), rr, tt in zip(p, r, t):
        col = (int(50 + 205 * tt), int(90 + 120 * tt * (1 - tt) * 4 * 0.5 + 40 * tt), int(200 - 150 * tt))
        d.ellipse([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S], fill=col)
    # inset: histogram of per-disk energy vs exponential pdf
    ox, oy, bw, bh = 640 * S, 20 * S, 240 * S, 120 * S
    d.rectangle([ox - 6 * S, oy - 6 * S, ox + bw + 6 * S, oy + bh + 22 * S], fill=(30, 33, 45))
    d.text((ox, oy + bh + 4 * S), 'per-disk KE / mean  vs  exp(-x)', fill=(200, 200, 210), font_size=12 * S)
    hist, edges = np.histogram(e / e.mean(), bins=16, range=(0, 4), density=True)
    for k, hv in enumerate(hist):
        x0 = ox + k * bw / 16
        d.rectangle([x0 + S, oy + bh - hv * bh, x0 + bw / 16 - S, oy + bh], fill=(120, 170, 230))
    xs = np.linspace(0, 4, 60)
    d.line([(ox + x / 4 * bw, oy + bh - np.exp(-x) * bh) for x in xs], fill=(250, 200, 90), width=2 * S)
    im.resize((W, H), Image.LANCZOS).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
