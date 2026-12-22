"""Ripple tank: the 2D wave equation u_tt = c^2 lap u with leapfrog, own numpy code.

Leapfrog (centred in time and space, Strang, MIT 18.086 notes, section 5.3):

    u^{n+1} = 2 u^n - u^{n-1} + (c dt)^2 lap_h u^n          (five-point Laplacian)

Stable when (c dt/dx)^2 + (c dt/dy)^2 <= 1, i.e. c dt <= dx / sqrt 2 on a square grid. A Fourier mode
(k, l) oscillates at the discrete frequency
    sin^2(w dt / 2) = (c dt/dx)^2 sin^2(k dx/2) + (c dt/dy)^2 sin^2(l dy/2),
so short waves run slow, and slower along the axes than along the diagonals (grid anisotropy). In 1D with
c dt = dx the scheme is exact. A sponge (a damping term that grows toward the edges) stands in for an open
tank; a smaller c inside a region bends waves like a lens.

    python3 ripple_tank.py --out ripple_tank.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np
from PIL import Image, ImageDraw


def lap(u):
    out = -4 * u
    out[1:] += u[:-1]; out[:-1] += u[1:]
    out[:, 1:] += u[:, :-1]; out[:, :-1] += u[:, 1:]
    return out                       # u = 0 outside (Dirichlet walls)


def lap_periodic(u):
    return np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1) - 4 * u


def sponge(shape, width, strength):
    ny, nx = shape
    y, x = np.mgrid[0:ny, 0:nx]
    d = np.minimum.reduce([x, nx - 1 - x, y, ny - 1 - y]).astype(float)
    return strength * np.clip((width - d) / width, 0, 1) ** 2


class Tank:
    def __init__(self, shape, c=1.0, dt=0.5, dx=1.0, damp=None, wall=None):
        self.c2 = (np.broadcast_to(np.asarray(c, float), shape) * dt / dx) ** 2
        self.dt = dt
        self.damp = np.zeros(shape) if damp is None else damp * dt
        self.wall = np.zeros(shape, bool) if wall is None else wall
        self.u = np.zeros(shape)
        self.up = np.zeros(shape)

    def step(self, src=None):
        un = (2 * self.u - (1 - self.damp) * self.up + self.c2 * lap(self.u)) / (1 + self.damp)
        if src is not None:
            src(un)
        un[self.wall] = 0
        self.up, self.u = self.u, un


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ripple_tank.png")
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    # 1. a standing Fourier mode oscillates at the discrete frequency (periodic box)
    n, dt = 64, 0.5
    worst, rows = 0.0, []
    for (p, q) in ((1, 0), (5, 3), (16, 16), (24, 2)):
        k, l = 2 * np.pi * p / n, 2 * np.pi * q / n
        y, x = np.mgrid[0:n, 0:n]
        mode = np.cos(k * x + l * y)
        w = 2 / dt * math.asin(dt * math.sqrt(math.sin(k / 2) ** 2 + math.sin(l / 2) ** 2))
        u_prev, u = mode.copy(), mode * math.cos(w * dt)       # exact discrete solution's first two levels
        for _ in range(399):
            u_prev, u = u, 2 * u - u_prev + dt * dt * lap_periodic(u)
        amp = float((u * mode).sum() / (mode * mode).sum())
        err = abs(amp - math.cos(w * 400 * dt))
        worst = max(worst, err)
        rows.append(f"({p},{q}): w {w:.4f} vs continuum {math.hypot(k, l):.4f}")
    check(1, "standing modes follow sin^2(w dt/2) = r^2 (sin^2(k/2) + sin^2(l/2))", worst < 1e-9,
          f"max amplitude error after 400 steps {worst:.1e}; " + "; ".join(rows))

    # 2. stability: r = 1/sqrt 2 stays bounded, a hair above blows up (checkerboard)
    rng = np.random.default_rng(0)
    peaks = {}
    for r in (0.70, 0.72):
        u_prev = rng.standard_normal((n, n)) * 1e-3
        u = u_prev.copy()
        for _ in range(600):
            u_prev, u = u, 2 * u - u_prev + r * r * lap_periodic(u)
        peaks[r] = float(np.abs(u).max())
    check(2, "CFL: stable below c dt = dx / sqrt 2 (0.7071), unstable just above", peaks[0.70] < 0.1 and peaks[0.72] > 1e3,
          f"max |u| after 600 steps from 1e-3 noise: {peaks[0.70]:.2e} at r 0.70, {peaks[0.72]:.2e} at r 0.72")

    # 3. 1D with c dt = dx is exact: a bump travels without any change of shape
    N = 400
    xg = np.arange(N, dtype=float)
    f = lambda s: np.exp(-((s - 100) / 6.0) ** 2)
    u_prev, u = f(xg), f(xg - 1)                                 # moving right at one cell per step
    for _ in range(200):
        nxt = np.zeros(N)
        nxt[1:-1] = u[2:] + u[:-2] - u_prev[1:-1]
        u_prev, u = u, nxt
    err3 = float(np.abs(u - f(xg - 201)).max())
    check(3, "1D, r = 1: exact transport", err3 < 1e-12, f"max error after 200 steps {err3:.1e}")

    # 4. discrete energy of leapfrog is conserved (periodic box, r = 0.5)
    u_prev = np.exp(-((np.mgrid[0:n, 0:n][0] - 30.0) ** 2 + (np.mgrid[0:n, 0:n][1] - 20.0) ** 2) / 20.0)
    u = u_prev.copy()
    r2 = 0.25

    def energy(a, b):
        v = (b - a)
        g = lambda z: np.roll(z, -1, 0) - z
        h = lambda z: np.roll(z, -1, 1) - z
        return float((v * v).sum() + r2 * ((g(a) * g(b)).sum() + (h(a) * h(b)).sum()))

    E = []
    for _ in range(2000):
        u_prev, u = u, 2 * u - u_prev + r2 * lap_periodic(u)
        E.append(energy(u_prev, u))
    drift = (max(E) - min(E)) / E[0]
    check(4, "leapfrog's staggered energy is conserved", drift < 1e-10, f"relative spread over 2000 steps {drift:.1e}")

    # 5.-6. double slit: fringe angles sin(theta) = m lambda / d; sponge vs hard walls
    H, W = 420, 520
    lam, T = 12.0, 12.0 / 1.0                                   # c = 1 -> period = wavelength
    wall = np.zeros((H, W), bool)
    wx = 120
    wall[:, wx:wx + 3] = True
    d_slit = 60
    for cy in (H // 2 - d_slit // 2, H // 2 + d_slit // 2):
        wall[cy - 3:cy + 4, wx:wx + 3] = False
    damp = sponge((H, W), 40, 0.25)
    tank = Tank((H, W), c=1.0, dt=0.5, damp=damp, wall=wall)
    t = [0.0]

    def plane(un):
        un[:, 45] = math.sin(2 * math.pi * t[0] / T)

    I = np.zeros((H, W))
    steps = 2400
    for s in range(steps):
        t[0] += 0.5
        tank.step(plane)
        if s >= steps - 2 * int(T / 0.5):
            I += tank.u ** 2
    xs = 400
    prof = I[:, xs]
    ys = np.arange(H) - H / 2
    L = xs - (wx + 1)
    th = np.arctan2(ys, L)
    pk = [i for i in range(60, H - 60) if prof[i] > prof[i - 1] and prof[i] >= prof[i + 1] and prof[i] > 0.15 * prof.max()]
    meas = sorted(np.sin(th[pk]))
    pred = [m * lam / d_slit for m in (-2, -1, 0, 1, 2)]
    match = [min(abs(mv - pv) for mv in meas) for pv in pred]
    check(5, "double-slit fringes at sin(theta) = m lambda / d", max(match) < 0.03,
          f"lambda {lam:.0f}, d {d_slit}: maxima at sin(theta) " + ", ".join(f"{v:+.3f}" for v in meas)
          + " vs " + ", ".join(f"{v:+.3f}" for v in pred))
    snap_slit = tank.u.copy()

    # 6. sponge: a pulse sent at a wall comes back weak with the sponge, strong without
    refl = {}
    for width in (0, 40, 80):
        tk = Tank((200, 400), dt=0.5, damp=sponge((200, 400), width, 0.25) if width else None)
        xx = np.arange(400)
        tk.u = np.exp(-((xx - 200) / 5.0) ** 2)[None, :] * np.ones((200, 1))
        tk.up = np.exp(-((xx - 199.5) / 5.0) ** 2)[None, :] * np.ones((200, 1))
        for _ in range(900):
            tk.step()
        refl[width] = float(np.abs(tk.u[100, 150:250]).max())
    check(6, "sponge absorbs (better when wider); hard walls reflect", refl[40] < 0.1 * refl[0] and refl[80] < refl[40],
          f"returning pulse peak near the start: walls {refl[0]:.3f}; sponge 40 cells {refl[40]:.4f} "
          f"({20*math.log10(refl[40]/refl[0]):.1f} dB), 80 cells {refl[80]:.4f} ({20*math.log10(refl[80]/refl[0]):.1f} dB)")

    # 7. lens: c = 1/1.5 inside a disc shortens the wavelength by 1.5
    H2, W2 = 300, 560
    yy, xx = np.mgrid[0:H2, 0:W2]
    cmap = np.where((xx > 260), 1 / 1.5, 1.0)
    tk = Tank((H2, W2), c=cmap, dt=0.5, damp=sponge((H2, W2), 30, 0.25))
    t[0] = 0.0
    def plane2(un):
        un[:, 40] = math.sin(2 * math.pi * t[0] / T)
    for _ in range(1500):
        t[0] += 0.5
        tk.step(plane2)
    row = tk.u[H2 // 2]

    def wavelength(seg):
        seg = seg - seg.mean()
        F = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 8192))
        kk = np.argmax(F[5:]) + 5
        return 8192 / kk
    l1, l2 = wavelength(row[80:240]), wavelength(row[300:500])
    check(7, "slow region: wavelength shrinks by the speed ratio", abs(l1 / l2 - 1.5) < 0.05,
          f"lambda {l1:.2f} in c = 1, {l2:.2f} in c = 1/1.5 (ratio {l1/l2:.3f}; discrete theory {lam:.1f} -> {lam/1.5:.1f} before dispersion)")
    # disc lens for the picture
    lens = np.hypot(yy - H2 / 2, xx - 220) < 70
    tkl = Tank((H2, W2), c=np.where(lens, 1 / 1.6, 1.0), dt=0.5, damp=sponge((H2, W2), 30, 0.25))
    t[0] = 0.0
    for _ in range(1500):
        t[0] += 0.5
        tkl.step(plane2)
    snap_lens = tkl.u.copy()

    # 8. grid anisotropy: a short wave runs slower along an axis than along a diagonal
    def group_speed(kx, ky, dtt=0.5):
        k = math.hypot(kx, ky)
        def w(a, b):
            return 2 / dtt * math.asin(dtt * math.sqrt(math.sin(a / 2) ** 2 + math.sin(b / 2) ** 2))
        e = 1e-6
        gx = (w(kx + e * kx / k, ky + e * ky / k) - w(kx, ky)) / e
        return gx
    k0 = 2 * math.pi / 5
    v_axis = group_speed(k0, 0)
    v_diag = group_speed(k0 / math.sqrt(2), k0 / math.sqrt(2))
    # measure along the axis with a packet in a periodic strip
    Lx = 2048
    xg = np.arange(Lx, dtype=float)
    env = lambda s: np.exp(-((s - 300) / 40.0) ** 2)
    wk = 2 / 0.5 * math.asin(0.5 * math.sin(k0 / 2))
    u0 = env(xg) * np.cos(k0 * xg)
    um = env(xg + v_axis * 0.5) * np.cos(k0 * xg + wk * 0.5)
    for _ in range(1600):
        u0, um = 2 * u0 - um + 0.25 * (np.roll(u0, 1) + np.roll(u0, -1) - 2 * u0), u0
    centre = float((xg * u0 ** 2).sum() / (u0 ** 2).sum())
    v_meas = (centre - 300) / 800.0
    check(8, "short waves: slower than c, slowest along the axes", abs(v_meas - v_axis) < 0.01 and v_axis < v_diag < 1,
          f"lambda = 5 cells, r = 0.5: group speed along x {v_axis:.4f} (packet measured {v_meas:.4f}), diagonal {v_diag:.4f}, continuum 1")

    # 9. point source: far-field amplitude ~ 1/sqrt(r)
    H3 = 401
    tk = Tank((H3, H3), dt=0.5, damp=sponge((H3, H3), 40, 0.25))
    t[0] = 0.0
    def point(un):
        un[H3 // 2, H3 // 2] = math.sin(2 * math.pi * t[0] / T)
    Ip = np.zeros((H3, H3))
    for s in range(1400):
        t[0] += 0.5
        tk.step(point)
        if s >= 1400 - 48:
            Ip += tk.u ** 2
    rr = np.array([40, 60, 80, 100, 120, 140])
    amp = np.array([math.sqrt(Ip[H3 // 2, H3 // 2 + r_]) for r_ in rr])
    slope = np.polyfit(np.log(rr), np.log(amp), 1)[0]
    check(9, "2D spreading: amplitude ~ r^(-1/2)", abs(slope + 0.5) < 0.05,
          f"log-log slope {slope:.3f} over r = 40..140 cells")
    snap_point = tk.u.copy()

    # 10. render
    def shade(u, mask=None, scale=None):
        s = scale or (np.percentile(np.abs(u), 99.5) + 1e-12)
        v = np.clip(u / s, -1, 1)
        r_ = (128 + 127 * np.clip(v, 0, 1) - 60 * np.clip(-v, 0, 1)).astype(np.uint8)
        g_ = (128 + 100 * np.clip(v, 0, 1) - 20 * np.clip(-v, 0, 1)).astype(np.uint8)
        b_ = (150 + 90 * np.clip(-v, 0, 1) - 40 * np.clip(v, 0, 1)).astype(np.uint8)
        im = np.stack([r_, g_, b_], -1)
        if mask is not None:
            im[mask] = (30, 30, 34)
        return Image.fromarray(im)

    a = shade(snap_slit, wall).resize((520, 420))
    b = shade(snap_lens).resize((560, 300))
    c_ = shade(snap_point).resize((300, 300))
    img = Image.new("RGB", (520 + 560 + 30, 420 + 340 + 50), (16, 16, 20))
    d = ImageDraw.Draw(img)
    img.paste(a, (10, 30)); d.text((12, 10), "double slit (d = 60, lambda = 12) with sponge edges", fill=(230, 230, 230))
    img.paste(b, (540, 30)); d.text((542, 10), "plane wave through a slow disc (c = 1/1.6): a lens", fill=(230, 230, 230))
    img.paste(c_, (540, 380)); d.text((542, 360), "point source, amplitude ~ r^-1/2", fill=(230, 230, 230))
    pr = prof / prof.max()
    px0, py0, pw, ph = 20, 480, 480, 300
    d.rectangle((px0, py0, px0 + pw, py0 + ph), outline=(80, 80, 90))
    pts = [(px0 + pw * v, py0 + ph * i / H) for i, v in enumerate(pr)]
    d.line(pts, fill=(250, 200, 90), width=2)
    for pv in pred:
        yv = H / 2 + L * math.tan(math.asin(pv))
        d.line((px0, py0 + ph * yv / H, px0 + pw, py0 + ph * yv / H), fill=(120, 160, 220), width=1)
    d.text((px0 + 2, py0 - 18), "intensity on the screen (blue: predicted maxima)", fill=(230, 230, 230))
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {img.size[0]}x{img.size[1]}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
