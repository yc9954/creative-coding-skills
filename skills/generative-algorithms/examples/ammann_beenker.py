"""Ammann-Beenker tiling by cut and project: points of the 4D integer lattice
whose shadow in a second ("internal") plane falls inside a regular octagon
are projected to the drawing plane, where they become the vertices of a tiling
by unit squares and 45-degree rhombi with 8-fold symmetry.

Projection to the drawing plane sends the basis e_k to (cos k pi/4, sin k pi/4);
the internal plane uses angle 3 k pi/4. The window is the internal shadow of
the unit 4-cube centred at the origin, a regular octagon.

Checks:
 1. 8-fold symmetry: the 4D map e0->e1->e2->e3->-e0 turns the drawing by 45
    degrees and the internal plane by 135 degrees; the accepted point set is
    mapped onto itself, and no lattice point lies on the window's edge
 2. tiles (both corners and their opposite accepted, for each pair of
    directions) are unit squares and 45-degree rhombi, all edges have length 1
    in 8 directions, and they cover a disc with no gap or overlap
 3. rhombi per square approaches sqrt(2) (the silver ratio minus 1), and the
    vertex density equals window area / |det| of the 4x4 projection
 4. vertex configurations (edge directions around a vertex, up to rotation
    and reflection) come in exactly 6 kinds, matching the page's regions A..F
 5. render is not blank and runs in reasonable time
"""
import argparse, itertools, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

NCHECK = 5
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


K = np.arange(4)
P = np.stack([np.cos(K * np.pi / 4), np.sin(K * np.pi / 4)])
Q = np.stack([np.cos(3 * K * np.pi / 4), np.sin(3 * K * np.pi / 4)])


def hull(pts):
    pts = sorted(map(tuple, np.round(pts, 12)))
    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 1e-12:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 1e-12:
            up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


W = hull(np.array(list(itertools.product([-0.5, 0.5], repeat=4))) @ Q.T)


