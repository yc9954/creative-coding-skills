"""3D Verlet cloth (structural + shear sticks) pinned at two corners, blown by a deterministic wind.
Prints constraint error vs relaxation iterations, renders the final cloth with flat shading.
Usage: python3 verlet_cloth.py --out verlet_cloth.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

NX, NY, REST = 36, 26, 0.04                 # 36 x 26 particles, 4 cm spacing (metres)
DT, FRAMES = 1 / 60, 180
GRAV = np.array([0.0, -9.81, 0.0])


def build():
    i, j = np.meshgrid(np.arange(NX), np.arange(NY))
    p = np.stack([(i - (NX - 1) / 2) * REST, 0.6 + 0 * j, -j * REST], -1).reshape(-1, 3).astype(float)
    i, j, idx = i.ravel(), j.ravel(), np.arange(NX * NY)
    groups = []                               # edge sets with no shared vertex -> exact vectorized Gauss-Seidel
    for di, dj in [(1, 0), (0, 1), (1, 1), (1, -1)]:   # structural + shear sticks
        ok = (i + di < NX) & (j + dj >= 0) & (j + dj < NY)
        colour = (j if di == 0 else i) % 2
        for c in (0, 1):
            m = ok & (colour == c)
            e = np.stack([idx[m], ((j + dj) * NX + i + di)[m]], 1)
            groups.append((e, np.linalg.norm(p[e[:, 1]] - p[e[:, 0]], axis=1)))
    w = np.ones(NX * NY)
    w[[0, NX - 1]] = 0.0                      # inverse mass 0 = pinned corners
    return p, groups, w


def relax(p, groups, w):
    for e, rest in groups:
        a, b = e[:, 0], e[:, 1]
        d = p[b] - p[a]
        L = np.linalg.norm(d, axis=1)
        ws = w[a] + w[b]
        corr = ((L - rest) / np.maximum(L * ws, 1e-12))[:, None] * d
        p[a] += w[a, None] * corr
        p[b] -= w[b, None] * corr


def strain_of(p, groups):
    s = [np.abs(np.linalg.norm(p[e[:, 1]] - p[e[:, 0]], axis=1) - r) / r for e, r in groups]
    return np.concatenate(s)


def simulate(iters, sub=4, frames=FRAMES):
    p, groups, w = build()
    prev = p.copy()
    h = DT / sub
    for f in range(frames * sub):
        t = f * h
        wind = np.array([0.5 * np.sin(1.3 * t), 0.0, 1.5 + 1.2 * np.sin(0.7 * t)])
        flutter = 1.0 + 0.5 * np.sin(30 * p[:, 0:1] + 5 * t)
        acc = GRAV + wind * flutter
        new = p + (p - prev) * 0.998 + acc * h * h * w[:, None]
        prev, p = p, new
        for _ in range(iters):
            relax(p, groups, w)
    return p, strain_of(p, groups)


def render(p, out):
    W, H, S = 900, 700, 2
    im = Image.new('RGB', (W * S, H * S), (18, 20, 28))
    d = ImageDraw.Draw(im)
    cam, look = np.array([1.5, 0.5, 2.4]), np.array([0.0, 0.05, -0.1])   # look-at perspective camera
    fwd = (look - cam) / np.linalg.norm(look - cam)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    q = p - cam
    z = q @ fwd
    sx = W * S / 2 + (q @ right) / z * 1100 * S
    sy = H * S * 0.5 - (q @ up) / z * 1100 * S
    G = p.reshape(NY, NX, 3)
    quads = []
    for j in range(NY - 1):
        for i in range(NX - 1):
            k = [j * NX + i, j * NX + i + 1, (j + 1) * NX + i + 1, (j + 1) * NX + i]
            n = np.cross(G[j, i + 1] - G[j, i], G[j + 1, i] - G[j, i])
            n /= np.linalg.norm(n) + 1e-12
            shade = 0.25 + 0.75 * abs(n @ np.array([0.3, 0.8, 0.5]) / np.linalg.norm([0.3, 0.8, 0.5]))
            check = 0.85 if (i // 4 + j // 4) % 2 else 1.0
            quads.append((z[k].mean(), [(sx[m], sy[m]) for m in k], shade * check))
    for _, poly, s in sorted(quads, key=lambda t: -t[0]):   # painter's algorithm
        d.polygon(poly, fill=(int(232 * s), int(98 * s), int(70 * s)))
    for m in (0, NX - 1):
        d.ellipse([sx[m] - 7 * S, sy[m] - 7 * S, sx[m] + 7 * S, sy[m] + 7 * S], fill=(240, 240, 240))
    im.resize((W, H), Image.LANCZOS).save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='verlet_cloth.png')
    a = ap.parse_args()
    print(f'cloth {NX}x{NY}, {FRAMES} frames, strain after relaxation vs iterations per frame:')
    prev_max = np.inf
    for it in (1, 2, 4, 8):
        p, strain = simulate(it)
        print(f'  4 substeps x {it} iters  mean strain={strain.mean() * 100:7.3f} %  max strain={strain.max() * 100:7.3f} %')
        assert strain.max() < prev_max, 'more iterations must reduce constraint error'
        prev_max = strain.max()
    assert strain.mean() < 0.01
    render(p, a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
