"""Pulse-coupled oscillators (Mirollo-Strogatz fireflies): flash, nudge the others, fall into step. Own numpy code.

Each oscillator has a phase phi in [0, 1) that grows at rate 1 and a state x = f(phi), with f(0) = 0, f(1) = 1,
f increasing and concave down. When x reaches 1 it fires and resets to 0; every other oscillator jumps
x -> min(1, x + eps). One pushed to 1 fires at the same instant and from then on moves as one with the group
("absorption"). Mirollo and Strogatz (1990) proved that for concave-down f almost every start ends in full
synchrony; with a linear f nothing ever synchronises, and concave-up f pushes oscillators apart.
Their solvable example:  f(phi) = ln(1 + (e^b - 1) phi) / b,   inverse  g(x) = (e^{b x} - 1) / (e^b - 1),
(With N > 2 we scale each flash to eps/(N-1), so a full flash of all the others adds eps; with a fixed eps per
flash, 100 oscillators at eps 0.05 all fire together in the very first avalanche.)
for which the two-oscillator firing map h(phi) = g(eps + f(1 - phi)) is affine with |h'| = e^{b eps}.

The simulation is event driven and exact: between flashes every phase moves by the same amount, so the next
flash is simply 1 - max(phi) away.

    python3 pulse_coupled.py --out pulse_coupled.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


def make_f(b):
    if abs(b) < 1e-12:
        return (lambda p: p), (lambda x: x)
    eb = math.expm1(b)
    return (lambda p: np.log1p(eb * p) / b), (lambda x: np.expm1(b * x) / eb)


def fire_step(phi, f, g, eps, tol=1e-12):
    """Advance to the next flash and resolve it (with cascades). Returns new phases, time advanced, fired mask."""
    dt = 1.0 - phi.max()
    phi = phi + dt
    fired = phi >= 1.0 - tol
    newly = fired.copy()
    x = f(np.minimum(phi, 1.0))
    per = eps / max(len(phi) - 1, 1)          # total pulse eps shared out: each flasher gives eps/(N-1)
    while newly.any():
        k = newly.sum()
        alive = ~fired
        x[alive] = np.minimum(1.0, x[alive] + per * k)
        newly = alive & (x >= 1.0 - tol)
        fired |= newly
    phi = np.where(fired, 0.0, g(x))
    return phi, dt, fired


def groups(phi, tol=1e-9):
    s = np.sort(phi)
    return 1 + int((np.diff(s) > tol).sum())


def run(phi, b, eps, max_flashes=200000, record=False):
    f, g = make_f(b)
    t, rec, ng = 0.0, [], []
    for n in range(max_flashes):
        phi, dt, fired = fire_step(phi, f, g, eps)
        t += dt
        if record:
            rec.append((t, np.nonzero(fired)[0]))
            ng.append((t, groups(phi)))
        if groups(phi) == 1:
            return phi, t, n + 1, rec, ng
    return phi, t, None, rec, ng


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="pulse_coupled.png")
    ap.add_argument("--seed", type=int, default=2)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    rng = np.random.default_rng(a.seed)
    b, eps = 3.0, 0.05
    f, g = make_f(b)

    # 1. f and g are inverses with f(0) = 0, f(1) = 1, f concave down
    p = np.linspace(0, 1, 1001)
    inv = np.abs(g(f(p)) - p).max()
    d2 = np.diff(f(p), 2).max()
    check(1, "f, g inverse; f(0) = 0, f(1) = 1, concave down", inv < 1e-14 and abs(f(0.0)) < 1e-15 and abs(f(1.0) - 1) < 1e-14 and d2 < 0,
          f"max |g(f(p)) - p| {inv:.1e}, largest second difference {d2:.1e}")

    # 2. two-oscillator maps: h affine with slope -e^{b eps}, R = h(h) slope e^{2 b eps}, one repelling fixed point
    lam = math.exp(b * eps)
    h = lambda ph: g(eps + f(1 - ph))
    q = np.linspace(0.2, 0.6, 9)
    sh = np.diff(h(q)) / np.diff(q); R = h(h(q)); sR = np.diff(R) / np.diff(q)
    # fixed point of h(phi) = phi (bisection)
    lo, hi = 0.0, 1.0
    for _ in range(100):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if h(m) - m > 0 else (lo, m)
    phstar = 0.5 * (lo + hi)
    check(2, "two-oscillator firing map", np.allclose(sh, -lam, atol=1e-9) and np.allclose(sR, lam ** 2, atol=1e-8),
          f"h' = {sh.mean():.6f} (-e^(b eps) = {-lam:.6f}), R' = {sR.mean():.6f} (e^(2 b eps) = {lam ** 2:.6f}); "
          f"repelling fixed point phi* = {phstar:.4f}")

    # 3. two oscillators: near the fixed point the distance grows by e^{2 b eps} per round trip until absorption
    ph = np.array([0.0, phstar + 1e-6])
    # follow: after each flash of A, record B's phase
    dist = []
    phi = ph.copy()
    for _ in range(400):
        phi, dt, fired = fire_step(phi, f, g, eps)
        if groups(phi) == 1:
            break
        if fired[0] and not fired[1]:
            dist.append(abs(phi[1] - phstar))
    gr = np.array(dist[1:6]) / np.array(dist[:5])
    check(3, "two oscillators escape the fixed point at rate e^(2 b eps) and lock", groups(phi) == 1 and np.allclose(gr, lam ** 2, rtol=1e-3),
          f"growth per round trip {', '.join(f'{v:.5f}' for v in gr)} (e^(2 b eps) {lam ** 2:.5f}); synchronised after {len(dist)} rounds")

    # 4. N = 100 concave: every one of 30 random starts ends in one group; group count never rises
    flashes, monotone = [], True
    for s in range(30):
        r2 = np.random.default_rng(100 + s)
        phi, t, n, rec, ng = run(r2.uniform(0, 1, 100), b, eps, record=True)
        flashes.append(t if n else np.inf)
        counts = [c for _, c in ng]
        monotone &= all(counts[i + 1] <= counts[i] for i in range(len(counts) - 1))
    ok4 = np.isfinite(flashes).all() and monotone
    check(4, "N = 100, b 3, eps 0.05: full synchrony from every start", ok4,
          f"30/30 synchronised; time to sync {np.min(flashes):.1f}..{np.max(flashes):.1f} cycles (median {np.median(flashes):.1f}); groups never split")

    # 5. linear f: the return map is the identity, two oscillators keep their gap forever
    fl, gl = make_f(0.0)
    phi = np.array([0.0, 0.43])
    gaps = []
    for _ in range(2000):
        phi, dt, fired = fire_step(phi, fl, gl, eps)
        if fired[0] and not fired[1]:
            gaps.append(phi[1])
    check(5, "linear f never synchronises", groups(phi) == 2 and np.ptp(gaps) < 1e-9,
          f"after 2000 flashes still 2 groups; B's phase at A's flash varies by {np.ptp(gaps):.1e}")

    # 6. concave up (b < 0): the fixed point attracts, a near-synchronous pair drifts apart to it
    fu, gu = make_f(-3.0)
    hu = lambda ph: gu(eps + fu(1 - ph))
    lo, hi = 0.0, 1.0
    for _ in range(100):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if hu(m) - m > 0 else (lo, m)
    phu = 0.5 * (lo + hi)
    phi = np.array([0.0, 0.08])
    last = None
    for _ in range(3000):
        phi, dt, fired = fire_step(phi, fu, gu, eps)
        if fired[0] and not fired[1]:
            last = phi[1]
        if groups(phi) == 1:
            break
    check(6, "concave up pushes them apart", groups(phi) == 2 and last is not None and abs(last - phu) < 1e-6,
          f"b -3: pair starting 0.08 apart settles at B's phase {last:.6f} = attracting fixed point {phu:.6f}")

    # 7. stronger pulses or more concavity sync faster (median over 20 starts, N 60)
    def tsync(bb, ee):
        ts = []
        for s in range(20):
            _, t, n, _, _ = run(np.random.default_rng(500 + s).uniform(0, 1, 60), bb, ee)
            ts.append(t if n else np.inf)
        return np.median(ts)
    T = {(bb, ee): tsync(bb, ee) for bb, ee in ((3, 0.02), (3, 0.05), (3, 0.1), (1, 0.05), (6, 0.05))}
    ok7 = T[(3, 0.02)] > T[(3, 0.05)] > T[(3, 0.1)] and T[(1, 0.05)] > T[(3, 0.05)] > T[(6, 0.05)]
    check(7, "faster sync with bigger eps or b", ok7,
          "median cycles to sync: " + ", ".join(f"b {bb} eps {ee}: {v:.1f}" for (bb, ee), v in T.items()))

    # 8. event-driven result equals a fine fixed-step simulation (same first 40 flash times)
    phi0 = rng.uniform(0, 1, 12)
    phi = phi0.copy(); tt = 0.0; ev_times = []
    for _ in range(15):
        phi, dt, _ = fire_step(phi, f, g, eps); tt += dt; ev_times.append(tt)
    dtf = 1e-5; phi = phi0.copy(); tt = 0.0; fs = []
    while len(fs) < 15:
        phi = phi + dtf; tt += dtf
        if (phi >= 1).any():
            # resolve the flash exactly at this step (error O(dtf))
            phi2, dt0, fired = fire_step(phi - (phi.max() - 1) - 1e-15, f, g, eps)
            phi = phi2; fs.append(tt)
    err = np.abs(np.array(fs) - np.array(ev_times)).max()
    check(8, "event-driven = small fixed steps", err < 15 * dtf, f"first 15 flash times agree to {err:.1e} (fixed step 1e-5, each flash can be late by up to one step)")

    # 9. deterministic per seed
    A1 = run(np.random.default_rng(9).uniform(0, 1, 50), b, eps)
    A2 = run(np.random.default_rng(9).uniform(0, 1, 50), b, eps)
    check(9, "same seed, same history", A1[1] == A2[1] and A1[2] == A2[2], f"sync at t {A1[1]:.6f} after {A1[2]} flashes, twice")

    # 10. render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    N = 80
    phi0 = np.random.default_rng(a.seed).uniform(0, 1, N)
    _, tsy, _, rec, ng = run(phi0.copy(), 3.0, 0.03, record=True)
    # keep flashing a few cycles after sync
    phi = np.zeros(N); tt = tsy
    for _ in range(4):
        phi, dt, fired = fire_step(phi, f, g, 0.03); tt += dt; rec.append((tt, np.nonzero(fired)[0]))
    ax = fig.add_axes([0.05, 0.55, 0.55, 0.38], facecolor="#0f0f12")
    order_ = np.argsort(phi0)
    rank = np.empty(N, int); rank[order_] = np.arange(N)
    for t, ids in rec:
        ax.scatter([t] * len(ids), rank[ids], s=4, color="#ffe066", linewidths=0)
    ax.set_xlabel("time (cycles)", color="#aaa", fontsize=7); ax.set_ylabel("firefly (sorted by start phase)", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.set_title(f"80 pulse-coupled fireflies, b 3, eps 0.03: one flash after {tsy:.1f} cycles", color="#ddd", fontsize=8, loc="left")
    ax = fig.add_axes([0.68, 0.55, 0.29, 0.38], facecolor="#0f0f12")
    for bb, col, lab in ((3.0, "#58a6ff", "concave down b 3"), (0.0, "#aaa", "linear"), (-3.0, "#ff9e4a", "concave up b -3")):
        _, _, _, _, ngb = run(np.random.default_rng(a.seed).uniform(0, 1, N), bb, 0.03, max_flashes=3000, record=True)
        ts = [t for t, _ in ngb]; cs = [c for _, c in ngb]
        ax.step(ts, cs, where="post", color=col, lw=1, label=lab)
    ax.set_xlim(0, 60); ax.set_yscale("log")
    ax.set_xlabel("time (cycles)", color="#aaa", fontsize=7); ax.set_ylabel("groups", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    ax.set_title("absorption: groups only merge", color="#ddd", fontsize=8, loc="left")
    ax = fig.add_axes([0.05, 0.07, 0.25, 0.36], facecolor="#0f0f12")
    q = np.linspace(0, 1, 400)
    ax.plot(q, f(q), color="#58a6ff", label="f, b 3"); ax.plot(q, q, color="#aaa", lw=0.8, label="linear")
    ax.plot(q, make_f(-3)[0](q), color="#ff9e4a", label="b -3")
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    ax.set_title("state x = f(phase)", color="#ddd", fontsize=8, loc="left")
    ax = fig.add_axes([0.37, 0.07, 0.25, 0.36], facecolor="#0f0f12")
    hq = h(q); ok_ = (hq >= 0) & (hq <= 1)
    ax.plot(q[ok_], hq[ok_], color="#58a6ff", label="h(phi)")
    Rq = h(np.clip(hq, 0, 1)); ok2 = ok_ & (Rq >= 0) & (Rq <= 1)
    ax.plot(q[ok2], Rq[ok2], color="#c8f", label="R = h(h(phi))")
    ax.plot(q, q, color="#555", lw=0.8); ax.axvline(phstar, color="#888", lw=0.6, ls="--")
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    ax.set_title("two-firefly maps: one repelling fixed point", color="#ddd", fontsize=8, loc="left")
    # a field of fireflies: brightness = how recently each one flashed, just before sync
    ax = fig.add_axes([0.68, 0.06, 0.29, 0.38], facecolor="#050508")
    pos = np.random.default_rng(a.seed + 1).uniform(0, 1, (N, 2))
    tcut = tsy * 0.6
    lastflash = np.full(N, -10.0)
    for t, ids in rec:
        if t <= tcut:
            lastflash[ids] = t
    bright = np.exp(-(tcut - lastflash) / 0.08)
    ax.scatter(pos[:, 0], pos[:, 1], s=20 + 120 * bright, c=np.stack([np.ones(N), 0.9 * np.ones(N), 0.3 + 0 * bright, 0.15 + 0.85 * bright], 1), linewidths=0)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_color("#333")
    ax.set_title(f"field at t = {tcut:.1f}: some groups just flashed", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
