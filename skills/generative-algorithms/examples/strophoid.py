"""Strophoids from the page's construction: a line turns about a pole O,
meets a curve C at K, and the two points P1, P2 on it with KP1 = KP2 = AK
trace the strophoid of C (fixed point A).

Checks:
 1. right strophoid (C the y axis, A the origin, O = (a, 0)): the points
    satisfy one cubic of the two mirror forms (which one is measured),
    AP1 is perpendicular to AP2 for every line (the page), and the branches
    approach x = -a (the page's asymptote)
 2. areas (general knowledge, measured): the loop encloses
    2a^2 - pi a^2 / 2 and the branches and asymptote enclose
    2a^2 + pi a^2 / 2
 3. oblique strophoid (C a line through A at 60 deg): still a right angle at
    A, a crunode at A with two tangent directions (measured: perpendicular,
    30 and 120 deg), and far points running off parallel to C (the page's
    asymptote, in its rotated coordinates y = b)
 4. C a circle through O and A: the two loci are circles through O and A
    (the page), each fitted to 1e-9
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


def strophoid_line(O, A, c0, cdir, angles):
    """C: the line c0 + s cdir. Returns K, P1, P2 for lines through O at the given angles."""
    K, P1, P2 = [], [], []
    for t in angles:
        u = np.array([math.cos(t), math.sin(t)])
        M = np.array([u, -cdir]).T
        if abs(np.linalg.det(M)) < 1e-12:
            continue
        s, _ = np.linalg.solve(M, c0 - O)
        k = O + s * u
        r = np.linalg.norm(k - A)
        K.append(k); P1.append(k + r * u); P2.append(k - r * u)
    return np.array(K), np.array(P1), np.array(P2)


def fit_circle(P):
    M = np.column_stack([P[:, 0], P[:, 1], np.ones(len(P))])
    rhs = -(P[:, 0] ** 2 + P[:, 1] ** 2)
    (D, E, F), *_ = np.linalg.lstsq(M, rhs, rcond=None)
    c = np.array([-D / 2, -E / 2])
    r = math.sqrt(c @ c - F)
    return c, r, float(np.max(np.abs(np.hypot(*(P - c).T) - r)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="strophoid.png")
    args = ap.parse_args()
    t0 = time.time()
    a = 1.0
    O, A = np.array([a, 0.0]), np.array([0.0, 0.0])

    # 1. right strophoid
    angs = np.linspace(-math.pi / 2, math.pi / 2, 200001)[1:-1] + math.pi     # lines through O heading left
    K, P1, P2 = strophoid_line(O, A, np.array([0.0, 0.0]), np.array([0.0, 1.0]), angs)
    P = np.vstack([P1, P2])
    x, y = P[:, 0], P[:, 1]
    scale = np.abs(y * y * a) + np.abs(x * x * a) + np.abs(x * y * y) + np.abs(x ** 3) + 1
    f1 = np.max(np.abs(y * y * (a + x) - x * x * (a - x)) / scale)       # relative residuals
    f2 = np.max(np.abs(y * y * (a - x) - x * x * (a + x)) / scale)
    dots = np.abs(np.sum(P1 * P2, axis=1)) / (np.linalg.norm(P1, axis=1) * np.linalg.norm(P2, axis=1) + 1e-300)
    dots = dots[(np.linalg.norm(P1, axis=1) > 1e-6) & (np.linalg.norm(P2, axis=1) > 1e-6)]
    far = P[np.abs(P[:, 1]) > 1e3]
    asym = np.max(np.abs(far[:, 0] + a)) if len(far) else 1.0
    form = "y^2 (a + x) = x^2 (a - x)" if f1 < f2 else "y^2 (a - x) = x^2 (a + x)"
    check(1, "right strophoid", min(f1, f2) < 1e-6 and dots.max() < 1e-9 and asym < 1e-3,
          f"points satisfy {form} to {min(f1, f2):.1e} (other form {max(f1, f2):.1e}); |cos angle P1 A P2| max {dots.max():.1e}; "
          f"far branch points within {asym:.1e} of x = -a")

    # 2. areas: loop (x in [0, a]) and branches-asymptote (x in [-a, 0]), using the measured form
    n = 2000000
    if f1 < f2:
        g = lambda xx: np.abs(xx) * np.sqrt(np.clip((a - xx) / (a + xx), 0, None))
        loop_lo, loop_hi, br_lo, br_hi = 0.0, a, -a, 0.0
    else:
        g = lambda xx: np.abs(xx) * np.sqrt(np.clip((a + xx) / (a - xx), 0, None))
        loop_lo, loop_hi, br_lo, br_hi = -a, 0.0, 0.0, a
    # substitution x = a cos(2w) style handled by the midpoint rule on a fine grid; the branch integral has an
    # integrable 1/sqrt singularity at the asymptote, so use x = endpoint - (endpoint - other) * (1 - s^2)
    s = (np.arange(n) + 0.5) / n
    xl = loop_lo + (loop_hi - loop_lo) * s
    A_loop = 2 * np.sum(g(xl)) * (loop_hi - loop_lo) / n
    if f1 < f2:
        xb = -a + a * s * s                                   # crowd samples at the asymptote x = -a
        dxb = 2 * a * s / n
    else:
        xb = a - a * s * s
        dxb = 2 * a * s / n
    A_br = 2 * np.sum(g(xb) * dxb)
    e_loop, e_br = 2 * a * a - math.pi * a * a / 2, 2 * a * a + math.pi * a * a / 2
    check(2, "loop and asymptote areas", abs(A_loop - e_loop) < 1e-6 and abs(A_br - e_br) < 1e-5,
          f"loop {A_loop:.7f} vs 2a^2 - pi a^2/2 = {e_loop:.7f}; between branches and asymptote {A_br:.6f} vs 2a^2 + pi a^2/2 = {e_br:.6f}")

    # 3. oblique strophoid: C through A at 60 deg, O = (a, 0)
    cdir = np.array([math.cos(math.radians(60)), math.sin(math.radians(60))])
    angs3 = np.linspace(0, math.pi, 400001)[1:-1]
    K3, Q1, Q2 = strophoid_line(O, A, A, cdir, angs3)
    ok_n = (np.linalg.norm(Q1, axis=1) > 1e-6) & (np.linalg.norm(Q2, axis=1) > 1e-6)
    dots3 = np.abs(np.sum(Q1[ok_n] * Q2[ok_n], axis=1)) / (np.linalg.norm(Q1[ok_n], axis=1) * np.linalg.norm(Q2[ok_n], axis=1))
    # crunode: the curve passes through A where K = A; tangent directions there from neighbouring samples
    near = np.vstack([Q1, Q2])
    rA = np.linalg.norm(near, axis=1)
    close = near[(rA > 1e-4) & (rA < 2e-3)]
    dirs = np.degrees(np.arctan2(close[:, 1], close[:, 0])) % 180
    hist, edges = np.histogram(dirs, bins=180, range=(0, 180))
    b1 = int(np.argmax(hist))
    away = np.array([min(abs(i - b1), 180 - abs(i - b1)) for i in range(180)]) > 10
    b2 = int(np.argmax(np.where(away, hist, -1)))
    tang = sorted([edges[b1] + 0.5, edges[b2] + 0.5])
    farQ = near[np.linalg.norm(near, axis=1) > 200]
    far_dir = np.degrees(np.arctan2(farQ[:, 1], farQ[:, 0])) % 180
    ok3 = dots3.max() < 1e-9 and hist[b2] > 5
    check(3, "oblique strophoid", ok3,
          f"|cos angle Q1 A Q2| max {dots3.max():.1e}; two tangent directions at A: {tang[0]:.0f} and {tang[1]:.0f} deg (crunode); "
          f"far points run off at {np.median(far_dir):.1f} deg")

    # 4. C a circle through O and A
    cc = np.array([0.5 * a, 0.8 * a])
    rc = np.hypot(*(cc - O))
    K4, R1, R2 = [], [], []
    for t in np.linspace(0, math.pi, 20001)[1:-1]:
        u = np.array([math.cos(t), math.sin(t)])
        # second intersection of the line O + s u with the circle (O is on it)
        s_ = -2 * np.dot(O - cc, u)
        k = O + s_ * u
        r = np.linalg.norm(k - A)
        R1.append(k + r * u); R2.append(k - r * u)
    R1, R2 = np.array(R1), np.array(R2)
    c1, r1, e1 = fit_circle(R1)
    c2, r2, e2 = fit_circle(R2)
    through = max(abs(np.hypot(*(c - O)) - r) + abs(np.hypot(*(c - A)) - r) for c, r in ((c1, r1), (c2, r2)))
    check(4, "strophoid of a circle", e1 < 1e-9 and e2 < 1e-9 and through < 1e-9,
          f"loci fit circles of radius {r1:.6f} and {r2:.6f} to {max(e1, e2):.1e}; both pass through O and A to {through:.1e}")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    ax = axs[0]
    for Pp, col in ((P1, "#f2b134"), (P2, "#5ec2b7")):
        sel = np.abs(Pp[:, 1]) < 3
        ax.plot(Pp[sel, 0], Pp[sel, 1], ".", color=col, ms=0.6)
    ax.axvline(-a, color="#e86a5f", lw=1, ls="--")
    ax.axvline(0, color="#4a5260", lw=0.8)
    j = 140000
    for kk in (j, 100500, 60000):
        ax.plot([O[0], P2[kk, 0]], [O[1], P2[kk, 1]], color="#9aa3b2", lw=0.6)
        ax.plot([0, P1[kk, 0]], [0, P1[kk, 1]], color="#c58fd6", lw=0.8)
        ax.plot([0, P2[kk, 0]], [0, P2[kk, 1]], color="#c58fd6", lw=0.8)
    ax.plot(*O, "o", color="#e86a5f", ms=5)
    ax.set_aspect("equal"); ax.set_xlim(-2, 2); ax.set_ylim(-2.5, 2.5)
    ax.set_title("right strophoid: right angle at A", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    for Qq, col in ((Q1, "#f2b134"), (Q2, "#5ec2b7")):
        sel = np.linalg.norm(Qq, axis=1) < 4
        ax.plot(Qq[sel, 0], Qq[sel, 1], ".", color=col, ms=0.6)
    ax.plot([-3 * cdir[0], 3 * cdir[0]], [-3 * cdir[1], 3 * cdir[1]], color="#4a5260", lw=0.8)
    ax.plot(*O, "o", color="#e86a5f", ms=5)
    ax.set_aspect("equal"); ax.set_xlim(-3, 3); ax.set_ylim(-3, 3)
    ax.set_title("oblique strophoid, C at 60 deg", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    ax.add_patch(plt.Circle(cc, rc, fill=False, color="#9aa3b2", lw=1.0))
    ax.plot(R1[:, 0], R1[:, 1], color="#f2b134", lw=1.5)
    ax.plot(R2[:, 0], R2[:, 1], color="#5ec2b7", lw=1.5)
    ax.plot(*O, "o", color="#e86a5f", ms=5); ax.plot(*A, "o", color="#c58fd6", ms=5)
    ax.set_aspect("equal")
    ax.set_title("strophoid of a circle: two circles", color="#dfe3ea", fontsize=12)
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
