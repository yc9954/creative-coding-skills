"""Fractal terrain by subdivision: midpoint displacement, diamond-square and square-square, own numpy code.

Midpoint displacement (Fournier, Fussell and Carpenter 1982): a midpoint is the average of its two ends plus a
Gaussian offset whose standard deviation shrinks by 2^-H each level (0 < H < 1; H = 0.5 is Brownian motion).
If the first offset is sqrt(1 - 2^(2H - 2)) times the end-to-end spread, the mean squared difference of every
endpoint/midpoint pair is exactly c * lag^(2H), the fBm law; pairs that straddle a coarser boundary are not,
which is why the paper calls the result "neither stationary, isotropic, nor self-similar".

Diamond-square (the usual 2D version): on a grid of spacing s, each square's centre = mean of its 4 corners +
noise (square step), then each edge point = mean of its 4 diamond neighbours + noise (diamond step); halve s,
multiply the noise by 2^-H. Values, once set, never change, so the surface passes through every control point.
Square-square (Miller 1986): each level makes a grid of half the spacing where every new point weighs the old
points around it 9:3:3:1 (tensor Chaikin), then adds noise. Old points are not kept, but with no noise it
converges to a smooth biquadratic B-spline, so it has none of diamond-square's creases.

    python3 diamond_square.py --out diamond_square.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


# ---------------------------------------------------------------- 1D midpoint displacement
def midpoint_1d(levels, H, rng, corrected=True, n=1):
    """n independent paths of 2^levels + 1 points, x(0) = 0, x(1) ~ N(0, 1)."""
    N = 2 ** levels
    x = np.zeros((n, N + 1))
    x[:, N] = rng.standard_normal(n)
    std = 2.0 ** -H * (math.sqrt(1 - 2.0 ** (2 * H - 2)) if corrected else 1.0)
    s = N
    while s > 1:
        h = s // 2
        x[:, h::s] = 0.5 * (x[:, 0:-1:s] + x[:, s::s]) + std * rng.standard_normal((n, N // s))
        std *= 2.0 ** -H
        s = h
    return x


# ---------------------------------------------------------------- 2D on a torus (size 2^n, seamless)
def diamond_square(n, H, rng, sigma=1.0, start=None, noise_from=0):
    """Torus heightmap of size 2^n. `start` = optional coarse control grid (m x m, m a power of 2) placed on
    the grid of spacing 2^n / m; noise is added only at levels >= noise_from (level 0 = spacing 2^n)."""
    N = 2 ** n
    A = np.zeros((N, N))
    s, level, std = N, 0, sigma
    if start is not None:
        m = start.shape[0]
        s, level = N // m, int(round(math.log2(m)))
        A[0::s, 0::s] = start
        std = sigma * 2.0 ** (-H * level)
    while s > 1:
        h = s // 2
        amp = std if level >= noise_from else 0.0
        C = A[0::s, 0::s]
        m = C.shape[0]
        A[h::s, h::s] = 0.25 * (C + np.roll(C, -1, 0) + np.roll(C, -1, 1) + np.roll(C, (-1, -1), (0, 1))) \
            + amp * rng.standard_normal((m, m))
        M = A[h::s, h::s]
        # edge points on vertical edges (row h + k s, col l s) and horizontal edges (row k s, col h + l s)
        A[h::s, 0::s] = 0.25 * (C + np.roll(C, -1, 0) + M + np.roll(M, 1, 1)) + amp * rng.standard_normal((m, m))
        A[0::s, h::s] = 0.25 * (C + np.roll(C, -1, 1) + M + np.roll(M, 1, 0)) + amp * rng.standard_normal((m, m))
        std *= 2.0 ** -H
        s, level = h, level + 1
    return A


def chaikin2(a):
    """Tensor-product Chaikin on a torus: m x m -> 2m x 2m with weights 9:3:3:1 (Miller's square-square)."""
    def up(a, ax):
        prev, nxt = np.roll(a, 1, ax), np.roll(a, -1, ax)
        e, o = 0.75 * a + 0.25 * prev, 0.75 * a + 0.25 * nxt
        out = np.stack([e, o], axis=ax + 1)
        shp = list(a.shape); shp[ax] *= 2
        return out.reshape(shp)
    return up(up(a, 0), 1)


def square_square(n, H, rng, sigma=1.0, start=None, noise_from=0):
    if start is None:
        A, level, std = np.zeros((1, 1)), 0, sigma
    else:
        A = np.array(start, float); level = int(round(math.log2(A.shape[0]))); std = sigma * 2.0 ** (-H * level)
    while A.shape[0] < 2 ** n:
        A = chaikin2(A)
        amp = std if level >= noise_from else 0.0
        A = A + amp * rng.standard_normal(A.shape)
        std *= 2.0 ** -H
        level += 1
    return A


def spectral_fbm(n, H, rng):
    """Reference: white noise shaped to power ~ k^-(2H + 2) in the Fourier domain (exactly stationary)."""
    N = 2 ** n
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N), indexing="ij"))
    k[0, 0] = np.inf
    F = np.fft.fft2(rng.standard_normal((N, N))) * k ** -(H + 1)
    return np.real(np.fft.ifft2(F))


