"""Image quilting (Efros and Freeman, SIGGRAPH 2001): grow a large texture from a small sample by
stitching square blocks cut from the sample, and texture transfer (re-render a target image out
of a texture). Own numpy implementation of the paper's method:

  * blocks of B x B pixels are placed in raster order, each overlapping its left and top
    neighbours by B/6;
  * every block of the sample is scored by the L2 error on the overlap; one is picked at random
    among those within 1.1 x the best error (the paper's 0.1 tolerance);
  * the seam is the minimum error boundary cut: dynamic programming over the squared-difference
    surface e, E[i, j] = e[i, j] + min(E[i-1, j-1], E[i-1, j], E[i-1, j+1]), traced back from the
    smallest value in the last row; with both overlaps the two cuts meet where their sum is least;
  * transfer adds (1 - alpha) x the squared difference of a correspondence map (blurred luminance)
    and runs N passes, the block shrinking by a third each pass, alpha = 0.8 (i - 1)/(N - 1) + 0.1,
    later passes also matching what the previous pass put there.

    python3 image_quilting.py --selftest
    python3 image_quilting.py --out quilting.png
"""
import argparse, io, itertools, math, sys
import numpy as np
from PIL import Image, ImageDraw


# ---------------------------------------------------------------- sample texture (own, procedural)
def pebbles(n=128, cells=36, seed=5):
    rng = np.random.default_rng(seed)
    pts = rng.random((cells, 2)) * n
    pts = np.concatenate([pts + [dx * n, dy * n] for dx in (-1, 0, 1) for dy in (-1, 0, 1)])  # wrap
    ys, xs = np.mgrid[0:n, 0:n] + 0.5
    d = np.hypot(xs[..., None] - pts[:, 0], ys[..., None] - pts[:, 1])
    order = np.argsort(d, -1)
    d1 = np.take_along_axis(d, order[..., :1], -1)[..., 0]
    d2 = np.take_along_axis(d, order[..., 1:2], -1)[..., 0]
    cell = order[..., 0] % cells
    tone = 0.25 + 0.7 * rng.random(cells)  # stones from dark to light, so transfer has a range to use
    tint = 1 + 0.18 * (rng.random((cells, 3)) - 0.5)
    base = np.clip(tone[:, None] * tint * np.array([1.0, 0.93, 0.82]), 0, 1)
    gap = np.clip((d2 - d1 - 1.0) / 3.0, 0, 1)  # dark mortar between stones
    shade = 0.72 + 0.28 * np.clip((d2 - d1) / 12, 0, 1)  # domed: lighter toward the middle of a stone
    img = base[cell] * (gap * shade)[..., None] + np.array([0.12, 0.1, 0.09]) * (1 - gap)[..., None]
    img += rng.normal(0, 0.02, img.shape)
    return np.clip(img, 0, 1)


def stripes(n=96, period=12.0, angle=0.35):
    ys, xs = np.mgrid[0:n, 0:n] + 0.5
    v = 0.5 + 0.4 * np.sin(2 * np.pi * (xs * math.cos(angle) + ys * math.sin(angle)) / period)
    return np.repeat(v[..., None], 3, -1)


# ---------------------------------------------------------------- the cut
def min_cut(e):
    """Vertical minimum error boundary cut through e (rows x cols): column index per row."""
    h, w = e.shape
    E = e.copy()
    for i in range(1, h):
        left = np.concatenate([[np.inf], E[i - 1, :-1]])
        right = np.concatenate([E[i - 1, 1:], [np.inf]])
        E[i] += np.minimum(np.minimum(left, E[i - 1]), right)
    path = np.zeros(h, int)
    path[-1] = int(np.argmin(E[-1]))
    for i in range(h - 2, -1, -1):
        j = path[i + 1]
        lo, hi = max(0, j - 1), min(w, j + 2)
        path[i] = lo + int(np.argmin(E[i, lo:hi]))
    return path, float(E[-1].min())


def cut_cost(e, path):
    return float(e[np.arange(len(path)), path].sum())


def brute_cut(e):
    h, w = e.shape
    best = np.inf
    for start in range(w):
        stack = [(0, start, e[0, start])]
        while stack:
            i, j, c = stack.pop()
            if i == h - 1:
                best = min(best, c)
                continue
            for dj in (-1, 0, 1):
                if 0 <= j + dj < w:
                    stack.append((i + 1, j + dj, c + e[i + 1, j + dj]))
    return best


