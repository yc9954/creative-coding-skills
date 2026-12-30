"""Deltoid (Steiner's hypocycloid): the three-cusped curve traced inside a
circle three times the rolling circle's radius, its sliding tangent
segment, the Kakeya needle turned inside it, and Steiner's envelope of
Simson lines.

Rolling circle radius a inside a fixed circle of radius 3a, simulated by
rolling without slipping (the contact arc on both circles is equal).

Checks:
 1. rolling gives three cusps (speed zero three times), area 2 pi a^2
    (twice the rolling circle) and perimeter 16 a, as the page states; the
    nearest point to the centre is a away (the page's incircle line reads
    R/2 = 3a/2, which the measurement does not reproduce)
 2. each tangent line meets the deltoid again at two points 4a apart
    (general knowledge); while the tangency point goes round twice, each
    end goes round once (the page); the segment's midpoint stays on the
    circle of radius a
 3. Kakeya: sliding that segment turns a needle of length 4a through
    180 deg inside an area of 2 pi a^2 = pi L^2 / 8, half the disk with the
    needle as diameter
 4. Simson lines: feet of the perpendiculars from a point on the
    circumcircle to the triangle's sides are collinear, and the lines'
    envelope is a three-cusped deltoid around the nine-point centre,
    reaching from R/2 to 3R/2 (general knowledge)
 5. render is not blank and runs in reasonable time
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 5
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


def rolling_deltoid(a, n):
    """trace a point on a circle of radius a rolling inside one of radius 3a.
    The centre turns by phi; no slip: the rolling circle spins by -(3a - a) phi / a
    relative to its centre's direction."""
    R = 3 * a
    phi = np.linspace(0, 2 * math.pi, n, endpoint=False)
    cx, cy = (R - a) * np.cos(phi), (R - a) * np.sin(phi)
    # arc rolled on the fixed circle = R phi = arc on the rolling circle = a * (turn of the rolling circle relative to the contact)
    spin = phi - R * phi / a                                  # absolute angle of the traced point about the rolling centre
    return np.column_stack([cx + a * np.cos(spin), cy + a * np.sin(spin)]), phi


