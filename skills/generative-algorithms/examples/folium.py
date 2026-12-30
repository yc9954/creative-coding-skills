"""Folium of Descartes and the trisectrix of Maclaurin: the leaf-shaped
cubic behind Descartes' tangent challenge to Fermat, its areas, and the
affine relative that trisects angles.

x^3 + y^3 = 3 a x y, rational parametrisation x = 3at/(1+t^3),
y = 3at^2/(1+t^3), asymptote x + y + a = 0 (general knowledge; the stored
page lost its formulas and states only that these exist).

Checks:
 1. the parametrisation lies on the cubic; t in (0, inf) traces the loop,
    t < -1 and -1 < t < 0 the two wings (the page's three parameter
    ranges); the loop's double point is the origin, reached as t -> 0 and
    t -> inf with tangents along the two axes; the symmetry line y = x
    meets the curve again at (3a/2, 3a/2)
 2. Fermat's tangent: the implicit slope (a y - x^2)/(y^2 - a x) matches the
    numerical slope of the parametrised curve; the loop's horizontal
    tangent sits at (2^(1/3) a, 2^(2/3) a)
 3. the loop encloses 3a^2/2 and the wings and the asymptote enclose the
    same 3a^2/2 (both stated by the page, values from general knowledge);
    the wings approach x + y + a = 0
 4. rotating by 45 deg and stretching one axis turns it into the trisectrix
    2x(x^2 + y^2) = b(3x^2 - y^2); the stretch is found by fitting (sqrt 3,
    b = sqrt 2 a); on the trisectrix the angle at A = (b, 0) is exactly
    three times the angle at the origin, which trisects any angle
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


def folium(a, t):
    d = 1 + t ** 3
    return 3 * a * t / d, 3 * a * t * t / d


def shoelace(x, y):
    return 0.5 * (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="folium.png")
    args = ap.parse_args()
    t0 = time.time()
    a = 1.0

    # 1. parametrisation, ranges, double point, symmetry point
    t_loop = np.tan(np.linspace(0, math.pi / 2, 400001)[1:-1])
    lx, ly = folium(a, t_loop)
    res = np.max(np.abs(lx ** 3 + ly ** 3 - 3 * a * lx * ly))
    wing1 = folium(a, -1 - np.geomspace(1e-4, 1e4, 20001))       # t < -1
    wing2 = folium(a, -1 + np.geomspace(1e-4, 1 - 1e-6, 20001))  # -1 < t < 0
    quad_loop = np.all(lx >= 0) and np.all(ly >= 0)
    w1 = (np.all(wing1[0] < 0) and np.all(wing1[1] > 0)) or (np.all(wing1[0] > 0) and np.all(wing1[1] < 0))
    w2 = (np.all(wing2[0] < 0) and np.all(wing2[1] > 0)) or (np.all(wing2[0] > 0) and np.all(wing2[1] < 0))
    w_sides = (np.sign(wing1[0][0]) != np.sign(wing2[0][0]))
    start_dir = math.degrees(math.atan2(ly[1], lx[1]))          # t -> 0
    end_dir = math.degrees(math.atan2(ly[-2], lx[-2]))          # t -> inf
    sym = folium(a, np.array([1.0]))
    ok1 = (res < 1e-12 and quad_loop and w1 and w2 and w_sides and math.hypot(lx[0], ly[0]) < 1e-4
           and abs(start_dir) < 0.01 and abs(end_dir - 90) < 0.01 and abs(sym[0][0] - 1.5 * a) < 1e-12 and abs(sym[1][0] - 1.5 * a) < 1e-12)
    check(1, "parametrisation, loop and wings", ok1,
          f"cubic residual {res:.1e}; loop in the first quadrant, wings on opposite sides of it; leaves the origin at {start_dir:.4f} deg "
          f"and returns at {end_dir:.4f} deg; t = 1 gives ({sym[0][0]:.3f}, {sym[1][0]:.3f})")

    # 2. Fermat's tangent
    tt = np.linspace(0.1, 8, 2001)
    x, y = folium(a, tt)
    dxdt, dydt = np.gradient(x, tt, edge_order=2), np.gradient(y, tt, edge_order=2)
    num = dydt / dxdt
    imp = (a * y - x * x) / (y * y - a * x)
    ok_slope = np.max(np.abs(np.arctan(num) - np.arctan(imp))) < 1e-4
    # horizontal tangent on the loop: dy/dt = 0
    tf = np.tan(np.linspace(0.01, math.pi / 2 - 0.01, 2000001))
    xf, yf = folium(a, tf)
    j = np.argmax(yf)
    check(2, "Fermat's tangent", ok_slope and abs(xf[j] - 2 ** (1 / 3) * a) < 1e-5 and abs(yf[j] - 2 ** (2 / 3) * a) < 1e-9,
          f"implicit vs parametric slope angle max {np.max(np.abs(np.arctan(num) - np.arctan(imp))):.1e} rad; highest point of the loop "
          f"({xf[j]:.6f}, {yf[j]:.6f}) vs (2^(1/3), 2^(2/3)) = ({2 ** (1 / 3):.6f}, {2 ** (2 / 3):.6f})")

    # 3. areas and asymptote
    A_loop = abs(shoelace(np.append(lx, 0.0), np.append(ly, 0.0)))
    # wings + asymptote: close the wing curve (t from -inf to 0 through -1) with the asymptote far out
    T = 4000.0
    s = np.concatenate([-1 - np.geomspace(1e-6, T, 400001)[::-1], -1 + np.geomspace(1e-6, 1 - 1e-9, 400001)])
    s = s[np.abs(s + 1) > 1e-6]
    wx, wy = folium(a, s)
    left = s < -1
    xl, yl = wx[left], wy[left]          # branch below x + y + a = 0 side? measured: distance to the line
    xr, yr = wx[~left], wy[~left]
    dist_l = (xl + yl + a) / math.sqrt(2)
    dist_r = (xr + yr + a) / math.sqrt(2)
    # region between each wing and the asymptote: integrate perpendicular distance along the line
    def strip_area(px, py):
        u = (px - py) / math.sqrt(2)       # coordinate along the asymptote
        d = (px + py + a) / math.sqrt(2)   # distance from it
        o = np.argsort(u)
        return abs(np.trapezoid(d[o], u[o]))
    A_wings = strip_area(xl, yl) + strip_area(xr, yr)
    far = max(abs(dist_l[-1]), abs(dist_r[0]))       # points nearest t = -1, farthest out
    ok3 = abs(A_loop - 1.5 * a * a) < 1e-6 and abs(A_wings - 1.5 * a * a) < 2e-3 and far < 1e-3
    check(3, "areas and asymptote", ok3,
          f"loop area {A_loop:.8f} (3a^2/2); wings to the asymptote {A_wings:.5f} (3a^2/2); far wing points {far:.1e} from x + y + a = 0")

    # 4. trisectrix by rotation and a fitted stretch; trisection
    u = (lx[::200] + ly[::200]) / math.sqrt(2)
    v = (ly[::200] - lx[::200]) / math.sqrt(2)
    best = None
    grid = np.linspace(1.0, 2.5, 1501)
    def fit(sv):
        X, Y = u, v * sv
        M = 3 * X * X - Y * Y
        rhs = 2 * X * (X * X + Y * Y)
        b_ = float(np.dot(M, rhs) / np.dot(M, M))
        return float(np.max(np.abs(rhs - b_ * M))), b_
    s0 = grid[int(np.argmin([fit(sv)[0] for sv in grid]))]
    for sv in np.linspace(s0 - 0.002, s0 + 0.002, 4001):
        r, b_ = fit(sv)
        if best is None or r < best[0]:
            best = (r, sv, b_)
    r_tri, s_fit, b_fit = best
    thv = np.linspace(0.02, math.pi / 3 - 0.02, 2001)
    rr = b_fit * (4 * np.cos(thv) ** 2 - 1) / (2 * np.cos(thv))
    px, py = rr * np.cos(thv), rr * np.sin(thv)
    on = np.max(np.abs(2 * px * (px * px + py * py) - b_fit * (3 * px * px - py * py)))
    ratio = np.arctan2(py, px - b_fit) / thv
    ok4 = abs(s_fit - math.sqrt(3)) < 2e-4 and abs(b_fit - math.sqrt(2) * a) < 1e-3 and r_tri < 1e-3 and on < 1e-12 and np.ptp(ratio) < 1e-12 and abs(ratio[0] - 3) < 1e-12
    check(4, "trisectrix of Maclaurin", ok4,
          f"best stretch {s_fit:.4f} (sqrt 3 = {math.sqrt(3):.4f}), b = {b_fit:.5f} (sqrt 2 a), residual {r_tri:.1e}; "
          f"angle at A over angle at O: {ratio.min():.12f}..{ratio.max():.12f}")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    ax = axs[0]
    ax.fill(np.append(lx, 0), np.append(ly, 0), color="#f2b134", alpha=0.25)
    ax.plot(lx, ly, color="#f2b134", lw=2, label="loop, t > 0")
    sel = np.abs(wing1[0]) < 4
    ax.plot(wing1[0][sel], wing1[1][sel], color="#5ec2b7", lw=2, label="wing, t < -1")
    sel = np.abs(wing2[0]) < 4
    ax.plot(wing2[0][sel], wing2[1][sel], color="#7a8cdc", lw=2, label="wing, -1 < t < 0")
    xa = np.linspace(-4, 3, 10)
    ax.plot(xa, -xa - a, color="#e86a5f", lw=1, ls="--", label="x + y + a = 0")
    ax.plot([-3, 3], [-3, 3], color="#4a5260", lw=0.8)
    ax.plot(2 ** (1 / 3), 2 ** (2 / 3), "o", color="#c58fd6", ms=5)
    ax.set_aspect("equal"); ax.set_xlim(-3, 3); ax.set_ylim(-3, 3)
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8, loc="lower left")
    ax.set_title("folium of Descartes, loop area 3a^2/2", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    xs_t = np.tan(np.linspace(-1.2, 1.2, 300))
    for t_ in (0.4, 0.8, 1.6, 3.0):
        x0, y0 = folium(a, np.array([t_]))
        m = (a * y0[0] - x0[0] ** 2) / (y0[0] ** 2 - a * x0[0])
        L = np.linspace(-0.8, 0.8, 2)
        dx_ = L / math.sqrt(1 + m * m)
        ax.plot(x0[0] + dx_, y0[0] + m * dx_, color="#e86a5f", lw=1.2)
        ax.plot(x0, y0, "o", color="#e86a5f", ms=4)
    ax.plot(lx, ly, color="#f2b134", lw=2)
    ax.set_aspect("equal"); ax.set_xlim(-0.3, 2.0); ax.set_ylim(-0.3, 2.0)
    ax.set_title("Fermat's tangents from implicit slopes", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    thp = np.linspace(-math.pi / 3 + 0.001, math.pi / 3 - 0.001, 1000)
    rp = b_fit * (4 * np.cos(thp) ** 2 - 1) / (2 * np.cos(thp))
    ax.plot(rp * np.cos(thp), rp * np.sin(thp), color="#5ec2b7", lw=2)
    thw = np.linspace(math.pi / 3 + 0.02, math.pi / 2 - 0.02, 400)
    for sgn in (1, -1):
        rw = b_fit * (4 * np.cos(thw) ** 2 - 1) / (2 * np.cos(thw))
        ax.plot(rw * np.cos(thw), sgn * rw * np.sin(thw), color="#5ec2b7", lw=2)
    k = 900
    P = (px[k], py[k])
    ax.plot([0, P[0]], [0, P[1]], color="#f2b134", lw=1.2)
    ax.plot([b_fit, P[0]], [0, P[1]], color="#e86a5f", lw=1.2)
    ax.plot([-1, 3], [0, 0], color="#4a5260", lw=0.8)
    ax.text(0.15, 0.03, f"{math.degrees(thv[k]):.1f} deg", color="#f2b134", fontsize=9)
    ax.text(b_fit + 0.05, 0.05, f"{math.degrees(3 * thv[k]):.1f} deg", color="#e86a5f", fontsize=9)
    ax.set_aspect("equal"); ax.set_xlim(-1.0, 2.3); ax.set_ylim(-1.6, 1.6)
    ax.set_title("trisectrix: the angle at A is 3x the angle at O", color="#dfe3ea", fontsize=12)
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
