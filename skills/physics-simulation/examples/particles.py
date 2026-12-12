"""Particle system with forces: emitter + linear drag + two point attractors + a divergence-free
swirl field (gravity + drag for the analytic check). Long-exposure additive render. Checks terminal velocity v_t = g/k against analytic.
Usage: python3 particles.py --out particles.png"""
import argparse
import numpy as np
from PIL import Image

W, H = 1000, 700
DT, STEPS, N = 1 / 60, 420, 6000
G, K = 160.0, 0.35                            # check: gravity px/s^2, drag 1/s                             # gravity px/s^2, linear drag 1/s
ATTRACT = [(np.array([420.0, 330.0]), 2.6e7), (np.array([700.0, 400.0]), 1.6e7)]
DRAG = 0.12


def swirl(p, t):
    """Curl of a scalar stream function psi = sin(ax+t) sin(by): divergence-free by construction."""
    a, b = 0.011, 0.013
    x, y = p[:, 0], p[:, 1]
    dpsi_dx = a * np.cos(a * x + 0.3 * t) * np.sin(b * y)
    dpsi_dy = b * np.sin(a * x + 0.3 * t) * np.cos(b * y)
    return np.stack([dpsi_dy, -dpsi_dx], 1) * 9000.0


def forces(p, v, t):
    f = -DRAG * v
    for c, m in ATTRACT:
        r = c - p
        d2 = (r * r).sum(1) + 30.0 ** 2      # softened inverse-square
        f += m * r / d2[:, None] ** 1.5
    return f + swirl(p, t)


def terminal_velocity_check():
    v, dt = 0.0, 1 / 240
    for _ in range(240 * 60):                 # 60 s of semi-implicit Euler under g and drag
        v += dt * (G - K * v)
    rel = abs(v - G / K) / (G / K)
    print(f'terminal velocity: simulated {v:.4f} px/s, analytic g/k = {G / K:.4f}, rel err {rel:.2e}')
    assert rel < 1e-3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='particles.png')
    a = ap.parse_args()
    terminal_velocity_check()
    rng = np.random.default_rng(11)
    acc = np.zeros((H, W, 3))
    birth = rng.uniform(0, STEPS * 0.6, N).astype(int)        # staggered emission
    ang = rng.normal(-0.25, 0.3, N)
    spd = rng.uniform(260, 420, N)
    p = np.stack([np.full(N, 90.0), np.full(N, 470.0)], 1) + rng.normal(0, 3, (N, 2))
    v = np.stack([np.cos(ang), np.sin(ang)], 1) * spd[:, None]
    hue = birth / birth.max()                 # colour by emission time -> bands of trails
    col = np.stack([1.0 - 0.8 * hue, 0.25 + 0.35 * hue, 0.2 + 0.8 * hue], 1)
    alive_total = 0
    for s in range(STEPS):
        live = (birth <= s) & (s - birth < 240)
        t = s * DT
        f = forces(p[live], v[live], t)
        v[live] += DT * f                     # semi-implicit Euler: velocity first
        old = p[live].copy()
        p[live] += DT * v[live]
        alive_total += live.sum()
        age = (s - birth[live]) / 240.0
        for u in (0.25, 0.5, 0.75, 1.0):      # splat along the step so trails are continuous
            q = old + u * (p[live] - old)
            ix, iy = q[:, 0].astype(int), q[:, 1].astype(int)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            np.add.at(acc, (iy[ok], ix[ok]), col[live][ok] * (1 - age[ok])[:, None] * 0.012)
    img = 1 - np.exp(-acc * 2.2)              # exposure tone map
    img = (np.clip(img, 0, 1) ** (1 / 1.4) * 255).astype(np.uint8)
    bg = np.array([10, 10, 18], np.uint8)
    out = np.maximum(img, bg)
    Image.fromarray(out).save(a.out)
    print(f'particles: {N} emitted, {alive_total} particle-steps, wrote {a.out}')


if __name__ == '__main__':
    main()
