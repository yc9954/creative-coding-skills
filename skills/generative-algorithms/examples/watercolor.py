"""Generative watercolour: many faint, slightly different deformed polygons stacked (after Tyler Hobbs's guide).

    deform(polygon): for each edge A-C take the midpoint B, move it by a Gaussian step, replace A-C by A-B', B'-C;
                     repeat on the new edges to a depth. Each edge carries its own spread: children inherit it,
                     shrunk a little and jittered, so a low-spread side stays crisp and a high-spread side bleeds.
    base   = deform the input about 7 times
    layer  = deform the base 4-5 more times, draw at ~4% opacity; 30-100 layers
    texture: a mask of ~1000 small circles (diameter ~ Gaussian(0.03 W, 0.02 W)) intersected with each layer
    colour: interleave layers of different colours (5 red, 5 yellow, 5 red ...) rather than mixing them

Own numpy + Pillow code (Pillow only rasterises the polygons and circles).
    python3 watercolor.py --out watercolor.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np
from PIL import Image, ImageDraw


def deform(P, S, rng, rounds=1, shrink=(0.75, 0.9)):
    """P: (n, 2) closed polygon, S: (n,) spread of edge i (P[i] -> P[i+1]). One round doubles the vertices."""
    for _ in range(rounds):
        nxt = np.roll(P, -1, 0)
        mid = 0.5 * (P + nxt) + rng.normal(size=P.shape) * S[:, None]
        Q = np.empty((2 * len(P), 2)); Q[0::2] = P; Q[1::2] = mid
        T = np.repeat(S, 2) * rng.uniform(*shrink, 2 * len(S))
        P, S = Q, T
    return P, S


def area(P):
    return 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])


def poly_mask(P, W, H, ss=2):
    im = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(im).polygon([(float(x) * ss, float(y) * ss) for x, y in P], fill=255)
    return np.asarray(im.resize((W, H), Image.BILINEAR), float) / 255


def texture_mask(rng, W, H, n=1000, mean=0.03, sd=0.02):
    im = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(im)
    d = rng.normal(mean, sd, n) * W
    d = d[d > 0]
    for r, (x, y) in zip(d / 2, rng.uniform(0, 1, (len(d), 2)) * [W, H]):
        dr.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return np.asarray(im, float) / 255, d / W


def paint(canvas, base, S, color, rng, layers=40, alpha=0.04, extra=4, texture=True):
    H, W, _ = canvas.shape
    col = np.asarray(color, float)
    for _ in range(layers):
        P, _ = deform(base, S, rng, extra)
        m = poly_mask(P, W, H)
        if texture:
            tm, _ = texture_mask(rng, W, H)
            m = np.minimum(m, tm)              # intersection: the darker of the two masks
        a = alpha * m[..., None]
        canvas[:] = canvas * (1 - a) + col * a
    return canvas


def regular(cx, cy, r, n=10, rot=0.0):
    t = rot + np.arange(n) * 2 * np.pi / n
    return np.c_[cx + r * np.cos(t), cy + r * np.sin(t)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="watercolor.png")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    rng = np.random.default_rng(a.seed)
    W = H = 360
    P0 = regular(180, 180, 90, 10)

    # 1 vertex count doubles per round
    counts = [len(deform(P0, np.full(10, 5.0), rng, k)[0]) for k in range(8)]
    check(1, "vertex count", counts == [10 * 2 ** k for k in range(8)], f"after 0..7 rounds: {counts}")

    # 2 zero spread changes nothing: new points sit on the old edges, area exact
    Pz, _ = deform(P0, np.zeros(10), rng, 7)
    check(2, "zero spread", abs(area(Pz) - area(P0)) < 1e-9, f"7 rounds with spread 0: {len(Pz)} vertices, area {area(Pz):.9f} vs {area(P0):.9f}")

    # 3 unbiased: mean area change is ~0 for isotropic Gaussian steps (area is linear in each step)
    ch = np.array([area(deform(P0, np.full(10, 6.0), rng, 7)[0]) / area(P0) - 1 for _ in range(400)])
    sem = ch.std() / np.sqrt(len(ch))
    check(3, "area unbiased", abs(ch.mean()) < 3 * sem and ch.std() > 0.01,
          f"400 deformations (spread 6 px, 7 rounds): area change mean {ch.mean():+.4f} +- {sem:.4f}, spread {ch.std():.3f}")

    # 4 per-edge spread: a low-spread side stays crisp, a high-spread side bleeds
    sq = np.array([[100, 100], [260, 100], [260, 260], [100, 260]], float)
    Ssq = np.array([0.5, 14.0, 0.5, 14.0])          # bottom/top edges crisp in y, right/left edges soft in x
    r4 = np.random.default_rng(3)
    base, Sb = deform(sq, Ssq, r4, 5)
    acc = np.zeros((H, W))
    for _ in range(60):
        P, _ = deform(base, Sb, r4, 4)
        acc += poly_mask(P, W, H)
    acc /= 60

    def width(profile):
        p = (profile - profile.min()) / (np.ptp(profile) + 1e-12)
        return np.count_nonzero((p > 0.1) & (p < 0.9))
    w_crisp = np.mean([width(acc[60:140, c]) for c in range(150, 210)])          # across the top edge (y ~ 100)
    w_soft = np.mean([width(acc[r, 220:300]) for r in range(150, 210)])          # across the right edge (x ~ 260)
    check(4, "crisp vs soft edges", w_soft > 3 * w_crisp, f"10-90% fade width across a low-spread edge {w_crisp:.1f} px, across a high-spread edge {w_soft:.1f} px")

    # 5 opacity build-up: a pixel every layer covers reaches 1 - (1 - a)^N
    can = np.zeros((H, W, 3)); can[:] = 1.0
    N, al = 50, 0.04
    paint(can, deform(P0, np.full(10, 4.0), rng, 7)[0], np.full(1280, 0.5), (0.1, 0.3, 0.8), rng, N, al, 4, texture=False)
    cov = (1 - can[180, 180, 0]) / (1 - 0.1)
    check(5, "opacity build-up", abs(cov - (1 - (1 - al) ** N)) < 1e-6, f"centre pixel coverage {cov:.6f} after {N} layers at {al}: 1 - (1 - a)^N = {1 - (1 - al) ** N:.6f}")

    # 6 texture mask: circle sizes as asked, and the mask thins the paint
    tm, dd = texture_mask(rng, W, H)
    can2 = np.ones((H, W, 3))
    paint(can2, deform(P0, np.full(10, 4.0), rng, 7)[0], np.full(1280, 0.5), (0.1, 0.3, 0.8), rng, N, al, 4, texture=True)
    cov2 = (1 - can2[150:210, 150:210, 0]).mean() / 0.9
    import math
    al_ = -0.03 / 0.02
    pdf, cdf = math.exp(-al_ * al_ / 2) / math.sqrt(2 * math.pi), 0.5 * (1 + math.erf(-al_ / math.sqrt(2)))
    tmean = 0.03 + 0.02 * pdf / cdf                       # mean of the Gaussian cut at 0
    check(6, "texture mask", abs(dd.mean() - tmean) < 0.0015 and 0.012 < dd.std() < 0.02 and cov2 < 0.9 * cov and tm.mean() > 0.2,
          f"{len(dd)} of 1000 circles kept (negative diameters dropped), diameter mean {dd.mean():.4f} W (cut Gaussian expects {tmean:.4f}, not 0.03), "
          f"sd {dd.std():.4f} W; mask covers {tm.mean():.0%}; "
          f"centre coverage {cov2:.3f} with the mask vs {cov:.3f} without")

    # 7 interleaving: compositing order matters; alternating colours sits nearer an even mix
    def stack(order):
        c = np.ones(3)
        for col in order:
            c = c * (1 - 0.06) + np.asarray(col) * 0.06
        return c
    red, yel = (0.85, 0.15, 0.1), (0.95, 0.8, 0.1)
    blocks = stack([red] * 15 + [yel] * 15)
    inter = stack(([red] * 5 + [yel] * 5) * 3)
    even = stack([red, yel] * 15)
    check(7, "interleave colours", np.abs(blocks - inter).max() > 0.01 and np.linalg.norm(inter - even) < np.linalg.norm(blocks - even),
          f"30 glazes at 6%: red then yellow {blocks.round(3)}, 5/5 interleaved {inter.round(3)}, strict alternation {even.round(3)} - last glazes dominate")

    # 8 deterministic
    r1, r2 = np.random.default_rng(11), np.random.default_rng(11)
    same = np.array_equal(deform(P0, np.full(10, 5.0), r1, 6)[0], deform(P0, np.full(10, 5.0), r2, 6)[0])
    check(8, "deterministic", same, f"same seed, same polygon: {same}")

    # 9 spreads shrink with depth, so detail gets finer each round
    _, Sd = deform(P0, np.full(10, 8.0), np.random.default_rng(5), 8)
    check(9, "spreads shrink", Sd.max() < 8.0 * 0.9 ** 8 + 1e-12 and Sd.min() > 8.0 * 0.75 ** 8 - 1e-12,
          f"after 8 rounds spreads {Sd.min():.3f}..{Sd.max():.3f} px (start 8, factor 0.75-0.9 per round)")

    # 10 render: a painting + the method panels
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rp = np.random.default_rng(a.seed + 1)
    Wp, Hp = 760, 520
    canvas = np.ones((Hp, Wp, 3)) * np.array([0.97, 0.95, 0.9])
    blobs = [((220, 230), 150, (0.82, 0.18, 0.15)), ((470, 200), 130, (0.95, 0.72, 0.12)), ((380, 360), 140, (0.15, 0.35, 0.65)),
             ((600, 380), 90, (0.2, 0.55, 0.4)), ((150, 410), 80, (0.55, 0.25, 0.5))]
    bases = []
    for (cx, cy), r, col in blobs:
        Pb = regular(cx, cy, r, 9, rp.uniform(0, 1))
        Sp = rp.uniform(3, 18, 9)
        b, Sb_ = deform(Pb, Sp, rp, 7)
        bases.append((b, Sb_, col))
    for rep in range(3):                     # interleave colours: a few layers of each, three times
        for b, Sb_, col in bases:
            paint(canvas, b, Sb_, col, rp, layers=12, alpha=0.04, extra=4, texture=True)
    fig = plt.figure(figsize=(11.2, 7.6), dpi=100, facecolor="#0f0f12")
    ax = fig.add_axes([0.01, 0.3, 0.62, 0.66]); ax.imshow(np.clip(canvas, 0, 1)); ax.set_axis_off()
    ax.set_title("5 blobs x 36 layers at 4%, texture-masked, colours interleaved", color="#ddd", fontsize=9)
    ax = fig.add_axes([0.65, 0.62, 0.33, 0.34], facecolor="#f6f2e8")
    rr = np.random.default_rng(2)
    for k, c in zip((0, 2, 4, 7), ("#bbb", "#888", "#555", "#c33")):
        Pk, _ = deform(P0, np.full(10, 10.0), rr, k)
        Pk = np.vstack([Pk, Pk[:1]])
        ax.plot(Pk[:, 0], Pk[:, 1], color=c, lw=0.9, label=f"{k} rounds")
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([]); ax.legend(fontsize=6)
    ax.set_title("recursive midpoint deformation", color="#ddd", fontsize=8)
    ax = fig.add_axes([0.65, 0.3, 0.33, 0.28]); ax.imshow(acc, cmap="Greys", vmin=0, vmax=1); ax.set_axis_off()
    ax.set_title(f"per-edge spread: crisp top/bottom ({w_crisp:.0f} px), soft sides ({w_soft:.0f} px)", color="#ddd", fontsize=8)
    ax = fig.add_axes([0.05, 0.04, 0.4, 0.2], facecolor="#0f0f12")
    for i_, (lab, c) in enumerate((("red then yellow", blocks), ("5/5 interleaved", inter), ("alternating", even))):
        ax.add_patch(plt.Rectangle((i_ * 1.1, 0), 1, 1, color=np.clip(c, 0, 1)))
        ax.text(i_ * 1.1 + 0.5, -0.25, lab, color="#ccc", fontsize=7, ha="center")
    ax.set_xlim(-0.1, 3.3); ax.set_ylim(-0.5, 1.1); ax.set_axis_off()
    ax.set_title("same 30 glazes, different order", color="#ddd", fontsize=8)
    ax = fig.add_axes([0.52, 0.06, 0.44, 0.18], facecolor="#0f0f12")
    ax.hist(ch, bins=30, color="#7fd3ff")
    ax.axvline(0, color="#ff9e4a", lw=1)
    ax.tick_params(colors="#aaa", labelsize=6)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.set_title("area change of 400 deformations: centred on 0", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
