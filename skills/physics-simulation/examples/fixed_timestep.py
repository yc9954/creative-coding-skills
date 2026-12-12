"""Fixed-timestep accumulator loop ("Fix Your Timestep", Glenn Fiedler) vs variable dt.
The same bouncing-ball sim is driven by three render clocks (60 Hz, 144 Hz, jittery). With a fixed
physics step the final state is bit-identical on every clock; with dt = frame time it is not.
Usage: python3 fixed_timestep.py --out fixed_timestep.png"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

PHYS_DT, T_END, MAX_FRAME = 1 / 120, 6.0, 0.25
N_TOTAL = int(round(T_END / PHYS_DT))            # count steps as integers, never by summing floats


def integrate(s, dt):
    """Ball: gravity + quadratic drag + bouncy floor. Deliberately nonlinear so errors show."""
    y, v = s
    a = -9.81 - 0.05 * v * abs(v)
    v = v + a * dt
    y = y + v * dt
    if y < 0:
        y, v = -y, -0.85 * v
    return (y, v)


def frame_times(kind, rng):
    if kind == '60 Hz':
        return np.full(int(T_END * 60), 1 / 60)
    if kind == '144 Hz':
        return np.full(int(T_END * 144), 1 / 144)
    ft = rng.uniform(0.004, 0.045, 2000)          # jittery: 4-45 ms frames
    return ft[: np.searchsorted(np.cumsum(ft), T_END)]


def run_fixed(fts):
    s = prev = (3.0, 0.0)
    acc, n, samples = 0.0, 0, []
    for ft in fts:
        acc += min(ft, MAX_FRAME)                 # clamp: avoids the spiral of death
        while acc >= PHYS_DT and n < N_TOTAL:
            prev, s = s, integrate(s, PHYS_DT)
            n += 1
            acc -= PHYS_DT
        alpha = min(acc / PHYS_DT, 1.0)           # render between the last two states
        samples.append((n * PHYS_DT + acc, prev[0] * (1 - alpha) + s[0] * alpha))
    while n < N_TOTAL:                            # finish to the same step count for comparison
        s = integrate(s, PHYS_DT); n += 1
    return s, samples


def run_variable(fts):
    s, t, samples = (3.0, 0.0), 0.0, []
    for ft in fts:
        s = integrate(s, ft); t += ft
        samples.append((t, s[0]))
    return s, samples


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='fixed_timestep.png')
    a = ap.parse_args()
    rng = np.random.default_rng(9)
    clocks = ['60 Hz', '144 Hz', 'jittery']
    fts = {k: frame_times(k, rng) for k in clocks}
    fixed = {k: run_fixed(fts[k]) for k in clocks}
    var = {k: run_variable(fts[k]) for k in clocks}
    ref = fixed['60 Hz'][0]
    print(f'physics dt = 1/{round(1 / PHYS_DT)} s, {T_END} s of a bouncing ball')
    for k in clocks:
        same = fixed[k][0] == ref
        print(f'  fixed step, {k:8s} render clock: final y = {fixed[k][0][0]:.12f}  bit-identical: {same}')
        assert same
    ys = [var[k][1][-1][1] for k in clocks]
    for k, y in zip(clocks, ys):
        print(f'  dt = frame time, {k:8s}: y at t~{var[k][1][-1][0]:.3f} s = {y:.6f}')
    W, H, S = 1000, 520, 2
    im = Image.new('RGB', (W * S, H * S), (250, 249, 245))
    d = ImageDraw.Draw(im)
    fx = lambda t: (40 + t / T_END * 920) * S
    fy = lambda y: (230 - y / 3.2 * 190) * S
    gy = lambda y: (490 - y / 3.2 * 190) * S
    cols = {'60 Hz': (235, 87, 87), '144 Hz': (60, 140, 220), 'jittery': (90, 170, 100)}
    d.text((40 * S, 12 * S), 'fixed physics step + interpolation (three render clocks overlap)',
           fill=(60, 60, 60), font_size=14 * S)
    d.text((40 * S, 272 * S), 'dt = frame time (runs drift apart)', fill=(60, 60, 60), font_size=14 * S)
    for k in clocks:
        d.line([(fx(t), fy(y)) for t, y in fixed[k][1]], fill=cols[k], width=2 * S)
        d.line([(fx(t), gy(y)) for t, y in var[k][1]], fill=cols[k], width=2 * S)
        d.text((fx(5.2), gy(3.0) + 18 * S * clocks.index(k)), k, fill=cols[k], font_size=13 * S)
    d.line([fx(0), fy(0), fx(T_END), fy(0)], fill=(180, 180, 180), width=S)
    d.line([fx(0), gy(0), fx(T_END), gy(0)], fill=(180, 180, 180), width=S)
    im.resize((W, H), Image.LANCZOS).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
