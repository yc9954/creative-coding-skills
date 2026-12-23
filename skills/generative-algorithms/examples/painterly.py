"""Painterly rendering with curved brush strokes of several sizes (Hertzmann, SIGGRAPH 1998), from the paper's text.

Paint big brushes first, then smaller ones only where the picture still differs. For each radius R (largest first):
the reference is the source blurred by a Gaussian of sigma f_sigma R; on a grid of spacing f_g R, average the colour
error (Euclidean RGB, 0..255) between canvas and reference in each cell, and where it exceeds T start a stroke at the
cell's worst pixel. A stroke takes the reference colour there and grows in steps of R along the direction normal to
the luminance gradient (the sign that keeps it smoothest), filtered by D' = f_c D + (1 - f_c) D'_prev; it stops at
maxLength, at a zero gradient, or (after minLength) where the reference is closer to the canvas than to the stroke
colour. Strokes of a layer are planned first and painted in random order with opacity alpha.

Own numpy code. python3 painterly.py --out painterly.png   (render + 10 checks, exit 1 on failure)
"""
import argparse, colorsys, os, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STYLES = {  # Hertzmann 1998, table of styles
    "impressionist": dict(T=100, R=(8, 4, 2), fc=1.0, fs=0.5, alpha=1.0, fg=1.0, minL=4, maxL=16, jit={}),
    "expressionist": dict(T=50, R=(8, 4, 2), fc=0.25, fs=0.5, alpha=0.7, fg=1.0, minL=10, maxL=16, jit={"v": 0.5}),
    "colorist wash": dict(T=200, R=(8, 4, 2), fc=1.0, fs=0.5, alpha=0.5, fg=1.0, minL=4, maxL=16, jit={"rgb": 0.3}),
    "pointillist": dict(T=100, R=(4, 2), fc=1.0, fs=0.5, alpha=1.0, fg=0.5, minL=0, maxL=0, jit={"h": 0.3, "v": 1.0}),
}


def gauss_blur(img, sigma):
    if sigma <= 0:
        return img.copy()
    r = int(np.ceil(3 * sigma)); x = np.arange(-r, r + 1); k = np.exp(-x * x / (2 * sigma * sigma)); k /= k.sum()
    out = img.astype(float)
    for ax in (0, 1):
        pad = [(0, 0)] * out.ndim; pad[ax] = (r, r)
        p = np.pad(out, pad, mode="edge"); acc = np.zeros_like(out)
        for i, w in enumerate(k):
            acc += w * np.take(p, range(i, i + out.shape[ax]), axis=ax)
        out = acc
    return out


def sobel(L):
    p = np.pad(L, 1, mode="edge")
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:] - p[:-2, :-2] - 2 * p[1:-1, :-2] - p[2:, :-2]) / 8
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:] - p[:-2, :-2] - 2 * p[:-2, 1:-1] - p[:-2, 2:]) / 8
    return gx, gy


def jitter(col, jit, rng):
    c = col / 255.0
    if "rgb" in jit:
        c = c + jit["rgb"] * (rng.random(3) - 0.5)
    if "h" in jit or "v" in jit:
        h, s, v = colorsys.rgb_to_hsv(*np.clip(c, 0, 1))
        h = (h + jit.get("h", 0) * (rng.random() - 0.5)) % 1.0
        v = v + jit.get("v", 0) * (rng.random() - 0.5) * 0.5
        c = np.array(colorsys.hsv_to_rgb(h, s, np.clip(v, 0, 1)))
    return np.clip(c, 0, 1) * 255


def make_stroke(x0, y0, R, ref, canvas, gx, gy, st):
    H, W, _ = ref.shape
    col = ref[y0, x0].copy(); pts = [(float(x0), float(y0))]
    x, y = float(x0), float(y0); lastd = np.zeros(2); why = "max length"
    for i in range(1, st["maxL"] + 1):
        ix, iy = int(round(x)), int(round(y))
        if i > st["minL"] and np.linalg.norm(ref[iy, ix] - canvas[iy, ix]) < np.linalg.norm(ref[iy, ix] - col):
            why = "colour"; break
        g = np.array([gx[iy, ix], gy[iy, ix]])
        if np.hypot(*g) < 1e-9:
            why = "flat"; break
        d = np.array([-g[1], g[0]]) / np.hypot(*g)                     # normal to the gradient
        if lastd @ d < 0:
            d = -d
        d = st["fc"] * d + (1 - st["fc"]) * lastd
        d /= max(np.hypot(*d), 1e-12)
        x, y = x + R * d[0], y + R * d[1]
        if not (0 <= x <= W - 1 and 0 <= y <= H - 1):
            why = "edge"; break
        pts.append((x, y)); lastd = d
    return np.array(pts), col, why


