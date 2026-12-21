"""Coherent line drawing: edge tangent flow (ETF) + flow-based difference of Gaussians (FDoG), after
Kang, Lee and Chui, "Coherent Line Drawing" (NPAR 2007). Own numpy implementation of the method:

  ETF   t0 = Sobel gradient rotated 90 degrees, normalised. Each pass replaces t(x) by the normalised
        sum over y within radius r of  phi * t(y) * ws * wm * wd  with
        ws = 1 inside the radius, wm = 1/2 (1 + tanh(eta (g(y) - g(x)))) (g = normalised gradient
        magnitude, kept fixed), wd = |t(x).t(y)|, phi = sign(t(x).t(y)).
  FDoG  F(x) = sum_t I(x + t n(x)) f(t) across the flow (n = gradient direction), with the 1D DoG
        f = G(sigma_c) - rho G(1.6 sigma_c); then H(x) = sum_s G(sigma_m)(s) F(c_x(s)) along the
        streamline c_x through x; a pixel is a line where H < 0 and 1 + tanh(H) < tau.
  Iterated FDoG: lay the black pixels of the last result onto the input and run FDoG again with
        the same ETF.

Paper defaults used here: r = 5, eta = 1, 3 ETF passes, sigma_c = 1, rho = 0.99, sigma_m = 3, tau = 0.5.

    python3 fdog.py --selftest                 # 10 checks on a noisy synthetic image
    python3 fdog.py --out lines.png --input photo.png
"""
import argparse, io, math, sys
import numpy as np
from PIL import Image

# ---------------------------------------------------------------- helpers
def sample(img, x, y):
    """Bilinear sample with clamp to edge; x, y in pixel-centre coordinates (0 = first centre)."""
    H, W = img.shape[:2]
    x = np.clip(x, 0, W - 1)
    y = np.clip(y, 0, H - 1)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    x1, y1 = np.minimum(x0 + 1, W - 1), np.minimum(y0 + 1, H - 1)
    fx, fy = x - x0, y - y0
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (img[y0, x0] * (1 - fx) + img[y0, x1] * fx) * (1 - fy) + (img[y1, x0] * (1 - fx) + img[y1, x1] * fx) * fy


def shift(a, dy, dx):
    """a shifted so that out[y, x] = a[y + dy, x + dx], edge-replicated."""
    H, W = a.shape[:2]
    yi = np.clip(np.arange(H) + dy, 0, H - 1)
    xi = np.clip(np.arange(W) + dx, 0, W - 1)
    return a[yi][:, xi]


def sobel(img):
    p = np.pad(img, 1, mode="edge")
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
    return gx / 8, gy / 8


def gauss1d(sigma, r):
    t = np.arange(-r, r + 1, dtype=float)
    g = np.exp(-0.5 * (t / sigma) ** 2)
    return t, g / g.sum()


# ---------------------------------------------------------------- ETF
def etf_init(img):
    gx, gy = sobel(img)
    mag = np.hypot(gx, gy)
    t = np.stack([-gy, gx], -1)  # gradient rotated 90 degrees
    n = np.maximum(mag, 1e-12)[..., None]
    t = np.where(mag[..., None] > 1e-9, t / n, 0.0)
    return t, mag / max(mag.max(), 1e-12)


def etf_pass(t, gmag, r=5, eta=1.0):
    acc = np.zeros_like(t)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy >= r * r:  # ws: inside the radius only
                continue
            ty = shift(t, dy, dx)
            gyv = shift(gmag, dy, dx)
            d = (t * ty).sum(-1)
            phi = np.where(d > 0, 1.0, -1.0)
            wm = 0.5 * (1 + np.tanh(eta * (gyv - gmag)))
            wd = np.abs(d)
            acc += (phi * wm * wd)[..., None] * ty
    n = np.linalg.norm(acc, axis=-1, keepdims=True)
    return np.where(n > 1e-12, acc / np.maximum(n, 1e-12), t)


def etf(img, passes=3, r=5):
    t, g = etf_init(img)
    for _ in range(passes):
        t = etf_pass(t, g, r)
    return t, g


