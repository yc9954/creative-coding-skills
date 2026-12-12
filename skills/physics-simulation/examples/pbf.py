"""Position Based Fluids (Macklin & Mueller 2013), 2D dam break with ~600 particles in numpy
(brute-force neighbour pairs once per frame; use a grid hash beyond ~2k particles). Density constraint C = rho/rho0 - 1,
lambda with CFM relaxation, s_corr anti-clumping, XSPH viscosity.
Prints density error vs solver iterations; renders three snapshots coloured by speed.
Usage: python3 pbf.py --out pbf.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

SP, Hk = 0.02, 0.045                           # particle spacing, kernel radius (m)
BOX = (1.2, 0.8)
DT, FRAMES, ITERS = 1 / 90, 200, 4
EPS_CFM, K_CORR, DQ = 200.0, 1e-4, 0.2 * Hk
POLY6 = 4 / (np.pi * Hk ** 8)                  # 2D kernel normalisations
SPIKY = -30 / (np.pi * Hk ** 5)


def W(r2):
    return np.where(r2 < Hk * Hk, POLY6 * (Hk * Hk - r2) ** 3, 0.0)


def gradW(d, r):
    """Spiky kernel gradient, d = p_i - p_j, r = |d|."""
    mag = np.where((r < Hk) & (r > 1e-9), SPIKY * (Hk - r) ** 2 / np.maximum(r, 1e-9), 0.0)
    return mag[..., None] * d


def pairs(p):
    """Neighbour pairs (i, j), i != j, within the kernel radius. Brute force, once per frame."""
    d2 = ((p[:, None] - p[None]) ** 2).sum(-1)
    i, j = np.nonzero(d2 < (1.2 * Hk) ** 2)
    keep = i != j
    return i[keep], j[keep]


def density(p, i, j):
    r2 = ((p[i] - p[j]) ** 2).sum(1)
    return np.bincount(i, W(r2), len(p)) + W(np.array(0.0))   # unit mass, self term included


def solve(p, rho0, iters, i, j):
    n = len(p)
    for _ in range(iters):
        d = p[i] - p[j]
        r = np.sqrt((d ** 2).sum(1))
        C = density(p, i, j) / rho0 - 1
        g = gradW(d, r) / rho0                 # grad wrt p_i of C_i from neighbour j
        gs = np.stack([np.bincount(i, g[:, 0], n), np.bincount(i, g[:, 1], n)], 1)
        denom = np.bincount(i, (g ** 2).sum(1), n) + (gs ** 2).sum(1)
        lam = -C / (denom + EPS_CFM)           # CFM relaxation keeps sparse particles stable
        scorr = -K_CORR * (W(r * r) / W(np.array(DQ * DQ))) ** 4
        contrib = (lam[i] + lam[j] + scorr)[:, None] * g
        p += np.stack([np.bincount(i, contrib[:, 0], n), np.bincount(i, contrib[:, 1], n)], 1)
        p[:] = np.clip(p, [0.005, 0.005], [BOX[0] - 0.005, BOX[1] - 0.005])
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='pbf.png')
    a = ap.parse_args()
    gx, gy = np.meshgrid(np.arange(20), np.arange(30))
    x = np.stack([0.02 + gx.ravel() * SP, 0.02 + gy.ravel() * SP], 1)
    x += np.random.default_rng(1).normal(0, 1e-4, x.shape)   # break the perfect lattice
    v = np.zeros_like(x)
    lat = np.stack(np.meshgrid(np.arange(-3, 4), np.arange(-3, 4)), -1).reshape(-1, 2) * SP
    rho0 = W((lat ** 2).sum(1)).sum()          # rest density of a full lattice
    snaps = []
    for f in range(FRAMES):
        v[:, 1] -= 9.81 * DT
        p = x + DT * v                         # predict
        i, j = pairs(p)
        if f == 60:                            # convergence study on one real predicted state
            print('density error (mean max(C,0)) vs iterations at frame 60:')
            errs = []
            for it in (0, 1, 2, 4, 8, 16):
                q = solve(p.copy(), rho0, it, i, j)
                errs.append(np.maximum(density(q, i, j) / rho0 - 1, 0).mean())
                print(f'  iters={it:2d}  {errs[-1] * 100:6.3f} %')
            assert errs[-1] < errs[0] * 0.5
        p = solve(p, rho0, ITERS, i, j)
        v = (p - x) / DT
        wv = W(((p[i] - p[j]) ** 2).sum(1)) / rho0  # XSPH viscosity: blend towards neighbour velocities
        dv = wv[:, None] * (v[j] - v[i])
        v += 0.01 * np.stack([np.bincount(i, dv[:, 0], len(v)), np.bincount(i, dv[:, 1], len(v))], 1)
        x = p
        if f in (8, 55, FRAMES - 1):
            snaps.append((x.copy(), np.linalg.norm(v, axis=1)))
    inside = np.all((x >= 0) & (x <= BOX), axis=1).all()
    print(f'pbf: {len(x)} particles, {FRAMES} frames, all inside box: {inside}')
    assert inside
    S, Wp, Hp = 2, 420, 300
    im = Image.new('RGB', (3 * Wp * S + 40 * S, Hp * S + 20 * S), (238, 236, 230))
    dr = ImageDraw.Draw(im)
    for k, (pos, spd) in enumerate(snaps):
        ox = (10 + k * (Wp + 10)) * S
        dr.rectangle([ox, 10 * S, ox + Wp * S, (10 + Hp) * S], fill=(24, 28, 40))
        sc = Wp / BOX[0]
        for (px, py), s in zip(pos, spd):
            t = min(s / 2.5, 1)
            col = (int(40 + 215 * t), int(120 + 110 * t), int(230 - 120 * t))
            cx, cy = ox + px * sc * S, (10 + Hp - py * sc) * S
            dr.ellipse([cx - 4 * S, cy - 4 * S, cx + 4 * S, cy + 4 * S], fill=col)
    im.resize((im.width // S, im.height // S), Image.LANCZOS).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
