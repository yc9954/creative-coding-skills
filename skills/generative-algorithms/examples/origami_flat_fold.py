"""Flat-foldable origami crease patterns: single vertices, mountain/valley counts, and the Miura-ori.

A crease pattern folds flat (ignoring layer order) exactly when, around every interior vertex, the alternating sum
of the angles between creases is zero (Kawasaki; alternate angles sum to 180 on a flat sheet). Equivalently, mapping
each face by reflecting across the creases on any path from a root face gives the same answer whichever way round you
go. Layer order adds Maekawa: mountains minus valleys = +-2 at every vertex, and not every such assignment works.
For one vertex we fold the circle of sectors to angles and search all stacking orders for one that obeys the crease
directions and never pushes a layer through a fold; Hull's survey gives the counts to check against: 2^n valid
assignments when the angles are generic, 2 C(2n, n-1) when all are equal.

Own numpy code. python3 origami_flat_fold.py --out origami_flat_fold.png   (render + 10 checks, exit 1 on failure)
"""
import argparse, itertools, sys, time
from math import comb
import numpy as np

EPS = 1e-9


# ------------------------------------------------------------ single vertex
def folded_angles(alpha):
    """theta_0 = 0, theta_{i+1} = theta_i +- alpha_i: where each crease lands once every sector is folded flat."""
    th = [0.0]
    for i, a in enumerate(alpha):
        th.append(th[-1] + (a if i % 2 == 0 else -a))
    return np.array(th)


def stack_order(alpha, mv):
    """A bottom-to-top order of the sectors that realises mountain/valley list mv (crease i sits between sector
    i-1 and sector i), or None. Brute force over orders; fine up to degree 6."""
    n = len(alpha)
    th = folded_angles(alpha)
    if abs(th[-1]) > EPS:
        return None                                   # does not close: Kawasaki fails
    lo = np.minimum(th[:-1], th[1:]); hi = np.maximum(th[:-1], th[1:])
    up = [i % 2 == 0 for i in range(n)]               # sector i shows its top face upward when i is even
    creases = []
    for i in range(n):
        a, b = (i - 1) % n, i
        side = np.sign(th[i + 1] - th[i])             # both sectors leave the crease point the same way
        creases.append((a, b, th[i], side, mv[i]))
    inside = [[c for c in range(n) if lo[c] + EPS < p < hi[c] - EPS] for (_, _, p, _, _) in creases]
    pairs = [(j, k) for j in range(n) for k in range(j + 1, n)
             if abs(creases[j][2] - creases[k][2]) < EPS and creases[j][3] == creases[k][3]]
    for order in itertools.permutations(range(n)):
        pos = np.empty(n, int); pos[list(order)] = np.arange(n)
        ok = True
        for (a, b, p, side, m), ins in zip(creases, inside):
            # valley: top faces meet, so b goes above a exactly when a faces up; mountain the other way round
            if (pos[b] > pos[a]) != (up[a] if m == "V" else not up[a]):
                ok = False; break
            lo_, hi_ = sorted((pos[a], pos[b]))
            if any(lo_ < pos[c] < hi_ for c in ins):  # a layer would pass through this fold
                ok = False; break
        if not ok:
            continue
        for j, k in pairs:                            # two folds at one spot, same side: nest them, never interleave
            a, b = creases[j][:2]; c, d = creases[k][:2]
            lo_, hi_ = sorted((pos[a], pos[b]))
            if (lo_ < pos[c] < hi_) != (lo_ < pos[d] < hi_):
                ok = False; break
        if ok:
            return list(order)
    return None


def valid_assignments(alpha):
    out = []
    for mv in itertools.product("MV", repeat=len(alpha)):
        o = stack_order(alpha, mv)
        if o is not None:
            out.append((mv, o))
    return out


def hull_count(alpha):
    """Hull's recursion: a strict local minimum angle forces its two creases apart (x2) and can be crimped away."""
    al = list(alpha)
    k = 1
    while len(al) > 2:
        n = len(al)
        for i in range(n):
            if al[i] < al[i - 1] - EPS and al[i] < al[(i + 1) % n] - EPS:
                new = al[i - 1] - al[i] + al[(i + 1) % n]
                rest = [al[j] for j in range(n) if j not in ((i - 1) % n, i, (i + 1) % n)]
                al = rest[i - 1:] + [new] + rest[:i - 1] if i >= 1 else rest + [new]
                k *= 2
                break
        else:
            return None                               # needs the equal-angle formula
    return 2 * k


def random_vertex(rng, n, amin=12.0):
    while True:
        odd = rng.dirichlet(np.ones(n)) * 180; even = rng.dirichlet(np.ones(n)) * 180
        al = np.empty(2 * n); al[0::2] = odd; al[1::2] = even
        if al.min() > amin:
            return al


