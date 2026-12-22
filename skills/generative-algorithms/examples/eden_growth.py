"""Eden growth: a blob that grows one cell at a time at a random spot on its edge (tumours, lichen, colonies).

Lattice Eden: occupy a uniformly random empty neighbour of the cluster ("perimeter site") each step. Easy, but the
lattice shows through: big clusters are not round. Off-lattice Eden (as in K. Takeuchi, "Statistics of circular
interface fluctuations in an off-lattice Eden model", 2012): pick a random *active* disc, try to place a touching
unit disc at a uniformly random angle, keep it if it overlaps nothing; time advances by 1/N_active per attempt.
The edge is a Kardar-Parisi-Zhang (KPZ) interface: radius h ~ v t + (Gamma t)^{1/3} chi, so its roughness grows
like t^{1/3} (beta = 1/3) and saturates like L^{1/2} (alpha = 1/2) on a strip of width L. Takeuchi measured
v = 0.5139 for his off-lattice rule.

Our deactivation test (a disc is inactive once none of 48 evenly spaced angles is free) is a simple stand-in for
Takeuchi's geometric one.

    python3 eden_growth.py --out eden_growth.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


# ---------------------------------------------------------------- lattice Eden (cluster from a seed)
def lattice_eden(n, rng, size=None):
    size = size or int(2.2 * math.sqrt(n / math.pi)) * 2 + 20
    occ = np.zeros((size, size), bool)
    c = size // 2
    occ[c, c] = True
    order = np.full((size, size), -1, np.int64); order[c, c] = 0
    per = []; idx = {}
    def add_per(y, x):
        if not occ[y, x] and (y, x) not in idx:
            idx[(y, x)] = len(per); per.append((y, x))
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        add_per(c + dy, c + dx)
    for k in range(1, n):
        j = rng.integers(len(per))
        y, x = per[j]
        last = per.pop(); del idx[(y, x)]
        if j < len(per):
            per[j] = last; idx[last] = j
        occ[y, x] = True; order[y, x] = k
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            add_per(y + dy, x + dx)
    return occ, order, c


# ---------------------------------------------------------------- lattice Eden on a strip (flat start)
def strip_eden(L, n_add, rng, record_every=None):
    H = n_add // L + 64
    occ = np.zeros((H, L), bool); occ[0] = True
    h = np.zeros(L, int)
    per = []; idx = {}
    def add_per(y, x):
        x %= L
        if y < H and not occ[y, x] and (y, x) not in idx:
            idx[(y, x)] = len(per); per.append((y, x))
    for x in range(L):
        add_per(1, x)
    widths = []
    for k in range(n_add):
        j = rng.integers(len(per))
        y, x = per[j]
        last = per.pop(); del idx[(y, x)]
        if j < len(per):
            per[j] = last; idx[last] = j
        occ[y, x] = True
        if y > h[x]: h[x] = y
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if y + dy >= 0:
                add_per(y + dy, x + dx)
        if record_every and (k + 1) % record_every == 0:
            widths.append(((k + 1) / L, h.std()))
    return h, widths


# ---------------------------------------------------------------- off-lattice Eden
class OffLattice:
    def __init__(self, rng, cap=60000):
        self.rng = rng
        self.P = np.zeros((cap, 2)); self.T = np.zeros(cap); self.n = 1
        self.grid = {(0, 0): [0]}
        self.active = [0]; self.where = {0: 0}
        self.t = 0.0
        self.angles = np.linspace(0, 2 * np.pi, 48, endpoint=False)

    def free(self, p):
        cx, cy = math.floor(p[0]), math.floor(p[1])
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for j in self.grid.get((gx, gy), ()):
                    q = self.P[j]
                    if (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 < 1 - 1e-9:
                        return False
        return True

    def deactivate(self, i):
        k = self.where.pop(i); last = self.active.pop()
        if k < len(self.active):
            self.active[k] = last; self.where[last] = k

    def step(self):
        na = len(self.active)
        self.t += 1.0 / na
        i = self.active[self.rng.integers(na)]
        th = self.rng.uniform(0, 2 * np.pi)
        p = (self.P[i, 0] + math.cos(th), self.P[i, 1] + math.sin(th))
        if self.free(p):
            k = self.n; self.P[k] = p; self.T[k] = self.t; self.n += 1
            self.grid.setdefault((math.floor(p[0]), math.floor(p[1])), []).append(k)
            self.where[k] = len(self.active); self.active.append(k)
        else:
            base = self.P[i]
            if not any(self.free((base[0] + math.cos(a), base[1] + math.sin(a))) for a in self.angles):
                self.deactivate(i)

    def run_until(self, t_end):
        while self.t < t_end:
            self.step()

    def heights(self, nb=256):
        P = self.P[:self.n]
        r = np.hypot(P[:, 0], P[:, 1]); ang = np.arctan2(P[:, 1], P[:, 0])
        b = ((ang + np.pi) / (2 * np.pi) * nb).astype(int) % nb
        h = np.zeros(nb); np.maximum.at(h, b, r + 0.5)
        return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="eden_growth.png")
    ap.add_argument("--seed", type=int, default=4)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    rng = np.random.default_rng(a.seed)

    # 1. lattice cluster: compact (no holes deep inside), connected by construction
    occ, order_, c = lattice_eden(30000, rng)
    yy, xx = np.nonzero(occ)
    rr = np.hypot(yy - c, xx - c)
    Rg = np.sqrt(30000 / np.pi)
    yy2, xx2 = np.mgrid[0:occ.shape[0], 0:occ.shape[1]]
    inner = np.hypot(yy2 - c, xx2 - c) < 0.75 * Rg
    holes = (~occ[inner]).sum()
    check(1, "lattice Eden cluster is compact", holes == 0,
          f"30000 cells, no empty site within 0.75 of the equal-area radius {Rg:.1f} ({inner.sum()} sites)")

    # 2. lattice anisotropy: extent along axes vs diagonals, averaged over 4 clusters
    ratios = []
    for s in range(4):
        oc, _, cc = lattice_eden(30000, np.random.default_rng(10 + s))
        ys, xs = np.nonzero(oc); dy, dx = ys - cc, xs - cc
        axis = np.mean([dx.max(), -dx.min(), dy.max(), -dy.min()])
        diag = np.mean([((dx + dy) / math.sqrt(2)).max(), (-(dx + dy) / math.sqrt(2)).max(),
                        ((dx - dy) / math.sqrt(2)).max(), (-(dx - dy) / math.sqrt(2)).max()])
        ratios.append(axis / diag)
    sd = np.std(ratios)
    check(2, "square-lattice shape: at 30000 cells any axis/diagonal bias is below the run-to-run scatter",
          abs(np.mean(ratios) - 1) < 2 * sd + 0.01,
          f"extent along axes / along diagonals {', '.join(f'{v:.3f}' for v in ratios)} (mean {np.mean(ratios):.4f}, spread {sd:.3f})")

    # 3-6. off-lattice: no overlaps, round, speed, roughness exponent
    times = np.array([30, 40, 55, 70, 90, 115])
    runs = 8
    nb = 64                                   # bins of about 2 discs of arc at t 30, so every bin holds a disc
    H = np.zeros((runs, len(times), nb))
    sims = []
    for s in range(runs):
        sim = OffLattice(np.random.default_rng(100 + s))
        for k, T in enumerate(times):
            sim.run_until(T); H[s, k] = sim.heights(nb)
        sims.append(sim)
    sim = sims[0]
    P = sim.P[:sim.n]
    # overlap check with the grid
    worst = 2.0
    for i in range(0, sim.n, 7):
        p = P[i]
        cx, cy = math.floor(p[0]), math.floor(p[1])
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for j in sim.grid.get((gx, gy), ()):
                    if j != i:
                        worst = min(worst, math.hypot(*(P[j] - p)))
    check(3, "off-lattice discs never overlap", worst > 1 - 1e-9, f"{sim.n} discs at t = {times[-1]}, closest pair distance {worst:.9f}")

    # roundness: radius along axes vs diagonals (angular bins) averaged over runs at the last time
    hl = H[:, -1]
    ax_bins = [0, 16, 32, 48]; dg_bins = [8, 24, 40, 56]
    win = lambda b0: np.arange(b0 - 2, b0 + 3) % nb
    axis = np.mean([hl[:, win(b)].mean() for b in ax_bins]); diag = np.mean([hl[:, win(b)].mean() for b in dg_bins])
    check(4, "off-lattice Eden is round", abs(axis / diag - 1) < 0.01, f"mean radius near axes / near diagonals {axis / diag:.4f}")

    hm = H.mean(axis=(0, 2))
    tm = 0.5 * (times[1:] + times[:-1]); dv = np.diff(hm) / np.diff(times)
    vlate = (hm[-1] - hm[2]) / (times[-1] - times[2])
    check(5, "front speed close to Takeuchi's v = 0.5139", abs(vlate / 0.5139 - 1) < 0.05,
          f"d<h>/dt {', '.join(f'{v:.3f}' for v in dv)}; mean speed over t {times[2]}..{times[-1]} = {vlate:.4f}")

    # width: ensemble variance of h at each angle, minus nothing (the ensemble mean per time is the reference)
    W = np.sqrt(((H - H.mean(axis=(0, 2), keepdims=True)) ** 2).mean(axis=(0, 2)))
    beta = np.polyfit(np.log(times[2:]), np.log(W[2:]), 1)[0]
    check(6, "off-lattice edge roughens like t^beta (short runs, noisy fit)", W[-1] > W[2] and 0.1 < beta < 0.45,
          f"W {', '.join(f'{w:.3f}' for w in W)} at t {times.tolist()}; fit beta = {beta:.3f} (Takeuchi needed t up to 2000)")

    # 7. lattice Eden on a strip: beta from the growth phase
    Lw, W2 = 1024, []
    for s in range(8):
        _, widths = strip_eden(Lw, Lw * 300, np.random.default_rng(50 + s), record_every=Lw * 5)
        W2.append([w ** 2 for _, w in widths])
    tt = np.array([w[0] for w in widths]); ww = np.sqrt(np.mean(W2, 0))     # ensemble rms width
    sel = (tt >= 20) & (tt <= 300)
    b_strip = np.polyfit(np.log(tt[sel]), np.log(ww[sel]), 1)[0]
    check(7, "strip of width 1024, 8 runs: beta near 1/3", 0.27 < b_strip < 0.38,
          f"rms width {ww[sel][0]:.2f} at t {tt[sel][0]:.0f} -> {ww[sel][-1]:.2f} at t {tt[sel][-1]:.0f}; fit beta = {b_strip:.3f}")

    # 8. saturation: w_sat ~ L^alpha, alpha near 1/2
    Ls, ws = [16, 32, 64], []
    for Lx in Ls:
        vals = []
        for s in range(3):
            _, wd = strip_eden(Lx, Lx * 1500, np.random.default_rng(300 + s), record_every=Lx * 10)
            vals += [w for t_, w in wd if t_ > 900]
        ws.append(np.mean(vals))
    alpha = np.polyfit(np.log(Ls), np.log(ws), 1)[0]
    check(8, "saturated width grows like L^alpha, alpha near 1/2", 0.35 < alpha < 0.65,
          f"w_sat {', '.join(f'{w:.2f}' for w in ws)} for L {Ls}; fit alpha = {alpha:.3f}")

    # 9. deterministic per seed
    o1, _, _ = lattice_eden(3000, np.random.default_rng(1)); o2, _, _ = lattice_eden(3000, np.random.default_rng(1))
    s1 = OffLattice(np.random.default_rng(2)); s1.run_until(15); s2 = OffLattice(np.random.default_rng(2)); s2.run_until(15)
    check(9, "same seed, same cluster", np.array_equal(o1, o2) and s1.n == s2.n and np.array_equal(s1.P[:s1.n], s2.P[:s2.n]),
          f"lattice identical, off-lattice {s1.n} discs identical")

    # 10. render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import EllipseCollection
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    ax = fig.add_axes([0.01, 0.3, 0.45, 0.65], facecolor="#0f0f12")
    P = sim.P[:sim.n]; T = sim.T[:sim.n]
    ec = EllipseCollection(np.ones(sim.n), np.ones(sim.n), np.zeros(sim.n), units="xy", offsets=P,
                           offset_transform=ax.transData, array=np.mod(T, 10.0), cmap="twilight", linewidths=0)
    ax.add_collection(ec); R = np.abs(P).max() + 2
    ax.set_xlim(-R, R); ax.set_ylim(-R, R); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(f"off-lattice Eden, {sim.n} discs, colour = birth time mod 10", color="#ddd", fontsize=8)
    ax = fig.add_axes([0.5, 0.3, 0.45, 0.65], facecolor="#0f0f12")
    im = np.where(occ, order_ / order_.max(), np.nan)
    ys, xs = np.nonzero(occ); pad = 4
    ax.imshow(im[ys.min() - pad:ys.max() + pad, xs.min() - pad:xs.max() + pad], cmap="magma", interpolation="nearest")
    ax.set_axis_off(); ax.set_title(f"square-lattice Eden, 30000 cells: axes/diagonals {np.mean(ratios):.3f}", color="#ddd", fontsize=8)
    ax = fig.add_axes([0.06, 0.05, 0.42, 0.2], facecolor="#0f0f12")
    hs, _ = strip_eden(256, 256 * 60, np.random.default_rng(a.seed))
    ax.fill_between(np.arange(256), 0, hs, color="#e0a85a", step="mid")
    ax.set_xlim(0, 255); ax.set_ylim(hs.min() - 8, hs.max() + 3); ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.set_title("lattice Eden on a strip of width 256 after 60 layers", color="#ddd", fontsize=8, loc="left")
    ax = fig.add_axes([0.58, 0.05, 0.38, 0.2], facecolor="#0f0f12")
    ax.loglog(tt, ww, color="#58a6ff", lw=1, label=f"strip L 1024, 8 runs (beta {b_strip:.2f})")
    ax.loglog(times, W, "o", color="#ff9e4a", ms=3, label=f"off-lattice radius (beta {beta:.2f})")
    ax.loglog(tt[sel], ww[sel][0] * (tt[sel] / tt[sel][0]) ** (1 / 3), "--", color="#888", lw=0.8, label="t^(1/3)")
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    ax.set_title("interface width vs time (KPZ)", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    imv = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", imv.std() > 15, f"{a.out} {imv.shape[1]}x{imv.shape[0]}, pixel std {imv.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
