#!/usr/bin/env python3
"""Seam carving: content-aware resizing that removes or inserts the least noticeable paths of pixels.

A vertical seam is one pixel per row, each within one column of the one above. Dynamic programming finds
the cheapest seam in O(H W):
  * backward energy (Avidan and Shamir 2007): e = |dI/dx| + |dI/dy|,
        M(i, j) = e(i, j) + min(M(i-1, j-1), M(i-1, j), M(i-1, j+1));
  * forward energy (Rubinstein, Shamir and Avidan 2008): the cost of the edges the removal CREATES,
        C_U = |I(i, j+1) - I(i, j-1)|, C_L = C_U + |I(i-1, j) - I(i, j-1)|, C_R = C_U + |I(i-1, j) - I(i, j+1)|,
        M(i, j) = P(i, j) + min(M(i-1, j-1) + C_L, M(i-1, j) + C_U, M(i-1, j+1) + C_R).
Removing k seams shrinks the width by k; enlarging finds the first k seams that removal would take and
duplicates each of them once (duplicating the single best seam k times only stretches it); a mask with a
large negative energy removes an object. Heights: transpose. Our own NumPy code written from the papers.

  python3 seam_carving.py --selftest                       # 10 checks, about 5 s
  python3 seam_carving.py --out seam_carving.png [--input photo.png]    # panels: seams, carved, scaled, enlarged
  python3 seam_carving.py --input in.png --width 0.7 --save out.png [--energy backward]
"""
import argparse
import itertools
import sys
import time
import numpy as np
from PIL import Image, ImageDraw

BIG = 1e6

# ---------------------------------------------------------------- the technique


def luminance(img):
    return img[..., :3] @ np.array([0.299, 0.587, 0.114]) if img.ndim == 3 else img.astype(float)


def backward_energy(L):
    """e1 = |dI/dx| + |dI/dy| with central differences (edges replicated)."""
    P = np.pad(L, 1, mode="edge")
    return 0.5 * (np.abs(P[1:-1, 2:] - P[1:-1, :-2]) + np.abs(P[2:, 1:-1] - P[:-2, 1:-1]))


FREE_BORDER = False   # True: C_U = 0 on the first and last column (exact new-pair cost; degenerates into cropping)


def forward_costs(L):
    """C_U, C_L, C_R per pixel, with the image's edge columns replicated as in the paper's formulas.
    Removing an edge column joins no new horizontal neighbours, so the exact new-pair cost there would be 0;
    with that, every edge column is a free seam and carving turns into cropping (see the selftest)."""
    H, W = L.shape
    left = np.concatenate([L[:, :1], L[:, :-1]], 1); right = np.concatenate([L[:, 1:], L[:, -1:]], 1)
    cu = np.abs(right - left)
    if FREE_BORDER:
        cu[:, 0] = 0; cu[:, -1] = 0
    up = np.concatenate([L[:1], L[:-1]], 0)
    cl = cu + np.abs(up - left); cr = cu + np.abs(up - right)
    return cu, cl, cr


def cumulative(L, energy="forward", P=None):
    """Return M and the step taken into each pixel (-1, 0, +1: column of the row above relative to this one)."""
    H, W = L.shape
    P = np.zeros((H, W)) if P is None else P
    M = np.empty((H, W)); step = np.zeros((H, W), np.int8)
    if energy == "backward":
        e = backward_energy(L) + P
        M[0] = e[0]
        for i in range(1, H):
            prev = M[i - 1]
            c = np.stack([np.concatenate([[np.inf], prev[:-1]]), prev, np.concatenate([prev[1:], [np.inf]])])
            k = np.argmin(c, 0); M[i] = e[i] + c[k, np.arange(W)]; step[i] = k - 1
    else:
        cu, cl, cr = forward_costs(L)
        M[0] = cu[0] + P[0]
        for i in range(1, H):
            prev = M[i - 1]
            c = np.stack([np.concatenate([[np.inf], prev[:-1]]) + cl[i], prev + cu[i],
                          np.concatenate([prev[1:], [np.inf]]) + cr[i]])
            k = np.argmin(c, 0); M[i] = P[i] + c[k, np.arange(W)]; step[i] = k - 1
    return M, step


