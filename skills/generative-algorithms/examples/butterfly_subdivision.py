"""Butterfly subdivision (interpolating), original and modified (Zorin, Schroeder, Sweldens 1996), own numpy code.

Split every triangle into 4. Old vertices never move (interpolating); each edge (a, b) gets a new point:
  regular (both ends valence 6), 8-point butterfly with w = 0:
      1/2 (a + b) + 1/8 (c + d) - 1/16 (the four wing vertices)     c, d opposite corners
  modified rule when one end v has valence K != 6, ring p_0 = other end, p_1 ... counter-clockwise:
      3/4 v + sum_j s_j p_j
      K >= 5: s_j = (1/4 + cos(2 pi j/K) + 1/2 cos(4 pi j/K)) / K
      K = 3:  5/12, -1/12, -1/12          K = 4: 3/8, 0, -1/8, 0
  both ends extraordinary: average the two.
The fetched paper text had lost some minus signs; the signs used here are the ones that make every stencil sum
to 1 (3/4 + sum s_j = 1). The 10-point tension variant (w != 0) and boundary rules are not implemented.

    python3 butterfly_subdivision.py --out butterfly_subdivision.png     (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np
from loop_subdivision import tetrahedron, octahedron, icosahedron, cube_tri, torus, counts, dihedral_max, subdivide as loop_step


def s_weights(K):
    if K == 3:
        return np.array([5 / 12, -1 / 12, -1 / 12])
    if K == 4:
        return np.array([3 / 8, 0.0, -1 / 8, 0.0])
    j = np.arange(K)
    return (0.25 + np.cos(2 * np.pi * j / K) + 0.5 * np.cos(4 * np.pi * j / K)) / K


def topology(F):
    nxt = {}
    for f in F:
        for k in range(3):
            nxt[(int(f[k]), int(f[(k + 1) % 3]))] = int(f[(k + 2) % 3])     # directed edge -> third vertex
    return nxt


def ring(v, start, nxt):
    """Neighbours of v counter-clockwise, starting at `start` (closed manifold mesh)."""
    out, u = [start], start
    while True:
        u = nxt[(v, u)]
        if u == start:
            return out
        out.append(u)


def edge_point(a, b, V, nxt, val, modified=True):
    c, d = nxt[(a, b)], nxt[(b, a)]
    if not modified or (val[a] == 6 and val[b] == 6):
        wings = [nxt[(a, c)], nxt[(c, b)], nxt[(d, a)], nxt[(b, d)]]       # the far corners across edges ca, bc, ad, db
        return 0.5 * (V[a] + V[b]) + 0.125 * (V[c] + V[d]) - 0.0625 * V[wings].sum(0)
    pts = []
    for v, o in ((a, b), (b, a)):
        if val[v] != 6:
            r = ring(v, o, nxt)
            pts.append(0.75 * V[v] + s_weights(len(r)) @ V[r])
    return np.mean(pts, 0)


def subdivide(V, F, modified=True):
    V = np.asarray(V, float); F = np.asarray(F, int)
    nxt = topology(F)
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    val = np.bincount(E.ravel(), minlength=len(V))
    eid = {}
    newV = [V]
    P = np.array([edge_point(int(a), int(b), V, nxt, val, modified) for a, b in E])
    for k, (a, b) in enumerate(E):
        eid[(int(a), int(b))] = eid[(int(b), int(a))] = len(V) + k
    a, b, c = F[:, 0], F[:, 1], F[:, 2]
    ab = np.array([eid[(int(x), int(y))] for x, y in zip(a, b)])
    bc = np.array([eid[(int(x), int(y))] for x, y in zip(b, c)])
    ca = np.array([eid[(int(x), int(y))] for x, y in zip(c, a)])
    F2 = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1), np.stack([ca, bc, c], 1), np.stack([ab, bc, ca], 1)])
    return np.vstack([V, P]), F2


def flat_torus(n=12):
    """Periodic regular triangle lattice as a closed mesh (all valence 6); returns lattice coords and faces."""
    idx = lambda i, j: (i % n) * n + (j % n)
    F = []
    for i in range(n):
        for j in range(n):
            F += [[idx(i, j), idx(i + 1, j), idx(i, j + 1)], [idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)]]
    I, J = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    return np.stack([I.ravel(), J.ravel()], 1).astype(float), np.array(F)


def ring_spread(V, F, v):
    """Largest angle (deg) between the normals of the faces around vertex v."""
    T = F[(F == v).any(1)]
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    return np.degrees(np.arccos(np.clip(N @ N.T, -1, 1))).max()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="butterfly_subdivision.png")
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{i:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(i)

    meshes = {"tetrahedron": tetrahedron(), "octahedron": octahedron(), "icosahedron": icosahedron(),
              "cube (12 triangles)": cube_tri(), "torus 12x8": torus()}

    # 1 interpolating: old vertices never move; counts V + E, 4F, Euler characteristic
    ok1, rows = True, []
    for nm, (V, F) in meshes.items():
        v, e, f = counts(V, F)
        V1, F1 = V, F
        for _ in range(3):
            V1, F1 = subdivide(V1, F1)
        ok1 &= np.array_equal(V1[:len(V)], V)
        v1, e1, f1 = counts(*subdivide(V, F))
        ok1 &= v1 == v + e and f1 == 4 * f and v1 - e1 + f1 == v - e + f
        rows.append(f"{nm} {f}->{f1}")
    check(1, "interpolating", ok1, "original vertices bit-identical after 3 steps on all meshes; faces " + ", ".join(rows))

    # 2 stencils sum to 1: 3/4 + sum s_j = 1 for every valence; regular 2(1/2) + 2(1/8) - 4/16 = 1
    sums = {K: 0.75 + s_weights(K).sum() for K in range(3, 21)}
    reg = 2 * 0.5 + 2 * 0.125 - 4 * 0.0625
    check(2, "affine weights", all(abs(x - 1) < 1e-14 for x in sums.values()) and reg == 1.0,
          f"3/4 + sum s_j - 1 at K 3..20: max {max(abs(x - 1) for x in sums.values()):.1e}; regular stencil sums to {reg}; "
          f"K = 4 special 3/8, 0, -1/8, 0 vs the general formula {', '.join(f'{x:.4f}' for x in (0.25 + np.cos(2*np.pi*np.arange(4)/4) + 0.5*np.cos(4*np.pi*np.arange(4)/4)) / 4)}")

    # 3 cubic precision on the regular lattice: z = cubic(x, y) reproduced exactly, a quartic is not
    L, Ft = flat_torus(12)
    B = np.array([[1.0, 0.5], [0.0, np.sqrt(3) / 2]])

    def lattice_err(fun):
        """Heights z = fun(x, y) on a 12x12 periodic lattice; compare new edge points away from the wrap seam."""
        XY = L @ B.T
        V = np.c_[XY, fun(XY[:, 0], XY[:, 1])]
        nxt = topology(Ft)
        E = np.unique(np.sort(np.concatenate([Ft[:, [0, 1]], Ft[:, [1, 2]], Ft[:, [2, 0]]]), 1), axis=0)
        val = np.bincount(E.ravel(), minlength=len(V))
        errs = []
        for p, q in E:
            c, d = nxt[(p, q)], nxt[(q, p)]
            ids = [p, q, c, d, nxt[(p, c)], nxt[(c, q)], nxt[(d, p)], nxt[(q, d)]]
            if L[ids].min() < 0 or L[ids].max() > 11 or np.ptp(L[ids], 0).max() > 3:      # stencil crosses the seam
                continue
            m = edge_point(p, q, V, nxt, val)
            xy = 0.5 * (V[p, :2] + V[q, :2])
            errs.append(abs(m[2] - fun(*xy)))
        return max(errs), len(errs)
    cub = lambda x, y: 0.3 * x ** 3 - 0.7 * x * x * y + 0.2 * y ** 3 + x * y - 2 * x + 1
    qua = lambda x, y: 0.05 * x ** 4 + 0.02 * x * y ** 3
    ec, n_e = lattice_err(cub)
    eq, _ = lattice_err(qua)
    check(3, "cubic precision", ec < 1e-9 and eq > 1e-4,
          f"{n_e} regular edge points: cubic height error {ec:.1e}, quartic {eq:.2e} (the regular scheme reproduces degree 3)")

    # 4 affine invariance
    V, F = icosahedron()
    rng = np.random.default_rng(3)
    A = rng.normal(size=(3, 3)); tvec = rng.normal(size=3)
    S1, _ = subdivide(V @ A.T + tvec, F)
    S2, _ = subdivide(V, F)
    err4 = np.abs(S1 - (S2 @ A.T + tvec)).max()
    check(4, "affine invariance", err4 < 1e-12, f"subdivide(A x + t) vs A subdivide(x) + t on the icosahedron: {err4:.1e}")

    # 5 orientation: the edge point does not depend on which end is called a (both regular and mixed edges)
    worst5 = 0.0
    for nm, (V, F) in meshes.items():
        nxt = topology(F)
        E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
        val = np.bincount(E.ravel(), minlength=len(V))
        for p, q in E:
            worst5 = max(worst5, np.abs(edge_point(p, q, V, nxt, val) - edge_point(q, p, V, nxt, val)).max())
    check(5, "edge symmetry", worst5 < 1e-14, f"edge point (a, b) vs (b, a) over all edges of 5 meshes: {worst5:.1e}")

    # 6 convergence: how far new points sit from edge midpoints, step by step (regular torus)
    V, F = torus(12, 8)
    dev = []
    for _ in range(5):
        V1, F1 = subdivide(V, F)
        E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
        dev.append(np.linalg.norm(V1[len(V):] - 0.5 * (V[E[:, 0]] + V[E[:, 1]]), axis=1).max())
        V, F = V1, F1
    rr = np.array(dev[1:]) / np.array(dev[:-1])
    check(6, "steady rate", np.ptp(rr[1:]) < 0.01 and 0.25 < rr[-1] < 0.3,
          f"torus: max |edge point - midpoint| {', '.join(f'{x:.2e}' for x in dev)} (ratios {', '.join(f'{x:.3f}' for x in rr)}): "
          f"settles at {rr[-1]:.3f}, slower than the 1/4 a C2 scheme's curvature term would give")

    # 7 smoothing: max dihedral angle roughly halves per step on the regular torus
    V, F = torus(12, 8)
    dh = [dihedral_max(V, F)]
    for _ in range(4):
        V, F = subdivide(V, F); dh.append(dihedral_max(V, F))
    rd = np.array(dh[1:]) / np.array(dh[:-1])
    check(7, "dihedral angle", 0.4 < rd[-1] < 0.6, f"torus 12x8 max dihedral {' -> '.join(f'{x:.2f}' for x in dh)} deg (ratios {', '.join(f'{x:.3f}' for x in rd)})")

    # 8 the point of the modified rule: around low-valence vertices the original butterfly keeps a crease
    rows8, res8 = [], {}
    for nm, (V, F), v in (("tetrahedron K 3", tetrahedron(), 0), ("octahedron K 4", octahedron(), 0)):
        sp = {}
        for mod in (False, True):
            Vk, Fk = V, F
            for _ in range(5):
                Vk, Fk = subdivide(Vk, Fk, modified=mod)
            sp[mod] = ring_spread(Vk, Fk, v)
        res8[nm] = sp
        rows8.append(f"{nm}: ring normal spread after 5 steps original {sp[False]:.2f} deg, modified {sp[True]:.2f} deg")
    t3, o4 = res8["tetrahedron K 3"], res8["octahedron K 4"]
    check(8, "extraordinary vertices", t3[False] > 100 and t3[True] < 15 and max(o4.values()) < 10, "; ".join(rows8)
          + ": the original rule leaves a permanent kink at valence 3; at valence 4 both settle")

    # 9 no shrinking: interpolating keeps the cage's vertices; compare with Loop on the icosahedron
    V, F = icosahedron()
    Vb, Fb = V, F
    Vl, Fl = V, F
    for _ in range(3):
        Vb, Fb = subdivide(Vb, Fb); Vl, Fl = loop_step(Vl, Fl)
    rb, rl = np.linalg.norm(Vb, axis=1), np.linalg.norm(Vl, axis=1)
    check(9, "no shrink", rb.min() > 0.9 and rl.max() < 0.75,
          f"icosahedron (radius 1), 3 steps: butterfly radius {rb.min():.4f}..{rb.max():.4f}, Loop {rl.min():.4f}..{rl.max():.4f}")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(11.2, 8.0), dpi=100, facecolor="#0f0f12")
    light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)

    def draw(pos, V, F, title, col, lim=None):
        ax = fig.add_axes(pos, projection="3d"); ax.set_facecolor("#0f0f12")
        T = V[F]
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True)
        sh = np.clip(N @ light, 0, 1)[:, None] * 0.75 + 0.2
        ax.add_collection3d(Poly3DCollection(T, facecolors=np.clip(np.array(col) * sh, 0, 1), edgecolors="none"))
        lim = lim or np.abs(V).max() * 0.85
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
        ax.set_box_aspect((1, 1, 1)); ax.set_axis_off(); ax.view_init(22, 35)
        ax.set_title(title, color="#ddd", fontsize=8)

    def run(V, F, k, mod=True):
        for _ in range(k):
            V, F = subdivide(V, F, mod)
        return V, F
    V, F = tetrahedron()
    draw([0.0, 0.52, 0.25, 0.44], *run(V, F, 4, False), "tetrahedron, original butterfly x4", (1.0, 0.62, 0.3), 1.0)
    draw([0.25, 0.52, 0.25, 0.44], *run(V, F, 4, True), "tetrahedron, modified butterfly x4", (1.0, 0.62, 0.3), 1.0)
    V, F = icosahedron()
    draw([0.5, 0.52, 0.25, 0.44], *run(V, F, 3), "icosahedron x3: passes through the cage vertices", (0.45, 0.85, 0.55), 1.0)
    draw([0.75, 0.52, 0.25, 0.44], *loop_step(*loop_step(*loop_step(V, F))), "same cage, Loop x3: shrinks to 0.71", (0.35, 0.65, 1.0), 1.0)
    V, F = octahedron()
    Ct = V[F].mean(1); Ct = Ct / np.linalg.norm(Ct, axis=1, keepdims=True) * 1.6
    V2 = np.vstack([V, Ct]); F2 = []
    for i, (p, q, r) in enumerate(F):
        c = len(V) + i; F2 += [(p, q, c), (q, r, c), (r, p, c)]
    draw([0.0, 0.03, 0.3, 0.47], *run(V2, np.array(F2), 3), "stellated octahedron cage, modified x3", (0.95, 0.8, 0.4), 1.2)
    draw([0.3, 0.03, 0.3, 0.47], *run(*torus(10, 6, 1.0, 0.45), 3), "coarse torus (all valence 6), x3", (0.55, 0.75, 1.0), 1.2)
    ax = fig.add_axes([0.68, 0.1, 0.29, 0.33], facecolor="#0f0f12")
    for nm, (V, F), v, col in (("tetrahedron vertex (K 3)", tetrahedron(), 0, "#ff9e4a"), ("octahedron vertex (K 4)", octahedron(), 0, "#7fd3ff")):
        for mod, ls in ((False, "--"), (True, "-")):
            Vk, Fk, ys = V, F, []
            for _ in range(5):
                Vk, Fk = subdivide(Vk, Fk, mod); ys.append(ring_spread(Vk, Fk, v))
            ax.plot(range(1, 6), ys, ls, color=col, marker="o", ms=3, label=f"{nm}, {'modified' if mod else 'original'}")
    ax.set_xlabel("step", color="#aaa", fontsize=7); ax.set_ylabel("ring normal spread (deg)", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp_ in ax.spines.values(): sp_.set_color("#555")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ccc", edgecolor="#444")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