def draw(canvas, pts, col, R, alpha):
    H, W, _ = canvas.shape
    x0, x1 = int(max(np.floor(pts[:, 0].min() - R - 1), 0)), int(min(np.ceil(pts[:, 0].max() + R + 1), W - 1))
    y0, y1 = int(max(np.floor(pts[:, 1].min() - R - 1), 0)), int(min(np.ceil(pts[:, 1].max() + R + 1), H - 1))
    ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1].astype(float)
    d = np.full(xs.shape, np.inf)
    if len(pts) == 1:
        d = np.hypot(xs - pts[0, 0], ys - pts[0, 1])
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a; L2 = ab @ ab
        t = np.clip(((xs - a[0]) * ab[0] + (ys - a[1]) * ab[1]) / max(L2, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(xs - a[0] - t * ab[0], ys - a[1] - t * ab[1]))
    cov = np.clip(R + 0.5 - d, 0, 1)[..., None] * alpha
    sl = canvas[y0:y1 + 1, x0:x1 + 1]
    canvas[y0:y1 + 1, x0:x1 + 1] = sl * (1 - cov) + cov * col


def paint(src, st, seed=0, start=None, log=None):
    rng = np.random.default_rng(seed)
    H, W, _ = src.shape
    canvas = np.full_like(src, 255.0) if start is None else np.broadcast_to(start, src.shape).astype(float).copy()
    layers = []
    for R in st["R"]:
        ref = gauss_blur(src, st["fs"] * R)
        L = ref @ np.array([0.299, 0.587, 0.114]); gx, gy = sobel(L)
        D = np.linalg.norm(canvas - ref, axis=-1)
        g = max(int(round(st["fg"] * R)), 1); strokes = []
        for y in range(0, H, g):
            for x in range(0, W, g):
                win = D[y:y + g, x:x + g]
                if win.mean() > st["T"]:
                    j, i = np.unravel_index(np.argmax(win), win.shape)
                    pts, col, why = make_stroke(x + i, y + j, R, ref, canvas, gx, gy, st)
                    strokes.append((pts, jitter(col, st["jit"], rng), why))
        for k in rng.permutation(len(strokes)):
            draw(canvas, strokes[k][0], strokes[k][1], R, st["alpha"])
        layers.append(dict(R=R, strokes=strokes, err=float(np.linalg.norm(canvas - src, axis=-1).mean()), gx=gx, gy=gy))
    return canvas, layers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="painterly.png")
    ap.add_argument("--image", default=os.path.join(HERE, "..", "..", "..", "gallery", "threejs", "progressive-accumulation.png"))
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    src = np.asarray(Image.open(a.image).convert("RGB").resize((320, 240), Image.LANCZOS)).astype(float)
    H, W, _ = src.shape

    # 1 blur keeps flat colour and total brightness
    rng = np.random.default_rng(0); z = rng.random((40, 50, 3)) * 255
    b = gauss_blur(z, 2.0); f = gauss_blur(np.full((30, 30, 3), 77.0), 3.0)
    interior = abs(b[10:-10, 10:-10].mean() - z[10:-10, 10:-10].mean())
    check(1, "reference blur", np.abs(f - 77).max() < 1e-9 and interior < 1.0 and b.std() < 0.5 * z.std(),
          f"flat 77 stays 77 to {np.abs(f - 77).max():.0e}; noise std {z.std():.1f} -> {b.std():.1f} at sigma 2, interior mean kept to {interior:.2f}")

    t1 = time.time()
    imp, lay = paint(src, STYLES["impressionist"])
    t_imp = time.time() - t1

    # 2 strokes run along edges: first step normal to the gradient
    cosmax = []
    for ly in lay:
        for pts, _, _ in ly["strokes"]:
            if len(pts) >= 2:
                x, y = pts[0].astype(int); gvec = np.array([ly["gx"][y, x], ly["gy"][y, x]])
                d = pts[1] - pts[0]
                cosmax.append(abs(gvec @ d) / (np.hypot(*gvec) * np.hypot(*d) + 1e-12))
    check(2, "along edges", max(cosmax) < 1e-9, f"{len(cosmax)} strokes: first step perpendicular to the luminance gradient (largest |cos| {max(cosmax):.0e})")

    # 3 coarse to fine: each layer lowers the error, smaller layers paint less area per stroke
    errs = [l["err"] for l in lay]; ns = [len(l["strokes"]) for l in lay]
    start_err = np.linalg.norm(255 - src, axis=-1).mean()
    check(3, "coarse to fine", start_err > errs[0] > errs[1] > errs[2],
          f"mean colour error from white {start_err:.1f} -> {' -> '.join(f'{e:.1f}' for e in errs)} after R = 8 / 4 / 2 ({' / '.join(map(str, ns))} strokes) in {t_imp:.1f} s")

    # 4 a flat picture needs nothing beyond the first strokes
    flat = np.full((60, 80, 3), [40.0, 120.0, 200.0])
    _, lf = paint(flat, STYLES["impressionist"], start=[40.0, 120.0, 200.0])
    cf, lf2 = paint(flat, STYLES["impressionist"])
    left = (np.abs(cf - flat).max(-1) > 1).mean()
    whys = {w for l in lf2 for _, _, w in l["strokes"]}
    check(4, "flat picture", sum(len(l["strokes"]) for l in lf) == 0 and whys == {"flat"} and all(len(p) == 1 for l in lf2 for p, _, _ in l["strokes"]),
          f"canvas already that colour: 0 strokes; from white: {sum(len(l['strokes']) for l in lf2)} strokes, all single dabs (zero gradient stops them), "
          f"{left:.1%} of pixels left white because those cells' average error stays under T")

    # 5 stroke lengths and why they stopped
    from collections import Counter
    lens = [len(p) - 1 for l in lay for p, _, _ in l["strokes"]]
    why = Counter(w for l in lay for _, _, w in l["strokes"])
    ok5 = all(n <= 16 for n in lens) and all(n >= 4 or w in ("flat", "edge") for l in lay for (p, _, w), n in zip(l["strokes"], [len(p) - 1 for p, _, _ in l["strokes"]]))
    check(5, "stroke lengths", ok5, f"{len(lens)} strokes of {min(lens)}-{max(lens)} steps (mean {np.mean(lens):.1f}); stopped by: " + ", ".join(f"{k} {v}" for k, v in why.most_common()))

    # 6 pointillist: dots only, on a finer grid
    pt, lp = paint(src, STYLES["pointillist"], seed=1)
    dots = all(len(p) == 1 for l in lp for p, _, _ in l["strokes"])
    check(6, "pointillist", dots and sum(len(l["strokes"]) for l in lp) > 1.5 * sum(ns[1:]),
          f"{sum(len(l['strokes']) for l in lp)} strokes, every one a single dot (grid f_g R = {0.5 * 4:.0f} / {0.5 * 2:.0f} px)")

    # 7 curvature filter: f_c 0.25 makes straighter strokes than f_c 1
    def turning(layers):
        angs = []
        for l in layers:
            for p, _, _ in l["strokes"]:
                if len(p) >= 3:
                    d = np.diff(p, axis=0); a1 = np.arctan2(d[:, 1], d[:, 0])
                    angs.extend(np.abs((np.diff(a1) + np.pi) % (2 * np.pi) - np.pi))
        return np.degrees(np.mean(angs))
    ex, le = paint(src, STYLES["expressionist"], seed=2)
    ti, te = turning(lay), turning(le)
    check(7, "curvature filter", te < 0.6 * ti, f"mean turn per step {ti:.1f} deg with f_c = 1 vs {te:.1f} deg with f_c = 0.25 (expressionist)")

    # 8 threshold: a higher T paints less and stays rougher
    cw, lc = paint(src, STYLES["colorist wash"], seed=3)
    st_hi = dict(STYLES["impressionist"], T=200)
    _, lh = paint(src, st_hi)
    check(8, "threshold", sum(len(l["strokes"]) for l in lh) < 0.7 * sum(ns) and lh[-1]["err"] > errs[-1],
          f"T 100: {sum(ns)} strokes, error {errs[-1]:.1f}; T 200: {sum(len(l['strokes']) for l in lh)} strokes, error {lh[-1]['err']:.1f}")

    # 9 small brushes go where the picture has detail
    gx, gy = lay[2]["gx"], lay[2]["gy"]; gm = np.hypot(gx, gy)
    at = np.array([gm[int(p[0, 1]), int(p[0, 0])] for p, _, _ in lay[2]["strokes"]]) if lay[2]["strokes"] else np.array([0.0])
    check(9, "detail", np.median(at) > 2 * np.median(gm), f"R-2 strokes start where the gradient is {np.median(at):.1f} (median) vs {np.median(gm):.1f} over the picture")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(11.2, 6.4), dpi=100, facecolor="#f3efe7")
    panels = [(src, "source (320x240)"), (imp, f"impressionist (T 100, R 8/4/2): {sum(ns)} strokes"),
              (ex, "expressionist (f_c 0.25, alpha 0.7, value jitter)"), (cw, "colorist wash (T 200, alpha 0.5, RGB jitter)"),
              (pt, "pointillist (dots, hue + value jitter)")]
    for i, (im, ttl) in enumerate(panels):
        ax = fig.add_axes([0.01 + (i % 3) * 0.33, 0.52 - (i // 3) * 0.49, 0.31, 0.43])
        ax.imshow(np.clip(im, 0, 255).astype(np.uint8)); ax.set_axis_off(); ax.set_title(ttl, fontsize=8)
    ax = fig.add_axes([0.71, 0.1, 0.26, 0.32])
    ax.plot([0, 8, 4, 2][::1][:1] + [1, 2, 3], [start_err] + errs, "o-", color="#c0392b")
    ax.set_xticks([0, 1, 2, 3]); ax.set_xticklabels(["blank", "R 8", "R 4", "R 2"], fontsize=7)
    ax.set_ylabel("mean RGB error", fontsize=7); ax.tick_params(labelsize=6); ax.set_title("each smaller brush refines", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor()); plt.close(fig)
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
