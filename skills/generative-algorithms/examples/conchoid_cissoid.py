"""Conchoid of Nicomedes and cissoid of Diocles: the two classical curves
that do what compass and straightedge cannot, trisect an angle and double
the cube, plus the cissoid's ties to the parabola.

Conchoid: pole O, base line x = a, length d: r = a sec(theta) +- d.
Cissoid (circle of radius a centred (a, 0), tangent line L: x = 2a, pole O):
for each ray from O, the distance to L minus the distance to the circle.

Checks:
 1. the cissoid three ways: the circle-and-tangent difference, the page's
    projection locus (P on L, Q its projection on the parallel through O,
    R the projection of Q onto OP), and the inverse of the parabola x = y^2
    in the unit circle (2a = 1) give the same curve; it satisfies
    y^2 (2a - x) = x^3 (general knowledge)
 2. the pedal of the parabola from its vertex is a cissoid (opening away from
    the parabola, its asymptote the directrix x = -c of x = y^2/(4c)), and the vertex of a
    congruent parabola rolling on it traces the cissoid doubled
 3. doubling the cube: the line from A = (2a, 0) to (0, 4a) meets the
    cissoid at R, and OR meets L at height 2a * 2^(1/3); this gives the two
    mean proportionals a/u = u/v = v/b with b = 2a; trisecting: the
    horizontal through P = (a, a tan(phi)) meets the conchoid with d = 2 OP
    at an angle phi / 3 from O, for many phi
 4. shapes: the inner conchoid branch passes through O twice (a loop) for
    d > a, once with a cusp for d = a, never for d < a; the area between
    the cissoid and its asymptote is 3 pi a^2, three times the circle
    (general knowledge, measured)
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


def cissoid_difference(a, th):
    """distance from O to L minus distance from O to the circle, along angle th"""
    to_line = 2 * a / np.cos(th)
    to_circle = 2 * a * np.cos(th)      # chord from O through the circle (O lies on it)
    r = to_line - to_circle
    return r * np.cos(th), r * np.sin(th)


def nearest_gap(P, Q):
    """max over P of the distance to the closest point of the dense polyline Q"""
    from numpy.lib.stride_tricks import sliding_window_view  # noqa: F401
    best = np.empty(len(P))
    for k in range(0, len(P), 500):
        d = np.linalg.norm(P[k:k + 500, None, :] - Q[None, :, :], axis=2)
        best[k:k + 500] = d.min(1)
    return best.max()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="conchoid_cissoid.png")
    args = ap.parse_args()
    t0 = time.time()

    # 1. cissoid three ways, 2a = 1
    a = 0.5
    th = np.linspace(-1.2, 1.2, 40001)
    D = np.column_stack(cissoid_difference(a, th))
    tt = np.tan(np.linspace(-1.2, 1.2, 3001))
    P = np.column_stack([np.full_like(tt, 2 * a), 2 * a * tt])
    Q = np.column_stack([np.zeros_like(tt), 2 * a * tt])
    u = P / np.linalg.norm(P, axis=1)[:, None]
    R = u * (Q * u).sum(1)[:, None]            # projection of Q onto line OP
    ys = np.linspace(-2.5, 2.5, 3001)
    ys = ys[np.abs(ys) > 0.2]
    par = np.column_stack([ys * ys, ys])
    inv = par / (par ** 2).sum(1)[:, None]     # inversion in the unit circle
    g_proj = nearest_gap(R[np.abs(R[:, 1]) < 3], D)
    inv = inv[np.abs(inv[:, 1]) < 2.0]         # keep the part the sampled difference curve covers
    g_inv = nearest_gap(inv, D)
    implicit = np.max(np.abs(D[:, 1] ** 2 * (2 * a - D[:, 0]) - D[:, 0] ** 3))
    check(1, "cissoid three ways", g_proj < 1e-3 and g_inv < 1e-3 and implicit < 1e-12,
          f"projection locus within {g_proj:.1e} of the difference curve, inverted parabola within {g_inv:.1e}; "
          f"y^2 (2a - x) - x^3 max {implicit:.1e}")

    # 2. pedal of the parabola x = y^2 / (4 c) from its vertex; rolling parabola
    c = 0.25
    s = np.linspace(-3, 3, 4001)
    s = s[np.abs(s) > 0.05]
    pts = np.column_stack([s * s / (4 * c), s])
    tan = np.column_stack([s / (2 * c), np.ones_like(s)])
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    foot = pts - tan * (pts * tan).sum(1)[:, None]          # foot of the perpendicular from O
    refl = 2 * foot                                          # vertex of the mirrored copy after rolling
    # the pedal is a cissoid with 2a' = 4c ... find a' by fitting x^3 = y^2 (2a' - x)
    two_a = np.median(foot[:, 0] + foot[:, 0] ** 3 / foot[:, 1] ** 2)
    pedal_res = np.max(np.abs(foot[:, 1] ** 2 * (two_a - foot[:, 0]) - foot[:, 0] ** 3))
    roll_res = np.max(np.abs(refl[:, 1] ** 2 * (2 * two_a - refl[:, 0]) - refl[:, 0] ** 3))
    # direct rolling check: the mirrored parabola placed by matching arc length meets the fixed one tangentially
    def arclen(v):
        return 0.5 * (v * np.sqrt(1 + (v / (2 * c)) ** 2) + 2 * c * np.arcsinh(v / (2 * c)))
    k = len(s) // 3
    v0 = s[k]
    # mirrored parabola x = -y^2/(4c), point at the same arc length (opposite side) mapped onto the contact
    p_fix, t_fix = pts[k], tan[k]
    q_mov = np.array([-v0 * v0 / (4 * c), v0])
    t_mov = np.array([-v0 / (2 * c), 1.0]); t_mov /= np.linalg.norm(t_mov)
    ang = math.atan2(t_fix[1], t_fix[0]) - math.atan2(t_mov[1], t_mov[0])
    Rm = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    vertex_mov = p_fix + Rm @ (np.zeros(2) - q_mov)
    roll_direct = np.linalg.norm(vertex_mov - refl[k])
    check(2, "pedal and rolling parabola", abs(two_a + c) < 1e-9 and pedal_res < 1e-9 and roll_res < 1e-9 and roll_direct < 1e-9,
          f"pedal of x = y^2/(4c) from the vertex is a cissoid opening the other way, asymptote x = {two_a:.9f}, the directrix x = -c, residual {pedal_res:.1e}; "
          f"rolling vertex on the cissoid with 2a = {2 * two_a:.3f}, residual {roll_res:.1e}, placed by rigid motion within {roll_direct:.1e}")

    # 3. doubling the cube, trisection
    a = 1.0
    f = lambda x: math.sqrt(x ** 3 / (2 * a - x)) - 2 * (2 * a - x)    # cissoid upper branch vs line from A to (0, 4a)
    xr = bisect(f, 1e-9, 2 * a - 1e-12)
    yr = math.sqrt(xr ** 3 / (2 * a - xr))
    h = 2 * a * yr / xr
    cube = h / (2 * a)
    u_ = a * cube
    v_ = u_ * u_ / a
    b_ = 2 * a
    trisect_err = 0.0
    for phi in np.radians(np.linspace(5, 85, 33)):
        Py = a * math.tan(phi)
        d = 2 * math.hypot(a, Py)
        g = lambda t: (a / math.cos(t) + d) * math.sin(t) - Py
        tq = bisect(g, 1e-12, phi)
        trisect_err = max(trisect_err, abs(tq - phi / 3))
    check(3, "cube doubling and trisection",
          abs(cube - 2 ** (1 / 3)) < 1e-12 and abs(a / u_ - u_ / v_) < 1e-12 and abs(u_ / v_ - v_ / b_) < 1e-12 and trisect_err < 1e-12,
          f"OR meets L at {h:.12f} = 2a x {cube:.12f} (cube root of 2 = {2 ** (1 / 3):.12f}); a/u = {a / u_:.9f}, u/v = {u_ / v_:.9f}, "
          f"v/b = {v_ / b_:.9f}; conchoid trisection on 33 angles 5..85 deg: max error {trisect_err:.1e} rad")

    # 4. conchoid shapes and cissoid area
    a = 1.0
    thc = np.linspace(-1.5, 1.5, 300001)
    shapes = {}
    for d in (0.6, 1.0, 1.6):
        r = a / np.cos(thc) - d
        zeros = int(np.sum(np.diff((r < 0).astype(int)) != 0))   # crossings through O
        rmin = np.min(np.abs(r))
        shapes[d] = (zeros, rmin)
    # area: x = 2a sin^2 w, |y| = sqrt(x^3/(2a-x)), dx = 4a sin w cos w dw
    nw = 2000000
    w = (np.arange(nw) + 0.5) * (math.pi / 2) / nw          # midpoint rule, avoids the asymptote itself
    x = 2 * a * np.sin(w) ** 2
    y = np.sqrt(x ** 3 / (2 * a - x))
    integrand = 2 * y * 4 * a * np.sin(w) * np.cos(w)
    area = float(np.sum(integrand) * (math.pi / 2) / nw)
    ok4 = (shapes[1.6][0] == 2 and shapes[0.6][0] == 0 and shapes[0.6][1] > 0.39 and shapes[1.0][0] == 0
           and shapes[1.0][1] < 1e-9 and abs(area - 3 * math.pi * a * a) < 1e-6)
    check(4, "shapes and area", ok4,
          f"inner branch zeros: d = 1.6 a -> {shapes[1.6][0]} (loop), d = a -> no crossing, touches O at min |r| {shapes[1.0][1]:.1e} (cusp), "
          f"d = 0.6 a -> {shapes[0.6][0]} (stays {shapes[0.6][1]:.2f} away); cissoid-asymptote area {area:.8f} vs 3 pi a^2 {3 * math.pi:.8f}")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    ax = axs[0]
    cols = {0.6: "#7a8cdc", 1.0: "#5ec2b7", 1.6: "#f2b134"}
    thp = np.linspace(-1.45, 1.45, 4000)
    for d, col in cols.items():
        for sgn in (1, -1):
            r = a / np.cos(thp) + sgn * d
            ax.plot(r * np.cos(thp), r * np.sin(thp), color=col, lw=1.3, label=f"d = {d} a" if sgn == 1 else None)
    ax.axvline(a, color="#4a5260", lw=0.8)
    phi = math.radians(60)
    Py = a * math.tan(phi); d = 2 * math.hypot(a, Py)
    tq = bisect(lambda t: (a / math.cos(t) + d) * math.sin(t) - Py, 1e-12, phi)
    rq = a / math.cos(tq) + d
    ax.plot([0, a], [0, Py], color="#e86a5f", lw=1.0)
    ax.plot([a, rq * math.cos(tq)], [Py, Py], color="#e86a5f", lw=0.8, ls="--")
    ax.plot([0, rq * math.cos(tq)], [0, rq * math.sin(tq)], color="#e86a5f", lw=1.0)
    ax.set_xlim(-1.5, 6); ax.set_ylim(-4, 4); ax.set_aspect("equal")
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8, loc="lower right")
    ax.set_title("conchoids; 60 deg trisected to 20 deg", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    thd = np.linspace(-1.25, 1.25, 3000)
    cx, cy = cissoid_difference(1.0, thd)
    ax.plot(cx, cy, color="#f2b134", lw=1.6)
    ax.add_patch(plt.Circle((1, 0), 1, fill=False, color="#9aa3b2", lw=0.8))
    ax.axvline(2, color="#4a5260", lw=0.8)
    ax.plot([2, 0], [0, 4], color="#5ec2b7", lw=0.9)
    ax.plot([0, 2], [0, h], color="#e86a5f", lw=1.0)
    ax.plot([xr], [yr], "o", color="#e86a5f", ms=4)
    ax.text(2.05, h, "2 x cube root of 2", color="#dfe3ea", fontsize=9, va="center")
    ax.set_xlim(-0.3, 3.4); ax.set_ylim(-3, 4.2); ax.set_aspect("equal")
    ax.set_title("cissoid of Diocles doubles the cube", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    sp = np.linspace(-1.6, 1.6, 400)
    ax.plot(sp * sp, sp, color="#7a8cdc", lw=1.2, label="parabola x = y^2")
    sel = np.abs(foot[:, 1]) < 1.5
    ax.plot(foot[sel, 0], foot[sel, 1], color="#f2b134", lw=1.6, label="pedal from the vertex")
    sel2 = np.abs(refl[:, 1]) < 2.2
    ax.plot(refl[sel2, 0], refl[sel2, 1], color="#5ec2b7", lw=1.2, label="rolling vertex (doubled)")
    for kk in (len(s) // 2 + 300, len(s) // 2 + 700):
        ax.plot([0, foot[kk, 0]], [0, foot[kk, 1]], color="#e86a5f", lw=0.7)
        ax.plot([pts[kk, 0] - 2 * tan[kk, 0], pts[kk, 0] + 2 * tan[kk, 0]], [pts[kk, 1] - 2 * tan[kk, 1], pts[kk, 1] + 2 * tan[kk, 1]], color="#4a5260", lw=0.6)
    ax.set_xlim(-0.75, 1.6); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal")
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8, loc="lower right")
    ax.set_title("cissoid as the parabola's pedal", color="#dfe3ea", fontsize=12)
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