# ---------------------------------------------------------------- measurements
def structure_fn(A, lags):
    """Mean squared height difference at each lag, along both axes, torus."""
    return np.array([0.5 * (np.mean((np.roll(A, -L, 0) - A) ** 2) + np.mean((np.roll(A, -L, 1) - A) ** 2))
                     for L in lags])


def radial_spectrum(A):
    N = A.shape[0]
    P = np.abs(np.fft.fft2(A - A.mean())) ** 2
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij"))
    kb = np.rint(k).astype(int)
    cnt = np.bincount(kb.ravel()); tot = np.bincount(kb.ravel(), P.ravel())
    ks = np.arange(len(cnt)); ok = (cnt > 0) & (ks > 0)
    return ks[ok], tot[ok] / cnt[ok]


def slope(x, y):
    return np.polyfit(np.log(x), np.log(y), 1)[0]


def crease_ratio(A, period):
    """Mean |second difference| across columns lying on the coarse grid (every `period`) / elsewhere."""
    d2 = np.abs(np.roll(A, -1, 1) - 2 * A + np.roll(A, 1, 1)).mean(0)
    on = np.zeros(A.shape[1], bool); on[::period] = True
    return d2[on].mean() / d2[~on].mean()


# ---------------------------------------------------------------- render helpers
def hillshade(A, az=315, alt=40, z=1.0):
    gy, gx = np.gradient(A / (A.std() + 1e-12) * z)   # z = vertical exaggeration per unit std
    a, b = math.radians(az), math.radians(alt)
    sl = np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy)
    return np.clip(np.sin(b) * np.cos(sl) + np.cos(b) * np.sin(sl) * np.cos(a - asp), 0, 1)


