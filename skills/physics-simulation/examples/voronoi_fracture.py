"""Voronoi fracture: pre-shatter a 2D slab into convex shards around an impact point, then let them fly.

Each shard is one Voronoi cell clipped to the shape: start from the shape polygon and keep, for every
other seed j, the half-plane closer to seed i than to seed j (Sutherland-Hodgman clipping against one
infinite line at a time). Seed placement is the whole art direction (as the Houdini Voronoi Fracture
docs put it: dense points give small pieces): here seeds are scattered with radius r = R u^p around the
impact, so shards are small near the hit and large far away, and the seed count grows with the impact
energy (pure geometric fracture otherwise ignores how hard the hit was).

Gotcha: clipping is only right for a CONVEX subject. A concave shape (an L) clipped by a cell that
crosses its notch comes back as ONE ring joined by a zero-width bridge although the real piece is two
parts. Split the shape into convex parts first and clip each part.

Own numpy code; mass properties from the polygon (shoelace) formulas; ballistic flight in closed form.

    python3 voronoi_fracture.py --out voronoi_fracture.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np


def clip(poly, n, c):
    """Keep the part of convex-or-not polygon `poly` with x.n <= c (one Sutherland-Hodgman stage)."""
    if len(poly) == 0:
        return poly
    d = poly @ n - c
    out = []
    m = len(poly)
    for k in range(m):
        p, q = poly[k - 1], poly[k]
        dp, dq = d[k - 1], d[k]
        if dq <= 0:
            if dp > 0:
                out.append(p + (q - p) * (dp / (dp - dq)))
            out.append(q)
        elif dp <= 0:
            out.append(p + (q - p) * (dp / (dp - dq)))
    return np.array(out) if out else np.zeros((0, 2))


def cell(shape, seeds, i):
    poly = shape.copy()
    s = seeds[i]
    for j in range(len(seeds)):
        if j == i or len(poly) == 0:
            continue
        n = seeds[j] - s
        poly = clip(poly, n, n @ (s + seeds[j]) / 2)
    return poly


def area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def mass_props(P):
    """Area, centroid and polar second moment about the centroid (unit density)."""
    x, y = P[:, 0], P[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    A = 0.5 * cr.sum()
    cx = ((x + x1) * cr).sum() / (6 * A)
    cy = ((y + y1) * cr).sum() / (6 * A)
    Jo = ((x * x + x * x1 + x1 * x1 + y * y + y * y1 + y1 * y1) * cr).sum() / 12   # about the origin
    return A, np.array([cx, cy]), Jo - A * (cx * cx + cy * cy)


def inside_convex(P, pts, eps=1e-12):
    e = np.roll(P, -1, 0) - P
    w = pts[:, None, :] - P[None, :, :]
    return (e[None, :, 0] * w[:, :, 1] - e[None, :, 1] * w[:, :, 0] >= -eps).all(1)


def in_shape(pts, shape):
    return inside_convex(shape, pts)


def seeds_around(rng, shape, impact, N, R=1.7, p=2.2):
    out = []
    while len(out) < N:
        r = R * rng.random() ** p
        a = rng.uniform(0, 2 * np.pi)
        q = impact + r * np.array([np.cos(a), np.sin(a)])
        if in_shape(q[None], shape)[0]:
            out.append(q)
    return np.array(out)


def shatter(shape, impact, energy, seed):
    rng = np.random.default_rng(seed)
    N = int(round(12 + 40 * energy))
    S = seeds_around(rng, shape, impact, N)
    return S, [cell(shape, S, i) for i in range(N)]


def fly(pieces, impact, t, seed, v0=2.4, ell=0.6, g=-3.0):
    """Closed-form ballistic flight: v = v0 exp(-d/ell) away from the impact, spin ~ 1/size."""
    rng = np.random.default_rng(seed + 1)
    out, T = [], []
    for P in pieces:
        A, c, I = mass_props(P)
        d = c - impact
        dist = np.linalg.norm(d) + 1e-9
        v = v0 * np.exp(-dist / ell) * d / dist + rng.normal(0, 0.05, 2)
        w = rng.normal(0, 1) * 1.2 / np.sqrt(A)
        th = w * t
        Rm = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
        c_t = c + v * t + np.array([0, 0.5 * g * t * t])
        out.append((P - c) @ Rm.T + c_t)
        T.append((c, Rm, c_t, np.linalg.norm(v)))
    return out, T


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="voronoi_fracture.png")
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    slab = np.array([[-1.2, -0.6], [1.2, -0.6], [1.2, 0.6], [-1.2, 0.6]])
    A0, c0, I0 = mass_props(slab)
    impact = np.array([-0.45, 0.12])
    S, pcs = shatter(slab, impact, 1.0, a.seed)
    props = [mass_props(P) for P in pcs]
    As = np.array([q[0] for q in props])
    Cs = np.array([q[1] for q in props])

    # 1 area conservation
    err = abs(As.sum() - A0) / A0
    check(1, "area", err < 1e-12 and len(pcs) == len(S) and (As > 0).all(),
          f"{len(pcs)} shards, sum of areas {As.sum():.15f} vs slab {A0:.15f} (rel err {err:.1e})")

    # 2 every shard convex and counter-clockwise
    def turns(P):
        e = np.roll(P, -1, 0) - P
        f = np.roll(e, -1, 0)
        return e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
    worst = min(turns(P).min() for P in pcs)
    nv = [len(P) for P in pcs]
    check(2, "convex", worst > -1e-12, f"smallest turn cross product {worst:.2e} (>= 0 means convex CCW), {min(nv)}-{max(nv)} vertices per shard")

    # 3 + 4 partition = nearest-seed regions, no gaps or overlaps
    rng = np.random.default_rng(99)
    pts = rng.uniform([-1.2, -0.6], [1.2, 0.6], (20000, 2))
    member = np.array([inside_convex(P, pts, 1e-10) for P in pcs])        # shards x points
    nearest = np.argmin(((pts[:, None, :] - S[None]) ** 2).sum(-1), 1)
    count = member.sum(0)
    hits = member[nearest, np.arange(len(pts))]
    check(3, "nearest seed", hits.all(), f"{hits.sum()}/{len(pts)} random points lie in the shard of their nearest seed")
    check(4, "no gaps or overlaps", (count == 1).all(), f"points covered by 0 / 1 / 2+ shards: {(count == 0).sum()} / {(count == 1).sum()} / {(count > 1).sum()}")

    # 5 impact bias
    dist = np.linalg.norm(Cs - impact, axis=1)
    near, far = np.median(As[dist < 0.3]), np.median(As[dist > 0.9])
    check(5, "small near the hit", far / near > 4, f"median shard area {near:.4f} within 0.3 of the impact, {far:.4f} beyond 0.9 (ratio {far / near:.1f})")

    # 6 harder hit -> more, smaller shards
    rows = []
    for E in (0.25, 1.0, 2.5):
        _, pe = shatter(slab, impact, E, a.seed)
        ae = np.array([area(P) for P in pe])
        rows.append((E, len(pe), np.median(ae)))
    ok6 = rows[0][1] < rows[1][1] < rows[2][1] and rows[0][2] > rows[1][2] > rows[2][2]
    check(6, "energy", ok6, ", ".join(f"E {E}: {n} shards, median area {m:.4f}" for E, n, m in rows))

    # 7 mass properties: parallel-axis sum over shards equals the slab's polar moment
    Isum = sum(I + A * ((c - c0) ** 2).sum() for A, c, I in props)
    Irect = A0 * (2.4 ** 2 + 1.2 ** 2) / 12
    msum = (As[:, None] * Cs).sum(0) / As.sum()
    check(7, "inertia", abs(Isum - Irect) / Irect < 1e-12 and abs(I0 - Irect) / Irect < 1e-14 and np.abs(msum - c0).max() < 1e-12,
          f"sum(I_i + m_i d_i^2) {Isum:.14f}, slab bh(b^2+h^2)/12 {Irect:.14f}; mass-weighted centroid {msum.round(15)}")

    # 8 rigid flight: shapes keep their areas and edge lengths, inverse transform reassembles
    t = 0.45
    moved, T = fly(pcs, impact, t, a.seed)
    da = max(abs(area(Q) - area(P)) for P, Q in zip(pcs, moved))
    de = max(np.abs(np.linalg.norm(np.roll(Q, -1, 0) - Q, axis=1) - np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)).max() for P, Q in zip(pcs, moved))
    back = max(np.abs((Q - ct) @ Rm + c - P).max() for P, Q, (c, Rm, ct, _) in zip(pcs, moved, T))
    spd = np.array([s for *_, s in T])
    rank = np.corrcoef(np.argsort(np.argsort(dist)), np.argsort(np.argsort(-spd)))[0, 1]
    check(8, "rigid flight", da < 1e-12 and de < 1e-12 and back < 1e-12 and rank > 0.8,
          f"area drift {da:.1e}, edge drift {de:.1e}, reassembly error {back:.1e}; closer shards fly faster (rank corr {rank:.2f})")

    # 9 the concave gotcha: an L clipped directly vs split into two convex parts
    Lpoly = np.array([[-1, -1], [1, -1], [1, 0], [0, 0], [0, 1], [-1, 1]], float)
    R1 = np.array([[-1, -1], [0, -1], [0, 1], [-1, 1]], float)
    R2 = np.array([[0, -1], [1, -1], [1, 0], [0, 0]], float)
    trials, bridged, areas_ok, demo, best = 60, 0, True, None, 0.0
    for s_ in range(trials):
        r_ = np.random.default_rng(1000 + s_)
        Sx = []
        while len(Sx) < 6:
            q = r_.uniform(-1, 1, 2)
            if not (q[0] > 0 and q[1] > 0):
                Sx.append(q)
        Sx = np.array(Sx)
        for i in range(6):
            D = cell(Lpoly, Sx, i)
            pa, pb = cell(R1, Sx, i), cell(R2, Sx, i)
            Aa = area(pa) if len(pa) > 2 else 0.0
            Ab = area(pb) if len(pb) > 2 else 0.0
            AD = area(D) if len(D) > 2 else 0.0
            areas_ok &= abs(AD - Aa - Ab) < 1e-12
            if Aa > 1e-3 and Ab > 1e-3:
                ya = pa[np.abs(pa[:, 0]) < 1e-12, 1]
                yb = pb[np.abs(pb[:, 0]) < 1e-12, 1]
                ov = (min(ya.max(), yb.max()) - max(ya.min(), yb.min())) if len(ya) and len(yb) else -1
                if ov <= 1e-9:
                    bridged += 1
                    if min(Aa, Ab) > best:
                        best, demo = min(Aa, Ab), (Sx, i, D, pa, pb)
    check(9, "concave L", bridged > 0 and areas_ok,
          f"in {trials} random 6-seed shatterings, {bridged} cells cross the notch (both parts > 1e-3, largest smaller part {best:.3f}): direct clipping returns ONE ring with a zero-width bridge, "
          f"convex split gives two disconnected parts; areas agree to 1e-12 either way")

    # 10 render
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP
    from matplotlib import cm
    fig = plt.figure(figsize=(11.2, 7.6), dpi=100, facecolor="#0f0f12")
    lg = np.log(As)
    col = cm.magma(0.15 + 0.8 * (lg - lg.min()) / (lg.max() - lg.min()))

    ax = fig.add_axes([0.01, 0.50, 0.48, 0.46], facecolor="#0f0f12")
    for P, c_ in zip(pcs, col):
        ax.add_patch(MP(P, closed=True, fc=c_, ec="#0f0f12", lw=0.8))
    ax.plot(*impact, "*", color="#7fd3ff", ms=12)
    ax.set_xlim(-1.3, 1.3); ax.set_ylim(-0.7, 0.7); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(f"{len(pcs)} Voronoi shards, seeds r = R u^2.2 around the hit (colour = log area)", color="#ddd", fontsize=9)

    ax = fig.add_axes([0.51, 0.50, 0.48, 0.46], facecolor="#0f0f12")
    for k, (tt, al) in enumerate(((0.0, 0.12), (0.22, 0.3), (0.45, 1.0))):
        mv, _ = fly(pcs, impact, tt, a.seed)
        for Q, c_ in zip(mv, col):
            ax.add_patch(MP(Q, closed=True, fc=c_, ec="#0f0f12", lw=0.5, alpha=al))
    ax.set_xlim(-2.0, 1.9); ax.set_ylim(-1.3, 1.0); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("rigid flight t = 0, 0.22, 0.45 (speed ~ exp(-d/0.6), spin ~ 1/sqrt(area))", color="#ddd", fontsize=9)

    ax = fig.add_axes([0.03, 0.04, 0.28, 0.40], facecolor="#0f0f12")
    Sx, i, D, pa, pb = demo
    for j in range(6):
        Q = cell(Lpoly, Sx, j)
        if j != i and len(Q) > 2:
            ax.add_patch(MP(Q, closed=True, fc="#3a3a46", ec="#0f0f12", lw=1))
    ax.add_patch(MP(D, closed=True, fc="none", ec="#ff5a5a", lw=2.0))
    ax.plot(*Sx.T, "o", color="#ddd", ms=3)
    ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("L clipped directly: one ring, bridge along the notch", color="#ff9a9a", fontsize=8)
    ax = fig.add_axes([0.35, 0.04, 0.28, 0.40], facecolor="#0f0f12")
    for j in range(6):
        for Rr in (R1, R2):
            Q = cell(Rr, Sx, j)
            if len(Q) > 2:
                ax.add_patch(MP(Q, closed=True, fc=("#ff9e4a" if j == i else "#3a3a46"), ec="#0f0f12", lw=1))
    ax.plot(*Sx.T, "o", color="#ddd", ms=3)
    ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("split into convex parts first: two pieces", color="#ffc58a", fontsize=8)

    ax = fig.add_axes([0.70, 0.09, 0.27, 0.32], facecolor="#0f0f12")
    Es = [0.1, 0.25, 0.5, 1.0, 1.5, 2.5]
    meds = []
    for E in Es:
        _, pe = shatter(slab, impact, E, a.seed)
        meds.append(np.median([area(P) for P in pe]))
    ax.semilogy(Es, meds, "o-", color="#ff9e4a", ms=4)
    ax.set_xlabel("impact energy E (seed count 12 + 40E)", color="#aaa", fontsize=7)
    ax.set_ylabel("median shard area", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.set_title("harder hit, finer debris", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