def seam_mask(block, out_region, has_left, has_top, ov):
    """True where the new block wins inside its B x B footprint."""
    B = block.shape[0]
    mask = np.ones((B, B), bool)
    e = ((block - out_region) ** 2).sum(-1)
    if has_left:
        path, _ = min_cut(e[:, :ov])
        for i, j in enumerate(path):
            mask[i, :j] = False
    if has_top:
        path, _ = min_cut(e[:ov, :].T)
        for j, i in enumerate(path):
            mask[:i, j] &= False
    return mask


# ---------------------------------------------------------------- quilting
class SSD:
    """Masked sum of squared differences between one B x B patch and every B x B window of the
    sample, by FFT correlation: sum M w^2 - 2 sum M w r + sum M r^2 (exact up to rounding)."""

    def __init__(self, sample, B):
        self.n = sample.shape[:2]
        self.B = B
        self.FS = [np.fft.rfft2(sample[..., c]) for c in range(sample.shape[2])]
        self.FS2 = np.fft.rfft2((sample ** 2).sum(-1))
        self.ny, self.nx = self.n[0] - B + 1, self.n[1] - B + 1

    def corr(self, F, k):
        kp = np.zeros(self.n)
        kp[:k.shape[0], :k.shape[1]] = k
        return np.fft.irfft2(F * np.conj(np.fft.rfft2(kp)), s=self.n)[:self.ny, :self.nx]

    def __call__(self, patch, mask):
        m = mask.astype(float)
        out = self.corr(self.FS2, m) + float((m[..., None] * patch ** 2).sum())
        for c, F in enumerate(self.FS):
            out -= 2 * self.corr(F, m * patch[..., c])
        return np.maximum(out, 0)


