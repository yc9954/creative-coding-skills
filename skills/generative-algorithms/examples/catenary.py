"""Catenary: the curve of a hanging chain, y = a cosh(x/a), and the shapes
built from it: the inverted arch, the tractrix (its involute), the parabola
whose rolling focus traces it, and the road on which a square wheel rolls
smoothly.

Checks:
 1. a chain of N equal rigid links with the weight at the joints (equal
    vertical tension steps, constant horizontal tension) approaches the
    continuous catenary of the same length and span at rate 1/N^2, and a
    parabola with the same ends and sag is much further off
 2. tension in the links: horizontal part equals w a and total tension equals
    w y (y measured from the directrix), as the page states; on the smooth
    curve the radius of curvature equals the length of the normal from the
    curve to the x axis (a cosh^2(x/a), not y itself) and the arc length from
    the vertex equals a sinh(x/a); unequal supports are solved numerically
 3. unwinding a string from the vertex (the involute) gives a tractrix: the
    tangent segment from each point to the x axis has length a; a parabola
    rolled along a line has its focus on a catenary
 4. a square of half-side b rolls on inverted catenary bumps y = -b cosh(x/b)
    with its centre at constant height (bump ends at slope +-1, bump arc
    length equal to the half-side), while on a flat road the centre rises by
    sqrt(2) - 1 of b, and on a mismatched bump it bobs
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


def solve_a(L, H):
    """a with 2 a sinh(H / (2 a)) = L (L > H)."""
    return bisect(lambda a: 2 * a * math.sinh(H / (2 * a)) - L, H / 200, 100 * L)


def discrete_chain(N, L, H):
    """N links of length L/N, ends at (-H/2, 0) and (H/2, 0), weight w*l at
    each interior joint: tan of the link angles steps by a constant k."""
    l = L / N
    idx = np.arange(N) + 0.5 - N / 2

    def span(k):
        return l * np.sum(np.cos(np.arctan(k * idx))) - H
    k = bisect(span, 1e-9, 100.0)
    th = np.arctan(k * idx)
    x = np.concatenate([[0.0], np.cumsum(l * np.cos(th))]) - H / 2
    y = np.concatenate([[0.0], np.cumsum(l * np.sin(th))])
    return x, y, th, k, l


def rot(v, ang):
    c, s = math.cos(ang), math.sin(ang)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="catenary.png")
    args = ap.parse_args()
    t0 = time.time()

    # 1. discrete chain -> catenary
    L, H = 14.0, 10.0
    a = solve_a(L, H)
    ytop = a * math.cosh(H / (2 * a))
    cat = lambda x: a * np.cosh(x / a) - ytop
    sag = ytop - a
    errs = {}
    for N in (10, 20, 40, 80):
        x, y, th, k, l = discrete_chain(N, L, H)
        errs[N] = np.max(np.abs(y - cat(x)))
    x80, y80, th80, k80, l80 = discrete_chain(80, L, H)
    par = lambda x: sag * (4 * x * x / (H * H) - 1)
    perr = np.max(np.abs(y80 - par(x80)))
    ratios = [errs[n] / errs[2 * n] for n in (10, 20, 40)]
    check(1, "hanging chain", all(3.5 < r < 4.5 for r in ratios) and perr > 20 * errs[80],
          f"a = {a:.4f}, sag {sag:.3f}; max gap to catenary N=10..80: "
          + ", ".join(f"{errs[n]:.2e}" for n in errs)
          + f" (ratios {', '.join(f'{r:.2f}' for r in ratios)}); parabola with same ends and sag off by {perr:.3f}")

    # 2. tension, curvature, arc length, unequal supports (w = 1 per length)
    w = 1.0
    T0 = w * l80 / k80                      # joint weight w*l lifts tan by k
    T = T0 / np.cos(th80)
    xm = 0.5 * (x80[1:] + x80[:-1])
    ydir = cat(xm) + ytop                   # height above the directrix
    trel = np.max(np.abs(T - w * ydir) / (w * ydir))
    xs = np.linspace(-3, 3, 60001)
    ys = a * np.cosh(xs / a)
    d1 = np.gradient(ys, xs)
    d2 = np.gradient(d1, xs)
    rho = (1 + d1 ** 2) ** 1.5 / np.abs(d2)
    nlen = ys * np.sqrt(1 + d1 ** 2)          # normal from the curve to the x axis
    rerr = np.max(np.abs(rho[50:-50] - nlen[50:-50]) / nlen[50:-50])
    ds = np.sqrt(np.diff(xs) ** 2 + np.diff(ys) ** 2)
    s = np.concatenate([[0], np.cumsum(ds)])
    s -= np.interp(0.0, xs, s)
    serr = np.max(np.abs(s - a * np.sinh(xs / a)))
    # unequal supports (0,0) and (Hu, D), length Lu
    Hu, D, Lu = 8.0, 3.0, 12.0
    au = solve_a(math.sqrt(Lu * Lu - D * D), Hu)
    # vertex at x = x0: a(cosh((Hu-x0)/a) - cosh(-x0/a)) = D
    x0 = bisect(lambda x0: au * (math.cosh((Hu - x0) / au) - math.cosh(-x0 / au)) - D, -50, 50)
    xu = np.linspace(0, Hu, 200001)
    yu = au * (np.cosh((xu - x0) / au) - np.cosh(-x0 / au))
    Lnum = np.sum(np.hypot(np.diff(xu), np.diff(yu)))
    ok2 = (abs(T0 - w * a) / a < 1e-3 and trel < 2e-3 and rerr < 1e-5 and serr < 1e-6
           and abs(yu[-1] - D) < 1e-9 and abs(Lnum - Lu) < 1e-6)
    check(2, "tension and shape", ok2,
          f"chain horizontal tension {T0:.4f} vs w a {a:.4f}; link tension vs w y max rel {trel:.1e}; "
          f"radius of curvature vs normal length to the axis {rerr:.1e}; arc vs a sinh(x/a) {serr:.1e}; "
          f"unequal supports a = {au:.4f}, vertex at x {x0:.4f}, length {Lnum:.6f} vs {Lu}")

    # 3. tractrix as involute; rolling parabola focus
    xi = np.linspace(0, 4 * a, 200001)
    yi = a * np.cosh(xi / a)
    di = np.gradient(yi, xi)
    si = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xi), np.diff(yi)))])
    tx, ty = 1 / np.sqrt(1 + di ** 2), di / np.sqrt(1 + di ** 2)
    Px, Py = xi - si * tx, yi - si * ty
    dPx, dPy = np.gradient(Px, xi), np.gradient(Py, xi)
    sel = slice(2000, -2000)
    # tangent from P down to y = 0: length Py * |dP| / |dPy|
    tlen = Py[sel] * np.hypot(dPx[sel], dPy[sel]) / np.abs(dPy[sel])
    terr = np.max(np.abs(tlen - a)) / a
    f = 1.3
    us = np.linspace(-6, 6, 4001)
    sp = np.concatenate([[0], np.cumsum(np.hypot(np.diff(us), np.diff(us * us / (4 * f))))])
    sp -= np.interp(0.0, us, sp)
    FX, FY = [], []
    for u, sv in zip(us, sp):
        phi = math.atan(u / (2 * f))
        fv = rot(np.array([0.0, f]) - np.array([u, u * u / (4 * f)]), -phi)
        FX.append(sv + fv[0])
        FY.append(fv[1])
    FX, FY = np.array(FX), np.array(FY)
    ferr = np.max(np.abs(FY - f * np.cosh(FX / f))) / f
    check(3, "tractrix and rolling parabola", terr < 1e-3 and ferr < 1e-6 and Py[-1] < 0.05 * a and np.all(np.diff(Py[1:]) < 0),
          f"involute tangent length to the axis vs a: max rel {terr:.1e}, involute height at x = 4a "
          f"{Py[-1] / a:.4f} a (asymptote y = 0); rolled parabola focus vs f cosh(X/f): max rel {ferr:.1e}")

    # 4. square wheel on catenary bumps
    b = 1.0
    uend = math.asinh(1.0)
    uu = np.linspace(-uend, uend, 20001)

    def centre(aroad, u):
        xr, yr = aroad * u, -aroad * math.cosh(u)
        phi = -math.atan(math.sinh(u))
        sc = aroad * math.sinh(u)
        t = np.array([math.cos(phi), math.sin(phi)])
        n = np.array([-math.sin(phi), math.cos(phi)])
        return np.array([xr, yr]) - sc * t + b * n
    C = np.array([centre(b, u) for u in uu])
    cy_dev = np.ptp(C[:, 1])
    mono = np.all(np.diff(C[:, 0]) > 0)
    slope_end = math.sinh(uend)
    arc_end = b * math.sinh(uend)
    Cm = np.array([centre(1.2 * b, u) for u in np.linspace(-math.asinh(b / (1.2 * b)), math.asinh(b / (1.2 * b)), 2001)])
    bob_mis = np.ptp(Cm[:, 1])
    ang = np.linspace(-math.pi / 4, math.pi / 4, 2001)
    flat_c = b / np.cos(ang)          # centre height of a square pivoting on a flat road
    bob_flat = np.ptp(flat_c)
    ok4 = (cy_dev < 1e-12 and mono and abs(slope_end - 1) < 1e-12 and abs(arc_end - b) < 1e-12
           and abs(bob_flat - (math.sqrt(2) - 1) * b) < 1e-6 and bob_mis > 0.02)
    check(4, "square wheel", ok4,
          f"centre height range on catenary bumps {cy_dev:.1e} b, moving forward {'monotonically' if mono else 'not monotonically'}, "
          f"bump width {2 * b * uend:.4f} b per quarter turn; on flat road the centre rises {bob_flat:.4f} b; "
          f"on bumps 1.2x too wide it bobs {bob_mis:.4f} b")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    xx = np.linspace(-H / 2, H / 2, 400)
    axs[0].plot(xx, cat(xx), color="#f2b134", lw=1.6, label="catenary")
    axs[0].plot(xx, par(xx), color="#7a8cdc", lw=1.0, ls="--", label="parabola, same sag")
    xc, yc, *_ = discrete_chain(20, L, H)
    axs[0].plot(xc, yc, "o", color="#e86a5f", ms=3.5, label="20-link chain")
    axs[0].plot(xx, -cat(xx) + 0.6, color="#5ec2b7", lw=6, alpha=0.55, solid_capstyle="butt", label="inverted: arch")
    axs[0].set_aspect("equal")
    axs[0].legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8, loc="lower right")
    axs[0].set_title("hanging chain and its inverted arch", color="#dfe3ea", fontsize=12)
    xx2 = np.linspace(-3 * a, 3 * a, 400)
    axs[1].plot(xx2, a * np.cosh(xx2 / a), color="#f2b134", lw=1.4)
    axs[1].plot(Px, Py, color="#5ec2b7", lw=1.4)
    axs[1].plot(-Px, Py, color="#5ec2b7", lw=1.4)
    for j in (30000, 60000, 100000):
        axs[1].plot([xi[j], Px[j]], [yi[j], Py[j]], color="#e86a5f", lw=0.8)
    axs[1].set_ylim(-0.3, 3 * a)
    axs[1].set_aspect("equal")
    axs[1].set_title("involute of the catenary: tractrix", color="#dfe3ea", fontsize=12)
    # square wheel
    nb = 4
    for kb in range(nb):
        off = kb * 2 * b * uend
        axs[2].fill_between(uu * b + off, -b * np.cosh(uu) , -2.0, color="#2a3140")
        axs[2].plot(uu * b + off, -b * np.cosh(uu), color="#f2b134", lw=1.5)
    sq = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]], float) * b
    for kb, u in enumerate(np.linspace(0, 2 * 2 * uend, 5)):
        q = (u + uend) // (2 * uend)
        ul = u - q * 2 * uend
        c = centre(b, ul) + np.array([q * 2 * b * uend, 0])
        phi = -math.atan(math.sinh(ul)) - q * math.pi / 2
        pts = np.array([rot(p, phi) for p in sq]) + c
        axs[2].plot(pts[:, 0], pts[:, 1], color="#5ec2b7", lw=1.0, alpha=0.4 + 0.15 * kb)
        axs[2].plot(*c, "o", color="#e86a5f", ms=3)
    axs[2].axhline(0, color="#e86a5f", lw=0.6, ls=":")
    axs[2].set_aspect("equal")
    axs[2].set_title("square wheel on inverted catenaries", color="#dfe3ea", fontsize=12)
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