# ------------------------------------------------------------ crease patterns, fold maps
def reflect_across(p, q):
    """3x3 affine reflection across the line through p and q."""
    u = (q - p) / np.linalg.norm(q - p)
    R = 2 * np.outer(u, u) - np.eye(2)
    T = np.eye(3); T[:2, :2] = R; T[:2, 2] = p - R @ p
    return T


def miura(nx, ny, a=1.0, b=1.0, s=0.45):
    V = np.array([[(i * a + (j % 2) * s, j * b) for i in range(nx + 1)] for j in range(ny + 1)])
    faces = [(i, j) for j in range(ny) for i in range(nx)]
    return V, faces


def face_poly(V, f):
    i, j = f
    return np.array([V[j, i], V[j, i + 1], V[j + 1, i + 1], V[j + 1, i]])


def fold_map(V, nx, ny):
    """Isometry for every face, by reflecting across shared edges outward from face (0, 0); returns maps and the
    largest disagreement on edges not used by the spanning tree (0 means the pattern folds flat)."""
    T = {(0, 0): np.eye(3)}
    q = [(0, 0)]
    while q:
        i, j = q.pop(0)
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            g = (i + di, j + dj)
            if not (0 <= g[0] < nx and 0 <= g[1] < ny) or g in T:
                continue
            p, r = shared_edge(V, (i, j), g)
            T[g] = T[(i, j)] @ reflect_across(p, r)
            q.append(g)
    worst = 0.0
    for j in range(ny):
        for i in range(nx):
            for g in ((i + 1, j), (i, j + 1)):
                if g[0] < nx and g[1] < ny:
                    p, r = shared_edge(V, (i, j), g)
                    worst = max(worst, np.abs(T[g] - T[(i, j)] @ reflect_across(p, r)).max())
    return T, worst


def shared_edge(V, f, g):
    (i, j), (k, l) = f, g
    if k == i + 1: return V[j, i + 1], V[j + 1, i + 1]
    if k == i - 1: return V[j, i], V[j + 1, i]
    if l == j + 1: return V[j + 1, i], V[j + 1, i + 1]
    return V[j, i], V[j, i + 1]


def vertex_angles(V, j, i):
    """Angles between consecutive creases at interior vertex (i, j), counter-clockwise from +x."""
    c = V[j, i]
    nb = [V[j, i + 1], V[j + 1, i], V[j, i - 1], V[j - 1, i]]
    ang = np.sort([np.degrees(np.arctan2(*(p - c)[::-1])) % 360 for p in nb])
    return np.diff(np.append(ang, ang[0] + 360))


