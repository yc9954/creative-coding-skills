"""Spring-damper motion for UI/animation: exact critically damped spring (half-life parameter, after the
"Spring-Roll-Call" article on theorangeduck.com), under/over-damped exact springs and a naive semi-implicit Euler spring.
Checks settling, no-overshoot, frame-rate independence; plots x(t).
Usage: python3 springs.py --out springs.png"""
import argparse
import math
import numpy as np
from PIL import Image, ImageDraw


def halflife_to_damping(h):
    return 4.0 * math.log(2.0) / h            # d; the spring uses y = d / 2


def critical_spring(x, v, goal, halflife, dt):
    """Exact solution of x'' = -s (x-goal) - d v with s = d^2/4 (critical). Stable for ANY dt."""
    y = halflife_to_damping(halflife) / 2
    j0 = x - goal
    j1 = v + j0 * y
    e = math.exp(-y * dt)
    return e * (j0 + j1 * dt) + goal, e * (v - j1 * y * dt)


def damped_spring(x, v, goal, freq, zeta, dt):
    """Exact under-damped (zeta<1) / over-damped (zeta>1) spring, natural frequency freq (Hz)."""
    w = 2 * math.pi * freq
    j0, v0 = x - goal, v
    if zeta < 1:
        wd = w * math.sqrt(1 - zeta * zeta)
        a, b = j0, (v0 + zeta * w * j0) / wd
        e = math.exp(-zeta * w * dt)
        c, s = math.cos(wd * dt), math.sin(wd * dt)
        xn = e * (a * c + b * s)
        vn = e * ((-zeta * w) * (a * c + b * s) + (-a * wd * s + b * wd * c))
    else:
        r1 = -w * (zeta - math.sqrt(zeta * zeta - 1))
        r2 = -w * (zeta + math.sqrt(zeta * zeta - 1))
        c2 = (v0 - r1 * j0) / (r2 - r1)
        c1 = j0 - c2
        xn = c1 * math.exp(r1 * dt) + c2 * math.exp(r2 * dt)
        vn = c1 * r1 * math.exp(r1 * dt) + c2 * r2 * math.exp(r2 * dt)
    return xn + goal, vn


def euler_spring(x, v, goal, halflife, dt):
    """Naive semi-implicit Euler with the same stiffness/damping: fine at small dt, wrong at large dt."""
    d = halflife_to_damping(halflife)
    s = d * d / 4
    v = v + dt * (-s * (x - goal) - d * v)
    return x + dt * v, v


def run(fn, dt, T=1.5, **kw):
    x, v, ts, xs = 0.0, 0.0, [0.0], [0.0]
    for k in range(int(round(T / dt))):
        x, v = fn(x, v, 1.0, dt=dt, **kw)
        ts.append((k + 1) * dt); xs.append(x)
    return np.array(ts), np.array(xs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='springs.png')
    a = ap.parse_args()
    H = 0.15                                  # half-life in seconds
    curves = [
        ('critical exact, 60 fps', run(critical_spring, 1 / 60, halflife=H), (111, 207, 151)),
        ('critical exact, 8 fps', run(critical_spring, 1 / 8, halflife=H), (40, 120, 90)),
        ('euler, 60 fps', run(euler_spring, 1 / 60, halflife=H), (242, 201, 76)),
        ('euler, 8 fps (diverges, clipped)', run(euler_spring, 1 / 8, halflife=H), (235, 87, 87)),
        ('under-damped z=0.25', run(damped_spring, 1 / 60, freq=2.0, zeta=0.25), (86, 204, 242)),
        ('over-damped z=2', run(damped_spring, 1 / 60, freq=2.0, zeta=2.0), (187, 107, 217)),
    ]
    t60, x60 = curves[0][1]
    t8, x8 = curves[1][1]
    i_tol = np.argmax(np.abs(x60 - 1) < 1e-3)
    print(f'critical spring, half-life {H}s: within 1e-3 of target after {t60[i_tol]:.3f} s')
    print(f'  max overshoot = {max(x60.max() - 1, 0):.2e} (critical never overshoots from rest)')
    common = np.isin(np.round(t60, 9), np.round(t8, 9))
    dev = np.abs(x60[common] - x8[np.isin(np.round(t8, 9), np.round(t60, 9))]).max()
    print(f'  exact solution, 60 fps vs 8 fps at shared times: max |dx| = {dev:.2e} (frame-rate independent)')
    _, xe8 = curves[3][1]
    print(f'  semi-implicit euler at 8 fps: max |x - 1| over last 0.5 s = {np.abs(xe8[-4:] - 1).max():.3f}')
    print(f'  under-damped overshoot = {curves[4][1][1].max() - 1:.3f}')
    assert t60[i_tol] < 1.2 and x60.max() <= 1 + 1e-12 and dev < 1e-9
    W, Hh, S = 1000, 560, 2
    im = Image.new('RGB', (W * S, Hh * S), (250, 248, 243))
    d = ImageDraw.Draw(im)
    X0, Y0, PW, PH = 70 * S, 40 * S, 880 * S, 440 * S
    fx = lambda t: X0 + t / 1.5 * PW
    fy = lambda x: Y0 + PH * (1 - (x + 0.6) / 2.4)
    for g in (0.0, 1.0):
        d.line([fx(0), fy(g), fx(1.5), fy(g)], fill=(200, 196, 188), width=S)
    for k, (name, (t, x), col) in enumerate(curves):
        pts = [(fx(tt), fy(np.clip(xx, -0.6, 1.8))) for tt, xx in zip(t, x)]
        d.line(pts, fill=col, width=3 * S)
        if len(t) < 30:
            for p in pts:
                d.ellipse([p[0] - 4 * S, p[1] - 4 * S, p[0] + 4 * S, p[1] + 4 * S], fill=col)
        d.rectangle([X0 + (k % 3) * 300 * S, (500 + 26 * (k // 3)) * S,
                     X0 + (k % 3) * 300 * S + 20 * S, (512 + 26 * (k // 3)) * S], fill=col)
        d.text((X0 + (k % 3) * 300 * S + 28 * S, (498 + 26 * (k // 3)) * S), name, fill=(60, 60, 60),
               font_size=14 * S)
    d.text((10 * S, fy(1.0) - 8 * S), 'goal', fill=(90, 90, 90), font_size=13 * S)
    im.resize((W, Hh), Image.LANCZOS).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
