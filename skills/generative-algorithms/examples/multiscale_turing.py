"""Multi-scale Turing patterns (Jonathan McCabe, Bridges 2010). One field, values in [-1, 1].
For each scale, the "activator" is the average over a small disc and the "inhibitor" the average
over a larger disc of the same field. Per pixel, the scale whose activator and inhibitor differ
least (the least variation) wins, and the field steps up by that scale's amount if its activator
is above its inhibitor, down otherwise. After each step the field is rescaled back to [-1, 1].
Periodic boundaries; disc averages by FFT. Optional cyclic symmetry: activator and inhibitor are
averaged with their copies rotated by k/n of a turn around the centre.

Parameters here are our own choice (the paper gives the method, not the numbers): inhibitor radius
= 2 x activator radius, step amounts 0.01-0.05, the variation measure |activator - inhibitor|.

    python3 multiscale_turing.py --selftest
    python3 multiscale_turing.py --out multiscale_turing.png
"""
import argparse, io, math, sys
import numpy as np
from PIL import Image, ImageDraw


def disc_kernel_fft(n, r):
    """FFT of a normalised disc of radius r on an n x n torus."""
    d = np.minimum(np.arange(n), n - np.arange(n))
    Y, X = np.meshgrid(d, d, indexing="ij")
    k = (X * X + Y * Y <= r * r).astype(float)
    return np.fft.rfft2(k / k.sum())


def rotate_avg(a, n):
    """Average a field with its rotations by k/n turns about the centre (nearest sampling).
    n = 4 uses exact 90-degree array rotations."""
    if n <= 1:
        return a
    if n == 4:
        return (a + np.rot90(a, 1) + np.rot90(a, 2) + np.rot90(a, 3)) / 4
    N = a.shape[0]
    c = (N - 1) / 2
    ys, xs = np.mgrid[0:N, 0:N] - c
    out = a.copy()
    for k in range(1, n):
        t = 2 * math.pi * k / n
        sx = np.rint(c + xs * math.cos(t) - ys * math.sin(t)).astype(int) % N
        sy = np.rint(c + xs * math.sin(t) + ys * math.cos(t)).astype(int) % N
        out += a[sy, sx]
    return out / n


class Turing:
    def __init__(self, n, scales, seed=1, symmetry=1):
        """scales: list of (activator radius, inhibitor radius, amount)."""
        self.n = n
        self.scales = scales
        self.sym = symmetry
        self.K = [(disc_kernel_fft(n, ra), disc_kernel_fft(n, ri), amt) for ra, ri, amt in scales]
        self.f = np.random.default_rng(seed).uniform(-1, 1, (n, n))
        self.win = np.zeros((n, n), int)

    def step(self):
        F = np.fft.rfft2(self.f)
        best_var = np.full(self.f.shape, np.inf)
        delta = np.zeros_like(self.f)
        win = np.zeros(self.f.shape, int)
        for i, (Ka, Ki, amt) in enumerate(self.K):
            act = np.fft.irfft2(F * Ka, s=self.f.shape)
            inh = np.fft.irfft2(F * Ki, s=self.f.shape)
            act, inh = rotate_avg(act, self.sym), rotate_avg(inh, self.sym)
            var = np.abs(act - inh)
            better = var < best_var
            best_var = np.where(better, var, best_var)
            delta = np.where(better, np.where(act > inh, amt, -amt), delta)
            win = np.where(better, i, win)
        f = self.f + delta
        lo, hi = f.min(), f.max()
        self.f = (f - lo) / (hi - lo) * 2 - 1  # back to [-1, 1]
        self.win = win
        return self.f

    def run(self, steps):
        for _ in range(steps):
            self.step()
        return self.f


