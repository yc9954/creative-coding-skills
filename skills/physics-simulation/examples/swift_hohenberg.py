"""Stripes, hexagons and labyrinths from the Swift-Hohenberg equation, own numpy code.

    psi_t = eps psi - (lap + 1)^2 psi + g2 psi^2 - psi^3

The model equation for convection rolls (Rayleigh-Benard) and many other pattern-forming
systems: every Fourier mode grows at sigma(k) = eps - (1 - k^2)^2, so above eps = 0 a ring of
wavenumbers around k = 1 is unstable. With g2 = 0 the field is symmetric (psi -> -psi) and settles
into stripes (labyrinths from noise); g2 > 0 breaks that symmetry and favours hexagons of spots.

Amplitude equations (psi = sum_j A_j e^{i k_j.x} + c.c.), as quoted in Gomila et al.
(arXiv:cond-mat/0306535): hexagons exist for eps >= -g2^2/15 with
A = (g2 + sqrt(g2^2 + 15 eps)) / 15 and are stable up to eps = 16 g2^2/3; stripes
(A = sqrt(eps/3)) are stable from eps = 4 g2^2/3. In between both are stable.

Time stepping: pseudospectral on a periodic box, the linear part exactly (integrating factor
e^{L dt}) and the nonlinear part with first-order exponential time differencing (ETD1):

    psi_k(t + dt) = e^{L dt} psi_k + (e^{L dt} - 1) / L * N_k,   L = eps - (1 - k^2)^2

    python3 swift_hohenberg.py --out swift_hohenberg.png    (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np
from PIL import Image, ImageDraw


class SH:
    def __init__(self, nx, ny, lx, ly, eps, g2, dt=0.5):
        self.nx, self.ny, self.lx, self.ly = nx, ny, lx, ly
        self.eps, self.g2, self.dt = eps, g2, dt
        kx = 2 * np.pi * np.fft.rfftfreq(nx, d=lx / nx)
        ky = 2 * np.pi * np.fft.fftfreq(ny, d=ly / ny)
        self.kx, self.ky = kx[None, :], ky[:, None]
        self.k2 = self.kx ** 2 + self.ky ** 2
        eps_arr = eps if np.isscalar(eps) else None
        if eps_arr is None:
            raise ValueError("eps must be a scalar; use g2 arrays for space-varying patterns")
        self.L = eps - (1 - self.k2) ** 2
        self.E = np.exp(self.L * dt)
        with np.errstate(divide="ignore", invalid="ignore"):
            self.Q = np.where(np.abs(self.L) > 1e-12, (self.E - 1) / self.L, dt)

    def nonlin(self, p):
        return self.g2 * p * p - p ** 3

    def step(self, p, steps=1):
        # Transform p afresh every step. Carrying the half-spectrum ph from step to step lets its
        # kx = 0 column lose Hermitian symmetry; irfft2 hides that part, nothing damps it, and in
        # growing modes (E > 1) it grows until it overflows (see check 7).
        for _ in range(steps):
            ph = self.E * np.fft.rfft2(p) + self.Q * np.fft.rfft2(self.nonlin(p))
            p = np.fft.irfft2(ph, s=p.shape)
        return p

    def step_carried(self, p, steps=1):
        ph = np.fft.rfft2(p)
        for _ in range(steps):
            ph = self.E * ph + self.Q * np.fft.rfft2(self.nonlin(p))
            p = np.fft.irfft2(ph, s=p.shape)
        return p

    def energy(self, p):
        """Lyapunov functional per unit area: <-eps p^2/2 + ((lap+1)p)^2/2 - g2 p^3/3 + p^4/4>."""
        lp = np.fft.irfft2((1 - self.k2) * np.fft.rfft2(p), s=p.shape)
        g2 = self.g2
        return float(np.mean(-self.eps * p * p / 2 + lp * lp / 2 - g2 * p ** 3 / 3 + p ** 4 / 4))


def hex_box(m=4, rows=7, n=96):
    """Periodic box that fits a hexagonal lattice with |k| = 1: Lx = m 4 pi, Ly = rows 4 pi / sqrt 3."""
    lx = m * 4 * np.pi
    ly = rows * 4 * np.pi / math.sqrt(3)
    ny = int(round(n * ly / lx / 2)) * 2
    return n, ny, lx, ly


def grid(nx, ny, lx, ly):
    x = np.arange(nx) * lx / nx
    y = np.arange(ny) * ly / ny
    return np.meshgrid(x, y)


def hex_seed(X, Y, A):
    k = [(1.0, 0.0), (-0.5, math.sqrt(3) / 2), (-0.5, -math.sqrt(3) / 2)]
    return 2 * A * sum(np.cos(a * X + b * Y) for a, b in k)


def peaks(p, sim, count=6):
    """Largest Fourier amplitudes (as A in psi = sum A e^{ikx} + c.c.) and their |k|, angle."""
    ph = np.fft.rfft2(p) / p.size
    a = np.abs(ph).copy()
    a[0, 0] = 0
    idx = np.argsort(a.ravel())[::-1][:count]
    out = []
    for i in idx:
        r, c = np.unravel_index(i, a.shape)
        kx, ky = sim.kx[0, c], sim.ky[r, 0]
        out.append((a[r, c], math.hypot(kx, ky), math.degrees(math.atan2(ky, kx)) % 180))
    return out


def skew(p):
    q = p - p.mean()
    return float((q ** 3).mean() / (q ** 2).mean() ** 1.5)


def shade(p, lo=None, hi=None):
    lo = p.min() if lo is None else lo
    hi = p.max() if hi is None else hi
    t = np.clip((p - lo) / (hi - lo + 1e-12), 0, 1)[..., None]
    c0 = np.array([12, 30, 46], float)
    c1 = np.array([60, 150, 160], float)
    c2 = np.array([250, 240, 205], float)
    col = np.where(t < 0.55, c0 + (c1 - c0) * (t / 0.55), c1 + (c2 - c1) * ((t - 0.55) / 0.45))
    return col.astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="swift_hohenberg.png")
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    # 1. linear growth: one small mode grows at eps - (1 - k^2)^2 exactly (integrating factor)
    nx = ny = 128
    lx = ly = 32 * np.pi
    sim = SH(nx, ny, lx, ly, eps=0.1, g2=0.0, dt=0.5)
    X, Y = grid(nx, ny, lx, ly)
    worst, rows = 0.0, []
    for m in (8, 14, 16, 18, 24):
        k = 2 * np.pi * m / lx
        p = 1e-8 * np.cos(k * X)
        a0 = np.abs(np.fft.rfft2(p)[0, m])
        p = sim.step(p, 40)
        a1 = np.abs(np.fft.rfft2(p)[0, m])
        meas = math.log(a1 / a0) / 20.0
        pred = 0.1 - (1 - k * k) ** 2
        rows.append((k, meas, pred))
        worst = max(worst, abs(meas - pred))
    check(1, "linear growth eps - (1 - k^2)^2", worst < 1e-6,
          ", ".join(f"k={k:.3f}: {a:+.5f} vs {b:+.5f}" for k, a, b in rows))

    # 2.-3. labyrinth from noise (g2 = 0): energy never rises, wavenumber near 1, symmetric field
    rng = np.random.default_rng(5)
    sim = SH(nx, ny, lx, ly, eps=0.3, g2=0.0, dt=0.5)
    p = 0.01 * rng.standard_normal((ny, nx))
    es = [sim.energy(p)]
    for _ in range(600):
        p = sim.step(p, 1)
        es.append(sim.energy(p))
    es = np.array(es)
    rises = int(np.sum(np.diff(es) > 1e-12))
    lab = p.copy()
    ph = np.abs(np.fft.rfft2(p)) ** 2
    ph[0, 0] = 0
    kmean = float((np.sqrt(sim.k2) * ph).sum() / ph.sum())
    check(2, "Lyapunov functional never rises (eps 0.3, g2 0, dt 0.5)", rises == 0,
          f"F: {es[0]:.2e} -> {es[50]:.4f} -> {es[-1]:.5f}, rises {rises} in 600 steps")
    check(3, "labyrinth: power-weighted |k| near 1, field symmetric (skew ~ 0)",
          abs(kmean - 1) < 0.05 and abs(skew(lab)) < 0.1,
          f"<|k|> = {kmean:.3f}, skewness {skew(lab):+.3f}, max |psi| {np.abs(lab).max():.3f} (stripe 2 sqrt(eps/3) = {2*math.sqrt(0.1):.3f})")

    # 4. straight stripes: amplitude vs 2 sqrt(eps/3) from the amplitude equation
    errs = []
    for eps in (0.02, 0.05, 0.1):
        s1 = SH(64, 8, 16 * np.pi, 8 * np.pi, eps=eps, g2=0.0, dt=0.5)
        Xs, Ys = grid(64, 8, 16 * np.pi, 8 * np.pi)
        ps = 0.05 * np.cos(Xs)
        ps = s1.step(ps, int(60 / eps))
        amp = (ps.max() - ps.min()) / 2
        errs.append((eps, amp, 2 * math.sqrt(eps / 3)))
    rel = [abs(a - b) / b for _, a, b in errs]
    check(4, "stripe amplitude 2 sqrt(eps/3), error shrinking with eps",
          rel[0] < 0.01 and rel[0] < rel[1] < rel[2] < 0.05,
          ", ".join(f"eps {e}: {a:.4f} vs {b:.4f}" for e, a, b in errs))

    # 5. hexagon amplitude: A = (g2 + sqrt(g2^2 + 15 eps))/15
    g2 = 0.3
    hx, hy, hlx, hly = hex_box()
    Xh, Yh = grid(hx, hy, hlx, hly)
    res = []
    for eps in (0.02, 0.05):
        sh = SH(hx, hy, hlx, hly, eps=eps, g2=g2, dt=0.5)
        A = (g2 + math.sqrt(g2 * g2 + 15 * eps)) / 15
        ph_ = sh.step(hex_seed(Xh, Yh, A * 0.7), int(80 / eps))
        pk = peaks(ph_, sh, 3)
        meas = np.mean([a for a, _, _ in pk])
        res.append((eps, meas, A, pk))
    hex_ok = all(abs(m - A) / A < 0.08 for _, m, A, _ in res)
    angs = sorted({round(t) for _, _, t in res[1][3]})
    check(5, "hexagon amplitude (g2 + sqrt(g2^2 + 15 eps))/15", hex_ok and len(angs) == 3,
          ", ".join(f"eps {e}: {m:.4f} vs {A:.4f}" for e, m, A, _ in res) + f"; mode angles {angs}")

    # 6. from noise with g2 > 0 below the stripe threshold: hexagons of up-spots (positive skew)
    sim = SH(nx, ny, lx, ly, eps=0.05, g2=0.3, dt=0.5)
    p = 0.01 * np.random.default_rng(11).standard_normal((ny, nx))
    p = sim.step(p, 2400)
    hexes = p.copy()
    check(6, "noise + g2 0.3, eps 0.05 -> spots (hexagons), skew > 0", skew(hexes) > 0.5,
          f"skewness {skew(hexes):+.3f}; labyrinth was {skew(lab):+.3f}")

    # 7.-8. leading-order thresholds 4 g2^2/3 = 0.12 and 16 g2^2/3 = 0.48 (g2 = 0.3): bistable in between
    def run(eps, seed_kind, steps=3000):
        sb = SH(hx, hy, hlx, hly, eps=eps, g2=g2, dt=0.5)
        r = np.random.default_rng(3)
        if seed_kind == "hex":
            A = (g2 + math.sqrt(g2 * g2 + 15 * eps)) / 15
            p0 = hex_seed(Xh, Yh, A)
        else:
            p0 = 2 * math.sqrt(eps / 3) * np.cos(Xh)
        p0 = p0 + 0.02 * r.standard_normal(p0.shape)
        pe = sb.step(p0, steps)
        pk = peaks(pe, sb, 6)
        big = [a for a, _, _ in pk]
        hexness = big[2] / big[0]  # three strong modes -> ~1; one stripe mode -> ~0
        return hexness, pe

    h_bi_hex, keep_hex = run(0.25, "hex")
    h_bi_str, keep_str = run(0.25, "stripe")
    sc = SH(hx, hy, hlx, hly, eps=0.25, g2=g2, dt=0.5)
    pc = hex_seed(Xh, Yh, (g2 + math.sqrt(g2 * g2 + 3.75)) / 15)
    pc = pc + 0.02 * np.random.default_rng(3).standard_normal(pc.shape)
    with np.errstate(all="ignore"):
        pc = sc.step_carried(pc, 3000)
    carried_bad = not np.all(np.isfinite(pc)) or np.abs(pc).max() > 10
    check(7, "eps 0.25 (between 0.12 and 0.48): hexagons and stripes both persist",
          h_bi_hex > 0.8 and h_bi_str < 0.2 and carried_bad,
          f"3rd/1st mode after t = 1500: hex start {h_bi_hex:.2f}, stripe start {h_bi_str:.2f}; "
          f"same hex run carrying the half-spectrum between steps: max |psi| {np.nan_to_num(np.abs(pc).max(), nan=np.inf):.3g}")
    h_low, to_hex = run(0.05, "stripe", 4000)
    # where do stripes start to resist hexagons? growth rate of the two side modes on a settled
    # stripe, zero crossing found by interpolation, against the leading-order 4 g2^2/3
    cx, cy, clx, cly = hex_box(m=1, rows=1, n=32)
    Xc, Yc = grid(cx, cy, clx, cly)
    ix, iy = int(round(0.5 * clx / (2 * np.pi))), int(round(math.sqrt(3) / 2 * cly / (2 * np.pi)))

    def side_rate(eps, gg):
        sc = SH(cx, cy, clx, cly, eps=eps, g2=gg, dt=0.5)
        q = sc.step(2 * math.sqrt(eps / 3) * np.cos(Xc), int(40 / eps))
        q = q + 1e-6 * (hex_seed(Xc, Yc, 1) - 2 * np.cos(Xc))
        a0 = abs(np.fft.rfft2(q)[iy, ix])
        q = sc.step(q, 80)
        return math.log(abs(np.fft.rfft2(q)[iy, ix]) / a0) / 40

    ratios = []
    for gg in (0.3, 0.15, 0.075):
        pred = 4 * gg * gg / 3
        es = pred * np.array([0.3, 0.5, 0.7, 0.85, 1.0, 1.2])
        rs = [side_rate(e, gg) for e in es]
        z = float("nan")
        for i in range(len(es) - 1):
            if rs[i] > 0 >= rs[i + 1]:
                z = es[i] + (es[i + 1] - es[i]) * rs[i] / (rs[i] - rs[i + 1])
        ratios.append((gg, z, pred))
    rr = [z / pr for _, z, pr in ratios]
    check(8, "stripes -> hexagons below the stripe threshold, which tends to 4 g2^2/3 as g2 -> 0",
          h_low > 0.8 and rr[0] < rr[1] < rr[2] and abs(rr[2] - 1) < 0.06,
          f"stripe start at eps 0.05 (g2 0.3) -> 3rd/1st mode {h_low:.2f}; measured / predicted threshold: "
          + ", ".join(f"g2 {g}: {z:.4f}/{pr:.4f} = {z/pr:.2f}" for g, z, pr in ratios))

    # 9. subcritical: at eps = -0.004 (> -g2^2/15 = -0.006) the uniform state is linearly stable,
    #    yet a hexagon patch stays; at eps = -0.01 it dies
    outs = {}
    for eps in (-0.004, -0.01):
        sb = SH(hx, hy, hlx, hly, eps=eps, g2=g2, dt=0.5)
        A = (g2 + math.sqrt(max(g2 * g2 + 15 * eps, 0))) / 15
        p0 = hex_seed(Xh, Yh, A)
        noise = 0.001 * np.random.default_rng(9).standard_normal(p0.shape)
        pa = sb.step(p0, 4000)
        pn = sb.step(noise, 4000)
        outs[eps] = (np.abs(pa).max(), np.abs(pn).max(), pa)
    check(9, "hysteresis below onset: hexagons survive at eps -0.004, decay at -0.01",
          outs[-0.004][0] > 0.2 and outs[-0.004][1] < 1e-4 and outs[-0.01][0] < 1e-3,
          f"eps -0.004: hex max {outs[-0.004][0]:.3f}, noise max {outs[-0.004][1]:.1e}; "
          f"eps -0.01: hex max {outs[-0.01][0]:.1e}")

    # 10. render: labyrinth, spots, bistable pair, and a g2 sweep across x
    nxw, nyw = 512, 128
    lxw, lyw = 128 * np.pi, 32 * np.pi
    sw = SH(nxw, nyw, lxw, lyw, eps=0.1, g2=0.0, dt=0.5)
    xw = np.arange(nxw) * lxw / nxw
    g2x = 0.5 * (0.5 - 0.5 * np.cos(2 * np.pi * xw / lxw))[None, :]  # 0 at the edges, 0.5 centre
    sw.nonlin = lambda q: g2x * q * q - q ** 3
    pw = 0.01 * np.random.default_rng(2).standard_normal((nyw, nxw))
    pw = sw.step(pw, 2000)
    tiles = [shade(lab), shade(hexes), shade(np.tile(keep_str, (2, 2))[:hy * 2, :hx * 2]),
             shade(np.tile(keep_hex, (2, 2))[:hy * 2, :hx * 2])]
    W = 256
    SW = 4 * W + 30
    img = Image.new("RGB", (4 * W + 50, W + SW // 4 + 90), (10, 12, 18))
    d = ImageDraw.Draw(img)
    labels = ["g2 0, eps 0.3: labyrinth", "g2 0.3, eps 0.05: spots",
              "eps 0.25 stripes (bistable)", "eps 0.25 hexagons (bistable)"]
    for i, t in enumerate(tiles):
        im = Image.fromarray(t).resize((W, W), Image.BICUBIC)
        img.paste(im, (10 + i * (W + 10), 28))
        d.text((12 + i * (W + 10), 10), labels[i], fill=(220, 220, 230))
    sweep = Image.fromarray(shade(pw)).resize((SW, SW // 4), Image.BICUBIC)
    img.paste(sweep, (10, W + 62))
    d.text((12, W + 44), "eps 0.1, g2 rising from 0 (edges) to 0.5 (centre): stripes meet hexagons",
           fill=(220, 220, 230))
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {img.size[0]}x{img.size[1]}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