# ---------------------------------------------------------------- FDoG
def fdog(img, t, sigma_c=1.0, rho=0.99, sigma_m=3.0, tau=0.5, iterations=1, return_h=False, scale=255.0):
    """img in 0..1; responses are computed on img * scale because the tanh threshold assumes 8-bit
    intensities (on 0..1 data, H is a few hundredths and 1 + tanh(H) never drops below tau)."""
    H, W = img.shape
    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    rc = int(math.ceil(3 * 1.6 * sigma_c))
    tt, gc = gauss1d(sigma_c, rc)
    _, gs = gauss1d(1.6 * sigma_c, rc)
    f = gc - rho * gs
    rm = int(math.ceil(3 * sigma_m))
    sm, gm = gauss1d(sigma_m, rm)
    n = np.stack([t[..., 1], -t[..., 0]], -1)  # across the flow = gradient direction
    img = img * scale
    src = img.copy()
    out = None
    for _ in range(iterations):
        F = np.zeros((H, W))
        for k, tk in enumerate(tt):
            F += f[k] * sample(src, xs + tk * n[..., 0], ys + tk * n[..., 1])
        Hs = gm[rm] * F
        for direction in (1.0, -1.0):  # follow the streamline both ways with unit steps
            px, py = xs.copy(), ys.copy()
            prev = t * direction
            for k in range(1, rm + 1):
                # nearest, not bilinear: neighbours may hold t and -t, which would cancel when blended
                v = t[np.clip(np.rint(py).astype(int), 0, H - 1), np.clip(np.rint(px).astype(int), 0, W - 1)]
                flip = np.where((v * prev).sum(-1) < 0, -1.0, 1.0)[..., None]  # keep a consistent sense
                v = v * flip
                zero = (np.abs(v).sum(-1) < 1e-9)[..., None]
                v = np.where(zero, prev, v)
                px, py = px + v[..., 0], py + v[..., 1]
                prev = v
                Hs += gm[rm + k] * sample(F, px, py)
        line = (Hs < 0) & (1 + np.tanh(Hs) < tau)
        out = line
        src = np.where(line, 0.0, img)  # iterate: overlay the black lines on the input
    return (out, Hs) if return_h else out


def dog_iso(img, sigma_c=1.0, rho=0.99, tau=0.5, scale=255.0):
    img = img * scale
    def blur(a, s):
        r = int(math.ceil(3 * s))
        _, g = gauss1d(s, r)
        f = lambda v: np.convolve(np.pad(v, r, mode="edge"), g, "valid")
        return np.apply_along_axis(f, 1, np.apply_along_axis(f, 0, a))
    D = blur(img, sigma_c) - rho * blur(img, 1.6 * sigma_c)
    return (D < 0) & (1 + np.tanh(D) < tau)


# ---------------------------------------------------------------- tests
def synthetic(n=256, noise=0.03, seed=3):
    ys, xs = np.mgrid[0:n, 0:n] + 0.0
    cx, cy, R = 0.5 * n, 0.5 * n, 0.3 * n
    img = np.full((n, n), 0.78)
    img[np.hypot(xs - cx, ys - cy) < R] = 0.32
    img += np.random.default_rng(seed).normal(0, noise, (n, n))
    return np.clip(img, 0, 1), (cx, cy, R)


def components(mask):
    """8-connected component count (small flood fill, no scipy)."""
    H, W = mask.shape
    lab = np.zeros((H, W), int)
    k = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        k += 1
        stack = [(y0, x0)]
        lab[y0, x0] = k
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = k
                        stack.append((yy, xx))
    return k, lab


