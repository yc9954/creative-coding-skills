"""N-body orbits with leapfrog (kick-drift-kick) + Plummer softening. Draws glowing trails and checks
energy drift and angular momentum (leapfrog vs explicit Euler).
Usage: python3 nbody.py --out nbody.png"""
import argparse
import numpy as np
from PIL import Image

EPS = 0.02                                     # softening length


def accel(x, m):
    r = x[None, :, :] - x[:, None, :]          # r_ij = x_j - x_i
    d2 = (r ** 2).sum(-1) + EPS ** 2
    inv = d2 ** -1.5
    np.fill_diagonal(inv, 0.0)
    return (r * (m[None, :, None] * inv[:, :, None])).sum(1)   # G = 1


def energy(x, v, m):
    r = np.sqrt(((x[None] - x[:, None]) ** 2).sum(-1) + EPS ** 2)
    iu = np.triu_indices(len(m), 1)
    return 0.5 * (m * (v ** 2).sum(1)).sum() - (m[:, None] * m[None] / r)[iu].sum()


def ang_mom(x, v, m):
    return (m * (x[:, 0] * v[:, 1] - x[:, 1] * v[:, 0])).sum()


def initial():
    """Heavy star + 6 planets on near-circular orbits + a bound binary pair."""
    m = [1.0]; x = [[0, 0]]; v = [[0, 0]]
    rng = np.random.default_rng(5)
    for k, r in enumerate([0.35, 0.55, 0.8, 1.05, 1.3, 1.6]):
        th = rng.uniform(0, 2 * np.pi)
        vc = np.sqrt(1.0 / r) * rng.uniform(0.92, 1.05)
        m.append(rng.uniform(1e-5, 4e-4))
        x.append([r * np.cos(th), r * np.sin(th)])
        v.append([-vc * np.sin(th), vc * np.cos(th)])
    # binary: two small masses orbiting each other while orbiting the star at r = 2.0
    R, sep, mb = 2.0, 0.08, 2e-3
    vc = np.sqrt(1.0 / R)
    vb = np.sqrt(mb / (2 * sep))               # relative circular speed of each component (approx.)
    for s in (1, -1):
        m.append(mb)
        x.append([R + s * sep / 2, 0])
        v.append([0, vc + s * vb])
    m, x, v = np.array(m), np.array(x, float), np.array(v, float)
    v -= (m[:, None] * v).sum(0) / m.sum()     # zero total momentum
    return x, v, m


def run(method, steps, dt, trail=None):
    x, v, m = initial()
    E0, L0 = energy(x, v, m), ang_mom(x, v, m)
    a = accel(x, m)
    for s in range(steps):
        if method == 'leapfrog':
            v += 0.5 * dt * a
            x += dt * v
            a = accel(x, m)
            v += 0.5 * dt * a
        else:                                   # explicit Euler
            a = accel(x, m)
            x, v = x + dt * v, v + dt * a
        if trail is not None:
            trail.append(x.copy())
    return abs(energy(x, v, m) - E0) / abs(E0), abs(ang_mom(x, v, m) - L0) / abs(L0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='nbody.png')
    a = ap.parse_args()
    dt, steps = 0.002, 6000
    trail = []
    dE, dL = run('leapfrog', steps, dt, trail)
    eE, eL = run('euler', steps, dt)
    print(f'n-body: 9 bodies, dt={dt}, {steps} steps')
    print(f'  leapfrog  |dE/E0| = {dE:.2e}   |dL/L0| = {dL:.2e}')
    print(f'  euler     |dE/E0| = {eE:.2e}   |dL/L0| = {eL:.2e}')
    assert dE < 1e-3 and dL < 1e-10 and eE > 10 * dE
    W = H = 900
    img = np.zeros((H, W, 3))
    T = np.array(trail)                         # (steps, n, 2)
    cols = np.array([[1, .9, .6], [.9, .4, .3], [1, .7, .3], [.4, .8, 1], [.5, 1, .7], [.8, .5, 1],
                     [1, .5, .7], [.3, .9, .9], [.3, .9, .9]])
    for k in range(T.shape[1]):
        px = (W / 2 + T[:, k, 0] * W / 4.8).astype(int)
        py = (H / 2 - T[:, k, 1] * W / 4.8).astype(int)
        ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
        fade = np.linspace(0.15, 1.0, len(px))[ok]
        np.add.at(img, (py[ok], px[ok]), cols[k] * fade[:, None] * (0.03 if k == 0 else 0.6))
    glow = img.copy()
    for _ in range(3):                          # cheap blur for a glow layer
        glow = (glow + np.roll(glow, 1, 0) + np.roll(glow, -1, 0) + np.roll(glow, 1, 1) + np.roll(glow, -1, 1)) / 5
    out = 1 - np.exp(-(img + 2.5 * glow) * 1.8)
    out = (np.clip(out, 0, 1) ** 0.8 * 255).astype(np.uint8)
    yy, xx = np.mgrid[:H, :W]
    sun = np.exp(-((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / 90.0)
    out = np.maximum(out, (sun[..., None] * np.array([255, 235, 190])).astype(np.uint8))
    Image.fromarray(np.maximum(out, 8)).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
