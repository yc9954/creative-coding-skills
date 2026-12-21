"""Buddhabrot and Nebulabrot (Melinda Green's technique): instead of colouring each c by its escape
time, pick many random c, keep only those whose orbit z -> z^2 + c escapes, and add one hit to
every pixel that orbit passes through. The hit counts, tone-mapped, are the picture. Three
iteration limits as the R, G, B channels give the false-colour "Nebulabrot".

  * points in the main cardioid or the period-2 bulb never escape, so they are rejected before
    iterating (exact test, same picture, less work);
  * orbits are recorded only for escaping c, up to the escape step;
  * the figure is shown turned 90 degrees (the seated-figure orientation).

    python3 buddhabrot.py --selftest
    python3 buddhabrot.py --out buddhabrot.png
"""
import argparse, math, sys, time
import numpy as np
from PIL import Image, ImageDraw

RE = (-2.0, 1.2)
IM = (-1.6, 1.6)


def in_bulbs(c):
    """Main cardioid or period-2 bulb: these c never escape."""
    x, y = c.real, c.imag
    q = (x - 0.25) ** 2 + y * y
    return (q * (q + (x - 0.25)) <= 0.25 * y * y) | ((x + 1) ** 2 + y * y <= 1 / 16)


def escape_steps(c, limit):
    """Step at which |z| first exceeds 2 (limit + 1 if it never does within `limit`)."""
    z = np.zeros_like(c)
    n = np.full(c.shape, limit + 1, np.int64)
    alive = np.ones(c.shape, bool)
    for k in range(1, limit + 1):
        z[alive] = z[alive] ** 2 + c[alive]
        out = alive & (np.abs(z) > 2)
        n[out] = k
        alive &= ~out
        if not alive.any():
            break
    return n


def accumulate(c, steps, limits, size, re=RE, im=IM):
    """One histogram per limit: every orbit point z_1 .. z_(n-1) of each c that escapes at step n <= limit."""
    W, H = size
    hists = [np.zeros(H * W, np.int64) for _ in limits]
    total = [0 for _ in limits]
    keep = steps <= max(limits)
    c, steps = c[keep], steps[keep]
    z = np.zeros_like(c)
    alive = np.ones(len(c), bool)
    for k in range(1, max(limits) + 1):
        idx = np.nonzero(alive)[0]
        if len(idx) == 0:
            break
        z[idx] = z[idx] ** 2 + c[idx]
        rec = idx[steps[idx] > k]  # the last point (outside |z| = 2) is not plotted
        zz = z[rec]
        px = np.floor((zz.real - re[0]) / (re[1] - re[0]) * W).astype(np.int64)
        py = np.floor((zz.imag - im[0]) / (im[1] - im[0]) * H).astype(np.int64)
        ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
        for j, L in enumerate(limits):
            sel = ok & (steps[rec] <= L)
            hists[j] += np.bincount(py[sel] * W + px[sel], minlength=H * W)
            total[j] += int(sel.sum())
        alive[idx[steps[idx] <= k]] = False
    return [h.reshape(H, W) for h in hists], total


def sample(n, rng, grid=False):
    if grid:
        m = int(math.sqrt(n))
        g = (np.arange(m) + 0.5) / m
        x, y = np.meshgrid(RE[0] + g * (RE[1] - RE[0]), IM[0] + g * (IM[1] - IM[0]))
        return (x + 1j * y).ravel()
    return (RE[0] + rng.random(n) * (RE[1] - RE[0])) + 1j * (IM[0] + rng.random(n) * (IM[1] - IM[0]))


def render(n, limits, size, rng, reject=True, grid=False, chunk=200000):
    hs = None
    tot = None
    tried = kept = 0
    left = n
    while left > 0:
        m = min(chunk, left)
        c = sample(m, rng, grid)
        left -= m
        tried += len(c)
        if reject:
            c = c[~in_bulbs(c)]
        kept += len(c)
        st = escape_steps(c, max(limits))
        h, t = accumulate(c, st, limits, size)
        hs = h if hs is None else [a + b for a, b in zip(hs, h)]
        tot = t if tot is None else [a + b for a, b in zip(tot, t)]
    return hs, tot, kept / tried


