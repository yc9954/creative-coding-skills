"""Falling sand cellular automata (powder games, Noita-style pixel physics), own numpy code.

Two ways to update the grid:
  * sequential scan (what powder games and Noita do): visit cells from the bottom row up so a falling cell
    lands in a row that has already been processed; sand tries down, then down-left / down-right; liquids also
    try sideways; a cell may swap into any lighter fluid (sand sinks through water, oil floats on it). A
    "moved" flag stops a cell being moved twice in one step.
  * Margolus block CA (fully vectorised): split the grid into 2x2 blocks, alternate the block offset every step,
    and replace each block by a lookup table. No scan order at all, so no order bias, and it runs as numpy.

    python3 falling_sand.py --out falling_sand.png        (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np

EMPTY, SAND, WATER, OIL, WALL = 0, 1, 2, 3, 4
DENSITY = np.array([0, 3, 2, 1, 99])          # who may displace whom
FLUID = np.array([True, False, True, True, False])  # cells another one may move into


class Sim:
    """Sequential falling-sand world. grid[y, x], y = 0 at the top."""

    def __init__(self, h, w, seed=0, scan="alternate", diag="random", topdown=False, flag=True):
        self.g = np.zeros((h, w), np.int8)
        self.rng = np.random.default_rng(seed)
        self.scan, self.diag, self.topdown, self.flag = scan, diag, topdown, flag
        self.step_no = 0

    def can(self, a, y, x):
        g = self.g
        h, w = g.shape
        if not (0 <= y < h and 0 <= x < w):
            return False
        b = g[y, x]
        return FLUID[b] and DENSITY[b] < DENSITY[a]

    def swap(self, y, x, y2, x2, moved):
        g = self.g
        g[y, x], g[y2, x2] = g[y2, x2], g[y, x]
        moved[y2, x2] = True
        moved[y, x] = True

    def step(self):
        g = self.g
        h, w = g.shape
        moved = np.zeros_like(g, bool)
        rows = range(h - 1, -1, -1) if not self.topdown else range(h)
        lr = self.scan == "fixed" or self.step_no % 2 == 0
        changed = 0
        for y in rows:
            row = g[y]
            xs = np.nonzero((row == SAND) | (row == WATER) | (row == OIL))[0]
            if len(xs) == 0:
                continue
            if not lr:
                xs = xs[::-1]
            for x in xs:
                if self.flag and moved[y, x]:
                    continue
                a = g[y, x]
                if a not in (SAND, WATER, OIL):
                    continue
                if self.can(a, y + 1, x):
                    self.swap(y, x, y + 1, x, moved); changed += 1; continue
                dirs = (-1, 1)
                if self.diag == "random" and self.rng.random() < 0.5:
                    dirs = (1, -1)
                done = False
                for d in dirs:
                    if self.can(a, y + 1, x + d):
                        self.swap(y, x, y + 1, x + d, moved); changed += 1; done = True; break
                if done or a == SAND:
                    continue
                for d in dirs:                     # liquids flow sideways
                    if self.can(a, y, x + d):
                        self.swap(y, x, y, x + d, moved); changed += 1; break
        self.step_no += 1
        return changed

    def run_until_still(self, max_steps=5000, pour=None):
        for t in range(max_steps):
            if pour:
                pour(self, t)
            if self.step() == 0 and (pour is None or t > 0 and not pour(self, -1)):
                return t
        return max_steps


# ---------------------------------------------------------------- Margolus block CA (sand only)
def margolus_lut():
    """16 block states (bits TL TR BL BR = 8 4 2 1) -> new state, applying: columns fall, then lone top grains
    slide diagonally into an empty bottom cell. The table is mirror-symmetric by construction."""
    lut = np.zeros(16, np.int8)
    for s in range(16):
        tl, tr, bl, br = (s >> 3) & 1, (s >> 2) & 1, (s >> 1) & 1, s & 1
        if tl and not bl: tl, bl = 0, 1
        if tr and not br: tr, br = 0, 1
        if tl and bl and not br and not tr: tl, br = 0, 1
        if tr and br and not bl and not tl: tr, bl = 0, 1
        lut[s] = tl << 3 | tr << 2 | bl << 1 | br
    return lut


LUT = margolus_lut()


def margolus_step(G, t):
    """G: bool sand grid (h, w even). Floor = bottom edge (cells never leave). Offset alternates by step."""
    o = t % 2
    h, w = G.shape
    S = G[o:h - ((h - o) % 2) if (h - o) % 2 else h, o:w - ((w - o) % 2) if (w - o) % 2 else w]
    hh, ww = S.shape
    B = S.reshape(hh // 2, 2, ww // 2, 2).astype(np.int8)
    code = B[:, 0, :, 0] << 3 | B[:, 0, :, 1] << 2 | B[:, 1, :, 0] << 1 | B[:, 1, :, 1]
    n = LUT[code]
    out = np.empty_like(B)
    out[:, 0, :, 0] = (n >> 3) & 1; out[:, 0, :, 1] = (n >> 2) & 1
    out[:, 1, :, 0] = (n >> 1) & 1; out[:, 1, :, 1] = n & 1
    G2 = G.copy()
    G2[o:o + hh, o:o + ww] = out.reshape(hh, ww).astype(bool)
    return G2


# ---------------------------------------------------------------- measurements
def heights(mask):
    h = mask.shape[0]
    filled = mask.any(0)
    top = np.where(filled, mask.argmax(0), h)
    return h - top


def com_offset(mask, x0):
    ys, xs = np.nonzero(mask)
    return xs.mean() - x0


def flank_slope(hgt, x0):
    """Least-squares slope of the right and left flanks (height per column) of a pile centred at x0."""
    out = []
    for side in (1, -1):
        xs = np.arange(x0 + side * 3, x0 + side * 3 + side * 25, side)
        hs = hgt[xs]
        ok = hs > 2
        out.append(abs(np.polyfit(xs[ok], hs[ok], 1)[0]))
    return out


def pour_pile(h, w, n, **kw):
    s = Sim(h, w, **kw)
    x0 = w // 2
    count = [0]
    def pour(sim, t):
        if t < 0:
            return count[0] < n
        if count[0] < n and sim.g[0, x0] == EMPTY:
            sim.g[0, x0] = SAND; count[0] += 1
        return True
    steps = s.run_until_still(20000, pour)
    return s, steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="falling_sand.png")
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    H, W, N = 60, 120, 700
    # 1. pour from one point: grains conserved, pile at 45 degrees (one cell up per cell across)
    s1, steps1 = pour_pile(H, W, N, seed=a.seed)
    hg = heights(s1.g == SAND)
    sl = flank_slope(hg, W // 2)
    check(1, "pour a pile: grains kept, flanks at 45 degrees", (s1.g == SAND).sum() == N and all(0.85 < v < 1.15 for v in sl),
          f"{(s1.g == SAND).sum()}/{N} grains, settled after {steps1} steps, flank slopes {sl[0]:.2f} / {sl[1]:.2f} cells per cell")

    # 2. scan-order bias: release a 10x48 block of sand or water on a floor and see where its centre ends up
    def collapse(mat, seed, **kw):
        s = Sim(60, 120, seed=seed, **kw)
        s.g[-1, :] = WALL; s.g[10:58, 55:65] = mat
        for _ in range(400):
            if s.step() == 0:
                break
        return np.nonzero(s.g == mat)[1].mean() - 59.5
    sf = collapse(SAND, 0, scan="fixed")
    sa = collapse(SAND, 0, scan="alternate")
    wl = collapse(WATER, 0, diag="left", scan="fixed")
    wla = collapse(WATER, 0, diag="left", scan="alternate")
    wr = [collapse(WATER, sd, diag="random", scan="alternate") for sd in range(3)]
    check(2, "scan-order bias", sf > 3 and abs(sa) < 0.5 and wl < -5 and wla < -5 and abs(np.mean(wr)) < 2.5,
          f"centre shift in cells: sand, rows always left to right {sf:+.2f}, alternating {sa:+.2f}; water, left "
          f"tried first {wl:+.2f} (fixed rows) and {wla:+.2f} (alternating rows); water, random side and alternating "
          f"rows {', '.join(f'{v:+.2f}' for v in wr)}")

    # 3. a grain must move one row per step: bottom-up scans give that for free, top-down scans need the moved flag
    res = {}
    for td, fl in ((False, False), (True, True), (True, False)):
        s = Sim(50, 5, topdown=td, flag=fl)
        s.g[0, 2] = SAND
        t = 0
        while s.g[49, 2] != SAND and t < 200:
            s.step(); t += 1
        res[(td, fl)] = t
    check(3, "one row per step", res[(False, False)] == 49 and res[(True, True)] == 49 and res[(True, False)] == 1,
          f"steps for a grain to fall 49 rows: bottom-up {res[(False, False)]}, top-down with moved flag "
          f"{res[(True, True)]}, top-down without it {res[(True, False)]} (teleports)")

    # 4. water levels out flat in a U-shaped container
    s = Sim(40, 40, seed=a.seed)
    s.g[:, 0] = WALL; s.g[:, -1] = WALL; s.g[-1, :] = WALL
    s.g[2:22, 1:8] = WATER                     # a tall block of water against the left wall
    nw = (s.g == WATER).sum()
    for _ in range(1500):
        last = s.step()
    hw = heights((s.g == WATER) | (s.g == WALL))[1:-1]
    check(4, "water spreads to a flat level", (s.g == WATER).sum() == nw and np.ptp(hw) <= 1,
          f"{nw} water cells kept, surface heights {hw.min()}..{hw.max()} across 38 columns after 1500 steps; "
          f"never fully still ({last} sideways moves in the last step: a part-filled top row keeps sliding)")

    # 5. density: sand sinks through water, oil floats on top
    s = Sim(40, 20, seed=a.seed)
    s.g[:, 0] = WALL; s.g[:, -1] = WALL; s.g[-1, :] = WALL
    s.g[20:39, 1:19] = WATER
    s.g[2:6, 1:19] = SAND
    s.g[8:12, 1:19] = OIL
    for _ in range(600):
        if s.step() == 0:
            break
    def mean_y(m):
        return np.nonzero(s.g == m)[0].mean()
    ys, yw, yo = mean_y(SAND), mean_y(WATER), mean_y(OIL)
    counts = [int((s.g == m).sum()) for m in (SAND, WATER, OIL)]
    check(5, "density layering: sand under water under oil", ys > yw > yo and counts == [72, 342, 72],
          f"mean row (bigger = lower) sand {ys:.1f}, water {yw:.1f}, oil {yo:.1f}; counts {counts}")

    # 6. Margolus block CA: table is mirror-symmetric and never creates or destroys grains
    mir = lambda s: ((s >> 3) & 1) << 2 | ((s >> 2) & 1) << 3 | ((s >> 1) & 1) | (s & 1) << 1
    sym = all(LUT[mir(s)] == mir(LUT[s]) for s in range(16))
    cons = all(bin(LUT[s]).count("1") == bin(s).count("1") for s in range(16))
    idem = all(LUT[LUT[s]] == LUT[s] for s in range(16))
    check(6, "block rule: mirror-symmetric, conserves grains, settled blocks stay", sym and cons and idem,
          f"mirror {sym}, conserving {cons}, LUT(LUT(s)) = LUT(s) {idem}")

    # 7. Margolus pour: 45-degree pile, symmetric, grains kept
    G = np.zeros((H, W), bool)
    x0 = W // 2
    poured, t = 0, 0
    still = 0
    while still < 4 and t < 20000:
        if poured < N and not G[0, x0]:
            G[0, x0] = True; poured += 1
        G2 = margolus_step(G, t)
        still = still + 1 if (np.array_equal(G2, G) and poured == N) else 0
        G = G2; t += 1
    hm = heights(G)
    slm = flank_slope(hm, x0)
    co = com_offset(G, x0 - 0.5)
    check(7, "Margolus pour: grains kept, 45-degree flanks, symmetric", G.sum() == N and all(0.8 < v < 1.2 for v in slm) and abs(co) < 1.0,
          f"{G.sum()}/{N} grains, still after {t} steps, slopes {slm[0]:.2f} / {slm[1]:.2f}, centre offset {co:+.2f}")

    # 8. Margolus speed: whole grid, no Python loop over cells
    rng = np.random.default_rng(a.seed)
    Big = rng.random((400, 600)) < 0.25
    Big[300:, :] = False
    tb = time.time()
    for t in range(400):
        Big = margolus_step(Big, t)
    dt = time.time() - tb
    s = Sim(400, 600, seed=1)
    s.g[:300] = np.where(np.random.default_rng(a.seed).random((300, 600)) < 0.25, SAND, EMPTY)
    tq = time.time(); s.step(); dq = time.time() - tq
    check(8, "Margolus is vectorised", dt / 400 < dq / 5,
          f"400x600 grid: {dt / 400 * 1000:.1f} ms per block step vs {dq * 1000:.0f} ms per sequential Python step")

    # 9. deterministic per seed, different per seed
    sa, _ = pour_pile(40, 60, 200, seed=7)
    sb, _ = pour_pile(40, 60, 200, seed=7)
    sc, _ = pour_pile(40, 60, 200, seed=8)
    check(9, "same seed, same pile", np.array_equal(sa.g, sb.g) and not np.array_equal(sa.g, sc.g),
          f"rerun identical {np.array_equal(sa.g, sb.g)}, other seed differs {not np.array_equal(sa.g, sc.g)}")

    # 10. render: a funnel scene with all materials, plus the Margolus grid and the two poured piles
    scene = Sim(190, 160, seed=a.seed)
    g = scene.g
    g[-1, :] = WALL; g[:, 0] = WALL; g[:, -1] = WALL
    for i in range(56):                               # a two-cell-thick funnel with a 10-cell neck
        for dy in (0, 1):
            g[60 + i + dy, 18 + i] = WALL
            g[60 + i + dy, 141 - i] = WALL
    for i in range(30):                               # a shelf under the neck that splits the stream
        g[150, 65 + i] = WALL
    rr = np.random.default_rng(a.seed)
    for t in range(900):
        if t < 520:
            for x in (55, 56, 57, 104, 105):
                if g[1, x] == EMPTY: g[1, x] = SAND
            if g[1, 30] == EMPTY: g[1, 30] = WATER
            if t % 2 == 0 and g[1, 130] == EMPTY: g[1, 130] = OIL
        scene.step()
    pal = np.array([[18, 18, 24], [222, 190, 120], [60, 130, 220], [150, 90, 40], [90, 90, 100]], float)
    jitter = rr.uniform(0.82, 1.1, g.shape)[..., None]
    img = np.clip(pal[g] * np.where((g == SAND)[..., None], jitter, 1.0), 0, 255).astype(np.uint8)
    from PIL import Image, ImageDraw
    A = Image.fromarray(img).resize((640, 760), Image.NEAREST)
    yy, xx = np.mgrid[0:300, 0:420]
    Cl = np.zeros((300, 420), bool)
    r2 = np.random.default_rng(a.seed)
    for _ in range(14):
        cy, cx, rad = r2.integers(20, 160), r2.integers(30, 390), r2.integers(8, 26)
        Cl |= (yy - cy) ** 2 + (xx - cx) ** 2 < rad ** 2
    for t in range(140):
        Cl = margolus_step(Cl, t)
    Bimg = np.where(Cl, 225, 20).astype(np.uint8)
    B = Image.fromarray(np.stack([Bimg, (Bimg * 0.85).astype(np.uint8), (Bimg * 0.55).astype(np.uint8)], -1))
    P = np.zeros((H, W, 3), np.uint8); P[s1.g == SAND] = (222, 190, 120)
    Q = np.zeros((H, W, 3), np.uint8); Q[G] = (120, 200, 160)
    canvas = Image.new("RGB", (1110, 830), (15, 15, 18))
    canvas.paste(A, (20, 50)); canvas.paste(B, (680, 50))
    canvas.paste(Image.fromarray(P).resize((420, 210), Image.NEAREST), (680, 380))
    canvas.paste(Image.fromarray(Q).resize((420, 210), Image.NEAREST), (680, 610))
    d = ImageDraw.Draw(canvas)
    d.text((20, 30), "sequential scan: sand, water, oil through a funnel (bottom-up, alternating rows, moved flag)", fill=(220, 220, 220))
    d.text((680, 30), "Margolus 2x2 block CA (numpy): sand discs, 140 steps into the fall", fill=(220, 220, 220))
    d.text((680, 360), f"poured pile, sequential scan: flanks {sl[0]:.2f} / {sl[1]:.2f} cells per cell", fill=(220, 220, 220))
    d.text((680, 590), f"poured pile, Margolus: flanks {slm[0]:.2f} / {slm[1]:.2f}", fill=(220, 220, 220))
    canvas.save(a.out)
    im = np.asarray(canvas.convert("L"), float)
    check(10, "render", im.std() > 20, f"{a.out} {canvas.size[0]}x{canvas.size[1]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
