#!/usr/bin/env python3
"""Domain colouring: paint the complex plane by the value of a complex function.

For each point z, colour by w = f(z): the argument (phase) of w picks the hue on a colour wheel and the
modulus |w| picks the lightness (Wikipedia, "Domain coloring", a name Frank Farris coined). The page's
standard scheme uses HSL at full saturation: 0 is black, infinity white, 1 green and -1 magenta, with the
sixth roots of unity going green, cyan, blue, magenta, red, yellow. A good lightness function is
continuous, increasing, and makes 1/f as light as f is dark: here L = (2/pi) atan |w|, so L(1/w) = 1 - L(w)
(the same as projecting onto the Riemann sphere and reading the height).

What the picture shows:
  - Zeros and poles: going once round a point, the hue cycles (zeros minus poles) times (the argument
    principle): a double zero shows the wheel twice, a pole shows it backwards.
  - Bands: repeat the lightness every doubling of |w| (log2 |w| mod 1) and every 1/n turn of the phase to
    draw level lines; for an analytic f the two families cross at right angles (Cauchy-Riemann).
  - HSL is not perceptually even: yellow, cyan and magenta read as bright streaks. An OKLab hue circle at
    fixed lightness and chroma removes them (the page suggests Lab-type spaces for this).

  python3 domain_coloring.py --out domain_coloring.png
  python3 domain_coloring.py --f "(z**3 - 1) / (z**2 + 1j)" --single f.png --size 800 --scheme oklab
  python3 domain_coloring.py --selftest                     # 11 checks

Written from Wikipedia's "Domain coloring" and "Argument principle" pages; no code copied.
"""
import argparse
import colorsys
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- colour maps
def lightness(w):
    """(2/pi) atan |w|: 0 at 0, 1/2 on |w| = 1, 1 at infinity, and L(1/w) = 1 - L(w)."""
    return 2 / math.pi * np.arctan(np.abs(w))


def hue_of(w, offset_deg=120.0):
    """Hue in [0, 1): arg 0 -> green (120 deg), as on the page."""
    return np.mod(np.angle(w) / (2 * math.pi) + offset_deg / 360.0, 1.0)


def hsl_to_rgb(h, s, l):
    """Vectorised HSL -> RGB (all in [0, 1])."""
    c = (1 - np.abs(2 * l - 1)) * s
    hp = h * 6
    x = c * (1 - np.abs(np.mod(hp, 2) - 1))
    z = np.zeros_like(h)
    k = np.floor(hp).astype(int) % 6
    r = np.choose(k, [c, x, z, z, x, c])
    g = np.choose(k, [x, c, c, x, z, z])
    b = np.choose(k, [z, z, x, c, c, x])
    m = l - c / 2
    return np.stack([r + m, g + m, b + m], -1)


def oklab_to_srgb(L, a, b):
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    lin = np.clip(np.stack([r, g, bb], -1), 0, 1)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)


def color(w, scheme="hsl", bands=0, phase_bands=0):
    h = hue_of(w)
    L = lightness(w)
    shade = np.ones_like(L)
    if bands:
        with np.errstate(divide="ignore"):
            t = np.mod(np.log2(np.maximum(np.abs(w), 1e-300)), 1.0)
        shade *= 0.72 + 0.28 * t
    if phase_bands:
        t = np.mod(np.angle(w) / (2 * math.pi) * phase_bands, 1.0)
        shade *= 0.8 + 0.2 * t
    if scheme == "hsl":
        rgb = hsl_to_rgb(h, np.ones_like(h), L)
    else:
        # OKLab: lightness from L, hue as an angle, chroma shrinking towards black and white
        Lk = 0.12 + 0.82 * L
        C = 0.11 * np.sin(math.pi * L) ** 0.7
        ang = 2 * math.pi * h
        rgb = oklab_to_srgb(Lk, C * np.cos(ang), C * np.sin(ang))
    return np.clip(rgb * shade[..., None], 0, 1)