def selftest():
    ok = True

    def check(i, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), i, msg)
        ok &= bool(cond)

    img, (cx, cy, R) = synthetic()
    n = img.shape[0]
    ys, xs = np.mgrid[0:n, 0:n] + 0.0
    rr = np.hypot(xs - cx, ys - cy)
    true_t = np.stack([-(ys - cy), xs - cx], -1) / np.maximum(rr, 1e-9)[..., None]
    band = np.abs(rr - R) < 3

    # 1 initial tangent is perpendicular to the gradient
    t0, g = etf_init(img)
    gx, gy = sobel(img)
    dots = np.abs(t0[..., 0] * gx + t0[..., 1] * gy)
    check(1, dots.max() < 1e-12, f"initial tangent is the gradient turned 90 deg: max |t.g| {dots.max():.1e}")

    # 2 ETF passes straighten the noisy tangents along the circle edge
    errs = []
    t = t0
    for k in range(4):
        e = np.degrees(np.arccos(np.clip(np.abs((t * true_t).sum(-1)), 0, 1)))[band]
        errs.append(float(np.median(e)))
        if k < 3:
            t = etf_pass(t, g)
    check(2, errs[3] < errs[0] / 2 and all(a >= b for a, b in zip(errs, errs[1:])),
          "ETF median angle error on the edge band, passes 0-3: " + ", ".join(f"{e:.2f}" for e in errs) + " deg")
    T3 = t

    # 3 the sign term makes ETF ignore which way each tangent points
    flip = np.where(np.random.default_rng(9).random((n, n)) < 0.5, -1.0, 1.0)[..., None]
    ta = etf_pass(t0, g)
    tb = etf_pass(t0 * flip, g)
    dd = np.abs(np.abs((ta * tb).sum(-1)) - 1)[band].max()
    check(3, dd < 1e-9, f"randomly negated input tangents give the same flow up to sign (max |1 - |dot|| {dd:.1e}); "
          "without phi they would cancel")

    # 4 the 1D DoG profile
    rc = int(math.ceil(3 * 1.6))
    _, gc = gauss1d(1.0, rc)
    _, gs = gauss1d(1.6, rc)
    f = gc - 0.99 * gs
    check(4, abs(f.sum() - 0.01) < 1e-12 and f[rc] > 0 and f[0] < 0,
          f"DoG profile: sum {f.sum():.4f} (= 1 - rho), centre {f[rc]:+.3f}, tails {f[0]:+.4f}: a centre-surround edge detector")

    # 5-6 FDoG against isotropic DoG on the noisy disc
    L1 = fdog(img, T3, iterations=1)
    L3 = fdog(img, T3, iterations=3)
    D = dog_iso(img)
    def stats(mask):
        on = mask.sum()
        near = (mask & (np.abs(rr - R) < 2.5)).sum()
        boundary = []  # coverage: fraction of 720 boundary points with a line pixel within 1.5 px
        my, mx = np.nonzero(mask)
        for a in np.linspace(0, 2 * np.pi, 720, endpoint=False):
            bx, by = cx + R * math.cos(a) - 0.5, cy + R * math.sin(a) - 0.5
            boundary.append(np.any((np.abs(mx - bx) <= 1.5) & (np.abs(my - by) <= 1.5)))
        return on, near / max(on, 1), float(np.mean(boundary))
    s1, s3, sd = stats(L1), stats(L3), stats(D)
    far = np.abs(rr - R) > 6
    sp = {}
    for nz in (0.03, 0.08):
        im2 = synthetic(noise=nz)[0]
        t2, _ = etf(im2)
        sp[nz] = (int((fdog(im2, t2) & far).sum()), int((dog_iso(im2) & far).sum()))
    check(5, sp[0.03][0] * 10 <= sp[0.03][1] and sp[0.08][0] * 2 <= sp[0.08][1],
          f"line pixels > 6 px from the edge (noise): at noise 0.03 FDoG {sp[0.03][0]}, isotropic DoG {sp[0.03][1]}; "
          f"at 0.08 FDoG {sp[0.08][0]}, DoG {sp[0.08][1]}")
    # 6 a weak edge (contrast 0.06, twice the noise): at about equal edge coverage FDoG leaves far
    #   fewer specks and fewer pieces than isotropic DoG, but both find only a quarter of the edge
    weak = np.clip(np.where(rr < R, 0.54, 0.60) + np.random.default_rng(3).normal(0, 0.03, (n, n)), 0, 1)
    tw, _ = etf(weak)
    def coverage(mask):
        my, mx = np.nonzero(mask)
        hits = []
        for a_ in np.linspace(0, 2 * np.pi, 360, endpoint=False):
            bx, by = cx + R * math.cos(a_) - 0.5, cy + R * math.sin(a_) - 0.5
            hits.append(np.any((np.abs(mx - bx) <= 1.5) & (np.abs(my - by) <= 1.5)))
        return float(np.mean(hits))
    ring = np.abs(rr - R) < 4
    Fw, Dw = fdog(weak, tw, tau=0.99), dog_iso(weak, tau=0.2)
    cf, cd = coverage(Fw), coverage(Dw)
    kf, kd = components(Fw & ring)[0], components(Dw & ring)[0]
    spf, spd = int((Fw & far).sum()), int((Dw & far).sum())
    check(6, abs(cf - cd) < 0.05 and spf * 5 < spd and kf < kd,
          f"weak edge, FDoG tau 0.99 vs DoG tau 0.2: coverage {cf*100:.1f}% vs {cd*100:.1f}%, specks {spf} vs {spd}, "
          f"pieces on the ring {kf} vs {kd}")

    # 7 iterating closes gaps
    check(7, s3[2] >= s1[2] and s3[2] > 0.95,
          f"edge coverage after 1 and 3 FDoG iterations: {s1[2]*100:.1f}% -> {s3[2]*100:.1f}%")

    # 8 tau: smaller tau keeps fewer pixels
    counts = [int(fdog(img, T3, tau=tv).sum()) for tv in (0.2, 0.5, 0.7)]
    check(8, counts[0] < counts[1] < counts[2], f"line pixels at tau 0.2 / 0.5 / 0.7: {counts}")

    # 9 a flat image draws nothing
    flat = np.full((64, 64), 0.6)
    tf, _ = etf(flat, 1)
    check(9, fdog(flat, tf).sum() == 0 and np.abs(tf).sum() == 0, "flat grey image: zero flow, zero line pixels")

    # 10 determinism
    again = fdog(img, T3, iterations=1)
    check(10, np.array_equal(again, L1), "same input gives the same lines")
    return ok


