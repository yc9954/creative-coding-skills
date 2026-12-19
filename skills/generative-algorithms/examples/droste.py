#!/usr/bin/env python3
"""Droste effect: a picture that contains itself, straight (nested frames) and twisted into a spiral as in
Escher's Print Gallery.

The Leiden "Escher and the Droste effect" project (de Smit and Lenstra; Bridges 2005 paper) explains it with
the complex exponential: a Droste picture with scaling factor s, pulled back over exp, becomes doubly
periodic, with horizontal period ln s (one zoom) and vertical period 2 pi (one turn). Choose a different
period of that lattice, the diagonal ln s + 2 pi i, to be "one turn" instead and roll the strip back up:
going once round the centre now zooms in by s, and the picture spirals.

Pixel recipe (pull back, our derivation from that description):
    w = log z_out;   w_in = w * (ln s + 2 pi i) / (2 pi i);   colour = picture(exp(w_in))
where picture(z) = picture(s z) for all z. The twisted picture is again self-similar, now under a zoom by
exp(4 pi^2 ln s / (ln^2 s + 4 pi^2)) combined with a turn by 2 pi ln^2 s / (ln^2 s + 4 pi^2): for s = 256
(Escher's sketches) that is 22.58 and 157.6 degrees, for s = 227 it is 22.4 and 153.8 degrees, against the
paper's "a rotation of 154 degrees and a scaling of about 22" for its twisted cruise-ship picture.

  python3 droste.py --out droste.png
  python3 droste.py --single spiral.png --s 4 --size 900
  python3 droste.py --selftest             # 11 checks

Written from those pages; no code or pictures copied (the picture here is procedural).
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)
TAU = 2 * math.pi


# ---------------------------------------------------------------- maps
def twist_factor(s):
    return complex(math.log(s), TAU) / complex(0, TAU)


def twisted_similarity(s):
    """Zoom and turn (radians) under which the twisted picture repeats (our derivation)."""
    L = math.log(s)
    d = L * L + 4 * math.pi ** 2
    return math.exp(4 * math.pi ** 2 * L / d), TAU * L * L / d


def pull_back(z_out, s):
    """Output points -> source points for the twisted Droste map."""
    w = np.log(z_out)
    return np.exp(w * twist_factor(s))


def spiral_pitch(s):
    """Angle between a source ray's image and the radial direction (our derivation): atan(ln s / 2 pi)."""
    return math.atan(math.log(s) / TAU)


# ---------------------------------------------------------------- pictures
def smooth_test(z, s):
    """A smooth function with h(s z) = h(z), for exact numerical checks."""
    return np.cos(TAU * np.log(np.abs(z)) / math.log(s)) + 0.5 * np.sin(3 * np.angle(z)) + 0.3 * np.cos(5 * np.angle(z) + TAU * np.log(np.abs(z)) / math.log(s))


def picture(z, s):
    """Procedural 'picture in a picture': nested square frames with tiles between them. Uses only
    frac(log_s max(|x|, |y|)) and the angle, so picture(s z) = picture(z)."""
    x, y = z.real, z.imag
    r = np.maximum(np.abs(x), np.abs(y))
    u = np.mod(np.log(np.maximum(r, 1e-300)) / math.log(s), 1.0)
    ang = np.arctan2(y, x)
    tiles = (np.floor(ang / TAU * 24) + np.floor(u * 6)) % 2
    a = np.array((230, 120, 80), float)
    b = np.array((60, 120, 200), float)
    base = a[None] * (1 - u[..., None]) + b[None] * u[..., None]
    base = np.where(tiles[..., None] == 0, base, base * 0.55)
    frame = (u > 0.86)
    gold = np.array((235, 205, 120), float) * (0.75 + 0.25 * np.cos(u * 40)[..., None])
    rgb = np.where(frame[..., None], gold, base)
    inner = (u > 0.84) & (u <= 0.86)
    rgb = np.where(inner[..., None], np.array((20, 20, 26), float), rgb)
    return rgb


def grid(size, half):
    xs = np.linspace(-half, half, size)
    X, Y = np.meshgrid(xs, -xs)
    return X + 1j * Y


def to_img(rgb):
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def render_straight(size, s, half=1.0, ss=2):
    z = grid(size * ss, half)
    z = np.where(z == 0, 1e-12, z)
    return to_img(picture(z, s)).resize((size, size), Image.LANCZOS)


