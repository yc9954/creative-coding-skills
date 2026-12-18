#!/usr/bin/env python3
"""Harmonographs: drawings made by decaying pendulums.

A lateral harmonograph swings the pen along one axis and the paper along the other; a fuller one has two
pendulums per axis (pen + paper) and sometimes a rotary pendulum that moves the table in a circle. Each
pendulum is a damped sine, so the pen is

    x(t) = sum_i A_i sin(f_i t + p_i) exp(-d_i t)
    y(t) = sum_j B_j sin(g_j t + q_j) exp(-e_j t)
    rotary term:  (x, y) += R exp(-d t) (cos(f t + p), +-sin(f t + p))

Frequencies near small whole-number ratios (1:1, 2:1, 3:2) make the classic figures; a slight detuning
(2 vs 2.01, as in Keith Peters' "Coding Curves 05") makes the figure turn slowly as it shrinks.

Notes this file measures:
  - detuning by delta turns the 1:1 figure through line -> ellipse -> line every pi / delta in t.
  - damping d shrinks the drawing as exp(-d t): once A exp(-d t) is under half a pixel the rest of the
    points land on the same pixel. With A = 390 px, d = 0.001 that happens at t = ln(780)/d ~ 6659, so
    drawing to t = 100000 (step 0.01) spends 93% of ten million points on nothing.
  - a rotary pendulum is a circle; a lateral swing is two counter-rotating circles of half the size, so
    harmonographs and Fourier epicycles (fourier_epicycles.py) are the same maths with damping added.
  - real pendulums: angular frequency sqrt(g/L), so a 3:2 ratio needs lengths in the ratio 4:9. A pendulum
    swinging 30 degrees runs 1.7% slow (non-linear), which is why real machines drift off exact ratios.

  python3 harmonograph.py --out harmonograph.png
  python3 harmonograph.py --selftest           # 10 checks

Written from the damped-pendulum equations on Wikipedia and the formulas in Keith Peters' article; no code
copied (his article states no code licence).
"""
import argparse
import math
import sys
import numpy as np
from PIL import Image

TAU = 2 * math.pi


def lateral(t, terms):
    """Sum of damped sines; terms = [(A, f, p, d), ...]."""
    t = np.asarray(t, float)
    out = np.zeros_like(t)
    for A, f, p, d in terms:
        out += A * np.sin(f * t + p) * np.exp(-d * t)
    return out


def rotary(t, R, f, p, d, sense=1):
    t = np.asarray(t, float)
    env = R * np.exp(-d * t)
    return env * np.cos(f * t + p), sense * env * np.sin(f * t + p)


def harmonograph(t, xs, ys, rot=None):
    x, y = lateral(t, xs), lateral(t, ys)
    if rot is not None:
        rx, ry = rotary(t, *rot)
        x, y = x + rx, y + ry
    return x, y


def pendulum_period(L, theta0_deg, g=9.81, dt=1e-4):
    """Period of a simple (non-linear) pendulum from rest at theta0, RK4; quarter period to the first zero."""
    th, w, t = math.radians(theta0_deg), 0.0, 0.0

    def acc(a):
        return -g / L * math.sin(a)

    prev = th
    while True:
        k1t, k1w = w, acc(th)
        k2t, k2w = w + 0.5 * dt * k1w, acc(th + 0.5 * dt * k1t)
        k3t, k3w = w + 0.5 * dt * k2w, acc(th + 0.5 * dt * k2t)
        k4t, k4w = w + dt * k3w, acc(th + dt * k3t)
        th_new = th + dt / 6 * (k1t + 2 * k2t + 2 * k3t + k4t)
        w += dt / 6 * (k1w + 2 * k2w + 2 * k3w + k4w)
        t += dt
        if prev > 0 >= th_new:
            frac = prev / (prev - th_new)
            return 4 * (t - dt + frac * dt)
        prev = th = th_new


def accumulate(x, y, W, H, cx, cy, s, gain=0.06):
    """Additive 'ink': each sample adds to its pixel, then tone-map (log)."""
    img = np.zeros((H, W))
    px = np.round(cx + s * x).astype(int)
    py = np.round(cy - s * y).astype(int)
    ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
    np.add.at(img, (py[ok], px[ok]), 1.0)
    return 1 - np.exp(-gain * img)


# ---------------------------------------------------------------- render

BG = np.array([14, 15, 20], float)