def run(inp, out, size=384):
    im = Image.open(inp).convert("L")
    w, h = im.size
    s = size / max(w, h)
    im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    img = np.asarray(im, float) / 255
    t, g = etf(img)
    L3 = fdog(img, t, iterations=3)
    D = dog_iso(img)
    # picture: input | ETF (hue = tangent angle mod 180, brightness = gradient) | isotropic DoG | FDoG x3
    ang = (np.arctan2(t[..., 1], t[..., 0]) % np.pi) / np.pi
    hsv = np.stack([ang * 255, np.full_like(ang, 160), 90 + 165 * g], -1).astype(np.uint8)
    flow = np.asarray(Image.fromarray(hsv, "HSV").convert("RGB"))
    tiles = [np.repeat((img * 255).astype(np.uint8)[..., None], 3, -1), flow,
             np.repeat(np.where(D, 0, 255).astype(np.uint8)[..., None], 3, -1),
             np.repeat(np.where(L3, 0, 255).astype(np.uint8)[..., None], 3, -1)]
    H, W = img.shape
    pic = Image.new("RGB", (4 * W + 50, H + 20), (235, 232, 226))
    for k, tile in enumerate(tiles):
        pic.paste(Image.fromarray(tile), (10 + k * (W + 10), 10))
    pic.save(out)
    print(f"fdog: {W}x{H}, isotropic DoG {int(D.sum())} line px, FDoG x3 {int(L3.sum())} line px -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--input")
    ap.add_argument("--out", default="fdog.png")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if not a.input:
        img, _ = synthetic()
        Image.fromarray((img * 255).astype(np.uint8)).save("/tmp/_fdog_synth.png")
        a.input = "/tmp/_fdog_synth.png"
    run(a.input, a.out)


if __name__ == "__main__":
    main()
