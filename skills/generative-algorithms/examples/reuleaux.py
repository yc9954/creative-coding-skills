"""Reuleaux triangle and curves of constant width: rollers that are not
round, the square-hole rotor, and the theorems of Barbier and
Blaschke-Lebesgue, all measured on sampled outlines.

Reuleaux n-gon (n odd): arcs of radius s (the width) centred on the
vertices of a regular n-gon of diagonal s. General smooth bodies come from
a support function h(t) = s/2 + sum a_k cos(k t + p_k) over odd k, valid
while h + h'' > 0 (general knowledge); the outline is
x = h cos t - h' sin t, y = h sin t + h' cos t.

Checks:
 1. constant width: the caliper width over 3600 directions equals s for
    Reuleaux 3-, 5-, 7-gons and a random smooth body, not for the plain
    triangle; Reuleaux corners measure 120 deg; inradius + circumradius = s
 2. Barbier: every one of these outlines has perimeter pi s
 3. Blaschke-Lebesgue: the Reuleaux triangle's area (pi - sqrt 3) s^2 / 2
    (general knowledge) is the smallest among Reuleaux polygons, the disk
    and 200 random constant-width bodies
 4. square rotor and roller: turned through 360 deg and kept against all
    four sides of a square of side s, it sweeps about 98.8% of the square
    (the page's figure); a board on Reuleaux rollers stays at height s, while
    an axle at its centre bounces three times per revolution
 5. render is not blank and runs in reasonable time
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path

NCHECK = 5
fails = 0
S = 1.0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


def reuleaux(n, s=S, per_arc=4000):
    """closed outline of a Reuleaux n-gon (n odd) of width s, centred at 0"""
    R = s / (2 * math.sin(math.pi * (n - 1) / (2 * n)))     # circumradius of the n-gon with diagonal s
    V = np.array([[R * math.cos(math.pi / 2 + 2 * math.pi * k / n), R * math.sin(math.pi / 2 + 2 * math.pi * k / n)] for k in range(n)])
    pts = []
    half = math.pi / (2 * n)                                 # each arc spans pi/n
    for k in range(n):
        c = V[k]
        opp = math.pi / 2 + 2 * math.pi * k / n + math.pi    # direction to the opposite side's middle
        a = np.linspace(opp - half, opp + half, per_arc, endpoint=False)
        pts.append(np.column_stack([c[0] + s * np.cos(a), c[1] + s * np.sin(a)]))
    P = np.vstack(pts)
    ang = np.arctan2(P[:, 1], P[:, 0])
    return P[np.argsort(ang)], V


def support_body(coeffs, s=S, n=20000):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    h = np.full_like(t, s / 2)
    dh = np.zeros_like(t)
    d2h = np.zeros_like(t)
    for k, a, p in coeffs:
        h += a * np.cos(k * t + p)
        dh += -a * k * np.sin(k * t + p)
        d2h += -a * k * k * np.cos(k * t + p)
    return np.column_stack([h * np.cos(t) - dh * np.sin(t), h * np.sin(t) + dh * np.cos(t)]), float(np.min(h + d2h))


def widths(P, ndir=3600):
    th = np.linspace(0, math.pi, ndir, endpoint=False)
    d = np.column_stack([np.cos(th), np.sin(th)])
    proj = P @ d.T
    return proj.max(0) - proj.min(0)


def perimeter(P):
    Q = np.vstack([P, P[:1]])
    return float(np.sum(np.hypot(*np.diff(Q, axis=0).T)))


def area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reuleaux.png")
    args = ap.parse_args()
    t0 = time.time()
    rng = np.random.default_rng(7)

    # 1. constant width
    shapes = {f"Reuleaux {n}-gon": reuleaux(n)[0] for n in (3, 5, 7)}
    body, minrad = support_body([(3, 0.03, 0.3), (5, 0.006, 1.1), (7, 0.002, 2.0)])
    shapes["smooth body"] = body
    tri = reuleaux(3)[1]
    tri_dense = np.vstack([np.linspace(tri[k], tri[(k + 1) % 3], 2000, endpoint=False) for k in range(3)])
    wdev = {k: float(np.ptp(widths(v))) for k, v in shapes.items()}
    wmean = {k: float(np.mean(widths(v))) for k, v in shapes.items()}
    tri_w = widths(tri_dense)
    P3, V3 = reuleaux(3)
    # corner angle: tangents of the two arcs meeting at the top vertex
    top = V3[0]
    near = np.hypot(*(P3 - top).T)
    sides = []
    for sgn in (1, -1):                       # outline points just left and right of the corner
        sel = (near > 1e-4) & (near < 3e-3) & (np.sign(P3[:, 0] - top[0]) == sgn)
        d = (P3[sel] - top)
        d = d[np.argmin(np.hypot(*d.T))]
        sides.append(d / np.linalg.norm(d))
    corner = math.degrees(math.acos(np.clip(np.dot(*sides), -1, 1)))
    centre = V3.mean(0)
    dist = np.hypot(*(P3 - centre).T)
    rin, rout = dist.min(), dist.max()
    ok1 = (max(wdev.values()) < 1e-6 and all(abs(m - S) < 1e-6 for m in wmean.values()) and np.ptp(tri_w) > 0.1
           and abs(corner - 120) < 0.2 and abs(rin + rout - S) < 1e-6 and minrad > 0)
    check(1, "constant width", ok1,
          "caliper width spread " + ", ".join(f"{k} {v:.1e}" for k, v in wdev.items())
          + f"; plain triangle {tri_w.min():.3f}..{tri_w.max():.3f}; corner {corner:.6f} deg; inradius {rin:.6f} + circumradius {rout:.6f} = {rin + rout:.6f}")

    # 2. Barbier
    per = {k: perimeter(v) for k, v in shapes.items()}
    per["disk"] = math.pi * S
    check(2, "Barbier's theorem", all(abs(p - math.pi * S) < 1e-6 for p in per.values()),
          "perimeters " + ", ".join(f"{k} {v:.7f}" for k, v in per.items()) + f" vs pi s = {math.pi * S:.7f}")

    # 3. Blaschke-Lebesgue
    a_tri = area(P3)
    a_formula = (math.pi - math.sqrt(3)) * S * S / 2
    others = {k: area(v) for k, v in shapes.items() if k != "Reuleaux 3-gon"}
    others["disk"] = math.pi * S * S / 4
    rand_areas = []
    for _ in range(200):
        while True:
            co = [(k, rng.uniform(0, 0.1 / k ** 1.5), rng.uniform(0, 2 * math.pi)) for k in (3, 5, 7, 9)]
            P, mr = support_body(co, n=4000)
            if mr > 0:
                break
        rand_areas.append(area(P))
    rand_areas = np.array(rand_areas)
    ok3 = abs(a_tri - a_formula) < 1e-6 and all(v > a_tri for v in others.values()) and rand_areas.min() > a_tri
    check(3, "Blaschke-Lebesgue", ok3,
          f"Reuleaux triangle area {a_tri:.7f} vs (pi - sqrt 3)/2 {a_formula:.7f}; pentagon {others['Reuleaux 5-gon']:.5f}, heptagon "
          f"{others['Reuleaux 7-gon']:.5f}, disk {others['disk']:.5f}; 200 random bodies {rand_areas.min():.5f}..{rand_areas.max():.5f}")

    # 4. square rotor coverage, roller and axle
    Pc = P3 - centre
    N = 300
    grid = 300
    xs = (np.arange(grid) + 0.5) / grid * S
    X, Y = np.meshgrid(xs, xs)
    pts = np.column_stack([X.ravel(), Y.ravel()])
    covered = np.zeros(len(pts), bool)
    cpath = []
    sub = Pc[::40]
    for phi in np.linspace(0, 2 * math.pi / 3, N, endpoint=False):   # threefold symmetry: a third of a turn covers it
        c, s_ = math.cos(phi), math.sin(phi)
        Q = sub @ np.array([[c, s_], [-s_, c]])
        Q = Q - Q.min(0)                                             # touch the left and bottom sides
        cpath.append(-(Pc @ np.array([[c, s_], [-s_, c]])).min(0))
        covered |= Path(Q).contains_points(pts)
    cover = covered.mean()
    cover_exact = 2 * math.sqrt(3) + math.pi / 6 - 3                 # general knowledge
    # roller: board height over the lowest point is the width in the vertical direction
    phis = np.linspace(0, 2 * math.pi, 3601)
    board, axle = [], []
    for phi in phis:
        c, s_ = math.cos(phi), math.sin(phi)
        Q = Pc @ np.array([[c, s_], [-s_, c]])
        board.append(Q[:, 1].max() - Q[:, 1].min())
        axle.append(-Q[:, 1].min())                                  # centre height above the ground
    board, axle = np.array(board), np.array(axle)
    peaks = int(np.sum((axle[1:-1] > axle[:-2]) & (axle[1:-1] >= axle[2:])))
    ok4 = abs(cover - 0.988) < 0.003 and np.ptp(board) < 1e-6 and peaks == 3 and np.ptp(axle) > 0.1
    check(4, "square rotor and rollers", ok4,
          f"swept share of the square {100 * cover:.2f}% (page: about 98.8%; 2 sqrt 3 + pi/6 - 3 = {100 * cover_exact:.2f}%); "
          f"board height spread {np.ptp(board):.1e}; axle at the centre bounces {np.ptp(axle):.4f} s, {peaks} times per turn")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    ax = axs[0]
    for (k, v), col in zip(shapes.items(), ["#f2b134", "#5ec2b7", "#7a8cdc", "#c58fd6"]):
        Q = np.vstack([v, v[:1]])
        ax.plot(Q[:, 0], Q[:, 1], color=col, lw=1.5, label=f"{k}: perimeter {per[k]:.4f}")
    ax.add_patch(plt.Circle((0, 0), 0.5, fill=False, color="#9aa3b2", lw=0.8, ls=":"))
    ax.set_aspect("equal")
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8, loc="lower center")
    ax.set_title("constant width 1, perimeter pi", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    ax.imshow(covered.reshape(grid, grid), origin="lower", extent=[0, S, 0, S], cmap="Greys_r", vmin=-1.5, vmax=1.2)
    for phi in np.linspace(0, 2 * math.pi / 3, 6, endpoint=False):
        c, s_ = math.cos(phi), math.sin(phi)
        Q = Pc @ np.array([[c, s_], [-s_, c]])
        Q = Q - Q.min(0)
        Q = np.vstack([Q, Q[:1]])
        ax.plot(Q[:, 0], Q[:, 1], color="#f2b134", lw=0.8, alpha=0.7)
    cp = np.array(cpath)
    ax.plot(cp[:, 0], cp[:, 1], color="#e86a5f", lw=1.2)
    ax.set_aspect("equal"); ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
    ax.set_title(f"rotor sweeps {100 * cover:.2f}% of the square", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    deg = np.degrees(phis)
    ax.plot(deg, board, color="#5ec2b7", lw=1.8, label="board on rollers")
    ax.plot(deg, axle, color="#e86a5f", lw=1.5, label="axle at the centre")
    ax.set_xlabel("rotation (deg)", color="#9aa3b2")
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8)
    ax.set_title("rollers stay level, wheels bounce", color="#dfe3ea", fontsize=12)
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
