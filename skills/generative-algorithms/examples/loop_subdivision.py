"""Loop subdivision of closed triangle meshes, own numpy code (render with matplotlib).

One step (Loop 1987, rules as given in M. Floater's lecture notes "Surface subdivision"):
  split every triangle into 4 through its edge midpoints, then place
  edge point   = 3/8 (a + b) + 1/8 (c + d)        a, b the edge's ends, c, d the two opposite corners
  vertex point = (1 - n beta) v + beta * sum of its n neighbours
  beta (Loop)  = (1/n) (5/8 - (3/8 + 1/4 cos(2 pi / n))^2)     (Warren: 3/(8n), and 3/16 for n = 3)
At valence 6 this is the subdivision of the C2 quartic box spline (weights 10/16 and 1/16); at other
valences ("extraordinary" vertices) the surface is C1. Approximating: old vertices move.

    python3 loop_subdivision.py --out loop_subdivision.png     (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


def beta_loop(n):
    return (5 / 8 - (3 / 8 + 0.25 * np.cos(2 * np.pi / n)) ** 2) / n


def beta_warren(n):
    return np.where(n == 3, 3 / 16, 3 / (8 * n))


def subdivide(V, F, beta=beta_loop):
    V = np.asarray(V, float); F = np.asarray(F, int)
    nV = len(V)
    a, b, c = F[:, 0], F[:, 1], F[:, 2]
    he = np.concatenate([np.stack([a, b], 1), np.stack([b, c], 1), np.stack([c, a], 1)])  # (3F, 2)
    opp = np.concatenate([c, a, b])
    key = np.sort(he, 1)
    E, eid = np.unique(key, axis=0, return_inverse=True)
    eid = eid.ravel()
    cnt = np.bincount(eid, minlength=len(E))
    assert (cnt == 2).all(), "closed 2-manifold meshes only"
    osum = np.zeros((len(E), 3)); np.add.at(osum, eid, V[opp])
    ep = 3 / 8 * (V[E[:, 0]] + V[E[:, 1]]) + 1 / 8 * osum
    nsum = np.zeros((nV, 3)); np.add.at(nsum, E[:, 0], V[E[:, 1]]); np.add.at(nsum, E[:, 1], V[E[:, 0]])
    val = np.bincount(E.ravel(), minlength=nV)
    bt = beta(val)[:, None]
    vp = (1 - val[:, None] * bt) * V + bt * nsum
    m = len(F)
    eab, ebc, eca = nV + eid[:m], nV + eid[m:2 * m], nV + eid[2 * m:]
    F2 = np.concatenate([np.stack([a, eab, eca], 1), np.stack([b, ebc, eab], 1),
                         np.stack([c, eca, ebc], 1), np.stack([eab, ebc, eca], 1)])
    return np.vstack([vp, ep]), F2


# ---------------------------------------------------------------- meshes
def tetrahedron():
    V = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float) / math.sqrt(3)
    F = [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]
    return V, np.array(F)


def octahedron():
    V = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    F = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
    return V, np.array(F)


def icosahedron():
    p = (1 + 5 ** 0.5) / 2
    V = np.array([[-1, p, 0], [1, p, 0], [-1, -p, 0], [1, -p, 0], [0, -1, p], [0, 1, p], [0, -1, -p], [0, 1, -p],
                  [p, 0, -1], [p, 0, 1], [-p, 0, -1], [-p, 0, 1]], float)
    V /= np.linalg.norm(V[0])
    F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6],
         [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10],
         [8, 6, 7], [9, 8, 1]]
    return V, np.array(F)


def cube_tri():
    V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    quads = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    F = []
    for q in quads:
        F += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return V, np.array(F)


def torus(nu=12, nv=8, R=1.0, r=0.4):
    u = np.arange(nu) * 2 * np.pi / nu; v = np.arange(nv) * 2 * np.pi / nv
    U, W = np.meshgrid(u, v, indexing="ij")
    V = np.stack([(R + r * np.cos(W)) * np.cos(U), (R + r * np.cos(W)) * np.sin(U), r * np.sin(W)], -1).reshape(-1, 3)
    idx = lambda i, j: (i % nu) * nv + (j % nv)
    F = []
    for i in range(nu):
        for j in range(nv):
            F += [[idx(i, j), idx(i + 1, j), idx(i + 1, j + 1)], [idx(i, j), idx(i + 1, j + 1), idx(i, j + 1)]]
    return V, np.array(F)


def counts(V, F):
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    return len(V), len(E), len(F)


def ring_matrix(n, beta):
    """(n+1)x(n+1) map of a vertex and its 1-ring to the same vertex and the n new edge points around it."""
    S = np.zeros((n + 1, n + 1))
    S[0, 0] = 1 - n * beta; S[0, 1:] = beta
    for i in range(n):
        S[1 + i, 0] = 3 / 8; S[1 + i, 1 + i] = 3 / 8
        S[1 + i, 1 + (i - 1) % n] += 1 / 8; S[1 + i, 1 + (i + 1) % n] += 1 / 8
    return S


def dihedral_max(V, F):
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    he = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    fid = np.tile(np.arange(len(F)), 3)
    key = np.sort(he, 1)
    order = np.lexsort((key[:, 1], key[:, 0]))
    f1, f2 = fid[order[0::2]], fid[order[1::2]]
    return np.degrees(np.arccos(np.clip((N[f1] * N[f2]).sum(1), -1, 1))).max()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="loop_subdivision.png")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    meshes = {"tetrahedron": tetrahedron(), "octahedron": octahedron(), "icosahedron": icosahedron(),
              "cube (12 triangles)": cube_tri(), "torus 12x8": torus()}

    # 1. topology: V' = V + E, E' = 2E + 3F, F' = 4F, Euler characteristic kept
    ok, rows = True, []
    for name, (V, F) in meshes.items():
        chis = []
        for _ in range(3):
            v, e, f = counts(V, F)
            V2, F2 = subdivide(V, F)
            v2, e2, f2 = counts(V2, F2)
            ok &= (v2, e2, f2) == (v + e, 2 * e + 3 * f, 4 * f)
            chis.append(v2 - e2 + f2)
            V, F = V2, F2
        ok &= len(set(chis)) == 1
        rows.append(f"{name} chi {chis[0]}")
    check(1, "counts V+E, 2E+3F, 4F and Euler characteristic over 3 steps", ok, ", ".join(rows))

    # 2. the valence-6 masks are those of the quartic box spline (directions e1, e2, e1+e2, each twice)
    # build mask = (1+x)^2 (1+y)^2 (1+xy)^2 / 16 on a 2D grid of exponents
    k1 = np.array([[1, 1]]); k2 = k1.T; k3 = np.array([[1, 0], [0, 1]])
    def conv2(A, B):
        out = np.zeros((A.shape[0] + B.shape[0] - 1, A.shape[1] + B.shape[1] - 1))
        for i in range(B.shape[0]):
            for j in range(B.shape[1]):
                out[i:i + A.shape[0], j:j + A.shape[1]] += B[i, j] * A
        return out
    M = np.ones((1, 1))
    for K in (k1, k1, k2, k2, k3, k3):
        M = conv2(M, K)
    M /= 16  # 7x7, sums to 4 (one per coset)
    even = M[0::2, 0::2]; odd = M[1::2, 0::2]
    ev = sorted(float(x) for x in np.round(even[even > 0] * 16, 6)); od = sorted(float(x) for x in np.round(odd[odd > 0] * 8, 6))
    cosets = [M[i::2, j::2].sum() for i in (0, 1) for j in (0, 1)]
    ok2 = ev == [1.0] * 6 + [10.0] and od == [1.0, 1.0, 3.0, 3.0] and np.allclose(cosets, 1)
    check(2, "valence-6 Loop masks = quartic box-spline subdivision mask", ok2,
          f"even weights x16 {ev}, odd weights x8 {od}, each coset sums to 1 {np.allclose(cosets, 1)}; "
          f"Loop's beta(6) = {beta_loop(6) * 16:.4f}/16")

    # 3. eigenvalues of the 1-ring map: 1, 5/8 - n beta, 3/8 + 1/4 cos(2 pi k / n)
    ok, worst = True, 0
    for n in range(3, 13):
        S = ring_matrix(n, beta_loop(n))
        ev = np.sort(np.real(np.linalg.eigvals(S)))[::-1]
        pred = np.sort(np.concatenate([[1, 5 / 8 - n * beta_loop(n)],
                                       3 / 8 + 0.25 * np.cos(2 * np.pi * np.arange(1, n) / n)]))[::-1]
        worst = max(worst, np.abs(ev - pred).max())
        l1 = 3 / 8 + 0.25 * math.cos(2 * math.pi / n)
        ok &= abs(ev[1] - l1) < 1e-12 and abs(ev[2] - l1) < 1e-12 and abs(5 / 8 - n * beta_loop(n) - l1 ** 2) < 1e-12
    check(3, "1-ring eigenvalues: subdominant 3/8 + cos(2pi/n)/4 twice, and 5/8 - n beta = its square (n 3..12)",
          ok and worst < 1e-12, f"max |numeric - formula| {worst:.1e}")

    # 4. Warren's beta: equals Loop's at n = 3 (3/16) and 6 (1/16); a 5/16 at n = 3 would break C1
    S5 = ring_matrix(3, 5 / 16)
    e5 = np.sort(np.real(np.linalg.eigvals(S5)))
    bad = e5[0]
    ok4 = abs(beta_loop(3) - 3 / 16) < 1e-15 and abs(beta_loop(6) - 1 / 16) < 1e-15 and abs(bad) > 0.25
    check(4, "Warren's beta and the n = 3 case", ok4,
          f"Loop beta(3) = {beta_loop(3):.6f} (3/16 = 0.1875), beta(6) = {beta_loop(6):.6f}; Warren 3/(8n) at n = 5: "
          f"{3 / 40:.4f} vs Loop {beta_loop(5):.4f}; with 5/16 at n = 3 an eigenvalue {bad:+.4f} outgrows 1/4")

    # 5. limit position: left eigenvector -> v_inf = (1 - n chi) v + chi sum p, chi = 1 / (3/(8 beta) + n).
    #    The ring's Fourier modes k >= 1 have no weight on the centre vertex, so the vertex error shrinks by
    #    5/8 - n beta (= l1^2 with Loop's beta) per step, while the ring itself contracts by l1 = 3/8 + cos(2pi/n)/4.
    def rates(V, F, steps=5):
        V, F = subdivide(V, F)
        E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
        nb = np.concatenate([E[E[:, 0] == 0, 1], E[E[:, 1] == 0, 0]])
        n = len(nb); chi = 1 / (3 / (8 * beta_loop(n)) + n)
        lim = (1 - n * chi) * V[0] + chi * V[nb].sum(0)
        errs, rings = [], []
        for _ in range(steps):
            V, F = subdivide(V, F)
            E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
            nb = np.concatenate([E[E[:, 0] == 0, 1], E[E[:, 1] == 0, 0]])
            errs.append(np.linalg.norm(V[0] - lim)); rings.append(np.linalg.norm(V[nb] - V[0], axis=1).mean())
        return n, errs[-1] / errs[-2], rings[-1] / rings[-2], errs[-1]
    rows, ok = [], True
    for name, (V, F) in (("tetrahedron", tetrahedron()), ("octahedron", octahedron()), ("icosahedron", icosahedron()),
                         ("torus 6x6", torus(6, 6))):
        V = V + 0.03 * np.random.default_rng(a.seed + 1).normal(size=V.shape)   # jitter: no special symmetry
        n, re, rr, e = rates(V, F)
        l1 = 3 / 8 + 0.25 * math.cos(2 * math.pi / n)
        ok &= abs(re - (5 / 8 - n * beta_loop(n))) < 0.01 and abs(rr - l1) < 0.02 and e < 2e-3
        rows.append(f"n={n}: vertex error x{re:.4f} (5/8 - n beta {5 / 8 - n * beta_loop(n):.4f}), ring x{rr:.4f} (l1 {l1:.4f})")
    check(5, "limit-point formula and convergence rates per step", ok, "; ".join(rows))

    # 6. affine invariance: subdividing a transformed mesh = transforming the subdivided mesh
    rng = np.random.default_rng(a.seed)
    A = rng.normal(size=(3, 3)); tvec = rng.normal(size=3)
    V, F = icosahedron()
    W1, _ = subdivide(V @ A.T + tvec, F)
    W2, _ = subdivide(V, F)
    err = np.abs(W1 - (W2 @ A.T + tvec)).max()
    check(6, "affine invariance (all weights sum to 1)", err < 1e-12, f"max error {err:.1e}")

    # 7. smoothing: the largest dihedral angle roughly halves each step
    V, F = icosahedron()
    dh = []
    for _ in range(5):
        V, F = subdivide(V, F); dh.append(dihedral_max(V, F))
    ratios = [dh[i + 1] / dh[i] for i in range(len(dh) - 1)]
    check(7, "max dihedral angle falls about 2x per step (icosahedron)", all(0.4 < r < 0.62 for r in ratios[1:]),
          "degrees " + " -> ".join(f"{d:.2f}" for d in dh))

    # 8. it shrinks: an icosahedron in the unit sphere ends well inside it, and not quite round
    rad = np.linalg.norm(V, axis=1)
    Vt, Ft = tetrahedron()
    for _ in range(5):
        Vt, Ft = subdivide(Vt, Ft)
    rt = np.linalg.norm(Vt, axis=1)
    check(8, "approximating: the limit shrinks inside the cage", rad.max() < 0.97 and rt.max() < 0.6,
          f"icosahedron (vertices at 1): radius {rad.min():.4f}..{rad.max():.4f}; tetrahedron: {rt.min():.4f}..{rt.max():.4f}")

    # 9. a triangulated cube is lopsided: diagonals give valence 4 and 5 corners, so the 8 corners do not match
    Vc, Fc = cube_tri()
    val = np.bincount(np.unique(np.sort(np.concatenate([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]]), 1), axis=0).ravel())
    for _ in range(5):
        Vc, Fc = subdivide(Vc, Fc)
    rc = np.linalg.norm(Vc[:8], axis=1)
    check(9, "triangulating a cube breaks its symmetry", np.ptp(rc) > 0.05 and len(set(val[:8])) > 1,
          f"corner valences {sorted(set(val[:8].tolist()))}, corner limit radii {rc.min():.4f}..{rc.max():.4f}")

    # 10. render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
    def draw(pos, V, F, title, steps, col, cage=True):
        ax = fig.add_axes(pos, projection="3d"); ax.set_facecolor("#0f0f12")
        V0, F0 = V, F
        for _ in range(steps):
            V, F = subdivide(V, F)
        T = V[F]
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True)
        sh = np.clip(N @ light, 0, 1)[:, None] * 0.75 + 0.2
        pc = Poly3DCollection(T, facecolors=np.clip(np.array(col) * sh, 0, 1), edgecolors="none")
        ax.add_collection3d(pc)
        if cage:
            for f in F0:
                q = V0[list(f) + [f[0]]]; ax.plot(q[:, 0], q[:, 1], q[:, 2], color="#8899aa", lw=0.5, alpha=0.6)
        lim = np.abs(V0).max() * 0.9
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
        ax.set_box_aspect((1, 1, 1)); ax.set_axis_off(); ax.view_init(22, 35)
        ax.set_title(title, color="#ddd", fontsize=8)
    draw([0.0, 0.52, 0.25, 0.44], *tetrahedron(), "tetrahedron (valence 3), 4 steps", 4, (1.0, 0.62, 0.3))
    draw([0.25, 0.52, 0.25, 0.44], *octahedron(), "octahedron (valence 4), 4 steps", 4, (0.35, 0.65, 1.0))
    draw([0.5, 0.52, 0.25, 0.44], *icosahedron(), "icosahedron (valence 5), 3 steps", 3, (0.45, 0.85, 0.55))
    draw([0.75, 0.52, 0.25, 0.44], *cube_tri(), "triangulated cube: lopsided", 4, (0.9, 0.5, 0.75))
    # a spiky star: icosahedron with face apices pulled out
    V, F = icosahedron()
    cen = V[F].mean(1); cen = cen / np.linalg.norm(cen, axis=1, keepdims=True) * 1.9
    nV = len(V); V2 = np.vstack([V, cen]); F2 = []
    for i, f in enumerate(F):
        c = nV + i; F2 += [[f[0], f[1], c], [f[1], f[2], c], [f[2], f[0], c]]
    draw([0.0, 0.03, 0.33, 0.47], V2, np.array(F2), "stellated icosahedron cage, 3 steps", 3, (0.95, 0.8, 0.4))
    draw([0.33, 0.03, 0.33, 0.47], *torus(10, 6, 1.0, 0.45), "coarse torus (all valence 6: box spline), 3 steps", 3, (0.55, 0.75, 1.0))
    ax = fig.add_axes([0.72, 0.08, 0.26, 0.36], facecolor="#0f0f12")
    ns = np.arange(3, 13)
    ax.plot(ns, 3 / 8 + 0.25 * np.cos(2 * np.pi / ns), "o-", color="#58a6ff", ms=3, label="subdominant 3/8 + cos(2pi/n)/4")
    ax.plot(ns, 5 / 8 - ns * beta_loop(ns), "s-", color="#ff9e4a", ms=3, label="5/8 - n beta (Loop)")
    ax.plot(ns, 5 / 8 - ns * beta_warren(ns), "^--", color="#9ad", ms=3, label="5/8 - n beta (Warren)")
    ax.set_xlabel("valence n", color="#aaa", fontsize=7); ax.tick_params(colors="#aaa", labelsize=7)
    for s in ax.spines.values(): s.set_color("#555")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    ax.set_title("1-ring eigenvalues", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