def apply(T, P):
    return P @ T[:2, :2].T + T[:2, 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="origami_flat_fold.png")
    ap.add_argument("--seed", type=int, default=5)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    rng = np.random.default_rng(a.seed)

    # 1 Kawasaki: a vertex closes after folding iff the alternating sum is 0
    good = [random_vertex(rng, 3) for _ in range(40)]
    bad = [g + rng.normal(0, 2, 6) * np.array([1, 1, 1, 1, 1, 1]) for g in good]
    bad = [b_ * 360 / b_.sum() for b_ in bad]
    cg = sum(abs(folded_angles(g)[-1]) < 1e-9 for g in good)
    cb = sum(abs(folded_angles(b_)[-1]) < 1e-9 for b_ in bad)
    nb_valid = sum(len(valid_assignments(b_)) for b_ in bad[:6])
    check(1, "Kawasaki", cg == 40 and cb == 0 and nb_valid == 0,
          f"40 random flat-foldable degree-6 vertices close after folding, 0 of 40 nudged copies do (and 0 mountain/valley assignments fold any of 6 nudged ones)")

    # 2 + 3 generic vertex: exactly 2^n valid assignments, every one obeys Maekawa
    counts, maek = [], set()
    for g in good[:8]:
        va = valid_assignments(g)
        counts.append(len(va)); maek |= {abs(mv.count("M") - mv.count("V")) for mv, _ in va}
    hc = [hull_count(g) for g in good[:8]]
    check(2, "generic count 2^n", counts == [8] * 8 and hc == [8] * 8,
          f"degree-6 vertices with distinct angles: valid assignments {counts} by searching stack orders, Hull's crimp recursion {hc} (2^3 = 8 of the 64)")
    check(3, "Maekawa", maek == {2}, f"|M - V| over every valid assignment found: {sorted(maek)} (and {64 - 8} of 64 per vertex fail)")

    # 4 equal angles reach the upper bound 2 C(2n, n-1)
    c4 = len(valid_assignments([90.0] * 4)); c6 = len(valid_assignments([60.0] * 6))
    check(4, "equal angles", c4 == 2 * comb(4, 1) and c6 == 2 * comb(6, 2),
          f"four 90 deg sectors: {c4} valid (2 C(4,1) = {2 * comb(4, 1)}); six 60 deg sectors: {c6} (2 C(6,2) = {2 * comb(6, 2)})")

    # 5 Maekawa is necessary, not sufficient: the smallest angle's two creases must differ
    g = good[0]
    imin = int(np.argmin(g))
    m_ok = [mv for mv in itertools.product("MV", repeat=6) if abs(mv.count("M") - mv.count("V")) == 2]
    bad_mae = [mv for mv in m_ok if mv[imin] == mv[(imin + 1) % 6] and stack_order(g, mv) is None]
    va = valid_assignments(g)
    sep = all(mv[imin] != mv[(imin + 1) % 6] for mv, _ in va)
    check(5, "smallest angle", sep and len(bad_mae) > 0,
          f"{len(m_ok)} assignments pass Maekawa but only {len(va)} fold; all valid ones give the smallest sector ({g[imin]:.1f} deg) one mountain and one valley, and {len(bad_mae)} Maekawa-passing ones that don't are rejected")

    # 6 Miura-ori is Kawasaki-flat at every vertex and its fold map is consistent
    nx, ny = 8, 6
    V, faces = miura(nx, ny)
    sums = [abs(np.sum(vertex_angles(V, j, i) * np.array([1, -1, 1, -1]))) for j in range(1, ny) for i in range(1, nx)]
    T, worst = fold_map(V, nx, ny)
    check(6, "Miura-ori flat", max(sums) < 1e-9 and worst < 1e-9,
          f"{len(sums)} interior vertices, alternating angle sums <= {max(sums):.0e}; reflections across edges outside the spanning tree agree to {worst:.0e}")

    # 7 a nudged vertex breaks it, locally
    V2 = V.copy(); V2[3, 4] += [0.08, 0.03]
    s2 = [abs(np.sum(vertex_angles(V2, j, i) * np.array([1, -1, 1, -1]))) for j in range(1, ny) for i in range(1, nx)]
    _, worst2 = fold_map(V2, nx, ny)
    check(7, "nudge breaks it", worst2 > 1e-3 and sum(x > 1e-6 for x in s2) <= 5,
          f"moving one vertex by 0.085: {sum(x > 1e-6 for x in s2)} vertices lose Kawasaki (largest {max(s2):.2f} deg), fold maps disagree by {worst2:.3f}")

    # 8 Miura mountain/valley: straight lines alternate by row, zigzag segments alternate along each zigzag
    mvH = lambda i, j: "M" if j % 2 == 0 else "V"          # horizontal (straight) creases, whole line
    mvZ = lambda i, j: "M" if (i + j) % 2 == 0 else "V"    # zigzag segment from row j to j+1 on column i
    okv, tried = 0, 0
    for j in range(1, ny):
        for i in range(1, nx):
            al = vertex_angles(V, j, i)               # order: right, up, left, down
            mv = (mvH(i, j), mvZ(i, j), mvH(i - 1, j), mvZ(i, j - 1))
            tried += 1; okv += stack_order(list(al), mv) is not None
    mvZ2 = lambda i, j: "M" if i % 2 == 0 else "V"        # wrong guess: each zigzag line one colour
    bad8 = sum(stack_order(list(vertex_angles(V, j, i)), (mvH(i, j), mvZ2(i, j), mvH(i - 1, j), mvZ2(i, j - 1))) is None
               for j in range(1, ny) for i in range(1, nx))
    check(8, "Miura assignment", okv == tried and bad8 == tried,
          f"straight lines alternating M/V by row, zigzag segments alternating along each zigzag: {okv} of {tried} vertices fold with a legal stacking; "
          f"colouring each zigzag line as one fails at {bad8} of {tried}")

    # 9 folded geometry: rows land exactly on each other, columns two apart slide along the zigzag direction
    fold = {f: apply(T[f], face_poly(V, f)) for f in faces}
    row_gap = max(np.abs(fold[(i, j + 1)][[3, 2, 1, 0]] - fold[(i, j)]).max() for j in range(ny - 1) for i in range(nx))
    e = V[1, 0] - V[0, 0]; e = e / np.linalg.norm(e)
    pred = 2 * 1.0 * abs(e[0])
    slides = [np.linalg.norm((fold[(i + 2, j)] - fold[(i, j)]).mean(0)) for j in range(ny) for i in range(nx - 2)]
    rigid = max(np.ptp(fold[(i + 2, j)] - fold[(i, j)], axis=0).max() for j in range(ny) for i in range(nx - 2))
    pts = np.concatenate(list(fold.values()))
    ext = pts.max(0) - pts.min(0)
    ratio = ext[0] * ext[1]
    check(9, "folded shape", row_gap < 1e-9 and rigid < 1e-9 and abs(max(slides) - pred) < 1e-9 and abs(min(slides) - pred) < 1e-9,
          f"each row folds exactly onto the next ({row_gap:.0e}); faces two columns apart are pure shifts of {slides[0]:.4f} = 2a cos(zigzag angle) "
          f"{pred:.4f}, so the 8x6 sheet ({(nx + 0.45) * ny:.1f} face areas) folds to a {ext[0]:.2f} x {ext[1]:.2f} box ({ratio:.2f})")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon
    COL = {"M": "#e4572e", "V": "#3a86ff"}
    fig = plt.figure(figsize=(11.2, 7.4), dpi=100, facecolor="#f4efe6")
    g = good[1]; va = valid_assignments(g); mv, order = va[3]
    th = np.cumsum(np.concatenate([[0], g]))[:-1]
    ax = fig.add_axes([0.02, 0.52, 0.24, 0.42]); ax.set_aspect("equal"); ax.set_axis_off()
    ax.add_patch(plt.Circle((0, 0), 1, fc="#fffaf0", ec="#999", lw=0.6))
    for t, m in zip(th, mv):
        r = np.radians(t)
        ax.plot([0, np.cos(r)], [0, np.sin(r)], color=COL[m], lw=2, ls="-" if m == "M" else "--")
    ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1)
    ax.set_title(f"degree-6 vertex: {''.join(mv)}\n(red mountain, blue dashed valley)", fontsize=8)
    ax = fig.add_axes([0.27, 0.52, 0.24, 0.42]); ax.set_aspect("equal"); ax.set_axis_off()
    fth = folded_angles(g)
    for lay, s in enumerate(order):
        r = 0.45 + 0.09 * lay
        t = np.radians(np.linspace(fth[s], fth[s + 1], 40))
        ax.plot(r * np.cos(t), r * np.sin(t), color="#555" if s % 2 == 0 else "#bb8", lw=4, solid_capstyle="butt")
    for i, m in enumerate(mv):
        r_ = np.radians(fth[i]); ax.plot([0, np.cos(r_)], [0, np.sin(r_)], color=COL[m], lw=0.6, alpha=0.6)
    ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1)
    ax.set_title("folded flat: sectors stacked bottom (inner)\nto top (outer); dark = top face up", fontsize=8)
    ax = fig.add_axes([0.53, 0.5, 0.45, 0.46]); ax.set_aspect("equal"); ax.set_axis_off()
    for j in range(ny + 1):
        for i in range(nx):
            col = "#888" if j in (0, ny) else COL[mvH(i, j)]
            ax.plot(*V[j, i:i + 2].T, color=col, lw=1.6, ls="-" if col != COL["V"] else "--")
    for j in range(ny):
        for i in range(nx + 1):
            col = "#888" if i in (0, nx) else COL[mvZ(i, j)]
            ax.plot(*np.array([V[j, i], V[j + 1, i]]).T, color=col, lw=1.6, ls="-" if col != COL["V"] else "--")
    ax.set_title("Miura-ori crease pattern (8 x 6 parallelograms)", fontsize=9)
    ax = fig.add_axes([0.03, 0.04, 0.3, 0.4]); ax.set_aspect("equal"); ax.set_axis_off()
    for f in faces:
        P = apply(T[f], face_poly(V, f))
        ax.add_patch(Polygon(P, fc="#3a86ff", alpha=0.05, ec="#234", lw=0.4))
    ax.autoscale_view(); ax.set_title(f"Miura folded flat (x-ray): rows stack, columns slide {pred:.2f}", fontsize=9)
    ax = fig.add_axes([0.36, 0.04, 0.3, 0.4]); ax.set_aspect("equal"); ax.set_axis_off()
    T2, _ = fold_map(V2, nx, ny)
    for f in faces:
        P = apply(T2[f], face_poly(V2, f))
        ax.add_patch(Polygon(P, fc="#e4572e", alpha=0.05, ec="#522", lw=0.4))
    ax.autoscale_view(); ax.set_title("one vertex nudged: faces no longer agree", fontsize=9)
    ax = fig.add_axes([0.72, 0.1, 0.25, 0.3], facecolor="#f4efe6")
    ns = [2, 4, 6]
    ax.bar([x - 0.15 for x in range(3)], [2 ** (n // 2) for n in ns], width=0.3, color="#3a86ff", label="distinct angles: 2^n")
    ax.bar([x + 0.15 for x in range(3)], [2, c4, c6], width=0.3, color="#e4572e", label="equal angles: 2 C(2n, n-1)")
    ax.set_xticks(range(3)); ax.set_xticklabels([f"degree {n}" for n in ns], fontsize=7)
    ax.set_yscale("log"); ax.tick_params(labelsize=7); ax.legend(fontsize=7, frameon=False)
    ax.set_title("valid mountain/valley assignments", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor()); plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
