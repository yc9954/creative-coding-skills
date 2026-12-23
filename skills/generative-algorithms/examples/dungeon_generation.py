"""Procedural dungeons and caves on a tile grid: BSP rooms + corridors, and cellular-automaton caves.

BSP (RogueBasin, "Basic BSP Dungeon generation"): split the map in two at a random position (direction at
random, or across the long side), recurse until pieces are room-sized; put one room inside each leaf; walking
back up the tree, join each pair of sibling sub-trees with a corridor (straight if the rooms face each other,
else an L). Rooms can't overlap and the corridors form a tree, so every room is reachable.

Caves (RogueBasin, "Cellular Automata Method for Generating Random Cave-Like Levels"): fill ~40-45% walls at
random, then repeat "wall if at least 5 of the 3x3 block (itself included) are walls" (the 4-5 rule). The
original makes big open halls; the variant "wall if R1 >= 5 or R2 <= 2" (R2 = walls within 2 steps) for 4
rounds, then 3 plain rounds, breaks them up. Caves come out in pieces: flood-fill and keep the largest.

Own numpy code. python3 dungeon_generation.py --out dungeon_generation.png   (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
from collections import deque
import numpy as np


# ---------------------------------------------------------------- BSP rooms
def bsp(x, y, w, h, rng, minsz=9, lo=0.35, hi=0.65, depth=0, maxdepth=6):
    node = {"rect": (x, y, w, h), "kids": None}
    if depth >= maxdepth:
        return node
    horiz = rng.random() < 0.5
    if w > 1.25 * h:
        horiz = False                       # split across the long side
    elif h > 1.25 * w:
        horiz = True
    size = h if horiz else w
    if size < 2 * minsz:
        return node
    cut = int(round(size * rng.uniform(lo, hi)))
    cut = min(max(cut, minsz), size - minsz)
    if horiz:
        node["kids"] = (bsp(x, y, w, cut, rng, minsz, lo, hi, depth + 1, maxdepth), bsp(x, y + cut, w, h - cut, rng, minsz, lo, hi, depth + 1, maxdepth))
    else:
        node["kids"] = (bsp(x, y, cut, h, rng, minsz, lo, hi, depth + 1, maxdepth), bsp(x + cut, y, w - cut, h, rng, minsz, lo, hi, depth + 1, maxdepth))
    return node


def leaves(node):
    return [node] if node["kids"] is None else leaves(node["kids"][0]) + leaves(node["kids"][1])


def carve(grid, node, rng, corridors):
    """Make a room in every leaf, join siblings bottom-up. Returns one room of the subtree to connect from."""
    if node["kids"] is None:
        x, y, w, h = node["rect"]
        rw, rh = rng.integers(max(3, w // 2), w - 1), rng.integers(max(3, h // 2), h - 1)
        rx, ry = x + 1 + rng.integers(0, w - rw - 1), y + 1 + rng.integers(0, h - rh - 1)
        grid[ry:ry + rh, rx:rx + rw] = 0
        node["room"] = (rx, ry, rw, rh)
        return node["room"]
    a = carve(grid, node["kids"][0], rng, corridors)
    b = carve(grid, node["kids"][1], rng, corridors)
    ax, ay = a[0] + a[2] // 2, a[1] + a[3] // 2
    bx, by = b[0] + b[2] // 2, b[1] + b[3] // 2
    if rng.random() < 0.5:                  # L-shaped corridor (straight when the centres line up)
        grid[ay, min(ax, bx):max(ax, bx) + 1] = 0; grid[min(ay, by):max(ay, by) + 1, bx] = 0
    else:
        grid[min(ay, by):max(ay, by) + 1, ax] = 0; grid[by, min(ax, bx):max(ax, bx) + 1] = 0
    corridors.append(((ax, ay), (bx, by)))
    return a if rng.random() < 0.5 else b


# ---------------------------------------------------------------- CA caves
def count(walls, r):
    """Walls in the (2r+1)^2 block around each cell, outside the map counted as wall."""
    p = np.pad(walls.astype(int), r, constant_values=1)
    H, W = walls.shape
    out = np.zeros((H, W), int)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out += p[r + dy:r + dy + H, r + dx:r + dx + W]
    return out


def step45(walls):
    return count(walls, 1) >= 5


def step_r1r2(walls):
    return (count(walls, 1) >= 5) | (count(walls, 2) <= 2)


def components(open_):
    H, W = open_.shape
    lab = -np.ones((H, W), int)
    sizes = []
    for y0, x0 in zip(*np.nonzero(open_)):
        if lab[y0, x0] >= 0:
            continue
        k = len(sizes); lab[y0, x0] = k; q = deque([(y0, x0)]); n = 0
        while q:
            y, x = q.popleft(); n += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                v, u = y + dy, x + dx
                if 0 <= v < H and 0 <= u < W and open_[v, u] and lab[v, u] < 0:
                    lab[v, u] = k; q.append((v, u))
        sizes.append(n)
    return lab, sizes


def largest_open_square(open_):
    """Side of the biggest all-open square (by repeated 3x3 erosion)."""
    a, k = open_.copy(), 0
    while a.any():
        k += 1
        p = np.pad(a, 1, constant_values=False)
        a = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:] & p[:-2, :-2] & p[:-2, 2:] & p[2:, :-2] & p[2:, 2:]
    return 2 * k - 1


def cave(rng, H, W, fill, rule="45", rounds=5):
    walls = rng.random((H, W)) < fill
    flips = []
    if rule == "45":
        for _ in range(rounds):
            nw = step45(walls); flips.append(int((nw != walls).sum())); walls = nw
    else:
        for _ in range(4):
            nw = step_r1r2(walls); flips.append(int((nw != walls).sum())); walls = nw
        for _ in range(3):
            nw = step45(walls); flips.append(int((nw != walls).sum())); walls = nw
    return walls, flips


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dungeon_generation.png")
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    rng = np.random.default_rng(a.seed)
    H, W = 64, 96
    root = bsp(0, 0, W, H, rng)
    L = leaves(root)
    grid = np.ones((H, W), bool)                 # True = wall
    corr = []
    carve(grid, root, rng, corr)

    # 1 leaves partition the map
    cover = np.zeros((H, W), int)
    for lf in L:
        x, y, w, h = lf["rect"]; cover[y:y + h, x:x + w] += 1
    check(1, "BSP partition", (cover == 1).all(), f"{len(L)} leaves cover the {W}x{H} map exactly once (smallest {min(l['rect'][2] * l['rect'][3] for l in L)} cells)")

    # 2 rooms inside their leaves (with a wall ring), no overlaps
    ok2 = True
    for lf in L:
        x, y, w, h = lf["rect"]; rx, ry, rw, rh = lf["room"]
        ok2 &= x < rx and y < ry and rx + rw < x + w and ry + rh < y + h
    rooms = [lf["room"] for lf in L]
    ov = sum(max(0, min(p[0] + p[2], q[0] + q[2]) - max(p[0], q[0])) * max(0, min(p[1] + p[3], q[1] + q[3]) - max(p[1], q[1]))
             for i, p in enumerate(rooms) for q in rooms[i + 1:])
    check(2, "rooms", ok2 and ov == 0, f"{len(rooms)} rooms, each strictly inside its leaf; overlap area between rooms {ov}")

    # 3 + 4 everything connected, corridors form a tree
    lab, sizes = components(~grid)
    reach = {lab[r[1] + r[3] // 2, r[0] + r[2] // 2] for r in rooms}
    check(3, "connected", len(sizes) == 1 and reach == {0}, f"floor is {len(sizes)} piece ({sizes[0]} cells); every room centre reachable")
    check(4, "corridor tree", len(corr) == len(rooms) - 1, f"{len(corr)} corridors for {len(rooms)} rooms (n - 1: no loops, the BSP tree's shape)")

    # 5 split range sets the look: narrow ranges give even leaves
    cv = {}
    for lo, hi in ((0.45, 0.55), (0.1, 0.9)):
        areas = []
        for s in range(40):
            rr = np.random.default_rng(100 + s)
            areas += [l["rect"][2] * l["rect"][3] for l in leaves(bsp(0, 0, W, H, rr, 5, lo, hi))]
        areas = np.array(areas); cv[(lo, hi)] = areas.std() / areas.mean()
    check(5, "split range", cv[(0.45, 0.55)] < 0.5 * cv[(0.1, 0.9)],
          f"leaf-area spread (std/mean) over 40 maps: {cv[(0.45, 0.55)]:.2f} with cuts at 0.45-0.55, {cv[(0.1, 0.9)]:.2f} at 0.1-0.9")

    # 6 the 4-5 rule settles: flips per round fall away
    CH, CW = 80, 120
    w45, flips45 = cave(np.random.default_rng(a.seed), CH, CW, 0.45, "45", 8)
    check(6, "CA settles", flips45[-1] < 0.05 * flips45[0], f"cells flipped per round with the 4-5 rule (45% fill): {flips45}")

    # 7 the R1/R2 variant breaks up big open halls
    sq45, sqv = [], []
    for s in range(12):
        w1, _ = cave(np.random.default_rng(200 + s), CH, CW, 0.40, "45", 7)
        w2, _ = cave(np.random.default_rng(200 + s), CH, CW, 0.40, "r1r2")
        sq45.append(largest_open_square(~w1)); sqv.append(largest_open_square(~w2))
    check(7, "no huge halls", np.mean(sqv) < 0.7 * np.mean(sq45),
          f"largest all-open square over 12 maps at 40% fill: {np.mean(sq45):.1f} cells across with the 4-5 rule, {np.mean(sqv):.1f} with R1>=5 or R2<=2")

    # 8 caves come in pieces: keep the largest by flood fill
    wv, _ = cave(np.random.default_rng(a.seed + 1), CH, CW, 0.45, "r1r2")
    lab, sizes = components(~wv)
    big = int(np.argmax(sizes))
    kept = (lab == big)
    frac = kept.mean()
    check(8, "flood fill", len(sizes) > 1 and components(kept)[1] == [sizes[big]],
          f"{len(sizes)} separate caves ({sorted(sizes)[-3:]} largest); keeping the biggest leaves one cave with {frac:.0%} of the map open "
          f"({'keep' if frac >= 0.45 * (1 - 0.45) else 'below the restart threshold - regenerate'})")

    # 9 fill sensitivity: open area and pieces swing sharply with the starting wall share
    rows = []
    for f in (0.40, 0.45, 0.50, 0.55):
        o, n = [], []
        for s in range(8):
            ww, _ = cave(np.random.default_rng(300 + s), CH, CW, f, "45", 5)
            o.append((~ww).mean()); n.append(len(components(~ww)[1]))
        rows.append((f, np.mean(o), np.mean(n)))
    opens = [r[1] for r in rows]
    check(9, "fill sensitivity", opens[0] - opens[-1] > 0.4 and all(x > y for x, y in zip(opens, opens[1:])),
          "after 5 rounds: " + ", ".join(f"fill {f:.0%} -> {o:.0%} open in {n:.0f} pieces" for f, o, n in rows))

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig = plt.figure(figsize=(11.2, 7.6), dpi=100, facecolor="#0f0f12")
    ax = fig.add_axes([0.01, 0.45, 0.48, 0.5])
    img = np.where(grid[..., None], np.array([0.12, 0.11, 0.14]), np.array([0.86, 0.80, 0.66]))
    ax.imshow(img, interpolation="nearest")
    for lf in L:
        x, y, w, h = lf["rect"]
        ax.add_patch(Rectangle((x - 0.5, y - 0.5), w, h, fill=False, ec="#ff9e4a", lw=0.6, alpha=0.6))
    ax.set_axis_off(); ax.set_title(f"BSP dungeon: {len(rooms)} rooms in {len(L)} leaves (orange), {len(corr)} corridors", color="#ddd", fontsize=8.5)
    ax = fig.add_axes([0.51, 0.45, 0.48, 0.5])
    cimg = np.zeros(wv.shape + (3,)); cimg[:] = [0.12, 0.11, 0.14]
    cimg[~wv] = [0.45, 0.32, 0.3]
    cimg[kept] = [0.55, 0.75, 0.85]
    ax.imshow(cimg, interpolation="nearest"); ax.set_axis_off()
    ax.set_title(f"CA cave (R1/R2 variant): biggest of {len(sizes)} caves kept (blue), the rest (red) refilled", color="#ddd", fontsize=8.5)
    for i_, (rule, title) in enumerate((("45", "4-5 rule, 40% fill: big open halls"), ("r1r2", "R1>=5 or R2<=2 then 4-5: no big halls"))):
        ww, _ = cave(np.random.default_rng(205), CH, CW, 0.40, rule, 7)
        ax = fig.add_axes([0.01 + 0.25 * i_, 0.03, 0.23, 0.36])
        ax.imshow(~ww, cmap="bone", interpolation="nearest"); ax.set_axis_off()
        ax.set_title(title, color="#ddd", fontsize=7.5)
    ax = fig.add_axes([0.56, 0.08, 0.4, 0.28], facecolor="#0f0f12")
    ax.plot([r[0] * 100 for r in rows], [r[1] * 100 for r in rows], "o-", color="#ff9e4a", label="open area %")
    ax2 = ax.twinx(); ax2.plot([r[0] * 100 for r in rows], [r[2] for r in rows], "s--", color="#7fd3ff", label="pieces")
    ax.set_xlabel("initial wall fill %", color="#aaa", fontsize=7); ax.set_ylabel("open area after smoothing %", color="#ff9e4a", fontsize=7)
    ax2.set_ylabel("separate caves", color="#7fd3ff", fontsize=7)
    for x_ in (ax, ax2):
        x_.tick_params(colors="#aaa", labelsize=6)
        for sp in x_.spines.values(): sp.set_color("#555")
    ax.set_title("a few percent of fill changes everything", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
