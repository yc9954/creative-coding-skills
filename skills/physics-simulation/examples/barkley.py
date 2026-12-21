"""Spiral waves in an excitable medium: Barkley's model (Physica D 49, 1991), own numpy code.

    u_t = (1/eps) u (1 - u) (u - u_th) + lap u,    v_t = u - v,    u_th = (v + b) / a

u is the fast excitation (it diffuses), v the slow recovery (it does not). Rest is u = v = 0; a
kick above u_th fires a pulse that runs as a wave; behind it v rises and the medium is refractory
for a while. Break a wave and its free end curls into a rotating spiral.

Numerics as in the paper: five-point Laplacian (no-flux walls here), explicit Euler with
dt = h^2 / 5, and the delta trick: where u < delta, set u = 0 and only decay v (v *= 1 - dt), which
skips most of the domain. Plate Ic parameters: a = 0.3, b = 0.01, 1/eps = 200, L = 40.

    python3 barkley.py --out barkley.png        (render + 10 checks, exit 1 on failure)
"""
import argparse, io, math, sys
import numpy as np
from PIL import Image, ImageDraw

A, B, INV_EPS = 0.3, 0.01, 200.0


def lap2d(u, h):
    p = np.pad(u, 1, mode="edge")  # no-flux walls
    return (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * u) / (h * h)


def lap1d(u, h):
    p = np.pad(u, 1, mode="edge")
    return (p[:-2] + p[2:] - 2 * u) / (h * h)


def react(u, uth, k):
    """Reaction step for u' = (1/eps) u (1 - u)(u - u_th), k = dt/eps. Our own semi-implicit form
    (the paper uses its own rational one): below the threshold take the factor u implicitly, above
    it the factor (1 - u). Both stay in [0, 1] for any k, so dt/eps ~ 1 is stable."""
    lo = u / (1 - k * (1 - u) * (u - uth))
    hi = 1 - (1 - u) / (1 + k * u * (u - uth))
    return np.where(u < uth, lo, hi)


def step(u, v, h, dt, a=A, b=B, inv_eps=INV_EPS, delta=1e-4, lap=lap2d, explicit=False):
    """One step (diffusion explicit, reaction semi-implicit unless explicit=True); returns new
    (u, v) and the fraction of points skipped by the delta trick."""
    L = lap(u, h)
    quiet = u < delta
    uth = (v + b) / a
    if explicit:
        un = u + dt * (inv_eps * u * (1 - u) * (u - uth) + L)
    else:
        un = react(np.clip(u + dt * L, 0, 1), uth, dt * inv_eps)
    vn = v + dt * (u - v)
    if delta > 0:
        un = np.where(quiet & (L * dt < delta), 0.0, un)  # stays quiet: no reaction work
        vn = np.where(quiet & (L * dt < delta), v * (1 - dt), vn)
    return un, vn, float((quiet & (L * dt < delta)).mean()) if delta > 0 else 0.0


def topo_charges(u, v):
    """Spiral tips as phase singularities: winding of the phase angle(u - 0.5, v - 0.5 * v.max())
    around each grid plaquette."""
    th = np.arctan2(v - 0.5 * v.max(), u - 0.5)
    def d(a, b):
        return (b - a + np.pi) % (2 * np.pi) - np.pi
    w = d(th[:-1, :-1], th[:-1, 1:]) + d(th[:-1, 1:], th[1:, 1:]) + d(th[1:, 1:], th[1:, :-1]) + d(th[1:, :-1], th[:-1, :-1])
    return np.rint(w / (2 * np.pi)).astype(int)


