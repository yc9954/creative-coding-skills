"""Polyhexes: shapes made of regular hexagons joined edge to edge, grown cell
by cell on the hexagonal grid and reduced by its symmetries, then drawn.

Cells use axial coordinates (q, r) with six neighbours. Fixed polyhexes are
counted up to translation, one-sided up to rotation as well, free up to
rotation and reflection (the 12 symmetries of the grid).

Checks:
 1. fixed counts 1, 3, 11, 44, 186, 814, 3652, 16689 for n = 1..8
 2. free counts 1, 1, 3, 7, 22, 82, 333, 1448 and one-sided counts
    1, 1, 3, 10, 33, 147, 620, 2821
 3. the first polyhex with a hole is at n = 6 (1 free), then 2 at n = 7 and
    13 at n = 8
 4. symmetry: for each free polyhex the stabiliser size |G| in the grid's
    12 symmetries agrees with the class found by testing rotations and
    mirrors, sum(12/|G|) over free shapes gives the fixed count and the
    chiral ones give the one-sided count (n = 1..8); the 7 tetrahexes split
    2 (2-fold + mirrors), 1 (3-fold + mirrors), 1 (2-fold only), 1 (mirror
    only), 2 (asymmetric)
 5. render is not blank and runs in reasonable time
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import RegularPolygon

NCHECK = 5
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


NB = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1)]


def norm(cells):
    c = sorted(cells)
    q0, r0 = c[0]
    return tuple((q - q0, r - r0) for q, r in c)


def rot(cells):                      # 60 degrees
    return [(-r, q + r) for q, r in cells]


def refl(cells):
    return [(r, q) for q, r in cells]


def images(cells, mirror=True):
    out = []
    c = list(cells)
    for f in ([False, True] if mirror else [False]):
        d = refl(c) if f else c
        for _ in range(6):
            out.append(norm(d))
            d = rot(d)
    return out


def grow(nmax):
    fixed = {1: {((0, 0),)}}
    for n in range(2, nmax + 1):
        nxt = set()
        for p in fixed[n - 1]:
            s = set(p)
            for q, r in p:
                for dq, dr in NB:
                    c = (q + dq, r + dr)
                    if c not in s:
                        nxt.add(norm(s | {c}))
        fixed[n] = nxt
    return fixed


def has_hole(p):
    s = set(p)
    qs = [q for q, _ in p]
    rs = [r for _, r in p]
    lo_q, hi_q, lo_r, hi_r = min(qs) - 1, max(qs) + 1, min(rs) - 1, max(rs) + 1
    start = (lo_q, lo_r)
    seen = {start}
    stack = [start]
    while stack:
        q, r = stack.pop()
        for dq, dr in NB:
            c = (q + dq, r + dr)
            if lo_q <= c[0] <= hi_q and lo_r <= c[1] <= hi_r and c not in s and c not in seen:
                seen.add(c)
                stack.append(c)
    total = (hi_q - lo_q + 1) * (hi_r - lo_r + 1)
    return total - len(seen) - len(s) > 0


def sym_class(p):
    base = norm(p)
    c = list(p)
    rots = []
    d = c
    for k in range(6):
        rots.append(norm(d) == base)
        d = rot(d)
    mirrors = sum(1 for k in range(6) if norm(refl(_rotk(c, k))) == base)
    nrot = sum(rots)                 # includes identity
    return {(6, True): "6-fold + mirrors", (3, True): "3-fold + mirrors", (2, True): "2-fold + mirrors",
            (2, False): "2-fold only", (1, True): "mirror only", (1, False): "asymmetric",
            (3, False): "3-fold only", (6, False): "6-fold only"}[(nrot, mirrors > 0)]


def _rotk(c, k):
    for _ in range(k):
        c = rot(c)
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="polyhexes.png")
    args = ap.parse_args()
    t0 = time.time()

    N = 8
    fixed = grow(N)
    fcount = [len(fixed[n]) for n in range(1, N + 1)]
    check(1, "fixed polyhexes", fcount == [1, 3, 11, 44, 186, 814, 3652, 16689], f"n = 1..{N}: {fcount}")

    free, one = {}, {}
    for n in range(1, N + 1):
        free[n] = {min(images(p)) for p in fixed[n]}
        one[n] = {min(images(p, mirror=False)) for p in fixed[n]}
    fr = [len(free[n]) for n in range(1, N + 1)]
    os_ = [len(one[n]) for n in range(1, N + 1)]
    check(2, "free and one-sided", fr == [1, 1, 3, 7, 22, 82, 333, 1448] and os_ == [1, 1, 3, 10, 33, 147, 620, 2821],
          f"free {fr}; one-sided {os_}")

    holes = [sum(1 for p in free[n] if has_hole(p)) for n in range(1, N + 1)]
    check(3, "holes", holes == [0, 0, 0, 0, 0, 1, 2, 13], f"free polyhexes with a hole for n = 1..{N}: {holes}")

    from collections import Counter
    G = {"6-fold + mirrors": 12, "3-fold + mirrors": 6, "6-fold only": 6, "2-fold + mirrors": 4,
         "3-fold only": 3, "2-fold only": 2, "mirror only": 2, "asymmetric": 1}
    agree = True
    burnside = True
    for n in range(1, N + 1):
        tot_fixed = 0
        tot_one = 0
        for p in free[n]:
            orbit = len(set(images(p)))
            c = sym_class(p)
            agree &= 12 // orbit == G[c]
            tot_fixed += orbit
            chiral = "mirror" not in c
            tot_one += 2 if chiral else 1
        burnside &= tot_fixed == len(fixed[n]) and tot_one == len(one[n])
    tetra = Counter(sym_class(p) for p in free[4])
    cls = Counter(sym_class(p) for n in range(1, 7) for p in free[n])
    t_ok = dict(tetra) == {"2-fold + mirrors": 2, "3-fold + mirrors": 1, "2-fold only": 1, "mirror only": 1,
                           "asymmetric": 2}
    check(4, "symmetry classes", agree and burnside and t_ok,
          f"stabiliser = class for every shape: {agree}; orbit sums give fixed and one-sided counts: {burnside}; "
          f"tetrahexes {dict(tetra)}; all {sum(cls.values())} free up to n = 6: {dict(cls)}")

    hexa = sorted(free[6], key=lambda p: (sym_class(p), p))
    order = ["6-fold + mirrors", "3-fold + mirrors", "3-fold only", "2-fold + mirrors", "2-fold only",
             "mirror only", "asymmetric"]
    colours = dict(zip(order, ["#e86a5f", "#f2b134", "#d8d06a", "#5ec2b7", "#7a8cdc", "#b07ad8", "#8aa0b2"]))
    fig = plt.figure(figsize=(15, 9.6), facecolor="#101318")
    cols = 14
    for i, p in enumerate(hexa):
        ax = fig.add_axes([0.01 + (i % cols) * 0.0705, 0.80 - (i // cols) * 0.145, 0.066, 0.13])
        xy = [(math.sqrt(3) * (q + r / 2), 1.5 * r) for q, r in p]
        for x, y in xy:
            ax.add_patch(RegularPolygon((x, y), 6, radius=1, orientation=0, facecolor=colours[sym_class(p)],
                                        edgecolor="#101318", lw=1.2))
        xs = [x for x, _ in xy]
        ys = [y for _, y in xy]
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        ax.set_xlim(cx - 6, cx + 6)
        ax.set_ylim(cy - 6, cy + 6)
        ax.set_aspect("equal")
        ax.axis("off")
        if has_hole(p):
            ax.set_title("hole", color="#dfe3ea", fontsize=8, pad=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=colours[k]) for k in order]
    fig.legend(handles, [f"{k} ({sum(1 for p in hexa if sym_class(p) == k)})" for k in order], loc="lower center",
               ncol=7, facecolor="#1b1f27", labelcolor="#dfe3ea", fontsize=10, frameon=False)
    fig.suptitle("the 82 free hexahexes, coloured by symmetry", color="#dfe3ea", fontsize=14, y=0.985)
    fig.savefig(args.out, dpi=90, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
