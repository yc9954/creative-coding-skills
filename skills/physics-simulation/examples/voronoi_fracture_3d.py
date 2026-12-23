"""3D Voronoi fracture: shatter a block into convex polyhedral shards, then send them flying.

Like Voro++, every cell is built on its own: start from the block (a convex polyhedron) and cut it with the
bisector plane of the seed and each neighbour, keeping the seed's side. One cut = clip every face against the
plane (Sutherland-Hodgman in 3D) and close the hole with a cap polygon made of the new points.
Extras: seeds dense near an impact point; a "security radius" that skips neighbours too far away to cut the
cell (a neighbour farther than twice the cell's farthest corner cannot reach it); radical (power / Laguerre)
cells where seed radii shift the planes; mass properties from tetrahedra; rigid flight with spin.

Own numpy code; render with matplotlib.
    python3 voronoi_fracture_3d.py --out voronoi_fracture_3d.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np


def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
    F = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 4, 7, 3]]   # CCW seen from outside
    return [v[f] for f in F]


def cut(poly, n, d, eps=1e-12):
    """Keep the part of convex polyhedron `poly` (list of faces) with n.x <= d."""
    out, cap = [], []
    for F in poly:
        s = F @ n - d
        if (s <= eps).all():
            out.append(F); cap += [p for p, sv in zip(F, s) if abs(sv) <= eps]
            continue
        if (s > -eps).all():
            cap += [p for p, sv in zip(F, s) if abs(sv) <= eps]
            continue
        G = []
        for k in range(len(F)):
            p, q, sp, sq = F[k - 1], F[k], s[k - 1], s[k]
            if sq <= eps:
                if sp > eps:
                    x = p + (q - p) * (sp / (sp - sq)); G.append(x); cap.append(x)
                G.append(q)
                if abs(sq) <= eps:
                    cap.append(q)
            elif sp <= eps:
                x = p + (q - p) * (sp / (sp - sq)); G.append(x); cap.append(x)
        G = dedupe(np.array(G))
        if len(G) >= 3:
            out.append(G)
    if not out:
        return []
    if len(cap) >= 3:
        C = dedupe(np.array(cap))
        if len(C) >= 3:
            c = C.mean(0)
            u = C[0] - c; u -= (u @ n) * n / (n @ n); u /= np.linalg.norm(u)
            v = np.cross(n / np.linalg.norm(n), u)
            ang = np.arctan2((C - c) @ v, (C - c) @ u)
            out.append(C[np.argsort(ang)])          # counter-clockwise about +n = outward
    return out


def dedupe(P, tol=1e-10):
    keep = []
    for p in P:
        if not any(np.linalg.norm(p - q) < tol for q in keep):
            keep.append(p)
    return np.array(keep)


def verts(poly):
    return dedupe(np.vstack(poly))


def props(poly):
    """Volume, centroid, inertia tensor about the centroid (unit density), by tetrahedra from the origin."""
    V, S1, C = 0.0, np.zeros(3), np.zeros((3, 3))
    for F in poly:
        for k in range(1, len(F) - 1):
            a, b, c = F[0], F[k], F[k + 1]
            v = a @ np.cross(b, c) / 6
            s = a + b + c
            V += v; S1 += v * s / 4
            C += v / 20 * (np.outer(a, a) + np.outer(b, b) + np.outer(c, c) + np.outer(s, s))
    m = S1 / V
    C -= V * np.outer(m, m)
    I = np.trace(C) * np.eye(3) - C
    return V, m, I


def cell(block, S, i, R=None, prune=True):
    """Cell of seed i. R = radii for the radical (power) diagram. Returns faces and the number of plane cuts made."""
    poly = [F.copy() for F in block]
    s = S[i]
    order = np.argsort(np.linalg.norm(S - s, axis=1))
    cuts = 0
    for j in order[1:]:
        dj = np.linalg.norm(S[j] - s)
        if prune and R is None:
            rmax = np.linalg.norm(verts(poly) - s, axis=1).max()
            if dj > 2 * rmax:
                break                     # sorted by distance: no farther seed can cut either
        n = S[j] - s
        d = 0.5 * (S[j] @ S[j] - s @ s)
        if R is not None:
            d -= 0.5 * (R[j] ** 2 - R[i] ** 2)
        poly = cut(poly, n, d); cuts += 1
        if not poly:
            break
    return poly, cuts


def inside(poly, X, eps=1e-9):
    ok = np.ones(len(X), bool)
    for F in poly:
        nrm = np.cross(F[1] - F[0], F[2] - F[0])
        for k in range(2, len(F) - 1):
            alt = np.cross(F[k] - F[0], F[k + 1] - F[0])
            if np.linalg.norm(alt) > np.linalg.norm(nrm):
                nrm = alt
        nrm /= np.linalg.norm(nrm)
        ok &= (X - F[0]) @ nrm <= eps
    return ok


def rot(axis, ang):
    a = axis / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="voronoi_fracture_3d.png")
    ap.add_argument("--seed", type=int, default=2)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    lo, hi = np.array([-1.5, -1.0, -0.4]), np.array([1.5, 1.0, 0.4])
    block = box(lo, hi)
    V0, c0, I0 = props(block)
    impact = np.array([-0.5, 0.2, 0.4])
    rng = np.random.default_rng(a.seed)
    S = []
    while len(S) < 70:
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        q = impact + 2.6 * rng.random() ** 2.2 * d
        if (q > lo).all() and (q < hi).all():
            S.append(q)
    S = np.array(S)
    cells, cuts = zip(*[cell(block, S, i) for i in range(len(S))])
    P = [props(c) for c in cells]
    Vs = np.array([p[0] for p in P]); Cs = np.array([p[1] for p in P])

    # 1 volumes add up
    e1 = abs(Vs.sum() - V0) / V0
    check(1, "volume", e1 < 1e-12 and (Vs > 0).all(), f"{len(cells)} shards, sum of volumes {Vs.sum():.15f} vs block {V0:.15f} (rel err {e1:.1e})")

    # 2 closed convex polyhedra: Euler V - E + F = 2, planar faces
    ok2, flat = True, 0.0
    for c in cells:
        Vn = len(verts(c))
        E = sum(len(F) for F in c) // 2
        ok2 &= Vn - E + len(c) == 2
        for F in c:
            nrm = np.cross(F[1] - F[0], F[2] - F[0]); nrm /= np.linalg.norm(nrm)
            flat = max(flat, np.abs((F - F[0]) @ nrm).max())
    nf = [len(c) for c in cells]
    check(2, "closed polyhedra", ok2 and flat < 1e-9, f"V - E + F = 2 for every shard, {min(nf)}-{max(nf)} faces each, face flatness {flat:.1e}")

    # 3 + 4 partition = nearest seed
    X = rng.uniform(lo, hi, (20000, 3))
    M = np.array([inside(c, X) for c in cells])
    nearest = np.argmin(((X[:, None] - S[None]) ** 2).sum(-1), 1)
    hits = M[nearest, np.arange(len(X))]
    cnt = M.sum(0)
    check(3, "nearest seed", hits.all(), f"{hits.sum()}/{len(X)} random points inside their nearest seed's shard")
    check(4, "no gaps or overlaps", (cnt == 1).all(), f"points in 0 / 1 / 2+ shards: {(cnt == 0).sum()} / {(cnt == 1).sum()} / {(cnt > 1).sum()}")

    # 5 small shards near the hit
    dist = np.linalg.norm(Cs - impact, axis=1)
    near, far = np.median(Vs[dist < 0.5]), np.median(Vs[dist > 1.4])
    check(5, "small near the hit", far / near > 8, f"median shard volume {near:.5f} within 0.5 of the impact, {far:.4f} beyond 1.4 (x{far / near:.0f})")

    # 6 security radius: same cells with far fewer cuts
    full = [cell(block, S, i, prune=False) for i in range(len(S))]
    dv = max(abs(props(c)[0] - props(f)[0]) for c, (f, _) in zip(cells, full))
    nf_ = np.array([n for _, n in full]); nc_ = np.array(cuts)
    small = dist < 0.5
    check(6, "security radius", dv < 1e-12 and nc_.sum() < 0.8 * nf_.sum() and nc_[small].mean() < 0.5 * nf_[small].mean(),
          f"plane cuts {nc_.sum()} with the radius test vs {nf_.sum()} cutting by every seed (shards near the hit {nc_[small].mean():.0f} vs "
          f"{nf_[small].mean():.0f} each; big far shards see most seeds anyway); volumes agree to {dv:.1e}")

    # 7 inertia: parallel-axis sum of shard tensors = the block's (box formula)
    Isum = sum(I + V * ((c - c0) @ (c - c0) * np.eye(3) - np.outer(c - c0, c - c0)) for V, c, I in P)
    ext = hi - lo
    Ibox = V0 / 12 * np.diag([ext[1] ** 2 + ext[2] ** 2, ext[0] ** 2 + ext[2] ** 2, ext[0] ** 2 + ext[1] ** 2])
    e7 = np.abs(Isum - Ibox).max() / np.abs(Ibox).max()
    check(7, "inertia tensor", e7 < 1e-12 and np.abs(I0 - Ibox).max() < 1e-12,
          f"sum of shard tensors moved to the block centre vs V/12 (b^2 + c^2, ...): rel err {e7:.1e}; diag {np.diag(Isum).round(12)}")

    # 8 radical (power) cells: radii push the planes, the partition is by power distance
    R = np.where(np.arange(len(S)) % 7 == 0, 0.45, 0.05)
    rc = [cell(block, S, i, R=R)[0] for i in range(len(S))]
    rv = np.array([props(c)[0] if c else 0.0 for c in rc])
    Mr = np.array([inside(c, X) if c else np.zeros(len(X), bool) for c in rc])
    pw = np.argmin(((X[:, None] - S[None]) ** 2).sum(-1) - R[None] ** 2, 1)
    hr = Mr[pw, np.arange(len(X))].all() and (Mr.sum(0) == 1).all()
    big = R == 0.45
    check(8, "power cells", abs(rv.sum() - V0) < 1e-12 and hr and np.median(rv[big]) > 2 * np.median(Vs[big]),
          f"volumes sum to {rv.sum():.15f}, every point in its least-power-distance cell; the 10 seeds given radius 0.45 grow "
          f"x{np.median(rv[big]) / np.median(Vs[big]):.1f} (median); {int((rv == 0).sum())} small-radius seeds lose their cell entirely")

    # 9 rigid flight: volumes and shapes kept, inverse transform reassembles
    t = 0.35

    def flight(t):
        r2 = np.random.default_rng(a.seed + 7)
        out, T = [], []
        for c, (V, m, _) in zip(cells, P):
            dvec = m - impact; dl = np.linalg.norm(dvec) + 1e-9
            vel = 3.0 * np.exp(-dl / 0.8) * dvec / dl + np.array([0, 0, 0.6])
            Rm = rot(r2.normal(size=3), r2.normal() * 2.5 / max(V, 1e-4) ** (1 / 3) * t)
            mt = m + vel * t + np.array([0, 0, -2.0 * t * t])
            out.append([(F - m) @ Rm.T + mt for F in c]); T.append((m, Rm, mt))
        return out, T
    moved, T = flight(t)
    dvol = max(abs(props(q)[0] - V) for q, (V, _, _) in zip(moved, P))
    back = max(max(np.abs((G - mt) @ Rm + m - F).max() for F, G in zip(c, q)) for c, q, (m, Rm, mt) in zip(cells, moved, T))
    check(9, "rigid flight", dvol < 1e-12 and back < 1e-12, f"volume drift {dvol:.1e}, reassembly error {back:.1e}")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from matplotlib import cm
    fig = plt.figure(figsize=(11.2, 7.8), dpi=100, facecolor="#0f0f12")
    light = np.array([0.3, -0.6, 0.75]); light /= np.linalg.norm(light)
    lg = np.log(Vs); cc = cm.magma(0.2 + 0.75 * (lg - lg.min()) / np.ptp(lg))

    def draw(pos, polys, cols, title, lim=(1.7, 1.3, 1.0), view=(24, -58), zr=(-0.8, 1.2)):
        ax = fig.add_axes(pos, projection="3d"); ax.set_facecolor("#0f0f12")
        faces, fc = [], []
        for c, col in zip(polys, cols):
            for F in c:
                nrm = np.cross(F[1] - F[0], F[2] - F[0]); nrm /= np.linalg.norm(nrm) + 1e-30
                faces.append(F); fc.append(np.clip(np.array(col[:3]) * (0.35 + 0.65 * max(nrm @ light, 0)), 0, 1))
        ax.add_collection3d(Poly3DCollection(faces, facecolors=fc, edgecolors="#0f0f12", linewidths=0.3))
        ax.set_xlim(-lim[0], lim[0]); ax.set_ylim(-lim[1], lim[1]); ax.set_zlim(*zr)
        ax.set_box_aspect((2 * lim[0], 2 * lim[1], zr[1] - zr[0])); ax.set_axis_off(); ax.view_init(*view)
        ax.set_title(title, color="#ddd", fontsize=8.5)
    expl = [[(F - m) * 0.82 + m + 0.25 * (m - c0) for F in c] for c, (V, m, _) in zip(cells, P)]
    draw([0.0, 0.5, 0.5, 0.44], expl, cc, f"{len(cells)} convex shards (pulled apart), small near the hit")
    mv, _ = flight(0.5)
    draw([0.5, 0.5, 0.5, 0.44], mv, cc, "rigid flight t = 0.5 with spin", lim=(2.2, 1.8, 1.3), zr=(-0.9, 1.7))
    rcol = [cm.viridis(0.85 if r > 0.1 else 0.3) for r in R]
    draw([0.0, 0.02, 0.5, 0.44], [[(F - props(c)[1]) * 0.86 + props(c)[1] for F in c] for c in rc if c], [col for col, c in zip(rcol, rc) if c],
         "power cells: 10 seeds with radius 0.45 (green) take more room")
    ax = fig.add_axes([0.57, 0.1, 0.38, 0.32], facecolor="#0f0f12")
    nfull = np.array([n for _, n in full]); ncut = np.array(cuts)
    ax.scatter(dist, nfull, s=10, color="#666", label="cut by every seed")
    ax.scatter(dist, ncut, s=10, color="#ff9e4a", label="security-radius test")
    ax.set_xlabel("shard distance from the hit", color="#aaa", fontsize=7); ax.set_ylabel("plane cuts per shard", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.legend(fontsize=7, facecolor="#1a1a20", labelcolor="#ccc", edgecolor="#444")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
