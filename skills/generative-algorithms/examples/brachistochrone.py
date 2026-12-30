"""Brachistochrone and tautochrone: the cycloid as the curve of fastest
descent between two points and of equal descent time to its lowest point.

y points down, release from rest at (0, 0), g = 9.81. The cycloid made by a
circle of radius r: x = r (phi - sin phi), y = r (1 - cos phi). Descent time
along any sampled curve is summed segment by segment with t = 2 L / (v0 + v1)
(constant acceleration on a straight piece), v = sqrt(2 g y).

Checks:
 1. the cycloid through (0,0) and (X,Y) beats the straight line, a parabola
    and Galileo's quarter circle, and its time equals phi_end sqrt(r/g)
    (general knowledge: dt = sqrt(r/g) dphi along the cycloid)
 2. a 30-segment polyline whose joints are moved one at a time to cut the
    descent time settles onto the cycloid (shape and time), found without
    using the cycloid
 3. tautochrone: released from rest anywhere on the lower half of the
    cycloid, a bead reaches the bottom after pi sqrt(r/g); a circular arc
    (pendulum) of the same bottom curvature takes longer from higher up
 4. Bernoulli's refraction view: along the cycloid sin(theta) / v is
    constant (theta from the vertical); speed is greatest where the path is
    horizontal, after a fall of D = 2r; for X/Y > pi/2 the fastest path dips
    below the end point
 5. render is not blank and runs in reasonable time
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NCHECK = 5
G = 9.81
fails = 0


def check(k, name, ok, msg):
    global fails
    print(f"[{k}/{NCHECK}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        fails += 1


def bisect(f, lo, hi, it=200):
    flo = f(lo)
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


def descent_time(x, y, y0=0.0):
    v = np.sqrt(np.maximum(2 * G * (y - y0), 0.0))
    L = np.hypot(np.diff(x), np.diff(y))
    return float(np.sum(2 * L / (v[:-1] + v[1:])))


def fit_cycloid(X, Y):
    pe = bisect(lambda p: (p - math.sin(p)) / (1 - math.cos(p)) - X / Y, 1e-6, 2 * math.pi - 1e-6)
    r = Y / (1 - math.cos(pe))
    return r, pe


def cycloid(r, p):
    return r * (p - np.sin(p)), r * (1 - np.cos(p))


def optimise_polyline(X, Y, n=30, sweeps=400):
    xs = np.linspace(0, X, n + 1)
    ys = np.linspace(0, Y, n + 1)

    def seg(i, yi_prev, yi, yi_next):
        v0 = math.sqrt(max(2 * G * yi_prev, 0.0))
        v1 = math.sqrt(max(2 * G * yi, 1e-300))
        v2 = math.sqrt(max(2 * G * yi_next, 0.0))
        h = xs[1] - xs[0]
        return (2 * math.hypot(h, yi - yi_prev) / (v0 + v1)
                + 2 * math.hypot(h, yi_next - yi) / (v1 + v2))
    gr = (math.sqrt(5) - 1) / 2
    width = 2.0 * Y
    for sw in range(sweeps):
        for i in range(1, n):
            lo, hi = max(ys[i] - width, 1e-9), ys[i] + width
            c, d = hi - gr * (hi - lo), lo + gr * (hi - lo)
            fc, fd = seg(i, ys[i - 1], c, ys[i + 1]), seg(i, ys[i - 1], d, ys[i + 1])
            for _ in range(40):
                if fc < fd:
                    hi, d, fd = d, c, fc
                    c = hi - gr * (hi - lo)
                    fc = seg(i, ys[i - 1], c, ys[i + 1])
                else:
                    lo, c, fc = c, d, fd
                    d = lo + gr * (hi - lo)
                    fd = seg(i, ys[i - 1], d, ys[i + 1])
            ys[i] = 0.5 * (lo + hi)
        width = max(width * 0.97, 1e-4 * Y)
    return xs, ys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="brachistochrone.png")
    args = ap.parse_args()
    t0 = time.time()

    # 1. cycloid vs other curves, end point (1, 1) (Galileo's quarter circle)
    X, Y = 1.0, 1.0
    r, pe = fit_cycloid(X, Y)
    p = np.linspace(0, pe, 400001)
    cx, cy = cycloid(r, p)
    t_cyc = descent_time(cx, cy)
    t_ana = pe * math.sqrt(r / G)
    u = np.linspace(0, 1, 400001)
    t_line = descent_time(X * u, Y * u)
    t_par = descent_time(X * u, Y * (2 * u - u * u))          # parabola, horizontal at the end
    a = np.linspace(0, math.pi / 2, 400001)
    t_circ = descent_time(X * (1 - np.cos(a)), Y * np.sin(a))  # quarter circle, centre (1, 0)
    t_line_ana = math.sqrt(2 * math.hypot(X, Y) ** 2 / (G * Y))
    ok1 = (abs(t_cyc - t_ana) / t_ana < 1e-4 and abs(t_line - t_line_ana) / t_line_ana < 1e-6
           and t_cyc < t_circ < t_line and t_cyc < t_par)
    check(1, "fastest descent", ok1,
          f"to (1, 1): cycloid {t_cyc:.5f} s (phi_end sqrt(r/g) = {t_ana:.5f}), Galileo quarter circle {t_circ:.5f} s, "
          f"parabola {t_par:.5f} s, straight line {t_line:.5f} s (closed form {t_line_ana:.5f})")

    # 2. blind polyline optimisation, end point (2, 1)
    X2, Y2 = 2.0, 1.0
    r2, pe2 = fit_cycloid(X2, Y2)
    xs, ys = optimise_polyline(X2, Y2)
    p2 = np.linspace(0, pe2, 400001)
    c2x, c2y = cycloid(r2, p2)
    t_poly = descent_time(xs, ys)
    t_c2 = pe2 * math.sqrt(r2 / G)
    order = np.argsort(c2x)
    gap = np.max(np.abs(ys - np.interp(xs, c2x[order], c2y[order])))
    t_line2 = descent_time(X2 * u, Y2 * u)
    check(2, "polyline search finds the cycloid", gap < 0.03 * Y2 and 0 < (t_poly - t_c2) / t_c2 < 0.01,
          f"to (2, 1): 30-segment polyline {t_poly:.5f} s vs cycloid {t_c2:.5f} s (+{100 * (t_poly - t_c2) / t_c2:.2f}%), "
          f"straight line {t_line2:.5f} s; joints within {gap:.4f} of the cycloid")

    # 3. tautochrone on the lower half (phi in [0, 2 pi], bottom at phi = pi)
    rt = 1.0
    T_exp = math.pi * math.sqrt(rt / G)
    times, ptimes = [], []
    for p0 in np.linspace(0.15, 0.95, 9) * math.pi:
        pp = p0 + (math.pi - p0) * (1 - np.cos(np.linspace(0, math.pi / 2, 200001)))  # dense near the start
        x_, y_ = cycloid(rt, pp)
        times.append(descent_time(x_, y_, y0=y_[0]))
        # circle of the cycloid's curvature at the bottom (radius 4 r), same start height
        R = 4 * rt
        h = y_[-1] - y_[0]
        a0 = math.acos(1 - h / R)
        aa = a0 * (1 - np.sin(np.linspace(0, math.pi / 2, 200001)))
        ptimes.append(descent_time(R * np.sin(aa), R * np.cos(aa), y0=R * math.cos(a0)))
    times, ptimes = np.array(times), np.array(ptimes)
    spread = np.ptp(times) / T_exp
    check(3, "tautochrone", spread < 2e-3 and abs(times.mean() - T_exp) / T_exp < 2e-3 and ptimes[0] > ptimes[-1] * 1.05,
          f"times to the bottom from 9 heights {times.min():.5f}..{times.max():.5f} s vs pi sqrt(r/g) {T_exp:.5f} s "
          f"(spread {spread:.1e} of the period quarter); circle of the same bottom curvature {ptimes[-1]:.5f}..{ptimes[0]:.5f} s")

    # 4. Snell invariant, max speed, dip below the end point
    pm = np.linspace(0.05, pe2 - 0.05, 20001)
    mx, my = cycloid(r2, pm)
    dx, dy = np.gradient(mx, pm, edge_order=2), np.gradient(my, pm, edge_order=2)
    sin_th = dx / np.hypot(dx, dy)                 # angle from the vertical
    vv = np.sqrt(2 * G * my)
    inv = sin_th / vv
    inv_spread = np.ptp(inv[10:-10]) / np.mean(inv)
    imax = np.argmax(vv)
    horiz = abs(dy[imax]) / np.hypot(dx[imax], dy[imax])
    dip = c2y.max() - Y2
    check(4, "refraction view", inv_spread < 1e-5 and abs(my[imax] - 2 * r2) < 1e-4 and horiz < 1e-3 and dip > 0,
          f"sin(theta)/v spread {inv_spread:.1e} (1/v_m = {np.mean(inv):.5f}); top speed after a fall of {my[imax]:.4f} = 2r = {2 * r2:.4f}, "
          f"path slope there {horiz:.1e}; to (2, 1) the path dips {dip:.4f} below the end")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    ax = axs[0]
    ax.plot(X * u[::400], Y * u[::400], color="#7a8cdc", lw=1.2, label=f"line {t_line:.3f} s")
    ax.plot((X * (1 - np.cos(a)))[::400], (Y * np.sin(a))[::400], color="#5ec2b7", lw=1.2, label=f"quarter circle {t_circ:.3f} s")
    ax.plot((X * u)[::400], (Y * (2 * u - u * u))[::400], color="#c58fd6", lw=1.2, label=f"parabola {t_par:.3f} s")
    ax.plot(cx[::400], cy[::400], color="#f2b134", lw=2.2, label=f"cycloid {t_cyc:.3f} s")
    ax.invert_yaxis(); ax.set_aspect("equal")
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=9, loc="upper right")
    ax.set_title("descent from rest to (1, 1)", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    ax.plot(c2x[::400], c2y[::400], color="#f2b134", lw=2.0, label="cycloid")
    ax.plot(xs, ys, "o-", color="#e86a5f", ms=3, lw=0.8, label="searched polyline")
    ax.plot([0, X2], [0, Y2], color="#7a8cdc", lw=1.0, ls="--")
    ax.invert_yaxis(); ax.set_aspect("equal")
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=9, loc="upper right")
    ax.set_title("blind search to (2, 1) dips below the end", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    full = np.linspace(0, 2 * math.pi, 2000)
    fx, fy = cycloid(rt, full)
    ax.plot(fx, fy, color="#f2b134", lw=2.0)
    cols = plt.cm.viridis(np.linspace(0.15, 0.95, 5))
    for k, (p0, col) in enumerate(zip(np.linspace(0.2, 0.9, 5) * math.pi, cols)):
        # bead positions at equal time steps from release (simulated in phi)
        tt = np.linspace(0, T_exp, 7)
        # on the cycloid s - s_bottom oscillates harmonically with period 4 pi sqrt(r/g)
        s0 = -4 * rt * math.cos(p0 / 2)
        s = s0 * np.cos(tt * math.sqrt(G / rt) / 2)
        pp = 2 * np.arccos(np.clip(-s / (4 * rt), -1, 1))
        bx, by = cycloid(rt, pp)
        ax.plot(bx, by, "o", color=col, ms=6 - 0.4 * k)
    ax.invert_yaxis(); ax.set_aspect("equal")
    ax.set_title("tautochrone: beads from 5 heights meet at the bottom", color="#dfe3ea", fontsize=12)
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
