"""Swarmalators: particles that both swarm (move) and sync (carry a phase), O'Keeffe, Hong and Strogatz 2017.

    dx_i/dt     = (1/N) sum_j [ (x_j - x_i)/|x_j - x_i| (1 + J cos(theta_j - theta_i)) - (x_j - x_i)/|x_j - x_i|^2 ]
    dtheta_i/dt = (K/N) sum_j sin(theta_j - theta_i) / |x_j - x_i|
J > 0: like phases attract; K > 0: nearby phases pull together. Five states (paper's examples):
    static sync (0.1, 1)   static async (0.1, -1)   static phase wave (1, 0)
    splintered phase wave (1, -0.1)   active phase wave (1, -0.75)
Order parameter S = max(S+, S-), S+- = |mean of e^{i(phi_j +- theta_j)}|, phi_j = the particle's polar angle.
Own numpy code, Heun's method (as in the paper's order-parameter runs), all pairs O(N^2).

    python3 swarmalators.py --out swarmalators.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


def rhs(X, th, J, K, linear=False):
    d = X[None, :, :] - X[:, None, :]                  # d[i, j] = x_j - x_i
    r2 = (d ** 2).sum(-1)
    np.fill_diagonal(r2, np.inf)
    r = np.sqrt(r2)
    dth = th[None, :] - th[:, None]
    att = (1 + J * np.cos(dth)) * (1.0 if linear else 1 / r)     # linear kernel: attraction grows with distance
    rep = 1 / r2
    N = len(th)
    v = ((att - rep)[:, :, None] * d).sum(1) / N
    w = K / N * (np.sin(dth) / r).sum(1)
    return v, w


def heun(X, th, J, K, dt, linear=False):
    v1, w1 = rhs(X, th, J, K, linear)
    v2, w2 = rhs(X + dt * v1, th + dt * w1, J, K, linear)
    return X + 0.5 * dt * (v1 + v2), th + 0.5 * dt * (w1 + w2)


def run(J, K, N, T, dt=0.1, seed=0, track=False, linear=False):
    rng = np.random.default_rng(seed)
    X = rng.uniform(-1, 1, (N, 2)); th = rng.uniform(-np.pi, np.pi, N)
    X0, th0 = X.copy(), th.copy()
    hist = []
    for k in range(int(round(T / dt))):
        X, th = heun(X, th, J, K, dt, linear)
        if track:
            hist.append((X.copy(), th.copy()))
    return X, th, hist


def order(X, th):
    c = X - X.mean(0)
    phi = np.arctan2(c[:, 1], c[:, 0])
    sp = abs(np.exp(1j * (phi + th)).mean()); sm = abs(np.exp(1j * (phi - th)).mean())
    return max(sp, sm)


def radii(X):
    return np.linalg.norm(X - X.mean(0), axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="swarmalators.png")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    N = 150
    reff = lambda X: math.sqrt(2 * (radii(X) ** 2).mean())   # radius of the uniform disc with the same spread
    states = {}
    # the radius formulas belong to the solvable variant with a linear attraction kernel (x_j - x_i)(1 + J cos)
    for name, J, K, T in (("static sync", 0.1, 1.0, 150), ("static async", 0.1, -1.0, 100), ("static phase wave", 0.5, 0.0, 150)):
        states[name] = run(J, K, N, T, seed=a.seed, linear=True)[:2] + (J, K)

    # 1. static sync: one disc of radius (1 + J)^(-1/2), phases pulled together
    X, th, J, K = states["static sync"]
    R = reff(X); coh = abs(np.exp(1j * th).mean())
    pred = (1 + J) ** -0.5
    check(1, "static sync (linear kernel): disc radius (1+J)^(-1/2), phases together", abs(R / pred - 1) < 0.01 and coh > 0.99,
          f"equal-spread radius {R:.4f} vs {pred:.4f}, phase coherence {coh:.4f}")

    # 2. static async: disc of radius 1, phases scattered (S small)
    X, th, J, K = states["static async"]
    R = reff(X); S = order(X, th)
    check(2, "static async (linear kernel): radius 1, no order", abs(R - 1) < 0.01 and S < 0.15, f"equal-spread radius {R:.4f}, S {S:.3f}")

    # 3. static phase wave: annulus with outer radius R2 = Delta_J/(2 sqrt 3), phase locked to angle (S near 1)
    X, th, J, K = states["static phase wave"]
    rr = radii(X); S = order(X, th)
    DJ = math.sqrt((3 * J - math.sqrt(36 - 15 * J) * math.sqrt(J + 4) - 12) / (J - 2))
    R2 = DJ / (2 * math.sqrt(3))
    check(3, "static phase wave (linear kernel, J 0.5): annulus, phase = angle", abs(rr.max() / R2 - 1) < 0.03 and S > 0.98,
          f"outer radius {rr.max():.4f} vs R2 = {R2:.4f} (small-J estimate 1 + J/6 = {1 + J / 6:.4f}), inner {rr.min():.4f}, S {S:.4f}")

    # 4. the paper's own model (unit-vector attraction): async disc is wider than 1; phase waves split and move
    Xu, thu, _ = run(0.1, -1.0, N, 100, seed=a.seed)
    Ru = reff(Xu)
    def settle_and_move(J, K, T0=200, T1=230):
        X, th, _ = run(J, K, N, T0, seed=a.seed)
        S = order(X, th)
        travel = 0.0; turn = np.zeros(N)
        for _ in range(int((T1 - T0) / 0.1)):
            Xn, thn = heun(X, th, J, K, 0.1)
            travel += np.linalg.norm(Xn - X, axis=1).mean(); turn += thn - th
            X, th = Xn, thn
        return X, th, S, travel / (T1 - T0), np.abs(turn).mean() / (T1 - T0)
    Xs, ths, Ss, vs, ws = settle_and_move(1.0, -0.1)
    Xa, tha, Sa, va, wa = settle_and_move(1.0, -0.75)
    states["splintered phase wave"] = (Xs, ths, 1.0, -0.1); states["active phase wave"] = (Xa, tha, 1.0, -0.75)
    check(4, "paper's model: async radius above 1; splintered quivers, active phase wave keeps cycling",
          1.05 < Ru < 1.15 and Sa < Ss and va > 3 * vs and wa > 3 * ws,
          f"async equal-spread radius {Ru:.4f}; S splintered {Ss:.3f}, active {Sa:.3f}; mean speed {vs:.4f} vs {va:.4f}, "
          f"mean |phase rate| {ws:.4f} vs {wa:.4f}")

    # 5. invariants: centroid and mean phase never move (antisymmetric pair terms)
    rng = np.random.default_rng(a.seed + 5)
    X = rng.uniform(-1, 1, (N, 2)); th = rng.uniform(-np.pi, np.pi, N)
    c0, m0 = X.mean(0), th.mean()
    for _ in range(200):
        X, th = heun(X, th, 0.5, -0.4, 0.1)
    dc, dm = np.abs(X.mean(0) - c0).max(), abs(th.mean() - m0)
    check(5, "centroid and mean phase conserved", dc < 1e-12 and dm < 1e-12, f"centroid drift {dc:.1e}, mean-phase drift {dm:.1e} over 200 steps")

    # 6. Heun is second order
    Xi = rng.uniform(-1, 1, (60, 2)); thi = rng.uniform(-np.pi, np.pi, 60)
    def integ(dt, T=0.5):
        X, th = Xi.copy(), thi.copy()
        for _ in range(int(round(T / dt))):
            X, th = heun(X, th, 0.5, 0.3, dt)
        return X
    ref = integ(0.0002)
    e = [np.abs(integ(h) - ref).max() for h in (0.004, 0.002, 0.001)]
    p = [math.log2(e[i] / e[i + 1]) for i in range(2)]
    check(6, "Heun convergence order 2", all(1.8 < v < 2.3 for v in p), f"errors {e[0]:.2e}, {e[1]:.2e}, {e[2]:.2e} (order {p[0]:.2f}, {p[1]:.2f})")

    # 7. static async loses stability near K_c ~ -1.2 J (paper: about -0.53 seen at J = 0.5)
    Sk = {}
    for K in (-0.9, -0.3):
        X, th, _ = run(0.5, K, N, 150, seed=a.seed + 7)
        Sk[K] = order(X, th)
    check(7, "J 0.5: no order well below K_c, order above it", Sk[-0.9] < 0.15 and Sk[-0.3] > 0.3,
          f"S at K -0.9: {Sk[-0.9]:.3f}, at K -0.3: {Sk[-0.3]:.3f} (K_c about -0.6 by the paper's estimate, -0.53 seen)")

    # 8. J = 0 decouples space from phase: the swarm is the radius-1 disc whatever K does
    X, th, _ = run(0.0, 0.5, N, 100, seed=a.seed + 8, linear=True)
    R0 = reff(X)
    check(8, "J = 0 (linear kernel): a radius-1 disc whatever the phases do", abs(R0 - 1) < 0.01, f"equal-spread radius {R0:.4f}")

    # 9. deterministic per seed
    A1 = run(0.5, 0.2, 80, 10, seed=3)[0]; A2 = run(0.5, 0.2, 80, 10, seed=3)[0]
    check(9, "same seed, same swarm", np.array_equal(A1, A2), "two runs identical")

    # 10. render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    names = list(states)
    pos = [[0.01, 0.52, 0.32, 0.43], [0.34, 0.52, 0.32, 0.43], [0.67, 0.52, 0.32, 0.43], [0.01, 0.04, 0.32, 0.43], [0.34, 0.04, 0.32, 0.43]]
    for nm, p_ in zip(names, pos):
        X, th, J, K = states[nm]
        ax = fig.add_axes(p_, facecolor="#0f0f12")
        c = X - X.mean(0)
        ax.scatter(c[:, 0], c[:, 1], c=np.mod(th, 2 * np.pi), cmap="hsv", vmin=0, vmax=2 * np.pi, s=14, linewidths=0)
        ax.set_xlim(-1.5, 1.5); ax.set_ylim(-1.5, 1.5); ax.set_aspect("equal"); ax.set_axis_off()
        kern = "linear kernel" if nm.startswith("static") else "paper's model"
        ax.set_title(f"{nm} (J {J}, K {K}, {kern}), S {order(X, th):.2f}", color="#ddd", fontsize=8)
    ax = fig.add_axes([0.72, 0.1, 0.25, 0.32], facecolor="#0f0f12")
    Ks = [-1.0, -0.8, -0.6, -0.45, -0.3, -0.15, 0.0]
    Ss_ = [order(*run(0.5, K, 100, 120, seed=a.seed + 11)[:2]) for K in Ks]
    ax.plot(Ks, Ss_, "o-", color="#ff9e4a", ms=3)
    ax.axvline(-0.6, color="#888", lw=0.8, ls="--")
    ax.set_xlabel("K (J = 0.5)", color="#aaa", fontsize=7); ax.set_ylabel("S", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.set_title("order appears above K_c (~ -1.2 J)", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
