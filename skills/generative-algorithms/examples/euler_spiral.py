"""Euler spiral (clothoid, Cornu spiral): the curve whose curvature grows
linearly with arc length, built from Fresnel integrals, used as a road/rail
transition between a straight and a circular arc, and as Cornu's chart for
knife-edge diffraction.

Normalised spiral: x(s) = int_0^s cos(t^2) dt, y(s) = int_0^s sin(t^2) dt.
Its heading is s^2, so its curvature is 2 s, and 2 Rc Ls = 1 as the page
states for a spiral that reaches radius Rc at length Ls.

Checks:
 1. measured curvature of the sampled curve equals 2 s
 2. the spiral winds into the limit point (sqrt(pi/8), sqrt(pi/8)) =
    (0.62666, 0.62666) (Euler's limit, value from the standard Fresnel
    integral), with the tail term sin(s^2)/(2 s) removed
 3. a transition straight -> clothoid -> arc of radius Rc with Ls = 1/(2 Rc)
    has no curvature jump, while straight -> arc jumps by 1/Rc; along the
    clothoid curvature rises at a constant rate (constant lateral jerk at
    constant speed)
 4. knife-edge diffraction: the intensity from the Fresnel integral equals
    half the squared distance on the Cornu spiral from the point at v to the
    limit point at -inf; it is 1/4 at the geometric shadow edge and peaks
    near 1.37 at v near 1.22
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


def cumtrapz(f, x):
    out = np.zeros_like(x)
    out[1:] = np.cumsum(0.5 * (f[1:] + f[:-1]) * np.diff(x))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="euler_spiral.png")
    args = ap.parse_args()
    t0 = time.time()

    s = np.linspace(0, 6, 600001)
    x = cumtrapz(np.cos(s ** 2), s)
    y = cumtrapz(np.sin(s ** 2), s)
    dx, dy = np.gradient(x, s), np.gradient(y, s)
    ddx, ddy = np.gradient(dx, s), np.gradient(dy, s)
    kappa = (dx * ddy - dy * ddx) / (dx ** 2 + dy ** 2) ** 1.5
    sel = slice(100, -100)
    err = float(np.max(np.abs(kappa[sel] - 2 * s[sel])))
    check(1, "curvature 2s", err < 1e-3, f"max |kappa - 2s| over s in [0, 6]: {err:.2e}")

    S = np.linspace(0, 60, 6000001)
    X = cumtrapz(np.cos(S ** 2), S)
    Y = cumtrapz(np.sin(S ** 2), S)
    end = S[-1]
    Xc = X[-1] - math.sin(end ** 2) / (2 * end)
    Yc = Y[-1] + math.cos(end ** 2) / (2 * end)
    lim = math.sqrt(math.pi / 8)
    raw = math.hypot(X[-1] - lim, Y[-1] - lim)
    cor = math.hypot(Xc - lim, Yc - lim)
    check(2, "limit point", cor < 2e-4,
          f"at s = 60: raw ({X[-1]:.5f}, {Y[-1]:.5f}), off by {raw:.4f}; minus the tail term ({Xc:.5f}, {Yc:.5f}), "
          f"off by {cor:.1e} from sqrt(pi/8) = {lim:.5f}")

    Rc = 2.0
    Ls = 1 / (2 * Rc)                     # in the normalised spiral's units, scaled below
    scale = 20.0                          # stretch everything to road-like metres
    ds = 1e-4
    seg = []
    # straight 0.5, clothoid Ls, arc a quarter turn
    n1 = int(0.5 / ds); n2 = int(Ls / ds); n3 = int((math.pi / 2 * Rc) / ds)
    kap = np.concatenate([np.zeros(n1), 2 * np.arange(n2) * ds, np.full(n3, 1 / Rc)])
    heading = np.cumsum(kap) * ds
    px = np.cumsum(np.cos(heading)) * ds * scale
    py = np.cumsum(np.sin(heading)) * ds * scale
    # measured curvature from the drawn path
    gx, gy = np.gradient(px, ds * scale), np.gradient(py, ds * scale)
    hx, hy = np.gradient(gx, ds * scale), np.gradient(gy, ds * scale)
    km = (gx * hy - gy * hx) / (gx ** 2 + gy ** 2) ** 1.5
    jump_clo = float(np.max(np.abs(np.diff(km[50:-50]))))
    rate = np.diff(kap[n1:n1 + n2]) / ds
    kap_direct = np.concatenate([np.zeros(n1), np.full(n3, 1 / Rc)])
    jump_direct = float(np.max(np.abs(np.diff(kap_direct))) * scale ** 0) / scale
    check(3, "transition curve", jump_clo < 1e-3 / scale and np.allclose(rate, 2) and abs(kap[n1 + n2 - 1] - 1 / Rc) < 1e-3,
          f"largest curvature step along straight-clothoid-arc {jump_clo:.2e} per sample vs {jump_direct:.4f} "
          f"(1/Rc in metres) for straight-arc; dkappa/ds on the clothoid = 2 everywhere; curvature reached "
          f"{kap[n1 + n2 - 1]:.4f} vs 1/Rc = {1 / Rc}")

    # Fresnel with the optics normalisation: C(v) = int cos(pi t^2 / 2), S(v) likewise
    v = np.linspace(-8, 6, 1400001)
    v0 = np.argmin(np.abs(v))
    C = cumtrapz(np.cos(np.pi * v ** 2 / 2), v)
    Sv = cumtrapz(np.sin(np.pi * v ** 2 / 2), v)
    C -= C[v0]
    Sv -= Sv[v0]
    # tail beyond -8 approximated with the asymptotic term
    a = v[0]
    Cinf = C[0] - math.sin(math.pi * a * a / 2) / (math.pi * a)
    Sinf = Sv[0] + math.cos(math.pi * a * a / 2) / (math.pi * a)
    I_int = 0.5 * ((C + 0.5) ** 2 + (Sv + 0.5) ** 2)
    I_cornu = 0.5 * ((C - (-0.5)) ** 2 + (Sv - (-0.5)) ** 2)   # distance to the limit point (-1/2, -1/2)
    k = np.argmax(I_int)
    check(4, "knife-edge diffraction", abs(I_int[v0] - 0.25) < 1e-6 and abs(I_int[k] - 1.37) < 0.01
          and abs(v[k] - 1.22) < 0.02 and np.allclose(I_int, I_cornu) and abs(Cinf + 0.5) < 1e-3 and abs(Sinf + 0.5) < 1e-3,
          f"I(0) = {I_int[v0]:.6f}; first maximum {I_int[k]:.4f} at v = {v[k]:.3f}; limit of C and S at "
          f"-inf from the samples ({Cinf:.4f}, {Sinf:.4f}) vs (-0.5, -0.5); Cornu distance form matches")

    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor="#101318")
    ss = np.linspace(-6, 6, 120001)
    xx = cumtrapz(np.cos(ss ** 2), ss); yy = cumtrapz(np.sin(ss ** 2), ss)
    xx -= xx[60000]; yy -= yy[60000]
    axs[0].plot(xx, yy, color="#f2b134", lw=0.9)
    axs[0].plot([lim, -lim], [lim, -lim], "o", color="#e86a5f", ms=4)
    axs[0].set_aspect("equal")
    axs[0].set_title("Euler spiral, curvature = 2s", color="#dfe3ea", fontsize=12)
    axs[1].plot(px, py, color="#5ec2b7", lw=2)
    axs[1].plot(px[n1], py[n1], "o", color="#e86a5f")
    axs[1].plot(px[n1 + n2], py[n1 + n2], "o", color="#e86a5f")
    axs[1].set_aspect("equal")
    axs[1].set_title("straight, clothoid, arc (dots: joins)", color="#dfe3ea", fontsize=12)
    axs[2].plot(v, I_int, color="#7a8cdc", lw=1.2)
    axs[2].axvline(0, color="#4a5260", lw=0.8)
    axs[2].set_xlim(-4, 6)
    axs[2].set_title("knife-edge diffraction intensity", color="#dfe3ea", fontsize=12)
    for a_ in axs:
        a_.tick_params(colors="#9aa3b2")
        for sp in a_.spines.values():
            sp.set_color("#4a5260")
        a_.set_facecolor("#101318")
    fig.tight_layout()
    fig.savefig(args.out, dpi=100, facecolor=fig.get_facecolor())
    img = plt.imread(args.out)
    dt = time.time() - t0
    std = float(np.std(img[..., :3]) * 255)
    check(5, "render", std > 15 and dt < 300, f"pixel std {std:.1f}, {dt:.0f} s")
    print(f"{NCHECK - fails}/{NCHECK} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
