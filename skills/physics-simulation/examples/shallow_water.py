"""Shallow water (Saint-Venant) equations: dam breaks, wet/dry fronts, water over terrain. Own numpy code.

    h_t + (h u)_x = 0
    (h u)_t + (h u^2 + g h^2 / 2)_x = -g h z_x          (z = ground height; 2D adds the same in y)

Finite volumes with the HLL flux. The ground slope goes in through hydrostatic reconstruction: at each cell
face the ground is taken as max(z_left, z_right) and each side's depth is cut down to keep its surface level,
plus a pressure correction; that keeps a lake at rest exactly still and depths non-negative. Optional MUSCL
(minmod) gives second order. 2D runs as x and y sweeps of the same 1D solver (Strang splitting).

Checked against the analytic dam breaks collected in SWASHES (Delestre et al. 2013): Ritter (dry bed)
and Stoker (wet bed).

    python3 shallow_water.py --out shallow_water.png       (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np

G = 9.81
DRY = 1e-8


def vel(h, q):
    return np.where(h > DRY, q / np.maximum(h, DRY), 0.0)


def hll(hL, qL, pL, hR, qR, pR):
    """HLL flux for (h, hu) plus a passive transverse momentum p = h v (for 2D sweeps)."""
    uL, uR = vel(hL, qL), vel(hR, qR)
    cL, cR = np.sqrt(G * hL), np.sqrt(G * hR)
    sL = np.minimum(uL - cL, uR - cR)
    sR = np.maximum(uL + cL, uR + cR)
    FL = (qL, qL * uL + 0.5 * G * hL ** 2, pL * uL)
    FR = (qR, qR * uR + 0.5 * G * hR ** 2, pR * uR)
    UL, UR = (hL, qL, pL), (hR, qR, pR)
    out = []
    den = np.where(sR - sL > 1e-12, sR - sL, 1.0)
    for fl, fr, ul, ur in zip(FL, FR, UL, UR):
        mid = (sR * fl - sL * fr + sL * sR * (ur - ul)) / den
        f = np.where(sL >= 0, fl, np.where(sR <= 0, fr, mid))
        f = np.where(sR - sL > 1e-12, f, 0.0)
        out.append(f)
    return out, np.maximum(np.abs(sL), np.abs(sR))


def minmod(a, b):
    return np.where(a * b > 0, np.sign(a) * np.minimum(np.abs(a), np.abs(b)), 0.0)


def sweep(h, q, p, z, dx, dt, wb=True, muscl=False, walls=True):
    """One conservative update along the last axis. Arrays (..., n). Reflecting walls (or zero-gradient)."""
    def pad(a, sign=1.0, n=2):
        left = a[..., :n][..., ::-1] * sign if walls else np.repeat(a[..., :1], n, -1)
        right = a[..., -n:][..., ::-1] * sign if walls else np.repeat(a[..., -1:], n, -1)
        return np.concatenate([left, a, right], -1)
    H, Q, P, Z = pad(h), pad(q, -1.0), pad(p), pad(z)
    u, v = vel(H, Q), vel(H, P)
    eta = H + Z
    # reconstruct face values (left state from cell i, right state from cell i+1), faces between cells 1..n+1
    if muscl:
        def slopes(a):
            d = np.diff(a, axis=-1)
            s = np.zeros_like(a)
            s[..., 1:-1] = minmod(d[..., :-1], d[..., 1:])
            return s
        se, su, sv, sz = slopes(eta), slopes(u), slopes(v), slopes(Z)
        hcell = H
        sh = se - sz
        # keep reconstructed depths non-negative
        lim = np.where(hcell > DRY, np.minimum(1.0, 2 * hcell / np.maximum(np.abs(sh), 1e-30)), 0.0)
        sh = sh * np.minimum(lim, 1.0); sz = se - sh
        hp, hm = H + 0.5 * sh, H - 0.5 * sh          # value at right face / left face of each cell
        zp, zm = Z + 0.5 * sz, Z - 0.5 * sz
        up, um = u + 0.5 * su, u - 0.5 * su
        vp, vm = v + 0.5 * sv, v - 0.5 * sv
    else:
        hp = hm = H; zp = zm = Z; up = um = u; vp = vm = v
    hL, zL, uL, vL = hp[..., 1:-2], zp[..., 1:-2], up[..., 1:-2], vp[..., 1:-2]
    hR, zR, uR, vR = hm[..., 2:-1], zm[..., 2:-1], um[..., 2:-1], vm[..., 2:-1]
    if wb:
        zs = np.maximum(zL, zR)
        hLs = np.maximum(0.0, hL + zL - zs); hRs = np.maximum(0.0, hR + zR - zs)
    else:
        hLs, hRs = hL, hR
    (f0, f1, f2), smax = hll(hLs, hLs * uL, hLs * vL, hRs, hRs * uR, hRs * vR)
    # fluxes seen by the cell on the left of the face (Fm) and on the right (Fp)
    Fm1 = f1 + (0.5 * G * (hL ** 2 - hLs ** 2) if wb else 0.0)
    Fp1 = f1 + (0.5 * G * (hR ** 2 - hRs ** 2) if wb else 0.0)
    n = h.shape[-1]
    # face k (0..n) sits between cell k-1 and cell k
    dh = -(f0[..., 1:] - f0[..., :-1]) / dx
    dq = -(Fm1[..., 1:] - Fp1[..., :-1]) / dx
    dp = -(f2[..., 1:] - f2[..., :-1]) / dx
    if muscl and wb:
        # centred source for the slope inside each cell (Audusse-style second-order term)
        dq = dq - G * 0.5 * (hp[..., 2:-2] + hm[..., 2:-2]) * (zp[..., 2:-2] - zm[..., 2:-2]) / dx
    if not wb:
        dq = dq - G * h * (Z[..., 3:-1] - Z[..., 1:-3]) / (2 * dx)
    h2 = h + dt * dh; q2 = q + dt * dq; p2 = p + dt * dp
    h2 = np.maximum(h2, 0.0)
    dry = h2 <= DRY
    q2 = np.where(dry, 0.0, q2); p2 = np.where(dry, 0.0, p2)
    return h2, q2, p2, smax.max() if smax.size else 0.0


def max_speed(h, *qs):
    c = np.sqrt(G * h)
    return max((np.abs(vel(h, q)) + c).max() for q in qs)


def run1d(h, q, z, dx, T, cfl=0.45, wb=True, muscl=False, walls=True):
    p = np.zeros_like(h)
    t = 0.0
    hmin = h.min()
    while t < T - 1e-12:
        s = max_speed(h, q)
        dt = min(cfl * dx / max(s, 1e-12), T - t)
        if muscl:   # Heun (SSP-RK2)
            h1, q1, p1, _ = sweep(h, q, p, z, dx, dt, wb, True, walls)
            h2, q2, p2, _ = sweep(h1, q1, p1, z, dx, dt, wb, True, walls)
            h, q, p = 0.5 * (h + h2), 0.5 * (q + q2), 0.5 * (p + p2)
        else:
            h, q, p, _ = sweep(h, q, p, z, dx, dt, wb, False, walls)
        hmin = min(hmin, h.min())
        t += dt
    return h, q, hmin


def ritter(x, t, hl, x0):
    c = math.sqrt(G * hl)
    xa, xb = x0 - c * t, x0 + 2 * c * t
    h = np.where(x <= xa, hl, np.where(x >= xb, 0.0, 4 / (9 * G) * (c - (x - x0) / (2 * t)) ** 2))
    return h


def stoker_state(hl, hr):
    """Intermediate depth hm: the rarefaction from the left and the shock into the right state must agree on u."""
    cl = math.sqrt(G * hl)
    def f(hm):
        u_raref = 2 * (cl - math.sqrt(G * hm))
        u_shock = (hm - hr) * math.sqrt(0.5 * G * (hm + hr) / (hm * hr))
        return u_raref - u_shock
    lo, hi = hr, hl
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0: lo = mid
        else: hi = mid
    hm = 0.5 * (lo + hi)
    um = 2 * (cl - math.sqrt(G * hm))
    s = hm * um / (hm - hr)                     # mass jump condition across the shock
    return hm, um, s


def stoker(x, t, hl, hr, x0):
    hm, um, s = stoker_state(hl, hr)
    c = math.sqrt(G * hl); cm = math.sqrt(G * hm)
    xa, xb, xc = x0 - c * t, x0 + t * (2 * c - 3 * cm), x0 + s * t
    raref = 4 / (9 * G) * (c - (x - x0) / (2 * t)) ** 2
    return np.where(x <= xa, hl, np.where(x <= xb, raref, np.where(x <= xc, hm, hr))), (hm, um, s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="shallow_water.png")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    L, x0, hl, T = 10.0, 5.0, 0.005, 6.0         # SWASHES-like sizes (a 5 mm reservoir, 10 m channel)
    # 1. Ritter dam break on a dry bed: L1 error falls with resolution; positivity
    errs, rows, hmins = [], [], []
    for n in (200, 400, 800):
        dx = L / n; x = (np.arange(n) + 0.5) * dx
        h0 = np.where(x < x0, hl, 0.0)
        h, q, hmin = run1d(h0, np.zeros(n), np.zeros(n), dx, T, walls=False)
        e = np.abs(h - ritter(x, T, hl, x0)).sum() * dx / (hl * L)
        errs.append(e); hmins.append(hmin)
    order = math.log2(errs[0] / errs[1]), math.log2(errs[1] / errs[2])
    check(1, "Ritter dry-bed dam break", errs[-1] < 0.01 and order[1] > 0.5 and min(hmins) >= 0,
          f"relative L1 error {errs[0]:.4f} / {errs[1]:.4f} / {errs[2]:.4f} at 200/400/800 cells (order {order[0]:.2f}, "
          f"{order[1]:.2f}); depth never negative (min {min(hmins):.1e})")

    # 2. the dry-bed front: exact speed 2 sqrt(g h_l); the scheme's wet edge lags it, less on finer grids
    lags = []
    for n in (200, 400, 800):
        dx = L / n; x = (np.arange(n) + 0.5) * dx
        h, q, _ = run1d(np.where(x < x0, hl, 0.0), np.zeros(n), np.zeros(n), dx, T, walls=False)
        front = x0 + 2 * math.sqrt(G * hl) * T
        edge = x0 + 2 * math.sqrt(G * hl) * T * (1 - math.sqrt(9 / 4 * 1e-3))   # where the exact h = 0.1% h_l
        lags.append((edge - x[h > 1e-3 * hl].max()) / (front - x0))
    check(2, "front position (wet edge lags the exact front)", lags[0] > lags[1] > lags[2] > 0 and lags[2] < 0.2,
          f"exact front {front:.3f} m, exact 0.1%-depth point {edge:.3f} m; computed one behind it by {', '.join(f'{v * 100:.1f}%' for v in lags)} "
          f"of the run-out at 200/400/800 cells")

    # 3. Stoker wet-bed dam break: shock speed and plateau; MUSCL beats first order
    hr = 0.001
    ex, (hm, um, s) = stoker(x, T, hl, hr, x0)
    res = {}
    for name, mu in (("1st", False), ("MUSCL", True)):
        h, q, _ = run1d(np.where(x < x0, hl, hr), np.zeros(n), np.zeros(n), dx, T, muscl=mu, walls=False)
        res[name] = (np.abs(h - ex).sum() * dx / (hl * L), h)
    hplat = res["MUSCL"][1][(x > x0 + 0.3 * s * T) & (x < x0 + 0.9 * s * T)]
    hplat = hplat[(hplat > hm * 0.9) & (hplat < hm * 1.1)].mean()
    check(3, "Stoker wet-bed dam break", res["MUSCL"][0] < 0.7 * res["1st"][0] and abs(hplat / hm - 1) < 0.01,
          f"middle depth {hm * 1000:.4f} mm (ours {hplat * 1000:.4f}), u_m {um:.4f} m/s, shock {s:.4f} m/s; relative L1 "
          f"first order {res['1st'][0]:.4f}, MUSCL {res['MUSCL'][0]:.4f}")

    # 4. lake at rest over a bump: hydrostatic reconstruction keeps it still; a naive source term does not
    n = 200; dx = 1.0 / n; x = (np.arange(n) + 0.5) * dx
    z = 0.25 * np.exp(-((x - 0.5) / 0.08) ** 2)
    h0 = np.maximum(0.5 - z, 0.0)
    out = {}
    for name, wb, mu in (("hydrostatic", True, False), ("hydrostatic MUSCL", True, True), ("naive", False, False)):
        h, q, _ = run1d(h0.copy(), np.zeros(n), z, dx, 1.0, wb=wb, muscl=mu)
        out[name] = np.abs(vel(h, q)).max()
    check(4, "lake at rest (well-balanced)", out["hydrostatic"] < 1e-12 and out["hydrostatic MUSCL"] < 1e-12 and out["naive"] > 1e-4,
          ", ".join(f"{k} max |u| {v:.1e} m/s" for k, v in out.items()) + " after 1 s")

    # 5. a lake at rest with an island (dry cells inside) stays still too
    z2 = 0.8 * np.exp(-((x - 0.5) / 0.1) ** 2)
    h2 = np.maximum(0.5 - z2, 0.0)
    h, q, _ = run1d(h2.copy(), np.zeros(n), z2, dx, 1.0)
    check(5, "lake at rest with a dry island", np.abs(vel(h, q)).max() < 1e-12 and np.abs(h - h2).max() < 1e-12,
          f"{(h2 == 0).sum()} dry cells, max |u| {np.abs(vel(h, q)).max():.1e}, max depth change {np.abs(h - h2).max():.1e}")

    # 6. mass is conserved exactly between walls; energy only decreases
    n = 400; dx = 1.0 / n; x = (np.arange(n) + 0.5) * dx
    z = 0.2 * np.exp(-((x - 0.6) / 0.1) ** 2)
    h = np.maximum(0.3 + 0.1 * np.exp(-((x - 0.25) / 0.05) ** 2) - z, 0.0); q = np.zeros(n); p = np.zeros(n)
    m0 = h.sum() * dx
    E = []
    t = 0
    while t < 2.0:
        dt = 0.45 * dx / max_speed(h, q)
        h, q, p, _ = sweep(h, q, p, z, dx, dt)
        u = vel(h, q); E.append((0.5 * h * u ** 2 + 0.5 * G * h ** 2 + G * h * z).sum() * dx); t += dt
    E = np.array(E)
    check(6, "mass exact, energy non-increasing", abs(h.sum() * dx - m0) / m0 < 1e-13 and (np.diff(E) <= 1e-12 * E[0]).all(),
          f"mass change {abs(h.sum() * dx - m0) / m0:.1e}, energy {E[0]:.6f} -> {E[-1]:.6f} J/m ({len(E)} steps, never rose)")

    # 7. small waves move at sqrt(g h)
    n = 2000; dx = 20.0 / n; x = (np.arange(n) + 0.5) * dx
    H0 = 0.5
    h = H0 + 0.001 * np.exp(-((x - 5) / 0.2) ** 2)
    hh, q, _ = run1d(h, np.zeros(n), np.zeros(n), dx, 2.0, muscl=True)
    right = x > 5
    peak = x[right][np.argmax(hh[right])]
    c = (peak - 5) / 2.0
    check(7, "linear wave speed sqrt(g h)", abs(c / math.sqrt(G * H0) - 1) < 0.01,
          f"measured {c:.4f} m/s, sqrt(g h) {math.sqrt(G * H0):.4f} m/s")

    # 8. Stoker's middle state satisfies both jump conditions (our root solve)
    hm, um, s = stoker_state(0.005, 0.001)
    mass = s * (hm - 0.001) - hm * um
    mom = s * hm * um - (hm * um ** 2 + 0.5 * G * (hm ** 2 - 0.001 ** 2))
    check(8, "Stoker shock: Rankine-Hugoniot residuals", abs(mass) < 1e-15 and abs(mom) < 1e-12,
          f"mass {mass:.1e}, momentum {mom:.1e}; h_m / h_l = {hm / 0.005:.4f}")

    # 9. 2D: a drop in a square pool stays symmetric and keeps its mass
    N = 96; dx = 1.0 / N
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) * dx
    h = 0.2 + 0.05 * np.exp(-((xx - 0.5) ** 2 + (yy - 0.5) ** 2) / 0.003)
    hu = np.zeros_like(h); hv = np.zeros_like(h); zz = np.zeros_like(h)
    m0 = h.sum()
    t = 0.0
    while t < 0.25:
        dt = 0.4 * dx / max(max_speed(h, hu), max_speed(h, hv))
        h, hu, hv, _ = sweep(h, hu, hv, zz, dx, dt / 2)
        hT, hvT, huT, _ = sweep(h.T, hv.T, hu.T, zz.T, dx, dt)
        h, hv, hu = hT.T, hvT.T, huT.T
        h, hu, hv, _ = sweep(h, hu, hv, zz, dx, dt / 2)
        t += dt
    mir = max(np.abs(h - h[::-1]).max(), np.abs(h - h[:, ::-1]).max())
    diag = np.abs(h - h.T).max()
    check(9, "2D drop: mass kept, mirror-symmetric; x-y splitting leaves a small diagonal error",
          abs(h.sum() - m0) / m0 < 1e-13 and mir < 1e-12 and diag < 0.02 * 0.05,
          f"mass change {abs(h.sum() - m0) / m0:.1e}, mirror asymmetry {mir:.1e} m, transpose asymmetry {diag:.1e} m "
          f"({diag / 0.05 * 100:.2f}% of the 5 cm drop)")

    # 10. render: 2D dam break into a basin with an island, plus the 1D dam-break profiles
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    N = 160; dx = 1.0 / N
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) * dx
    zz = 0.12 * np.exp(-((xx - 0.62) ** 2 + (yy - 0.55) ** 2) / 0.006) + 0.05 * xx
    h = np.where(xx < 0.25, np.maximum(0.12 - zz, 0), np.maximum(0.02 - zz, 0.0))
    hu = np.zeros_like(h); hv = np.zeros_like(h)
    snaps = []
    t = 0.0
    for T_snap in (0.15, 0.4, 0.9):
        while t < T_snap - 1e-12:
            dt = min(0.4 * dx / max(max_speed(h, hu), max_speed(h, hv)), T_snap - t)
            h, hu, hv, _ = sweep(h, hu, hv, zz, dx, dt / 2)
            hT, hvT, huT, _ = sweep(h.T, hv.T, hu.T, zz.T, dx, dt)
            h, hv, hu = hT.T, hvT.T, huT.T
            h, hu, hv, _ = sweep(h, hu, hv, zz, dx, dt / 2)
            t += dt
        snaps.append((T_snap, h.copy()))
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    def shade(h):
        eta = h + zz
        gy, gx = np.gradient(eta, dx)
        light = np.clip(0.6 - 3.0 * gx + 2.0 * gy, 0, 1)
        ground = 0.25 + 2.5 * zz
        rgb = np.stack([ground * 0.8, ground * 0.7, ground * 0.5], -1)
        depth = np.clip(h / 0.08, 0, 1)[..., None]
        water = np.stack([0.15 + 0.5 * light, 0.35 + 0.5 * light, 0.65 + 0.35 * light], -1)
        wet = (h > 1e-4)[..., None]
        return np.clip(np.where(wet, water * (0.55 + 0.45 * depth) + rgb * 0.0, rgb), 0, 1)
    for k, (ts, hs) in enumerate(snaps):
        ax = fig.add_axes([0.01 + k * 0.33, 0.47, 0.31, 0.47]); ax.imshow(shade(hs), origin="lower")
        ax.set_axis_off(); ax.set_title(f"2D dam break over a sloped bed with an island, t = {ts:.2f} s", color="#ddd", fontsize=7)
    n = 800; dxx = L / n; x = (np.arange(n) + 0.5) * dxx
    ax = fig.add_axes([0.06, 0.07, 0.42, 0.32], facecolor="#0f0f12")
    hR_, _, _ = run1d(np.where(x < x0, hl, 0.0), np.zeros(n), np.zeros(n), dxx, T, walls=False)
    ax.plot(x, ritter(x, T, hl, x0) * 1000, color="#888", lw=2.5, label="Ritter exact")
    ax.plot(x, hR_ * 1000, color="#58a6ff", lw=1, label="HLL + hydrostatic, 800 cells")
    ax.set_title("dry-bed dam break, t = 6 s (depth mm)", color="#ddd", fontsize=8, loc="left")
    ax.legend(fontsize=7, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    ax2 = fig.add_axes([0.55, 0.07, 0.42, 0.32], facecolor="#0f0f12")
    ex, _ = stoker(x, T, hl, 0.001, x0)
    ax2.plot(x, ex * 1000, color="#888", lw=2.5, label="Stoker exact")
    ax2.plot(x, res["1st"][1] * 1000, color="#ff9e4a", lw=1, label="first order")
    ax2.plot(x, res["MUSCL"][1] * 1000, color="#58a6ff", lw=1, label="MUSCL + RK2")
    ax2.set_title("wet-bed dam break, t = 6 s (depth mm)", color="#ddd", fontsize=8, loc="left")
    ax2.legend(fontsize=7, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    for axx in (ax, ax2):
        axx.tick_params(colors="#aaa", labelsize=7)
        for sp in axx.spines.values(): sp.set_color("#555")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
