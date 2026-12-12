"""Verlet rope (Jakobsen-style position-based constraints) swinging over a round obstacle.
Draws a chronophotograph (every 6th frame) and checks stick-constraint error + obstacle penetration.
Usage: python3 verlet_rope.py --out verlet_rope.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

W, H, S = 900, 600, 2
N, SEG = 36, 12.0                     # points, rest length (px)
GRAV = np.array([0.0, 1400.0])        # px/s^2 (y down)
DT, SUB, ITERS, FRAMES = 1 / 60, 8, 10, 150   # substeps beat extra iterations for long chains
OBST_C, OBST_R = np.array([690.0, 330.0]), 65.0
ANCHOR = np.array([440.0, 110.0])


def satisfy(p, pinned):
    """One Gauss-Seidel pass over all sticks, then collisions (projection)."""
    for i in range(N - 1):
        d = p[i + 1] - p[i]
        L = np.hypot(*d)
        corr = (L - SEG) / L * d
        wa, wb = (0.0, 1.0) if (i == 0 and pinned) else (0.5, 0.5)
        p[i] += wa * corr
        p[i + 1] -= wb * corr
    # obstacle: push points out to the surface (minimum displacement)
    r = p - OBST_C
    dist = np.hypot(r[:, 0], r[:, 1])
    inside = dist < OBST_R + 3
    p[inside] = OBST_C + r[inside] / dist[inside, None] * (OBST_R + 3)
    p[:, 1] = np.minimum(p[:, 1], H - 20)  # floor
    if pinned:
        p[0] = ANCHOR


def stick_error(p):
    L = np.hypot(*(p[1:] - p[:-1]).T)
    return np.abs(L - SEG).max() / SEG


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='verlet_rope.png')
    a = ap.parse_args()
    p = ANCHOR + np.stack([np.arange(N) * SEG, np.zeros(N)], 1)  # start horizontal
    prev = p.copy()
    im = Image.new('RGB', (W * S, H * S), (245, 241, 232))
    d = ImageDraw.Draw(im)
    d.ellipse([*(OBST_C - OBST_R) * S, *(OBST_C + OBST_R) * S], fill=(40, 44, 60))
    d.rectangle([0, (H - 18) * S, W * S, H * S], fill=(210, 204, 190))
    worst, errs = 0.0, []
    for f in range(FRAMES):
        # Verlet: x' = x + (x - x_prev) * damping + a dt^2 ; velocity is implicit
        h = DT / SUB
        for _ in range(SUB):
            new = p + (p - prev) * 0.999 + GRAV * h * h
            prev, p = p, new
            for _ in range(ITERS):
                satisfy(p, pinned=True)
        errs.append(stick_error(p))
        worst = max(worst, errs[-1])
        if f % 6 == 0:
            t = f / FRAMES
            col = tuple(int(c) for c in (np.array([230, 80, 60]) * (1 - t) + np.array([40, 110, 200]) * t))
            d.line([tuple(q * S) for q in p], fill=col, width=int(2 * S), joint='curve')
    d.line([tuple(q * S) for q in p], fill=(20, 20, 20), width=int(4 * S), joint='curve')
    d.ellipse([*(ANCHOR - 6) * S, *(ANCHOR + 6) * S], fill=(20, 20, 20))
    pen = OBST_R - np.hypot(*(p - OBST_C).T).min()
    print(f'rope: {N} points, {SUB} substeps x {ITERS} iterations per frame, {FRAMES} frames')
    print(f'  stick error after relaxation: worst frame {worst * 100:.2f} %, '
          f'mean {np.mean(errs) * 100:.3f} %, last frame {errs[-1] * 100:.4f} % of rest length')
    print(f'  final max penetration into obstacle = {max(pen, 0):.3f} px')
    assert worst < 0.1 and np.mean(errs) < 0.01 and pen <= 0.0
    im.resize((W, H), Image.LANCZOS).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
