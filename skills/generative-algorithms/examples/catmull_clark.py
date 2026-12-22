"""Catmull-Clark subdivision surfaces on closed polygon meshes, own numpy code (render with matplotlib).

One step (Catmull and Clark 1978, as given in K. Joy's notes and Wikipedia):
  face point   = average of the face's vertices
  edge point   = average of the edge's two endpoints and the two adjacent face points
  vertex point = (F + 2 R + (n - 3) P) / n, with n the valence, F the average of the adjacent face points
                 and R the average of the midpoints of the n edges at P
Each n-sided face becomes n quads (face point, edge point, vertex point, edge point). Repeating the
step converges to a surface that is a uniform bicubic B-spline wherever vertices have valence 4,
and stays tangent-plane continuous at the few "extraordinary" vertices, whose number stops changing
after the first step. Closed meshes only here (no boundary or crease rules).

    python3 catmull_clark.py --out catmull_clark.png     (render + 10 checks, exit 1 on failure)
"""
import argparse, itertools, math, sys, time
import numpy as np


def edges_of(faces):
    """Map undirected edge (a, b), a < b -> list of adjacent face indices."""
    E = {}
    for fi, f in enumerate(faces):
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            E.setdefault((min(a, b), max(a, b)), []).append(fi)
    return E


def subdivide(V, faces):
    V = np.asarray(V, float)
    E = edges_of(faces)
    assert all(len(fs) == 2 for fs in E.values()), "closed manifold meshes only"
    nV, nF = len(V), len(faces)
    fp = np.array([V[f].mean(0) for f in faces])
    eidx = {e: i for i, e in enumerate(E)}
    ep = np.array([(V[a] + V[b] + fp[E[(a, b)][0]] + fp[E[(a, b)][1]]) / 4 for (a, b) in E])
    # per-vertex sums
    nb_faces = [[] for _ in range(nV)]
    for fi, f in enumerate(faces):
        for v in f:
            nb_faces[v].append(fi)
    nb_mid = [[] for _ in range(nV)]
    for (a, b) in E:
        m = 0.5 * (V[a] + V[b])
        nb_mid[a].append(m)
        nb_mid[b].append(m)
    vp = np.empty_like(V)
    for v in range(nV):
        n = len(nb_mid[v])
        F = fp[nb_faces[v]].mean(0)
        R = np.mean(nb_mid[v], axis=0)
        vp[v] = (F + 2 * R + (n - 3) * V[v]) / n
    # new vertex array: old vertices, then face points, then edge points
    newV = np.vstack([vp, fp, ep])
    F0, E0 = nV, nV + nF
    newF = []
    for fi, f in enumerate(faces):
        m = len(f)
        for k in range(m):
            a, b, c = f[k - 1], f[k], f[(k + 1) % m]
            e_in = E0 + eidx[(min(a, b), max(a, b))]
            e_out = E0 + eidx[(min(b, c), max(b, c))]
            newF.append([b, e_out, F0 + fi, e_in])
    return newV, newF


def valences(V, faces):
    val = np.zeros(len(V), int)
    for (a, b) in edges_of(faces):
        val[a] += 1
        val[b] += 1
    return val


def cube():
    V = np.array(list(itertools.product((-1, 1), repeat=3)), float)
    faces = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return V, faces


def prism():
    a = [(math.cos(t), math.sin(t)) for t in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    V = np.array([(x, y, -1) for x, y in a] + [(x, y, 1) for x, y in a])
    faces = [[0, 2, 1], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]]
    return V, faces


def torus_grid(nu=8, nv=6, R=2.0, r=0.8):
    V = []
    for i in range(nu):
        for j in range(nv):
            u, v = 2 * math.pi * i / nu, 2 * math.pi * j / nv
            V.append(((R + r * math.cos(v)) * math.cos(u), (R + r * math.cos(v)) * math.sin(u), r * math.sin(v)))
    idx = lambda i, j: (i % nu) * nv + (j % nv)
    faces = [[idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)] for i in range(nu) for j in range(nv)]
    return np.array(V), faces


