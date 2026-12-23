"""Spiral galaxies from tilted elliptical orbits (the kinematic density-wave picture used by Ingo Berg's galaxy
renderer, after Lindblad and Kalnajs).

Every star moves on an ellipse centred on the core (not at a focus). Eccentricity grows from 0 in the core to a
plateau and falls back to 0 at the rim; each ellipse is turned by an angle k * a that grows with its size a. Where
neighbouring ellipses crowd together the stars bunch up, and that crowding traces two spiral arms. The stars keep
moving along their own ellipses (inner ones much faster), yet the arms stay put: they belong to the orbits, not to
any group of stars, so they never wind up. Stars painted onto a spiral and moved in circles do wind up.
Brightness: bulge after de Vaucouleurs I = I_e exp(-7.669 ((R / R_e)^(1/4) - 1)), disc after Freeman I = I_0 exp(-R / R_D).

Own numpy code. python3 galaxy_density_wave.py --out galaxy_density_wave.png   (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np

RD = 1.0          # disc scale length
RE = 0.25         # bulge half-light radius
RMAX = 4.0


def ecc(a):
    return np.interp(a, [0, 0.3, 1.5, 2 * RD + 0.5, RMAX], [0, 0.35, 0.35, 0.0, 0.0])


def sample_disc(rng, n):
    a = rng.gamma(2.0, RD, int(n * 1.05))           # surface density exp(-R/RD) -> radius pdf R exp(-R/RD)
    return a[a < RMAX][:n]


def sample_bulge(rng, n):
    r = np.linspace(1e-4, RMAX, 20000)
    I = np.exp(-7.669 * ((r / RE) ** 0.25 - 1))
    cdf = np.cumsum(I * r); cdf /= cdf[-1]
    return np.interp(rng.random(n), cdf, r)


def positions(a, th0, t, k, omega=lambda a: 1.0 / np.maximum(a, 0.2)):
    e = ecc(a); b = a * (1 - e)
    th = th0 + omega(a) * t
    x, y = a * np.cos(th), b * np.sin(th)
    phi = k * a
    return x * np.cos(phi) - y * np.sin(phi), x * np.sin(phi) + y * np.cos(phi)


def m2(x, y, edges):
    r = np.hypot(x, y); ph = np.arctan2(y, x); out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = (r >= lo) & (r < hi)
        A = np.exp(-2j * ph[s]).mean()
        out.append((0.5 * (lo + hi), abs(A), -np.angle(A) / 2, s.sum()))
    o = np.array(out)
    o[:, 2] = np.unwrap(o[:, 2] * 2) / 2
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="galaxy_density_wave.png")
    ap.add_argument("--seed", type=int, default=0)
    a_ = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    rng = np.random.default_rng(a_.seed)
    n = 200000
    a = sample_disc(rng, n); th0 = rng.uniform(0, 2 * np.pi, len(a))
    K = 1.2

    # 1 disc radii follow the exponential disc: N(<R) = 1 - (1 + R/RD) exp(-R/RD) (renormalised to R < RMAX)
    s = np.sort(a); F = lambda r: 1 - (1 + r / RD) * np.exp(-r / RD)
    ks = np.abs(np.arange(1, len(s) + 1) / len(s) - F(s) / F(RMAX)).max()
    check(1, "exponential disc", ks < 0.01, f"{len(a)} disc stars, KS distance {ks:.4f} to the Freeman disc's enclosed-count curve")

    # 2 bulge holds half its light inside R_e
    rb = sample_bulge(rng, 40000)
    half = (rb < RE).mean()
    check(2, "de Vaucouleurs bulge", abs(half - 0.5) < 0.03, f"{half:.3f} of bulge stars inside R_e = {RE} (the law's half-light radius, cut at {RMAX})")

    edges = np.linspace(0.4, 2.6, 12)
    # 3 aligned ellipses make a bar, tilted ones a spiral with phase slope k
    xb, yb = positions(a, th0, 0, 0.0); ob = m2(xb, yb, edges)
    xs, ys = positions(a, th0, 0, K); os_ = m2(xs, ys, edges)
    sb, ss = np.polyfit(ob[:, 0], ob[:, 2], 1)[0], np.polyfit(os_[:, 0], os_[:, 2], 1)[0]
    pitch = np.degrees(np.arctan(1 / (ss * 1.5)))
    check(3, "bar vs spiral", abs(sb) < 0.02 and abs(ss - K) < 0.15 * K and ob[:, 1].mean() > 0.15,
          f"two-arm amplitude {ob[:, 1].mean():.2f} with every ellipse aligned (phase slope {sb:+.3f}: a bar); tilt {K} per unit radius gives slope "
          f"{ss:.3f} (pitch angle {pitch:.0f} deg at R = 1.5)")

    # 4 circles carry no pattern
    xc, yc = positions(a, th0, 0, K) if False else (a * np.cos(th0), a * np.sin(th0))
    oc = m2(xc, yc, edges); noise = 1 / np.sqrt(oc[:, 3].min())
    check(4, "circles", oc[:, 1].max() < 4 * noise, f"stars on circles: largest two-arm amplitude {oc[:, 1].max():.4f} (sampling noise ~{noise:.4f})")

    # 5 density wave: the arms stay while the stars lap them many times
    T = 50.0
    xt, yt = positions(a, th0, T, K); ot = m2(xt, yt, edges)
    st = np.polyfit(ot[:, 0], ot[:, 2], 1)[0]
    laps_in, laps_out = T / 0.5 / (2 * np.pi), T / 2.5 / (2 * np.pi)
    check(5, "no winding", abs(st - ss) < 0.02 and abs(ot[:, 1].mean() - os_[:, 1].mean()) < 0.02,
          f"after t = {T}, stars at R 0.5 did {laps_in:.0f} laps and at R 2.5 did {laps_out:.0f}; arm slope {ss:.3f} -> {st:.3f}, amplitude "
          f"{os_[:, 1].mean():.3f} -> {ot[:, 1].mean():.3f}")

    # 6 material arms painted on circles wind up
    rm = a; phm = K * rm + np.where(rng.random(len(rm)) < 0.5, 0, np.pi) + rng.normal(0, 0.35, len(rm))
    pitches = []
    for tt in (0.0, 2.0, 6.0):
        ang = phm - tt / np.maximum(rm, 0.2)             # rotating so the arms trail
        om = m2(rm * np.cos(ang), rm * np.sin(ang), edges)
        sl = np.interp(1.5, om[:-1, 0] + np.diff(om[:, 0]) / 2, np.diff(om[:, 2]) / np.diff(om[:, 0]))
        pitches.append(np.degrees(np.arctan(1 / abs(sl * 1.5))))
    check(6, "material arms wind", pitches[0] > pitches[1] > pitches[2] and pitches[2] < 0.5 * pitches[0],
          f"stars painted on the same spiral and moved on circles: pitch at R = 1.5 is {pitches[0]:.0f} / {pitches[1]:.0f} / {pitches[2]:.0f} deg at t = 0 / 2 / 6")

    # 7 arms fade where the orbits turn round
    outer = m2(xs, ys, np.array([3.2, 3.9]))[0, 1]
    check(7, "rim", outer < 0.5 * os_[:, 1].mean(), f"two-arm amplitude {outer:.3f} at R 3.2-3.9, where the ellipses have become circles, vs {os_[:, 1].mean():.2f} in the disc")

    # 8 the disc's surface brightness falls as exp(-R / R_D)
    r = np.hypot(xs, ys); rb_e = np.linspace(1.0, 3.0, 9)
    cnt, _ = np.histogram(r, rb_e); area = np.pi * np.diff(rb_e ** 2)
    sl = np.polyfit(0.5 * (rb_e[1:] + rb_e[:-1]), np.log(cnt / area), 1)[0]
    check(8, "disc profile", abs(-1 / sl - RD) < 0.25 * RD,
          f"star density in R 1-3 falls with scale length {-1 / sl:.2f} (R_D = {RD}); ellipses move stars inward or out by up to e a, so it is not exact")

    # 9 more tilt, tighter arms
    sl2 = []
    for k in (0.6, 1.2, 2.4):
        o = m2(*positions(a, th0, 0, k), edges); sl2.append(np.polyfit(o[:, 0], o[:, 2], 1)[0])
    check(9, "tilt sets pitch", sl2[0] < sl2[1] < sl2[2] and all(abs(s_ / k - 1) < 0.3 for s_, k in zip(sl2, (0.6, 1.2, 2.4))),
          "phase slope for tilt 0.6 / 1.2 / 2.4: " + " / ".join(f"{s_:.3f}" for s_ in sl2)
          + f" ({sl2[0] / 0.6 - 1:+.0%} / {sl2[1] / 1.2 - 1:+.0%} / {sl2[2] / 2.4 - 1:+.0%} off k: a radial bin mixes the ends of small ellipses "
          f"with the sides of larger, more turned ones)")

    # 10 render: additive point splats, bulge + disc + bright young stars in the arms
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    S = 520; img = np.zeros((S, S, 3))
    def splat(x, y, col, w):
        ix = ((x / 6.4 + 0.5) * S).astype(int); iy = ((y / 6.4 + 0.5) * S).astype(int)
        ok = (ix >= 0) & (ix < S) & (iy >= 0) & (iy < S)
        for c in range(3):
            np.add.at(img[..., c], (iy[ok], ix[ok]), w * col[c])
    xg, yg = positions(a, th0, 10.0, K)
    splat(xg, yg, (0.75, 0.82, 1.0), 1.0)
    ab = rb; tb = rng.uniform(0, 2 * np.pi, len(ab))
    splat(ab * np.cos(tb), ab * np.sin(tb) * 0.9, (1.0, 0.85, 0.6), 1.2)
    young = rng.random(len(a)) < 0.04
    xy_ = positions(a[young], th0[young], 10.0, K)
    dens, _, _ = np.histogram2d(yg, xg, bins=96, range=[[-3.2, 3.2], [-3.2, 3.2]])
    jy = np.clip(((xy_[1] + 3.2) / 6.4 * 96).astype(int), 0, 95); jx = np.clip(((xy_[0] + 3.2) / 6.4 * 96).astype(int), 0, 95)
    hot = dens[jy, jx] > np.percentile(dens[dens > 0], 70)
    splat(xy_[0][hot], xy_[1][hot], (1.0, 0.45, 0.7), 6.0)
    from numpy.fft import fft2, ifft2, fftfreq
    f = fftfreq(S); g = np.exp(-(f[:, None] ** 2 + f[None] ** 2) * (2 * np.pi * 1.2) ** 2 / 2)
    blur = np.stack([ifft2(fft2(img[..., c]) * g).real for c in range(3)], -1)
    tone = 1 - np.exp(-blur / np.percentile(blur, 99.5) * 1.5)
    fig = plt.figure(figsize=(11.2, 6.2), dpi=100, facecolor="#05060a")
    ax = fig.add_axes([0.01, 0.02, 0.55, 0.92]); ax.imshow(np.clip(tone, 0, 1), origin="lower"); ax.set_axis_off()
    ax.set_title("tilted elliptical orbits: 200k disc stars, bulge, young stars where orbits crowd", color="#ccd", fontsize=9)
    ax = fig.add_axes([0.6, 0.55, 0.18, 0.36]); ax.set_aspect("equal"); ax.set_axis_off(); ax.set_facecolor("#05060a")
    tt = np.linspace(0, 2 * np.pi, 120)
    for aa in np.linspace(0.3, 3.0, 22):
        e = ecc(np.array([aa]))[0]; px, py = aa * np.cos(tt), aa * (1 - e) * np.sin(tt); p = K * aa
        ax.plot(px * np.cos(p) - py * np.sin(p), px * np.sin(p) + py * np.cos(p), color="#8fb3ff", lw=0.6)
    ax.set_title("the orbits (every 0.13 in a)", color="#ccd", fontsize=8)
    ax = fig.add_axes([0.8, 0.55, 0.18, 0.36]); ax.set_aspect("equal"); ax.set_axis_off()
    ax.hist2d(xb, yb, bins=120, range=[[-3, 3], [-3, 3]], cmap="bone"); ax.set_title("no tilt: a bar", color="#ccd", fontsize=8)
    ax = fig.add_axes([0.63, 0.09, 0.34, 0.33], facecolor="#05060a")
    ax.plot(os_[:, 0], os_[:, 2], "o-", color="#8fb3ff", label="density wave, t = 0")
    ax.plot(ot[:, 0], ot[:, 2], "s--", color="#ffb35c", label=f"density wave, t = {T:.0f}")
    ax.set_xlabel("radius", color="#aab", fontsize=7); ax.set_ylabel("arm phase (rad)", color="#aab", fontsize=7)
    ax.tick_params(colors="#aab", labelsize=6); ax.legend(fontsize=7, frameon=False, labelcolor="#ccd")
    for sp_ in ax.spines.values(): sp_.set_color("#445")
    ax.set_title("arm position vs radius: the pattern never winds", color="#ccd", fontsize=8, loc="left")
    fig.savefig(a_.out, facecolor=fig.get_facecolor()); plt.close(fig)
    im = np.asarray(Image.open(a_.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a_.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
