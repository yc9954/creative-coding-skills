"""Rep-tiles and the chair tiling: polyominoes that split into smaller copies
of themselves, counted exactly with an exact-cover search, and the L-tromino
"chair" substitution tiling built from its unique 4-piece split.

A shape is rep-n when n equal copies of it fill a scaled-up copy. Here the
scaled shape is the polyomino blown up by k (each cell becomes k x k), and
every way to fill it with k^2 copies (rotations and reflections allowed) is
counted by backtracking.

Checks:
 1. the L-tromino is rep-4 in exactly one way and rep-9 in 4 ways; the
    L-tetromino is rep-4 (4 ways) and rep-9 in 14 ways (the page says at
    least fourteen); the P-pentomino is rep-4 and rep-9 too
 2. every dissection found really is an exact cover: k^2 pieces, each a
    rotated or reflected copy, no cell left out or used twice
 3. the chair tiling: applying the unique L-tromino split 6 times gives
    4096 trominoes that fill the 64x scaled chair exactly
 4. orientation shares in the chair tiling settle at 1/4 each, and the split
    keeps two children in the parent's orientation
 5. render is not blank and runs in reasonable time
"""
import argparse, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 5
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


def norm(cells):
    mx = min(x for x, _ in cells)
    my = min(y for _, y in cells)
    return frozenset((x - mx, y - my) for x, y in cells)


def orients(cells):
    out = set()
    for f in (False, True):
        d = [(-x, y) if f else (x, y) for x, y in cells]
        for _ in range(4):
            d = [(y, -x) for x, y in d]
            out.add(norm(d))
    return out


def scale(cells, k):
    return frozenset((k * x + i, k * y + j) for x, y in cells for i in range(k) for j in range(k))


def tilings(region, piece):
    region = frozenset(region)
    pls = set()
    for o in orients(piece):
        for cx, cy in region:
            for ax, ay in o:
                p = frozenset((x - ax + cx, y - ay + cy) for x, y in o)
                if p <= region:
                    pls.add(p)
    by = {c: [p for p in pls if c in p] for c in region}
    res = []

    def rec(rem, chosen):
        if not rem:
            res.append(list(chosen))
            return
        c = min(rem)
        for p in by[c]:
            if p <= rem:
                rec(rem - p, chosen + [p])
    rec(region, [])
    return res


PIECES = {
    "L-tromino": [(0, 0), (1, 0), (0, 1)],
    "L-tetromino": [(0, 0), (0, 1), (0, 2), (1, 0)],
    "P-pentomino": [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)],
}


