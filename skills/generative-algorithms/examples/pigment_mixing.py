"""Paint-like colour mixing: Kubelka-Munk instead of RGB averaging (blue + yellow = green, not grey).

Opaque Kubelka-Munk (per channel here, a coarse stand-in for per wavelength):
    K/S = (1 - R)^2 / (2 R)          R = 1 + K/S - sqrt((K/S)^2 + 2 K/S)
    mixture: K/S adds up weighted by concentration (single-constant model)
Mixbox-style latent (Sochorova and Jamriska 2021): encode an RGB colour as concentrations c of a few primaries
(c >= 0, sum 1, best match) plus a residual r = RGB - mix(c); mix latents linearly; decode with mix(c) + r.
Decode(encode(x)) = x exactly, so colours that pigments can't make still survive.

The four primaries are illustrative masstone reflectances chosen by us (blue, magenta, yellow, white), not
measured paint data; the paper uses measured spectra and CIE colour matching, which this file does not.
    python3 pigment_mixing.py --out pigment_mixing.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, colorsys, itertools, sys, time
import numpy as np

PRIM = np.array([[0.03, 0.10, 0.45],    # phthalo-like blue
                 [0.55, 0.03, 0.25],    # quinacridone-like magenta
                 [0.90, 0.75, 0.03],    # hansa-like yellow
                 [0.95, 0.95, 0.95]])   # titanium-like white   (linear reflectance per channel)


def ks(R):
    R = np.clip(R, 1e-6, 1.0)
    return (1 - R) ** 2 / (2 * R)


def refl(KS):
    return 1 + KS - np.sqrt(KS * KS + 2 * KS)


def km_mix(colors, weights):
    w = np.asarray(weights, float); w = w / w.sum()
    return refl(np.tensordot(w, ks(np.asarray(colors, float)), 1))


def mix_c(C):
    """Concentrations (..., 4) of the primaries -> linear RGB."""
    return refl(C @ ks(PRIM))


# a fine grid on the 4-simplex for the encoder's starting guess
_G = np.array([c for c in itertools.product(range(41), repeat=3) if sum(c) <= 40], float)
GRID = np.c_[_G, 40 - _G.sum(1)] / 40
GRID_RGB = mix_c(GRID)


def proj_simplex(v):
    u = np.sort(v, axis=-1)[..., ::-1]
    css = np.cumsum(u, -1) - 1
    k = np.arange(1, v.shape[-1] + 1)
    rho = (u - css / k > 0).sum(-1, keepdims=True)
    theta = np.take_along_axis(css, rho - 1, -1) / rho
    return np.maximum(v - theta, 0)


def encode(rgb, iters=60):
    rgb = np.atleast_2d(np.asarray(rgb, float))
    if len(rgb) > 2000:                        # keep the grid search's memory small
        parts = [encode(rgb[i:i + 2000], iters) for i in range(0, len(rgb), 2000)]
        return np.vstack([p[0] for p in parts]), np.vstack([p[1] for p in parts])
    d = ((rgb[:, None, :] - GRID_RGB[None]) ** 2).sum(-1)
    C = GRID[np.argmin(d, 1)].copy()
    loss = ((mix_c(C) - rgb) ** 2).sum(1)
    lam = np.full(len(C), 1e-3)
    E = np.array([[1, 0, 0, -1], [0, 1, 0, -1], [0, 0, 1, -1]], float)        # moves that keep sum(c) = 1
    for _ in range(iters):                      # damped Gauss-Newton (Levenberg-Marquardt) on the simplex
        f = mix_c(C) - rgb
        J = np.stack([(mix_c(C + 1e-7 * E[k]) - mix_c(C)) / 1e-7 for k in range(3)], -1)      # (n, 3, 3)
        A = np.einsum("nji,njk->nik", J, J) + lam[:, None, None] * np.eye(3)
        dx = -np.linalg.solve(A, np.einsum("nji,nj->ni", J, f)[..., None])[..., 0]
        Cn = proj_simplex(C + dx @ E)
        ln = ((mix_c(Cn) - rgb) ** 2).sum(1)
        ok = ln < loss
        C[ok], loss[ok] = Cn[ok], ln[ok]
        lam = np.clip(np.where(ok, lam / 3, lam * 4), 1e-9, 1e6)
    return C, rgb - mix_c(C)


def decode(C, r):
    return mix_c(C) + r


def kmerp(a, b, t):
    ca, ra = encode(a); cb, rb = encode(b)
    t = np.asarray(t, float)[:, None]
    return decode((1 - t) * ca + t * cb, (1 - t) * ra + t * rb)


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def hue_sat(lin):
    s = to_srgb(lin)
    h, _, v = colorsys.rgb_to_hsv(*s)
    sat = colorsys.rgb_to_hsv(*s)[1]
    return h * 360, sat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="pigment_mixing.png")
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    # 1 the two KM formulas invert each other
    R = np.linspace(0.001, 1.0, 10000)
    e1 = np.abs(refl(ks(R)) - R).max()
    check(1, "K/S <-> R", e1 < 1e-9, f"R -> K/S -> R over 0.001..1: max error {e1:.1e}")

    # 2 monotone, R(0) = 1
    KS = np.linspace(0, 50, 5001)
    Rk = refl(KS)
    check(2, "monotone", Rk[0] == 1.0 and np.all(np.diff(Rk) < 0), f"R(0) = {Rk[0]}, R falls steadily to {Rk[-1]:.4f} at K/S 50")

    blue, yel = PRIM[0], PRIM[2]
    # 3 blue + yellow
    km = km_mix([blue, yel], [1, 1])
    lin = 0.5 * (blue + yel)
    hk, sk = hue_sat(km); hl, sl = hue_sat(lin)
    check(3, "blue + yellow", 90 < hk < 160 and sk > 0.4 and sl < 0.4,
          f"50/50: Kubelka-Munk {km.round(3)} hue {hk:.0f} deg, saturation {sk:.2f} (green); RGB average {lin.round(3)} hue {hl:.0f}, saturation {sl:.2f} (greyish)")

    # 4 tinting strength: a little strong pigment darkens white far more than averaging says
    white = PRIM[3]
    lum = lambda c: c @ [0.2126, 0.7152, 0.0722]
    k10 = km_mix([blue, white], [0.1, 0.9]); l10 = 0.1 * blue + 0.9 * white
    check(4, "tinting strength", lum(k10) < lum(l10) - 0.1,
          f"10% blue in white: luminance {lum(k10):.3f} (Kubelka-Munk) vs {lum(l10):.3f} (averaging)")

    # 5 mixing is associative in K/S: (a + b) then + c equals the three-way mix
    mag = PRIM[1]
    ab = km_mix([blue, yel], [0.3, 0.2])
    three = km_mix([blue, yel, mag], [0.3, 0.2, 0.5])
    two_step = km_mix([ab, mag], [0.5, 0.5])
    check(5, "associative", np.abs(three - two_step).max() < 1e-12,
          f"blue 0.3 + yellow 0.2 + magenta 0.5 at once vs in two steps: {np.abs(three - two_step).max():.1e}")

    # 6 latent round trip is exact, concentrations valid
    rng = np.random.default_rng(1)
    X = rng.uniform(0, 1, (600, 3))
    C, r = encode(X)
    e6 = np.abs(decode(C, r) - X).max()
    check(6, "latent round trip", e6 < 1e-12 and C.min() >= 0 and np.abs(C.sum(1) - 1).max() < 1e-12,
          f"600 random colours: decode(encode(x)) error {e6:.1e}; concentrations >= 0 and sum to 1")

    # 7 kmerp endpoints exact
    t = np.linspace(0, 1, 11)
    path = kmerp(blue, yel, t)
    check(7, "endpoints", np.abs(path[0] - blue).max() < 1e-12 and np.abs(path[-1] - yel).max() < 1e-12,
          f"kmerp(blue, yellow, 0) and (..., 1) give the inputs back to {max(np.abs(path[0] - blue).max(), np.abs(path[-1] - yel).max()):.1e}")

    # 8 the path goes through green, the RGB path never does
    hp = [hue_sat(p) for p in path[1:-1]]
    lp = [hue_sat((1 - s) * blue + s * yel) for s in t[1:-1]]
    green_km = sum(90 < h < 160 and s > 0.3 for h, s in hp)
    green_lin = sum(90 < h < 160 and s > 0.3 for h, s in lp)
    check(8, "path through green", green_km >= 3 and green_lin == 0,
          f"9 inner steps blue -> yellow: {green_km} saturated greens in latent mixing, {green_lin} with RGB lerp; hues {', '.join(f'{h:.0f}' for h, _ in hp)}")

    # 9 gamut: what the four pigments can make has ~0 residual; bright greens and reds need it
    rn = np.linalg.norm(r, axis=1)
    inside = (rn < 0.01).mean()
    pure = {nm: np.linalg.norm(encode(np.array(v))[1]) for nm, v in (("pure green", [0, 1, 0]), ("pure red", [1, 0, 0]), ("mid grey", [0.2, 0.2, 0.2]))}
    Cg = rng.dirichlet(np.ones(4), 300)
    _, rg = encode(mix_c(Cg))
    check(9, "pigment gamut", np.linalg.norm(rg, axis=1).max() < 1e-3 and pure["pure green"] > 0.1,
          f"300 colours made from the pigments come back with residual <= {np.linalg.norm(rg, axis=1).max():.1e}; "
          f"{inside:.0%} of random RGB colours are paintable (residual < 0.01); residual of pure green {pure['pure green']:.2f}, "
          f"pure red {pure['pure red']:.2f}, mid grey {pure['mid grey']:.3f}")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.2, 7.6), dpi=100, facecolor="#0f0f12")
    pairs = [("blue", blue, "yellow", yel), ("blue", blue, "magenta", mag), ("magenta", mag, "yellow", yel), ("blue", blue, "white", white)]
    ts = np.linspace(0, 1, 24)
    ax = fig.add_axes([0.03, 0.42, 0.45, 0.52]); ax.set_axis_off()
    for i_, (n1, c1, n2, c2) in enumerate(pairs):
        lin_ = np.array([(1 - s) * c1 + s * c2 for s in ts])
        kmp = kmerp(c1, c2, ts)
        ax.imshow(to_srgb(lin_)[None], extent=[0, 24, 8 - 2 * i_ - 0.95, 8 - 2 * i_ - 0.05])
        ax.imshow(to_srgb(kmp)[None], extent=[0, 24, 8 - 2 * i_ - 1.9, 8 - 2 * i_ - 1.0])
        ax.text(-0.3, 8 - 2 * i_ - 0.5, f"{n1}-{n2} RGB", color="#aaa", fontsize=7, ha="right", va="center")
        ax.text(-0.3, 8 - 2 * i_ - 1.45, "pigment", color="#ddd", fontsize=7, ha="right", va="center")
    ax.set_xlim(-6, 24); ax.set_ylim(-0.2, 8)
    ax.set_title("RGB lerp (upper) vs Mixbox-style pigment mixing (lower)", color="#ddd", fontsize=9)

    # strokes painting: overlapping translucent brush dabs, mixed in pigment space vs RGB
    rs = np.random.default_rng(4)
    Hh, Ww = 220, 300
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    canvas_km = np.ones((Hh, Ww, 3)) * 0.92
    canvas_rgb = canvas_km.copy()
    c0, r0 = encode(canvas_km[0, 0])
    Ccan, rcan = np.repeat(c0, Hh * Ww, 0), np.repeat(r0, Hh * Ww, 0)
    for k in range(70):
        col = PRIM[rs.integers(3)]
        cx, cy = rs.uniform(0, Ww), rs.uniform(0, Hh)
        ang = rs.uniform(0, np.pi); L = rs.uniform(30, 90); wdt = rs.uniform(6, 14)
        u = (xx - cx) * np.cos(ang) + (yy - cy) * np.sin(ang)
        v = -(xx - cx) * np.sin(ang) + (yy - cy) * np.cos(ang)
        m = (0.55 * np.exp(-(u / L) ** 4 - (v / wdt) ** 2)).reshape(-1)
        cc, rr = encode(col)
        Ccan = (1 - m[:, None]) * Ccan + m[:, None] * cc
        rcan = (1 - m[:, None]) * rcan + m[:, None] * rr
        canvas_rgb = (1 - m.reshape(Hh, Ww)[..., None]) * canvas_rgb + m.reshape(Hh, Ww)[..., None] * col
    canvas_km = decode(Ccan, rcan).reshape(Hh, Ww, 3)
    ax = fig.add_axes([0.52, 0.52, 0.22, 0.42]); ax.imshow(to_srgb(canvas_rgb)); ax.set_axis_off()
    ax.set_title("70 dabs mixed in RGB", color="#ddd", fontsize=8.5)
    ax = fig.add_axes([0.76, 0.52, 0.22, 0.42]); ax.imshow(to_srgb(canvas_km)); ax.set_axis_off()
    ax.set_title("same dabs mixed as pigment", color="#ddd", fontsize=8.5)

    # gamut: residual size over a slice of the RGB cube
    ax = fig.add_axes([0.06, 0.06, 0.3, 0.3], facecolor="#0f0f12")
    gx = np.linspace(0, 1, 60)
    Sg = np.array([[gr, gg, 0.15] for gg in gx for gr in gx])
    _, rS = encode(Sg, iters=40)
    im_ = ax.imshow(np.linalg.norm(rS, axis=1).reshape(60, 60), origin="lower", extent=[0, 1, 0, 1], cmap="magma")
    ax.set_xlabel("R (B = 0.15)", color="#aaa", fontsize=7); ax.set_ylabel("G", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=6)
    ax.set_title("residual |r|: dark = paintable with the 4 pigments", color="#ddd", fontsize=8)
    fig.colorbar(im_, ax=ax, fraction=0.045).ax.tick_params(colors="#aaa", labelsize=6)
    ax = fig.add_axes([0.5, 0.08, 0.46, 0.3], facecolor="#0f0f12")
    ax.plot(KS, Rk, color="#ff9e4a")
    ax.set_xscale("log"); ax.set_xlim(0.01, 50)
    ax.set_xlabel("K/S", color="#aaa", fontsize=7); ax.set_ylabel("R (opaque layer)", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=6)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.set_title("R = 1 + K/S - sqrt((K/S)^2 + 2 K/S)", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