def ring_of_cubes():
    """A square ring of 8 unit cubes (genus 1), built as a quad mesh on a 4x4x2 lattice."""
    cells = {(x, y) for x in range(3) for y in range(3) if (x, y) != (1, 1)}
    quads, verts = [], {}

    def vid(p):
        if p not in verts:
            verts[p] = len(verts)
        return verts[p]

    for (x, y) in cells:
        for d, (dx, dy, dz) in enumerate([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]):
            if dz == 0 and (x + dx, y + dy) in cells:
                continue
            c = np.array([x + 0.5, y + 0.5, 0.5])
            n = np.array([dx, dy, dz], float)
            t1 = np.array([0, 0, 1.0]) if dz == 0 else np.array([1.0, 0, 0])
            t2 = np.cross(n, t1)
            pts = [c + 0.5 * n + 0.5 * (s1 * t1 + s2 * t2) for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            quads.append([vid(tuple(np.round(p * 2).astype(int))) for p in pts])
    V = np.zeros((len(verts), 3))
    for p, i in verts.items():
        V[i] = np.array(p) / 2.0
    return V - V.mean(0), quads


def face_normals(V, faces):
    N = []
    for f in faces:
        p = V[f]
        n = np.zeros(3)
        for k in range(len(f)):
            n += np.cross(p[k], p[(k + 1) % len(f)])
        N.append(n / np.linalg.norm(n))
    return np.array(N)


def max_dihedral(V, faces):
    N = face_normals(V, faces)
    E = edges_of(faces)
    return max(math.degrees(math.acos(np.clip(np.dot(N[a], N[b]), -1, 1))) for a, b in E.values())


def bspline_refine_periodic(P):
    """Uniform cubic B-spline refinement of a periodic 2D control grid (tensor product of the
    1D masks: new vertex (1, 6, 1)/8, new edge (4, 4)/8) - the regular case Catmull-Clark generalises."""
    def refine1(A, axis):
        A = np.moveaxis(A, axis, 0)
        prev, nxt = np.roll(A, 1, 0), np.roll(A, -1, 0)
        vert = (prev + 6 * A + nxt) / 8
        edge = (A + nxt) / 2
        out = np.empty((2 * A.shape[0],) + A.shape[1:])
        out[0::2], out[1::2] = vert, edge
        return np.moveaxis(out, 0, axis)
    return refine1(refine1(P, 0), 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="catmull_clark.png")
    ap.add_argument("--seed", type=int, default=4, help="seed of the random affine map in check 8")
    args = ap.parse_args()
    t0 = time.time()
    fails = 0

    def check(i, name, ok, info):
        nonlocal fails
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {info}")
        fails += 0 if ok else 1

    # 1. counts and Euler characteristic: V' = V + E + F, F' = sum of face sizes
    rows, ok1 = [], True
    for name, (V, F) in (("cube", cube()), ("prism", prism()), ("ring", ring_of_cubes())):
        nE = len(edges_of(F))
        chi = len(V) - nE + len(F)
        V2, F2 = subdivide(V, F)
        nE2 = len(edges_of(F2))
        chi2 = len(V2) - nE2 + len(F2)
        ok1 &= len(V2) == len(V) + nE + len(F) and len(F2) == sum(len(f) for f in F) and chi2 == chi
        rows.append(f"{name}: V {len(V)}->{len(V2)}, F {len(F)}->{len(F2)}, chi {chi}->{chi2}")
    check(1, "vertex/face counts and Euler characteristic", ok1, "; ".join(rows))

    # 2.-3. all quads after one step; extraordinary vertices stop changing after the first step
    V, F = prism()
    counts, allq = [], []
    for _ in range(4):
        val = valences(V, F)
        counts.append(int(np.sum(val != 4)))
        V, F = subdivide(V, F)
        allq.append(all(len(f) == 4 for f in F))
    check(2, "every face is a quad after one step", all(allq), f"prism (2 triangles + 3 quads): quads after steps 1-4: {allq}")
    check(3, "extraordinary vertex count constant after step 1", counts[1] == counts[2] == counts[3],
          f"valence != 4 vertices at levels 0-3: {counts} (6 valence-3 corners + 2 triangle centres)")

    # 4. regular case = bicubic B-spline refinement (torus grid, all valence 4)
    nu, nv = 8, 6
    V, F = torus_grid(nu, nv)
    V2, F2 = subdivide(V, F)
    P = V.reshape(nu, nv, 3)
    Pr = bspline_refine_periodic(P)
    # map Catmull-Clark's new points to grid positions: vertex (2i, 2j), face (2i+1, 2j+1), edges between
    G = np.full((2 * nu, 2 * nv, 3), np.nan)
    for i in range(nu):
        for j in range(nv):
            G[2 * i, 2 * j] = V2[i * nv + j]
    for fi, f in enumerate(F):
        i, j = divmod(f[0], nv)
        G[2 * i + 1, 2 * j + 1] = V2[len(V) + fi]
    E = list(edges_of(F))
    for k, (a, b) in enumerate(E):
        ia, ja = divmod(a, nv)
        ib, jb = divmod(b, nv)
        if ia == ib:
            j = ja if (ja + 1) % nv == jb else jb
            G[2 * ia, 2 * j + 1] = V2[len(V) + len(F) + k]
        else:
            i = ia if (ia + 1) % nu == ib else ib
            G[2 * i + 1, 2 * ja] = V2[len(V) + len(F) + k]
    err4 = float(np.nanmax(np.abs(G - Pr)))
    check(4, "valence-4 regions = uniform bicubic B-spline refinement", not np.isnan(G).any() and err4 < 1e-12,
          f"torus 8x6 control grid: max difference from tensor-product (1,6,1)/8 and (4,4)/8 masks {err4:.1e}")

    # 5. limit position of a regular vertex = (1,4,1)/6 x (1,4,1)/6 mask; subdivision converges at 1/4 per step
    w1 = np.array([1, 4, 1]) / 6.0
    i0, j0 = 3, 2
    lim = sum(w1[a] * w1[b] * P[(i0 + a - 1) % nu, (j0 + b - 1) % nv] for a in range(3) for b in range(3))
    Vk, Fk = V, F
    errs = []
    for _ in range(5):
        Vk, Fk = subdivide(Vk, Fk)
        errs.append(float(np.linalg.norm(Vk[i0 * nv + j0] - lim)))   # old vertices keep their index
    rates = [errs[k + 1] / errs[k] for k in range(4)]
    check(5, "vertex converges to the B-spline limit point, error x1/4 per step",
          all(abs(r - 0.25) < 0.01 for r in rates) and errs[-1] < 1e-3,
          f"distance to limit {', '.join(f'{e:.2e}' for e in errs)}; ratios {', '.join(f'{r:.4f}' for r in rates)}")

    # 6. smoothing: largest angle between neighbouring face normals shrinks every step (cube)
    V, F = cube()
    ang, levels = [], [(V, F)]
    for _ in range(5):
        ang.append(max_dihedral(V, F))
        V, F = subdivide(V, F)
        levels.append((V, F))
    ang.append(max_dihedral(V, F))
    check(6, "max dihedral angle falls every step", all(ang[k + 1] < ang[k] for k in range(5)) and ang[-1] < 6,
          f"cube levels 0-5: {', '.join(f'{a:.2f}' for a in ang)} deg")

    # 7. the cube's 48 symmetries survive: the vertex set is unchanged by axis permutations and sign flips
    Vc = levels[3][0]
    key = lambda X: np.array(sorted(map(tuple, np.round(X, 10))))
    base = key(Vc)
    ok7 = True
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((-1, 1), repeat=3):
            ok7 &= np.array_equal(key(Vc[:, perm] * np.array(signs)), base)
    r = np.linalg.norm(Vc, axis=1)
    check(7, "octahedral symmetry kept (48 maps)", ok7,
          f"level 3: {len(Vc)} vertices map onto themselves; radius {r.min():.4f}..{r.max():.4f} (cube corners at 1.732)")

    # 8. affine invariance and convex hull: subdivide(A x + b) = A subdivide(x) + b
    rng = np.random.default_rng(args.seed)
    A = rng.normal(size=(3, 3))
    b = rng.normal(size=3)
    V, F = ring_of_cubes()
    V2a, _ = subdivide(V @ A.T + b, F)
    V2b, _ = subdivide(V, F)
    aff = float(np.abs(V2a - (V2b @ A.T + b)).max())
    inside = bool(np.all(V2b.min(0) >= V.min(0) - 1e-12) and np.all(V2b.max(0) <= V.max(0) + 1e-12))
    check(8, "affine invariance; new points stay in the old bounding box", aff < 1e-12 and inside,
          f"max difference {aff:.1e} under a random affine map; bounding box kept")

    # 9. genus-1 mesh: Euler characteristic 0 kept through 3 steps, all vertices of valence 3..6
    V, F = ring_of_cubes()
    chis = []
    for _ in range(3):
        V, F = subdivide(V, F)
        chis.append(len(V) - len(edges_of(F)) + len(F))
    val = valences(V, F)
    check(9, "ring of 8 cubes stays a torus (chi = 0)", chis == [0, 0, 0],
          f"chi after 1-3 steps {chis}; {len(F)} quads; valences {sorted(set(val.tolist()))}")
    ring3 = (V, F)

    # 10. render: cube levels 0-3 and the ring after 3 steps
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    shows = [(levels[0], "cube"), (levels[1], "1 step"), (levels[2], "2 steps"), (levels[4], "4 steps"),
             (ring_of_cubes(), "ring of cubes"), (ring3, "ring, 3 steps")]
    fig = plt.figure(figsize=(12, 7.2), dpi=100)
    fig.patch.set_facecolor((0.97, 0.96, 0.93))
    for k, ((V, F), title) in enumerate(shows):
        ax = fig.add_subplot(2, 3, k + 1, projection="3d")
        N = face_normals(V, F)
        shade = 0.25 + 0.75 * np.clip(N @ light, 0, 1)
        base = np.array([0.85, 0.45, 0.25]) if k < 4 else np.array([0.25, 0.55, 0.75])
        cols = np.clip(base[None] * shade[:, None] + 0.08, 0, 1)
        poly = Poly3DCollection([V[f] for f in F], facecolors=cols,
                                edgecolors=(0.1, 0.1, 0.1, 0.35 if len(F) < 2000 else 0.0), linewidths=0.4)
        ax.add_collection3d(poly)
        lim = np.abs(V).max() * 1.0
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
        ax.view_init(elev=24, azim=-58)
        ax.set_box_aspect((1, 1, 1))
        ax.set_axis_off()
        ax.set_title(f"{title} ({len(F)} faces)", fontsize=10)
    fig.tight_layout()
    fig.savefig(args.out, facecolor=fig.get_facecolor())
    from PIL import Image
    arr = np.asarray(Image.open(args.out).convert("RGB")).astype(float)
    check(10, "render", arr.std() > 20, f"{args.out} {arr.shape[1]}x{arr.shape[0]}, pixel std {arr.std():.1f}")
    print(f"{10 - fails}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
