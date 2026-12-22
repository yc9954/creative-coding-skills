"""sqrt(3) subdivision of triangle meshes (Kobbelt, SIGGRAPH 2000), own numpy code.

One step:
  1. put a new vertex at the centre of every triangle        q = (a + b + c) / 3
  2. relax every old vertex of valence n                     S(p) = (1 - alpha_n) p + alpha_n * mean(neighbours)
                                                             alpha_n = (4 - 2 cos(2 pi / n)) / 9      (1/3 at n = 6)
  3. join each centre to its corners (1-to-3 split) and FLIP every old edge, so it now joins the two centres.
Triangles grow x3 per step (Loop: x4), two steps make a 1-to-9 "triadic" split of each original triangle, new
vertices always have valence 6, and the lattice turns 30 degrees per step. C2 where every valence is 6, C1 at
the others (the paper). Boundary edges are not flipped; the paper then trisects the boundary polygon every
second step (cubic spline mask) - not done here: we keep the boundary fixed and show what that costs.

    python3 sqrt3_subdivision.py --out sqrt3_subdivision.png     (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np
from loop_subdivision import tetrahedron, octahedron, icosahedron, torus, counts, dihedral_max, subdivide as loop_step


def alpha(n):
    return (4 - 2 * np.cos(2 * np.pi / n)) / 9


def step(V, F):
    """One sqrt(3) step. Boundary edges (no twin) are kept and their vertices are not moved."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    nV, nF = len(V), len(F)
    C = V[F].mean(1)
    he = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    fid = np.tile(np.arange(nF), 3)
    look = {(int(a), int(b)): int(f) for (a, b), f in zip(he, fid)}
    bnd = np.zeros(nV, bool)
    newF = []
    for (a, b), f1 in zip(he.tolist(), fid.tolist()):
        f2 = look.get((b, a))
        if f2 is None:                                     # boundary edge: keep it, fan to the centre
            bnd[a] = bnd[b] = True
            newF.append((a, b, nV + f1))
        elif a < b:                                        # interior edge: flip to centre-centre
            newF += [(a, nV + f2, nV + f1), (b, nV + f1, nV + f2)]
    und = np.unique(np.sort(he, 1), axis=0)
    nsum = np.zeros_like(V); val = np.zeros(nV)
    np.add.at(nsum, und[:, 0], V[und[:, 1]]); np.add.at(nsum, und[:, 1], V[und[:, 0]])
    np.add.at(val, und[:, 0], 1); np.add.at(val, und[:, 1], 1)
    al = alpha(np.maximum(val, 3))[:, None]
    Vs = (1 - al) * V + al * nsum / np.maximum(val, 1)[:, None]
    Vs[bnd] = V[bnd]
    return np.vstack([Vs, C]), np.array(newF), nV


def valences(F, n):
    und = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    return np.bincount(und.ravel(), minlength=n)


def hex_patch(R=7):
    """Flat regular triangle lattice inside a hexagon of R cells (unit edges), consistent CCW faces."""
    e1, e2 = np.array([1.0, 0.0]), np.array([0.5, np.sqrt(3) / 2])
    pts, idx = [], {}
    for i in range(-R, R + 1):
        for j in range(-R, R + 1):
            if abs(i) <= R and abs(j) <= R and abs(i + j) <= R:
                idx[(i, j)] = len(pts); pts.append(i * e1 + j * e2)
    F = []
    for (i, j) in idx:
        if (i + 1, j) in idx and (i, j + 1) in idx:
            F.append((idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]))
        if (i + 1, j) in idx and (i + 1, j - 1) in idx:
            F.append((idx[(i, j)], idx[(i + 1, j - 1)], idx[(i + 1, j)]))
    P = np.array(pts)
    return np.c_[P, np.zeros(len(P))], np.array(F)


