"""Hexagonal grids for generative art and games: cube coordinates, distance, rings, lines, rotation,
pixel <-> hex, offset rows, wraparound, and a hex Truchet pattern. Own code, written from the ideas on
Red Blob Games' "Hexagonal Grids" page (no code copied; its code carries no licence statement).

    cube (q, r, s) with q + r + s = 0 (axial = store q, r only)
    six neighbours: (+1,0,-1) (0,+1,-1) (-1,+1,0) (-1,0,+1) (0,-1,+1) (+1,-1,0)   (pointy-top, y up, 60 deg apart)
    distance = max(|dq|, |dr|, |ds|) = (|dq| + |dr| + |ds|) / 2
    round a fractional hex: round all three, then recompute the one that moved most from the other two
    line a -> b: N = distance, sample lerp(a, b, i/N) for i = 0..N and round; nudge the ends by a tiny epsilon
    rotate 60 deg about the origin: (q, r, s) -> (-r, -s, -q)
    pointy-top hex -> pixel: x = size (sqrt3 q + sqrt3/2 r), y = size (3/2 r)

    python3 hex_grid.py --out hex_grid.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
from collections import deque
import numpy as np

DIRS = [(1, 0, -1), (0, 1, -1), (-1, 1, 0), (-1, 0, 1), (0, -1, 1), (1, -1, 0)]
S3 = math.sqrt(3)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def dist(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2]))


def hround(q, r, s):
    rq, rr, rs = round(q), round(r), round(s)
    dq, dr, ds = abs(rq - q), abs(rr - r), abs(rs - s)
    if dq > dr and dq > ds:
        rq = -rr - rs
    elif dr > ds:
        rr = -rq - rs
    else:
        rs = -rq - rr
    return (int(rq), int(rr), int(rs))


def line(a, b, nudge=True):
    n = dist(a, b)
    if nudge:
        a = (a[0] + 1e-6, a[1] + 2e-6, a[2] - 3e-6)
        b = (b[0] + 1e-6, b[1] + 2e-6, b[2] - 3e-6)
    if n == 0:
        return [hround(*a)]
    return [hround(*(a[k] + (b[k] - a[k]) * i / n for k in range(3))) for i in range(n + 1)]


def rot60(h):
    return (-h[1], -h[2], -h[0])


def ring(c, k):
    if k == 0:
        return [c]
    h = add(c, tuple(v * k for v in DIRS[4]))
    out = []
    for d in range(6):
        for _ in range(k):
            out.append(h)
            h = add(h, DIRS[d])
    return out


def to_pixel(h, size=1.0):
    q, r, _ = h
    return np.array([size * (S3 * q + S3 / 2 * r), size * 1.5 * r])


def from_pixel(x, y, size=1.0):
    q = (S3 / 3 * x - y / 3) / size
    r = (2 / 3 * y) / size
    return hround(q, r, -q - r)


def oddr_to_cube(col, row):
    q = col - (row - (row & 1)) // 2
    return (q, row, -q - row)


def cube_to_oddr(h):
    return (h[0] + (h[1] - (h[1] & 1)) // 2, h[1])


def hexagon(N):
    return [(q, r, -q - r) for q in range(-N, N + 1) for r in range(max(-N, -q - N), min(N, -q + N) + 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="hex_grid.png")
    ap.add_argument("--seed", type=int, default=9)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    N = 6
    H = hexagon(N)
    Hs = set(H)

    # 1 constraint kept by neighbours, rotation, reflection; map size
    ok1 = all(sum(h) == 0 for h in H) and all(sum(add(h, d)) == 0 for h in H for d in DIRS) and all(sum(rot60(h)) == 0 for h in H)
    check(1, "q + r + s = 0", ok1 and len(H) == 1 + 3 * N * (N + 1), f"radius-{N} map has {len(H)} hexes = 1 + 3N(N+1); neighbours and rotations stay on the plane")

    # 2 distance: the formulas agree and equal breadth-first steps
    src = (0, 0, 0)
    bfs = {src: 0}; dq_ = deque([src])
    while dq_:
        h = dq_.popleft()
        for d in DIRS:
            g = add(h, d)
            if g in Hs and g not in bfs:
                bfs[g] = bfs[h] + 1; dq_.append(g)
    ok2 = all(bfs[h] == dist(src, h) == (abs(h[0]) + abs(h[1]) + abs(h[2])) // 2 == (abs(h[0]) + abs(h[0] + h[1]) + abs(h[1])) // 2 for h in H)
    pairs = [(u, v) for u in H[::5] for v in H[::7]]
    ok2 &= all(dist(u, v) == (abs(u[0] - v[0]) + abs(u[1] - v[1]) + abs(u[2] - v[2])) // 2 for u, v in pairs)
    check(2, "distance", ok2, f"max-abs, half-sum and axial forms agree with breadth-first steps for all {len(H)} hexes and {len(pairs)} pairs")

    # 3 rings and spirals
    rc = [len(ring(src, k)) for k in range(7)]
    ok3 = rc == [1] + [6 * k for k in range(1, 7)] and all(dist(src, h) == k for k in range(7) for h in ring(src, k))
    ok3 &= all(dist(x, y) == 1 for k in range(1, 7) for x, y in zip(ring(src, k), ring(src, k)[1:] + ring(src, k)[:1]))
    check(3, "rings", ok3, f"ring sizes {rc}; every ring is a closed walk of neighbour steps")

    # 4 rotation: six turns are the identity, distances kept, and it really is 60 degrees on screen
    ok4 = all(rot60(rot60(rot60(rot60(rot60(rot60(h)))))) == h for h in H)
    ok4 &= all(dist(rot60(u), rot60(v)) == dist(u, v) for u, v in pairs)
    angs = []
    for h in H:
        if h != src:
            p, pr = to_pixel(h), to_pixel(rot60(h))
            angs.append(math.degrees(math.atan2(p[0] * pr[1] - p[1] * pr[0], p @ pr)))
    check(4, "rotation", ok4 and np.allclose(angs, 60, atol=1e-9),
          f"(q,r,s) -> (-r,-s,-q) six times = identity, distances kept, turn {np.mean(angs):.9f} deg every time: counter-clockwise with y up, "
          f"i.e. clockwise on a y-down screen as the page says - check your axis before trusting a direction")

    # 5 pixel <-> hex: round trip, and rounding picks the nearest centre
    ok5 = all(from_pixel(*to_pixel(h)) == h for h in H)
    rng = np.random.default_rng(a.seed)
    P = rng.uniform(-8, 8, (40000, 2))
    C = np.array([to_pixel(h) for h in H])
    near = np.argmin(((P[:, None] - C[None]) ** 2).sum(-1), 1)
    inside = np.array([dist(H[n], src) <= N - 1 for n in near])                   # nearest centre well inside the map
    agree = sum(from_pixel(*p) == H[n] for p, n in zip(P[inside], near[inside]))
    check(5, "pixel to hex", ok5 and agree == inside.sum(), f"centre round trip exact; {agree}/{inside.sum()} random points round to the hex with the nearest centre")

    # 6 lines: contiguous steps; without the nudge some lines land on edge ties and jump
    bad_n, bad_raw, n_lines, ties_raw, ties_n = 0, 0, 0, 0, 0

    def ties(a_, b_, nudge):
        n_ = dist(a_, b_)
        if nudge:
            a_ = (a_[0] + 1e-6, a_[1] + 2e-6, a_[2] - 3e-6); b_ = (b_[0] + 1e-6, b_[1] + 2e-6, b_[2] - 3e-6)
        cnt = 0
        for i in range(n_ + 1):
            f = [a_[k] + (b_[k] - a_[k]) * i / n_ for k in range(3)]
            d_ = sorted(abs(round(x) - x) for x in f)
            cnt += abs(d_[2] - d_[1]) < 1e-12 or any(abs(abs(x - math.floor(x)) - 0.5) < 1e-12 for x in f)
        return cnt
    for u in H:
        for v in H:
            if u == v:
                continue
            n_lines += 1
            L1, L0 = line(u, v), line(u, v, nudge=False)
            if not (L1[0] == u and L1[-1] == v and all(dist(x, y) == 1 for x, y in zip(L1, L1[1:]))):
                bad_n += 1
            if not all(dist(x, y) == 1 for x, y in zip(L0, L0[1:])):
                bad_raw += 1
            ties_raw += ties(u, v, False); ties_n += ties(u, v, True)
    check(6, "line drawing", bad_n == 0 and ties_n == 0 and ties_raw > 0,
          f"{n_lines} lines in the radius-6 map, all contiguous and ending on target ({bad_n} broken with the nudge, {bad_raw} without); "
          f"{ties_raw} samples sit exactly on a hex edge or corner without the nudge (their hex is a rounding coin-flip), {ties_n} with it")

    # 7 offset rows (odd-r): conversion round trip; neighbour offsets depend on row parity
    ok7 = all(oddr_to_cube(*cube_to_oddr(h)) == h for h in H)
    naive_wrong = 0
    for h in H:
        col, row = cube_to_oddr(h)
        even_table = [(1, 0), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1)]           # true only on even rows
        got = {oddr_to_cube(col + dc, row + dr) for dc, dr in even_table}
        want = {add(h, d) for d in DIRS}
        naive_wrong += got != want
    check(7, "offset coordinates", ok7 and naive_wrong > 0,
          f"odd-r <-> cube round trip exact for {len(H)} hexes; one fixed neighbour table is wrong on {naive_wrong} of them (the odd rows)")

    # 8 wraparound: six mirror centres fold every nearby hex back into the map, exactly once
    M = [(2 * N + 1, -N, -N - 1)]
    for _ in range(5):
        M.append(rot60(M[-1]))
    outside = [h for h in hexagon(3 * N + 1) if h not in Hs]
    folded = []
    for h in outside:
        cands = [add(h, tuple(-x for x in m)) for m in M]
        hits = [c for c in cands if c in Hs]
        folded.append(len(hits))
    near_ring = [h for h in hexagon(2 * N + 1) if h not in Hs]
    ok8 = all(n_ == 1 for h, n_ in zip(outside, folded) if h in set(near_ring))
    check(8, "wraparound", ok8 and all(dist(m, (0, 0, 0)) == 2 * N + 1 for m in M),
          f"mirror centres at distance {2 * N + 1}; each of the {len(near_ring)} hexes in the band just outside maps back to exactly one map hex")

    # 9 hex Truchet: three arcs per tile joining neighbouring edge midpoints; lines continue across tiles into loops
    R = 9
    T = hexagon(R)
    Ts = set(T)
    turn = {h: int(rng.integers(2)) for h in T}

    def arcs(h):
        o = turn[h]
        return [((o + 2 * k) % 6, (o + 2 * k + 1) % 6) for k in range(3)]
    link = {}
    for h in T:
        for e1, e2 in arcs(h):
            link[(h, e1)] = (h, e2); link[(h, e2)] = (h, e1)

    def across(h, e):
        g = add(h, DIRS[e])
        return (g, (e + 3) % 6) if g in Ts else None
    seen, loops, opens = set(), [], 0
    for start in link:
        if start in seen:
            continue
        cur, length, closed = start, 0, False
        while True:
            seen.add(cur)
            other = link[cur]; seen.add(other); length += 1
            nx = across(*other)
            if nx is None:
                break
            if nx == start:
                closed = True; break
            if nx in seen:
                break
            cur = nx
        if closed:
            loops.append(length)
    ends_match = all(link[x][0] == x[0] for x in link)
    check(9, "hex Truchet", ends_match and len(loops) > 0 and min(loops) >= 3,
          f"{len(T)} tiles, {3 * len(T)} arcs; {len(loops)} closed loops inside, lengths {min(loops)}..{max(loops)} arcs (the smallest loop rings one tile's corner)")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP, Arc
    fig = plt.figure(figsize=(11.2, 7.8), dpi=100, facecolor="#0f0f12")
    corners = lambda c: np.array([c + np.array([math.cos(math.radians(30 + 60 * i)), math.sin(math.radians(30 + 60 * i))]) for i in range(6)])

    ax = fig.add_axes([0.0, 0.02, 0.55, 0.94], facecolor="#0f0f12")
    cmap = plt.get_cmap("magma")
    for h in T:
        c = to_pixel(h)
        ax.add_patch(MP(corners(c), closed=True, fc="#16161c", ec="#22222a", lw=0.4))
        for e1, e2 in arcs(h):
            cc = c + np.array([math.cos(math.radians(30 + 60 * e1)), math.sin(math.radians(30 + 60 * e1))])  # shared corner of edges e1, e1+1
            mid = lambda e: c + 0.5 * S3 * np.array([math.cos(math.radians(60 * e)), math.sin(math.radians(60 * e))])
            ta = math.degrees(math.atan2(*(mid(e1) - cc)[::-1])); tb = math.degrees(math.atan2(*(mid(e2) - cc)[::-1]))
            th1 = ta if abs((tb - ta) % 360 - 120) < 1e-6 else tb          # sweep the 120 degrees inside the tile
            col = cmap(0.3 + 0.6 * dist(h, (0, 0, 0)) / R)
            ax.add_patch(Arc(cc, 1.0, 1.0, theta1=th1, theta2=th1 + 120, color=col, lw=2.2))
    ax.set_xlim(-R * 1.75, R * 1.75); ax.set_ylim(-R * 1.55, R * 1.55); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(f"hex Truchet: {len(T)} tiles, two orientations each, {len(loops)} closed loops", color="#ddd", fontsize=9)

    ax = fig.add_axes([0.56, 0.5, 0.42, 0.46], facecolor="#0f0f12")
    wall = {h for h in H if dist(h, (2, -1, -1)) == 2 and h[0] >= 2} | {h for h in H if h[1] == -3 and h[0] <= 0}
    reach = {src: 0}; dq_ = deque([src])
    while dq_:
        h = dq_.popleft()
        if reach[h] >= 4:
            continue
        for d in DIRS:
            g = add(h, d)
            if g in Hs and g not in wall and g not in reach:
                reach[g] = reach[h] + 1; dq_.append(g)
    for h in H:
        c = to_pixel(h)
        fc = "#555a66" if h in wall else (plt.get_cmap("viridis")(reach[h] / 4) if h in reach else "#1c1c24")
        ax.add_patch(MP(corners(c) * 0.96 + c * 0.04, closed=True, fc=fc, ec="#0f0f12", lw=0.6))
    for tgt, col in (((5, -6, 1), "#ff9e4a"), ((-6, 6, 0), "#7fd3ff")):
        Lh = line(src, tgt)
        pts = np.array([to_pixel(h) for h in Lh])
        ax.plot(*pts.T, "o-", color=col, ms=3, lw=1)
    ax.set_xlim(-12, 12); ax.set_ylim(-10.5, 10.5); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("movement range 4 around walls (BFS) and two hex lines", color="#ddd", fontsize=8.5)

    ax = fig.add_axes([0.58, 0.05, 0.38, 0.4], facecolor="#0f0f12")
    shape = [(1, 0, -1), (2, 0, -2), (2, -1, -1), (3, -1, -2), (3, -2, -1)]
    cols = plt.get_cmap("plasma")(np.linspace(0.15, 0.9, 6))
    for k in range(6):
        for h in shape:
            c = to_pixel(h)
            ax.add_patch(MP(corners(c) * 0.94 + c * 0.06, closed=True, fc=cols[k], ec="#0f0f12", lw=0.5))
        shape = [rot60(h) for h in shape]
    ax.add_patch(MP(corners(to_pixel(src)), closed=True, fc="#ddd", ec="#0f0f12"))
    ax.set_xlim(-7, 7); ax.set_ylim(-6, 6); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("one piece rotated by (q,r,s) -> (-r,-s,-q), six times", color="#ddd", fontsize=8.5)
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
