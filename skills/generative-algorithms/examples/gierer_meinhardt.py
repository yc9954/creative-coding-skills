"""Gierer-Meinhardt activator-inhibitor patterns: spots, and stripes from saturation. Own numpy code.

    a_t = Da lap a + a^2 / (h (1 + kappa a^2)) - a + rho_a
    h_t = Dh lap h + a^2 - nu h

This is the activator-inhibitor model of Gierer and Meinhardt (Kybernetik 12, 1972, eq. 15 and its
saturated form eq. 16), written with the activator's removal rate and source density set to 1 so
concentrations sit near 1. The activator makes more of itself and of its inhibitor; the inhibitor
spreads much faster (Dh >> Da) and shuts the activator down around each peak. kappa = 0 gives
isolated spots; a little saturation (kappa > 0) caps the peaks so activated regions widen into
stripes; too much saturation kills the pattern.

Linear (Turing) analysis at the uniform state (a*, h*): J = [[fa, fh], [ga, gh]] with
fa = 2a/(h(1 + kappa a^2)^2) - 1, fh = -a^2/(h^2(1 + kappa a^2)), ga = 2a, gh = -nu. Patterns grow
when the uniform state is stable (tr J < 0, det J > 0) but det(J - k^2 D) < 0 for some k, i.e.
Dh fa + Da gh > 2 sqrt(Da Dh det J); the fastest mode sits near k^2 = (Dh fa + Da gh) / (2 Da Dh).

Numerics: periodic grid, diffusion implicit in Fourier space, reaction explicit (IMEX Euler).

    python3 gierer_meinhardt.py --out gierer_meinhardt.png     (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np
from PIL import Image, ImageDraw

DA, DH, NU, RHO_A = 1.0, 30.0, 2.0, 0.01


def steady(nu=NU, rho_a=RHO_A, kappa=0.0):
    """Uniform state: h = a^2/nu and nu/(1 + kappa a^2) - a + rho_a = 0 (one root, bisection)."""
    F = lambda a: nu / (1 + kappa * a * a) - a + rho_a
    lo, hi = 1e-12, nu + rho_a + 1
    for _ in range(200):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if F(m) > 0 else (lo, m)
    a = 0.5 * (lo + hi)
    return a, a * a / nu


def jac(a, h, nu=NU, kappa=0.0):
    s = 1 + kappa * a * a
    return np.array([[2 * a / (h * s * s) - 1, -a * a / (h * h * s)], [2 * a, -nu]])


def growth(k2, J, Da=DA, Dh=DH):
    """Largest real part of the eigenvalues of J - k^2 D."""
    M = J - np.diag([Da * k2, Dh * k2])
    return float(np.max(np.linalg.eigvals(M).real))


def turing_margin(J, Da=DA, Dh=DH):
    det = np.linalg.det(J)
    return J[0, 0] * Dh + J[1, 1] * Da - 2 * math.sqrt(Da * Dh * det)


class GM:
    def __init__(self, shape, h=0.5, Da=DA, Dh=DH, nu=NU, rho_a=RHO_A, kappa=0.0, dt=0.05):
        self.shape, self.dt = shape, dt
        self.nu, self.rho_a, self.kappa = nu, rho_a, kappa
        if len(shape) == 1:
            self.k2 = (2 * np.pi * np.fft.rfftfreq(shape[0], d=h)) ** 2
            self.fwd, self.inv = np.fft.rfft, (lambda X: np.fft.irfft(X, n=shape[0]))
        else:
            ky = 2 * np.pi * np.fft.fftfreq(shape[0], d=h)
            kx = 2 * np.pi * np.fft.rfftfreq(shape[1], d=h)
            self.k2 = ky[:, None] ** 2 + kx[None, :] ** 2
            self.fwd, self.inv = np.fft.rfft2, (lambda X: np.fft.irfft2(X, s=shape))
        self.da = 1 / (1 + dt * Da * self.k2)
        self.dh = 1 / (1 + dt * Dh * self.k2)

    def step(self, a, hh, steps=1):
        kap = self.kappa
        for _ in range(steps):
            fa = a * a / (hh * (1 + kap * a * a)) - a + self.rho_a
            fh = a * a - self.nu * hh
            a = self.inv((self.fwd(a) + self.dt * self.fwd(fa)) * self.da)
            hh = self.inv((self.fwd(hh) + self.dt * self.fwd(fh)) * self.dh)
        return a, hh


def skew(p):
    q = p - p.mean()
    return float((q ** 3).mean() / (q ** 2).mean() ** 1.5)


def peak_k(p, h):
    s = np.abs(np.fft.rfft2(p - p.mean())) ** 2
    ky = 2 * np.pi * np.fft.fftfreq(p.shape[0], d=h)
    kx = 2 * np.pi * np.fft.rfftfreq(p.shape[1], d=h)
    k = np.sqrt(ky[:, None] ** 2 + kx[None, :] ** 2)
    bins = np.arange(0.0, 2.0, 0.02)
    idx = np.digitize(k.ravel(), bins)
    prof = np.bincount(idx, weights=s.ravel(), minlength=len(bins) + 1)[1:len(bins)]
    cnt = np.bincount(idx, minlength=len(bins) + 1)[1:len(bins)]
    prof = prof / np.maximum(cnt, 1)
    j = int(np.argmax(prof))
    return float(0.5 * (bins[j] + bins[j + 1]))  # peak of the ring-averaged spectrum


def count_peaks_1d(a):
    return int(np.sum((a > np.roll(a, 1)) & (a >= np.roll(a, -1)) & (a > a.mean())))


def shade(p, pal):
    t = np.clip((p - p.min()) / (p.max() - p.min() + 1e-12), 0, 1)
    stops = np.array(pal, float)
    x = t * (len(stops) - 1)
    i = np.minimum(x.astype(int), len(stops) - 2)
    f = (x - i)[..., None]
    return (stops[i] * (1 - f) + stops[i + 1] * f).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="gierer_meinhardt.png")
    ap.add_argument("--seed", type=int, default=8, help="noise seed of the kappa-sweep picture")
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    # 1. uniform state solves both equations and is stable to uniform perturbations
    rows, ok1 = [], True
    for kap in (0.0, 0.05):
        a0, h0 = steady(kappa=kap)
        ra = a0 * a0 / (h0 * (1 + kap * a0 * a0)) - a0 + RHO_A
        rh = a0 * a0 - NU * h0
        J = jac(a0, h0, kappa=kap)
        tr, det = np.trace(J), np.linalg.det(J)
        ok1 &= max(abs(ra), abs(rh)) < 1e-12 and tr < 0 and det > 0
        rows.append(f"kappa {kap}: a* {a0:.4f}, h* {h0:.4f}, residual {max(abs(ra), abs(rh)):.0e}, tr {tr:.3f}, det {det:.3f}")
    check(1, "uniform state exact and stable without diffusion", ok1, "; ".join(rows))

    # 2. linear growth of single modes = largest eigenvalue of J - k^2 D
    n1, hx = 256, 0.5
    a0, h0 = steady()
    J0 = jac(a0, h0)
    g = GM((n1,), h=hx, dt=0.002)
    x = np.arange(n1) * hx
    res = []
    for m in (4, 8, 11, 16, 24):
        k = 2 * np.pi * m / (n1 * hx)
        a = a0 + 1e-7 * np.cos(k * x)
        hh = np.full(n1, h0)
        a, hh = g.step(a, hh, 2500)          # t = 5: let the slower eigenvector fade
        c1 = abs(np.fft.rfft(a)[m])
        a, hh = g.step(a, hh, 2500)          # t = 10
        c2 = abs(np.fft.rfft(a)[m])
        res.append((k, math.log(c2 / c1) / 5.0, growth(k * k, J0)))
    worst = max(abs(m_ - p_) for _, m_, p_ in res)
    check(2, "single-mode growth = top eigenvalue of J - k^2 D", worst < 0.01,
          ", ".join(f"k={k:.2f}: {m_:+.4f} vs {p_:+.4f}" for k, m_, p_ in res))

    # 3. Turing threshold in Dh: below it noise dies out, above it a pattern grows
    lo, hi = DA * 1.01, 200.0
    for _ in range(100):
        m = 0.5 * (lo + hi)
        lo, hi = (lo, m) if turing_margin(J0, Dh=m) > 0 else (m, hi)
    dhc = 0.5 * (lo + hi)
    var = {}
    for f in (0.85, 1.2):
        gg = GM((512,), h=hx, Dh=f * dhc, dt=0.05)
        a = a0 * (1 + 1e-3 * np.random.default_rng(4).standard_normal(512))
        v0 = a.var()
        a, hh = gg.step(a, np.full(512, h0), 4000)
        var[f] = a.var() / v0
    check(3, "Turing threshold Dh_c (kappa 0)", var[0.85] < 1e-2 and var[1.2] > 1e3,
          f"Dh_c = {dhc:.3f} (Da 1, nu 2); variance ratio after t = 200: {var[0.85]:.1e} at 0.85 Dh_c, {var[1.2]:.1e} at 1.2 Dh_c")

    # 4. saturation threshold kappa_c at Dh = 30
    lo, hi = 0.0, 1.0
    for _ in range(100):
        m = 0.5 * (lo + hi)
        a_, h_ = steady(kappa=m)
        lo, hi = (m, hi) if turing_margin(jac(a_, h_, kappa=m)) > 0 else (lo, m)
    kc = 0.5 * (lo + hi)
    var = {}
    for f in (0.8, 1.2):
        a_, h_ = steady(kappa=f * kc)
        gg = GM((512,), h=hx, kappa=f * kc, dt=0.05)
        a = a_ * (1 + 1e-3 * np.random.default_rng(5).standard_normal(512))
        v0 = a.var()
        a, hh = gg.step(a, np.full(512, h_), 6000)
        var[f] = a.var() / v0
    check(4, "saturation threshold kappa_c: patterns vanish beyond it", var[0.8] > 1e3 and var[1.2] < 1e-2,
          f"kappa_c = {kc:.4f}; variance ratio after t = 300: {var[0.8]:.1e} at 0.8 kappa_c, {var[1.2]:.1e} at 1.2 kappa_c")

    # 5.-7. 2D: spots (kappa 0) and stripes (kappa 0.05)
    n2 = 192
    out = {}
    for kap in (0.0, 0.05):
        a_, h_ = steady(kappa=kap)
        gg = GM((n2, n2), h=hx, kappa=kap, dt=0.05)
        a = a_ * (1 + 0.01 * np.random.default_rng(1).standard_normal((n2, n2)))
        hh = np.full((n2, n2), h_)
        amin = hmin = np.inf
        for _ in range(8):
            a, hh = gg.step(a, hh, 500)
            amin, hmin = min(amin, a.min()), min(hmin, hh.min())
        ks = np.linspace(0.01, 2, 2000)
        kfast = ks[np.argmax([growth(k * k, jac(a_, h_, kappa=kap)) for k in ks])]
        out[kap] = dict(a=a, h=hh, amin=amin, hmin=hmin, kf=kfast, kp=peak_k(a, hx))
    sp, st = out[0.0], out[0.05]
    errs = [abs(o["kp"] - o["kf"]) / o["kf"] for o in (sp, st)]
    check(5, "pattern wavenumber near the fastest-growing mode", max(errs) < 0.12,
          f"spots <k> {sp['kp']:.3f} vs {sp['kf']:.3f}; stripes {st['kp']:.3f} vs {st['kf']:.3f}")
    frac_sp, frac_st = (sp["a"] > sp["a"].mean()).mean(), (st["a"] > st["a"].mean()).mean()
    check(6, "kappa 0 -> isolated spots, kappa 0.05 -> stripes",
          skew(sp["a"]) > 1.0 and abs(skew(st["a"])) < 0.5 and frac_sp < 0.35 and 0.4 < frac_st < 0.6,
          f"skew {skew(sp['a']):.2f} vs {skew(st['a']):.2f}; area above mean {frac_sp:.2f} vs {frac_st:.2f}; "
          f"peak a {sp['a'].max():.2f} vs {st['a'].max():.2f}")
    check(7, "concentrations stay positive", min(sp["amin"], st["amin"], sp["hmin"], st["hmin"]) > 0,
          f"min a {min(sp['amin'], st['amin']):.4f}, min h {min(sp['hmin'], st['hmin']):.4f} over t = 0..200")

    # 8. the number of peaks scales with the domain (1D, kappa 0)
    counts = []
    for nn in (256, 1024):
        gg = GM((nn,), h=hx, dt=0.05)
        a = a0 * (1 + 0.01 * np.random.default_rng(6).standard_normal(nn))
        a, hh = gg.step(a, np.full(nn, h0), 6000)
        counts.append(count_peaks_1d(a))
    lam = 2 * math.pi / sp["kf"]
    check(8, "peak count ~ length / wavelength", abs(counts[1] / counts[0] - 4) < 0.6,
          f"{counts[0]} peaks on L = {256*hx:.0f}, {counts[1]} on L = {1024*hx:.0f} (L / lambda_fast = {256*hx/lam:.1f}, {1024*hx/lam:.1f})")

    # 9. implicit diffusion: dt = 0.05 is 12x the explicit limit h^2/(2 Dh) and agrees with dt = 0.01
    finals = []
    for dt in (0.05, 0.01):
        gg = GM((256,), h=hx, dt=dt)
        a = a0 * (1 + 0.01 * np.cos(2 * np.pi * 11 * np.arange(256) / 256))
        a, hh = gg.step(a, np.full(256, h0), int(round(12 / dt)))
        finals.append(a)
    diff = np.abs(finals[0] - finals[1]).max() / finals[1].max()
    explicit = hx * hx / (2 * DH)
    check(9, "large implicit step matches a small one", 1e-6 < diff < 0.05,
          f"max difference {diff:.2%} of the peak {finals[1].max():.2f} at t = 12, mid-growth (dt 0.05 vs 0.01; explicit diffusion limit {explicit:.4f})")

    # 10. render: spots, stripes, inhibitor of the spots, and a kappa sweep across x
    hot = [(8, 6, 20), (90, 20, 70), (220, 80, 50), (255, 200, 90), (255, 250, 230)]
    cool = [(5, 15, 25), (20, 70, 100), (110, 190, 200), (240, 250, 250)]
    nxs, nys = 576, 144
    kap_x = 0.06 * (np.arange(nxs) / (nxs - 1))[None, :]
    gs = GM((nys, nxs), h=hx, dt=0.05)
    a_s, h_s = steady()
    a = a_s * (1 + 0.01 * np.random.default_rng(args.seed).standard_normal((nys, nxs)))
    hh = np.full((nys, nxs), h_s)
    for _ in range(4000):
        fa = a * a / (hh * (1 + kap_x * a * a)) - a + RHO_A
        fh = a * a - NU * hh
        a = gs.inv((gs.fwd(a) + gs.dt * gs.fwd(fa)) * gs.da)
        hh = gs.inv((gs.fwd(hh) + gs.dt * gs.fwd(fh)) * gs.dh)
    W = n2
    img = Image.new("RGB", (3 * W + 40, W + 2 * nys + 80), (8, 8, 12))
    d = ImageDraw.Draw(img)
    for i, (p, pal, lab) in enumerate([(sp["a"], hot, "kappa 0: spots (activator)"),
                                        (st["a"], hot, "kappa 0.05: stripes"),
                                        (sp["h"], cool, "kappa 0: inhibitor")]):
        img.paste(Image.fromarray(shade(p, pal)), (10 + i * (W + 10), 26))
        d.text((12 + i * (W + 10), 8), lab, fill=(225, 225, 230))
    # peaks are 8 on the spot side and ~3 on the stripe side: a log scale shows both
    sweep = Image.fromarray(shade(np.log(a), hot)).resize((3 * W + 20, (3 * W + 20) * nys // nxs), Image.BICUBIC)
    img.paste(sweep, (10, W + 56))
    d.text((12, W + 38), "kappa rising from 0 (left) to 0.06 (right): spots join into stripes", fill=(225, 225, 230))
    img = img.crop((0, 0, img.size[0], W + 66 + sweep.size[1]))
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {img.size[0]}x{img.size[1]}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