def line_hits(P, p0, d):
    """crossings of the closed polyline P with the line p0 + s d; returns s values"""
    nrm = np.array([-d[1], d[0]])
    f = (P - p0) @ nrm
    g = np.roll(f, -1)
    idx = np.where(np.sign(f) != np.sign(g))[0]
    s = []
    for i in idx:
        t = f[i] / (f[i] - g[i])
        q = P[i] + t * (np.roll(P, -1, axis=0)[i] - P[i])
        s.append(float((q - p0) @ d))
    return np.array(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="deltoid.png")
    args = ap.parse_args()
    t0 = time.time()

    # 1. rolling, cusps, area, perimeter, inner radius
    a = 1.0
    N = 600000
    D, phi = rolling_deltoid(a, N)
    v = np.hypot(*np.diff(np.vstack([D, D[:1]]), axis=0).T)
    cusps = int(np.sum((v < np.roll(v, 1)) & (v < np.roll(v, -1)) & (v < 0.05 * v.mean())))
    area = 0.5 * abs(np.dot(D[:, 0], np.roll(D[:, 1], -1)) - np.dot(D[:, 1], np.roll(D[:, 0], -1)))
    perim = float(v.sum())
    rmin, rmax = np.hypot(*D.T).min(), np.hypot(*D.T).max()
    ok1 = cusps == 3 and abs(area - 2 * math.pi * a * a) < 1e-6 and abs(perim - 16 * a) < 1e-6 and abs(rmin - a) < 1e-9 and abs(rmax - 3 * a) < 1e-9
    check(1, "rolling, cusps, area, length", ok1,
          f"{cusps} cusps; area {area:.8f} vs 2 pi a^2 {2 * math.pi:.8f}; length {perim:.8f} vs 16a; nearest point {rmin:.9f} a "
          f"(page's R/2 would be 1.5 a), cusps at {rmax:.9f} a")

    # 2. tangent segments
    Dn, _ = rolling_deltoid(a, 200000)
    lens, mids, ends_angle, tan_angle = [], [], [], []
    for k in range(0, 200000, 400):
        if min(abs(((k / 200000) * 3) % 1), 1 - ((k / 200000) * 3) % 1) < 0.01:
            continue                                            # skip the cusps
        p = Dn[k]
        d = Dn[(k + 1) % 200000] - Dn[k - 1]
        d = d / np.linalg.norm(d)
        s = line_hits(Dn, p, d)
        s = s[np.abs(s) > 1e-3]                                 # drop the tangency point itself
        if len(s) != 2:
            continue
        q1, q2 = p + s.min() * d, p + s.max() * d
        lens.append(np.linalg.norm(q2 - q1))
        mids.append(np.hypot(*(0.5 * (q1 + q2))))
        ends_angle.append(math.atan2(q1[1], q1[0]))
        tan_angle.append(math.atan2(p[1], p[0]))
    lens, mids = np.array(lens), np.array(mids)
    # winding: unwrap the angle of one end and of the tangency point over the samples
    e_turns = (np.unwrap(ends_angle)[-1] - np.unwrap(ends_angle)[0]) / (2 * math.pi)
    t_turns = (np.unwrap(tan_angle)[-1] - np.unwrap(tan_angle)[0]) / (2 * math.pi)
    ok2 = np.ptp(lens) < 2e-3 and abs(lens.mean() - 4 * a) < 1e-3 and np.ptp(mids) < 2e-3 and abs(mids.mean() - a) < 1e-3 \
        and abs(abs(t_turns / e_turns) - 2) < 0.1
    check(2, "sliding tangent segment", ok2,
          f"{len(lens)} tangents: inside length {lens.min():.5f}..{lens.max():.5f} (4a); midpoints at {mids.min():.5f}..{mids.max():.5f} (a); "
          f"tangency point turns {abs(t_turns):.3f} times while an end turns {abs(e_turns):.3f} times over the same sweep")

    # 3. Kakeya needle: the segment direction sweeps 180 deg over one loop of the tangency point
    Dk, phik = rolling_deltoid(a, 60000)
    dirs = []
    for k in range(60000):
        d = Dk[(k + 1) % 60000] - Dk[k - 1]
        dirs.append(math.atan2(d[1], d[0]) % math.pi)          # undirected line angle
    dirs = np.array(dirs)
    covered = np.unique(np.floor(dirs / math.pi * 360).astype(int)).size
    L = 4 * a
    ratio = area / (math.pi * L * L / 4)
    check(3, "Kakeya needle", covered == 360 and abs(area - math.pi * L * L / 8) < 1e-6 and abs(ratio - 0.5) < 1e-6,
          f"needle of length {L:.1f} takes all 360 half-degree directions ({covered}) inside area {area:.6f} = pi L^2 / 8; "
          f"{ratio:.6f} of the disk on the needle")

    # 4. Simson lines and Steiner's deltoid
    R = 1.0
    angs = np.radians([100, 215, 340])
    A, B, C = [np.array([R * math.cos(t), R * math.sin(t)]) for t in angs]
    def foot(p, u, w):
        d = w - u
        return u + d * np.dot(p - u, d) / np.dot(d, d)
    lines = []
    col_res = 0.0
    ts = np.linspace(0, 2 * math.pi, 7200, endpoint=False)
    for t in ts:
        P = np.array([R * math.cos(t), R * math.sin(t)])
        F = np.array([foot(P, A, B), foot(P, B, C), foot(P, C, A)])
        cr = (F[1, 0] - F[0, 0]) * (F[2, 1] - F[0, 1]) - (F[1, 1] - F[0, 1]) * (F[2, 0] - F[0, 0])
        col_res = max(col_res, abs(cr))
        d = F[2] - F[0] if np.linalg.norm(F[2] - F[0]) > np.linalg.norm(F[1] - F[0]) else F[1] - F[0]
        lines.append((F[0], d / np.linalg.norm(d)))
    env = []
    for (p1, d1), (p2, d2) in zip(lines, lines[1:] + lines[:1]):
        M = np.array([d1, -d2]).T
        if abs(np.linalg.det(M)) < 1e-12:
            continue
        s, _ = np.linalg.solve(M, p2 - p1)
        env.append(p1 + s * d1)
    env = np.array(env)
    H = A + B + C                                              # orthocentre (circumcentre at 0)
    N9 = H / 2                                                 # nine-point centre
    dist = np.hypot(*(env - N9).T)
    vv = np.hypot(*np.diff(env, axis=0).T)
    env_cusps = int(np.sum((dist > 1.49 * R) & (np.roll(dist, 1) < dist) & (np.roll(dist, -1) <= dist)))
    ok4 = col_res < 1e-12 and abs(dist.min() - R / 2) < 1e-4 and abs(dist.max() - 1.5 * R) < 1e-4 and env_cusps == 3
    check(4, "Simson lines and Steiner's deltoid", ok4,
          f"feet collinear to {col_res:.1e}; envelope of 7200 Simson lines spans {dist.min():.5f}..{dist.max():.5f} R from the nine-point centre "
          f"(R/2..3R/2), {env_cusps} cusps")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    ax = axs[0]
    ax.add_patch(plt.Circle((0, 0), 3 * a, fill=False, color="#9aa3b2", lw=0.8))
    ax.plot(D[::200, 0], D[::200, 1], color="#f2b134", lw=1.8)
    for ph in (0.5, 1.4):
        c = np.array([2 * a * math.cos(ph), 2 * a * math.sin(ph)])
        ax.add_patch(plt.Circle(c, a, fill=False, color="#5ec2b7", lw=1.0))
        sp = ph - 3 * ph
        ax.plot([c[0], c[0] + a * math.cos(sp)], [c[1], c[1] + a * math.sin(sp)], color="#e86a5f", lw=1.0)
    ax.add_patch(plt.Circle((0, 0), a, fill=False, color="#7a8cdc", lw=0.8, ls=":"))
    ax.set_aspect("equal")
    ax.set_title("deltoid: circle a rolling inside 3a", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    ax.plot(Dn[::100, 0], Dn[::100, 1], color="#f2b134", lw=1.5)
    cols = plt.cm.viridis(np.linspace(0.1, 0.95, 12))
    for j, k in enumerate(np.linspace(2000, 64000, 12).astype(int)):
        p = Dn[k]; d = Dn[k + 1] - Dn[k - 1]; d /= np.linalg.norm(d)
        s = line_hits(Dn, p, d); s = s[np.abs(s) > 1e-3]
        if len(s) == 2:
            q1, q2 = p + s.min() * d, p + s.max() * d
            ax.plot([q1[0], q2[0]], [q1[1], q2[1]], color=cols[j], lw=1.6)
            ax.plot(*p, "o", color=cols[j], ms=3)
    ax.add_patch(plt.Circle((0, 0), a, fill=False, color="#7a8cdc", lw=0.8, ls=":"))
    ax.set_aspect("equal")
    ax.set_title("Kakeya: a needle of length 4a turned inside", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    ax.add_patch(plt.Circle((0, 0), R, fill=False, color="#9aa3b2", lw=0.8))
    tri = np.array([A, B, C, A])
    ax.plot(tri[:, 0], tri[:, 1], color="#7a8cdc", lw=1.0)
    for (p, d) in lines[::240]:
        ax.plot([p[0] - 3 * d[0], p[0] + 3 * d[0]], [p[1] - 3 * d[1], p[1] + 3 * d[1]], color="#5ec2b7", lw=0.5, alpha=0.6)
    ax.plot(env[:, 0], env[:, 1], color="#f2b134", lw=1.6)
    ax.add_patch(plt.Circle(N9, R / 2, fill=False, color="#e86a5f", lw=0.8, ls=":"))
    ax.set_aspect("equal"); ax.set_xlim(-2.0, 2.0); ax.set_ylim(-2.0, 2.0)
    ax.set_title("Simson lines envelop Steiner's deltoid", color="#dfe3ea", fontsize=12)
    for a_ in axs:
        a_.tick_params(colors="#9aa3b2")
        for sp_ in a_.spines.values():
            sp_.set_color("#4a5260")
        a_.set_facecolor(bg)
    fig.tight_layout()
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    dt = time.time() - t0
    from PIL import Image
    std = float(np.asarray(Image.open(args.out).convert("L"), float).std())
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