def find_seam(L, energy="forward", P=None):
    M, step = cumulative(L, energy, P)
    H = L.shape[0]
    seam = np.empty(H, int); seam[-1] = int(np.argmin(M[-1]))
    for i in range(H - 1, 0, -1):
        seam[i - 1] = seam[i] + step[i, seam[i]]
    return seam, float(M[-1, seam[-1]])


def remove_seam(arr, seam):
    H, W = arr.shape[:2]
    keep = np.ones((H, W), bool); keep[np.arange(H), seam] = False
    return arr[keep].reshape((H, W - 1) + arr.shape[2:])


def carve(img, k, energy="forward", mask=None, local=None):
    """Remove k vertical seams. Returns the image and the seams in original column coordinates (k, H).
    mask: +1 protect, -1 remove (adds +-BIG to the energy)."""
    out = img.astype(float); H, W = out.shape[:2]
    idx = np.tile(np.arange(W), (H, 1)); P = None if mask is None else mask.astype(float) * BIG
    seams = []
    for _ in range(k):
        s, _ = find_seam(luminance(out), energy, P)
        if local is not None:
            local.append((s.copy(), out.shape[1]))
        seams.append(idx[np.arange(H), s])
        out = remove_seam(out, s); idx = remove_seam(idx, s)
        if P is not None:
            P = remove_seam(P, s)
    return out, np.array(seams), (None if P is None else P)


def enlarge(img, k, energy="forward"):
    """Insert k seams: the first k that removal would take, each duplicated once (new pixel = mean of the seam
    pixel and its right neighbour, placed right after it)."""
    _, seams, _ = carve(img, k, energy)
    H, W = img.shape[:2]
    out = []
    for i in range(H):
        cols = np.sort(seams[:, i]); row = img[i].astype(float)
        nxt = row[np.minimum(cols + 1, W - 1)]
        out.append(np.insert(row, cols + 1, 0.5 * (row[cols] + nxt), axis=0))
    return np.array(out), seams


def remove_object(img, obj_mask, energy="forward", protect=None):
    """Carve seams with the object's energy at -BIG until no object pixel is left."""
    m = np.where(obj_mask, -1, 0) + (0 if protect is None else np.where(protect, 1, 0))
    out = img.astype(float); n = 0; H = img.shape[0]
    P = m.astype(float) * BIG
    while (P < 0).any():
        s, _ = find_seam(luminance(out), energy, P)
        out = remove_seam(out, s); P = remove_seam(P, s); n += 1
    return out, n


# ---------------------------------------------------------------- test images


def scene(W=240, H=150, seed=0):
    """Smooth sky-to-ground background, three textured discs, diagonal bars (like the bench in the paper)."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(float)
    img = np.zeros((H, W, 3))
    img[..., 0] = 0.55 + 0.15 * y / H; img[..., 1] = 0.7 - 0.1 * y / H; img[..., 2] = 0.85 - 0.3 * y / H
    discs = [(50, 60, 22, (0.85, 0.3, 0.2)), (130, 95, 20, (0.2, 0.45, 0.8)), (195, 55, 16, (0.9, 0.8, 0.25))]
    for cx, cy, r, col in discs:
        d = (x - cx) ** 2 + (y - cy) ** 2 < r * r
        tex = 0.08 * np.sin(x * 0.9) * np.sin(y * 0.7)
        img[d] = np.array(col) + tex[d][:, None]
    return np.clip(img + rng.normal(0, 0.004, img.shape), 0, 1), discs


def lines(W=200, H=120, seed=3):
    """Four 2-px dark lines at a shallow slope over a smooth colour texture with a little noise."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(float)
    img = np.stack([0.6 + 0.2 * np.sin(x / 9) * np.sin(y / 7), 0.65 + 0.15 * np.sin(x / 5 + 1) * np.sin(y / 11), 0.6 + 0 * x], -1)
    img += rng.normal(0, 0.02, img.shape)
    for b in range(4):
        img[np.abs(y - 0.25 * x - 15 - 25 * b) < 1.0] = (0.1, 0.1, 0.15)
    return np.clip(img, 0, 1)


def components(mask):
    """Number of 8-connected components (small images; plain flood fill)."""
    seen = np.zeros_like(mask, bool); H, W = mask.shape; n = 0
    for sy, sx in zip(*np.nonzero(mask)):
        if seen[sy, sx]:
            continue
        n += 1; stack = [(sy, sx)]; seen[sy, sx] = True
        while stack:
            cy, cx = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True; stack.append((ny, nx))
    return n


