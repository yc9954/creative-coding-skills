"""Straight-skeleton roofs for building footprints (Aichholzer, Aurenhammer et al. 1995), own numpy code.

Shrink the footprint: every edge moves inward, parallel to itself, at speed w (w = 1 everywhere gives a
45-degree hipped roof; a smaller w is a steeper face, pitch = atan(1/w)). Each vertex runs along the bisector of
its two edges. When an edge shrinks to zero (an "edge event") its neighbours become adjacent; a reflex vertex
hitting an edge (a "split event") only happens in non-convex footprints and is NOT handled here. The paths the
vertices trace are the skeleton; the time a point is swept is the roof height there.

For a convex footprint the roof is simply the lower envelope of the edge planes, h(p) = min_i (n_i.p - c_i)/w_i,
which gives an independent check of the event algorithm. A gable end is an edge that does not move: leave its
plane out of the envelope. The envelope is WRONG for non-convex footprints (extended edge lines cut a slot to the
ground through the building) - that is what split events exist for.

    python3 straight_skeleton_roofs.py --out straight_skeleton_roofs.png     (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np


def edge_lines(P, w=None):
    """CCW polygon -> inward unit normals n, offsets c (n.p = c on the edge), speeds w."""
    d = np.roll(P, -1, 0) - P
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    c = (n * P).sum(1)
    return n, c, (np.ones(len(P)) if w is None else np.asarray(w, float))


def meet(n, c, w, ids):
    """Point and time where three moving lines n_k.p = c_k + w_k t pass through one point."""
    A = np.c_[n[ids], -w[ids]]
    s = np.linalg.solve(A, c[ids])
    return s[:2], s[2]


def skeleton(P, w=None):
    """Edge-event wavefront for a convex CCW polygon. Returns nodes [(point, height)], arcs [(p, q)]."""
    n, c, w = edge_lines(P, w)
    act = list(range(len(P)))                  # active edges in order
    vstart = {k: P[(k + 1) % len(P)].copy() for k in range(len(P))}   # vertex between edge k and the next active edge
    nodes, arcs, tnow = [], [], 0.0
    while len(act) > 3:
        best = None
        for i, k in enumerate(act):
            prv, nxt = act[i - 1], act[(i + 1) % len(act)]
            try:
                p, t = meet(n, c, w, [prv, k, nxt])
            except np.linalg.LinAlgError:
                continue
            if t >= tnow - 1e-12 and (best is None or t < best[1] - 1e-15):
                best = (p, t, i)
        p, t, i = best
        k, prv = act[i], act[i - 1]
        arcs += [(vstart[prv], p), (vstart[k], p)]
        nodes.append((p, t))
        vstart[prv] = p.copy()
        del vstart[k]
        act.pop(i)
        tnow = t
    p, t = meet(n, c, w, act)
    for k in act:
        arcs.append((vstart[k], p))
    nodes.append((p, t))
    return nodes, arcs


def envelope(P, X, w=None, skip=()):
    n, c, w = edge_lines(P, w)
    keep = [i for i in range(len(P)) if i not in skip]
    H = ((X @ n[keep].T) - c[keep]) / w[keep]
    return H.min(1), np.array(keep)[H.argmin(1)]


def clip(poly, a, b):
    """Keep a.x <= b."""
    out = []
    d = poly @ a - b
    for k in range(len(poly)):
        p, q, dp, dq = poly[k - 1], poly[k], d[k - 1], d[k]
        if dq <= 0:
            if dp > 0:
                out.append(p + (q - p) * dp / (dp - dq))
            out.append(q)
        elif dp <= 0:
            out.append(p + (q - p) * dp / (dp - dq))
    return np.array(out) if out else np.zeros((0, 2))


def faces(P, w=None, skip=()):
    """Roof face of each moving edge i: the part of P where plane i is the lowest. Returns {i: 2D polygon}."""
    n, c, w = edge_lines(P, w)
    keep = [i for i in range(len(P)) if i not in skip]
    out = {}
    for i in keep:
        F = P.copy()
        for j in keep:
            if j != i:      # (n_i.x - c_i)/w_i <= (n_j.x - c_j)/w_j
                F = clip(F, n[i] / w[i] - n[j] / w[j], c[i] / w[i] - c[j] / w[j])
        out[i] = F
    return out


def normal(Q):
    """Unit normal of a planar 3D polygon by Newell's method (robust to repeated corners)."""
    N = np.zeros(3)
    for k in range(len(Q)):
        p, q = Q[k], Q[(k + 1) % len(Q)]
        N += [(p[1] - q[1]) * (p[2] + q[2]), (p[2] - q[2]) * (p[0] + q[0]), (p[0] - q[0]) * (p[1] + q[1])]
    return N / np.linalg.norm(N)


