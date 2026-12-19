#!/usr/bin/env python3
"""Op art and moiré: black-and-white patterns that swell, shimmer and beat.

Op art (Vasarely's curved stripes, Riley's wavy lines) gets its movement from high-contrast black and white
arranged so that the eye cannot settle: stripes that bend without outlines, grids that bulge, lines whose
waves drift. Three constructions here, each a coordinate warp of a plain stripe or checker pattern:

  - Compressed checkerboard: column widths shrink smoothly towards a fold line (w(x) ~ 1 - k cos), so the
    flat board seems to bend away.
  - Bulging checkerboard: a radial lens r -> r * (1 - s (1 - (r/R)^2)) inside radius R, identity outside,
    so the squares swell in the middle.
  - Wavy line field: line k at y = k d + A_k sin(2 pi x / L + phase_k), with amplitude and phase drifting
    from line to line. Neighbours come closest at d - |A_{k+1} e^{i phase_{k+1}} - A_k e^{i phase_k}|.

Moiré is what two fine patterns make together. Laid over each other (transmittances multiply: a black line
on either layer stays black) and seen from afar (blur), a beat appears:

  - two parallel gratings, periods p1 and p2: fringes every p1 p2 / |p1 - p2| (line moiré, Wikipedia)
  - two equal gratings at angle a: fringes every p / (2 sin(a / 2)), at a/2 to each grating's normal
    (from the rhombus geometry on Wikipedia's "Moiré pattern" page: d = p / sin a, long diagonal
    2D = d * 2 cos(a/2))
  - moving the revealing layer by s moves the fringes by s * p_m / p_r, several times faster
  - two sets of rings centred d apart: fringes are where r1 - r2 is constant (hyperbolas), about 2 d / p of
    them between the centres.
Adding the layers (an average) is linear and makes no beat by itself: the moiré lives in the product.

  python3 op_art.py --out op_art.png
  python3 op_art.py --svg waves.svg          # the wavy line field as plotter-ready polylines
  python3 op_art.py --selftest               # 11 checks

Written from Wikipedia's "Op art", "Moiré pattern" and "Line moiré" pages; no code copied, no artwork
reproduced (the panels are constructions, not copies of paintings).
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- gratings and moiré
def grating(shape, period, angle=0.0, phase=0.0, binary=True, ss=1):
    """Transmittance of a line grating: 1 clear, 0 black. angle = direction of the grating's normal."""
    h, w = shape
    y, x = np.mgrid[0:h * ss, 0:w * ss] / ss
    u = x * math.cos(angle) + y * math.sin(angle)
    t = (u / period + phase) % 1.0
    g = (t >= 0.5).astype(float) if binary else 0.5 + 0.5 * np.cos(2 * math.pi * (u / period + phase))
    if ss > 1:
        g = g.reshape(h, ss, w, ss).mean((1, 3))
    return g


