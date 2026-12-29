"""Spidrons (Erdely): join each corner of a regular hexagon to the corner
after next; the star of lines cuts the hexagon into a smaller central hexagon,
six equilateral triangles and six 30-30-120 isosceles triangles. Repeating in
the central hexagon gives six spiral arms of alternating triangles (the
semi-spidrons), drawn and checked.

Checks:
 1. one level: the central hexagon is the parent turned 30 degrees and
    scaled by 1/sqrt(3); the equilateral triangles have side s/sqrt(3), the
    isosceles ones base s and apex angle 120 degrees; the three groups each
    hold a third of the area
 2. after 8 levels the triangles and the last central hexagon cover the
    parent once (random points in exactly one piece), and the triangles
    alone cover 1 - 3^-8 of it
 3. each arm is a chain of alternating isosceles and equilateral triangles,
    each sharing a whole edge with the next, turning 30 degrees and shrinking
    by 1/sqrt(3) per level
 4. two semi-spidrons on a shared long side: turned half a turn about its
    midpoint (a spidron) or mirrored in it (a hornflake), neither copy
    overlaps the other
 5. render is not blank and runs in reasonable time
"""
import argparse, math, sys, time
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


def line_hit(p1, p2, p3, p4):
    d1, d2 = p2 - p1, p4 - p3
    den = d1[0] * d2[1] - d1[1] * d2[0]
    t = ((p3[0] - p1[0]) * d2[1] - (p3[1] - p1[1]) * d2[0]) / den
    return p1 + t * d1


def level(H):
    """H: 6x2 hexagon vertices in order. Returns (central hexagon, equilaterals, isosceles)."""
    # lines from vertex i to i+2
    L = [(H[i], H[(i + 2) % 6]) for i in range(6)]
    # inner hexagon vertex near edge (i, i+1): intersection of line i->i+2 and line i-1 -> i+1
    inner = np.array([line_hit(*L[i], *L[(i - 1) % 6]) for i in range(6)])
    iso = [np.array([H[i], H[(i + 1) % 6], inner[i]]) for i in range(6)]
    # equilateral at vertex i+1 between inner[i] and inner[i+1]
    eq = [np.array([inner[i], H[(i + 1) % 6], inner[(i + 1) % 6]]) for i in range(6)]
    return inner, eq, iso