def spiral_start(N):
    """Cross-field start: excited lower-left quarter, refractory (high v) upper half of that column
    band, so the wave can only grow sideways and down; its free end curls."""
    u = np.zeros((N, N))
    v = np.zeros((N, N))
    u[N // 2:, : N // 2] = 1.0           # excited block
    v[: N // 2, :] = A / 2               # refractory above it: the front cannot pass upward
    return u, v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="barkley.png")
    args = ap.parse_args()
    ok = True

    def check(i, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), i, msg)
        ok &= bool(cond)

    # 1 excitability: a kick below the threshold b/a dies; a kick well above it fires to u ~ 1 (a
    #   kick just above b/a still dies here, because v rises with u and lifts the threshold)
    def kick(u0):
        u, v = np.full(8, u0), np.zeros(8)
        peak = u0
        for _ in range(3000):
            u, v, _ = step(u, v, 0.1, 0.001, delta=0, lap=lap1d)
            peak = max(peak, u.max())
        return peak, u.max()
    lo_peak, lo_end = kick(0.8 * B / A)
    mid_peak, _ = kick(1.5 * B / A)
    hi_peak, hi_end = kick(0.25)
    check(1, lo_peak <= 0.8 * B / A + 1e-12 and lo_end < 1e-3 and mid_peak < 0.5 and hi_peak > 0.95 and hi_end < 0.05,
          f"threshold b/a = {B/A:.4f}: kick 0.8x decays; 1.5x peaks at {mid_peak:.3f} and dies (v catches up); "
          f"0.25 fires to {hi_peak:.3f} and recovers to {hi_end:.4f}")

    # 2 1D front speed vs the bistable (Nagumo) formula c = sqrt(2/eps) (1/2 - b/a), which takes the
    #   threshold as fixed; here v starts to rise inside the front, so expect a few % less
    speeds = []
    for h1 in (0.04, 0.02, 0.01):
        n1, dt1 = int(16 / h1), h1 * h1 / 5
        u = np.zeros(n1); v = np.zeros(n1); u[: int(1.6 / h1)] = 1
        pos = []
        for k in range(int(1.2 / dt1)):
            u, v, _ = step(u, v, h1, dt1, delta=0, lap=lap1d)
            if k % int(0.1 / dt1) == 0 and k > 0:
                pos.append((k * dt1, np.nonzero(u >= 0.5)[0].max() * h1))  # leading edge
        t_, x_ = np.array(pos[3:]).T
        speeds.append(np.polyfit(t_, x_, 1)[0])
    c_meas = speeds[-1]
    c_pred = math.sqrt(2 * INV_EPS) * (0.5 - B / A)
    check(2, speeds[0] < speeds[1] < speeds[2] and abs(c_meas / c_pred - 1) < 0.04,
          f"1D front speed at h = 0.04 / 0.02 / 0.01: {speeds[0]:.3f} / {speeds[1]:.3f} / {speeds[2]:.3f}; "
          f"formula sqrt(2/eps)(1/2 - b/a) = {c_pred:.3f} ({(c_meas/c_pred-1)*100:+.1f}%)")

    # 3 stability: explicit Euler on the reaction blows up at the paper's N = 241 (dt/eps = 1.11);
    #   the semi-implicit step stays in [0, 1]. Diffusion alone: dt = h^2/5 is stable, h^2/3.5 is not.
    def run(explicit):
        N, L = 241, 40.0
        h = L / (N - 1)
        u, v = spiral_start(N)
        with np.errstate(all="ignore"):
            for _ in range(400):
                u, v, _ = step(u, v, h, h * h / 5, delta=0, explicit=explicit)
        return bool(np.isfinite(u).all() and u.min() > -0.01 and u.max() < 1.01)
    def heat(factor):
        w = np.random.default_rng(0).random((64, 64))
        for _ in range(400):
            w = w + (1 / factor) * lap2d(w, 1.0)
        return float(np.abs(w - w.mean()).max())
    check(3, run(False) and not run(True) and heat(5.0) < 0.1 and heat(3.5) > 10,
          f"N = 241: semi-implicit bounded, explicit Euler blows up; heat equation alone after 400 steps: "
          f"spread {heat(5.0):.3f} at dt = h^2/5, {heat(3.5):.2e} at h^2/3.5")

    # main run: Plate Ic setup, L = 40, N = 241
    N, Lb = 241, 40.0
    h = Lb / (N - 1)
    dt = h * h / 5
    u, v = spiral_start(N)
    skipped = []
    probe = []
    T_end = 30.0
    nsteps = int(T_end / dt)
    snap = {}
    for k in range(nsteps):
        u, v, sk = step(u, v, h, dt)
        skipped.append(sk)
        probe.append(u[N // 4, 3 * N // 4])
        if k in (int(6 / dt), int(18 / dt)):
            snap[k] = (u.copy(), v.copy())
    t = np.arange(nsteps) * dt

    # 4 one spiral: exactly one phase singularity once the spiral has formed
    q = topo_charges(u, v)
    check(4, int(np.abs(q).sum()) == 1, f"phase singularities at t = {T_end:.0f}: {int(np.abs(q).sum())} (net charge {int(q.sum())})")

    # 5 it rotates periodically: firing times at a probe point are evenly spaced
    pr = np.array(probe)
    up = np.nonzero((pr[1:] >= 0.5) & (pr[:-1] < 0.5))[0] * dt
    up = up[up > 8]
    periods = np.diff(up)
    check(5, len(periods) >= 3 and periods.std() / periods.mean() < 0.03,
          f"probe fires every {periods.mean():.3f} time units (spread {periods.std()/periods.mean()*100:.2f}% over {len(periods)} turns)")
    T_rot = periods.mean()

    # 6 wavelength = wave speed x period along a line through the domain
    row = u[N // 2]
    fronts = np.nonzero((row[1:] >= 0.5) & (row[:-1] < 0.5))[0]
    lam = np.diff(fronts).mean() * h if len(fronts) > 1 else float("nan")
    back = np.nonzero((row[1:] < 0.5) & (row[:-1] >= 0.5))[0]
    ratio = lam / (T_rot * c_meas)
    check(6, len(fronts) >= 2 and 0.6 < ratio < 1.0,
          f"wavelength along the middle row {lam:.2f} = {ratio:.2f} x (period x 1D front speed {T_rot * c_meas:.2f}): "
          "spiral fronts run slower than a free plane front (they move into not-quite-recovered medium)")

    # 7 the delta trick skips most of the work and changes little
    frac = float(np.mean(skipped[len(skipped) // 2:]))
    u2, v2 = spiral_start(N)
    u3, v3 = spiral_start(N)
    for _ in range(int(3 / dt)):
        u2, v2, _ = step(u2, v2, h, dt, delta=1e-4)
        u3, v3, _ = step(u3, v3, h, dt, delta=0)
    diff = float(np.abs(u2 - u3).max())
    check(7, frac > 0.5 and diff < 0.02, f"delta = 1e-4 skips {frac*100:.0f}% of points (paper: over 70% in Plate Ic); "
          f"max |u| difference after 3 time units {diff:.4f}")

    # 8 grid anisotropy: a target wave from a point grows faster along the axes than diagonals at coarse h
    def aniso(N):
        L = 40.0; hh = L / (N - 1); dd = hh * hh / 5
        uu = np.zeros((N, N)); vv = np.zeros((N, N)); c = N // 2
        r = max(2, int(1.0 / hh))
        uu[c - r:c + r + 1, c - r:c + r + 1] = 1.0
        for _ in range(int(1.2 / dd)):
            uu, vv, _ = step(uu, vv, hh, dd, delta=0)
        ax = np.nonzero(uu[c, c:] >= 0.5)[0].max() * hh  # leading edge of the ring
        dg = np.nonzero(np.diagonal(uu)[c:] >= 0.5)[0].max() * hh * math.sqrt(2)
        return ax / dg
    coarse, fine = aniso(81), aniso(321)
    check(8, abs(fine - 1) < abs(coarse - 1), f"axis / diagonal front radius of a target wave: {coarse:.3f} at h = 0.5, "
          f"{fine:.3f} at h = 0.125 (five-point stencil anisotropy shrinks with h; here the diagonal runs ahead)")

    # 9 u and v stay in range
    check(9, u.min() >= 0 and u.max() <= 1.0 + 1e-9 and v.min() >= 0 and v.max() < 1,
          f"u in [{u.min():.3f}, {u.max():.3f}], v in [{v.min():.3f}, {v.max():.3f}]")

    # picture: two moments of the spiral + the final state, colour = (u, v)
    def colour(uu, vv):
        r = np.clip(uu, 0, 1)
        g = np.clip(vv / 0.9, 0, 1)
        rgb = np.stack([0.15 + 0.85 * r, 0.12 + 0.6 * g * (1 - r) + 0.5 * r, 0.25 + 0.7 * g * (1 - r)], -1)
        return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    frames = [snap[k] for k in sorted(snap)] + [(u, v)]
    pic = Image.new("RGB", (3 * N + 40, N + 40), (10, 12, 18))
    d = ImageDraw.Draw(pic)
    for i, ((uu, vv), lab) in enumerate(zip(frames, ("t = 6", "t = 18", f"t = {T_end:.0f}"))):
        pic.paste(Image.fromarray(colour(uu, vv)), (10 + i * (N + 10), 30))
        d.text((12 + i * (N + 10), 10), lab, fill=(220, 220, 225))
    buf = io.BytesIO(); pic.save(buf, "PNG")
    pic2 = Image.new("RGB", pic.size); pic2.paste(pic)
    buf2 = io.BytesIO(); pic2.save(buf2, "PNG")
    std = float(np.asarray(pic).std())
    check(10, std > 10 and buf.getvalue() == buf2.getvalue(), f"render std {std:.1f}, re-encoded bytes identical")
    pic.save(args.out)
    print(f"barkley: N = {N}, L = {Lb}, dt = {dt:.5f}, dt/eps = {dt*INV_EPS:.2f}, {nsteps} steps -> {args.out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