def render_twisted(size, s, half=1.0, ss=2):
    z = grid(size * ss, half)
    z = np.where(z == 0, 1e-12, z)
    return to_img(picture(pull_back(z, s), s)).resize((size, size), Image.LANCZOS)


def render_log(size, s, ss=2):
    L = math.log(s)
    n = size * ss
    u = np.linspace(-1.5 * L, 1.5 * L, n)
    v = np.linspace(TAU * 0.75, -TAU * 0.75, n)
    U, V = np.meshgrid(u, v)                 # not to scale: 3 ln s across, 1.5 turns (3 pi) up
    return to_img(picture(np.exp(U + 1j * V), s)).resize((size, size), Image.LANCZOS)


def render(out, size=230, s=4.0):
    W, H = 1000, 340
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    zoom, turn = twisted_similarity(s)
    dr.text((20, 14), f"Droste effect: a picture inside itself, scale s = {s:g}; twisted, it repeats every zoom {zoom:.2f} with a turn of {math.degrees(turn):.1f} deg",
            fill=(200, 200, 210))
    im.paste(render_straight(size, s, half=1.0), (20, 40))
    dr.text((20, 284), "straight Droste: frames nest by s", fill=(180, 180, 190))

    img = render_log(size, s)
    d2 = ImageDraw.Draw(img)
    L = math.log(s)
    px = lambda a, b: (size / 2 + a / (3 * L) * size, size / 2 - b / (1.5 * TAU) * size)
    o = px(-L / 2, -TAU / 2)
    d2.line([o, px(L / 2, -TAU / 2)], fill=(255, 255, 255), width=2)
    d2.line([o, px(-L / 2, TAU / 2)], fill=(255, 255, 255), width=2)
    d2.line([o, px(L / 2, TAU / 2)], fill=(255, 80, 80), width=2)
    im.paste(img, (265, 40))
    dr.text((265, 284), "log view: periods ln s, 2 pi; red = new turn", fill=(180, 180, 190))

    im.paste(render_twisted(size, s, half=1.0), (510, 40))
    dr.text((510, 284), "twisted: one turn = one zoom by s", fill=(180, 180, 190))
    im.paste(render_twisted(size, s, half=1.0 / zoom), (755, 40))
    dr.text((755, 284), f"same, zoomed in {zoom:.2f}x and turned", fill=(180, 180, 190))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    rng = np.random.default_rng(0)
    z = np.exp(rng.uniform(-3, 3, 4000) + 1j * rng.uniform(-math.pi, math.pi, 4000))
    s = 4.0
    h0, h1 = smooth_test(z, s), smooth_test(z * s, s)
    p0, p1 = picture(z, s), picture(z * s, s)
    same = float(np.all(np.abs(p0 - p1) < 1e-6, axis=1).mean())
    check("the source picture contains itself: picture(s z) = picture(z)", np.abs(h0 - h1).max() < 1e-12 and same > 0.995,
          f"smooth test function {np.abs(h0 - h1).max():.1e}; procedural picture identical on {same * 100:.1f}% of 4000 points; any misses sit on band edges")

    w = rng.uniform(-4, 4, 2000) + 1j * rng.uniform(-4, 4, 2000)
    e1 = np.abs(smooth_test(np.exp(w + math.log(s)), s) - smooth_test(np.exp(w), s)).max()
    e2 = np.abs(smooth_test(np.exp(w + 2j * math.pi), s) - smooth_test(np.exp(w), s)).max()
    check("pulled back over exp the picture is doubly periodic: ln s across (one zoom), 2 pi up (one turn)",
          e1 < 1e-11 and e2 < 1e-11, f"errors {e1:.1e} and {e2:.1e} (the Leiden paper's horizontal period = natural log of the scaling factor)")

    zt = np.exp(rng.uniform(-2, 2, 4000) + 1j * rng.uniform(-math.pi, math.pi, 4000))
    zoom, turn = twisted_similarity(s)
    a = smooth_test(pull_back(zt, s), s)
    b = smooth_test(pull_back(zt * zoom * np.exp(1j * turn), s), s)
    check("the twisted picture repeats under zoom exp(4 pi^2 L/(L^2 + 4 pi^2)) and turn 2 pi L^2/(L^2 + 4 pi^2), L = ln s",
          np.abs(a - b).max() < 1e-9, f"s = 4: zoom {zoom:.4f}, turn {math.degrees(turn):.2f} deg, worst difference {np.abs(a - b).max():.1e} (our derivation)")

    z256, t256 = twisted_similarity(256)
    z227, t227 = twisted_similarity(227)
    check("Escher's scaling factor 256 twists into zoom 22.58 with a turn of 157.6 degrees",
          abs(z256 - 22.58) < 0.01 and abs(math.degrees(t256) - 157.6) < 0.05, f"{z256:.3f}, {math.degrees(t256):.2f} deg (our derivation)")
    check("scaling about 227 twists into about 22 and 154 degrees, the paper's twisted cruise-ship numbers",
          abs(z227 - 22) < 0.5 and abs(math.degrees(t227) - 154) < 0.5, f"{z227:.2f}, {math.degrees(t227):.1f} deg vs the paper's 'about 22' and '154 degrees'")

    seam = []
    naive = []
    for r in np.exp(rng.uniform(-2, 2, 200)):
        za, zb = r * np.exp(1j * (math.pi - 1e-9)), r * np.exp(1j * (-math.pi + 1e-9))
        seam.append(abs(smooth_test(pull_back(np.array([za]), s), s) - smooth_test(pull_back(np.array([zb]), s), s))[0])
        wrong = lambda q: np.exp(np.log(q) * complex(math.log(s), 0.9 * TAU) / complex(0, TAU))
        naive.append(abs(smooth_test(wrong(np.array([za])), s) - smooth_test(wrong(np.array([zb])), s))[0])
    check("no seam across the negative real axis: one turn round the centre lands on the source's zoom by s",
          max(seam) < 1e-6 and max(naive) > 0.1, f"jump {max(seam):.1e}; with a wrong twist (0.9 of a turn) the jump is {max(naive):.2f}")

    zc = np.exp(rng.uniform(-1, 1, 300) + 1j * rng.uniform(-3, 3, 300))
    hh = 1e-6
    fx = (pull_back(zc + hh, s) - pull_back(zc - hh, s)) / (2 * hh)
    fy = (pull_back(zc + 1j * hh, s) - pull_back(zc - 1j * hh, s)) / (2 * hh)
    cr = np.abs(fy - 1j * fx) / np.abs(fx)
    check("the twist is conformal: small squares stay squares (Cauchy-Riemann)", cr.max() < 1e-6, f"worst |f_y - i f_x| / |f_x| {cr.max():.1e}")

    phi0 = 0.7
    t = np.linspace(-3, 3, 50)
    w_in = t + 1j * phi0
    w_out = w_in / twist_factor(s)
    dw = np.diff(w_out)
    pitch = np.abs(np.angle(dw))
    check("rays of the source become logarithmic spirals at a fixed angle atan(ln s / 2 pi) to the radius",
          np.ptp(pitch) < 1e-12 and abs(pitch[0] - spiral_pitch(s)) < 1e-12,
          f"s = 4: {math.degrees(pitch[0]):.3f} deg = atan(ln 4 / 2 pi); s = 256 gives {math.degrees(spiral_pitch(256)):.2f} deg (our derivation)")

    straight_back = np.exp(np.log(zt) * twist_factor(s) / twist_factor(s))
    check("with the twist undone the map is the identity", np.abs(straight_back - zt).max() < 1e-12, f"{np.abs(straight_back - zt).max():.1e}")

    A = np.asarray(render_twisted(160, s, half=1.0), float)
    B = np.asarray(render_twisted(160, s, half=1.0 / zoom), float)
    rot = Image.fromarray(B.astype(np.uint8)).rotate(math.degrees(turn), resample=Image.BICUBIC)
    Bm = np.asarray(rot, float)
    m = slice(40, 120)
    diff = float(np.abs(A[m, m] - Bm[m, m]).mean())
    Bw = np.asarray(Image.fromarray(B.astype(np.uint8)).rotate(-math.degrees(turn), resample=Image.BICUBIC), float)
    wrong = float(np.abs(A[m, m] - Bw[m, m]).mean())
    check("the rendered twisted picture, zoomed by that factor and turned back, matches itself",
          diff < 8 and wrong > 4 * diff, f"mean pixel difference {diff:.1f} / 255 in the central 80 x 80 (resampling blur); turned the wrong way {wrong:.1f}")

    a1 = np.asarray(render(f"{tmp}/dr_a.png"), float)
    b1 = np.asarray(render(f"{tmp}/dr_b.png"), float)
    sd = float(a1.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(a1, b1) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="droste.png")
    ap.add_argument("--single", help="write one large twisted Droste picture here")
    ap.add_argument("--s", type=float, default=4.0, help="scaling factor of the picture inside itself")
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.single:
        render_twisted(a.size, a.s).save(a.single)
        print(f"wrote {a.single}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