def area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def inside(P, pts):
    ok = np.ones(len(pts), dtype=bool)
    n = len(P)
    sgn = np.sign((P[1, 0] - P[0, 0]) * (P[2, 1] - P[0, 1]) - (P[1, 1] - P[0, 1]) * (P[2, 0] - P[0, 0]))
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        cr = (b[0] - a[0]) * (pts[:, 1] - a[1]) - (b[1] - a[1]) * (pts[:, 0] - a[0])
        ok &= cr * sgn > 0
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="spidron.png")
    args = ap.parse_args()
    t0 = time.time()

    H0 = np.array([[math.cos(k * math.pi / 3), math.sin(k * math.pi / 3)] for k in range(6)])
    inner, eq, iso = level(H0)
    s = 1.0
    r_in = np.hypot(*inner.T)
    ang = math.degrees(math.atan2(inner[0, 1], inner[0, 0]))
    eq_ok = all(np.allclose(np.linalg.norm(np.roll(T, -1, 0) - T, axis=1), s / math.sqrt(3)) for T in eq)
    iso_ok = True
    for T in iso:
        a, b, c = T
        base = np.linalg.norm(b - a)
        u, v = a - c, b - c
        apex = math.degrees(math.acos(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v)))
        iso_ok &= abs(base - s) < 1e-12 and abs(apex - 120) < 1e-9
    A = area(H0)
    thirds = [float(area(inner) / A), float(sum(area(T) for T in eq) / A), float(sum(area(T) for T in iso) / A)]
    check(1, "one level", np.allclose(r_in, 1 / math.sqrt(3)) and abs(abs(ang) - 30) < 1e-9 and eq_ok and iso_ok
          and np.allclose(thirds, 1 / 3),
          f"central hexagon radius {r_in[0]:.6f} (1/sqrt3 = {1 / math.sqrt(3):.6f}) at {ang:.1f} degrees; "
          f"equilateral sides s/sqrt3: {eq_ok}; isosceles base s, apex 120: {iso_ok}; area shares "
          f"{[round(x, 6) for x in thirds]}")

    levels = 8
    H = H0
    tris = []        # (polygon, level, kind, arm index)
    for lv in range(levels):
        inner, eq, iso = level(H)
        for i in range(6):
            tris.append((iso[i], lv, "iso", i))
            tris.append((eq[i], lv, "eq", i))
        H = inner
    rng = np.random.default_rng(5)
    pts = rng.uniform(-1, 1, (60000, 2))
    pts = pts[inside(H0, pts)]
    cnt = np.zeros(len(pts), dtype=int)
    for P, *_ in tris:
        cnt += inside(P, pts)
    cnt += inside(H, pts)
    once = float((cnt == 1).mean())
    tri_share = sum(area(P) for P, *_ in tris) / A
    check(2, "cover", once > 0.9995 and abs(tri_share - (1 - 3 ** -levels)) < 1e-9,
          f"{len(tris)} triangles in {levels} levels; {len(pts)} random points, in exactly one piece: {once:.5f}; "
          f"triangle share {tri_share:.8f} vs 1 - 3^-{levels} = {1 - 3 ** -levels:.8f}")

    def shared(P, Q):
        sp = {tuple(np.round(p, 9)) for p in P}
        sq = {tuple(np.round(q, 9)) for q in Q}
        return len(sp & sq) == 2

    # follow one arm: iso(level l, i) -> eq(level l, i) -> iso(level l+1, j) ...
    chain_ok = True
    arm = []
    i = 0
    for lv in range(levels):
        t_iso = next(P for P, l, k, a in tris if l == lv and k == "iso" and a == i)
        t_eq = next(P for P, l, k, a in tris if l == lv and k == "eq" and a == i)
        if arm:
            chain_ok &= shared(arm[-1], t_iso)
        chain_ok &= shared(t_iso, t_eq)
        arm += [t_iso, t_eq]
        # the next isosceles that shares an edge with this equilateral
        nxt = [a for P, l, k, a in tris if l == lv + 1 and k == "iso" and shared(t_eq, P)]
        if lv + 1 < levels:
            chain_ok &= len(nxt) == 1
            i = nxt[0] if nxt else 0
    c0 = arm[0].mean(0)
    c2 = arm[2].mean(0)
    turn = math.degrees(math.atan2(c2[1], c2[0]) - math.atan2(c0[1], c0[0]))
    turn = (turn + 180) % 360 - 180
    shrink = np.linalg.norm(arm[2][1] - arm[2][0]) / np.linalg.norm(arm[0][1] - arm[0][0])
    check(3, "spiral arm", chain_ok and abs(abs(turn) - 30) < 1e-6 and abs(shrink - 1 / math.sqrt(3)) < 1e-9,
          f"{len(arm)} triangles alternate iso/eq with a shared edge each step: {chain_ok}; per level the arm "
          f"turns {turn:.1f} degrees and shrinks by {shrink:.6f}")

    semi = np.concatenate([arm[k] for k in range(len(arm))])
    # long side: the isosceles base of the first triangle (a hexagon edge)
    a, b = arm[0][0], arm[0][1]
    m = (a + b) / 2
    d = (b - a) / np.linalg.norm(b - a)
    def rot180(P):
        return 2 * m - P
    def mirror(P):
        v = P - m
        return m + 2 * np.outer(v @ d, d) - v
    samp = rng.uniform(semi.min(0) - 1.2, semi.max(0) + 1.2, (80000, 2))
    inA = np.zeros(len(samp), dtype=bool)
    for T in arm:
        inA |= inside(T, samp)
    res = {}
    for name, f in (("spidron (half turn)", rot180), ("hornflake (mirror)", mirror)):
        inB = np.zeros(len(samp), dtype=bool)
        for T in arm:
            inB |= inside(f(T), samp)
        res[name] = int((inA & inB).sum())
    check(4, "spidron and hornflake", all(v == 0 for v in res.values()) and inA.sum() > 0,
          f"sample points inside both semi-spidrons: {res} (of {int(inA.sum())} inside the first)")

    fig, axs = plt.subplots(1, 2, figsize=(15, 7.6), facecolor="#101318")
    polys = [P for P, *_ in tris]
    kinds = np.array([0.2 if k == "iso" else 0.7 for _, _, k, _ in tris]) + np.array([0.02 * l for _, l, _, _ in tris])
    axs[0].add_collection(PolyCollection(polys, array=kinds, cmap="twilight", edgecolors="#101318", linewidths=0.7))
    axs[0].set_xlim(-1.05, 1.05)
    axs[0].set_ylim(-1.05, 1.05)
    axs[0].set_title("hexagon spidron, 8 levels (12 triangles per level)", color="#dfe3ea", fontsize=12)
    # spidron and hornflake from one arm
    for k, (f, col) in enumerate(((lambda P: P, "#f2b134"), (rot180, "#5ec2b7"))):
        axs[1].add_collection(PolyCollection([f(T) for T in arm], facecolors=col, edgecolors="#101318", linewidths=0.8))
    off = np.array([2.6, 0])
    axs[1].add_collection(PolyCollection([T + off for T in arm], facecolors="#f2b134", edgecolors="#101318", linewidths=0.8))
    axs[1].add_collection(PolyCollection([mirror(T) + off for T in arm], facecolors="#e86a5f", edgecolors="#101318", linewidths=0.8))
    allp = np.concatenate([np.concatenate([rot180(T) for T in arm]), semi, np.concatenate([mirror(T) + off for T in arm])])
    axs[1].set_xlim(allp[:, 0].min() - 0.2, allp[:, 0].max() + 0.2)
    axs[1].set_ylim(allp[:, 1].min() - 0.2, allp[:, 1].max() + 0.2)
    axs[1].set_title("spidron (half turn, left) and hornflake (mirror, right)", color="#dfe3ea", fontsize=12)
    for ax in axs:
        ax.set_aspect("equal")
        ax.axis("off")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