def bars(W=200, H=120):
    """Smooth gradient with four dark diagonal bars and one disc that has to survive."""
    y, x = np.mgrid[0:H, 0:W].astype(float)
    img = np.stack([0.75 + 0.1 * x / W, 0.75 + 0.05 * y / H, 0.7 + 0 * x], -1)
    for b in range(4):
        u = x - 0.6 * y - 30 - 40 * b
        img[np.abs(u) < 2.0] = (0.15, 0.15, 0.2)
    img[(x - 160) ** 2 + (y - 60) ** 2 < 15 ** 2] = (0.8, 0.2, 0.2)
    return img


# ---------------------------------------------------------------- checks


def path_cost(L, path, energy):
    if energy == "backward":
        e = backward_energy(L)
        return sum(e[i, j] for i, j in enumerate(path))
    cu, cl, cr = forward_costs(L)
    c = cu[0, path[0]]
    for i in range(1, len(path)):
        d = path[i - 1] - path[i]
        c += (cl if d == -1 else cu if d == 0 else cr)[i, path[i]]
    return c


def new_pair_cost(L, seam):
    """Sum of |differences| over neighbour pairs that exist after removing the seam but not before."""
    H, W = L.shape
    idx = remove_seam(np.arange(H * W).reshape(H, W), seam)
    flat = L.ravel(); total = 0.0
    old = set()
    for a, b in [(np.arange(H * W).reshape(H, W)[:, :-1], np.arange(H * W).reshape(H, W)[:, 1:]),
                 (np.arange(H * W).reshape(H, W)[:-1], np.arange(H * W).reshape(H, W)[1:])]:
        old.update(zip(a.ravel().tolist(), b.ravel().tolist()))
    for a, b in [(idx[:, :-1], idx[:, 1:]), (idx[:-1], idx[1:])]:
        for p, q in zip(a.ravel().tolist(), b.ravel().tolist()):
            if (p, q) not in old and (q, p) not in old:
                total += abs(flat[p] - flat[q])
    return total


def disc_aspect(img, col, tol=0.12):
    m = np.all(np.abs(img[..., :3] - np.array(col)) < tol + 0.08, -1)
    ys, xs = np.nonzero(m)
    return (xs.max() - xs.min() + 1) / (ys.max() - ys.min() + 1), m.sum()


def resize(img, w):
    return np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((w, img.shape[0]), Image.BICUBIC)) / 255.0