def min_angles(V, F):
    T = V[F]
    out = []
    for k in range(3):
        u = T[:, (k + 1) % 3] - T[:, k]; w = T[:, (k + 2) % 3] - T[:, k]
        out.append(np.degrees(np.arccos(np.clip((u * w).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(w, axis=1), -1, 1))))
    return np.min(out, 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="sqrt3_subdivision.png")
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{i:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(i)

    meshes = {"tetrahedron": tetrahedron(), "octahedron": octahedron(), "icosahedron": icosahedron(), "torus 12x8": torus()}

    # 1 counts: F x3, V + F, Euler characteristic kept, two steps = x9
    ok1, rows = True, []
    for nm, (V, F) in meshes.items():
        v, e, f = counts(V, F); chi = v - e + f
        V1, F1, _ = step(V, F); V2, F2, _ = step(V1, F1)
        v1, e1, f1 = counts(V1, F1); v2, e2, f2 = counts(V2, F2)
        ok1 &= f1 == 3 * f and f2 == 9 * f and v1 == v + f and e1 == e + 3 * f and v1 - e1 + f1 == chi and v2 - e2 + f2 == chi
        rows.append(f"{nm} F {f}->{f1}->{f2} chi {chi}")
    check(1, "counts", ok1, "; ".join(rows))

    # 2 valences: old ones kept, every new vertex valence 6
    ok2, msg = True, []
    for nm, (V, F) in meshes.items():
        V1, F1, n0 = step(V, F)
        va0, va1 = valences(F, len(V)), valences(F1, len(V1))
        ok2 &= (va1[:n0] == va0).all() and (va1[n0:] == 6).all()
        msg.append(f"{nm} old {sorted(set(va0.tolist()))} new {sorted(set(va1[n0:].tolist()))}")
    check(2, "valences", ok2, "; ".join(msg))

    # 3 alpha_n: convex weights, 1/3 at n = 6; flat regular lattice: old vertices still, new edges 1/sqrt(3) at 30 deg
    ns = np.arange(3, 21)
    Vh, Fh = hex_patch(7)
    V1, F1, n0 = step(Vh, Fh)
    vh = valences(Fh, len(Vh))
    inner = np.linalg.norm(Vh[:, :2], axis=1) < 4.5
    moved = np.abs(V1[:n0][inner] - Vh[inner]).max()
    keep = np.linalg.norm(V1[F1].mean(1)[:, :2], axis=1) < 4.5
    E1 = np.concatenate([F1[keep][:, [0, 1]], F1[keep][:, [1, 2]], F1[keep][:, [2, 0]]])
    d = V1[E1[:, 1], :2] - V1[E1[:, 0], :2]
    L = np.linalg.norm(d, axis=1)
    ang = np.mod(np.degrees(np.arctan2(d[:, 1], d[:, 0])), 60)
    ok3 = ((alpha(ns) > 0) & (alpha(ns) < 1)).all() and abs(alpha(6) - 1 / 3) < 1e-15 and moved < 1e-14 \
        and np.abs(L - 1 / np.sqrt(3)).max() < 1e-12 and np.abs(ang - 30).max() < 1e-9
    check(3, "regular step", ok3, f"alpha_n {alpha(3):.4f}..{alpha(20):.4f} in (0,1), alpha_6 = {alpha(6):.15f}; flat lattice: inner old vertices "
          f"moved {moved:.1e}, {len(L)} inner new edges length {L.min():.12f}..{L.max():.12f} (1/sqrt3 {1/np.sqrt(3):.12f}), "
          f"at {ang.min():.6f}..{ang.max():.6f} deg mod 60")

    # 4 two steps = triadic split: inner vertices on the lattice of spacing 1/3, aligned with the original
    V2, F2, _ = step(V1, F1)
    P = V2[np.linalg.norm(V2[:, :2], axis=1) < 3.5, :2]
    B = np.array([[1.0, 0.5], [0.0, np.sqrt(3) / 2]])
    cof = np.linalg.solve(B, P.T).T * 3
    off = np.abs(cof - np.round(cof)).max()
    sites = {(int(x), int(y)) for x, y in np.round(cof)}
    full = sum(1 for i in range(-20, 21) for j in range(-20, 21) if np.linalg.norm(B @ np.array([i, j]) / 3) < 3.4)
    covered = sum(1 for i in range(-20, 21) for j in range(-20, 21) if np.linalg.norm(B @ np.array([i, j]) / 3) < 3.4 and (i, j) in sites)
    check(4, "1-to-9 after two steps", off < 1e-9 and covered == full,
          f"{len(P)} inner vertices off the 1/3 lattice by at most {off:.1e}; they fill {covered}/{full} of its sites (rotation 2 x 30 = 60 deg, a lattice symmetry)")

    # 5 convex hull: each relaxation is a convex combination, so nothing leaves the octahedron
    V, F = octahedron()
    Nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    off_h = (Nf * V[F[:, 0]]).sum(1)
    Vk, Fk = V, F
    worst = -np.inf
    for _ in range(5):
        Vk, Fk, _ = step(Vk, Fk)
        worst = max(worst, ((Vk @ Nf.T) - off_h).max())
    check(5, "inside the cage", worst <= 1e-12, f"octahedron after 5 steps ({len(Fk)} faces): max signed distance past a cage face {worst:.1e}")

    # 6 vertex displacement per step falls about 3x on an all-valence-6 torus
    def disp(V, F, k=6):
        out = []
        for _ in range(k):
            V1, F1, n0 = step(V, F)
            out.append(np.abs(V1[:n0] - V).max()); V, F = V1, F1
        return np.array(out)
    dt = disp(*torus(12, 8))
    rt = dt[1:] / dt[:-1]
    di = disp(*icosahedron())
    ri = di[1:] / di[:-1]
    check(6, "convergence 1/3 per step", abs(rt[-1] - 1 / 3) < 0.03,
          f"torus: max old-vertex move per step {', '.join(f'{x:.2e}' for x in dt)} (ratios {', '.join(f'{x:.3f}' for x in rt)}); "
          f"icosahedron ratios {', '.join(f'{x:.3f}' for x in ri)}")

    # 7 smoothing: max dihedral angle falls 1/3 per TWO steps (single steps alternate, the lattice turns 30 deg)
    Vk, Fk = torus(12, 8)
    dh = [dihedral_max(Vk, Fk)]
    for _ in range(5):
        Vk, Fk, _ = step(Vk, Fk); dh.append(dihedral_max(Vk, Fk))
    rd = np.array(dh[1:]) / np.array(dh[:-1])
    r2 = np.array(dh[2:]) / np.array(dh[:-2])
    check(7, "dihedral angle", abs(r2[-1] - 1 / 3) < 0.02 and abs(r2[-2] - 1 / 3) < 0.02,
          f"torus 12x8 max dihedral {' -> '.join(f'{x:.2f}' for x in dh)} deg; one-step ratios {', '.join(f'{x:.3f}' for x in rd)} "
          f"alternate, two-step ratios {', '.join(f'{x:.3f}' for x in r2)} (1/3)")

    # 8 approximating: it shrinks; compare with Loop at a similar face count
    V, F = icosahedron()
    Vs, Fs = V, F
    for _ in range(4):
        Vs, Fs, _ = step(Vs, Fs)
    Vl, Fl = V, F
    for _ in range(3):
        Vl, Fl = loop_step(Vl, Fl)
    rs, rl = np.linalg.norm(Vs, axis=1), np.linalg.norm(Vl, axis=1)
    check(8, "shrinks like Loop", 0.6 < rs.mean() < 0.8 and abs(rs.mean() - rl.mean()) < 0.05 and rs.max() < 1,
          f"icosahedron on the unit sphere: sqrt3 x4 ({len(Fs)} faces) radius {rs.min():.4f}..{rs.max():.4f}, "
          f"Loop x3 ({len(Fl)} faces) {rl.min():.4f}..{rl.max():.4f}")

    # 9 the boundary gotcha: a fixed, never-split boundary makes ever thinner slivers along the edge
    Vb, Fb = hex_patch(4)
    rows9 = []
    for k in range(5):
        Vb, Fb, _ = step(Vb, Fb)
        ma = min_angles(Vb, Fb)
        bn = np.zeros(len(Vb), bool)
        he = np.concatenate([Fb[:, [0, 1]], Fb[:, [1, 2]], Fb[:, [2, 0]]])
        s = {tuple(e) for e in he.tolist()}
        for x, y in he.tolist():
            if (y, x) not in s:
                bn[x] = bn[y] = True
        touch = bn[Fb].any(1)
        far = np.linalg.norm(Vb[Fb].mean(1)[:, :2], axis=1) < 2.0          # centre half of the patch (radius 4)
        rows9.append((ma[touch].min(), ma[far].min()))
    check(9, "fixed boundary", rows9[-1][0] < 3 and rows9[-1][1] > 15 and rows9[-1][0] < rows9[1][0],
          "min angle at the boundary / in the centre half after steps 1..5: " + ", ".join(f"{b:.1f}/{i:.1f}" for b, i in rows9)
          + " deg (the paper's every-other-step boundary trisection is what prevents this)")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(11.2, 8.0), dpi=100, facecolor="#0f0f12")
    light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)

    def draw(pos, V0, F0, steps, title, col, edges=False):
        ax = fig.add_axes(pos, projection="3d"); ax.set_facecolor("#0f0f12")
        V, F = V0, F0
        for _ in range(steps):
            V, F, _ = step(V, F)
        T = V[F]
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True)
        sh = np.clip(N @ light, 0, 1)[:, None] * 0.75 + 0.2
        ax.add_collection3d(Poly3DCollection(T, facecolors=np.clip(np.array(col) * sh, 0, 1),
                                             edgecolors=("#0f0f12" if edges else "none"), linewidths=0.3))
        lim = np.abs(V0).max() * 0.85
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
        ax.set_box_aspect((1, 1, 1)); ax.set_axis_off(); ax.view_init(22, 35)
        ax.set_title(title, color="#ddd", fontsize=8)

    V, F = icosahedron()
    for k, s_ in enumerate((0, 1, 2, 5)):
        draw([0.0 + 0.25 * k, 0.53, 0.25, 0.43], V, F, s_, f"icosahedron, {s_} step{'s' if s_ != 1 else ''} ({len(F) * 3 ** s_} faces)",
             (0.45, 0.85, 0.55), edges=s_ < 4)
    # spiky cage: tetrahedron with pulled-out face apices
    Vt, Ft = octahedron()
    Ct = Vt[Ft].mean(1); Ct = Ct / np.linalg.norm(Ct, axis=1, keepdims=True) * 1.7
    V2_ = np.vstack([Vt, Ct]); F2_ = []
    for i, (p, q, r) in enumerate(Ft):
        c = len(Vt) + i; F2_ += [(p, q, c), (q, r, c), (r, p, c)]
    draw([0.0, 0.04, 0.3, 0.46], V2_, np.array(F2_), 5, "stellated octahedron cage (spikes at 1.7), 5 steps", (1.0, 0.62, 0.3))

    ax = fig.add_axes([0.33, 0.07, 0.3, 0.4], facecolor="#0f0f12")
    Vh, Fh = hex_patch(3)
    for Vx, Fx, c_, lw in ((Vh, Fh, "#556070", 1.4), (*step(Vh, Fh)[:2], "#ff9e4a", 0.9), (*step(*step(Vh, Fh)[:2])[:2], "#7fd3ff", 0.4)):
        for f in Fx:
            q = Vx[list(f) + [f[0]], :2]; ax.plot(q[:, 0], q[:, 1], color=c_, lw=lw)
    ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("flat lattice: 0, 1, 2 steps (turns 30 deg, edges / sqrt3)\nslivers at the fixed boundary", color="#ddd", fontsize=8)

    ax = fig.add_axes([0.71, 0.1, 0.26, 0.33], facecolor="#0f0f12")
    ax.semilogy(range(1, len(dt) + 1), dt, "o-", color="#ff9e4a", ms=4, label="torus (valence 6)")
    ax.semilogy(range(1, len(di) + 1), di, "s-", color="#7fd3ff", ms=4, label="icosahedron (valence 5)")
    ax.semilogy(range(1, len(dt) + 1), dt[-1] * 3.0 ** (len(dt) - np.arange(1, len(dt) + 1)), "--", color="#888", lw=0.8, label="1/3 per step")
    ax.set_xlabel("step", color="#aaa", fontsize=7); ax.set_ylabel("max old-vertex move", color="#aaa", fontsize=7)
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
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
