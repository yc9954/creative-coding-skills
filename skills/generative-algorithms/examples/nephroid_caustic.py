"""Nephroid and the coffee-cup caustic: light reflected inside a circular
mirror bunches along a nephroid (parallel light) or a cardioid (a point
source on the rim). The caustics are found as envelopes of traced rays and
compared with rolled epicycloids, never typed in.

Epicycloids are built by rolling: a circle of radius a rolling outside a
fixed circle of radius k a (k = 2: nephroid, k = 1: cardioid).

Checks:
 1. rolling (k = 2) gives two cusps, length 24 a and area 12 pi a^2
    (general knowledge; the stored page lost its formulas)
 2. parallel light reflected off the inside of a circle of radius R: the
    envelope of the reflected rays lies on the rolled nephroid with
    a = R/4, cusp at R/2 (the paraxial focus); a ray-density image is
    brightest at that cusp
 3. a point source on the rim: the reflected rays envelop the rolled
    cardioid with a = R/3 (general knowledge); its cusp sits R/3 from the
    centre on the side away from the source (measured)
 4. the page's other two constructions: chords from each point to the one
    three times further along envelop a nephroid, and the nephroid's
    evolute (centres of curvature) is a nephroid half as large, turned
    90 deg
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


def roll(k, a, n=200000, phase=0.0):
    """point on a circle of radius a rolling outside a fixed circle of radius k a,
    starting at the contact point (angle phase)"""
    phi = np.linspace(0, 2 * math.pi, n, endpoint=False) + phase
    c = (k + 1) * a * np.column_stack([np.cos(phi), np.sin(phi)])
    spin = phi + k * phi + math.pi          # rolling without slip: arc k a phi on both circles
    return c + a * np.column_stack([np.cos(spin), np.sin(spin)])


def nearest(P, Q, chunk=400):
    out = np.empty(len(P))
    for i in range(0, len(P), chunk):
        d = np.linalg.norm(P[i:i + chunk, None, :] - Q[None, :, :], axis=2)
        out[i:i + chunk] = d.min(1)
    return out


def envelope(p, d):
    """intersection of consecutive lines p_i + s d_i"""
    out = []
    for i in range(len(p) - 1):
        M = np.array([d[i], -d[i + 1]]).T
        det = np.linalg.det(M)
        if abs(det) < 1e-14:
            continue
        s, _ = np.linalg.solve(M, p[i + 1] - p[i])
        out.append(p[i] + s * d[i])
    return np.array(out)


def reflect(P, u, R):
    n = P / R
    return u - 2 * np.sum(u * n, axis=1)[:, None] * n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="nephroid_caustic.png")
    args = ap.parse_args()
    t0 = time.time()

    # 1. rolled nephroid
    a = 1.0
    N = roll(2, a, 400000)
    v = np.hypot(*np.diff(np.vstack([N, N[:1]]), axis=0).T)
    cusps = int(np.sum((v < np.roll(v, 1)) & (v < np.roll(v, -1)) & (v < 0.05 * v.mean())))
    L = float(v.sum())
    A = 0.5 * abs(np.dot(N[:, 0], np.roll(N[:, 1], -1)) - np.dot(N[:, 1], np.roll(N[:, 0], -1)))
    check(1, "rolled nephroid", cusps == 2 and abs(L - 24 * a) < 1e-6 and abs(A - 12 * math.pi * a * a) < 1e-6,
          f"{cusps} cusps; length {L:.8f} (24a); area {A:.8f} (12 pi a^2 = {12 * math.pi:.8f})")

    # 2. parallel light in a cup of radius R, travelling +x, hitting the right half
    R = 1.0
    ang = np.linspace(-math.pi / 2 + 0.02, math.pi / 2 - 0.02, 4001)
    P = R * np.column_stack([np.cos(ang), np.sin(ang)])
    u = np.tile([1.0, 0.0], (len(P), 1))
    D = reflect(P, u, R)
    E = envelope(P, D)
    E = E[np.hypot(*E.T) < R]
    neph = roll(2, R / 4, 200000)
    gap_par = nearest(E[::4], neph)
    # ray density: sample points along reflected rays inside the cup
    rng = np.random.default_rng(5)
    ys = rng.uniform(-R, R, 200000)
    Ph = np.column_stack([np.sqrt(R * R - ys * ys), ys])
    Dh = reflect(Ph, np.tile([1.0, 0.0], (len(Ph), 1)), R)
    ss = rng.uniform(0, 2 * R, (len(Ph), 120))               # random steps avoid moire
    pts = (Ph[:, None, :] + ss[:, :, None] * Dh[:, None, :]).reshape(-1, 2)
    pts = pts[np.hypot(*pts.T) < R]
    H, xe, ye = np.histogram2d(pts[:, 0], pts[:, 1], bins=300, range=[[-R, R], [-R, R]])
    i, j = np.unravel_index(np.argmax(H), H.shape)
    bright = (0.5 * (xe[i] + xe[i + 1]), 0.5 * (ye[j] + ye[j + 1]))
    ok2 = np.max(gap_par) < 2e-3 and math.hypot(bright[0] - R / 2, bright[1]) < 0.03
    check(2, "coffee-cup caustic, parallel light", ok2,
          f"{len(E)} envelope points within {np.max(gap_par):.1e} of the rolled nephroid a = R/4; brightest pixel at "
          f"({bright[0]:.3f}, {bright[1]:.3f}), cusp R/2 = 0.5")

    # 3. point source on the rim at (-R, 0)
    S = np.array([-R, 0.0])
    ang2 = np.linspace(-math.pi + 0.05, math.pi - 0.05, 6001)
    P2 = R * np.column_stack([np.cos(ang2), np.sin(ang2)])
    u2 = P2 - S
    u2 /= np.linalg.norm(u2, axis=1)[:, None]
    D2 = reflect(P2, u2, R)
    E2 = envelope(P2, D2)
    E2 = E2[np.hypot(*E2.T) < R]
    card = roll(1, R / 3, 200000, phase=math.pi)            # fixed circle R/3, cusp on its rim toward the source
    gap_pt = nearest(E2[::4], card)
    sp_c = np.hypot(*np.diff(np.vstack([card, card[:1]]), axis=0).T)
    cusp_card = card[np.argmin(sp_c)]                         # the rolling point stops at the cusp
    check(3, "point source on the rim", np.max(gap_pt) < 2e-3 and math.hypot(cusp_card[0] - R / 3, cusp_card[1]) < 1e-3,
          f"{len(E2)} envelope points within {np.max(gap_pt):.1e} of the rolled cardioid a = R/3; cusp at ({cusp_card[0]:.3f}, {cusp_card[1]:.3f}), R/3 from the centre on the side away from the source")

    # 4. chord envelope and evolute
    th = np.linspace(0, 2 * math.pi, 6001)
    C1 = np.column_stack([np.cos(th), np.sin(th)])
    C3 = np.column_stack([np.cos(3 * th), np.sin(3 * th)])
    dch = C3 - C1
    ok_len = np.linalg.norm(dch, axis=1) > 1e-6
    Ec = envelope(C1[ok_len], dch[ok_len])
    Ec = Ec[np.hypot(*Ec.T) < 1.01]
    # fit: radii of a nephroid run from 2a (cusps) to 4a
    rr = np.hypot(*Ec.T)
    a_ch = rr.max() / 4
    ref = roll(2, a_ch, 20000)
    best = min(nearest(Ec[::30] @ np.array([[math.cos(r_), -math.sin(r_)], [math.sin(r_), math.cos(r_)]]), ref).max()
               for r_ in np.radians(np.arange(0, 180, 5)))   # best of 36 turns of the reference
    # evolute of the rolled nephroid
    Nd = roll(2, a, 100000)
    tpar = np.arange(len(Nd))
    dx, dy = np.gradient(Nd[:, 0]), np.gradient(Nd[:, 1])
    ddx, ddy = np.gradient(dx), np.gradient(dy)
    sp2 = dx * dx + dy * dy
    cr = dx * ddy - dy * ddx
    keep = np.abs(cr) > 1e-12
    keep[:5] = keep[-5:] = False
    # skip cusp neighbourhoods
    keep &= np.sqrt(sp2) > 0.2 * np.sqrt(sp2).max()
    cx = Nd[:, 0] - dy * sp2 / cr
    cy = Nd[:, 1] + dx * sp2 / cr
    Ev = np.column_stack([cx, cy])[keep]
    Ev_back = 2 * (Ev @ np.array([[0, 1], [-1, 0]]))           # undo half size and a 90 deg turn
    Ev_back2 = 2 * (Ev @ np.array([[0, -1], [1, 0]]))
    g_ev = min(nearest(Ev_back[::20], Nd).max(), nearest(Ev_back2[::20], Nd).max())
    ok4 = best < 2e-3 and abs(a_ch - 0.25) < 1e-3 and g_ev < 1e-3
    check(4, "chord envelope and evolute", ok4,
          f"chords k -> 3k envelope a nephroid with a = {a_ch:.4f} (radius 1 circle), gap {best:.1e}; evolute doubled and turned 90 deg "
          f"lies within {g_ev:.1e} of the nephroid")

    # 5. render
    bg = "#101318"
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.8), facecolor=bg)
    ax = axs[0]
    img = np.log1p(H.T)
    ax.imshow(img, origin="lower", extent=[-R, R, -R, R], cmap="inferno")
    ax.add_patch(plt.Circle((0, 0), R, fill=False, color="#9aa3b2", lw=1.2))
    ax.plot(neph[:, 0][neph[:, 0] > 0], neph[:, 1][neph[:, 0] > 0], ",", color="#5ec2b7", alpha=0.3)
    ax.set_aspect("equal"); ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.05, 1.05)
    ax.set_title("coffee cup: parallel light, nephroid", color="#dfe3ea", fontsize=12)
    ax = axs[1]
    ax.add_patch(plt.Circle((0, 0), R, fill=False, color="#9aa3b2", lw=1.2))
    for k in range(0, len(P2), 150):
        ax.plot([P2[k, 0], P2[k, 0] + 2 * D2[k, 0]], [P2[k, 1], P2[k, 1] + 2 * D2[k, 1]], color="#f2b134", lw=0.4, alpha=0.5)
    ax.plot(card[::50, 0], card[::50, 1], color="#5ec2b7", lw=1.5)
    ax.plot(*S, "o", color="#e86a5f", ms=6)
    ax.set_aspect("equal"); ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.05, 1.05)
    ax.set_title("source on the rim: cardioid", color="#dfe3ea", fontsize=12)
    ax = axs[2]
    ax.add_patch(plt.Circle((0, 0), 1, fill=False, color="#9aa3b2", lw=1.0))
    for k in range(0, len(th) - 1, 60):
        ax.plot([C1[k, 0], C3[k, 0]], [C1[k, 1], C3[k, 1]], color="#7a8cdc", lw=0.4, alpha=0.6)
    ax.plot(Ec[:, 0], Ec[:, 1], ".", color="#f2b134", ms=1, label="chord envelope (nephroid, a = 1/4)")
    Evr = (Ev / 4) @ np.array([[0, 1], [-1, 0]])            # the envelope is the rolled curve turned 90 deg
    ax.plot(Evr[::20, 0], Evr[::20, 1], ".", color="#e86a5f", ms=1, label="its evolute")
    ax.set_aspect("equal"); ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.05, 1.05)
    ax.legend(facecolor=bg, edgecolor="#4a5260", labelcolor="#dfe3ea", fontsize=8, loc="lower right")
    ax.set_title("chords k -> 3k and the evolute", color="#dfe3ea", fontsize=12)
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
