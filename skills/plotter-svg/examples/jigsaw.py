#!/usr/bin/env python3
"""Laser-cut jigsaw puzzle: interlocking tabs, every piece different, cut lines that run edge to edge.

python3 jigsaw.py --seed 3 --out jigsaw.svg          # 8 x 6 pieces on a 240 x 180 mm board
python3 jigsaw.py --selftest                          # 10 checks on the geometry

Each interior edge gets one tab: a keyhole made of a straight neck and a round head (head wider than the
neck, so pieces lock), with its position, neck width, head size and side picked at random inside limits
that keep tabs away from the corners and from the tabs of the other three edges. All edges of one row (or
column) join into one polyline that crosses the whole board, so the laser cuts (R - 1) + (C - 1) lines plus
the frame instead of 2 R C separate edges. Our own geometry; the sources only gave the idea of template
curves with random variation and of checking that pieces interlock.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--out", default="jigsaw.svg")
ap.add_argument("--cols", type=int, default=8)
ap.add_argument("--rows", type=int, default=6)
ap.add_argument("--size", type=float, default=30.0, help="piece size in mm")
ap.add_argument("--kerf", type=float, default=0.2, help="laser kerf in mm")
ap.add_argument("--selftest", action="store_true")
a = ap.parse_args()

def tab_params(rng):
    """Random keyhole parameters in units of the edge length."""
    c = 0.5 + rng.uniform(-0.03, 0.03)                  # tab centre along the edge
    nw = rng.uniform(0.07, 0.09)                          # half neck width
    r = rng.uniform(0.12, 0.145)                          # head radius
    neck = rng.uniform(0.03, 0.04)                        # straight neck length before the head starts
    side = rng.choice([-1, 1])
    return c, nw, r, neck, side

def tab_curve(p, n_arc=40):
    """Local edge from (0, 0) to (1, 0) with the keyhole pushed toward +y (times side)."""
    c, nw, r, neck, side = p
    h0 = neck + math.sqrt(r * r - nw * nw)               # head centre height: the neck meets the circle at x = c +- nw
    th0 = math.atan2(neck - h0, -nw)                      # angle of the left neck top on the circle
    th1 = math.atan2(neck - h0, nw)                       # right neck top
    ang = np.linspace(th0, th1 - 2 * math.pi, n_arc)     # the long way round, over the top (clockwise)
    arc = np.stack([c + r * np.cos(ang), h0 + r * np.sin(ang)], 1)
    pts = np.vstack([[0, 0], [c - nw, 0], [c - nw, neck], arc, [c + nw, neck], [c + nw, 0], [1, 0]])
    pts[:, 1] *= side
    return pts

def place(local, p0, p1):
    """Map a local edge (0,0)->(1,0) onto the segment p0 -> p1 (the +y side is to the left of the direction)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0; nrm = np.array([-d[1], d[0]])
    return p0 + local[:, :1] * d + local[:, 1:] * nrm

def build(cols, rows, size, seed):
    rng = np.random.default_rng(seed)
    hp = {}; vp = {}
    for j in range(1, rows):                               # horizontal interior lines y = j * size
        for i in range(cols):
            hp[i, j] = tab_params(rng)
    for i in range(1, cols):                               # vertical interior lines x = i * size
        for j in range(rows):
            vp[i, j] = tab_params(rng)
    def hedge(i, j):                                        # edge from (i, j) to (i + 1, j)
        if j in (0, rows):
            return np.array([[i * size, j * size], [(i + 1) * size, j * size]], float)
        return place(tab_curve(hp[i, j]), (i * size, j * size), ((i + 1) * size, j * size))
    def vedge(i, j):                                        # edge from (i, j) to (i, j + 1)
        if i in (0, cols):
            return np.array([[i * size, j * size], [i * size, (j + 1) * size]], float)
        return place(tab_curve(vp[i, j]), (i * size, j * size), (i * size, (j + 1) * size))
    pieces = {}
    for i in range(cols):
        for j in range(rows):
            b = hedge(i, j); rgt = vedge(i + 1, j); t = hedge(i, j + 1)[::-1]; lft = vedge(i, j)[::-1]
            pieces[i, j] = np.vstack([b[:-1], rgt[:-1], t[:-1], lft[:-1]])
    lines = []
    for j in range(1, rows):
        lines.append(np.vstack([hedge(i, j)[:-1] if i < cols - 1 else hedge(i, j) for i in range(cols)]))
    for i in range(1, cols):
        lines.append(np.vstack([vedge(i, j)[:-1] if j < rows - 1 else vedge(i, j) for j in range(rows)]))
    frame = np.array([[0, 0], [cols * size, 0], [cols * size, rows * size], [0, rows * size], [0, 0]], float)
    return pieces, lines, frame, hp, vp, hedge, vedge

def shoelace(p):
    return 0.5 * (np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))

