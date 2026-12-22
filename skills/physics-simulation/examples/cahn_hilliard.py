"""Phase separation with the Cahn-Hilliard equation, own numpy code.

    c_t = lap( f'(c) - kappa lap c ),     f(c) = -c^2 + c^4 / 4,   f'(c) = -2c + c^3

This is the scaled, constant-mobility form used by Zhu, Chen, Shen and Tikare (Phys. Rev. E 60,
1999). c is a conserved composition: the mean never changes, material only moves. The two
equilibrium phases are c = +-sqrt(2); a mixture inside the spinodal (|c| < sqrt(2/3), where
f'' < 0) falls apart at once into a labyrinth (50:50) or droplets (off-critical), and the pattern
then coarsens with a length growing like t^(1/3).

Time stepping: semi-implicit Fourier spectral on a periodic grid, with the stabiliser
A lap(c^{n+1} - c^n) of the kind analysed by Li, Qiao and Tang (arXiv:1410.7541):

    (1 + dt A k^2 + dt kappa k^4) c^{n+1}_k = (1 + dt A k^2) c^n_k - dt k^2 [f'(c^n)]_k

The k = 0 mode is never touched, so the mean is kept to round-off.

    python3 cahn_hilliard.py --out cahn_hilliard.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np
from PIL import Image, ImageDraw

KAPPA = 2.0
SQ2 = math.sqrt(2.0)


def fprime(c):
    return -2.0 * c + c ** 3


def wavenumbers(n, h):
    k = 2 * np.pi * np.fft.fftfreq(n, d=h)
    kr = 2 * np.pi * np.fft.rfftfreq(n, d=h)
    return (k[:, None] ** 2 + kr[None, :] ** 2)


class CH2D:
    def __init__(self, n=256, h=1.0, kappa=KAPPA, dt=1.0, A=2.0):
        self.n, self.h, self.kappa, self.dt, self.A = n, h, kappa, dt, A
        self.k2 = wavenumbers(n, h)
        self.den = 1 + dt * A * self.k2 + dt * kappa * self.k2 ** 2
        self.num = 1 + dt * A * self.k2

    def step(self, c, steps=1):
        ch = np.fft.rfft2(c)
        for _ in range(steps):
            nl = np.fft.rfft2(fprime(c))
            ch = (self.num * ch - self.dt * self.k2 * nl) / self.den
            c = np.fft.irfft2(ch, s=c.shape)
        return c

    def energy(self, c):
        ch = np.fft.rfft2(c)
        # Parseval for rfft: double every column except k_x = 0 (and Nyquist for even n)
        w = np.full(ch.shape, 2.0)
        w[:, 0] = 1.0
        if self.n % 2 == 0:
            w[:, -1] = 1.0
        grad2 = (w * self.k2 * np.abs(ch) ** 2).sum() / c.size  # = sum |grad c|^2 over cells
        bulk = (-c ** 2 + c ** 4 / 4).sum()
        return (bulk + 0.5 * self.kappa * grad2) * self.h ** 2

    def length(self, c):
        """Characteristic length 2 pi / <k> from the first moment of the structure factor."""
        ch = np.fft.rfft2(c - c.mean())
        s = np.abs(ch) ** 2
        s[0, 0] = 0
        k = np.sqrt(self.k2)
        return 2 * np.pi * s.sum() / (k * s).sum()


def relax_1d(n=256, h=0.25, kappa=KAPPA, dt=0.05, steps=6000):
    x = (np.arange(n) - n / 2 + 0.5) * h
    c = np.where(np.abs(x) < n * h / 4, SQ2, -SQ2) * 0.8  # a slab: two interfaces
    k = 2 * np.pi * np.fft.rfftfreq(n, d=h)
    k2 = k * k
    den = 1 + dt * 2.0 * k2 + dt * kappa * k2 * k2
    ch = np.fft.rfft(c)
    for _ in range(steps):
        ch = ((1 + dt * 2.0 * k2) * ch - dt * k2 * np.fft.rfft(fprime(c))) / den
        c = np.fft.irfft(ch, n=n)
    return x, c


def palette(c):
    t = np.clip((c / SQ2 + 1) / 2, 0, 1)[..., None]
    a = np.array([18, 22, 48], float)
    b = np.array([238, 120, 72], float)
    mid = np.array([250, 236, 210], float)
    col = np.where(t < 0.5, a + (mid - a) * (t * 2), mid + (b - mid) * (t * 2 - 1))
    return col.astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="cahn_hilliard.png")
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    rng = np.random.default_rng(7)
    n = 256

    # 1. linear stability: small single modes grow (or decay) at sigma = k^2 (2 - kappa k^2)
    sim = CH2D(n=n, dt=0.001, A=0.0)
    worst = 0.0
    rates = []
    for m in (8, 20, 36, 48, 60):
        kk = 2 * np.pi * m / n
        x = np.arange(n)
        c = 1e-6 * np.cos(kk * x)[None, :] * np.ones((n, 1))
        a0 = np.abs(np.fft.rfft2(c)[0, m])
        c = sim.step(c, 1000)
        a1 = np.abs(np.fft.rfft2(c)[0, m])
        meas = math.log(a1 / a0) / 1.0
        pred = kk * kk * (2 - KAPPA * kk * kk)
        rates.append((m, meas, pred))
        worst = max(worst, abs(meas - pred) / max(abs(pred), 1e-3))
    signs_ok = all((mm > 0) == (pp > 0) for _, mm, pp in rates)
    check(1, "linear growth rate k^2(2 - kappa k^2)", worst < 0.01 and signs_ok,
          ", ".join(f"m={m}: {a:.4f} vs {b:.4f}" for m, a, b in rates))

    # 2. early spinodal pattern peaks near the fastest-growing wavenumber 1/sqrt(kappa)
    sim = CH2D(n=n, dt=0.1, A=0.0)
    c = 0.01 * rng.uniform(-1, 1, (n, n))
    c = sim.step(c, 150)  # t = 15, still nearly linear
    s = np.abs(np.fft.rfft2(c)) ** 2
    s[0, 0] = 0
    kmag = np.sqrt(sim.k2)
    bins = np.linspace(0, 1.5, 61)
    idx = np.digitize(kmag.ravel(), bins)
    prof = np.array([s.ravel()[idx == i].mean() if np.any(idx == i) else 0 for i in range(1, len(bins))])
    kpeak = 0.5 * (bins[np.argmax(prof)] + bins[np.argmax(prof) + 1])
    kfast = 1 / math.sqrt(KAPPA)
    check(2, "early structure-factor peak at 1/sqrt(kappa)", abs(kpeak - kfast) / kfast < 0.06,
          f"peak k = {kpeak:.3f}, predicted {kfast:.3f}, max amplitude {np.abs(c).max():.3f}")

    # 3. plane interface relaxes to sqrt(2) tanh(x / sqrt(kappa))
    x, c1 = relax_1d()
    right = np.abs(x - 16) < 10  # interface at x = +16 (slab half-width n h / 4 = 16)
    prof = -SQ2 * np.tanh((x[right] - 16) / math.sqrt(KAPPA))
    err = np.abs(c1[right] - prof).max()
    check(3, "interface profile sqrt(2) tanh(x/sqrt(kappa))", err < 2e-3,
          f"max error {err:.1e} over 20 units around the interface; plateau {c1[len(c1)//2]:.6f} vs {SQ2:.6f}")

    # 4.-7. critical quench with dt = 1 and the stabiliser, three seeds
    T_LIST = [10, 100, 300, 450, 700, 1000, 1500, 2000, 3000]
    curves, snaps, energies, etimes = [], {}, [], []
    mono, drift = True, 0.0
    for seed in (7, 1, 2):
        sim = CH2D(n=n, dt=1.0, A=2.0)
        c = 0.1 * np.random.default_rng(seed).uniform(-1, 1, (n, n))
        c -= c.mean()
        m0 = c.mean()
        if seed == 7:
            energies.append(sim.energy(c))
            etimes.append(0)
        t, Ls = 0, []
        for T in T_LIST:
            while t < T:
                step = (1 if t < 100 else 25) if seed == 7 else T - t
                c = sim.step(c, min(step, T - t))
                t += min(step, T - t)
                if seed == 7:
                    e = sim.energy(c)
                    if e > energies[-1] + 1e-9 * abs(energies[-1]):
                        mono = False
                    energies.append(e)
                    etimes.append(t)
            Ls.append(sim.length(c))
            if seed == 7:
                snaps[T] = c.copy()
        drift = max(drift, abs(c.mean() - m0))
        curves.append(Ls)
    c = snaps[3000]
    check(4, "mass conserved", drift < 1e-12, f"largest mean drift {drift:.1e} after t = 3000 (3 runs)")
    check(5, "free energy never rises (dt = 1, A = 2)", mono,
          f"E: {energies[0]:.1f} -> {energies[len(energies)//3]:.1f} -> {energies[-1]:.1f} over {len(energies)-1} samples")
    phases = np.percentile(np.abs(c), 50)
    check(6, "domains sit at the equilibrium phases +-sqrt(2)", abs(phases - SQ2) < 0.02,
          f"median |c| = {phases:.4f}, sqrt(2) = {SQ2:.4f}, max |c| {np.abs(c).max():.4f}")
    Tm = np.array(T_LIST, float)
    late = Tm >= 300
    Lm = np.mean(curves, axis=0)
    slopes = [np.polyfit(np.log(Tm[late]), np.log(np.array(l)[late]), 1)[0] for l in curves]
    slope = np.polyfit(np.log(Tm[late]), np.log(Lm[late]), 1)[0]
    p3 = np.polyfit(Tm[late], Lm[late] ** 3, 1)
    r2 = 1 - ((Lm[late] ** 3 - np.polyval(p3, Tm[late])) ** 2).sum() / ((Lm[late] ** 3 - (Lm[late] ** 3).mean()) ** 2).sum()
    check(7, "coarsening: L grows like a power near t^(1/3), L^3 ~ linear in t", 0.25 < slope < 0.36 and r2 > 0.98,
          f"exponent {slope:.3f} (seeds {', '.join(f'{x:.3f}' for x in slopes)}) over t = 300..3000, "
          f"L^3 vs t R^2 {r2:.4f}; mean L = " + ", ".join(f"{x:.1f}" for x in Lm))

    # 8. the stabiliser: dt = 5 blows up without it and stays bounded and monotone with it;
    #    a large stabilised step is stable but slows the coarsening down
    res = {}
    for A in (0.0, 2.0):
        s5 = CH2D(n=n, dt=5.0, A=A)
        cb = 0.1 * np.random.default_rng(7).uniform(-1, 1, (n, n))
        cb -= cb.mean()
        es = [s5.energy(cb)]
        with np.errstate(all="ignore"):
            for _ in range(200):
                cb = s5.step(cb)
                es.append(s5.energy(cb))
        es = np.array(es)
        ok = np.all(np.isfinite(cb)) and np.abs(cb).max() < 2
        res[A] = (ok, bool(np.all(np.diff(es) <= 1e-9 * np.abs(es[:-1]))), cb)
    s4 = CH2D(n=n, dt=4.0, A=2.0)
    c4 = 0.1 * np.random.default_rng(7).uniform(-1, 1, (n, n))
    c4 -= c4.mean()
    c4 = s4.step(c4, 250)
    lag = s4.length(c4) / curves[0][T_LIST.index(1000)]
    x2 = np.linspace(0, 2 * np.pi ** 2, 4000)
    amp0 = np.abs((1 - 5 * 4 * x2) / (1 + 5 * KAPPA * x2 ** 2)).max()
    amp2 = np.abs((1 + 5 * (2 - 4) * x2) / (1 + 5 * 2 * x2 + 5 * KAPPA * x2 ** 2)).max()
    check(8, "dt = 5: A = 0 blows up, A = 2 (= max f''/2) stays bounded and monotone",
          (not res[0.0][0]) and res[2.0][0] and res[2.0][1] and amp0 > 1 and amp2 <= 1 and lag < 0.97,
          f"linear amplification in a pure phase {amp0:.2f} (A=0) vs {amp2:.2f} (A=2); "
          f"at t = 1000 a dt = 4 run has L {lag:.3f} x the dt = 1 run")

    # 9. off-critical: inside the spinodal (0.6) it separates, outside it (0.9) it stays mixed
    out = {}
    for c0 in (0.6, 0.9):
        s2 = CH2D(n=128, dt=1.0, A=2.0)
        cc = c0 + 0.05 * np.random.default_rng(3).uniform(-1, 1, (128, 128))
        v0 = cc.var()
        cc = s2.step(cc, 1500)
        out[c0] = (v0, cc.var(), cc)
    lab = out[0.6][2] < 0
    sep = out[0.6][1] > 0.5 and out[0.9][1] < out[0.9][0] * 1e-3
    check(9, "spinodal edge sqrt(2/3) = 0.816: 0.6 separates, 0.9 stays mixed", sep,
          f"variance 0.6: {out[0.6][0]:.4f} -> {out[0.6][1]:.3f} (minority area {lab.mean():.2f}); "
          f"0.9: {out[0.9][0]:.4f} -> {out[0.9][1]:.1e}")

    # 10. render: critical quench over time + off-critical droplets
    tiles = [snaps[10], snaps[100], snaps[1000], snaps[3000]]
    W = n
    img = Image.new("RGB", (W * 3 + 40, W * 2 + 80), (14, 14, 20))
    d = ImageDraw.Draw(img)
    for i, sn in enumerate(tiles[:3]):
        img.paste(Image.fromarray(palette(sn)), (10 + i * (W + 10), 30))
    img.paste(Image.fromarray(palette(tiles[3])), (10, W + 60))
    drop = np.tile(out[0.6][2], (2, 2))
    img.paste(Image.fromarray(palette(drop)), (20 + W, W + 60))
    # energy curve
    ex0, ey0 = 30 + 2 * W, W + 60
    e = np.array(energies)
    ts = np.log1p(np.array(etimes, float)) / math.log1p(etimes[-1])
    ys = (e - e.min()) / (e.max() - e.min())
    pts = [(ex0 + 10 + (W - 20) * tt, ey0 + 10 + (W - 20) * (1 - yy)) for tt, yy in zip(ts, ys)]
    d.line(pts, fill=(238, 120, 72), width=2)
    for i, lab_t in enumerate(["t = 10", "t = 100", "t = 1000"]):
        d.text((14 + i * (W + 10), 12), lab_t, fill=(220, 220, 230))
    d.text((14, W + 42), "t = 3000", fill=(220, 220, 230))
    d.text((24 + W, W + 42), "mean 0.6: droplets (2x2 tiles)", fill=(220, 220, 230))
    d.text((ex0 + 4, W + 42), "free energy vs log t (never rises)", fill=(220, 220, 230))
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    nonblank = arr.std() > 20
    check(10, "render", nonblank, f"{args.out} {img.size[0]}x{img.size[1]}, pixel std {arr.std():.1f}")

    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