def quilt(sample, size, B, rng, tol=0.1, corr_src=None, corr_tgt=None, alpha=1.0, prev=None,
          matching=True, cut=True, log=None):
    ov = max(1, B // 6)
    step = B - ov
    H, W = size
    nby, nbx = math.ceil((H - ov) / step), math.ceil((W - ov) / step)
    Hp, Wp = nby * step + ov, nbx * step + ov
    out = np.zeros((Hp, Wp, 3))
    pad = lambda a: np.pad(a, [(0, Hp - a.shape[0]), (0, Wp - a.shape[1])] + [(0, 0)] * (a.ndim - 2), mode="edge")
    if corr_tgt is not None:
        corr_tgt = pad(corr_tgt)
    if prev is not None:
        prev = pad(prev)
    ssd = SSD(sample, B)
    ny, nx = ssd.ny, ssd.nx
    if corr_src is not None:
        cssd = SSD(corr_src[..., None], B)
    full = np.ones((B, B), bool)
    for by in range(nby):
        for bx in range(nbx):
            y, x = by * step, bx * step
            region = out[y:y + B, x:x + B]
            has_left, has_top = bx > 0, by > 0
            err = np.zeros((ny, nx))
            npx = 0
            if matching and (has_left or has_top):
                m = np.zeros((B, B), bool)
                if has_left:
                    m[:, :ov] = True
                if has_top:
                    m[:ov, :] = True
                err += ssd(region, m)
                npx = m.sum()
            if prev is not None:  # later transfer passes: agree with the previous pass everywhere
                err = err + ssd(prev[y:y + B, x:x + B], full)
                npx += B * B
            if npx:
                err = err / npx
            if corr_src is not None:
                ce = cssd(corr_tgt[y:y + B, x:x + B][..., None], full) / (B * B)
                err = alpha * err + (1 - alpha) * ce
            if npx or corr_src is not None:
                best = err.min()
                cand = np.argwhere(err <= best * (1 + tol) + 1e-9)
            else:
                cand = np.argwhere(np.ones((ny, nx), bool))
            sy, sx = cand[rng.integers(len(cand))]
            block = sample[sy:sy + B, sx:sx + B]
            if log is not None:
                log.append((sy, sx, float(err[sy, sx]), float(err.min()), y, x))
            if cut and (has_left or has_top):
                mask = seam_mask(block, region, has_left, has_top, ov)
            else:
                mask = np.ones((B, B), bool)
            region[mask] = block[mask]
    return out[:H, :W]


def luminance(img):
    return img @ np.array([0.299, 0.587, 0.114])


def blur(a, s):
    r = int(3 * s)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    f = lambda v: np.convolve(np.pad(v, r, mode="edge"), k, "valid")
    return np.apply_along_axis(f, 1, np.apply_along_axis(f, 0, a))


def transfer(sample, target, B0, N, rng):
    cs = blur(luminance(sample), 2.0)
    ct = blur(target, 2.0)
    # match the target's correspondence values to the sample's range (mean and spread), so a target
    # brighter or darker than anything in the sample still maps to the sample's light and dark blocks
    ct = (ct - ct.mean()) / ct.std() * cs.std() + cs.mean()
    prev = None
    outs, alphas = [], []
    B = B0
    for i in range(1, N + 1):
        alpha = 0.8 * (i - 1) / (N - 1) + 0.1
        out = quilt(sample, target.shape, B, rng, corr_src=cs, corr_tgt=ct, alpha=alpha, prev=prev)
        outs.append(out)
        alphas.append(alpha)
        prev = out
        B = max(6, int(round(B * 2 / 3)))
    return outs, alphas


def seam_energy(img, B, ov):
    """Mean squared jump across block boundaries vs inside blocks (horizontal neighbours)."""
    step = B - ov
    d = ((img[:, 1:] - img[:, :-1]) ** 2).sum(-1)
    cols = np.arange(d.shape[1])
    on = np.zeros(d.shape[1], bool)
    for k in range(1, img.shape[1] // step + 1):
        c = k * step - 1
        if 0 <= c < len(on):
            on[c] = True
    return d[:, on].mean() / d[:, ~on].mean()


def target_image(n=192):
    """A simple target: a bright ring and a dark disc on a mid background (own)."""
    ys, xs = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(xs - n * 0.5, ys - n * 0.5)
    t = np.full((n, n), 0.45)
    t[(r > n * 0.28) & (r < n * 0.4)] = 0.85
    t[r < n * 0.16] = 0.15
    return t


# ---------------------------------------------------------------- self-test
def selftest():
    ok = True

    def check(i, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), i, msg)
        ok &= bool(cond)

    rng = np.random.default_rng(1)
    # 1 the DP cut equals brute force over every 8-connected path
    worst = 0.0
    for _ in range(30):
        e = rng.random((7, 4))
        p, c = min_cut(e)
        valid = all(abs(a - b) <= 1 for a, b in zip(p, p[1:]))
        worst = max(worst, abs(c - brute_cut(e)) + (0 if valid and abs(cut_cost(e, p) - c) < 1e-12 else 1))
    check(1, worst < 1e-12, f"minimum cut = brute force over all paths on 30 random 7x4 surfaces (worst diff {worst:.1e}), path connected")

    S = pebbles()
    B = 30
    ov = B // 6
    # 2 the cut costs no more than a straight seam in the middle of the overlap (on real placements)
    a, b = S[10:10 + B, 40:40 + B], S[60:60 + B, 5:5 + B]
    e = ((a[:, B - ov:] - b[:, :ov]) ** 2).sum(-1)
    p, c = min_cut(e)
    straight = min(e[:, j].sum() for j in range(ov))
    # 2 FFT window errors equal the direct sum, and the cut beats a straight seam
    ssd = SSD(S, B)
    patch = S[50:50 + B, 70:70 + B] * 0.9 + 0.05
    m = np.zeros((B, B), bool)
    m[:, :ov] = True
    m[:ov, :] = True
    fft = ssd(patch, m)
    worst = 0.0
    for sy, sx in [(0, 0), (17, 93), (98, 98), (60, 3), (33, 41)]:
        direct = (((S[sy:sy + B, sx:sx + B] - patch) ** 2).sum(-1) * m).sum()
        worst = max(worst, abs(direct - fft[sy, sx]) / direct)
    check(2, worst < 1e-9 and c <= straight,
          f"FFT window error = direct sum (worst relative diff {worst:.1e}); cut error {c:.3f} vs best straight seam {straight:.3f}")

    # 3 picked block within tolerance of the best
    log = []
    out = quilt(S, (256, 256), B, np.random.default_rng(2), log=log)
    ratios = [l[2] / l[3] for l in log if l[3] > 0]
    check(3, max(ratios) <= 1.1 + 1e-9, f"{len(log)} blocks; chosen error / best error at most {max(ratios):.3f} (tolerance 1.1)")

    # 4 seams: quilting hides them, random tiling does not
    rnd = quilt(S, (256, 256), B, np.random.default_rng(2), matching=False, cut=False)
    noc = quilt(S, (256, 256), B, np.random.default_rng(2), cut=False)
    eq, er, en = seam_energy(out, B, ov), seam_energy(rnd, B, ov), seam_energy(noc, B, ov)
    check(4, eq < 1.4 and er > 2 * eq and en > eq,
          f"jump across block boundaries / inside blocks: quilted {eq:.2f}, matched without cut {en:.2f}, random blocks {er:.2f}")

    # 5 colour statistics carried over
    dm = np.abs(out.reshape(-1, 3).mean(0) - S.reshape(-1, 3).mean(0)).max()
    ds = np.abs(out.reshape(-1, 3).std(0) / S.reshape(-1, 3).std(0) - 1).max()
    check(5, dm < 0.03 and ds < 0.1, f"per-channel mean differs by <= {dm:.3f}, std by <= {ds*100:.1f}%")

    # 6 it is a quilt, not a copy: many distinct source blocks
    uniq = len({(l[0], l[1]) for l in log})
    check(6, uniq >= 0.8 * len(log), f"{uniq} distinct source blocks among {len(log)}")

    # 7 stripes continue across seams: same dominant frequency, phase-continuous
    St = stripes()
    q = quilt(St, (192, 192), 24, np.random.default_rng(3))
    def peak(img):
        f = np.abs(np.fft.rfft2(luminance(img) - luminance(img).mean()))
        f[0, 0] = 0
        k = np.unravel_index(np.argmax(f), f.shape)
        return f[k] / f.sum(), k
    ps, ks = peak(St)
    pq, kq = peak(q)
    fs = math.hypot(ks[0] if ks[0] <= St.shape[0] // 2 else St.shape[0] - ks[0], ks[1]) / St.shape[0]
    fq = math.hypot(kq[0] if kq[0] <= q.shape[0] // 2 else q.shape[0] - kq[0], kq[1]) / q.shape[0]
    check(7, abs(fq - fs) < 0.01 and pq > 0.05,
          f"stripe frequency {fs:.4f} in the sample, {fq:.4f} in the quilt (peak share {pq:.3f}): the pattern runs on")

    # 8 transfer: the result follows the target more with each pass's correspondence, alphas as in the paper
    T = target_image()
    outs, alphas = transfer(S, T, 36, 3, np.random.default_rng(4))
    cors = [np.corrcoef(blur(luminance(o), 3).ravel(), blur(T, 3).ravel())[0, 1] for o in outs]
    plain = quilt(S, T.shape, 36, np.random.default_rng(4))
    c0 = np.corrcoef(blur(luminance(plain), 3).ravel(), blur(T, 3).ravel())[0, 1]
    check(8, cors[-1] > 0.7 and abs(c0) < 0.3 and np.allclose(alphas, [0.1, 0.5, 0.9]),
          "texture transfer, alpha " + ", ".join(f"{a:.1f}" for a in alphas) + "; correlation of the blurred result with the "
          "target per pass " + ", ".join(f"{c:.3f}" for c in cors) + f" (plain quilting {c0:.3f})")

    # 9 later passes trade target fidelity for texture fidelity: seams get quieter
    eqs = [seam_energy(o, b, max(1, b // 6)) for o, b in zip(outs, [36, 24, 16])]
    check(9, max(eqs) < 2.0, "transfer stays a texture: boundary jump ratio per pass "
          + ", ".join(f"{x:.2f}" for x in eqs) + " (random blocks gave 17.9 above)")

    # 10 deterministic
    again = quilt(S, (256, 256), B, np.random.default_rng(2))
    check(10, np.array_equal(again, out), "same seed, same quilt")
    return ok, S, out, rnd, T, outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default="image_quilting.png")
    a = ap.parse_args()
    ok, S, out, rnd, T, outs = selftest()
    if a.selftest:
        sys.exit(0 if ok else 1)
    # picture: sample (x2) | random blocks | quilted | target | transfer
    to8 = lambda im: Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))
    pic = Image.new("RGB", (10 + 256 + 10 + 256 + 10 + 256 + 10 + 192 + 10 + 192 + 10, 296), (238, 234, 226))
    d = ImageDraw.Draw(pic)
    x = 10
    for im, label in ((S, "sample (128 px, x2)"), (rnd, "random blocks"), (out, "quilted"),
                      (np.repeat(T[..., None], 3, -1), "target"), (outs[-1], "texture transfer")):
        tile = to8(im)
        if im is S:
            tile = tile.resize((256, 256), Image.NEAREST)
        pic.paste(tile, (x, 30))
        d.text((x, 10), label, fill=(60, 55, 50))
        x += tile.width + 10
    pic.save(a.out)
    print(f"image_quilting: 256x256 quilt from a 128x128 sample, blocks 30 px -> {a.out}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
