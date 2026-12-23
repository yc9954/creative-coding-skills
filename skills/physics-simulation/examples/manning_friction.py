"""Manning bed friction for the shallow-water solver: rough channels, normal depth, floods that slow down.

    (h u)_t + ... = -g h z_x - g n^2 q |q| / h^(7/3)         (Manning-Strickler, S_f = n^2 q|q| / h^(10/3))

The friction is applied after each flux step, semi-implicitly:  q <- q / (1 + dt g n^2 |q| / h^(7/3)).
It can only slow the flow down, never reverse it, even on a film of water a millimetre thick, where the
explicit update q <- q - dt g n^2 q|q| / h^(7/3) overshoots and flips sign.

Checked against: normal depth h_n = (n q / sqrt(S0))^(3/5) and the Manning velocity (1/n) h^(2/3) sqrt(S0) on a
long uniform slope; a MacDonald-type steady flow (SWASHES): pick the depth h(x) and discharge, derive the ground
from z_x = (q^2/(g h^3) - 1) h_x - S_f, run the solver and compare; the friction ODE dq/dt = -g n^2 q^2 / h^(7/3).
Uses the HLL + hydrostatic-reconstruction sweep from shallow_water.py.

    python3 manning_friction.py --out manning_friction.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np
from shallow_water import sweep, max_speed, G, DRY


def friction(h, q, n, dt):
    k = np.where(h > DRY, G * n * n * np.abs(q) / np.maximum(h, DRY) ** (7 / 3), 0.0)
    return q / (1 + dt * k)


def friction_explicit(h, q, n, dt):
    return q - dt * np.where(h > DRY, G * n * n * q * np.abs(q) / np.maximum(h, DRY) ** (7 / 3), 0.0)


def run(h, q, z, dx, T, n, cfl=0.45, walls=True, inflow=None, h_in=None, h_out=None, explicit=False, energy=False):
    """inflow: discharge forced into the first cell; h_out: depth held in the last cell (subcritical outflow)."""
    p = np.zeros_like(h)
    t, E = 0.0, []
    while t < T - 1e-12:
        dt = min(cfl * dx / max(max_speed(h, q), 1e-12), T - t)
        h, q, p, _ = sweep(h, q, p, z, dx, dt, True, False, walls)
        q = friction_explicit(h, q, n, dt) if explicit else friction(h, q, n, dt)
        if inflow is not None:
            q[0] = inflow
        if h_in is not None:
            h[0] = h_in
        if h_out is not None:
            h[-1] = h_out
        t += dt
        if energy:
            E.append((t, (0.5 * np.where(h > DRY, q * q / np.maximum(h, DRY), 0) + 0.5 * G * h * h + G * h * z).sum() * dx))
    return h, q, E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="manning_friction.png")
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    # 1 normal depth on a steep (supercritical) slope: free outflow, depth and discharge set at the inlet
    n1, S1, q1, L1 = 0.02, 0.01, 2.0, 1000.0
    hn1 = (n1 * q1 / np.sqrt(S1)) ** 0.6
    conv, profiles = [], {}
    for N in (100, 200, 400, 800):
        dx = L1 / N
        x = (np.arange(N) + 0.5) * dx
        z = S1 * (L1 - x)
        h, q, _ = run(np.full(N, 0.4), np.full(N, q1), z, dx, 1200.0, n1, walls=False, inflow=q1, h_in=0.4)
        conv.append((N, dx * S1 / hn1, h[N // 2:].mean() / hn1 - 1, (q[N // 2:] / h[N // 2:]).mean()))
        profiles[N] = (x, h, hn1)
    errs1 = [e for _, _, e, _ in conv]
    check(1, "normal depth", errs1[-1] < 0.005 and all(1.8 < a_ / b_ < 2.2 for a_, b_ in zip(errs1, errs1[1:])),
          f"n {n1}, slope {S1}, q {q1}: h_n = (n q / sqrt S0)^(3/5) = {hn1:.4f} m; settled depth too deep by "
          + ", ".join(f"{e:.2%}" for e in errs1) + " at 100..800 cells - first order, about 0.18 x (bed drop per cell / depth)")

    # 2 Manning velocity at the finest grid
    uN = conv[-1][3]
    uman = hn1 ** (2 / 3) * np.sqrt(S1) / n1
    check(2, "Manning velocity", abs(uN - uman) / uman < 0.006, f"u {uN:.4f} m/s vs (1/n) h_n^(2/3) sqrt(S0) {uman:.4f} m/s at 800 cells")

    # 3 MacDonald-type steady flow: choose h(x), derive the ground, recover h(x)
    n, qd, L = 0.033, 2.0, 1000.0
    hex_ = lambda x: 1.0 + 0.2 * np.sin(2 * np.pi * x / L) + 0.3 * (x / L)
    xf = np.linspace(0, L, 200001)
    hf = hex_(xf)
    dz = (qd ** 2 / (G * hf ** 3) - 1) * np.gradient(hf, xf) - n * n * qd * qd / hf ** (10 / 3)
    zf = np.concatenate([[0.0], np.cumsum(0.5 * (dz[1:] + dz[:-1]) * np.diff(xf))])
    zf -= zf[-1]
    errs = []
    for N in (100, 200, 400):
        dx = L / N
        x = (np.arange(N) + 0.5) * dx
        z = np.interp(x, xf, zf)
        h, q, _ = run(hex_(x) * 0 + hex_(x).mean(), np.full(N, qd), z, dx, 5000.0, n, walls=False, inflow=qd, h_out=hex_(x[-1]))
        errs.append(np.abs(h - hex_(x)).mean() / hex_(x).mean())
        if N == 200:
            mac = (x, h, z)
    check(3, "MacDonald steady flow", errs[-1] < 0.01 and errs[2] < errs[0],
          f"chosen depth recovered with L1 error {', '.join(f'{e:.2%}' for e in errs)} at 100 / 200 / 400 cells (Froude <= {qd / hex_(xf).min() / np.sqrt(G * hex_(xf).min()):.2f})")

    # 4 friction ODE: uniform flow on a flat bed decays as q0 / (1 + k q0 t)
    hh, q0, nn, T = 0.8, 1.5, 0.05, 60.0
    N = 20; dx = 10.0
    h, q, _ = run(np.full(N, hh), np.full(N, q0), np.zeros(N), dx, T, nn, walls=False)
    k = G * nn * nn / hh ** (7 / 3)
    exact = q0 / (1 + k * q0 * T)
    check(4, "friction decay", abs(q.mean() - exact) / exact < 0.01 and np.ptp(h) < 1e-12,
          f"after {T} s: q {q.mean():.5f} vs q0/(1 + g n^2 q0 t / h^(7/3)) {exact:.5f} (rel err {abs(q.mean() - exact) / exact:.2%}); depth stays flat")

    # 5 thin film: explicit friction flips the flow, semi-implicit does not
    hf_, qf_, dtf = 1e-3, 1e-3, 0.5
    qi = friction(np.array([hf_]), np.array([qf_]), 0.05, dtf)[0]
    qe = friction_explicit(np.array([hf_]), np.array([qf_]), 0.05, dtf)[0]
    check(5, "thin film", 0 < qi < qf_ and qe < -10 * qf_,
          f"1 mm film, q 1e-3, n 0.05, dt 0.5 s: semi-implicit q -> {qi:.2e} (slowed), explicit q -> {qe:.2e} (reversed, x{abs(qe / qf_):.0f})")

    # 6 + 7 closed tank: mass exact, friction drains energy; lake at rest stays still
    N, dx = 200, 0.5
    x = (np.arange(N) + 0.5) * dx
    zt = 0.2 * np.exp(-((x - 50) / 15) ** 2)
    h0 = np.maximum(1.0 + 0.3 * np.exp(-((x - 25) / 5) ** 2) - zt, 0)
    res = {}
    for nn in (0.0, 0.1):
        h, q, E = run(h0.copy(), np.zeros(N), zt, dx, 120.0, nn, energy=True)
        res[nn] = (h, np.array(E))
    m0 = h0.sum() * dx
    dm = max(abs(res[k][0].sum() * dx - m0) for k in res)
    Ef, E0 = res[0.1][1][:, 1], res[0.0][1][:, 1]
    loss_f, loss_0 = (Ef[0] - Ef[-1]), (E0[0] - E0[-1])
    check(6, "closed tank", dm < 1e-10 and np.all(np.diff(Ef) <= 1e-9) and loss_f > loss_0 + 0.1,
          f"mass drift {dm:.1e}; energy falls every step; over 120 s it loses {loss_f:.2f} with n 0.1 and already {loss_0:.2f} with n 0 "
          f"- at 0.5 m cells the first-order scheme's own damping outweighs even a rough bed's")
    hl = np.maximum(1.0 - zt, 0)
    h, q, _ = run(hl.copy(), np.zeros(N), zt, dx, 20.0, 0.05)
    check(7, "lake at rest", np.abs(q).max() < 1e-12, f"still water over a bump with n 0.05: max |q| {np.abs(q).max():.1e} after 20 s")

    # 8 rough beds slow a dam-break front
    N, dx = 800, 0.25
    x = (np.arange(N) + 0.5) * dx
    fronts = []
    for nn in (0.0, 0.01, 0.03, 0.06):
        h, q, _ = run(np.where(x < 50, 1.0, 0.0), np.zeros(N), np.zeros(N), dx, 6.0, nn)
        fronts.append((nn, x[np.nonzero(h > 1e-3)[0].max()] - 50))
    fr = [f for _, f in fronts]
    check(8, "rough beds slow floods", all(a_ > b_ for a_, b_ in zip(fr, fr[1:])),
          "front run-out after 6 s: " + ", ".join(f"n {nn}: {f:.1f} m" for nn, f in fronts) + f" (Ritter 2 sqrt(g h) t = {2 * np.sqrt(G) * 6:.1f} m)")

    # 9 friction balances gravity: at normal depth the slope term and friction cancel cell by cell
    x9, h9, _ = profiles[800]
    S_f = n1 ** 2 * q1 ** 2 / h9[400:] ** (10 / 3)
    # subcritical reach fed by forcing q in the first cell: the discharge that actually flows is not the one forced
    n2, S2, q2_, L2, N2 = 0.033, 0.002, 2.0, 3000.0, 300
    dx2 = L2 / N2; x2 = (np.arange(N2) + 0.5) * dx2
    hn2 = (n2 * q2_ / np.sqrt(S2)) ** 0.6
    h2, qq2, _ = run(np.full(N2, hn2), np.full(N2, q2_), S2 * (L2 - x2), dx2, 8000.0, n2, walls=False, inflow=q2_, h_out=1.5 * hn2)
    qa = qq2[5:N2 // 3].mean()
    check(9, "S_f = S0", np.abs(S_f / S1 - 1).max() < 0.015 and abs(qa - q2_) / q2_ > 0.005,
          f"friction slope n^2 q^2 / h^(10/3) on the settled reach {S_f.min():.5f}..{S_f.max():.5f} vs bed slope {S1}; "
          f"a subcritical reach fed by setting q = 2 in the first cell carries only {qa:.4f} - set a proper inflow state")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.2, 7.6), dpi=100, facecolor="#0f0f12")

    def style(ax, title, xl="", yl=""):
        ax.set_facecolor("#0f0f12"); ax.tick_params(colors="#aaa", labelsize=7)
        for sp in ax.spines.values(): sp.set_color("#555")
        ax.set_title(title, color="#ddd", fontsize=8.5, loc="left"); ax.set_xlabel(xl, color="#aaa", fontsize=7); ax.set_ylabel(yl, color="#aaa", fontsize=7)
    ax = fig.add_axes([0.06, 0.57, 0.42, 0.36])
    xm, hm_, zm = mac
    ax.fill_between(xm, zm.min() - 0.5, zm, color="#5a4632")
    ax.fill_between(xm, zm, zm + hm_, color="#3d7fbf", alpha=0.9)
    ax.plot(xm, zm + hex_(xm), "--", color="#ffd37f", lw=1, label="chosen depth (exact)")
    ax.legend(fontsize=7, facecolor="#1a1a20", labelcolor="#ccc", edgecolor="#444")
    style(ax, "MacDonald-type steady flow: ground derived from the chosen depth", "x (m)", "elevation (m)")
    ax = fig.add_axes([0.56, 0.57, 0.4, 0.36])
    cols = ["#7fd3ff", "#86c59a", "#ffb36b", "#ff7a7a"]
    for (nn, f), c in zip(fronts, cols):
        h, _, _ = run(np.where(x < 50, 1.0, 0.0), np.zeros(N), np.zeros(N), dx, 6.0, nn)
        ax.plot(x - 50, h, color=c, lw=1.2, label=f"n = {nn}")
    ax.set_xlim(-30, 50)
    ax.legend(fontsize=7, facecolor="#1a1a20", labelcolor="#ccc", edgecolor="#444")
    style(ax, "dam break on a dry bed after 6 s: rougher bed, shorter flood", "x from the dam (m)", "depth (m)")
    ax = fig.add_axes([0.06, 0.08, 0.42, 0.36])
    for (key, (xx, hh_, hn_)), c in zip(profiles.items(), ("#ff7a7a", "#ffb36b", "#86c59a", "#7fd3ff")):
        ax.plot(xx, hh_, color=c, lw=1.2, label=f"{key} cells")
    ax.axhline(hn1, color="#ddd", ls=":", lw=1)
    ax.set_ylim(0.38, 0.62)
    ax.legend(fontsize=7, facecolor="#1a1a20", labelcolor="#ccc", edgecolor="#444")
    style(ax, "steep slope (supercritical): depth relaxes to the normal depth (dotted)", "x (m)", "depth (m)")
    ax = fig.add_axes([0.56, 0.08, 0.4, 0.36])
    ax.plot(res[0.0][1][:, 0], res[0.0][1][:, 1] - res[0.0][1][0, 1], color="#7fd3ff", label="n = 0 (numerical loss only)")
    ax.plot(res[0.1][1][:, 0], res[0.1][1][:, 1] - res[0.1][1][0, 1], color="#ffb36b", label="n = 0.1")
    ax.legend(fontsize=7, facecolor="#1a1a20", labelcolor="#ccc", edgecolor="#444")
    style(ax, "sloshing in a closed tank: energy change", "t (s)", "E - E0 (per unit width and density, m^4/s^2)")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