def render(out, seed=2):
    rng = np.random.default_rng(seed)
    W, H = 1000, 340
    canvas = np.zeros((H, W, 3)) + BG
    t = np.arange(0, 400, 0.004)
    cols = [np.array(c, float) for c in [(255, 196, 92), (120, 200, 255), (255, 120, 170), (140, 240, 160)]]
    designs = [
        # (x terms, y terms, rotary)
        ([(1, 2, 0.3, 0.004)], [(1, 2.01, 1.7, 0.004)], None),                                   # 1:1 detuned
        ([(0.6, 3, 0, 0.006), (0.4, 2.005, 1.2, 0.004)], [(0.6, 2, 1.0, 0.006), (0.4, 3.002, 0.4, 0.004)], None),
        ([(0.5, 2, 0.4, 0.005)], [(0.5, 3.004, 0.0, 0.005)], (0.5, 1.001, 0.0, 0.003, 1)),          # with rotary
    ]
    f1 = float(rng.choice([1, 2, 3, 4]))
    f2 = float(rng.choice([1, 2, 3, 5])) + float(rng.uniform(-0.01, 0.01))
    designs.append(([(0.5, f1, float(rng.uniform(0, TAU)), 0.004), (0.5, f2, 0.3, 0.003)],
                    [(0.5, f2 + 0.003, float(rng.uniform(0, TAU)), 0.004), (0.5, f1, 1.1, 0.003)],
                    (0.4, float(rng.choice([1, 2])) + 0.002, 0.0, 0.004, -1)))
    for k, (xs, ys, rot) in enumerate(designs):
        x, y = harmonograph(t, xs, ys, rot)
        cx = 125 + 250 * k
        s = 150 / max(np.abs(x).max(), np.abs(y).max())
        ink = accumulate(x, y, W, H, cx, 170, s)
        canvas += ink[..., None] * (cols[k] - BG)
    im = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test


