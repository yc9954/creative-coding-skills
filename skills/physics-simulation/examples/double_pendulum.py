#!/usr/bin/env python3
"""Double pendulum: two uniform rods, RK4, chaos, and the time-to-flip map.

Wikipedia's "Double pendulum" treats two identical compound pendulums (uniform rods of length l and mass m,
moment of inertia m l^2 / 12 about the centre), angles theta1, theta2 from the vertical, motion only
solvable numerically (e.g. Runge-Kutta), sensitive to initial conditions, and maps "time to flip" over
starting angles from -3.14 to 3.14 released from rest, with a white central region where flipping is
energetically impossible. The page's equations did not render, so the ones here are derived from the
Lagrangian (our derivation) and checked by energy conservation:

    T = m l^2 / 6 (4 w1^2 + w2^2 + 3 w1 w2 cos(t1 - t2)),   V = -m g l (3/2 cos t1 + 1/2 cos t2)
    8 t1'' + 3 c t2'' + 3 s w2^2 + 9 (g/l) sin t1 = 0
    3 c t1'' + 2 t2'' - 3 s w1^2 + 3 (g/l) sin t2 = 0          (c, s = cos, sin of t1 - t2)

From rest, neither rod can flip unless 3 cos t1 + cos t2 < 2 (our derivation from energy).

  python3 double_pendulum.py --out double_pendulum.png     # renders and runs the checks (exit 1 on failure)

Written from Wikipedia's "Double pendulum" page; no code copied.
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
G_OVER_L = 9.81  # g / l with l = 1 m


def accel(t1, t2, w1, w2, k=G_OVER_L):
    c, s = np.cos(t1 - t2), np.sin(t1 - t2)
    # [8 3c; 3c 2] [a1; a2] = [r1; r2]
    r1 = -3 * s * w2 ** 2 - 9 * k * np.sin(t1)
    r2 = 3 * s * w1 ** 2 - 3 * k * np.sin(t2)
    det = 16 - 9 * c ** 2
    a1 = (2 * r1 - 3 * c * r2) / det
    a2 = (8 * r2 - 3 * c * r1) / det
    return a1, a2


def deriv(y):
    t1, t2, w1, w2 = y
    a1, a2 = accel(t1, t2, w1, w2)
    return np.array([w1, w2, a1, a2])


def rk4(y, dt):
    k1 = deriv(y)
    k2 = deriv(y + 0.5 * dt * k1)
    k3 = deriv(y + 0.5 * dt * k2)
    k4 = deriv(y + dt * k3)
    return y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def run(y0, T, dt, keep_every=1):
    y = np.array(y0, float)
    out = [y.copy()]
    for i in range(int(round(T / dt))):
        y = rk4(y, dt)
        if (i + 1) % keep_every == 0:
            out.append(y.copy())
    return np.array(out)


def energy(y, k=G_OVER_L):
    """Per unit m l^2: T/(m l^2) + V/(m l^2)."""
    t1, t2, w1, w2 = y[..., 0], y[..., 1], y[..., 2], y[..., 3]
    T = (4 * w1 ** 2 + w2 ** 2 + 3 * w1 * w2 * np.cos(t1 - t2)) / 6
    V = -k * (1.5 * np.cos(t1) + 0.5 * np.cos(t2))
    return T + V


def tips(y):
    t1, t2 = y[:, 0], y[:, 1]
    x1, y1 = np.sin(t1), -np.cos(t1)
    return x1, y1, x1 + np.sin(t2), y1 - np.cos(t2)


def flip_map(n=120, T=20.0, dt=0.01):
    """Time until either rod passes theta = pi (unwrapped), released from rest, over a grid of angles."""
    a = np.linspace(-3.14, 3.14, n)
    T1, T2 = np.meshgrid(a, a, indexing="xy")
    y = np.stack([T1.ravel(), T2.ravel(), np.zeros(n * n), np.zeros(n * n)])
    flip = np.full(n * n, np.inf)
    t = 0.0
    for _ in range(int(T / dt)):
        y = rk4(y, dt)
        t += dt
        new = (np.isinf(flip)) & ((np.abs(y[0]) > math.pi) | (np.abs(y[1]) > math.pi))
        flip[new] = t
    return a, flip.reshape(n, n)


def flip_colours(F, T):
    img = np.zeros(F.shape + (3,), np.uint8)
    img[:] = (245, 245, 240)
    bands = [(T * 0.04, (20, 20, 26)), (T * 0.15, (200, 60, 60)), (T * 0.4, (60, 160, 90)), (T, (60, 90, 200))]
    lo = 0
    for hi, col in bands:
        img[(F > lo) & (F <= hi)] = col
        lo = hi
    return img


# ---------------------------------------------------------------- render
def render(out):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Double pendulum (two uniform rods, RK4): chaos from almost identical starts", fill=(200, 200, 210))
    # 1: lower tip trail
    y = run([2.4, 2.9, 0, 0], 30, 0.002, keep_every=5)
    _, _, x2, y2 = tips(y)
    big = Image.new("RGB", (460, 460), BG)
    bd = ImageDraw.Draw(big)
    pts = np.stack([230 + 105 * x2, 230 - 105 * y2], 1)
    n = len(pts)
    for i in range(n - 1):
        t = i / n
        col = (int(90 + 160 * t), int(170 - 60 * t), int(220 - 120 * t))
        bd.line([tuple(pts[i]), tuple(pts[i + 1])], fill=col, width=2)
    im.paste(big.resize((230, 230), Image.LANCZOS), (20, 40))
    dr.text((20, 284), "lower tip, 30 s from 2.4, 2.9 rad", fill=(180, 180, 190))
    # 2: five pendulums 1e-6 apart
    big = Image.new("RGB", (460, 460), BG)
    bd = ImageDraw.Draw(big)
    cols = [(245, 190, 90), (120, 200, 210), (235, 120, 95), (180, 200, 120), (200, 150, 230)]
    for k, col in enumerate(cols):
        y = run([2.4 + k * 1e-6, 2.9, 0, 0], 16, 0.002, keep_every=10)
        x1, y1, x2, y2 = tips(y)
        tail = slice(len(y) - 200, len(y))
        pts = np.stack([230 + 105 * x2[tail], 230 - 105 * y2[tail]], 1)
        bd.line([tuple(p) for p in pts], fill=col, width=2)
        bd.line([(230, 230), (230 + 105 * x1[-1], 230 - 105 * y1[-1]), (230 + 105 * x2[-1], 230 - 105 * y2[-1])], fill=col, width=3)
    im.paste(big.resize((230, 230), Image.LANCZOS), (265, 40))
    dr.text((265, 284), "5 starts 1e-6 rad apart, t = 16 s", fill=(180, 180, 190))
    # 3: time-to-flip map
    a, F = flip_map(115, 20.0, 0.01)
    fimg = Image.fromarray(flip_colours(F[::-1], 20.0)).resize((230, 230), Image.NEAREST)
    im.paste(fimg, (510, 40))
    dr.text((510, 284), "time to flip, theta1 x theta2 (white: never)", fill=(180, 180, 190))
    # 4: separation growth
    x0, y0, w, h = 755, 40, 230, 230
    dr.rectangle([x0, y0, x0 + w, y0 + h], outline=(70, 72, 85))
    for start, col in (([2.4, 2.9, 0, 0], (235, 120, 95)), ([0.3, 0.2, 0, 0], (120, 200, 210))):
        A = run(start, 20, 0.002, keep_every=25)
        B = run([start[0] + 1e-9] + start[1:], 20, 0.002, keep_every=25)
        d = np.linalg.norm(A - B, axis=1) + 1e-16
        lg = np.log10(d)
        pts = [(x0 + i / (len(lg) - 1) * w, y0 + h - (v + 10) / 11 * h) for i, v in enumerate(lg)]
        dr.line(pts, fill=col, width=2)
    dr.text((x0 + 6, y0 + 6), "high energy", fill=(235, 120, 95))
    dr.text((x0 + 6, y0 + 20), "small swing", fill=(120, 200, 210))
    dr.text((755, 284), "log10 separation of 1e-9 twins, 20 s", fill=(180, 180, 190))
    im.save(out)
    return im, (a, F)


# ---------------------------------------------------------------- checks
def run_checks(out):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    # 1 kinetic energy formula against integrating m/l per unit length over both rods (page: uniform rods)
    rng = np.random.default_rng(0)
    worst = 0.0
    for _ in range(20):
        t1, t2, w1, w2 = rng.uniform(-3, 3, 4)
        s = (np.arange(4000) + 0.5) / 4000
        v1 = w1 * s                                         # speed along rod 1 (rotation about the pivot)
        e1 = np.array([np.cos(t1), np.sin(t1)])
        e2 = np.array([np.cos(t2), np.sin(t2)])
        vel2 = w1 * e1[None, :] + (w2 * s)[:, None] * e2[None, :]
        T_num = 0.5 * np.mean(v1 ** 2) + 0.5 * np.mean((vel2 ** 2).sum(1))
        T_formula = (4 * w1 ** 2 + w2 ** 2 + 3 * w1 * w2 * np.cos(t1 - t2)) / 6
        worst = max(worst, abs(T_num - T_formula))
    check("kinetic energy (4 w1^2 + w2^2 + 3 w1 w2 cos) m l^2 / 6 matches integrating the two uniform rods",
          worst < 1e-6, f"largest difference {worst:.1e} over 20 random states (moment of inertia m l^2/12 as on the page)")

    # 2 energy conservation
    y = run([2.4, 2.9, 0, 0], 20, 0.001)
    E = energy(y)
    drift = float(np.abs(E - E[0]).max() / abs(E[0]))
    check("RK4 with dt 1 ms keeps the energy of a chaotic swing", drift < 1e-6, f"relative drift {drift:.1e} over 20 s (the derived equations conserve energy)")

    # 3 RK4 is fourth order
    ref = run([0.8, 0.5, 0, 0], 2, 0.00025)[-1]
    dts = [0.04, 0.02, 0.01, 0.005]
    errs = [np.linalg.norm(run([0.8, 0.5, 0, 0], 2, d)[-1] - ref) for d in dts]
    order = float(np.polyfit(np.log(dts), np.log(errs), 1)[0])
    check("RK4 error falls like dt^4 on a non-chaotic swing", abs(order - 4) < 0.3,
          f"fitted order {order:.2f} from dt 0.04 .. 0.005 s (single halvings vary 11x to 34x; a chaotic start hides the order)")

    m1 = run([1.1, -0.7, 0.2, 0.4], 5, 0.002)
    m2 = run([-1.1, 0.7, -0.2, -0.4], 5, 0.002)
    check("mirror symmetry: starting at the mirrored angles gives the mirrored motion", np.array_equal(m1, -m2),
          "the equations are odd in (t1, t2, w1, w2), so the two runs match exactly")

    # 4 time reversal
    fwd = run([1.5, -1.0, 0.3, 0.0], 3, 0.001)[-1]
    back = run([fwd[0], fwd[1], -fwd[2], -fwd[3]], 3, 0.001)[-1]
    rev = float(np.abs(back[:2] - [1.5, -1.0]).max())
    check("running backwards from the end returns to the start", rev < 1e-6, f"angle error {rev:.1e} after 3 s each way")

    # 5 small-angle normal modes
    M = np.array([[8, 3], [3, 2]]) / 6
    K = np.diag([1.5, 0.5]) * G_OVER_L
    w_theory = np.sqrt(np.sort(np.linalg.eigvals(np.linalg.solve(M, K)).real))
    yy = run([0.01, 0.0, 0, 0], 200, 0.005)
    spec = np.abs(np.fft.rfft(yy[:, 0] - yy[:, 0].mean()))
    freqs = np.fft.rfftfreq(len(yy), 0.005) * 2 * math.pi
    peaks = freqs[np.argsort(spec)[::-1]]
    found = sorted({round(float(p), 1) for p in peaks[:6]})
    match = all(any(abs(p - w) < 0.05 for p in peaks[:8]) for w in w_theory)
    check("small swings oscillate at the two normal-mode frequencies of the linearised equations", match,
          f"theory {w_theory[0]:.3f} and {w_theory[1]:.3f} rad/s, spectrum peaks near {found} (our derivation)")

    # 6 chaos vs regular
    def growth(start):
        A = run(start, 20, 0.002)
        B = run([start[0] + 1e-9] + list(start[1:]), 20, 0.002)
        return float(np.linalg.norm(A[-1] - B[-1]) / 1e-9)
    gh, gl = growth([2.4, 2.9, 0, 0]), growth([0.3, 0.2, 0, 0])
    check("sensitive dependence: a 1e-9 difference explodes at high energy but stays small for a gentle swing (page)",
          gh > 1e5 and gl < 1e3, f"growth after 20 s: {gh:.1e} vs {gl:.1e}")

    # 7 Lyapunov estimate by renormalised twins
    def lyap(start, T=40.0, dt=0.002, tau=0.5):
        a = np.array(start, float)
        b = a + np.array([1e-8, 0, 0, 0])
        s = 0.0
        for _ in range(int(T / tau)):
            for _ in range(int(tau / dt)):
                a, b = rk4(a, dt), rk4(b, dt)
            d = np.linalg.norm(b - a)
            s += math.log(d / 1e-8)
            b = a + (b - a) * (1e-8 / d)
        return s / T
    lh, ll = lyap([2.4, 2.9, 0, 0]), lyap([0.3, 0.2, 0, 0])
    check("largest Lyapunov exponent is positive for the chaotic start and near zero for the gentle one",
          lh > 0.5 and abs(ll) < 0.2, f"{lh:.2f} vs {ll:.3f} per second (our measurement)")

    # 8, 9 flip map against the energy bound; symmetry
    _, (a, F) = render(out)
    T1, T2 = np.meshgrid(a, a, indexing="xy")
    inside = 3 * np.cos(T1) + np.cos(T2) > 2
    flips_inside = int(np.isfinite(F[inside]).sum())
    outside_far = (3 * np.cos(T1) + np.cos(T2) < 0)
    frac = float(np.isfinite(F[outside_far]).mean())
    check("released inside 3 cos t1 + cos t2 > 2 nothing ever flips; far outside most starts flip within 20 s",
          flips_inside == 0 and frac > 0.8, f"{int(inside.sum())} starts inside, {flips_inside} flips; {frac:.0%} of the starts with 3 cos t1 + cos t2 < 0 flip (bound is our derivation)")
    sym = np.array_equal(np.isfinite(F), np.isfinite(F[::-1, ::-1]))
    check("the flip map has the pendulum's point symmetry (t1, t2) -> (-t1, -t2)", sym, "finite/never pattern identical under a half-turn")

    # 10 determinism of render
    im2, _ = render("/tmp/dp_b.png")
    A_, B_ = np.asarray(Image.open(out), float), np.asarray(im2, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="double_pendulum.png")
    ap.add_argument("--selftest", action="store_true", help="same as a normal run: render and check")
    a = ap.parse_args()
    ok = run_checks(a.out)
    print(f"wrote {a.out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
