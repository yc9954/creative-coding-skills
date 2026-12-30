"""Lemniscate of Bernoulli: the figure-eight Cassini oval, met as an
inverted hyperbola, a member of the sinusoidal-spiral family, the path of a
Watt linkage, a slice of a torus, and the curve behind the lemniscate
constant.

Half-width a, foci (+-c, 0) with a = sqrt(2) c (general knowledge):
(x^2 + y^2)^2 = a^2 (x^2 - y^2), polar r^2 = a^2 cos(2 theta), and the
rational parametrisation x = a (t + t^3) / (1 + t^4), y = a (t - t^3) / (1 + t^4).

Checks:
 1. Cassini: along the curve the product of the distances to the foci is c^2,
    and the curve passes through the midpoint; the tangents there make
    +-45 deg with the focal line; the two loops enclose a^2 in total
 2. inverting the equilateral hyperbola x^2 - y^2 = 1 in the unit circle
    gives the lemniscate; the sinusoidal spirals r^n = cos(n theta) give the
    page's table: n = -2 equilateral hyperbola, -1 line, -1/2 parabola,
    1/2 cardioid, 1 circle, 2 lemniscate (each tested against its own
    equation)
 3. mechanisms and solids, found by numerical search: a crossed
    parallelogram (antiparallelogram) Watt linkage with ground g, coupler g
    and cranks g / sqrt(2) draws an exact lemniscate with its foci at the
    pivots (other crank lengths do not); the torus with tube radius r and
    centre radius 2r cut by a plane tangent to its inner equator gives a
    lemniscate with a = 2 sqrt(2) r (other proportions do not)
 4. the length of the whole curve, measured on the rational
    parametrisation, is 2 varpi a with varpi = pi / AGM(1, sqrt 2) =
    Gamma(1/4)^2 / (2 sqrt(2 pi)) = 2.62205755... (general knowledge)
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


def lem(a, t):
    d = 1 + t ** 4
    return a * (t + t ** 3) / d, a * (t - t ** 3) / d


def fit_lemniscate(x, y):
    """least-squares A in (x^2+y^2)^2 = A (x^2 - y^2), and the worst residual"""
    r2 = x * x + y * y
    q = x * x - y * y
    A = np.sum(r2 ** 2 * q) / np.sum(q * q)
    return A, np.max(np.abs(r2 ** 2 - A * q))


def watt(g, l, n=6000):
    """midpoints of the coupler of a crossed four-bar: pivots (+-g/2, 0),
    cranks l, coupler g, the branch that is not the parallelogram"""
    A, B = np.array([-g / 2, 0.0]), np.array([g / 2, 0.0])
    out = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        P = A + l * np.array([math.cos(t), math.sin(t)])
        d = np.linalg.norm(P - B)
        if d == 0 or d > l + g or d < abs(l - g):
            continue
        along = (l * l - g * g + d * d) / (2 * d)
        h = math.sqrt(max(l * l - along * along, 0.0))
        u = (P - B) / d
        nrm = np.array([-u[1], u[0]])
        for s in (1, -1):
            Q = B + along * u + s * h * nrm
            if np.linalg.norm(Q - (P + np.array([g, 0.0]))) > 1e-6:
                out.append(0.5 * (P + Q))
    return np.array(out)


def torus_slice(R, r, n=20001):
    xs = np.linspace(-(R + r), R + r, n)
    rho = np.hypot(xs, R - r)
    v = r * r - (rho - R) ** 2
    keep = v >= 0
    return xs[keep], np.sqrt(v[keep])


def agm(x, y):
    for _ in range(60):
        x, y = 0.5 * (x + y), math.sqrt(x * y)
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="lemniscate.png")
    args = ap.parse_args()
    t0 = time.time()

    # 1. Cassini product, tangents, area
    c = 1.0
    a = math.sqrt(2) * c
    u = np.linspace(-math.pi / 2, math.pi / 2, 2000001)[1:-1]
    x, y = lem(a, np.tan(u))
    prod = np.hypot(x - c, y) * np.hypot(x + c, y)
    perr = np.max(np.abs(prod - c * c))
    i0 = np.argmin(np.hypot(x, y))
    through = math.hypot(x[i0], y[i0])
    tt = 1e-4
    xa, ya = lem(a, np.array([tt]))
    tan_ang = math.degrees(math.atan2(ya[0], xa[0]))
    area_signed_each = 0.5 * np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])
    right = x > 0
    xr, yr = x[right], y[right]
    a_right = 0.5 * abs(np.sum(xr[:-1] * yr[1:] - xr[1:] * yr[:-1]))
    total = 2 * a_right
    check(1, "Cassini oval through the centre", perr < 1e-12 and through < 1e-5 and abs(tan_ang - 45) < 1e-3 and abs(total - a * a) < 1e-6,
          f"|PF1| |PF2| - c^2 max {perr:.1e}; passes {through:.1e} from the midpoint; tangent at the centre {tan_ang:.4f} deg; "
          f"two loops enclose {total:.8f} vs a^2 = {a * a:.8f} (signed sum {area_signed_each:.1e}, the loops wind opposite ways)")

    # 2. inversion of the hyperbola; sinusoidal spirals
    s = np.linspace(-3, 3, 20001)
    hx, hy = np.cosh(s), np.sinh(s)
    w = hx * hx + hy * hy
    ix, iy = hx / w, hy / w
    A_inv, res_inv = fit_lemniscate(ix, iy)
    fam = {}
    th = np.linspace(-0.7, 0.7, 4001)
    for n, test in [(-2, lambda X, Y: X * X - Y * Y - 1),
                    (-1, lambda X, Y: X - 1),
                    (-0.5, None),
                    (0.5, None), (1, lambda X, Y: X * X + Y * Y - X), (2, lambda X, Y: (X * X + Y * Y) ** 2 - (X * X - Y * Y))]:
        cs = np.cos(n * th)
        ok = cs > 1e-9
        r = cs[ok] ** (1.0 / n)
        X, Y = r * np.cos(th[ok]), r * np.sin(th[ok])
        if n == -0.5:
            # r = 1/cos^2(theta/2) = 2/(1 + cos theta): parabola y^2 = 4 (1 - x)
            val = Y * Y - 4 * (1 - X)
        elif n == 0.5:
            # r = cos^2(theta/2) = (1 + cos theta)/2: cardioid (x^2 + y^2 - x/2)^2 = (x^2 + y^2)/4
            val = (X * X + Y * Y - X / 2) ** 2 - (X * X + Y * Y) / 4
        else:
            val = test(X, Y)
        fam[n] = float(np.max(np.abs(val)))
    ok2 = abs(A_inv - 1) < 1e-12 and res_inv < 1e-12 and all(v < 1e-12 for v in fam.values())
    check(2, "inversion and the sinusoidal-spiral family", ok2,
          f"inverted x^2 - y^2 = 1: a^2 = {A_inv:.12f}, residual {res_inv:.1e}; r^n = cos(n theta) residuals "
          + ", ".join(f"n={k}: {v:.0e}" for k, v in fam.items())
          + " (hyperbola, line x = 1, parabola y^2 = 4(1 - x), cardioid, circle, lemniscate)")

    # 3. Watt linkage and torus slice
    g = 2.0
    W = watt(g, g / math.sqrt(2))
    A_w, res_w = fit_lemniscate(W[:, 0], W[:, 1])
    other = {l: fit_lemniscate(*watt(g, l).T)[1] for l in (1.2, 1.6)}
    foci_w = math.sqrt(A_w / 2)
    tx, tz = torus_slice(2.0, 1.0)
    A_t, res_t = fit_lemniscate(tx, tz)
    res_t3 = fit_lemniscate(*torus_slice(3.0, 1.0))[1]
    ok3 = (res_w < 1e-12 and abs(foci_w - g / 2) < 1e-12 and min(other.values()) > 0.05
           and res_t < 1e-12 and abs(math.sqrt(A_t) - 2 * math.sqrt(2)) < 1e-12 and res_t3 > 1.0)
    check(3, "Watt linkage and torus slice", ok3,
          f"antiparallelogram with cranks g/sqrt(2): residual {res_w:.1e}, foci at +-{foci_w:.12f} = the pivots; cranks 1.2 / 1.6: residual "
          f"{other[1.2]:.3f} / {other[1.6]:.3f}; torus (2r, r) slice: a = {math.sqrt(A_t):.12f} = 2 sqrt(2) r, residual {res_t:.1e}; torus (3r, r): {res_t3:.1f}")

    # 4. length and the lemniscate constant
    a1 = 1.0
    uu = np.linspace(-math.pi / 2, math.pi / 2, 4000001)
    lx, ly = lem(a1, np.tan(uu[1:-1]))
    lx = np.concatenate([[0.0], lx, [0.0]])
    ly = np.concatenate([[0.0], ly, [0.0]])
    L = float(np.sum(np.hypot(np.diff(lx), np.diff(ly))))
    varpi_agm = math.pi / agm(1.0, math.sqrt(2))
    varpi_gamma = math.gamma(0.25) ** 2 / (2 * math.sqrt(2 * math.pi))
    check(4, "length and the lemniscate constant", abs(L - 2 * varpi_agm) < 1e-9 and abs(varpi_agm - varpi_gamma) < 1e-13,
          f"length of r^2 = cos(2 theta): {L:.12f}; 2 varpi from the AGM {2 * varpi_agm:.12f}, from Gamma(1/4) {2 * varpi_gamma:.12f}")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    ax = axs[0]
    for k, (prod_c, col) in enumerate([(0.6, "#7a8cdc"), (0.85, "#7a8cdc"), (1.0, "#f2b134"), (1.2, "#5ec2b7"), (1.6, "#5ec2b7")]):
        xx, yy = np.meshgrid(np.linspace(-2, 2, 801), np.linspace(-1.3, 1.3, 521))
        Z = np.hypot(xx - c, yy) * np.hypot(xx + c, yy)
        ax.contour(xx, yy, Z, levels=[prod_c ** 2], colors=[col], linewidths=2.0 if prod_c == 1.0 else 1.0)
    ax.plot([-c, c], [0, 0], "o", color="#e86a5f", ms=4)
    ax.set_aspect("equal")
    ax.set_title("Cassini ovals; the lemniscate at product c^2", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    ax.plot(W[:, 0], W[:, 1], ".", color="#f2b134", ms=1.5)
    l = g / math.sqrt(2)
    for tcr in (0.6, 2.2):
        P = np.array([-g / 2 + l * math.cos(tcr), l * math.sin(tcr)])
        B = np.array([g / 2, 0.0]); d = np.linalg.norm(P - B)
        along = (l * l - g * g + d * d) / (2 * d); h = math.sqrt(max(l * l - along * along, 0))
        uvec = (P - B) / d; nv = np.array([-uvec[1], uvec[0]])
        for sgn in (1, -1):
            Q = B + along * uvec + sgn * h * nv
            if np.linalg.norm(Q - (P + np.array([g, 0]))) > 1e-6:
                break
        ax.plot([-g / 2, P[0], Q[0], g / 2], [0, P[1], Q[1], 0], "-o", color="#5ec2b7", lw=1.4, ms=3)
        ax.plot(*(0.5 * (P + Q)), "o", color="#e86a5f", ms=5)
    ax.plot([-g / 2, g / 2], [0, 0], color="#4a5260", lw=3)
    ax.set_aspect("equal"); ax.set_xlim(-2.2, 2.2); ax.set_ylim(-1.6, 1.6)
    ax.set_title("Watt antiparallelogram, cranks = ground / sqrt 2", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    th2 = np.linspace(0, 2 * math.pi, 300)
    for n, col in [(2, "#f2b134"), (1, "#5ec2b7"), (0.5, "#c58fd6"), (-1, "#7a8cdc")]:
        tt_ = np.linspace(-math.pi / (2 * abs(n)) + 1e-3, math.pi / (2 * abs(n)) - 1e-3, 2000) if n != 0.5 else np.linspace(-math.pi + 1e-3, math.pi - 1e-3, 2000)
        rr = np.cos(n * tt_) ** (1 / n)
        sel = np.isfinite(rr) & (np.abs(rr) < 3)
        ax.plot((rr * np.cos(tt_))[sel], (rr * np.sin(tt_))[sel], color=col, lw=1.5, label=f"n = {n}")
    ax.plot(ix[np.abs(iy) < 1], iy[np.abs(iy) < 1], ".", color="#e86a5f", ms=0.8, label="inverted hyperbola")
    ax.set_aspect("equal"); ax.set_xlim(-1.2, 1.6); ax.set_ylim(-1.2, 1.2)
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8, loc="lower left")
    ax.set_title("sinusoidal spirals r^n = cos(n theta)", color="#dfe3ea", fontsize=12)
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
