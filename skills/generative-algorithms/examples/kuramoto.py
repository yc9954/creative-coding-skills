"""Kuramoto synchronisation: oscillators (fireflies, metronomes, pixels) that pull each other into step. Own numpy code.

    d theta_i / dt = omega_i + (K / N) sum_j sin(theta_j - theta_i)                       (Kuramoto 1975)
With the order parameter  r e^{i psi} = (1/N) sum_j e^{i theta_j}  this is the same as
    d theta_i / dt = omega_i + K r sin(psi - theta_i)
so all-to-all coupling costs O(N), not O(N^2). For natural frequencies drawn from a Lorentzian of width gamma,
g(w) = gamma / (pi (gamma^2 + w^2)), the incoherent state gives way at K_c = 2 / (pi g(0)) = 2 gamma and then
r = sqrt(1 - K_c / K); oscillators with |omega| <= K r lock (sin(theta - psi) = omega / (K r)), the rest drift.
(Formulas as given in S. Strogatz, "From Kuramoto to Crawford", Physica D 2000.) A 2D lattice with only
neighbour coupling makes travelling phase waves and spirals instead.

    python3 kuramoto.py --out kuramoto.png       (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


def order(theta):
    z = np.exp(1j * theta).mean(-1)
    return np.abs(z), np.angle(z)


def rhs(theta, omega, K):
    z = np.exp(1j * theta).mean()
    r, psi = abs(z), np.angle(z)
    return omega + K * r * np.sin(psi - theta)


def rk4(theta, omega, K, dt):
    k1 = rhs(theta, omega, K)
    k2 = rhs(theta + 0.5 * dt * k1, omega, K)
    k3 = rhs(theta + 0.5 * dt * k2, omega, K)
    k4 = rhs(theta + dt * k3, omega, K)
    return theta + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def run(theta, omega, K, T, dt=0.05, record=False):
    n = int(round(T / dt))
    rs = []
    for _ in range(n):
        theta = rk4(theta, omega, K, dt)
        if record:
            rs.append(order(theta)[0])
    return theta, np.array(rs)


def lorentz_quantiles(N, gamma):
    """Deterministic 'perfect' sample: omega_i = gamma tan(pi ((i - 1/2)/N - 1/2))."""
    u = (np.arange(N) + 0.5) / N
    return gamma * np.tan(np.pi * (u - 0.5))


def lattice_step(th, omega, K, dt):
    """2D periodic lattice, each site coupled to its 4 neighbours (forward Euler, small dt)."""
    s = (np.sin(np.roll(th, 1, 0) - th) + np.sin(np.roll(th, -1, 0) - th)
         + np.sin(np.roll(th, 1, 1) - th) + np.sin(np.roll(th, -1, 1) - th))
    return th + dt * (omega + K / 4 * s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="kuramoto.png")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    rng = np.random.default_rng(a.seed)
    gamma = 0.5; Kc = 2 * gamma

    # 1. the mean-field form equals the pairwise sum
    th = rng.uniform(0, 2 * np.pi, 300); om = rng.standard_cauchy(300) * gamma
    pair = om + 2.0 / 300 * np.sin(th[None, :] - th[:, None]).sum(1)
    err = np.abs(pair - rhs(th, om, 2.0)).max()
    check(1, "K r sin(psi - theta) equals (K/N) sum sin(theta_j - theta_i)", err < 1e-12, f"max difference {err:.1e}")

    # 2. RK4 is 4th order on this system
    th0 = rng.uniform(0, 2 * np.pi, 200); om0 = 0.5 * rng.standard_normal(200)   # bounded speeds, so dt is small vs 1/|omega|
    ref, _ = run(th0, om0, 2.0, 5.0, dt=0.001)
    errs = [np.abs(run(th0, om0, 2.0, 5.0, dt=h)[0] - ref).max() for h in (0.1, 0.05, 0.025)]
    p = [math.log2(errs[i] / errs[i + 1]) for i in range(2)]
    check(2, "RK4 convergence order", all(3.6 < v < 4.4 for v in p), f"errors {errs[0]:.2e}, {errs[1]:.2e}, {errs[2]:.2e} (order {p[0]:.2f}, {p[1]:.2f})")

    # 3. r = sqrt(1 - K_c/K) above K_c = 2 gamma (Lorentzian, N = 4000 quantile frequencies)
    N = 4000; om = lorentz_quantiles(N, gamma)
    rows, ok, curve = [], True, []
    for K in (1.25, 1.5, 2.0, 3.0, 4.0):
        th = rng.uniform(0, 2 * np.pi, N)
        th, rs = run(th, om, K, 120.0, record=True)
        r = rs[-400:].mean()
        pred = math.sqrt(1 - Kc / K)
        curve.append((K, r))
        ok &= abs(r - pred) < 0.02
        rows.append(f"K {K}: {r:.4f} vs {pred:.4f}")
    check(3, "steady coherence r = sqrt(1 - K_c/K) (gamma 0.5, K_c 1)", ok, "; ".join(rows))

    # 4. below K_c the phases stay scattered: r ~ N^(-1/2)
    rr = []
    for Nn in (500, 2000, 8000):
        omr = rng.standard_cauchy(Nn) * gamma
        th = rng.uniform(0, 2 * np.pi, Nn)
        th, rs = run(th, omr, 0.5, 60.0, record=True)
        rr.append(rs[-600:].mean())
    sl = np.polyfit(np.log([500, 2000, 8000]), np.log(rr), 1)[0]
    check(4, "incoherent below K_c, r shrinks like N^-1/2", max(rr) < 0.1 and -0.75 < sl < -0.3,
          f"K 0.5: mean r {rr[0]:.4f}, {rr[1]:.4f}, {rr[2]:.4f} for N 500 / 2000 / 8000 (slope {sl:.2f})")

    # 5. locked oscillators: |omega| <= K r and sin(theta - psi) = omega / (K r)
    K = 3.0
    th = rng.uniform(0, 2 * np.pi, N)
    th, _ = run(th, om, K, 150.0)
    r, psi = order(th)
    lock = np.abs(om) < 0.9 * K * r
    dev = np.abs(np.sin(th[lock] - psi) - om[lock] / (K * r)).max()
    frac = lock.mean(); pred_frac = 2 / np.pi * math.atan(K * r / gamma)
    check(5, "locked oscillators sit at sin(theta - psi) = omega/(K r)", dev < 0.01,
          f"K 3: r {r:.4f}, {lock.sum()} locked (|omega| < 0.9 K r) with max deviation {dev:.1e}; "
          f"fraction with |omega| <= K r: {np.mean(np.abs(om) <= K * r):.4f} (Lorentzian CDF {pred_frac:.4f})")

    # 6. drifting oscillators: mean speed sqrt(omega^2 - (K r)^2) (our derivation from the mean-field equation)
    thA = th.copy(); T = 200.0; dt = 0.05
    for _ in range(int(T / dt)):
        thA = rk4(thA, om, K, dt)
    rA, psiA = order(thA)
    # mean frequency relative to psi: (theta(T) - theta(0) - (psi drift)) / T; psi drift is 0 for a symmetric g
    speed = (thA - th) / T
    drift = np.abs(om) > 1.5 * K * r
    pred = np.sign(om[drift]) * np.sqrt(om[drift] ** 2 - (K * r) ** 2)
    rel = np.abs(speed[drift] - pred) / np.abs(pred)
    check(6, "drifting oscillators run at sqrt(omega^2 - (K r)^2)", np.median(rel) < 0.01,
          f"{drift.sum()} drifters (|omega| > 1.5 K r): median relative error {np.median(rel):.4f}, 90th pct {np.percentile(rel, 90):.4f}; "
          f"locked ones average {np.abs(speed[lock]).max():.1e} rad/s")

    # 7. Gaussian frequencies: onset near K_c = 2/(pi g(0)) = 2 sigma sqrt(2 pi)/pi
    sigma = 0.5; Kg = 2 / (np.pi * (1 / (sigma * math.sqrt(2 * math.pi))))
    from statistics import NormalDist
    omg = np.array([NormalDist(0, sigma).inv_cdf((i + 0.5) / N) for i in range(N)])
    rg = {}
    for f in (0.85, 1.15, 1.5):
        th = rng.uniform(0, 2 * np.pi, N)
        th, rs = run(th, omg, f * Kg, 150.0, record=True)
        rg[f] = rs[-400:].mean()
    check(7, "Gaussian g: sync switches on around K_c = 2/(pi g(0))", rg[0.85] < 0.08 and rg[1.15] > 0.25 and rg[1.5] > rg[1.15],
          f"K_c {Kg:.4f}; r at 0.85 / 1.15 / 1.5 K_c: {rg[0.85]:.3f}, {rg[1.15]:.3f}, {rg[1.5]:.3f}")

    # 8. identical oscillators always sync fully (K > 0), at rate ~K from near-sync
    th = rng.uniform(-0.5, 0.5, 500)
    th, rs = run(th, np.zeros(500), 1.0, 30.0, record=True)
    check(8, "identical oscillators reach r = 1", rs[-1] > 1 - 1e-9, f"r after 30 s: 1 - {1 - rs[-1]:.1e}")

    # 9. lattice with neighbour coupling: phase waves; stronger coupling -> smoother neighbours; deterministic
    def lattice(K, seed, steps=1500):
        rg_ = np.random.default_rng(seed)
        th = rg_.uniform(0, 2 * np.pi, (96, 96)); om_ = 1.0 + 0.1 * rg_.standard_normal((96, 96))
        for _ in range(steps):
            th = lattice_step(th, om_, K, 0.1)
        return th
    L1 = lattice(1.5, 7); L2 = lattice(1.5, 7); L0 = lattice(0.0, 7)
    def local(th):
        return np.abs((np.exp(1j * th) + np.exp(1j * np.roll(th, 1, 0)) + np.exp(1j * np.roll(th, 1, 1))) / 3).mean()
    rglob = order(L1.ravel())[0]
    check(9, "lattice: local order without global order", np.array_equal(L1, L2) and local(L1) > 0.9 and local(L0) < 0.75 and rglob < 0.5,
          f"neighbour coherence {local(L1):.3f} with K 1.5 vs {local(L0):.3f} uncoupled, global r {rglob:.3f}; rerun identical")

    # 10. render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    # (a) phase circles at three times, K = 2.5
    th = rng.uniform(0, 2 * np.pi, 600); om6 = rng.standard_cauchy(600) * gamma; om6 = np.clip(om6, -6, 6)
    snaps, t = [], 0
    for T in (0.0, 4.0, 30.0):
        th, _ = run(th, om6, 2.5, T - t); t = T; snaps.append((T, th.copy()))
    for k, (T, s) in enumerate(snaps):
        ax = fig.add_axes([0.02 + k * 0.16, 0.6, 0.15, 0.34], facecolor="#0f0f12")
        ax.scatter(np.cos(s), np.sin(s), s=6, c=np.clip(om6, -2, 2), cmap="coolwarm", alpha=0.7, linewidths=0)
        r, psi = order(s)
        ax.plot([0, r * np.cos(psi)], [0, r * np.sin(psi)], color="#fff", lw=2)
        ax.add_patch(plt.Circle((0, 0), 1, fill=False, color="#555"))
        ax.set_xlim(-1.2, 1.2); ax.set_ylim(-1.2, 1.2); ax.set_aspect("equal"); ax.set_axis_off()
        ax.set_title(f"t = {T:.0f} s, r = {r:.2f}", color="#ddd", fontsize=8)
    # (b) r vs K with theory
    ax = fig.add_axes([0.53, 0.62, 0.2, 0.3], facecolor="#0f0f12")
    Ks = np.linspace(0, 4.2, 200)
    ax.plot(Ks, np.where(Ks > Kc, np.sqrt(np.clip(1 - Kc / np.maximum(Ks, 1e-9), 0, 1)), 0), color="#888", lw=2, label="sqrt(1 - K_c/K)")
    ax.plot([c[0] for c in curve], [c[1] for c in curve], "o", color="#ff9e4a", ms=4, label="simulated, N 4000")
    ax.set_xlabel("coupling K", color="#aaa", fontsize=7); ax.set_ylabel("r", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    ax.set_title("coherence vs coupling (Lorentzian, K_c = 1)", color="#ddd", fontsize=8, loc="left")
    # (c) firefly flash raster: a flash when the phase wraps past 0
    ax = fig.add_axes([0.78, 0.62, 0.2, 0.3], facecolor="#0f0f12")
    nf = 60; thf = rng.uniform(0, 2 * np.pi, nf); omf = 2 * np.pi * (1 + 0.05 * rng.standard_normal(nf))
    dt = 0.01; xs, ys = [], []
    for step in range(int(12 / dt)):
        Kf = 0.0 if step * dt < 4 else 2.0
        new = rk4(thf, omf, Kf, dt)
        fl = np.floor(new / (2 * np.pi)) > np.floor(thf / (2 * np.pi))
        xs += [step * dt] * fl.sum(); ys += list(np.nonzero(fl)[0]); thf = new
    ax.scatter(xs, ys, s=3, color="#ffe066", linewidths=0)
    ax.axvline(4, color="#58a6ff", lw=0.8)
    ax.set_xlabel("time s (coupling on at 4 s)", color="#aaa", fontsize=7); ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.set_title("60 fireflies: flashes line up", color="#ddd", fontsize=8, loc="left")
    # (d) lattice phases
    ax = fig.add_axes([0.02, 0.04, 0.46, 0.5]); ax.imshow(np.mod(L1, 2 * np.pi), cmap="twilight", interpolation="nearest")
    ax.set_axis_off(); ax.set_title("96x96 lattice, neighbour coupling K 1.5: phase waves and defects", color="#ddd", fontsize=8)
    ax = fig.add_axes([0.52, 0.04, 0.46, 0.5]); ax.imshow(np.mod(L0, 2 * np.pi), cmap="twilight", interpolation="nearest")
    ax.set_axis_off(); ax.set_title("same lattice uncoupled", color="#ddd", fontsize=8)
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