def selftest():
    ok_all = True
    def check(ok, msg):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(("PASS " if ok else "FAIL ") + msg)
    rng = np.random.default_rng(1)

    # 1. DP = brute force over every 8-connected path
    worst = 0.0
    for t in range(40):
        L = rng.random((6, 5))
        for energy in ("backward", "forward"):
            best = min(path_cost(L, p, energy) for p in
                       ((c0,) + tuple(itertools.accumulate(steps, initial=c0))[1:]
                        for c0 in range(5) for steps in itertools.product((-1, 0, 1), repeat=5))
                       if all(0 <= c < 5 for c in p))
            s, cost = find_seam(L, energy)
            worst = max(worst, abs(cost - best), abs(path_cost(L, s, energy) - best))
    check(worst < 1e-12, f"DP seam = brute-force optimum on 40 random 6x5 grids, backward and forward (max diff {worst:.1e})")

    # 2. forward cost = the energy of the neighbour pairs the removal actually creates (seams off the edge columns)
    worst = 0.0
    for t in range(20):
        L = rng.random((7, 9)); s = [int(rng.integers(1, 8))]
        for _ in range(6):
            s.append(int(np.clip(s[-1] + rng.integers(-1, 2), 1, 7)))
        worst = max(worst, abs(path_cost(L, s, "forward") - new_pair_cost(L, np.array(s))))
    check(worst < 1e-12, f"forward cost of 20 random interior seams = sum of |diff| over the pixel pairs that become neighbours (max diff {worst:.1e})")

    # 3. seams are valid and never reuse a pixel
    img, discs = scene()
    loc = []
    out, seams, _ = carve(img, 60, "forward", local=loc)
    steps_ok = all(np.all(np.abs(np.diff(s)) <= 1) and s.min() >= 0 and s.max() < w for s, w in loc)
    distinct = all(len(set(seams[:, i])) == 60 for i in range(img.shape[0]))
    check(out.shape == (150, 180, 3) and steps_ok and distinct,
          f"60 seams: width 240 -> {out.shape[1]}, every step within one column, no pixel removed twice")

    # 4. objects keep their shape; plain scaling squashes them
    asp = {nm: [disc_aspect(im, d[3])[0] for d in discs] for nm, im in
           [("input", img), ("carved", out), ("scaled", resize(img, 180))]}
    check(all(abs(a - 1) < 0.1 for a in asp["carved"]) and all(a < 0.8 for a in asp["scaled"]),
          "disc width/height after 25% narrower: " + ", ".join(f"{k} {' '.join(f'{a:.2f}' for a in v)}" for k, v in asp.items()))

    # 5. thin lines across a textured field: every seam has to cross them; backward energy breaks them
    tl = lines(); comp = {}
    for energy in ("backward", "forward"):
        o, _, _ = carve(tl, 60, energy)
        comp[energy] = components(luminance(o) < 0.3)
    check(components(luminance(tl) < 0.3) == 4 and comp["forward"] == 4 and comp["backward"] > 4,
          f"4 thin lines over a textured field, 60 seams (30%): the lines come out as {comp['backward']} pieces with backward "
          f"energy and {comp['forward']} with forward energy (8-connected dark components; 4 = unbroken)")

    # 6. but a flat-coloured object is cheap for forward energy (no new edges inside it); a protect mask fixes that
    b = bars(); y, x = np.mgrid[0:b.shape[0], 0:b.shape[1]]
    disc = (x - 160) ** 2 + (y - 60) ** 2 < 17 ** 2
    asp = {"backward": disc_aspect(carve(b, 50, "backward")[0], (0.8, 0.2, 0.2))[0],
           "forward": disc_aspect(carve(b, 50, "forward")[0], (0.8, 0.2, 0.2))[0],
           "forward + protect": disc_aspect(carve(b, 50, "forward", mask=disc.astype(int))[0], (0.8, 0.2, 0.2))[0]}
    check(asp["forward"] < 0.9 and abs(asp["forward + protect"] - 1) < 0.05 and abs(asp["backward"] - 1) < 0.05,
          "flat red disc beside 4 bars, 50 seams (25%), disc width/height: " + ", ".join(f"{k} {v:.2f}" for k, v in asp.items()))

    # 7. enlarging: k distinct seams vs the single best seam repeated
    big, ins = enlarge(img, 48)
    s1, _ = find_seam(luminance(img), "forward")
    naive = img.astype(float)
    for _ in range(48):          # insert the current best seam again and again
        s, _ = find_seam(luminance(naive), "forward")
        H, W = naive.shape[:2]
        naive = np.array([np.insert(naive[i], s[i] + 1, naive[i, s[i]], axis=0) for i in range(H)])
    rows_distinct = all(len(set(ins[:, i])) == 48 for i in range(img.shape[0]))
    def max_run(im):     # longest run of identical neighbouring columns in a row
        same = np.all(np.abs(np.diff(im, axis=1)) < 1e-12, -1)
        best = 0
        for row in same:
            r = 0
            for v in row:
                r = r + 1 if v else 0; best = max(best, r)
        return best + 1
    check(big.shape[1] == 288 and rows_distinct and max_run(naive) > 20 and max_run(big) <= 3 and abs(big.mean() - img.mean()) < 0.01,
          f"enlarge 240 -> {big.shape[1]} with 48 distinct seams per row; longest run of identical columns {max_run(big)} "
          f"vs {max_run(naive)} when the best seam is inserted 48 times; mean level {img.mean():.3f} -> {big.mean():.3f}")

    # 8. object removal with a negative-energy mask
    cx, cy, r, col = discs[2]
    y, x = np.mgrid[0:150, 0:240]
    obj = (x - cx) ** 2 + (y - cy) ** 2 < (r + 1) ** 2
    o, n = remove_object(img, obj)
    gone = int(np.all(np.abs(o[..., :3] - np.array(col)) < 0.2, -1).sum())
    others = [disc_aspect(o, d[3]) for d in discs[:2]]
    check(n >= 2 * r and n <= 2 * r + 6 and gone < 5 and all(abs(a - 1) < 0.1 for a, _ in others),
          f"removing the yellow disc (diameter {2 * r + 2} px incl. margin) took {n} seams; {gone} yellow pixels left; "
          f"the other discs keep aspect {' '.join(f'{a:.2f}' for a, _ in others)}")

    # 10. (reported after 9) exact new-pair cost on the edge columns (C_U = 0 there) makes edge columns free: carving becomes cropping
    global FREE_BORDER
    FREE_BORDER = True
    try:
        o_free, s_free, _ = carve(img, 60, "forward")
    finally:
        FREE_BORDER = False
    straight_edge = np.mean([np.ptp(sm) == 0 for sm in s_free])
    red = disc_aspect(o_free, discs[0][3])[0]

    # 9. heights via transpose, and speed
    t = time.time(); tall, _, _ = carve(img.transpose(1, 0, 2), 30, "forward"); dt = time.time() - t
    check(tall.transpose(1, 0, 2).shape == (120, 240, 3) and dt < 20,
          f"30 horizontal seams by transposing: 150 -> {tall.shape[1]} rows in {dt:.2f} s ({1000 * dt / 30:.0f} ms per seam at 240x150)")
    check(straight_edge > 0.9 and red < 0.8,
          f"with C_U = 0 on the edge columns (the exact cost: removing an edge column joins nothing) {100 * straight_edge:.0f}% of "
          f"60 seams are straight columns eaten from the sides, i.e. cropping: the red disc near the left edge ends at aspect {red:.2f}. "
          "Replicating the edge pixels, as the paper's formulas do, avoids that")
    return ok_all


