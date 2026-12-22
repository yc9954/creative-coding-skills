"""Poisson image editing (Perez, Gangnet, Blake, SIGGRAPH 2003): seamless cloning, mixed gradients and
seamless tiling, solved with our own matrix-free conjugate gradients in numpy.

Inside a region Omega the result f keeps the *gradients* of a guidance field v while matching the
destination f* on the outline (Dirichlet). The discrete system (the paper's eq. 7), one per colour
channel, for every pixel p in Omega with 4-neighbours N_p:

    |N_p| f_p - sum_{q in N_p, q in Omega} f_q = sum_{q in N_p, q on the outline} f*_q + sum_{q in N_p} v_pq

Seamless cloning: v_pq = g_p - g_q (the source's own differences). Mixed gradients: per pixel pair,
take whichever of f*_p - f*_q and g_p - g_q is larger in magnitude, so destination texture shows
through flat parts of the source. Seamless tiling: put the averages of opposite borders on the
outline of a whole tile. The matrix is symmetric positive definite, so plain CG converges.

Images are generated here (sky, bricks, an emblem, ink lines); no photos are needed.

    python3 poisson_editing.py --out poisson_editing.png     (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np
from PIL import Image, ImageDraw

SHIFTS = [(0, 1), (0, -1), (1, 0), (-1, 0)]


def nb(a, dy, dx):
    """Value of the neighbour at (y + dy, x + dx); callers keep Omega away from the image border."""
    return np.roll(a, (-dy, -dx), axis=(0, 1))


def poisson_solve(dest, mask, vpq, tol=1e-10, maxit=5000):
    """Solve eq. 7 on `mask` (bool, not touching the image border) for one channel.
    vpq: list of 4 arrays, vpq[i][p] = v_pq for q = p + SHIFTS[i]. Returns (f, iterations, residual)."""
    m = mask.astype(float)
    out = 1.0 - m
    b = np.zeros_like(dest)
    for i, (dy, dx) in enumerate(SHIFTS):
        b += nb(dest * out, dy, dx) + vpq[i]
    b *= m

    def A(x):
        y = 4 * x
        for dy, dx in SHIFTS:
            y -= nb(x * m, dy, dx)
        return y * m

    x = dest * m
    r = b - A(x)
    p = r.copy()
    rr = (r * r).sum()
    bn = math.sqrt((b * b).sum()) + 1e-30
    it = 0
    while math.sqrt(rr) / bn > tol and it < maxit:
        Ap = A(p)
        alpha = rr / (p * Ap).sum()
        x += alpha * p
        r -= alpha * Ap
        rr_new = (r * r).sum()
        p = r + (rr_new / rr) * p
        rr = rr_new
        it += 1
    f = dest * out + x * m
    res = math.sqrt(((b - A(x)) ** 2).sum()) / bn
    return f, it, res


def clone_guidance(g):
    return [g - nb(g, dy, dx) for dy, dx in SHIFTS]


def mixed_guidance(g, fstar):
    out = []
    for dy, dx in SHIFTS:
        vg = g - nb(g, dy, dx)
        vf = fstar - nb(fstar, dy, dx)
        out.append(np.where(np.abs(vf) > np.abs(vg), vf, vg))
    return out


def clone(dest, src, mask, mixed=False):
    res, its, worst = np.empty_like(dest), [], 0.0
    for c in range(dest.shape[2]):
        v = mixed_guidance(src[..., c], dest[..., c]) if mixed else clone_guidance(src[..., c])
        f, it, r = poisson_solve(dest[..., c], mask, v)
        res[..., c] = f
        its.append(it)
        worst = max(worst, r)
    return res, its, worst


def seam_jump(img, mask):
    """Mean |difference| across pixel pairs that straddle the outline (inside vs outside)."""
    m = mask.astype(bool)
    tot, cnt = 0.0, 0
    for dy, dx in SHIFTS:
        mq = nb(m, dy, dx)
        edge = m & ~mq
        d = np.abs(img - nb(img, dy, dx))
        tot += d[edge].sum()
        cnt += edge.sum() * img.shape[2]
    return tot / cnt


def inner_jump(img, mask):
    """Same statistic for pairs well inside the region (one pixel in from the outline), for scale."""
    m = mask.astype(bool)
    core = m.copy()
    for dy, dx in SHIFTS:
        core &= nb(m, dy, dx)
    return seam_jump(img, core)


# ---- procedural images -------------------------------------------------------------------------
def sky_bricks(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    t = y / h
    sky = np.stack([0.35 + 0.4 * t, 0.55 + 0.3 * t, 0.85 - 0.1 * t], -1)
    row = (y // 18).astype(int)
    xb = (x + 22 * (row % 2)) % 44
    mortar = ((y % 18) < 2) | (xb < 2)
    brick = np.stack([0.62 + 0.05 * np.sin(x * 0.7 + y), 0.32 + 0.03 * np.sin(y * 1.3), 0.24 + 0.0 * x], -1)
    brick = np.where(mortar[..., None], 0.78, brick)
    wall = y > h * 0.45
    return np.where(wall[..., None], brick, sky)


def emblem(h, w, cy, cx, r):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    d = np.hypot(y - cy, x - cx)
    ang = np.arctan2(y - cy, x - cx)
    base = np.stack([0.20 + 0 * x, 0.55 + 0 * x, 0.25 + 0 * x], -1)   # a green card the emblem sits on
    disc = d < r
    rings = 0.5 + 0.5 * np.cos(d * 0.55) * np.cos(6 * ang)
    col = np.stack([0.95 * rings + 0.05, 0.75 * rings + 0.15, 0.2 + 0.2 * rings], -1)
    return np.where(disc[..., None], col, base)


def ink(h, w):
    img = Image.new("L", (w, h), 245)
    d = ImageDraw.Draw(img)
    for k in range(5):
        pts = [(40 + 12 * i, 128 + 14 * math.sin(0.35 * i + k) + 9 * k) for i in range((w - 80) // 12)]
        d.line(pts, fill=20, width=3)
    a = np.asarray(img, float) / 255
    return np.repeat(a[..., None], 3, axis=2)


def to8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="poisson_editing.png")
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    H, W = 200, 280
    dest = sky_bricks(H, W)
    cy, cx = 92, 140
    src = emblem(H, W, cy, cx, 44)
    yy, xx = np.mgrid[0:H, 0:W]
    mask = np.hypot(yy - cy, xx - cx) < 56          # the region covers the emblem plus some green card

    # 1. the discrete system (eq. 7) is solved, and agrees with a dense solve on a small region
    out, its, worst = clone(dest, src, mask)
    small = np.hypot(yy - 40, xx - 40) < 6
    f_cg, _, _ = poisson_solve(dest[..., 0], small, clone_guidance(src[..., 0]))
    idx = np.argwhere(small)
    pos = {tuple(p): i for i, p in enumerate(idx)}
    Am = np.zeros((len(idx), len(idx)))
    bv = np.zeros(len(idx))
    for i, (y, x) in enumerate(idx):
        Am[i, i] = 4
        for dy, dx in SHIFTS:
            q = (y + dy, x + dx)
            bv[i] += src[y, x, 0] - src[q[0], q[1], 0]
            if q in pos:
                Am[i, pos[q]] = -1
            else:
                bv[i] += dest[q[0], q[1], 0]
    f_dense = np.linalg.solve(Am, bv)
    dense_err = np.abs(f_dense - f_cg[small]).max()
    check(1, "eq. 7 solved by CG; matches a dense solve", worst < 1e-9 and dense_err < 1e-9,
          f"relative residual {worst:.1e} after {its} CG iterations ({mask.sum()} pixels); dense vs CG on {len(idx)} pixels {dense_err:.1e}")

    # 2. outside the region nothing changes; across the outline the jump is as small as inside
    untouched = np.abs(out[~mask] - dest[~mask]).max()
    paste = np.where(mask[..., None], src, dest)
    jp, jc, jin = seam_jump(paste, mask), seam_jump(out, mask), inner_jump(out, mask)
    check(2, "seamless: outline jump drops to the level of an ordinary neighbour step",
          untouched == 0 and jc < 0.2 * jp and jc < 2 * jin,
          f"mean jump across the outline: paste {jp:.4f}, clone {jc:.4f} (inside pairs {jin:.4f}); outside max change {untouched}")

    # 3. inside, the clone keeps the source's gradients up to a harmonic correction (eq. 5)
    corr = out[..., 0] - src[..., 0]
    lap = 4 * corr
    for dy, dx in SHIFTS:
        lap -= nb(corr, dy, dx)
    lap_in = np.abs(lap[mask]).max()
    check(3, "f - g is discrete-harmonic inside Omega (correction form, eq. 5)", lap_in < 1e-8,
          f"max |Laplacian of (f - g)| inside {lap_in:.1e}; |f - g| spans {corr[mask].min():+.3f}..{corr[mask].max():+.3f}")

    # 4. adding any discrete-harmonic function to the source changes nothing
    hfun = 0.3 + 0.002 * xx - 0.001 * yy + 1e-5 * ((xx - cx) ** 2 - (yy - cy) ** 2)
    out_h, _, _ = clone(dest, src + hfun[..., None], mask)
    dh = np.abs(out_h - out).max()
    check(4, "brightness, ramps and saddles added to the source are removed", dh < 1e-8,
          f"max change from adding 0.3 + ramp + saddle to the source: {dh:.1e}")

    # 5. cloning the destination into itself is the identity
    same, _, _ = clone(dest, dest, mask)
    check(5, "cloning an image into itself changes nothing", np.abs(same - dest).max() < 1e-8,
          f"max change {np.abs(same - dest).max():.1e}")

    # 6. mixed gradients keep the wall's mortar lines under the ink; plain cloning wipes them
    ink_src = ink(H, W)
    mrect = np.zeros((H, W), bool)
    mrect[110:190, 20:260] = True
    plain, _, _ = clone(dest, ink_src, mrect)
    mixed, _, _ = clone(dest, ink_src, mrect, mixed=True)
    g_dest = np.abs(dest - nb(dest, 1, 0)).sum(-1)
    mortar_edges = mrect & (g_dest > 0.3) & (ink_src[..., 0] > 0.9) & nb(ink_src[..., 0] > 0.9, 1, 0)
    kept_plain = (np.abs(plain - nb(plain, 1, 0)).sum(-1)[mortar_edges] / g_dest[mortar_edges]).mean()
    kept_mixed = (np.abs(mixed - nb(mixed, 1, 0)).sum(-1)[mortar_edges] / g_dest[mortar_edges]).mean()
    ink_px = mrect & (ink_src[..., 0] < 0.2)
    ink_dark = mixed[ink_px].mean() < mixed[mrect & ~ink_px].mean() - 0.15
    check(6, "mixed gradients: mortar edges survive under the ink", kept_mixed > 0.95 and kept_plain < 0.1 and ink_dark,
          f"mortar edge contrast kept: mixed {kept_mixed:.2f}, plain clone {kept_plain:.2f} ({mortar_edges.sum()} edges); ink darker by "
          f"{mixed[mrect & ~ink_px].mean() - mixed[ink_px].mean():.2f}")

    # 7. seamless tiling: a tile whose opposite borders differ wraps without a seam afterwards
    th, tw = 96, 96
    ty, tx = np.mgrid[0:th, 0:tw].astype(float)
    tile = np.stack([0.4 + 0.004 * tx + 0.1 * np.sin(ty * 0.5) * np.sin(tx * 0.3),
                     0.3 + 0.003 * ty + 0.08 * np.cos(tx * 0.4),
                     0.5 + 0.002 * (tx + ty)], -1)
    big = np.zeros((th + 2, tw + 2, 3))   # one ring of fixed values around the tile
    tmask = np.zeros((th + 2, tw + 2), bool)
    tmask[2:th, 2:tw] = True               # the tile's own border rows/columns hold the matched values
    fixed = np.zeros_like(big)
    fixed[1:-1, 1:-1] = tile
    ns = 0.5 * (tile[0] + tile[-1])
    ew = 0.5 * (tile[:, 0] + tile[:, -1])
    fixed[1, 1:-1] = ns
    fixed[-2, 1:-1] = ns
    fixed[1:-1, 1] = ew
    fixed[1:-1, -2] = ew
    corner = 0.25 * (tile[0, 0] + tile[0, -1] + tile[-1, 0] + tile[-1, -1])
    for (cy_, cx_) in ((1, 1), (1, -2), (-2, 1), (-2, -2)):
        fixed[cy_, cx_] = corner
    gsrc = np.zeros_like(big)
    gsrc[1:-1, 1:-1] = tile
    tiled, _, _ = clone(fixed, gsrc, tmask)
    tiled = tiled[1:-1, 1:-1]

    def wrap_jump(t):
        return 0.5 * (np.abs(t[0] - t[-1]).mean() + np.abs(t[:, 0] - t[:, -1]).mean())

    def step(t):
        return 0.5 * (np.abs(np.diff(t, axis=0)).mean() + np.abs(np.diff(t, axis=1)).mean())

    check(7, "seamless tiling: opposite borders match exactly", wrap_jump(tiled) < 1e-12 and wrap_jump(tile) > 5 * step(tile),
          f"wrap jump {wrap_jump(tile):.4f} -> {wrap_jump(tiled):.1e} (ordinary neighbour step {step(tile):.4f})")

    # 8. CG cost grows roughly with the region's width (condition number ~ width^2)
    itn = []
    for rad in (15, 30, 60):
        mk = np.hypot(yy - 100, xx - 140) < rad
        _, it_, _ = poisson_solve(dest[..., 0], mk, clone_guidance(src[..., 0]))
        itn.append(it_)
    ratio = itn[2] / itn[0]
    check(8, "CG iterations grow about linearly with the region's radius", 2.0 < ratio < 6.0 and itn[0] < itn[1] < itn[2],
          f"iterations for radius 15 / 30 / 60: {itn[0]} / {itn[1]} / {itn[2]} (x{ratio:.1f} for 4x the radius)")

    # 9. colour channels are independent scalar problems: swapping channels of the inputs swaps the output
    sw, _, _ = clone(dest[..., ::-1].copy(), src[..., ::-1].copy(), mask)
    check(9, "channels solve independently", np.abs(sw[..., ::-1] - out).max() < 1e-8,
          f"max difference after a channel swap {np.abs(sw[..., ::-1] - out).max():.1e}")

    # 10. render
    tiles2 = np.tile(tile, (2, 2, 1))
    tiles2f = np.tile(tiled, (2, 2, 1))
    panels = [(dest, "destination"), (src, "source (emblem on green card)"), (paste, "direct paste"),
              (out, "seamless clone"), (plain, "ink: plain clone"), (mixed, "ink: mixed gradients")]
    pw, ph = W, H
    img = Image.new("RGB", (3 * pw + 40, 2 * ph + 2 * th + 110), (16, 16, 20))
    d = ImageDraw.Draw(img)
    for i, (p, lab) in enumerate(panels):
        x0, y0 = 10 + (i % 3) * (pw + 10), 24 + (i // 3) * (ph + 24)
        im = Image.fromarray(to8(p))
        if i == 2:
            dd = ImageDraw.Draw(im)
            dd.ellipse((cx - 56, cy - 56, cx + 56, cy + 56), outline=(255, 255, 255))
        img.paste(im, (x0, y0))
        d.text((x0 + 2, y0 - 16), lab, fill=(225, 225, 230))
    y0 = 2 * (ph + 24) + 24
    img.paste(Image.fromarray(to8(tiles2)), (10, y0))
    img.paste(Image.fromarray(to8(tiles2f)), (20 + 2 * tw, y0))
    d.text((12, y0 - 16), "tile repeated 2x2: as is | after Poisson tiling", fill=(225, 225, 230))
    img.save(args.out)
    arr = np.asarray(img).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {img.size[0]}x{img.size[1]}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
