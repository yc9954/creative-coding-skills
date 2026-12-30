"""Witch of Agnesi: built with the page's ruler-and-circle construction,
then measured: area, volume, curvature, inflections, the largest rectangle,
and its second life as the Cauchy density and Runge's function.

Circle of radius a on diameter OM (O at the origin, M = (0, 2a)); for A on
the circle, N is where OA meets the tangent at M (y = 2a); P takes its x
from N and its y from A. The closed form y = 8 a^3 / (x^2 + 4 a^2) is
general knowledge, used only to compare.

Checks:
 1. construction: points P lie on 8a^3/(x^2 + 4a^2); |curvature| is
    largest at the vertex, where it equals 1/a (the defining circle is
    the osculating circle); the signed curvature has two more, weaker
    peaks in the tails, so the page's "only point of extreme curvature" is
    not reproduced; two inflection points at x = +-2a/sqrt(3),
    height 3/4 of the vertex (general knowledge)
 2. the area to the asymptote is 4 times the circle (page) and the solid of
    revolution about the asymptote is twice the torus swept by the circle
    (page)
 3. the largest rectangle between curve and asymptote has height a and
    width 4a (page); interpolating 1/(1 + x^2) on [-5, 5] at equal spacing
    diverges as the degree grows while Chebyshev nodes converge (Runge)
 4. Cauchy: the hitting point of a ray at a uniform random angle from
    (0, 1) on the x axis follows the scaled witch; the running mean of
    Cauchy draws never settles (no expected value, so no centroid x) while
    the median does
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


def construct(a, angles):
    """angles: direction of OA measured from OM (the +y axis), in (-pi/2, pi/2)"""
    out = []
    for th in angles:
        d = np.array([math.sin(th), math.cos(th)])          # unit direction of OA
        A = 2 * a * math.cos(th) * d                         # chord from O through the circle (O on it)
        N = d * (2 * a / d[1])                               # on y = 2a
        out.append((N[0], A[1]))
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="witch_of_agnesi.png")
    args = ap.parse_args()
    t0 = time.time()
    a = 1.0
    f = lambda x: 8 * a ** 3 / (x * x + 4 * a * a)

    # 1. construction, curvature, inflections
    th = np.linspace(-1.45, 1.45, 200001)
    P = construct(a, th)
    gap = np.max(np.abs(P[:, 1] - f(P[:, 0])))
    x, y = P[:, 0], P[:, 1]
    dx, dy = np.gradient(x, th, edge_order=2), np.gradient(y, th, edge_order=2)
    ddx, ddy = np.gradient(dx, th, edge_order=2), np.gradient(dy, th, edge_order=2)
    kappa = (dx * ddy - dy * ddx) / (dx * dx + dy * dy) ** 1.5
    inner = slice(100, -100)
    k_abs = np.abs(kappa[inner])
    i0 = np.argmax(k_abs)
    k_vertex = k_abs[i0]
    xk = x[inner]
    # extrema of the signed curvature, numerical jitter merged by position
    ks = kappa[inner]
    dk = np.diff(ks)
    ext = np.where(np.sign(dk[1:]) != np.sign(dk[:-1]))[0] + 1
    clusters = []
    for j in ext:
        if clusters and abs(xk[j] - clusters[-1][-1]) < 0.05:
            clusters[-1].append(xk[j])
        else:
            clusters.append([xk[j]])
    ext_x = [float(np.mean(c_)) for c_ in clusters]
    bump = [float(np.interp(xe, xk, ks) if np.all(np.diff(xk) > 0) else ks[np.argmin(np.abs(xk - xe))]) for xe in ext_x]
    zeros = np.where(np.sign(kappa[inner][1:]) != np.sign(kappa[inner][:-1]))[0]
    xi = np.sort(xk[zeros])
    yi = f(xi)
    ok1 = (gap < 1e-12 and abs(k_vertex - 1 / a) < 1e-4 and abs(xk[i0]) < 1e-3 and len(ext_x) == 3 and abs(ext_x[1]) < 1e-3
           and len(xi) == 2 and np.allclose(np.abs(xi), 2 * a / math.sqrt(3), atol=1e-3) and np.allclose(yi / (2 * a), 0.75, atol=1e-3))
    check(1, "construction, curvature, inflections", ok1,
          f"constructed points vs 8a^3/(x^2+4a^2) max {gap:.1e}; largest |curvature| {k_vertex:.6f} at x = {xk[i0]:.1e} (1/a); signed curvature also "
          f"peaks at x = {ext_x[0]:.3f}, {ext_x[2]:.3f} with {bump[0]:.4f} (so the vertex is not the only extreme); inflections at x = {xi[0]:.4f}, {xi[1]:.4f} (+-2a/sqrt 3 = {2 / math.sqrt(3):.4f}), height {yi[0] / (2 * a):.4f} of the vertex")

    # 2. area and volume (substitute x = 2a tan u, u in (-pi/2, pi/2), midpoint rule)
    n = 2000000
    u = (np.arange(n) + 0.5) / n * math.pi - math.pi / 2
    xx = 2 * a * np.tan(u)
    dxdu = 2 * a / np.cos(u) ** 2
    du = math.pi / n
    A_w = float(np.sum(f(xx) * dxdu) * du)
    V_w = float(np.sum(math.pi * f(xx) ** 2 * dxdu) * du)
    A_c = math.pi * a * a
    # torus: the circle (centre (0, a), radius a) revolved about y = 0, measured by Pappus-free slicing
    zz = (np.arange(n) + 0.5) / n * 2 * a - a                # horizontal coordinate across the circle
    half = np.sqrt(np.maximum(a * a - zz * zz, 0))
    V_t = float(np.sum(math.pi * ((a + half) ** 2 - (a - half) ** 2)) * (2 * a / n))
    check(2, "area and volume", abs(A_w / A_c - 4) < 1e-6 and abs(V_w / V_t - 2) < 1e-6,
          f"area {A_w:.7f} = {A_w / A_c:.6f} x circle; solid about the asymptote {V_w:.6f} = {V_w / V_t:.6f} x torus {V_t:.6f}")

    # 3. largest rectangle; Runge
    xs = np.linspace(0, 10, 2000001)
    areas = 2 * xs * f(xs)
    j = np.argmax(areas)
    rect_w, rect_h = 2 * xs[j], f(xs[j])
    runge = lambda t: 1 / (1 + t * t)
    tt = np.linspace(-5, 5, 4001)
    err_eq, err_ch = {}, {}
    for deg in (6, 10, 16, 20):
        xe = np.linspace(-5, 5, deg + 1)
        xc = 5 * np.cos((2 * np.arange(deg + 1) + 1) * math.pi / (2 * deg + 2))
        for nodes, store in ((xe, err_eq), (xc, err_ch)):
            c = np.polynomial.chebyshev.Chebyshev.fit(nodes, runge(nodes), deg, domain=[-5, 5])
            store[deg] = float(np.max(np.abs(c(tt) - runge(tt))))
    ok3 = (abs(rect_h - a) < 1e-5 and abs(rect_w - 4 * a) < 1e-4 and err_eq[20] > 10 * err_eq[6] and err_ch[20] < err_ch[6] / 5)
    check(3, "largest rectangle and Runge", ok3,
          f"best rectangle {rect_w:.5f} x {rect_h:.5f} (4a x a); equally spaced interpolation error "
          + ", ".join(f"deg {d}: {e:.2f}" for d, e in err_eq.items()) + "; Chebyshev nodes "
          + ", ".join(f"{e:.3f}" for e in err_ch.values()))

    # 4. Cauchy
    rng = np.random.default_rng(3)
    ang = rng.uniform(-math.pi / 2, math.pi / 2, 1000000)
    hits = np.tan(ang)                                       # ray from (0, 1) to the x axis
    bins = np.linspace(-6, 6, 121)
    hist, edges = np.histogram(hits, bins=bins)
    mid = 0.5 * (edges[1:] + edges[:-1])
    dens = hist / (len(hits) * np.diff(edges))
    witch_pdf = 1 / (math.pi * (1 + mid * mid))              # the witch with a = 1/2 scaled by 1/pi
    hist_err = np.max(np.abs(dens - witch_pdf))
    c_draws = rng.standard_cauchy(10 ** 6)
    g_draws = rng.standard_normal(10 ** 6)
    def late_spread(z):
        m = np.cumsum(z) / np.arange(1, len(z) + 1)
        return float(np.ptp(m[len(z) // 2:]))
    spread_c, spread_g = late_spread(c_draws), late_spread(g_draws)
    med = float(np.median(c_draws))
    ok4 = hist_err < 0.004 and spread_c > 100 * spread_g and abs(med) < 0.01
    check(4, "Cauchy distribution", ok4,
          f"ray hits vs witch density max gap {hist_err:.4f}; running mean over the last 500k Cauchy draws wanders {spread_c:.3f} "
          f"vs {spread_g:.5f} for Gaussian draws; median {med:.4f}")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg, gridspec_kw={"width_ratios": [1.5, 1, 1]})
    ax = axs[0]
    xp = np.linspace(-6, 6, 1000)
    ax.plot(xp, f(xp), color="#f2b134", lw=2)
    ax.add_patch(plt.Circle((0, a), a, fill=False, color="#9aa3b2", lw=1))
    ax.axhline(2 * a, color="#4a5260", lw=0.8)
    for thd in (0.5, 0.9):
        d = np.array([math.sin(thd), math.cos(thd)])
        A = 2 * a * math.cos(thd) * d
        N = d * (2 * a / d[1])
        ax.plot([0, N[0]], [0, N[1]], color="#5ec2b7", lw=0.9)
        ax.plot([A[0], N[0]], [A[1], A[1]], color="#e86a5f", lw=0.9, ls="--")
        ax.plot([N[0], N[0]], [N[1], A[1]], color="#e86a5f", lw=0.9, ls="--")
        ax.plot(N[0], A[1], "o", color="#e86a5f", ms=4)
    ax.add_patch(plt.Rectangle((-2 * a, 0), 4 * a, a, fill=False, color="#7a8cdc", lw=1.0))
    ax.plot(np.sort(np.abs(xi)) * [-1, 1], yi, "s", color="#c58fd6", ms=5)
    ax.set_aspect("equal"); ax.set_xlim(-3.6, 3.6); ax.set_ylim(-0.2, 2.4)
    ax.set_title("construction, inflections, largest rectangle", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    ax.bar(mid, dens, width=0.1, color="#5ec2b7", alpha=0.6, label="ray hits, 1M draws")
    ax.plot(mid, witch_pdf, color="#f2b134", lw=2, label="scaled witch")
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8)
    ax.set_title("the Cauchy density is a witch", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    xe = np.linspace(-5, 5, 17)
    c = np.polynomial.chebyshev.Chebyshev.fit(xe, runge(xe), 16, domain=[-5, 5])
    xc = 5 * np.cos((2 * np.arange(17) + 1) * math.pi / 34)
    c2 = np.polynomial.chebyshev.Chebyshev.fit(xc, runge(xc), 16, domain=[-5, 5])
    ax.plot(tt, runge(tt), color="#f2b134", lw=2, label="1/(1+x^2)")
    ax.plot(tt, c(tt), color="#e86a5f", lw=1.2, label="degree 16, equal spacing")
    ax.plot(tt, c2(tt), color="#5ec2b7", lw=1.2, ls="--", label="degree 16, Chebyshev nodes")
    ax.set_ylim(-1.5, 2.5)
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8, loc="upper center")
    ax.set_title("Runge's phenomenon on [-5, 5]", color="#dfe3ea", fontsize=12)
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