def peak_wavelength(f):
    """Dominant wavelength in pixels from the radially averaged power spectrum."""
    n = f.shape[0]
    P = np.abs(np.fft.fft2(f - f.mean())) ** 2
    k = np.fft.fftfreq(n) * n
    KX, KY = np.meshgrid(k, k)
    kr = np.rint(np.hypot(KX, KY)).astype(int)
    radial = np.bincount(kr.ravel(), P.ravel()) / np.maximum(np.bincount(kr.ravel()), 1)
    radial[0] = 0
    kk = int(np.argmax(radial[: n // 2]))
    return n / kk, radial


def selftest():
    ok = True

    def check(i, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), i, msg)
        ok &= bool(cond)

    n = 128
    rng = np.random.default_rng(0)
    # 1 FFT disc average equals the direct average on the torus
    f = rng.uniform(-1, 1, (n, n))
    avg = np.fft.irfft2(np.fft.rfft2(f) * disc_kernel_fft(n, 5), s=f.shape)
    worst = 0.0
    for (y, x) in [(0, 0), (3, 127), (64, 64), (127, 1)]:
        vals = [f[(y + dy) % n, (x + dx) % n] for dy in range(-5, 6) for dx in range(-5, 6) if dx * dx + dy * dy <= 25]
        worst = max(worst, abs(np.mean(vals) - avg[y, x]))
    check(1, worst < 1e-12, f"FFT disc average = direct average on the torus (worst diff {worst:.1e})")

    # 2 a single scale makes a pattern whose wavelength follows the radius
    w = {}
    for ra in (3, 6):
        t = Turing(n, [(ra, 2 * ra, 0.04)], seed=2)
        w[ra], _ = peak_wavelength(t.run(150))
    ratio = w[6] / w[3]
    check(2, 1.6 < ratio < 2.5, f"one scale: wavelength {w[3]:.1f} px at activator radius 3, {w[6]:.1f} px at 6 (ratio {ratio:.2f})")

    # 3 the field stays in [-1, 1] and uses the whole range
    t = Turing(n, [(3, 6, 0.04)], seed=3)
    f = t.run(60)
    check(3, f.min() == -1.0 and f.max() == 1.0, f"after 60 steps the field spans exactly [{f.min():.1f}, {f.max():.1f}]")

    # 4 patterns appear quickly (the paper: visible at step 20) and settle
    t = Turing(n, [(3, 6, 0.04)], seed=4)
    corr = []
    snaps = {}
    for s in range(1, 201):
        t.step()
        if s in (20, 40, 160, 200):
            snaps[s] = t.f.copy()
    _, rad20 = peak_wavelength(snaps[20])
    _, rad0 = peak_wavelength(np.random.default_rng(4).uniform(-1, 1, (n, n)))
    peak_gain = rad20.max() / rad0[1:n // 2].max()
    c_early = np.corrcoef(snaps[20].ravel(), snaps[40].ravel())[0, 1]
    c_late = np.corrcoef(snaps[160].ravel(), snaps[200].ravel())[0, 1]
    check(4, peak_gain > 10 and c_late > c_early,
          f"spectral peak at step 20 is {peak_gain:.0f}x the noise's; correlation 20->40 {c_early:.3f}, 160->200 {c_late:.3f}")

    # 5 several scales: each wins somewhere, and the spectrum shows more than one band
    scales = [(24, 48, 0.05), (8, 16, 0.03), (2, 4, 0.015)]
    t = Turing(n, scales, seed=5)
    f = t.run(120)
    share = np.bincount(t.win.ravel(), minlength=3) / t.win.size
    def fine_share(field):  # power at wavelengths under 8 px, as a share of all power
        _, rad = peak_wavelength(field)
        k = np.arange(len(rad))
        return rad[k > n / 8].sum() / rad[1:].sum()
    coarse_only = Turing(n, scales[:1], seed=5).run(120)
    fs_multi, fs_coarse = fine_share(f), fine_share(coarse_only)
    check(5, (share > 0.02).all() and fs_multi > 3 * fs_coarse,
          "3 scales: share of pixels won " + ", ".join(f"{s*100:.0f}%" for s in share)
          + f"; power below 8 px wavelength {fs_multi*100:.1f}% vs {fs_coarse*100:.1f}% for the coarse scale alone")

    # 6 4-fold cyclic symmetry gives a 4-fold symmetric picture; without it, none
    ts = Turing(n, [(6, 12, 0.04), (2, 4, 0.02)], seed=6, symmetry=4)
    fs = ts.run(80)
    tn = Turing(n, [(6, 12, 0.04), (2, 4, 0.02)], seed=6, symmetry=1)
    fn = tn.run(80)
    cs = np.corrcoef(fs.ravel(), np.rot90(fs).ravel())[0, 1]
    cn = np.corrcoef(fn.ravel(), np.rot90(fn).ravel())[0, 1]
    check(6, cs > 0.99 and abs(cn) < 0.2, f"correlation with its own 90-degree turn: symmetry 4 {cs:.4f}, none {cn:.4f}")

    # 7 n-fold symmetry by resampling (n = 5): rotation by 72 degrees about the centre correlates
    t5 = Turing(n, [(6, 12, 0.04)], seed=7, symmetry=5)
    f5 = t5.run(80)
    c = (n - 1) / 2
    ys, xs = np.mgrid[0:n, 0:n] - c
    t72 = 2 * math.pi / 5
    sx = np.rint(c + xs * math.cos(t72) - ys * math.sin(t72)).astype(int)
    sy = np.rint(c + xs * math.sin(t72) + ys * math.cos(t72)).astype(int)
    inside = (np.hypot(xs, ys) < n * 0.4)
    c5 = np.corrcoef(f5[inside], f5[sy[inside], sx[inside]])[0, 1]
    check(7, c5 > 0.8, f"5-fold symmetry: correlation with its 72-degree turn inside the central disc {c5:.3f}")

    # 8 periodic boundaries: the jump across the wrap ranks like any interior jump (no seam).
    #   One seed can rank high by chance, so average the rank over 6 seeds and both axes.
    ranks = []
    for seed in range(8, 14):
        f = Turing(n, [(4, 8, 0.04)], seed=seed).run(100)
        cols = np.abs(np.diff(f, axis=1)).mean(0)
        rows = np.abs(np.diff(f, axis=0)).mean(1)
        ranks += [float((cols < np.abs(f[:, 0] - f[:, -1]).mean()).mean()),
                  float((rows < np.abs(f[0] - f[-1]).mean()).mean())]
    check(8, 0.2 < np.mean(ranks) < 0.8, f"tileable: the wrap jump's rank among interior jumps averages "
          f"{np.mean(ranks)*100:.0f}% over 12 cases (0.5 expected without a seam; range {min(ranks)*100:.0f}-{max(ranks)*100:.0f}%)")

    # 9 deterministic
    a1 = Turing(64, scales, seed=9).run(20)
    a2 = Turing(64, scales, seed=9).run(20)
    check(9, np.array_equal(a1, a2), "same seed, same field")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default="multiscale_turing.png")
    a = ap.parse_args()
    ok = selftest()
    if a.selftest:
        sys.exit(0 if ok else 1)
    n = 320
    scales = [(64, 128, 0.05), (24, 48, 0.04), (9, 18, 0.03), (4, 8, 0.02), (1.5, 3, 0.01)]
    cols = np.array([[0.95, 0.85, 0.55], [0.85, 0.45, 0.35], [0.35, 0.55, 0.75], [0.25, 0.7, 0.6], [0.95, 0.95, 0.9]])
    panels = []
    for sym in (1, 5):
        t = Turing(n, scales, seed=11, symmetry=sym)
        tint = np.full((n, n, 3), 0.5)
        for s in range(200):
            t.step()
            tint += (cols[t.win] - tint) * 0.15  # colour drifts toward the winning scale's colour
        v = (t.f + 1) / 2
        rgb = tint * (0.25 + 0.75 * v[..., None])
        panels.append((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    pic = Image.new("RGB", (2 * n + 30, n + 20), (14, 14, 18))
    for k, p in enumerate(panels):
        pic.paste(Image.fromarray(p), (10 + k * (n + 10), 10))
    pic.save(a.out)
    std = float(np.asarray(pic).std())
    print(("PASS" if std > 10 else "FAIL"), 10, f"render: 5 scales, no symmetry and 5-fold, 200 steps, image std {std:.1f}")
    ok &= std > 10
    print(f"multiscale_turing: {n}x{n}, 5 scales -> {a.out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