def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    t = np.linspace(0, TAU, 20001)

    # 1 1:1, no damping: phase difference sets line / ellipse / circle, area pi A B sin(dphi)
    areas = []
    for dp in (0.0, 0.5, math.pi / 2):
        x = lateral(t, [(1.0, 1, dp, 0)])
        y = lateral(t, [(0.6, 1, 0, 0)])
        areas.append(abs(0.5 * np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])))
    want = [math.pi * 0.6 * math.sin(dp) for dp in (0.0, 0.5, math.pi / 2)]
    check("1:1 with no damping is an ellipse of area pi A B |sin dphi|",
          all(abs(a - w) < 1e-6 for a, w in zip(areas, want)),
          "areas " + ", ".join(f"{a:.5f}" for a in areas) + " for dphi 0, 0.5, pi/2 (want "
          + ", ".join(f"{w:.5f}" for w in want) + ")")

    # 2 3:2 closes after 2pi and not after pi
    tt = np.linspace(0, 3, 50)
    xs, ys = [(1, 3, 0.2, 0)], [(1, 2, 0.9, 0)]
    gap = lambda T: max(float(np.abs(lateral(tt + T, xs) - lateral(tt, xs)).max()),
                        float(np.abs(lateral(tt + T, ys) - lateral(tt, ys)).max()))
    check("an undamped 3:2 figure closes after 2pi, not after pi", gap(TAU) < 1e-12 and gap(math.pi) > 0.5,
          f"gap after 2pi {gap(TAU):.0e}, after pi {gap(math.pi):.2f}")

    # 3 damping: peaks decay as exp(-d t)
    d = 0.013
    tl = np.linspace(0, 300, 300001)
    x = lateral(tl, [(1, 2, 0.4, d)])
    pk = np.nonzero((x[1:-1] > x[:-2]) & (x[1:-1] >= x[2:]))[0] + 1
    slope = -np.polyfit(tl[pk], np.log(x[pk]), 1)[0]
    check("peaks shrink as exp(-d t)", abs(slope - d) < 1e-5, f"fitted d {slope:.6f} vs {d}")

    # 4 detuning: the 1:1 figure goes line -> ellipse -> line every pi / delta
    delta = 0.01
    tl = np.arange(0, 2000, 0.01)
    x = np.sin(1.0 * tl)
    y = np.sin((1.0 + delta) * tl)
    win = int(round(TAU / 0.01))
    prod = np.convolve(x * y, np.ones(win) / win, mode="valid")        # ~ cos(delta t) / 2
    zc = np.nonzero(np.diff(np.sign(prod)) != 0)[0] * 0.01
    spacing = float(np.diff(zc).mean())
    check("detuning by delta turns the figure; it is a line again every pi / delta",
          abs(spacing - math.pi / delta) < 2, f"measured {spacing:.1f} vs pi/delta = {math.pi / delta:.1f}")

    # 5 wasted points with a light damping: A 390 px, d 0.001, t to 100000 in steps of 0.01
    A, d, tmax, step = 390.0, 0.001, 100000.0, 0.01
    t_half_px = math.log(2 * A) / d
    tt = np.arange(0, tmax, step)
    env = A * np.exp(-d * tt)
    wasted = float((env < 0.5).mean())
    check("with d = 0.001 and A = 390 px, 93% of the points sit under half a pixel",
          abs(wasted - (1 - t_half_px / tmax)) < 1e-4 and wasted > 0.9,
          f"amplitude < 0.5 px after t = {t_half_px:.0f}; {wasted:.1%} of {len(tt):,} points")

    # 6 a lateral swing = two counter-rotating circles of half the amplitude; rotary term is a circle
    tc = np.linspace(0, 50, 5001)
    A, f, p, d = 0.8, 2.3, 0.4, 0.01
    xl = lateral(tc, [(A, f, p, d)])
    cx1, cy1 = rotary(tc, A / 2, f, p - math.pi / 2, d, 1)
    cx2, cy2 = rotary(tc, A / 2, f, p - math.pi / 2, d, -1)
    e_line = max(float(np.abs(cx1 + cx2 - xl).max()), float(np.abs(cy1 + cy2).max()))
    rx, ry = rotary(tc, 1.0, 1.7, 0.2, 0.0)
    e_circ = float(np.abs(np.hypot(rx, ry) - 1).max())
    check("lateral swing = two counter-rotating circles; rotary term is a circle", e_line < 1e-12 and e_circ < 1e-12,
          f"swing rebuilt to {e_line:.0e}, rotary radius error {e_circ:.0e}")

    # 7 small swings: period 2 pi sqrt(L/g); a 3:2 frequency ratio needs lengths 4:9
    L1 = 1.0
    L2 = L1 * (3 / 2) ** 2
    T1, T2 = pendulum_period(L1, 2), pendulum_period(L2, 2)
    lin = 2 * math.pi * math.sqrt(L1 / 9.81)
    check("small swings: T = 2pi sqrt(L/g), so 3:2 needs lengths 4:9",
          abs(T1 / lin - 1) < 2e-4 and abs(T2 / T1 - 1.5) < 2e-4,
          f"T(1 m, 2 deg) {T1:.5f} s vs {lin:.5f}; T(2.25 m)/T(1 m) = {T2 / T1:.5f}")

    # 8 big swings run slow: 30 degrees is 1.7% longer, so ratios drift as the swing dies down
    T30 = pendulum_period(1.0, 30)
    k = math.sin(math.radians(15))
    series = 1 + k * k / 4 + 9 * k ** 4 / 64 + 25 * k ** 6 / 256
    check("a 30-degree swing is 1.74% slower than a small one", abs(T30 / lin - series) < 2e-4 and T30 / lin > 1.016,
          f"T30/T0 = {T30 / lin:.5f}, elliptic-integral series {series:.5f}")

    # 9 the pen stays inside the summed envelope
    th = np.linspace(0, 400, 100001)
    xs = [(0.6, 3, 0, 0.006), (0.4, 2.005, 1.2, 0.004)]
    ys = [(0.6, 2, 1.0, 0.006), (0.4, 3.002, 0.4, 0.004)]
    x, y = harmonograph(th, xs, ys)
    ex = sum(a * np.exp(-dd * th) for a, _, _, dd in xs)
    ey = sum(a * np.exp(-dd * th) for a, _, _, dd in ys)
    over = float(max((np.abs(x) - ex).max(), (np.abs(y) - ey).max()))
    shrink = float(np.abs(x[-1000:]).max() / np.abs(x[:1000]).max())
    check("the pen stays inside sum A_i exp(-d_i t) and spirals in", over <= 1e-12 and shrink < 0.25,
          f"largest excess {over:.0e}; last stretch {shrink:.2f} of the first")

    # 10 render
    a = render(f"{tmp}/hg_a.png")
    b = render(f"{tmp}/hg_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="harmonograph.png")
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    render(a.out, a.seed)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