def terrain_rgb(A, z):
    t = (A - A.min()) / (np.ptp(A) + 1e-12)
    stops = np.array([[0.0, 30, 60, 110], [0.42, 60, 120, 170], [0.45, 210, 200, 150], [0.55, 90, 140, 70],
                      [0.75, 120, 100, 70], [0.9, 150, 140, 130], [1.0, 245, 245, 245]])
    c = np.stack([np.interp(t, stops[:, 0], stops[:, i]) for i in (1, 2, 3)], -1) / 255
    sh = hillshade(A, z=z)[..., None]
    return np.clip(c * (0.35 + 0.75 * sh), 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="diamond_square.png")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    rng = np.random.default_rng(a.seed)

    # 1. 1D fBm law on aligned pairs (corrected first offset)
    rows = []
    ok = True
    for H in (0.3, 0.5, 0.8):
        x = midpoint_1d(10, H, rng, True, n=400)
        N = 1024
        errs = []
        for k in range(0, 9):
            L = 2 ** k
            # aligned pairs at lag L: (j L, (j + 1) L) for all j -> endpoint/midpoint pairs of some level
            d = x[:, L::L] - x[:, :-L:L]
            D = np.mean(d ** 2)
            errs.append(D / (L / N) ** (2 * H) - 1)
        e = max(abs(v) for v in errs)
        ok &= e < 0.05
        rows.append(f"H {H}: max |D/lag^2H - 1| {e:.3f}")
    check(1, "1D midpoint displacement follows lag^(2H) on dyadic pairs", ok, "; ".join(rows))

    # 2. ... but it is not stationary for H != 0.5: lag-2 pairs that straddle a coarser boundary differ
    rows, ok = [], True
    for H in (0.5, 0.8, 0.3):
        x = midpoint_1d(10, H, rng, True, n=600)
        ev = np.mean((x[:, 2::2] - x[:, :-2:2]) ** 2)
        od = np.mean((x[:, 3::2] - x[:, 1:-2:2]) ** 2)
        r = od / ev
        rows.append(f"H {H}: odd/even {r:.3f}")
        ok &= (abs(r - 1) < 0.03) if H == 0.5 else (abs(r - 1) > 0.08)
    check(2, "non-stationary unless H = 0.5 (lag-2 pairs from odd vs even start)", ok, "; ".join(rows))

    # 3. diamond-square interpolates: the control grid survives every level
    start = rng.standard_normal((8, 8))
    A = diamond_square(8, 0.8, rng, start=start)
    B = square_square(8, 0.8, rng, start=start, noise_from=99)
    err_ds = np.abs(A[::32, ::32] - start).max()
    err_ss = np.abs(B[::32, ::32] - start).max()
    check(3, "diamond-square keeps control points, square-square does not", err_ds == 0 and err_ss > 0.05,
          f"diamond-square max change 0 (={err_ds}); square-square smooths them by up to {err_ss:.3f}")

    # 4. creases: noise-free interpolants of the same 8x8 grid
    A0 = diamond_square(8, 0.8, rng, start=start, noise_from=99)
    B0 = square_square(8, 0.8, rng, start=start, noise_from=99)
    cr_ds, cr_ss = crease_ratio(A0, 32), crease_ratio(B0, 32)
    check(4, "Miller's creases: kinks on the coarse grid lines with no noise", cr_ds > 3 and cr_ss < 1.6,
          f"|2nd difference| on / off the 32-cell lines: diamond-square {cr_ds:.2f}, square-square {cr_ss:.2f}")

    # 5. creases survive the noise (the 'vertical streaks'): average over seeds, H 0.8
    cds, css, csp = [], [], []
    for s in range(12):
        r2 = np.random.default_rng(1000 + s)
        cds.append(crease_ratio(diamond_square(8, 0.8, r2), 64))
        css.append(crease_ratio(square_square(8, 0.8, r2), 64))
        csp.append(crease_ratio(spectral_fbm(8, 0.8, r2), 64))
    m_ds, m_ss, m_sp = np.mean(cds), np.mean(css), np.mean(csp)
    check(5, "with noise the coarse lines still stand out in diamond-square", m_ds > 1.15 and abs(m_sp - 1) < 0.1,
          f"ratio on/off 64-cell lines over 12 seeds: diamond-square {m_ds:.3f}, square-square {m_ss:.3f}, "
          f"spectral {m_sp:.3f}")

    # 6. structure function slope vs 2H (small lags) for the three methods
    # (lags 4..64 on a 1024 torus: at lags 1-2 the lattice bends even exact spectral fBm, and near the torus size
    # the wrap flattens it, so this is a rough test; the spectrum in check 7 is the sharper one)
    lags = np.array([4, 8, 16, 32, 64])
    rows, ok = [], True
    for H in (0.3, 0.5, 0.8):
        sl = {}
        for name, f in (("ds", diamond_square), ("ss", square_square), ("sp", spectral_fbm)):
            Ds = np.mean([structure_fn(f(10, H, np.random.default_rng(50 + s)), lags) for s in range(3)], 0)
            sl[name] = slope(lags, Ds)
        rows.append(f"H {H}: 2H {2*H:.1f} ds {sl['ds']:.2f} ss {sl['ss']:.2f} spectral {sl['sp']:.2f}")
        ok &= abs(sl["ds"] - 2 * H) < 0.2 and abs(sl["ss"] - 2 * H) < 0.2
    check(6, "height-difference law ~ lag^(2H) (lags 4..64)", ok, "; ".join(rows))

    # 7. power spectrum ~ k^-(2H + 2)
    rows, ok = [], True
    for H in (0.3, 0.8):
        sl = {}
        for name, f in (("ds", diamond_square), ("sp", spectral_fbm)):
            Ps = []
            for s in range(4):
                k, P = radial_spectrum(f(9, H, np.random.default_rng(80 + s)))
                Ps.append(P)
            P = np.mean(Ps, 0); sel = (k >= 4) & (k <= 64); top = (k >= 128) & (k <= 256)
            sl[name] = slope(k[sel], P[sel]); sl[name + "_top"] = slope(k[top], P[top])
        rows.append(f"H {H}: expect {-(2*H+2):.1f}, ds {sl['ds']:.2f}, spectral {sl['sp']:.2f} "
                    f"(top octave k 128..256: ds {sl['ds_top']:.2f}, spectral {sl['sp_top']:.2f})")
        ok &= abs(sl["ds"] + 2 * H + 2) < 0.3 and abs(sl["sp"] + 2 * H + 2) < 0.1
    check(7, "radial power spectrum slope -(2H + 2) for k 4..64", ok, "; ".join(rows))

    # 8. seamless on the torus: the wrap edge is statistically like any interior line
    seam, inner = [], []
    for s in range(12):
        T = diamond_square(8, 0.5, np.random.default_rng(300 + s))
        seam.append(np.mean((T[:, 0] - T[:, -1]) ** 2)); inner.append(np.mean((T[:, 128] - T[:, 127]) ** 2))
    r = np.mean(seam) / np.mean(inner)
    check(8, "tiles seamlessly (torus)", 0.8 < r < 1.25, f"mean squared step across the wrap / across col 127|128: {r:.3f}")

    # 9. same seed, same terrain; H controls roughness
    same = np.array_equal(diamond_square(7, 0.6, np.random.default_rng(5)), diamond_square(7, 0.6, np.random.default_rng(5)))
    rough = {H: structure_fn(diamond_square(9, H, np.random.default_rng(9)), [1, 64]) for H in (0.3, 0.8)}
    q = {H: rough[H][0] / rough[H][1] for H in rough}
    check(9, "deterministic per seed; lower H = rougher", same and q[0.3] > 5 * q[0.8],
          f"identical rerun {same}; small/large-lag variance ratio H 0.3 {q[0.3]:.4f} vs H 0.8 {q[0.8]:.4f}")

    # 10. render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    def ax_img(rect, img, title):
        ax = fig.add_axes(rect); ax.imshow(img, cmap="gray", vmin=0, vmax=1, interpolation="nearest"); ax.set_axis_off()
        ax.set_title(title, color="#ddd", fontsize=8, loc="left")
    T = diamond_square(9, 0.8, np.random.default_rng(a.seed))
    ax_img([0.01, 0.36, 0.48, 0.6], terrain_rgb(T, 6), "diamond-square, H 0.8, 512 x 512 torus, hillshaded")
    S = square_square(9, 0.8, np.random.default_rng(a.seed))
    ax_img([0.5, 0.66, 0.24, 0.3], hillshade(S, z=6), "square-square (9:3:3:1), H 0.8")
    P = spectral_fbm(9, 0.8, np.random.default_rng(a.seed))
    ax_img([0.75, 0.66, 0.24, 0.3], hillshade(P, z=6), "spectral fBm reference, H 0.8")
    ax_img([0.5, 0.33, 0.24, 0.3], hillshade(A0, z=8), "no noise, 8x8 grid: diamond-square creases")
    ax_img([0.75, 0.33, 0.24, 0.3], hillshade(B0, z=8), "no noise, 8x8 grid: square-square smooth")
    ax = fig.add_axes([0.06, 0.06, 0.4, 0.24], facecolor="#0f0f12")
    for H, col in ((0.3, "#ff9e4a"), (0.8, "#58a6ff")):
        for f, ls in ((diamond_square, "-"), (spectral_fbm, ":")):
            F = f(9, H, np.random.default_rng(1)); k, Pk = radial_spectrum(F / F.std())
            ax.loglog(k, Pk, ls, color=col, lw=1)
        ax.loglog(k[3:70], Pk[8] * (k[3:70] / k[8]) ** -(2 * H + 2) * 3, "--", color="#888", lw=0.8)
    ax.set_title("radial power spectrum (solid diamond-square, dotted spectral, orange H 0.3, blue H 0.8)",
                 color="#ddd", fontsize=7, loc="left")
    ax.tick_params(colors="#aaa", labelsize=6)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax = fig.add_axes([0.55, 0.06, 0.42, 0.22], facecolor="#0f0f12")
    xx = midpoint_1d(10, 0.8, np.random.default_rng(a.seed), True, 1)[0]
    yy = midpoint_1d(10, 0.3, np.random.default_rng(a.seed), True, 1)[0]
    ax.plot(xx / xx.std(), color="#58a6ff", lw=0.8); ax.plot(yy / yy.std() + 5, color="#ff9e4a", lw=0.6)
    ax.set_title("1D midpoint displacement: H 0.8 (blue), H 0.3 (orange)", color="#ddd", fontsize=7, loc="left")
    ax.set_axis_off()
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 20, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