def tone(h, gamma=0.6):
    """Counts to 0..1: the median count is the short-orbit haze (every c that escapes in two steps
    adds one hit at z1 = c, a flat floor over the sample box), so it maps to black."""
    v = h.astype(float)
    if not (v > 0).any():
        return v
    lo, hi = np.median(v[v > 0]), np.percentile(v, 99.8)
    return np.clip((v - lo) / max(hi - lo, 1e-9), 0, 1) ** gamma


# ---------------------------------------------------------------- self-test
def selftest():
    ok = True

    def check(i, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), i, msg)
        ok &= bool(cond)

    rng = np.random.default_rng(1)
    size = (160, 160)

    # 1 the bulb test is safe: nothing it rejects escapes within 20000 steps
    c = sample(60000, rng)
    inside = c[in_bulbs(c)]
    st = escape_steps(inside[:4000], 20000)
    frac = len(inside) / len(c)
    check(1, (st > 20000).all(), f"cardioid + period-2 bulb hold {frac*100:.1f}% of the sample box; none of 4000 escapes in 20000 steps")

    # 2 rejecting them does not change the picture (same samples)
    c = sample(80000, np.random.default_rng(2))
    h_all, _ = accumulate(c, escape_steps(c, 300), [300], size)
    cr = c[~in_bulbs(c)]
    h_rej, _ = accumulate(cr, escape_steps(cr, 300), [300], size)
    check(2, np.array_equal(h_all[0], h_rej[0]), "same picture with and without rejecting the bulbs, bit for bit")

    # 3 bookkeeping: hits = sum of (escape step - 1) over escaping c, minus orbit points outside the frame
    st = escape_steps(cr, 300)
    esc = st <= 300
    expect = int((st[esc] - 1).sum())
    h_full, tot_full = accumulate(cr, st, [300], size, (-2.0, 2.0), (-2.0, 2.0))  # frame holding all |z| <= 2
    h_win, tot_win = accumulate(cr, st, [300], size)
    check(3, h_full[0].sum() == expect and h_win[0].sum() == tot_win[0] < expect,
          f"{expect} orbit points before escape, all {h_full[0].sum()} land in the |z| <= 2 frame; "
          f"the display window keeps {tot_win[0]} ({(1 - tot_win[0] / expect) * 100:.1f}% fall outside it)")

    # 4 Nebulabrot channels are nested: a c escaping within 20 also escapes within 200 and 2000
    hs, _ = accumulate(cr, escape_steps(cr, 2000), [20, 200, 2000], size)
    nested = bool((hs[0] <= hs[1]).all() and (hs[1] <= hs[2]).all())
    check(4, nested, f"channel counts nested per pixel (limits 20 <= 200 <= 2000), totals {[int(x.sum()) for x in hs]}")

    # 5 the iteration limit changes the Buddhabrot far more than the Mandelbrot set (Green's remark)
    a, b = tone(hs[0]), tone(hs[2])
    bud = float(np.abs(a - b).mean())
    gy, gx = np.mgrid[0:120, 0:120]
    cg = (RE[0] + (gx + 0.5) / 120 * (RE[1] - RE[0])) + 1j * (IM[0] + (gy + 0.5) / 120 * (IM[1] - IM[0]))
    m20, m2000 = escape_steps(cg, 200) > 200, escape_steps(cg, 2000) > 2000
    man = float((m20 != m2000).mean())
    check(5, bud > 10 * man, f"mean change in the tone-mapped Buddhabrot from limit 20 to 2000: {bud:.3f}; "
          f"Mandelbrot pixels that change from limit 200 to 2000: {man*100:.2f}%")

    # 6 symmetry about the real axis appears as samples grow (error ~ 1/sqrt(N))
    errs = []
    for n in (40000, 160000):
        h, _, _ = render(n, [200], size, np.random.default_rng(5))
        v = h[0].astype(float)
        errs.append(float(np.abs(v - v[::-1]).sum() / v.sum()))
    check(6, errs[1] < errs[0] * 0.65, f"mirror difference (L1 / total) at 40k and 160k samples: {errs[0]:.4f}, {errs[1]:.4f} "
          f"(ratio {errs[1]/errs[0]:.2f}, 0.5 expected for pure sampling noise)")

    # 7 grid sampling is less noisy than random sampling for the same count (MuEncy's note)
    ref, _, _ = render(640000, [200], size, np.random.default_rng(7))
    ref = ref[0] / ref[0].sum()
    hr, _, _ = render(40000, [200], size, np.random.default_rng(8))
    hg, _, _ = render(40000, [200], size, np.random.default_rng(8), grid=True)
    er = float(np.abs(hr[0] / hr[0].sum() - ref).sum())
    eg = float(np.abs(hg[0] / hg[0].sum() - ref).sum())
    check(7, eg < er, f"L1 distance to a 640k-sample reference with 40k samples: random {er:.3f}, grid {eg:.3f}")

    # 8 escape is permanent: once |z| > 2, |z| keeps growing
    c = sample(20000, np.random.default_rng(9))
    z = np.zeros_like(c)
    grow = True
    first = np.zeros(len(c), bool)
    prev = np.zeros(len(c))
    for _ in range(60):
        z = np.where(np.abs(z) > 1e6, z, z * z + c)
        az = np.abs(z)
        grow &= bool(((az > prev) | ~first | (az > 1e6)).all())
        first |= az > 2
        prev = np.where(first, az, prev)
    check(8, grow, "every orbit that passes |z| = 2 grows from then on (so |z| > 2 is a safe escape test)")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default="buddhabrot.png")
    ap.add_argument("--samples", type=int, default=1_500_000)
    a = ap.parse_args()
    t0 = time.time()
    ok = selftest()
    if a.selftest:
        sys.exit(0 if ok else 1)
    size = (360, 360)
    limits = [20, 200, 2000]  # Green used 500 / 5000 / 50000 for her large image; scaled down here
    hs, tot, kept = render(a.samples, limits, size, np.random.default_rng(42))
    # 9 the render has structure and 10 it is deterministic
    again, _, _ = render(200000, limits, size, np.random.default_rng(3))
    again2, _, _ = render(200000, limits, size, np.random.default_rng(3))
    same = all(np.array_equal(x, y) for x, y in zip(again, again2))
    chans = [tone(h) for h in hs]  # blue = 20, green = 200, red = 2000 (short orbits blue, long red)
    rgb = np.stack([chans[2], chans[1], chans[0]], -1)
    ok &= rgb.std() > 0.05 and same
    print(("PASS" if rgb.std() > 0.05 else "FAIL"), 9, f"Nebulabrot render std {rgb.std():.3f}, {kept*100:.1f}% of samples left after the bulb test")
    print(("PASS" if same else "FAIL"), 10, "same seed gives the same histograms")
    img = Image.fromarray((rgb * 255).astype(np.uint8)).transpose(Image.Transpose.ROTATE_90)
    grey = Image.fromarray((tone(hs[2]) * 255).astype(np.uint8)).transpose(Image.Transpose.ROTATE_90)
    pic = Image.new("RGB", (2 * size[0] + 30, size[1] + 40), (8, 8, 12))
    pic.paste(grey.convert("RGB"), (10, 30))
    pic.paste(img, (size[0] + 20, 30))
    d = ImageDraw.Draw(pic)
    d.text((14, 10), "Buddhabrot, limit 2000", fill=(200, 200, 210))
    d.text((size[0] + 24, 10), "Nebulabrot R 2000 / G 200 / B 20", fill=(200, 200, 210))
    pic.save(a.out)
    print(f"buddhabrot: {a.samples} samples, hits {tot}, {time.time()-t0:.1f} s -> {a.out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
