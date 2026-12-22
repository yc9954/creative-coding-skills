"""Seashell pigment patterns as space-time plots of a 1D activator-substrate system. Own numpy code.

A shell grows at its edge, so its pigment pattern is a picture of a 1D field (the edge, left to
right) over time (top to bottom). Meinhardt's account (Max Planck page, Botany online essay):
lines along the growth direction are stationary peaks; lines across it are synchronous
oscillations; oblique lines are travelling waves (small activator diffusion, an almost
non-diffusing antagonist). The model here is the activator-substrate (depletion) scheme of Gierer
and Meinhardt 1972 (eq. 11) with a basal production b:

    a_t = s (a^2 + b) - mu a + Da a_xx          (activator: autocatalysis uses up the substrate)
    s_t = sigma - s (a^2 + b) - nu s + Ds s_xx   (substrate: steady supply sigma)

With nu = 0 the uniform state is a* = sigma/mu, s* = mu a*/(a*^2 + b). Its Jacobian
J = [[2 s a - mu, a^2 + b], [-2 s a, -(a^2 + b) - nu]] has det > 0, and tr J > 0 means it
oscillates (a Hopf bifurcation where tr J = 0, period 2 pi / Im(lambda) there). Parameters are our
own; Meinhardt's book programs were not available here.

Three regimes, three line directions:
  * sigma 0.2, Da 0.05, Ds 0: relaxation oscillations that diffusion synchronises -> stripes across.
  * the same with a faster pacemaker patch (sigma up near the centre): its waves entrain the medium,
    the entrained zone widens at a steady rate -> oblique lines forming a tent.
  * random starting phases with weak coupling: wave trains that meet and annihilate.
  * sigma 1.2 (no oscillation), Ds 2: substrate spreads, Turing peaks stand still -> stripes along.

    python3 seashell_patterns.py --out seashell_patterns.png    (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np
from PIL import Image, ImageDraw

MU, B = 1.0, 0.01


def steady(sigma, mu=MU, b=B):
    a = sigma / mu
    return a, mu * a / (a * a + b)


def jac(sigma, mu=MU, b=B, nu=0.0):
    a, s = steady(sigma, mu, b)
    return np.array([[2 * s * a - mu, a * a + b], [-2 * s * a, -(a * a + b) - nu]])


def run(n, T, sigma, Da=0.05, Ds=0.0, dt=0.02, every=5, a0=None, s0=None, mu=MU, b=B):
    """Explicit Euler, periodic edge, cell spacing 1. Returns rows of a (one per `every` steps)."""
    sig = np.broadcast_to(np.asarray(sigma, float), (n,))
    a = np.full(n, float(np.mean(sig)) / mu) if a0 is None else a0.copy()
    s = np.full(n, 1.0) if s0 is None else s0.copy()
    rows = []
    for i in range(int(round(T / dt))):
        f = s * (a * a + b)
        la = np.roll(a, 1) + np.roll(a, -1) - 2 * a
        a = a + dt * (f - mu * a + Da * la)
        if Ds:
            ls = np.roll(s, 1) + np.roll(s, -1) - 2 * s
            s = s + dt * (sig - f + Ds * ls)
        else:
            s = s + dt * (sig - f)
        if i % every == 0:
            rows.append(a.copy())
    return np.array(rows), a, s


def spike_times(trace, t, thresh):
    up = np.where((trace[1:] >= thresh) & (trace[:-1] < thresh))[0]
    return t[up + 1]


def shell_colour(R, lo, hi, base, ink):
    x = np.clip((R - lo) / (hi - lo), 0, 1)[..., None]
    return (np.array(base, float) * (1 - x) + np.array(ink, float) * x).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="seashell_patterns.png")
    ap.add_argument("--seed", type=int, default=3)
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    # 1. Hopf point: tr J = 0 found by bisection in sigma
    lo, hi = 0.2, 3.0
    for _ in range(100):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if np.trace(jac(m)) > 0 else (lo, m)
    sH = 0.5 * (lo + hi)
    JH = jac(sH)
    omega = abs(np.linalg.eigvals(JH).imag).max()
    check(1, "Hopf point of the uniform state (tr J = 0, det J > 0)",
          abs(np.trace(JH)) < 1e-9 and np.linalg.det(JH) > 0 and omega > 0,
          f"sigma_H = {sH:.5f}, a* = {sH:.5f}, eigenvalues +-{omega:.5f} i, predicted period {2*math.pi/omega:.3f}")

    # 2. near the Hopf point the cell oscillates with period 2 pi / omega; just above it, it rests
    per, grow = [], []
    for f in (0.995, 1.005):
        sg = f * sH
        a, s = steady(sg)
        R, _, _ = run(1, 600, sg, Da=0.0, dt=0.005, every=1, a0=np.array([a * 1.001]), s0=np.array([s]))
        x = R[:, 0]
        tt = np.arange(len(x)) * 0.005
        q = len(x) // 6
        first, last = x[q:2 * q], x[-q:]
        grow.append((last.max() - last.min()) / (first.max() - first.min()))
        if f < 1:
            st = spike_times(x, tt, a)
            per.append(np.diff(st[-6:]).mean())
    check(2, "small oscillation just below sigma_H with period 2 pi / omega, decay just above",
          abs(per[0] - 2 * math.pi / omega) / (2 * math.pi / omega) < 0.03 and grow[0] > 1 > grow[1],
          f"period at 0.995 sigma_H {per[0]:.3f} vs {2*math.pi/omega:.3f}; swing late / early {grow[0]:.1f} (0.995) vs {grow[1]:.2f} (1.005)")

    # 3. far below the Hopf point: relaxation spikes, a single cell
    R, _, _ = run(1, 300, 0.2, Da=0.0, dt=0.01, every=1)
    x = R[:, 0]
    tt = np.arange(len(x)) * 0.01
    st = spike_times(x, tt, 1.0)
    T_relax = float(np.diff(st[2:]).mean())
    spread = float(np.diff(st[2:]).std() / T_relax)
    check(3, "relaxation oscillation at sigma 0.2 (tr J > 0)", len(st) > 5 and spread < 1e-3 and x.max() > 3,
          f"tr J = {np.trace(jac(0.2)):.3f}, period {T_relax:.3f} (spread {spread:.1e}), peak a {x.max():.2f}, trough {x[len(x)//2:].min():.4f}")

    # 4. synchronisation: random starting phases on a 400-cell edge, diffusion pulls them together
    rng = np.random.default_rng(args.seed)
    n = 400
    # start every cell at a random point of the single-cell cycle (random phases)
    Sc = []
    a_c, s_c = np.array([0.2]), np.array([1.0])
    for _ in range(int(T_relax / 0.01)):
        f_ = s_c * (a_c * a_c + B)
        a_c, s_c = a_c + 0.01 * (f_ - MU * a_c), s_c + 0.01 * (0.2 - f_)
        Sc.append((a_c[0], s_c[0]))
    Sc = np.array(Sc)
    pick = Sc[rng.integers(0, len(Sc), n)]
    Rr, _, _ = run(n, 1200, 0.2, Da=0.05, a0=pick[:, 0].copy(), s0=pick[:, 1].copy())  # picture only
    # cells start together but each has its own supply (+-2%), so each would keep its own beat
    sig_noisy = 0.2 * (1 + 0.02 * rng.uniform(-1, 1, n))
    Rs, _, _ = run(n, 700, sig_noisy, Da=0.5, a0=np.full(n, 0.2), s0=np.full(n, 1.0))
    R0, _, _ = run(n, 700, sig_noisy, Da=0.0, a0=np.full(n, 0.2), s0=np.full(n, 1.0))
    tt = np.arange(len(Rs)) * 0.02 * 5

    def phase_spread(rows, t1, t2):
        m = (tt >= t1) & (tt < t2)
        first = []
        for j in range(0, n, 8):
            stj = spike_times(rows[m, j], tt[m], 1.0)
            if len(stj):
                first.append(stj[0])
        return float(np.std(first))

    with_d, without = phase_spread(Rs, 600, 700), phase_spread(R0, 600, 700)
    check(4, "diffusion holds a +-2% supply spread in step: lines across the growth direction",
          with_d < 0.05 * T_relax and without > 5 * with_d,
          f"spread of spike times in t 600..700: {with_d:.2f} with Da 0.5, {without:.2f} with Da 0 (period {T_relax:.1f})")

    # 5.-6. pacemaker: a patch with more supply runs faster and entrains the rest; the entrained
    #        zone widens at a steady rate (a V of oblique lines)
    xs = np.arange(n)
    sig_x = 0.2 + 0.04 * np.exp(-((xs - n / 2) / 10.0) ** 2)
    Rp, _, _ = run(n, 1200, sig_x, Da=0.05, s0=np.full(n, 1.0))
    tp = np.arange(len(Rp)) * 0.1
    Rq, _, _ = run(1, 300, 0.24, Da=0.0, dt=0.01, every=1)
    stq = spike_times(Rq[:, 0], np.arange(len(Rq)) * 0.01, 1.0)
    T_fast = float(np.diff(stq[2:]).mean())
    win = 150.0
    widths, centres = [], []
    for t1 in np.arange(150, 1050, 100):
        m = (tp >= t1) & (tp < t1 + win)
        ent = 0
        for j in range(int(n / 2), n):
            stj = spike_times(Rp[m, j], tp[m], 1.0)
            if len(stj) >= 3 and abs(np.diff(stj).mean() - T_fast) < 0.03 * T_fast:
                ent += 1
            else:
                break
        widths.append(ent)
        centres.append(t1 + win / 2)
    widths = np.array(widths, float)
    centres = np.array(centres)
    p = np.polyfit(centres, widths, 1)
    r2 = 1 - ((widths - np.polyval(p, centres)) ** 2).sum() / ((widths - widths.mean()) ** 2).sum()
    check(5, "pacemaker period: the patch runs at the faster single-cell period",
          widths[0] > 5 and T_fast < T_relax,
          f"single cell at sigma 0.24: period {T_fast:.3f} vs {T_relax:.3f} at 0.2; entrained half-width {int(widths[0])} cells at t ~{centres[0]:.0f}")
    check(6, "the entrained zone widens at a steady rate (oblique lines, a tent)",
          p[0] > 0 and r2 > 0.97 and widths[-1] > 3 * widths[0],
          f"half-width {', '.join(str(int(w)) for w in widths)} cells; {p[0]*100:.1f} cells per 100 time units, R^2 {r2:.3f}")

    # 7.-8. stationary peaks along the growth direction: no oscillation (sigma 1.2), substrate spreads
    Jt = jac(1.2)
    Da_t, Ds_t = 1.0, 20.0
    ks = np.linspace(0.01, math.pi, 4000)
    rates = [np.max(np.linalg.eigvals(Jt - np.diag([Da_t * k * k, Ds_t * k * k])).real) for k in ks]
    kfast = ks[int(np.argmax(rates))]
    a_t, s_t = steady(1.2)
    Rt, a_end, s_end = run(n, 1500, 1.2, Da=Da_t, Ds=Ds_t, dt=0.02, every=50,
                           a0=a_t * (1 + 0.01 * rng.standard_normal(n)), s0=np.full(n, s_t))
    drift = float(np.abs(Rt[-1] - Rt[-26]).max())  # change over the last 500 time units
    peaks = int(np.sum((a_end > np.roll(a_end, 1)) & (a_end >= np.roll(a_end, -1)) & (a_end > a_end.mean())))
    lam = 2 * math.pi / kfast
    check(7, "sigma 1.2: uniform state stable alone, Turing-unstable with Da 1, Ds 20",
          np.trace(Jt) < 0 and np.linalg.det(Jt) > 0 and max(rates) > 0,
          f"tr J {np.trace(Jt):.3f}, det {np.linalg.det(Jt):.3f}, fastest k {kfast:.3f} (wavelength {lam:.1f} cells), rate {max(rates):.3f}")
    check(8, "stationary peaks (lines along growth), count near length / wavelength",
          drift < 0.01 * a_end.max() and abs(peaks - n / lam) <= 0.25 * n / lam,
          f"{peaks} peaks on {n} cells vs {n/lam:.1f} predicted; max change over the last 500 time units {drift:.1e} (peak {a_end.max():.2f})")

    # 9. explicit step size: Euler with dt 0.02 agrees with dt 0.005 on the relaxation period
    R2, _, _ = run(1, 300, 0.2, Da=0.0, dt=0.005, every=1)
    st2 = spike_times(R2[:, 0], np.arange(len(R2)) * 0.005, 1.0)
    T2 = float(np.diff(st2[2:]).mean())
    check(9, "time step: relaxation period converged", abs(T2 - T_relax) / T2 < 0.01,
          f"period {T_relax:.3f} (dt 0.01) vs {T2:.3f} (dt 0.005)")

    # 10. render four shells: across, a tent from a pacemaker, along, and random phases with weak coupling
    panels = [
        (Rs[::2][:1500], (250, 236, 214), (120, 50, 30), "synchronous: lines across"),
        (Rp[::2][:1500], (246, 232, 205), (70, 40, 30), "pacemaker: oblique lines (tent)"),
        (Rt[:75].repeat(20, axis=0)[:1500], (240, 230, 210), (150, 70, 40), "stationary: lines along"),
        (Rr[::2][:1500], (252, 240, 220), (40, 30, 60), "random phases, Da 0.05: waves"),
    ]
    H = 600
    img = Image.new("RGB", (4 * (n // 2) + 50, H + 40), (20, 18, 16))
    d = ImageDraw.Draw(img)
    for i, (R, base, ink, lab) in enumerate(panels):
        hi = float(np.percentile(R, 99.5))
        lo = float(np.percentile(R, 5))
        rgb = shell_colour(R, lo, hi, base, ink)
        im = Image.fromarray(rgb).resize((n // 2, H), Image.LANCZOS)
        img.paste(im, (10 + i * (n // 2 + 10), 30))
        d.text((12 + i * (n // 2 + 10), 10), lab, fill=(230, 225, 215))
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {img.size[0]}x{img.size[1]}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