def margin(z):
    m = np.full(len(z), np.inf)
    for i in range(len(W)):
        a, b = W[i], W[(i + 1) % len(W)]
        n = np.array([b[1] - a[1], a[0] - b[0]])
        n /= np.linalg.norm(n)
        if np.dot(n, -a) < 0:
            n = -n
        m = np.minimum(m, (z - a) @ n)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ammann_beenker.png")
    args = ap.parse_args()
    t0 = time.time()

    R = 20
    g = np.array(list(itertools.product(range(-R, R + 1), repeat=4)), dtype=np.int64)
    mar = margin(g @ Q.T)
    acc = g[mar > 0]
    on_edge = int(np.sum(np.abs(mar) < 1e-9))
    key = lambda v: tuple(int(x) for x in v)
    S = {key(v) for v in acc}
    rot = lambda v: (-v[3], v[0], v[1], v[2])
    xy = acc @ P.T
    rad = 20.0
    inner = [key(v) for v, p in zip(acc, xy) if np.hypot(*p) < rad]
    sym = all(rot(v) in S for v in inner)
    # rotation really is 45 degrees in the drawing plane
    vtest = np.array([1, 2, -1, 3])
    rv = np.array(rot(vtest))
    c, s = math.cos(math.pi / 4), math.sin(math.pi / 4)
    turned = np.allclose(np.array([[c, -s], [s, c]]) @ (P @ vtest), P @ rv)
    check(1, "8-fold symmetry", sym and turned and on_edge == 0,
          f"{len(inner)} accepted points within radius {rad:.0f}, all mapped onto accepted points by the "
          f"45-degree map: {sym}; lattice points on the window edge: {on_edge}")

    E = np.eye(4, dtype=np.int64)
    tiles = []
    for v in acc:
        kv = key(v)
        for i in range(4):
            for j in range(i + 1, 4):
                a = key(v + E[i])
                b = key(v + E[j])
                d = key(v + E[i] + E[j])
                if a in S and b in S and d in S:
                    tiles.append((kv, i, j))
    polys = []
    kinds = []
    for kv, i, j in tiles:
        v = np.array(kv)
        pts = np.array([v, v + E[i], v + E[i] + E[j], v + E[j]]) @ P.T
        polys.append(pts)
        kinds.append(0 if j - i == 2 else 1)       # 0 square, 1 rhombus
    polys = np.array(polys)
    kinds = np.array(kinds)
    cen = polys.mean(1)
    near = np.hypot(cen[:, 0], cen[:, 1]) < 10
    # coverage of a disc of radius 8 by random points
    rng = np.random.default_rng(1)
    pts = rng.uniform(-8, 8, (40000, 2))
    pts = pts[np.hypot(pts[:, 0], pts[:, 1]) < 8]
    cnt = np.zeros(len(pts), dtype=int)
    for poly in polys[near]:
        inside = np.ones(len(pts), dtype=bool)
        sgn = None
        for q in range(4):
            a, b = poly[q], poly[(q + 1) % 4]
            cr = (b[0] - a[0]) * (pts[:, 1] - a[1]) - (b[1] - a[1]) * (pts[:, 0] - a[0])
            s0 = np.sign((b[0] - a[0]) * (poly[(q + 2) % 4][1] - a[1]) - (b[1] - a[1]) * (poly[(q + 2) % 4][0] - a[0]))
            inside &= cr * s0 > 0
        cnt += inside
    once = float((cnt == 1).mean())
    u1 = polys[:, 1] - polys[:, 0]
    u2 = polys[:, 3] - polys[:, 0]
    areas = np.abs(u1[:, 0] * u2[:, 1] - u1[:, 1] * u2[:, 0])
    ok_shapes = np.allclose(areas[kinds == 0], 1) and np.allclose(areas[kinds == 1], math.sqrt(2) / 2)
    check(2, "squares and rhombi cover", ok_shapes and once > 0.999,
          f"all {len(kinds)} tiles are unit squares (area 1) or 45-degree rhombi (area sqrt2/2); "
          f"{len(pts)} random points in a radius-8 disc: covered exactly once {once:.4f}")

    big = np.hypot(cen[:, 0], cen[:, 1]) < 25
    ratio = (kinds[big] == 1).sum() / (kinds[big] == 0).sum()
    nsq, nrh = int((kinds[big] == 0).sum()), int((kinds[big] == 1).sum())
    M = np.vstack([P, Q])
    win_area = 0.5 * abs(np.dot(W[:, 0], np.roll(W[:, 1], -1)) - np.dot(W[:, 1], np.roll(W[:, 0], -1)))
    dens_th = win_area / abs(np.linalg.det(M))
    rr = 24.0
    dens = np.sum(np.hypot(xy[:, 0], xy[:, 1]) < rr) / (math.pi * rr ** 2)
    check(3, "frequencies", abs(ratio - math.sqrt(2)) < 0.02 and abs(dens / dens_th - 1) < 0.01,
          f"within radius 25: {nsq} squares, {nrh} rhombi, ratio {ratio:.4f} vs sqrt2 = {math.sqrt(2):.4f}; "
          f"vertex density within radius 24 "
          f"{dens:.4f} vs window area / |det| = {dens_th:.4f}")

    dirs = [key(E[i]) for i in range(4)] + [key(-E[i]) for i in range(4)]
    # direction index in the drawing plane: +e_k is k, -e_k is k+4 (mod 8)
    confs = set()
    for v in inner:
        if np.hypot(*(np.array(v) @ P.T)) > 9:
            continue
        have = []
        for d in range(8):
            step = E[d % 4] * (1 if d < 4 else -1)
            if key(np.array(v) + step) in S:
                have.append(d)
        # canonical form up to the dihedral group of order 16
        forms = []
        for r in range(8):
            for f in (1, -1):
                forms.append(tuple(sorted((f * h + r) % 8 for h in have)))
        confs.add(min(forms))
    degs = sorted(len(c) for c in confs)
    check(4, "vertex configurations", len(confs) == 6,
          f"{len(confs)} kinds of vertex star (edge counts {degs}) among vertices within radius 9")

    fig, ax = plt.subplots(figsize=(11, 11), facecolor="#101318")
    show = np.hypot(cen[:, 0], cen[:, 1]) < 9.5
    cols = np.where(kinds[show] == 0, 0.25, 0.75)
    pc = PolyCollection(polys[show], array=cols + 0.04 * (np.arange(show.sum()) % 3), cmap="twilight",
                        edgecolors="#101318", linewidths=1.0)
    ax.add_collection(pc)
    ax.set_xlim(-9.6, 9.6)
    ax.set_ylim(-9.6, 9.6)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Ammann-Beenker tiling by cut and project (squares and 45-degree rhombi)", color="#dfe3ea", fontsize=13)
    fig.savefig(args.out, dpi=90, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