def area(F):
    return 0.5 * np.sum(F[:, 0] * np.roll(F[:, 1], -1) - np.roll(F[:, 0], -1) * F[:, 1]) if len(F) > 2 else 0.0


def random_convex(rng, m):
    a = np.sort(rng.uniform(0, 2 * np.pi, m))
    r = rng.uniform(0.7, 1.3, m)
    P = np.c_[r * np.cos(a), r * np.sin(a)]
    # convex hull (gift wrap) so the polygon is convex and CCW
    hull = []
    start = int(np.argmin(P[:, 0])); cur = start
    while True:
        hull.append(cur)
        nxt = (cur + 1) % m
        for j in range(m):
            u, v = P[nxt] - P[cur], P[j] - P[cur]
            cr = u[0] * v[1] - u[1] * v[0]
            if cr < 0:
                nxt = j
        cur = nxt
        if cur == start:
            break
    return P[hull]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="straight_skeleton_roofs.png")
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{i:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(i)

    rng = np.random.default_rng(5)
    polys = []
    while len(polys) < 40:
        P = random_convex(rng, int(rng.integers(5, 14)))
        if len(P) >= 4:
            polys.append(P)

    # 1 counts: n - 2 nodes and 2n - 3 arcs (the paper's Lemma 1)
    ok1 = all(len(skeleton(P)[0]) == len(P) - 2 and len(skeleton(P)[1]) == 2 * len(P) - 3 for P in polys)
    ns = sorted({len(P) for P in polys})
    check(1, "counts", ok1, f"40 random convex footprints with n = {ns[0]}..{ns[-1]} edges: every one has n - 2 nodes and 2n - 3 arcs")

    # 2 event algorithm vs lower envelope: node heights, and arcs on the envelope's creases
    e2, e3 = 0.0, 0.0
    for P in polys:
        nodes, arcs = skeleton(P)
        X = np.array([p for p, _ in nodes])
        H, _ = envelope(P, X)
        e2 = max(e2, np.abs(H - np.array([t for _, t in nodes])).max())
        n_, c_, _ = edge_lines(P)
        for p, q in arcs:
            m = 0.5 * (p + q)
            d = np.sort(m @ n_.T - c_)
            e3 = max(e3, d[1] - d[0])               # a skeleton arc is where the two lowest planes tie
    check(2, "nodes on the envelope", e2 < 1e-9, f"max |node height - min_i dist to edge line i| over 40 footprints: {e2:.1e}")
    check(3, "arcs are creases", e3 < 1e-9, f"at every arc midpoint the two lowest edge planes tie to {e3:.1e}")

    # 4 faces from the envelope partition the footprint, one per edge, each containing its edge
    e4, okc = 0.0, True
    for P in polys:
        Fc = faces(P)
        e4 = max(e4, abs(sum(area(F) for F in Fc.values()) - area(P)))
        for i, F in Fc.items():
            mid = 0.5 * (P[i] + P[(i + 1) % len(P)])
            okc &= np.min(np.linalg.norm(F - P[i], axis=1)) < 1e-9 and np.min(np.linalg.norm(F - P[(i + 1) % len(P)], axis=1)) < 1e-9
    check(4, "faces", e4 < 1e-9 and okc, f"face areas sum to the footprint to {e4:.1e}; every face holds both ends of its own edge")

    # 5 face corners = polygon corners or skeleton nodes
    e5 = 0.0
    for P in polys:
        pts = np.vstack([P, np.array([p for p, _ in skeleton(P)[0]])])
        for F in faces(P).values():
            e5 = max(e5, max(np.linalg.norm(pts - v, axis=1).min() for v in F))
    check(5, "same skeleton both ways", e5 < 1e-8, f"every face corner from clipping lies on a polygon corner or an event node (max gap {e5:.1e})")

    # 6 convex = medial axis: a regular hexagon's roof peaks at the apothem, one point, at the centre
    hexa = np.c_[np.cos(np.arange(6) * np.pi / 3), np.sin(np.arange(6) * np.pi / 3)]
    nodes, _ = skeleton(hexa)
    top = max(nodes, key=lambda x: x[1])
    check(6, "regular hexagon", abs(top[1] - np.sqrt(3) / 2) < 1e-12 and np.linalg.norm(top[0]) < 1e-12,
          f"peak height {top[1]:.15f} vs apothem {np.sqrt(3)/2:.15f} at ({top[0][0]:.1e}, {top[0][1]:.1e}); simultaneous events give {len(nodes)} coincident nodes")

    # 7 weighted edges: each face has the pitch atan(1/w)
    P = np.array([[0, 0], [8, 0], [8, 5], [0, 5]], float)
    w = np.array([1.0, 0.5, 1.0, 2.0])
    Fc = faces(P, w)
    n_, c_, _ = edge_lines(P, w)
    pit = {}
    for i, F in Fc.items():
        z = (F @ n_[i] - c_[i]) / w[i]
        Q = np.c_[F, z]
        N = normal(Q)
        pit[i] = np.degrees(np.arccos(abs(N[2])))
    want = np.degrees(np.arctan(1 / w))
    nodes_w, _ = skeleton(P, w)
    Hn, _ = envelope(P, np.array([p for p, _ in nodes_w]), w)
    check(7, "pitches", max(abs(pit[i] - want[i]) for i in pit) < 1e-9 and np.abs(Hn - [t for _, t in nodes_w]).max() < 1e-9,
          "speeds 1, 0.5, 1, 2 give face pitches " + ", ".join(f"{pit[i]:.3f}" for i in sorted(pit)) + " deg (atan(1/w): "
          + ", ".join(f"{x:.3f}" for x in want) + "); weighted event nodes on the weighted envelope")

    # 8 hipped vs gable on an 8 x 5 rectangle
    nodes_h, arcs_h = skeleton(P)
    ridge_h = max(np.linalg.norm(p - q) for p, q in arcs_h if abs(p[1] - 2.5) < 1e-9 and abs(q[1] - 2.5) < 1e-9)
    Fg = faces(P, skip=(1, 3))
    zs = [(F @ edge_lines(P)[0][i] - edge_lines(P)[1][i]) for i, F in Fg.items()]
    ridge_g = max(np.ptp(F[np.abs(z - 2.5) < 1e-9][:, 0]) for F, z in zip(Fg.values(), zs))
    check(8, "hipped vs gable", abs(ridge_h - 3) < 1e-12 and abs(ridge_g - 8) < 1e-12 and len(Fg) == 2,
          f"8 x 5 footprint at 45 deg: hipped ridge {ridge_h:.6f} (= 8 - 5), gable ridge {ridge_g:.6f} (full length) with 2 faces, both 2.5 high")

    # 9 the non-convex trap: the envelope of edge LINES puts the roof on the ground inside an L
    L = np.array([[0, 0], [8, 0], [8, 3], [3, 3], [3, 8], [0, 8]], float)
    g = np.linspace(0.01, 7.99, 300)
    X = np.array(np.meshgrid(g, g)).reshape(2, -1).T
    inside = ~((X[:, 0] > 3) & (X[:, 1] > 3))
    Xi = X[inside]
    H, _ = envelope(L, Xi)
    def segdist(X, a_, b_):
        d_ = b_ - a_
        t_ = np.clip(((X - a_) @ d_) / (d_ @ d_), 0, 1)
        return np.linalg.norm(X - (a_ + t_[:, None] * d_), axis=1)
    dist = np.min([segdist(Xi, L[k], L[(k + 1) % len(L)]) for k in range(len(L))], 0)
    slot = (H < 0.05) & (dist > 0.5)
    check(9, "non-convex trap", slot.sum() > 0 and H.min() < 0,
          f"L-shaped footprint, {len(Xi)} interior points: {slot.sum()} sit at roof height < 0.05 although >= 0.5 from any wall, "
          f"lowest {H.min():.2f} (below ground) - extended edge lines slice the building; non-convex roofs need split events")

    # 10 render: a village of convex footprints from above, a few in 3D, the L trap
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(11.2, 8.0), dpi=100, facecolor="#0f0f12")
    light = np.array([-0.5, 0.6, 0.62]); light /= np.linalg.norm(light)
    roofc = [np.array([0.78, 0.36, 0.25]), np.array([0.35, 0.38, 0.45]), np.array([0.55, 0.42, 0.3]), np.array([0.42, 0.5, 0.35])]

    def roof_faces(P, w=None, skip=()):
        n_, c_, w_ = edge_lines(P, w)
        for i, F in faces(P, w, skip).items():
            if len(F) < 3:
                continue
            z = (F @ n_[i] - c_[i]) / w_[i]
            yield i, np.c_[F, z]

    ax = fig.add_axes([0.01, 0.38, 0.5, 0.6], facecolor="#1c2a1e")
    vr = np.random.default_rng(12)
    for gx in range(5):
        for gy in range(4):
            ctr = np.array([gx * 3.2, gy * 3.2]) + vr.uniform(-0.3, 0.3, 2)
            kind = vr.integers(3)
            if kind == 0:
                P = random_convex(vr, int(vr.integers(5, 9))) * 1.2
                skip, w = (), None
            else:
                wd, ln = vr.uniform(1.0, 1.4), vr.uniform(1.7, 2.6)
                th = vr.uniform(0, np.pi)
                R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
                P = np.array([[-ln, -wd], [ln, -wd], [ln, wd], [-ln, wd]]) / 1.4 @ R.T
                skip, w = ((1, 3) if kind == 2 else ()), None
            col = roofc[int(vr.integers(len(roofc)))]
            for i, Q in roof_faces(P, w, skip):
                N = normal(Q)
                sh = 0.35 + 0.65 * max(N @ light, 0)
                ax.add_patch(MP(Q[:, :2] + ctr, closed=True, fc=np.clip(col * sh * 1.2, 0, 1), ec="#2a1a14", lw=0.5))
    ax.set_xlim(-2.2, 15); ax.set_ylim(-2.2, 11.8); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("a village from above: hipped and gabled roofs from the skeleton", color="#ddd", fontsize=9)

    def draw3d(pos, P, title, w=None, skip=(), col=roofc[0]):
        ax = fig.add_axes(pos, projection="3d"); ax.set_facecolor("#0f0f12")
        polys3, cols = [], []
        wall_h = 1.2
        for k in range(len(P)):
            a_, b_ = P[k], P[(k + 1) % len(P)]
            polys3.append(np.array([[*a_, 0], [*b_, 0], [*b_, wall_h], [*a_, wall_h]])); cols.append((0.85, 0.8, 0.7))
        for k in skip:      # gable triangle up to the ridge
            a_, b_ = P[k], P[(k + 1) % len(P)]
            m = 0.5 * (a_ + b_)
            hm = envelope(P, m[None], None, skip)[0][0]          # the ridge runs out to the gable wall's midpoint
            polys3.append(np.array([[*a_, wall_h], [*b_, wall_h], [*m, wall_h + hm]]))
            cols.append((0.8, 0.75, 0.65))
        for i, Q in roof_faces(P, w, skip):
            N = normal(Q)
            polys3.append(Q + [0, 0, wall_h]); cols.append(tuple(np.clip(col * (0.4 + 0.6 * max(N @ light, 0)) * 1.3, 0, 1)))
        ax.add_collection3d(Poly3DCollection(polys3, facecolors=cols, edgecolors="#2a1a14", linewidths=0.5))
        r = np.abs(P).max() * 1.05
        ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_zlim(0, r)
        ax.set_box_aspect((1, 1, 0.5)); ax.set_axis_off(); ax.view_init(28, -60)
        ax.set_title(title, color="#ddd", fontsize=8)
    R8 = np.array([[-4, -2.5], [4, -2.5], [4, 2.5], [-4, 2.5]], float)
    draw3d([0.52, 0.62, 0.24, 0.36], R8, "8 x 5 hipped (ridge 3)")
    draw3d([0.76, 0.62, 0.24, 0.36], R8, "8 x 5 gable (ridge 8)", skip=(1, 3), col=roofc[1])
    draw3d([0.52, 0.27, 0.24, 0.36], hexa * 3, "hexagon: one peak at the apothem", col=roofc[2])
    draw3d([0.76, 0.27, 0.24, 0.36], R8, "steep long sides (w 0.5), shallow ends (w 2)", w=[0.5, 2, 0.5, 2], col=roofc[3])

    ax = fig.add_axes([0.06, 0.03, 0.36, 0.33], facecolor="#0f0f12")
    Hfull = np.full(len(X), np.nan); Hfull[inside] = H
    im_ = ax.imshow(Hfull.reshape(300, 300), origin="lower", extent=[0, 8, 0, 8], cmap="magma", vmin=-1, vmax=2)
    ax.plot(*np.vstack([L, L[:1]]).T, color="#ddd", lw=1)
    ax.set_title("L footprint: the edge-line envelope drops below ground\nin both wings (black) - non-convex needs split events",
                 color="#ff9a9a", fontsize=8)
    ax.set_axis_off()
    fig.colorbar(im_, ax=ax, fraction=0.04).ax.tick_params(colors="#aaa", labelsize=6)
    ax = fig.add_axes([0.52, 0.04, 0.45, 0.2], facecolor="#0f0f12")
    P = polys[3]
    nodes, arcs = skeleton(P)
    ax.add_patch(MP(P, closed=True, fc="#2a2a33", ec="#ddd", lw=1))
    for p, q in arcs:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#ff9e4a", lw=1.2)
    for p, t in nodes:
        ax.plot(*p, "o", color="#7fd3ff", ms=3)
    ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(f"skeleton of a {len(P)}-gon: {len(nodes)} nodes, {len(arcs)} arcs", color="#ddd", fontsize=8)
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