def corner(tile):
    """Orientation of an L-tromino: which corner of its 2x2 box is missing (0..3)."""
    mx = min(x for x, _ in tile)
    my = min(y for _, y in tile)
    box = {(mx, my), (mx + 1, my), (mx, my + 1), (mx + 1, my + 1)}
    (x, y), = box - set(tile)
    return (x - mx) + 2 * (y - my)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="rep_tiles.png")
    args = ap.parse_args()
    t0 = time.time()

    found = {}
    for name, p in PIECES.items():
        for k in (2, 3):
            found[(name, k)] = tilings(scale(p, k), p)
    counts = {f"{n} k={k}": len(v) for (n, k), v in found.items()}
    expect = {("L-tromino", 2): 1, ("L-tromino", 3): 4, ("L-tetromino", 2): 4, ("L-tetromino", 3): 14}
    ok1 = all(len(found[key]) == v for key, v in expect.items()) and \
        len(found[("P-pentomino", 2)]) > 0 and len(found[("P-pentomino", 3)]) > 0
    check(1, "rep-4 and rep-9 counts", ok1, f"dissections of the k-times scaled piece: {counts}")

    bad = 0
    for (name, k), tl in found.items():
        shapes = orients(PIECES[name])
        region = scale(PIECES[name], k)
        for t in tl:
            union = frozenset().union(*t)
            if len(t) != k * k or union != region or sum(len(p) for p in t) != len(region) \
                    or any(norm(p) not in shapes for p in t):
                bad += 1
    check(2, "exact covers", bad == 0, f"{sum(len(v) for v in found.values())} dissections re-checked, {bad} bad")

    # chair substitution: the unique L-tromino split, stored per orientation as offsets
    L3 = PIECES["L-tromino"]
    rule = {}
    for o in orients(L3):
        (t,) = tilings(scale(o, 2), L3)
        rule[o] = t
    tiles = [frozenset(L3)]
    for _ in range(6):
        nxt = []
        for t in tiles:
            mx = min(x for x, _ in t)
            my = min(y for _, y in t)
            for c in rule[norm(t)]:
                nxt.append(frozenset((2 * mx + x, 2 * my + y) for x, y in c))
        tiles = nxt
    cells = [c for t in tiles for c in t]
    cover = len(tiles) == 4 ** 6 and len(cells) == len(set(cells)) and set(cells) == scale(L3, 64)
    check(3, "chair tiling covers", cover,
          f"{len(tiles)} trominoes, {len(cells)} cells, distinct {len(set(cells))}, equal to the 64x chair: "
          f"{set(cells) == scale(L3, 64)}")

    shares = np.bincount([corner(t) for t in tiles], minlength=4) / len(tiles)
    same = {o: sum(1 for c in rule[o] if corner(c) == corner(o)) for o in rule}
    check(4, "orientation shares", np.allclose(shares, 0.25, atol=0.01) and set(same.values()) == {2},
          f"shares by missing corner after 6 splits {np.round(shares, 4).tolist()}; children keeping the "
          f"parent's orientation per split: {sorted(set(same.values()))}")

    fig = plt.figure(figsize=(16, 8.4), facecolor="#101318")
    ax = fig.add_axes([0.01, 0.03, 0.46, 0.88])
    t5 = [frozenset(L3)]
    for _ in range(5):
        t5 = [frozenset((2 * min(x for x, _ in t) + x, 2 * min(y for _, y in t) + y) for x, y in c)
              for t in t5 for c in rule[norm(t)]]
    img = np.full((64, 64, 3), 16 / 255)
    cols = np.array([(242, 177, 52), (94, 194, 183), (232, 106, 95), (122, 140, 220)]) / 255
    for t in t5:
        for x, y in t:
            img[y, x] = cols[corner(t)] * (0.75 + 0.25 * ((hash(t) >> 3) % 2))
    ax.imshow(img, origin="lower", interpolation="nearest")
    for t in t5:
        for x, y in t:
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                if (x + dx, y + dy) not in t:
                    if dx:
                        xx = x + (0.5 if dx > 0 else -0.5)
                        ax.plot([xx, xx], [y - 0.5, y + 0.5], color="#101318", lw=0.6)
                    else:
                        yy = y + (0.5 if dy > 0 else -0.5)
                        ax.plot([x - 0.5, x + 0.5], [yy, yy], color="#101318", lw=0.6)
    ax.axis("off")
    ax.set_title("chair tiling: 5 splits of the L-tromino (colour = orientation)", color="#dfe3ea", fontsize=12)
    tl = found[("L-tetromino", 3)]
    for i, t in enumerate(tl):
        a = fig.add_axes([0.5 + 0.07 * (i % 7), 0.52 - 0.42 * (i // 7), 0.065, 0.38])
        for j, p in enumerate(t):
            for x, y in p:
                a.add_patch(plt.Rectangle((x, y), 1, 1, color=plt.cm.tab10(j % 10), lw=0))
            for x, y in p:
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    if (x + dx, y + dy) not in p:
                        if dx:
                            xx = x + (1 if dx > 0 else 0)
                            a.plot([xx, xx], [y, y + 1], color="#101318", lw=1)
                        else:
                            yy = y + (1 if dy > 0 else 0)
                            a.plot([x, x + 1], [yy, yy], color="#101318", lw=1)
        a.set_xlim(0, 6)
        a.set_ylim(0, 9)
        a.set_aspect("equal")
        a.axis("off")
    fig.text(0.74, 0.94, "the 14 ways to fill a 3x L-tetromino with 9 copies", color="#dfe3ea",
             fontsize=12, ha="center")
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    im = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(im[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
