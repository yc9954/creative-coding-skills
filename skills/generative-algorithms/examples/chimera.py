"""Chimera states: identical oscillators on a ring split into a synchronised part and a disordered part.

Abrams and Strogatz, "Chimera states for coupled oscillators" (PRL 2004):
    d phi/dt = omega - integral G(x - x') sin(phi(x) - phi(x') + alpha) dx'     on the ring [-pi, pi)
    G(x) = (1 + A cos x) / (2 pi),   beta = pi/2 - alpha;  their Fig. 1: A = 0.995, beta = 0.18, N = 256,
    RK4 dt 0.025, start phi(x) = 6 r exp(-b x^2) with r uniform in [-1/2, 1/2]. The text we read gave b = 30, but
    from that start our runs lock completely; b = 0.76 (the value usually quoted) gives the chimera, so we use it.
With the local order parameter W(x) = R e^{i Theta} = integral G(x - x') e^{i phi(x')} dx' the right-hand side is
-Im(e^{i(phi + alpha)} conj W), and for the cosine kernel W needs only three sums, so a step costs O(N).
Locked oscillators (R(x) >= |Delta|, Delta = omega - Omega) turn at the common frequency Omega; the rest drift.
In the rotating frame R(x) = |c + a cos x| (their closed form).

    python3 chimera.py --out chimera.png       (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


def field(phi, x, A):
    """W(x) = (1/N) sum_j (1 + A cos(x - x_j)) e^{i phi_j}  (the (1/2pi) and dx' = 2pi/N cancel)."""
    z = np.exp(1j * phi)
    z0 = z.mean(); zp = (z * np.exp(-1j * x)).mean(); zm = (z * np.exp(1j * x)).mean()
    return z0 + 0.5 * A * (np.exp(1j * x) * zp + np.exp(-1j * x) * zm)


def rhs(phi, x, A, alpha, omega=0.0):
    W = field(phi, x, A)
    return omega - np.imag(np.exp(1j * (phi + alpha)) * np.conj(W))


def rk4(phi, x, A, alpha, dt):
    k1 = rhs(phi, x, A, alpha); k2 = rhs(phi + 0.5 * dt * k1, x, A, alpha)
    k3 = rhs(phi + 0.5 * dt * k2, x, A, alpha); k4 = rhs(phi + dt * k3, x, A, alpha)
    return phi + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def setup(N, seed):
    x = -np.pi + 2 * np.pi * np.arange(N) / N
    r = np.random.default_rng(seed).uniform(-0.5, 0.5, N)
    return x, 6 * r * np.exp(-0.76 * x ** 2)


def run(phi, x, A, alpha, T, dt=0.025, record_from=None, every=4):
    n = int(round(T / dt))
    rec = []
    for k in range(n):
        phi = rk4(phi, x, A, alpha, dt)
        if record_from is not None and k * dt >= record_from and k % every == 0:
            rec.append(phi.copy())
    return phi, np.array(rec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="chimera.png")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    N, A, beta = 256, 0.995, 0.18
    alpha = np.pi / 2 - beta
    x, phi0 = setup(N, a.seed)

    # 1. the three-sum field equals the direct double sum
    G = (1 + A * np.cos(x[:, None] - x[None, :])) / (2 * np.pi)
    direct = -(G * np.sin(phi0[:, None] - phi0[None, :] + alpha)).sum(1) * (2 * np.pi / N)
    err = np.abs(direct - rhs(phi0, x, A, alpha)).max()
    check(1, "O(N) field = O(N^2) sum", err < 1e-12, f"max difference {err:.1e}")

    # run to a chimera, then record
    T, Trec = 600.0, 200.0
    phi, rec = run(phi0.copy(), x, A, alpha, T, record_from=T - Trec)
    dtr = 0.025 * 4
    unw = np.unwrap(rec, axis=0)
    freq = (unw[-1] - unw[0]) / ((len(rec) - 1) * dtr)                # mean frequency of each oscillator
    # Omega: the frequency shared by the locked group = the most common frequency
    hist, edges = np.histogram(freq, bins=200)
    k = hist.argmax(); Omega = np.median(freq[(freq >= edges[k] - 1e-3) & (freq <= edges[k + 1] + 1e-3)])
    locked = np.abs(freq - Omega) < 1e-3
    # R(x) in the rotating frame: average W over the recording after removing Omega t
    tgrid = np.arange(len(rec)) * dtr
    Wbar = np.mean([field(rec[i] - Omega * tgrid[i], x, A) for i in range(len(rec))], axis=0)
    R = np.abs(Wbar)

    # 2. a chimera: a locked block and a drifting block, both large
    fl = locked.mean()
    check(2, "chimera: part locked, part drifting", 0.2 < fl < 0.9 and (~locked).sum() > 20,
          f"{locked.sum()} locked, {(~locked).sum()} drifting at A {A}, beta {beta}; common frequency Omega {Omega:.4f}")

    # 3. locked exactly where R(x) >= |Delta| (omega = 0, so Delta = -Omega)
    Delta = abs(Omega)
    pred = R >= Delta
    agree = (pred == locked).mean()
    check(3, "locked where R(x) >= |Delta|", agree > 0.97, f"rule and measurement agree on {agree * 100:.1f}% of oscillators; R from {R.min():.3f} to {R.max():.3f}, |Delta| {Delta:.4f}")

    # 4. R(x) = |c + a cos(x - x0)|: least-squares fit
    xc = x[np.argmax(R)]
    M = np.vstack([np.ones(N), np.cos(x - xc)]).T
    coef, *_ = np.linalg.lstsq(M, R, rcond=None)
    fit = np.abs(M @ coef); res = np.abs(fit - R).max()
    check(4, "R(x) has the closed form |c + a cos x|", res < 0.01, f"c {coef[0]:.4f}, a {coef[1]:.4f}, max residual {res:.1e}")

    # 5. drifting oscillators: frequency offset sqrt(Delta^2 - R^2) (Adler equation, our derivation from Eq. 4)
    dr = ~locked
    pred_off = np.sqrt(np.maximum(Delta ** 2 - R[dr] ** 2, 0))
    meas_off = np.abs(freq[dr] - Omega)
    ok_ = pred_off > 0.02                                             # skip the few right at the lock edge
    rel = np.abs(meas_off[ok_] - pred_off[ok_]) / pred_off[ok_]
    check(5, "drift rate sqrt(Delta^2 - R(x)^2)", np.median(rel) < 0.05,
          f"median relative error {np.median(rel):.4f} over {ok_.sum()} of {dr.sum()} drifters (90th pct {np.percentile(rel, 90):.4f})")

    # 6. the in-phase state is also a solution and turns at -sin(alpha)
    ph, _ = run(np.full(N, 0.3), x, A, alpha, 5.0)
    f_sync = (ph[0] - 0.3) / 5.0
    check(6, "uniform phase stays uniform, frequency -sin(alpha)", np.ptp(ph) < 1e-12 and abs(f_sync + math.sin(alpha)) < 1e-9,
          f"spread {np.ptp(ph):.1e}, frequency {f_sync:.6f} vs {-math.sin(alpha):.6f}")

    # 7. global coupling (A = 0) from the same start: no chimera, everyone locks
    phg, recg = run(phi0.copy(), x, 0.0, alpha, 600.0, record_from=500.0)
    ug = np.unwrap(recg, axis=0); fg = (ug[-1] - ug[0]) / ((len(recg) - 1) * dtr)
    check(7, "A = 0 (all-to-all): no chimera", np.ptp(fg) < 1e-3, f"frequency spread {np.ptp(fg):.1e} after 600 time units")

    # 8. Omega lies between the in-phase frequency and ... (it is slower than -sin(alpha) in magnitude)
    check(8, "chimera turns slower than full sync", abs(Omega) < math.sin(alpha), f"|Omega| {abs(Omega):.4f} < sin(alpha) {math.sin(alpha):.4f}")

    # 9. deterministic per seed
    p1, _ = run(setup(64, 3)[1], setup(64, 3)[0], A, alpha, 20.0); p2, _ = run(setup(64, 3)[1], setup(64, 3)[0], A, alpha, 20.0)
    check(9, "same seed, same run", np.array_equal(p1, p2), "identical")

    # 10. render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    def style(ax, title):
        ax.tick_params(colors="#aaa", labelsize=7)
        for sp in ax.spines.values(): sp.set_color("#555")
        ax.set_title(title, color="#ddd", fontsize=8, loc="left")
    ax = fig.add_axes([0.06, 0.58, 0.4, 0.36], facecolor="#0f0f12")
    ax.scatter(x, np.angle(np.exp(1j * (phi - phi[locked].mean()))), c=np.where(locked, "#58a6ff", "#ff9e4a"), s=6, linewidths=0)
    ax.set_xlabel("position x on the ring", color="#aaa", fontsize=7); ax.set_ylabel("phase (relative)", color="#aaa", fontsize=7)
    style(ax, "snapshot: locked (blue) and drifting (orange)")
    ax = fig.add_axes([0.55, 0.58, 0.4, 0.36], facecolor="#0f0f12")
    ax.plot(x, R, color="#58a6ff", lw=1.5, label="R(x), time-averaged")
    ax.plot(x, fit, "--", color="#ddd", lw=0.8, label="|c + a cos x| fit")
    ax.axhline(Delta, color="#ff9e4a", lw=0.8, label="|Delta| (lock threshold)")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    style(ax, "local order parameter")
    ax = fig.add_axes([0.06, 0.08, 0.4, 0.38], facecolor="#0f0f12")
    ax.plot(x, freq, ".", color="#c8f", ms=3)
    ax.set_xlabel("x", color="#aaa", fontsize=7); ax.set_ylabel("mean frequency", color="#aaa", fontsize=7)
    style(ax, "mean frequencies: flat where locked, arched where drifting")
    ax = fig.add_axes([0.55, 0.08, 0.4, 0.38])
    img = np.mod(rec[::6] - (Omega * tgrid[::6])[:, None], 2 * np.pi)
    ax.imshow(img, aspect="auto", cmap="twilight", origin="lower", extent=[-np.pi, np.pi, T - Trec, T], interpolation="nearest")
    ax.set_xlabel("x", color="#aaa", fontsize=7); ax.set_ylabel("time", color="#aaa", fontsize=7)
    style(ax, "space-time phase in the rotating frame")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