def luminance(rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([0.2126, 0.7152, 0.0722])


# ---------------------------------------------------------------- plane
def plane(size, centre=0j, width=4.0, ss=1):
    S = size * ss
    y, x = np.mgrid[0:S, 0:S] + 0.5
    return centre + (x / S - 0.5) * width + 1j * (0.5 - y / S) * width


def picture(f, size, centre=0j, width=4.0, scheme="hsl", bands=1, phase_bands=0, ss=2):
    Z = plane(size, centre, width, ss)
    with np.errstate(all="ignore"):
        W = f(Z)
    W = np.where(np.isfinite(W), W, 1e300)
    rgb = color(W, scheme, bands, phase_bands)
    rgb = rgb.reshape(size, ss, size, ss, 3).mean((1, 3))
    return Image.fromarray((rgb * 255).astype(np.uint8))


def winding(f, centre, radius, n=4096):
    t = np.linspace(0, 2 * math.pi, n + 1)
    w = f(centre + radius * np.exp(1j * t))
    d = np.diff(np.unwrap(np.angle(w)))
    return float(d.sum() / (2 * math.pi))


EXAMPLE = lambda z: (z ** 2 - 1) * (z - 2 - 1j) ** 2 / (z ** 2 + 2 + 2j)


def render(out):
    W, H, P = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Domain colouring", fill=(200, 200, 210))
    panels = [picture(EXAMPLE, P, 0j, 6.0, "hsl", bands=1),
              picture(lambda z: z ** 3 - 1, P, 0j, 3.2, "hsl", bands=1, phase_bands=12),
              picture(lambda z: np.exp(1 / z), P, 0j, 1.2, "hsl", bands=1),
              picture(EXAMPLE, P, 0j, 6.0, "oklab", bands=1)]
    labels = ("(z^2-1)(z-2-i)^2 / (z^2+2+2i)", "z^3 - 1 with modulus and phase bands",
              "exp(1/z): essential singularity", "same as 1st, OKLab hue circle")
    for i, (p, s) in enumerate(zip(panels, labels)):
        x = 20 + i * 245
        im.paste(p, (x, 40))
        dr.text((x, 284), s, fill=(200, 200, 210))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    w = (rng.normal(size=1000) + 1j * rng.normal(size=1000)) * np.exp(rng.normal(size=1000) * 2)

    # 1 lightness rule
    sym = float(np.abs(lightness(1 / w) - (1 - lightness(w))).max())
    check("lightness: 0 black, 1 half, infinity white, L(1/w) = 1 - L(w)",
          lightness(np.array([0.0]))[0] == 0 and abs(lightness(np.array([1.0]))[0] - 0.5) < 1e-15
          and lightness(np.array([1e300]))[0] > 0.999999 and sym < 1e-12, f"symmetry error {sym:.1e}")

    # 2 hues of the sixth roots of unity
    roots = np.exp(1j * np.pi / 3 * np.arange(6))
    rgb = hsl_to_rgb(hue_of(roots), np.ones(6), np.full(6, 0.5))
    names = []
    for c in rgb:
        h = colorsys.rgb_to_hsv(*c)[0] * 360
        names.append({0: "red", 60: "yellow", 120: "green", 180: "cyan", 240: "blue", 300: "magenta"}[int(round(h)) % 360])
    check("sixth roots of unity from 1: green, cyan, blue, magenta, red, yellow",
          names == ["green", "cyan", "blue", "magenta", "red", "yellow"], ", ".join(names))

    # 3 argument principle
    f = lambda z: z ** 2 * (z - 1) / (z + 1) ** 3
    cases = [(0j, 0.5, 2), (1 + 0j, 0.5, 1), (-1 + 0j, 0.5, -3), (0j, 3.0, 0), (0.5 + 0j, 0.8, 3)]
    got = [round(winding(f, c, r)) for c, r, _ in cases]
    check("winding of f round a circle = zeros - poles inside (argument principle)",
          got == [z for _, _, z in cases], f"f = z^2 (z - 1) / (z + 1)^3: windings {got} for circles round 0, 1, -1, all, 0 and 1")

    # 4, 5 colour cycles read from the picture
    def cycles(img, f_centre, radius_px, size):
        a = np.asarray(img, float) / 255
        th = np.linspace(0, 2 * math.pi, 720, endpoint=False)
        cx = cy = size / 2
        xs = (cx + radius_px * np.cos(th)).astype(int)
        ys = (cy - radius_px * np.sin(th)).astype(int)
        hs = np.array([colorsys.rgb_to_hsv(*a[y, x])[0] for x, y in zip(xs, ys)])
        d = np.diff(np.unwrap(np.r_[hs, hs[0]] * 2 * math.pi))
        return d.sum() / (2 * math.pi)
    rows, ok = [], True
    for k in (1, 2, 3, -1, -2):
        img = picture(lambda z, k=k: z ** k, 200, 0j, 2.0, bands=0, ss=1)
        c = cycles(img, 0, 50, 200)
        ok &= abs(c - k) < 0.05
        rows.append(f"z^{k}: {c:+.2f}")
    check("the picture's hue goes round k times round a zero of order k, backwards round a pole", ok,
          ", ".join(rows) + " (read back from pixels)")

    # 5 bands count with the order
    counts = []
    for k in (1, 2, 3):
        r = np.linspace(0.02, 0.98, 20000)
        t = np.mod(np.log2(r ** k), 1.0)
        counts.append(int(np.sum(np.diff(t) < -0.5)))
    expect = [int(math.floor(k * math.log2(0.98 / 0.02))) for k in (1, 2, 3)]
    check("modulus bands (every doubling of |f|) come k times as often near a zero of order k",
          all(abs(a - b) <= 1 for a, b in zip(counts, expect)), f"bands from r = 0.02 to 0.98: {counts} (k log2(49) = {expect})")

    # 6 conformal: phase and modulus level lines cross at right angles
    g = lambda z: (z ** 3 - 1) / (z ** 2 + 0.5j)
    z0 = rng.uniform(-2, 2, 500) + 1j * rng.uniform(-2, 2, 500)
    h = 1e-6
    def grads(z):
        def u(z):
            return np.log(np.abs(g(z)))
        def v(z):
            return np.angle(g(z))
        gu = np.stack([(u(z + h) - u(z - h)) / (2 * h), (u(z + 1j * h) - u(z - 1j * h)) / (2 * h)], 1)
        dv_x = np.angle(g(z + h) / g(z - h)) / (2 * h)
        dv_y = np.angle(g(z + 1j * h) / g(z - 1j * h)) / (2 * h)
        gv = np.stack([dv_x, dv_y], 1)
        return gu, gv
    gu, gv = grads(z0)
    cosang = np.abs((gu * gv).sum(1)) / (np.linalg.norm(gu, axis=1) * np.linalg.norm(gv, axis=1))
    ratio = np.linalg.norm(gu, axis=1) / np.linalg.norm(gv, axis=1)
    check("modulus and phase level lines cross at right angles with equal spacing (Cauchy-Riemann)",
          cosang.max() < 1e-4 and np.abs(ratio - 1).max() < 1e-4,
          f"max |cos| between gradients {cosang.max():.1e}, max |ratio - 1| {np.abs(ratio - 1).max():.1e} at 500 points")

    # 7 HSL streaks vs OKLab
    hs = np.linspace(0, 1, 360, endpoint=False)
    hsl = hsl_to_rgb(hs, np.ones(360), np.full(360, 0.5))
    ok_rgb = color(np.exp(2j * math.pi * hs), "oklab")
    Y1, Y2 = luminance(hsl), luminance(ok_rgb)
    check("HSL hues at |w| = 1 vary in brightness (yellow and cyan streaks); the OKLab circle does not",
          (Y1.max() - Y1.min()) > 0.8 and (Y2.max() - Y2.min()) < 0.05,
          f"relative luminance range round the wheel: HSL {Y1.min():.3f}-{Y1.max():.3f}, OKLab {Y2.min():.3f}-{Y2.max():.3f}")

    # 8 1/f flips lightness and hue direction
    img_f = np.asarray(picture(EXAMPLE, 120, 0j, 6.0, bands=0, ss=1), float)
    img_g = np.asarray(picture(lambda z: 1 / EXAMPLE(z), 120, 0j, 6.0, bands=0, ss=1), float)
    lf = img_f.max(-1) / 2 + img_f.min(-1) / 2
    lg = img_g.max(-1) / 2 + img_g.min(-1) / 2
    err = float(np.abs(lf + lg - 255).mean())
    check("1/f is the picture with lightness inverted (Riemann sphere turned over)", err < 1.5,
          f"mean |L(f) + L(1/f) - 1| = {err:.2f} of 255 over 14400 pixels")

    # 9 essential singularity: every hue and every lightness near 0
    Z = plane(400, 0j, 0.08)
    with np.errstate(all="ignore"):
        W = np.exp(1 / Z)
    finite = np.isfinite(W)
    hb = np.histogram(hue_of(W[finite]), 12, (0, 1))[0]
    lb = np.histogram(lightness(W[finite]), 10, (0, 1))[0]
    check("exp(1/z) takes every hue and lightness in any small disc round 0", (hb > 0).all() and (lb > 0).all(),
          f"|z| < 0.04: all 12 hue bins and all 10 lightness bins hit (our measurement)")

    # 10 zeros found from the picture: darkest pixels sit at the zeros
    img = np.asarray(picture(EXAMPLE, 300, 0j, 6.0, bands=0, ss=1), float).sum(-1)
    zs = [1, -1, 2 + 1j]
    ok, mins = True, []
    for z in zs:
        px = int((z.real / 6 + 0.5) * 300)
        py = int((0.5 - z.imag / 6) * 300)
        win = img[py - 6:py + 7, px - 6:px + 7]
        mins.append(float(win.min()) / 3)
        ok &= win.min() < 0.1 * img.mean()
    check("zeros show as black points where expected", ok,
          "darkest pixel within 6 px of 1, -1, 2 + i: " + ", ".join(f"{m:.0f}" for m in mins)
          + f" of 255 (picture mean {img.mean() / 3:.0f})")

    # 11 render
    a = render(f"{tmp}/dc_a.png")
    b = render(f"{tmp}/dc_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


SAFE = {"np": np, "exp": np.exp, "sin": np.sin, "cos": np.cos, "tan": np.tan, "log": np.log, "sqrt": np.sqrt,
        "pi": math.pi, "abs": np.abs, "conj": np.conj, "sinh": np.sinh, "cosh": np.cosh}


def parse(expr):
    """Expressions in z with + - * / ** and the functions in SAFE only."""
    allowed = set("z0123456789.+-*/() j") | set("abcdefghiklmnopqrstuvwxy")
    if not set(expr) <= allowed:
        raise ValueError("unexpected character in --f")
    code = compile(expr, "<f>", "eval")
    for name in code.co_names:
        if name not in SAFE and name != "z":
            raise ValueError(f"unknown name {name!r} in --f")
    return lambda z: eval(code, {"__builtins__": {}}, dict(SAFE, z=z))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="domain_coloring.png")
    ap.add_argument("--f", default="(z**2 - 1) * (z - 2 - 1j)**2 / (z**2 + 2 + 2j)")
    ap.add_argument("--single", help="write one picture of --f here")
    ap.add_argument("--size", type=int, default=600)
    ap.add_argument("--width", type=float, default=6.0, help="width of the view in the complex plane")
    ap.add_argument("--scheme", choices=["hsl", "oklab"], default="hsl")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        picture(parse(a.f), a.size, 0j, a.width, a.scheme, bands=1).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