# ---------------------------------------------------------------- render


def render(out_path, input_path=None):
    if input_path:
        im = Image.open(input_path).convert("RGB"); im = im.resize((400, round(400 * im.height / im.width)), Image.LANCZOS)
        img = np.asarray(im) / 255.0
    else:
        img, _ = scene(400, 250)
    H, W = img.shape[:2]; k = int(0.35 * W)
    carved_b, _, _ = carve(img, k, "backward")
    carved_f, seams_f, _ = carve(img, k, "forward")
    big, _ = enlarge(img, int(0.25 * W))
    over = (img * 255).astype(np.uint8).copy()
    for s in seams_f[:k]:
        over[np.arange(H), s] = (255, 40, 40)
    panels = [("input + first %d forward seams" % k, over), ("forward energy, -35%%", carved_f),
              ("backward energy, -35%%", carved_b), ("bicubic scaling, -35%%", resize(img, W - k)),
              ("enlarged +25%%", big)]
    pad, top = 14, 22
    Wt = max(pad * 4 + W + 2 * (W - k), pad * 3 + (W - k) + big.shape[1]); Ht = (H + top) * 2 + pad * 3
    canvas = Image.new("RGB", (Wt, Ht), (18, 18, 22)); dr = ImageDraw.Draw(canvas)
    pos = [(pad, pad), (pad * 2 + W, pad), (pad * 3 + W + (W - k), pad), (pad, pad * 2 + H + top), (pad * 2 + (W - k), pad * 2 + H + top)]
    for (title, p), (x0, y0) in zip(panels, pos):
        a = p if p.dtype == np.uint8 else (np.clip(p, 0, 1) * 255).astype(np.uint8)
        canvas.paste(Image.fromarray(a), (x0, y0 + top)); dr.text((x0, y0 + 4), title.replace("%%", "%"), fill=(220, 220, 220))
    canvas.save(out_path)
    print(f"wrote {out_path} ({W}x{H} input, {k} seams)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--input")
    ap.add_argument("--width", type=float, help="target width as a fraction (<1 carve, >1 enlarge)")
    ap.add_argument("--save")
    ap.add_argument("--energy", default="forward", choices=["forward", "backward"])
    a = ap.parse_args()
    ok = True
    if a.selftest:
        ok = selftest()
    if a.out:
        render(a.out, a.input)
    if a.input and a.width and a.save:
        img = np.asarray(Image.open(a.input).convert("RGB")) / 255.0; W = img.shape[1]; k = round(abs(a.width - 1) * W)
        res = carve(img, k, a.energy)[0] if a.width < 1 else enlarge(img, k, a.energy)[0]
        Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(a.save)
        print(f"{W} -> {res.shape[1]} px wide -> {a.save}")
    sys.exit(0 if ok else 1)
