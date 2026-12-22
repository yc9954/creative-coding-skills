"""Doo-Sabin subdivision of closed polygon meshes (any face sizes), own numpy code (render with matplotlib).

One step (Doo and Sabin 1978; weights as in C. Sequin's CS284 notes and N. Dodgson's Cambridge notes):
  every face f with corners v_0..v_{n-1} gets n new points  p_{f,i} = sum_j a_ij v_j  with
      a_ij = (3 + 2 cos(2 pi (i - j) / n)) / (4 n)   for j != i,      a_ii = (n + 5) / (4 n)
  (for a quad that is 9:3:3:1, the tensor product of Chaikin's 3/4, 1/4 corner cutting). Then connect:
      F-face: a face's own new points (same n),  E-face: a quad across every old edge,
      V-face: a k-gon around every old vertex of valence k.
Every new vertex has valence 4. On regular quad regions the limit is the biquadratic B-spline; non-quad faces
stay as single n-gons and shrink to points with tangent-plane continuity there.

    python3 doo_sabin.py --out doo_sabin.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


def weights(n, sequin_only=False):
    i = np.arange(n)
    A = (3 + 2 * np.cos(2 * np.pi * (i[:, None] - i[None, :]) / n)) / (4 * n)
    if not sequin_only:
        A[i, i] = (n + 5) / (4 * n)
    return A


def subdivide(V, faces):
    V = np.asarray(V, float)
    newV, fp = [], []                          # fp[f][k] = index of the new point of face f at its k-th corner
    for f in faces:
        n = len(f)
        P = weights(n) @ V[list(f)]
        base = len(newV); newV.extend(P); fp.append([base + k for k in range(n)])
    # half-edge lookup: directed edge (a, b) -> (face, corner index of a)
    he = {}
    for fi, f in enumerate(faces):
        for k in range(len(f)):
            he[(f[k], f[(k + 1) % len(f)])] = (fi, k)
    F2 = [list(p) for p in fp]                 # F-faces
    seen = set()
    for (a, b), (fi, k) in he.items():         # E-faces
        if (b, a) in seen:
            continue
        seen.add((a, b))
        gi, m = he[(b, a)]                     # in face g the edge runs b -> a, b at corner m
        fa, fb = fp[fi][k], fp[fi][(k + 1) % len(faces[fi])]
        gb, ga = fp[gi][m], fp[gi][(m + 1) % len(faces[gi])]
        F2.append([fb, fa, ga, gb])
    # V-faces: walk the faces around each vertex
    out_of = {}
    for (a, b), (fi, k) in he.items():
        out_of.setdefault(a, []).append((a, b))
    for v, edges in out_of.items():
        start = edges[0]; ring = []; e = start
        while True:
            fi, k = he[e]
            ring.append(fp[fi][k])
            f = faces[fi]
            prev = f[(k - 1) % len(f)]            # edge prev -> v in this face; its twin v -> prev is in the next face
            e = (v, prev)
            if e == start:
                break
            assert len(ring) <= len(edges), "non-manifold"
        F2.append(ring)
    return np.array(newV), F2


# ---------------------------------------------------------------- meshes
def cube():
    V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return V, F


def tetrahedron():
    V = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float)
    return V, [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]


def prism(n=5):
    a = np.arange(n) * 2 * np.pi / n
    V = np.vstack([np.stack([np.cos(a), np.sin(a), -np.ones(n) * 0.8], 1), np.stack([np.cos(a), np.sin(a), np.ones(n) * 0.8], 1)])
    F = [list(range(n))[::-1], list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        F.append([i, j, n + j, n + i])
    return V, F


def torus_quads(nu=8, nv=6, R=1.0, r=0.45):
    u = np.arange(nu) * 2 * np.pi / nu; w = np.arange(nv) * 2 * np.pi / nv
    U, W = np.meshgrid(u, w, indexing="ij")
    V = np.stack([(R + r * np.cos(W)) * np.cos(U), (R + r * np.cos(W)) * np.sin(U), r * np.sin(W)], -1).reshape(-1, 3)
    idx = lambda i, j: (i % nu) * nv + (j % nv)
    F = [[idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)] for i in range(nu) for j in range(nv)]
    return V, F


def counts(V, F):
    E = {tuple(sorted((f[k], f[(k + 1) % len(f)]))) for f in F for k in range(len(f))}
    return len(V), len(E), len(F)


def oriented_ok(F):
    """Closed, consistently oriented 2-manifold: every directed edge once, and its reverse once."""
    d = {}
    for f in F:
        for k in range(len(f)):
            e = (f[k], f[(k + 1) % len(f)])
            d[e] = d.get(e, 0) + 1
    return all(c == 1 for c in d.values()) and all((b, a) in d for (a, b) in d)


def triangulate(V, F):
    T = []
    for f in F:
        c = V[f].mean(0)
        for k in range(len(f)):
            T.append([c, V[f[k]], V[f[(k + 1) % len(f)]]])
    return np.array(T)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="doo_sabin.png")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{'PASS' if ok else 'FAIL'}] {i}. {name}: {msg}")
        if not ok:
            fails.append(i)

    meshes = {"cube": cube(), "tetrahedron": tetrahedron(), "pentagonal prism": prism(5), "torus 8x6": torus_quads()}

    # 1. counts: V' = 2E, E' = 4E, F' = F + E + V; Euler characteristic kept; oriented manifold
    ok, rows = True, []
    for name, (V, F) in meshes.items():
        chis = []
        for _ in range(3):
            v, e, f = counts(V, F)
            V2, F2 = subdivide(V, F)
            v2, e2, f2 = counts(V2, F2)
            ok &= (v2, e2, f2) == (2 * e, 4 * e, f + e + v) and oriented_ok(F2)
            chis.append(v2 - e2 + f2); V, F = V2, F2
        ok &= len(set(chis)) == 1
        rows.append(f"{name} chi {chis[0]}")
    check(1, "V' = 2E, E' = 4E, F' = F + E + V, Euler characteristic, consistent orientation", ok, ", ".join(rows))

    # 2. after one step every vertex has valence 4
    V, F = subdivide(*prism(5))
    val = np.zeros(len(V), int)
    for f in F:
        for k in range(len(f)):
            val[f[k]] += 1
    check(2, "every new vertex has valence 4", (val == 4).all(), f"valences {sorted(set(val.tolist()))} over {len(V)} vertices")

    # 3. weights: rows sum to 1 only with a_ii = (n+5)/(4n); the cos formula alone sums to 3/4; quads give 9:3:3:1
    sums = {n: weights(n).sum(1) for n in range(3, 11)}
    seq = {n: weights(n, True).sum(1) for n in range(3, 11)}
    q = np.round(weights(4)[0] * 16, 12)
    ok3 = all(np.allclose(s, 1) for s in sums.values()) and all(np.allclose(s, 0.75) for s in seq.values()) and list(q) == [9, 3, 1, 3]
    check(3, "face weights", ok3, f"row sums 1 for n 3..10; (3 + 2 cos)/(4n) on the diagonal too sums to {seq[5][0]:.4f}; "
          f"quad weights x16 = {q.astype(int).tolist()} (9:3:3:1)")

    # 4. eigenvalues of the face map: 1, 1/2 (twice), 1/4 (rest) for every n
    ok, rows = True, []
    for n in range(3, 11):
        ev = np.sort(np.real(np.linalg.eigvals(weights(n))))[::-1]
        pred = np.array([1, 0.5, 0.5] + [0.25] * (n - 3))
        ok &= np.allclose(ev, pred, atol=1e-12)
    check(4, "face-map eigenvalues 1, 1/2, 1/2, 1/4... for n 3..10 (independent of n)", ok,
          f"n 5: {np.round(np.sort(np.real(np.linalg.eigvals(weights(5))))[::-1], 6).tolist()}")

    # 5. quad grid: one Doo-Sabin step = tensor-product Chaikin refinement (biquadratic B-spline)
    nu, nv = 8, 6
    Vt, Ft = torus_quads(nu, nv)
    G = Vt.reshape(nu, nv, 3)
    def chaikin(a, ax):
        prev, nxt = a, np.roll(a, -1, ax)
        e, o = 0.75 * prev + 0.25 * nxt, 0.25 * prev + 0.75 * nxt
        out = np.stack([e, o], ax + 1)
        shp = list(a.shape); shp[ax] *= 2
        return out.reshape(shp)
    C = chaikin(chaikin(G, 0), 1).reshape(-1, 3)
    D, _ = subdivide(Vt, Ft)
    dist = np.min(np.linalg.norm(D[:, None] - C[None], axis=2), 1)
    check(5, "quad mesh: same points as tensor Chaikin (biquadratic B-spline refinement)", dist.max() < 1e-12,
          f"{len(D)} points, max distance to the Chaikin grid {dist.max():.1e}")

    # 6. non-quad faces: their count is fixed after the first step and each one shrinks by 1/2 per step
    V, F = prism(5)
    nq, sizes = [], []
    for _ in range(5):
        V, F = subdivide(V, F)
        nq.append(sum(len(f) != 4 for f in F))
        pent = [f for f in F if len(f) == 5]
        sizes.append(np.mean([np.linalg.norm(V[f] - V[f].mean(0), axis=1).mean() for f in pent]))
    ratios = [sizes[i + 1] / sizes[i] for i in range(len(sizes) - 1)]
    check(6, "extraordinary faces: count fixed, shrink at 1/2 per step", len(set(nq[1:])) == 1 and all(abs(r - 0.5) < 0.02 for r in ratios[1:]),
          f"non-quad faces per step {nq}; pentagon size ratio {', '.join(f'{r:.4f}' for r in ratios)}")

    # 7. affine invariance
    rng = np.random.default_rng(a.seed)
    A = rng.normal(size=(3, 3)); tv = rng.normal(size=3)
    V, F = prism(5)
    W1, _ = subdivide(V @ A.T + tv, F); W2, _ = subdivide(V, F)
    err = np.abs(W1 - (W2 @ A.T + tv)).max()
    check(7, "affine invariance", err < 1e-12, f"max error {err:.1e}")

    # 8. smoothing: largest dihedral angle falls about 2x per step
    def dihedral(V, F):
        N = []
        for f in F:
            P = V[f]; c = P.mean(0)
            nrm = sum(np.cross(P[k] - c, P[(k + 1) % len(f)] - c) for k in range(len(f)))
            N.append(nrm / np.linalg.norm(nrm))
        N = np.array(N)
        ef = {}
        for fi, f in enumerate(F):
            for k in range(len(f)):
                ef.setdefault(tuple(sorted((f[k], f[(k + 1) % len(f)]))), []).append(fi)
        return max(np.degrees(np.arccos(np.clip(N[x] @ N[y], -1, 1))) for x, y in ef.values())
    V, F = cube(); dh = []
    for _ in range(5):
        V, F = subdivide(V, F); dh.append(dihedral(V, F))
    rr = [dh[i + 1] / dh[i] for i in range(len(dh) - 1)]
    check(8, "max dihedral angle falls toward x1/2 per step (cube)", all(r < 0.7 for r in rr) and rr[-1] < 0.6,
          "degrees " + " -> ".join(f"{d:.2f}" for d in dh) + " (ratios " + ", ".join(f"{r:.2f}" for r in rr) + ")")

    # 9. shrinkage: a cube with corners at radius sqrt(3) and faces at 1
    rad = np.linalg.norm(V, axis=1)
    check(9, "approximating: the limit sits inside the cage", rad.max() < 1.5 and rad.min() > 0.8,
          f"cube after 5 steps: radius {rad.min():.4f}..{rad.max():.4f} (cage corners {math.sqrt(3):.4f}, face centres 1)")

    # 10. render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(11.1, 8.1), dpi=100, facecolor="#0f0f12")
    light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
    def draw(pos, V, F, title, steps, col, show_faces=False):
        ax = fig.add_axes(pos, projection="3d"); ax.set_facecolor("#0f0f12")
        V0, F0 = V, F
        for _ in range(steps):
            V, F = subdivide(V, F)
        polys = [V[f] for f in F]
        cols = []
        for f in F:
            P = V[f]; c = P.mean(0)
            nrm = sum(np.cross(P[k] - c, P[(k + 1) % len(f)] - c) for k in range(len(f)))
            nrm /= np.linalg.norm(nrm)
            sh = max(nrm @ light, 0) * 0.75 + 0.2
            base = np.array(col) if (len(f) == 4 or not show_faces) else np.array([1.0, 0.35, 0.3])
            cols.append(np.clip(base * sh, 0, 1))
        ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors=(0, 0, 0, 0.15) if steps < 3 else "none", linewidths=0.3))
        for f in F0:
            q = V0[list(f) + [f[0]]]; ax.plot(q[:, 0], q[:, 1], q[:, 2], color="#8899aa", lw=0.5, alpha=0.6)
        lim = np.abs(V0).max() * 0.85
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
        ax.set_box_aspect((1, 1, 1)); ax.set_axis_off(); ax.view_init(24, 35)
        ax.set_title(title, color="#ddd", fontsize=8)
    draw([0.0, 0.52, 0.25, 0.44], *cube(), "cube, 1 step (F-, E-, V-faces)", 1, (0.35, 0.65, 1.0))
    draw([0.25, 0.52, 0.25, 0.44], *cube(), "cube, 4 steps", 4, (0.35, 0.65, 1.0))
    draw([0.5, 0.52, 0.25, 0.44], *tetrahedron(), "tetrahedron, 4 steps (triangles in red)", 4, (1.0, 0.62, 0.3), True)
    draw([0.75, 0.52, 0.25, 0.44], *prism(5), "pentagonal prism, 4 steps (n-gons red)", 4, (0.45, 0.85, 0.55), True)
    # an "L" of boxes: a few cubes glued (quad cage with valence 3, 5 corners)
    Vl = np.array([[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1, 2)] + [[x, 2, z] for z in (0, 1) for x in (0, 1)], float)
    idx = {tuple(p): i for i, p in enumerate(Vl.astype(int).tolist())}
    def q(*pts): return [idx[p] for p in pts]
    Fl = [q((0,0,0),(0,1,0),(1,1,0),(1,0,0)), q((1,0,0),(1,1,0),(2,1,0),(2,0,0)), q((0,1,0),(0,2,0),(1,2,0),(1,1,0)),
          q((0,0,1),(1,0,1),(1,1,1),(0,1,1)), q((1,0,1),(2,0,1),(2,1,1),(1,1,1)), q((0,1,1),(1,1,1),(1,2,1),(0,2,1)),
          q((0,0,0),(1,0,0),(1,0,1),(0,0,1)), q((1,0,0),(2,0,0),(2,0,1),(1,0,1)),
          q((2,0,0),(2,1,0),(2,1,1),(2,0,1)),
          q((2,1,0),(1,1,0),(1,1,1),(2,1,1)), q((1,1,0),(1,2,0),(1,2,1),(1,1,1)),
          q((1,2,0),(0,2,0),(0,2,1),(1,2,1)),
          q((0,2,0),(0,1,0),(0,1,1),(0,2,1)), q((0,1,0),(0,0,0),(0,0,1),(0,1,1))]
    Vl = (Vl - Vl.mean(0)) * 1.2
    draw([0.0, 0.03, 0.33, 0.47], Vl, Fl, "L-shaped block, 4 steps", 4, (0.95, 0.8, 0.4))
    draw([0.33, 0.03, 0.33, 0.47], *torus_quads(8, 6), "quad torus = biquadratic B-spline, 4 steps", 4, (0.55, 0.75, 1.0))
    ax = fig.add_axes([0.72, 0.1, 0.25, 0.32], facecolor="#0f0f12")
    ax.plot(range(1, 6), sizes, "o-", color="#ff9e4a", ms=3, label="pentagon size")
    ax.plot(range(1, 6), [sizes[0] * 0.5 ** k for k in range(5)], "--", color="#888", lw=0.8, label="x 1/2 per step")
    ax.set_yscale("log"); ax.set_xlabel("step", color="#aaa", fontsize=7); ax.tick_params(colors="#aaa", labelsize=7)
    for s in ax.spines.values(): s.set_color("#555")
    ax.legend(fontsize=6, facecolor="#1a1a20", labelcolor="#ddd", edgecolor="#444")
    ax.set_title("extraordinary face shrinks at eigenvalue 1/2", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