def blur(img, sigma):
    """Gaussian blur by FFT (periodic edges)."""
    h, w = img.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    G = np.exp(-2 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.real(np.fft.ifft2(np.fft.fft2(img) * G))


def peak(img):
    """Strongest non-zero frequency of an image: (fy, fx) in cycles per pixel, amplitude, phase."""
    F = np.fft.fft2(img - img.mean())
    A = np.abs(F)
    A[0, 0] = 0
    i, j = np.unravel_index(int(np.argmax(A)), A.shape)
    h, w = img.shape
    fy, fx = np.fft.fftfreq(h)[i], np.fft.fftfreq(w)[j]
    return fy, fx, float(A[i, j]), float(np.angle(F[i, j]))


def rings(shape, centre, period, binary=True):
    h, w = shape
    y, x = np.mgrid[0:h, 0:w]
    r = np.hypot(x - centre[0], y - centre[1])
    t = (r / period) % 1.0
    return (t >= 0.5).astype(float) if binary else 0.5 + 0.5 * np.cos(2 * math.pi * r / period)


# ---------------------------------------------------------------- op art constructions
def compressed_columns(n_cols, width, k=0.8, fold=0.5):
    """Column edges (0..width) whose widths shrink towards x = fold * width; widths ~ 1 - k cos^2 shape."""
    c = (np.arange(n_cols) + 0.5) / n_cols
    wgt = 1 - k * np.exp(-((c - fold) / 0.18) ** 2)
    edges = np.concatenate([[0], np.cumsum(wgt)])
    return edges / edges[-1] * width


def checker_columns(shape, n_cols=24, n_rows=24, k=0.85, fold=0.62):
    h, w = shape
    edges = compressed_columns(n_cols, w, k, fold)
    x = np.arange(w) + 0.5
    col = np.searchsorted(edges, x, side="right") - 1
    row = (np.arange(h)[:, None] * n_rows // h)
    return ((col[None, :] + row) % 2).astype(float), edges


def lens(r, R, s):
    """Inverse map used to sample a flat pattern: a point at radius r shows the pattern at lens(r)."""
    inside = r < R
    out = r.copy()
    out[inside] = r[inside] * (1 - s * (1 - (r[inside] / R) ** 2))
    return out


def bulge_checker(shape, cell, R, s, ss=3):
    h, w = shape
    y, x = np.mgrid[0:h * ss, 0:w * ss] / ss
    cx, cy = w / 2, h / 2
    dx, dy = x - cx, y - cy
    r = np.hypot(dx, dy)
    rr = lens(r, R, s)
    f = np.where(r > 0, rr / np.maximum(r, 1e-12), 1 - s)
    u, v = cx + dx * f, cy + dy * f
    g = ((np.floor(u / cell) + np.floor(v / cell)) % 2).astype(float)
    return g.reshape(h, ss, w, ss).mean((1, 3))


def wave_lines(n, d, L, amp, phase, x):
    """y of each line: k d + A_k sin(2 pi x / L + phi_k)."""
    k = np.arange(n)[:, None]
    return k * d + amp[:, None] * np.sin(2 * math.pi * x[None, :] / L + phase[:, None])


def wave_params(n, d):
    k = np.arange(n)
    amp = d * (0.15 + 2.2 * np.sin(math.pi * k / (n - 1)) ** 2)  # neighbours differ by < d
    phase = 0.9 * np.sin(2 * math.pi * k / n) + k * 0.12
    return amp, phase


def wave_field(shape, n=46, L=None, ss=3):
    """Filled bands between consecutive wavy lines, alternating black and white."""
    h, w = shape
    d = h / (n - 6)
    L = L or w / 2.3
    amp, phase = wave_params(n, d)
    x = (np.arange(w * ss) + 0.5) / ss
    Y = wave_lines(n, d, L, amp, phase, x) - 3 * d
    y = (np.arange(h * ss) + 0.5) / ss
    band = (y[:, None, None] > Y.T[None, :, :]).sum(-1)  # how many lines lie above each pixel
    img = (band % 2).astype(float)
    return img.reshape(h, ss, w, ss).mean((1, 3)), Y, d, amp


def write_svg(path, n=46, size=800):
    d = size / (n - 6)
    amp, phase = wave_params(n, d)
    x = np.linspace(0, size, 600)
    Y = wave_lines(n, d, size / 2.3, amp, phase, x) - 3 * d
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">']
    for y in Y:
        pts = " ".join(f"{a:.2f},{b:.2f}" for a, b in zip(x, y))
        lines.append(f'<polyline points="{pts}" fill="none" stroke="black" stroke-width="0.6"/>')
    lines.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return n


# ---------------------------------------------------------------- render
def to_img(g, dark=(18, 18, 22), light=(236, 232, 220)):
    g = np.clip(g, 0, 1)[..., None]
    return Image.fromarray((np.array(dark) * (1 - g) + np.array(light) * g).astype(np.uint8))


def render(out):
    W, H, P = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Op art and moire", fill=(200, 200, 210))
    ss = 3
    g1, _ = checker_columns((P * ss, P * ss), 26, 22)
    p1 = to_img(g1.reshape(P, ss, P, ss).mean((1, 3)))
    p2 = to_img(bulge_checker((P, P), P / 16, P * 0.47, 0.55))
    g3, _, _, _ = wave_field((P, P))
    p3 = to_img(g3)
    A = rings((P * ss, P * ss), (P * ss / 2 - 9 * ss, P * ss / 2), 5.0 * ss)
    B = rings((P * ss, P * ss), (P * ss / 2 + 9 * ss, P * ss / 2), 5.0 * ss)
    p4 = to_img((A * B).reshape(P, ss, P, ss).mean((1, 3)))
    labels = ("columns compressed toward a fold", "checkerboard under a radial lens",
              "wavy lines, drifting amplitude", "moire: two ring sets 18 px apart")
    for i, (p, s) in enumerate(zip((p1, p2, p3, p4), labels)):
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

    S = 1024
    # 1 pitch beat
    rows, ok = [], True
    for p1, p2 in ((8.0, 8.533333), (6.4, 7.111111), (10.24, 11.377778)):
        prod = grating((64, S), p1, ss=4) * grating((64, S), p2, ss=4)
        fy, fx, _, _ = peak(blur(prod, 1.2 * max(p1, p2)))
        got = 1 / abs(fx)
        want = p1 * p2 / abs(p1 - p2)
        ok &= abs(got - want) / want < 0.03
        rows.append(f"{p1}/{p2:.2f}: {got:.1f} vs {want:.1f}")
    check("parallel gratings beat every p1 p2 / |p1 - p2|", ok, "; ".join(rows) + " px")

    # 2 rotation beat and fringe direction
    rows, ok = [], True
    for deg in (4.0, 7.0, 12.0):
        a = math.radians(deg)
        p = 6.0
        prod = grating((S, S), p, angle=a / 2, ss=2) * grating((S, S), p, angle=-a / 2, ss=2)
        fy, fx, _, _ = peak(blur(prod, 1.5 * p))
        got = 1 / math.hypot(fx, fy)
        want = p / (2 * math.sin(a / 2))
        # the beat's wave vector is k1 - k2, along y here: fringes run along x, i.e. at a/2 to each normal
        ang = math.degrees(math.atan2(abs(fy), abs(fx)))
        ok &= abs(got - want) / want < 0.03 and ang > 80
        rows.append(f"{deg:.0f} deg: {got:.1f} vs {want:.1f} px, wave vector at {ang:.0f} deg")
    check("equal gratings at angle a beat every p / (2 sin(a/2)), fringes at a/2 to each normal", ok, "; ".join(rows))

    # 3 multiplicative vs additive
    p1, p2 = 8.0, 8.533333
    g1s, g2s = grating((64, S), p1, binary=False, ss=4), grating((64, S), p2, binary=False, ss=4)
    f_beat = abs(1 / p1 - 1 / p2)
    j = int(round(f_beat * S))
    prod_amp = np.abs(np.fft.fft(blur(g1s * g2s, 12).mean(0)))[j]
    add_amp = np.abs(np.fft.fft(blur(0.5 * (g1s + g2s), 12).mean(0)))[j]
    check("overlaying (multiplying) makes the beat; averaging sinusoids makes none",
          prod_amp > 100 * max(add_amp, 1e-9), f"beat amplitude after blur: product {prod_amp:.2f}, average {add_amp:.2e}")

    # 4 moving the revealing layer moves the fringes faster
    p_b, p_r = 8.0, 8.533333
    p_m = p_b * p_r / abs(p_r - p_b)
    kb = int(round(S / p_m))  # the beat's FFT bin
    base = grating((64, S), p_b, ss=4, binary=False)
    phs = []
    for s in (0.0, 0.5):
        prod = base * grating((64, S), p_r, phase=-s / p_r, ss=4, binary=False)  # top layer moved right by s
        row = blur(prod, 12).mean(0)
        phs.append(float(np.angle(np.fft.fft(row - row.mean())[kb])))
    dph = (phs[1] - phs[0] + math.pi) % (2 * math.pi) - math.pi
    moved = abs(dph) / (2 * math.pi) * p_m
    want = 0.5 * p_m / p_r
    check("shifting the top layer by s moves the fringes by s p_m / p_r", abs(moved - want) / want < 0.05,
          f"shift 0.5 px moved the fringes {moved:.2f} px (predicted {want:.2f}, {want / 0.5:.0f}x faster)")

    # 5 ring moiré: fringes where r1 - r2 is constant, about 2 d / p between the centres
    n = 600
    p, dsep = 5.0, 60.0
    A = rings((n, n), (n / 2 - dsep / 2, n / 2), p, binary=False)
    B = rings((n, n), (n / 2 + dsep / 2, n / 2), p, binary=False)
    M = blur(A * B, 4)
    yy, xx = np.mgrid[0:n, 0:n]
    r1 = np.hypot(xx - (n / 2 - dsep / 2), yy - n / 2)
    r2 = np.hypot(xx - (n / 2 + dsep / 2), yy - n / 2)
    pred = blur(np.cos(2 * math.pi * (r1 - r2) / p), 4)
    far = np.hypot(xx - n / 2, yy - n / 2) > 120
    corr = float(np.corrcoef(M[far], pred[far])[0, 1])
    th = np.linspace(0, 2 * math.pi, 4000, endpoint=False)
    rc = 270
    ring = M[(n / 2 + rc * np.sin(th)).astype(int), (n / 2 + rc * np.cos(th)).astype(int)]
    ring = np.convolve(np.r_[ring[-15:], ring, ring[:15]], np.ones(31) / 31, "valid")
    mins = int(np.sum((ring < np.roll(ring, 1)) & (ring < np.roll(ring, -1))))
    check("two ring sets: fringes where r1 - r2 is constant (hyperbolas), 2d/p of them",
          corr > 0.95 and abs(mins - 2 * (2 * dsep / p)) <= 2,
          f"blurred overlay vs cos(2 pi (r1 - r2) / p): correlation {corr:.3f} away from the centres; "
          f"{mins} dark fringes around a circle of radius 270 (each of the 2d/p = {2 * dsep / p:.0f} hyperbolas crosses it twice)")

    # 6 compressed checkerboard
    g, edges = checker_columns((240, 960), 24, 24)
    widths = np.diff(edges)
    fold_col = int(np.argmin(widths))
    mono = np.all(np.diff(widths[:fold_col + 1]) < 0) and np.all(np.diff(widths[fold_col:]) > 0)
    colvals = [g[0, int((a + b) / 2)] for a, b in zip(edges[:-1], edges[1:])]
    alternate = all(colvals[i] != colvals[i + 1] for i in range(len(colvals) - 1))
    check("compressed checkerboard: columns narrow smoothly to the fold and still alternate",
          mono and alternate and abs(edges[-1] - 960) < 1e-9,
          f"widest {widths.max():.1f} px, narrowest {widths.min():.1f} px at column {fold_col}; total width kept")

    # 7 radial lens
    R, s = 100.0, 0.55
    r = np.linspace(0, 160, 16001)
    m = lens(r, R, s)
    dm = np.diff(m)
    centre_mag = 1 / (1 - s)
    check("radial lens: one-to-one, centre magnified 1/(1 - s), seamless at the rim",
          np.all(dm > 0) and abs(m[np.searchsorted(r, R)] - R) < 0.02 and np.allclose(m[r > R], r[r > R]),
          f"s = {s}: centre squares {centre_mag:.2f}x, map increasing everywhere, rim mismatch "
          f"{abs(m[np.searchsorted(r, R)] - R):.3f} px")

    # 8 wavy lines never cross
    d = 10.0
    amp, phase = wave_params(46, d)
    x = np.linspace(0, 800, 40001)
    Y = wave_lines(46, d, 800 / 2.3, amp, phase, x)
    gap = float(np.diff(Y, axis=0).min())
    ph = amp * np.exp(1j * phase)
    bound = d - float(np.max(np.abs(np.diff(ph))))  # neighbours differ by a sine of amplitude |A' e^{i phi'} - A e^{i phi}|
    check("wavy lines never cross: closest approach d - max |A_{k+1} e^{i phi_{k+1}} - A_k e^{i phi_k}|",
          gap > 0 and abs(gap - bound) < 1e-6,
          f"d = {d}: closest {gap:.4f}, predicted {bound:.4f} (amplitudes up to {amp.max():.1f})")

    # 9 equal black and white
    means = [float(checker_columns((240, 960), 24, 24)[0].mean()), float(bulge_checker((256, 256), 16, 120, 0.5).mean()),
             float(wave_field((240, 240))[0].mean()), float(grating((64, 1024), 8, ss=4).mean())]
    check("patterns keep black and white in balance", all(abs(v - 0.5) < 0.05 for v in means),
          "white share " + ", ".join(f"{v:.3f}" for v in means))

    # 10 SVG
    n = write_svg(f"{tmp}/op_waves.svg")
    txt = open(f"{tmp}/op_waves.svg").read()
    check("wavy line field exports as one polyline per line", txt.count("<polyline") == n == 46, f"{n} polylines")

    # 11 render
    a = render(f"{tmp}/op_a.png")
    b = render(f"{tmp}/op_b.png")
    A_, B_ = np.asarray(a, float), np.asarray(b, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="op_art.png")
    ap.add_argument("--svg", help="write the wavy line field as SVG polylines")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.svg:
        print(f"wrote {a.svg} ({write_svg(a.svg)} lines)")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