def self_intersections(poly):
    """Number of properly crossing non-adjacent segment pairs in a closed polygon."""
    P = poly; Q = np.roll(poly, -1, 0); n = len(P)
    A, B = P[:, None], Q[:, None]; C, D = P[None], Q[None]
    def orient(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    d1 = orient(A, B, C); d2 = orient(A, B, D); d3 = orient(C, D, A); d4 = orient(C, D, B)
    cross = (d1 * d2 < 0) & (d3 * d4 < 0)
    idx = np.arange(n)
    near = (np.abs(idx[:, None] - idx[None]) <= 1) | (np.abs(idx[:, None] - idx[None]) == n - 1)
    return int(np.triu(cross & ~near).sum())

def selftest():
    fails = []
    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok: fails.append(k)
    rng = np.random.default_rng(1)
    ps_ = [tab_params(rng) for _ in range(500)]
    curves = [tab_curve(p) for p in ps_]
    # 1. Every tab runs from (0, 0) to (1, 0) with no jump bigger than the arc step.
    jumps = max(np.linalg.norm(np.diff(cv, axis=0), axis=1).max() for cv in curves)
    check(1, "tab is one continuous curve", all(np.allclose(cv[0], [0, 0]) and np.allclose(cv[-1], [1, 0]) for cv in curves) and jumps < 0.5,
          f"500 random tabs start at (0,0), end at (1,0); longest step {jumps:.3f} (the flat shoulder)")
    # 2. No tab crosses itself.
    def open_crossings(cv):
        closed = np.vstack([cv, [[0.5, -2.0]]])          # close it far below so only real crossings count
        return self_intersections(closed)
    bad = sum(open_crossings(cv) > 0 for cv in curves)
    check(2, "tabs are simple curves", bad == 0, f"{bad} of 500 random tabs cross themselves")
    # 3. Interlock: the head is wider than the neck it hangs on, by at least 3 kerfs on a 30 mm piece.
    margin = min(2 * p[2] - 2 * p[1] for p in ps_) * 30
    check(3, "heads wider than necks", margin > 3 * 0.2, f"smallest head - neck width {margin:.2f} mm on 30 mm pieces (3 kerfs = 0.6 mm)")
    # 4. Tabs stay in their own zone: a tab's height is less than its distance from either corner, so the boxes
    # of two tabs on perpendicular edges of one piece can never overlap.
    xs = [(cv[:, 0][np.abs(cv[:, 1]) > 1e-9].min(), cv[:, 0][np.abs(cv[:, 1]) > 1e-9].max()) for cv in curves]
    hmax = max(np.abs(cv[:, 1]).max() for cv in curves)
    check(4, "tabs keep clear of corners and of each other", hmax < min(x[0] for x in xs) and max(x[1] for x in xs) < 1 - hmax and 2 * hmax < 1,
          f"tab extent x in [{min(x[0] for x in xs):.3f}, {max(x[1] for x in xs):.3f}], height up to {hmax:.3f} of the edge")
    pieces, lines, frame, hp, vp, hedge, vedge = build(8, 6, 30.0, 3)
    # 5. Pieces tile the board: signed areas add up to the board area.
    areas = np.array([shoelace(p) for p in pieces.values()])
    check(5, "pieces tile the board", abs(areas.sum() - 240 * 180) < 1e-6 and (areas > 0).all(),
          f"48 pieces, areas {areas.min():.1f}-{areas.max():.1f} mm^2 sum to {areas.sum():.6f} (board 43200)")
    # 6. Every piece is a simple polygon (no tab collides with another tab of the same piece).
    xs_ = sum(self_intersections(p) for p in pieces.values())
    check(6, "every piece outline is simple", xs_ == 0, f"{xs_} crossings over all 48 outlines")
    # 7. Neighbours share their edge exactly (reversed), so there are no gaps.
    shared = all(np.allclose(pieces[i, j][len(hedge(i, j)) - 1:len(hedge(i, j)) - 1 + len(vedge(i + 1, j)) - 1],
                             vedge(i + 1, j)[:-1]) for i in range(7) for j in range(6))
    check(7, "neighbours share edges", shared, "the right edge of each piece is exactly the left edge of its neighbour")
    # 8. Each interior edge has exactly one tab; outies per piece range from 0 to 4.
    out = np.zeros((8, 6), int)
    for (i, j), p in hp.items():
        out[i, j - 1 if p[4] > 0 else j] += 1             # side +1 puts the head in the piece below, so the piece above owns it
    for (i, j), p in vp.items():
        out[i - 1 if p[4] < 0 else i, j] += 1
    check(8, "one tab per interior edge", len(hp) + len(vp) == 7 * 6 + 8 * 5 and out.sum() == len(hp) + len(vp),
          f"{len(hp)} horizontal + {len(vp)} vertical tabs; heads per piece {out.min()}-{out.max()}")
    # 9. All pieces differ: no two have the same shape (compare outlines moved to the origin, all 4 rotations).
    def sig(p):
        q = p - p.min(0); return np.round(q, 3)
    sigs = set()
    for p in pieces.values():
        best = None
        for k in range(4):
            ang = k * math.pi / 2; R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
            q = sig(p @ R.T)
            key = tuple(sorted(map(tuple, q)))
            best = key if best is None or key < best else best
        sigs.add(best)
    check(9, "every piece is unique", len(sigs) == 48, f"{len(sigs)} distinct shapes among 48 pieces (all 4 turns compared)")
    # 10. Cut lines: one polyline per interior row and column plus the frame.
    nlines = len(lines) + 1
    total = sum(ps.length(l) for l in lines) + ps.length(frame)
    check(10, "edge-to-edge cut lines", nlines == 5 + 7 + 1, f"{nlines} cuts instead of {2 * 48} edge pieces; cut length {total / 1000:.2f} m")
    print(f"{10 - len(fails)}/10 checks passed")
    return 1 if fails else 0

if a.selftest:
    sys.exit(selftest())

pieces, lines, frame, hp, vp, hedge, vedge = build(a.cols, a.rows, a.size, a.seed)
d = ps.Drawing(a.cols * a.size + 20, a.rows * a.size + 20)
d.layer(1, "cut", "#d6336c", a.kerf)
off = np.array([10.0, 10.0])
rng = np.random.default_rng(a.seed + 1)
for l in [lines[k] for k in rng.permutation(len(lines))]:        # generation order is rarely plot order
    d.add(l + off, layer=1)
d.add(frame + off, layer=1)
res = d.save(a.out)
print(json.dumps(res))
