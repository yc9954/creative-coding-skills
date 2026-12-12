"""Integrator shoot-out: pendulum + Kepler orbit under explicit Euler, semi-implicit (symplectic)
Euler, velocity Verlet and RK4. Prints relative energy drift, draws phase portraits.
Usage: python3 integrators.py --out integrators.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

G_L = 9.81  # g / L for a 1 m pendulum


def pend_acc(th):
    return -G_L * np.sin(th)


def pend_energy(th, w):
    return 0.5 * w * w + G_L * (1 - np.cos(th))


def step(method, x, v, acc, dt):
    if method == 'euler':                       # explicit: uses old v and old a -> gains energy
        return x + v * dt, v + acc(x) * dt
    if method == 'symplectic':                  # semi-implicit: update v first, then x with new v
        v = v + acc(x) * dt
        return x + v * dt, v
    if method == 'verlet':                      # velocity Verlet (kick-drift-kick), 2nd order, symplectic
        vh = v + 0.5 * dt * acc(x)
        x = x + dt * vh
        return x, vh + 0.5 * dt * acc(x)
    if method == 'rk4':                         # 4th order, not symplectic: tiny but steady drift
        k1x, k1v = v, acc(x)
        k2x, k2v = v + 0.5 * dt * k1v, acc(x + 0.5 * dt * k1x)
        k3x, k3v = v + 0.5 * dt * k2v, acc(x + 0.5 * dt * k2x)
        k4x, k4v = v + dt * k3v, acc(x + dt * k3x)
        return (x + dt / 6 * (k1x + 2 * k2x + 2 * k3x + k4x),
                v + dt / 6 * (k1v + 2 * k2v + 2 * k3v + k4v))
    raise ValueError(method)


def kepler_acc(p):
    r = np.linalg.norm(p)
    return -p / r ** 3                          # GM = 1


def kepler_energy(p, v):
    return 0.5 * v @ v - 1 / np.linalg.norm(p)


def panel(im, col, row, u, v, color, label, sun=None, S=2, size=280):
    """Draw a polyline (u, v in [-1, 1]) into its own clipped panel and paste it into im."""
    p = Image.new('RGB', (size * S, size * S), (22, 23, 30))
    d = ImageDraw.Draw(p)
    px = size * S / 2 * (1 + 0.9 * u)
    py = size * S / 2 * (1 - 0.9 * v)
    d.line(list(zip(px, py)), fill=color, width=S)
    if sun:
        cx, cy = size * S / 2 * (1 + 0.9 * sun[0]), size * S / 2 * (1 - 0.9 * sun[1])
        d.ellipse([cx - 6 * S, cy - 6 * S, cx + 6 * S, cy + 6 * S], fill=(255, 236, 190))
    d.text((8 * S, 6 * S), label, fill=(210, 210, 220), font_size=13 * S)
    im.paste(p, ((20 + col * 295) * S, (20 + row * 300) * S))


METHODS = ['euler', 'symplectic', 'verlet', 'rk4']
COLORS = [(235, 87, 87), (242, 201, 76), (111, 207, 151), (86, 204, 242)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='integrators.png')
    a = ap.parse_args()
    S = 2                                       # supersample for anti-aliased lines
    W, H = 1200, 620
    im = Image.new('RGB', (W * S, H * S), (14, 15, 19))
    dt, steps = 0.05, 4000                      # 200 s of pendulum at a coarse 20 Hz step
    print(f'pendulum: theta0=2.0 rad, dt={dt}, {steps} steps')
    for k, m in enumerate(METHODS):
        th, w = 2.0, 0.0
        e0 = pend_energy(th, w)
        pts, drift = [], 0.0
        for _ in range(steps):
            th, w = step(m, th, w, pend_acc, dt)
            drift = max(drift, abs(pend_energy(th, w) - e0) / e0)
            pts.append((th, w))
        print(f'  {m:11s} max |dE|/E0 = {drift:.3e}')
        if m == 'euler':
            assert drift > 1.0, 'explicit Euler should blow up'
        if m in ('symplectic', 'verlet'):
            assert drift < 0.2, 'symplectic schemes keep energy bounded'
        P = np.array(pts)                       # phase portrait (theta, omega)
        panel(im, k, 0, P[:, 0] / 4, P[:, 1] / 12, COLORS[k], f'{m}  pendulum  dE={drift:.1e}')
    # Kepler orbit, eccentricity 0.6, 20 orbits
    dt = 0.01
    print('kepler: e=0.6, a=1, dt=0.01, 20 orbits')
    for k, m in enumerate(METHODS):
        p, v = np.array([0.4, 0.0]), np.array([0.0, np.sqrt(1.6 / 0.4)])  # perihelion r=a(1-e)
        e0 = kepler_energy(p, v)
        pts, drift = [], 0.0
        for _ in range(int(20 * 2 * np.pi / dt)):
            p, v = step(m, p, v, kepler_acc, dt)
            drift = max(drift, abs(kepler_energy(p, v) - e0) / abs(e0))
            pts.append(p.copy())
        print(f'  {m:11s} max |dE|/|E0| = {drift:.3e}')
        P = np.array(pts)
        panel(im, k, 1, (P[:, 0] + 0.6) / 1.25, P[:, 1] / 1.25, COLORS[k], f'{m}  orbit  dE={drift:.1e}',
              sun=(0.6 / 1.25, 0))
        if m == 'verlet':
            assert drift < 1e-2
    im.resize((W, H), Image.LANCZOS).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
