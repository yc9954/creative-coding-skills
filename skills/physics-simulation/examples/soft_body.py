"""Mass-spring soft bodies: a jelly lattice (structural + shear springs with damping) and a pressure
blob (ring of springs + ideal-gas pressure, P*A = const). Semi-implicit Euler with substeps.
Checks: both come to rest, the blob keeps its area, the jelly keeps its rest shape.
Usage: python3 soft_body.py --out soft_body.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

DT, SUB, FRAMES = 1 / 60, 16, 420
GRAV, FLOOR = 900.0, 520.0                       # px/s^2 (y down), floor height (px)


def lattice(x0, y0, n=7, s=22.0):
    i, j = np.meshgrid(np.arange(n), np.arange(n))
    p = np.stack([x0 + i.ravel() * s, y0 + j.ravel() * s], 1).astype(float)
    idx = (j * n + i).ravel(); i, j = i.ravel(), j.ravel()
    e = []
    for di, dj in [(1, 0), (0, 1), (1, 1), (1, -1)]:
        ok = (i + di < n) & (j + dj >= 0) & (j + dj < n)
        e.append(np.stack([idx[ok], ((j + dj) * n + i + di)[ok]], 1))
    e = np.concatenate(e)
    return p, e, np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1)


def ring(cx, cy, r=70.0, n=40):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    p = np.stack([cx + r * np.cos(th), cy + r * np.sin(th)], 1)
    e = np.stack([np.arange(n), (np.arange(n) + 1) % n], 1)
    return p, e, np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1)


def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * abs((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def spring_forces(p, v, e, rest, k, c):
    d = p[e[:, 1]] - p[e[:, 0]]
    L = np.linalg.norm(d, axis=1)
    n = d / L[:, None]
    rel = ((v[e[:, 1]] - v[e[:, 0]]) * n).sum(1)
    f = (k * (L - rest) + c * rel)[:, None] * n   # Hooke + damping along the spring
    F = np.zeros_like(p)
    np.add.at(F, e[:, 0], f); np.add.at(F, e[:, 1], -f)
    return F


def pressure_forces(p, nRT):
    """Ideal gas: pressure = nRT / area, pushes each edge outward along its normal (length-weighted)."""
    P = nRT / area(p)
    d = np.roll(p, -1, 0) - p                    # edge vectors (counter-clockwise ring)
    nrm = np.stack([d[:, 1], -d[:, 0]], 1)        # outward normal * edge length (y-down screen coords)
    f = 0.5 * P * nrm
    return f + np.roll(f, 1, 0)


def step(bodies, t):
    for b in bodies:
        h = DT / SUB
        for _ in range(SUB):
            F = spring_forces(b['p'], b['v'], b['e'], b['rest'], b['k'], b['c'])
            if 'nRT' in b:
                F += pressure_forces(b['p'], b['nRT'])
            F[:, 1] += GRAV                       # unit mass per particle
            F -= 1.5 * b['v']                     # air drag (the gas blob is a bouncy ball otherwise)
            b['v'] += h * F
            b['p'] += h * b['v']
            hit = b['p'][:, 1] > FLOOR            # floor contact with friction
            b['p'][hit, 1] = FLOOR
            b['v'][hit, 1] = np.minimum(b['v'][hit, 1], 0.0)   # inelastic contact: kill inward speed
            b['v'][hit, 0] *= 0.97                               # friction


def outline(b):
    if 'nRT' in b:
        return b['p']
    n = int(round(np.sqrt(len(b['p']))))
    G = b['p'].reshape(n, n, 2)
    return np.concatenate([G[0], G[:, -1], G[-1][::-1], G[::-1, 0]])


def draw(d, bodies, S, ghost):
    for b in bodies:
        poly = [tuple(q * S) for q in outline(b)]
        if ghost:
            light = tuple(int(c * 0.35 + 245 * 0.65) for c in b['col'])
            d.line(poly + [poly[0]], fill=light, width=2 * S, joint='curve')
            continue
        d.polygon(poly, fill=b['col'])
        dark = tuple(int(c * 0.6) for c in b['col'])
        for i, j in b['e']:                       # show the springs so deformation is visible
            d.line([tuple(b['p'][i] * S), tuple(b['p'][j] * S)], fill=dark, width=S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='soft_body.png')
    a = ap.parse_args()
    p1, e1, r1 = lattice(140, 60)
    c1 = p1.mean(0)                               # tilt the jelly 30 degrees so it lands on a corner
    R = np.array([[np.cos(0.52), -np.sin(0.52)], [np.sin(0.52), np.cos(0.52)]])
    p1 = (p1 - c1) @ R.T + c1
    p2, e2, r2 = ring(700, 120)
    jelly = dict(p=p1, v=np.zeros_like(p1), e=e1, rest=r1, k=6000.0, c=30.0, col=(232, 90, 70))
    A0, P0, K = area(p2), 600.0, 20000.0
    # pre-stressed skin: shorten rest lengths so spring tension balances the gas at the start radius
    blob = dict(p=p2, v=np.zeros_like(p2), e=e2, rest=r2 - P0 * 70.0 / K, k=K, c=60.0, col=(60, 130, 210))
    blob['v'][:, 0] = -220.0
    blob['nRT'] = A0 * P0                         # P * A = const: higher = stiffer, rounder blob
    bodies = [jelly, blob]
    W, H, S = 900, 560, 2
    im = Image.new('RGB', (W * S, H * S), (245, 242, 235))
    d = ImageDraw.Draw(im)
    for f in range(FRAMES):
        step(bodies, f * DT)
        if f < 90 and f % 6 == 0:
            draw(d, bodies, S, ghost=True)
    draw(d, bodies, S, ghost=False)
    d.rectangle([0, FLOOR * S, W * S, H * S], fill=(60, 58, 70))
    vmax = max(np.linalg.norm(b['v'], axis=1).max() for b in bodies)
    A = area(blob['p'])
    sh = np.abs(np.linalg.norm(jelly['p'][e1[:, 0]] - jelly['p'][e1[:, 1]], axis=1) - r1) / r1
    print(f'soft bodies after {FRAMES} frames ({SUB} substeps/frame):')
    print(f'  max particle speed = {vmax:.2f} px/s   blob area / rest area = {A / A0:.4f}')
    print(f'  jelly spring strain: mean {sh.mean() * 100:.2f} %  max {sh.max() * 100:.2f} %')
    assert vmax < 5.0 and abs(A / A0 - 1) < 0.1 and sh.mean() < 0.05
    im.resize((W, H), Image.LANCZOS).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
