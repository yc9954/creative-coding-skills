"""Water caustics: the bright net of light on a pool floor, from sunlight refracted by a wavy surface.

Each point of the surface sends one refracted ray (Snell's law) down to the floor; the floor's brightness is how
much the surface patch shrinks on the way (intensity ~ original area / landed area). Two ways to get it:
  photons  - shoot one ray per surface sample and histogram the landing points (noisy unless you shoot a lot);
  mesh     - treat the surface grid as a light mesh, move every vertex to its landing point and give each triangle
             its flux spread over the landed triangle (Evan Wallace's WebGL caustics: brightness = old area / new
             area). Far fewer samples resolve the sharp lines.
Where the landed mesh folds over (signed area changes sign) the light has passed a focus: bright fold lines.
For a gentle crest of curvature a k^2, light from overhead focuses at depth f = n / ((n - 1) a k^2) below it.

Own numpy code. python3 water_caustics.py --out water_caustics.png   (render + 10 checks, exit 1 on failure)
"""
import argparse, sys, time
import numpy as np

N_WATER = 1.333


def refract(d, nrm, eta):
    """Refract unit directions d through unit normals nrm (pointing back toward the incoming side), eta = n1/n2."""
    c = -(d * nrm).sum(-1, keepdims=True)
    k = 1 - eta ** 2 * (1 - c ** 2)
    return eta * d + (eta * c - np.sqrt(k)) * nrm


class Sea:
    """Periodic height field: sum of cosines with wavevectors on the lattice 2 pi (m, n) / L."""

    def __init__(self, L, waves):
        self.L = L
        self.w = waves            # list of (kx, ky, amp, phase)

    def h(self, x, y):
        return sum((a * np.cos(kx * x + ky * y + p) for kx, ky, a, p in self.w), np.zeros(np.shape(x)))

    def grad(self, x, y):
        z = np.zeros(np.shape(x))
        gx = -sum((a * kx * np.sin(kx * x + ky * y + p) for kx, ky, a, p in self.w), z)
        gy = -sum((a * ky * np.sin(kx * x + ky * y + p) for kx, ky, a, p in self.w), z)
        return gx, gy


def land(sea, x, y, depth, sun=(0.0, 0.0, -1.0), n=N_WATER):
    """Landing point on the floor z = -depth of the ray that enters the surface at (x, y)."""
    gx, gy = sea.grad(x, y)
    nrm = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    d = np.broadcast_to(np.asarray(sun, float) / np.linalg.norm(sun), nrm.shape)
    t = refract(d, nrm, 1.0 / n)
    s = (sea.h(x, y) + depth) / (-t[..., 2])
    return x + s * t[..., 0], y + s * t[..., 1], t


def deposit(px, py, w, L, bins):
    ix = np.floor(np.mod(px, L) / L * bins).astype(int) % bins
    iy = np.floor(np.mod(py, L) / L * bins).astype(int) % bins
    img = np.bincount((iy * bins + ix).ravel(), weights=np.broadcast_to(w, px.shape).ravel(), minlength=bins * bins)
    return img.reshape(bins, bins) / (L / bins) ** 2      # flux per floor area (incoming flux per area = 1)


def photons(sea, depth, N, bins, sun=(0, 0, -1), jitter=None):
    L = sea.L
    g = (np.arange(N) + 0.5) * L / N
    x, y = np.meshgrid(g, g)
    if jitter is not None:
        x = x + (jitter.random(x.shape) - 0.5) * L / N; y = y + (jitter.random(y.shape) - 0.5) * L / N
    px, py, _ = land(sea, x, y, depth, sun)
    return deposit(px, py, (L / N) ** 2, L, bins)


def sub_points(m):
    """Centroids of the m^2 equal sub-triangles of the unit triangle, as (u, v) barycentric weights."""
    pts = [((i + 1 / 3) / m, (j + 1 / 3) / m) for i in range(m) for j in range(m - i)]
    pts += [((i + 2 / 3) / m, (j + 2 / 3) / m) for i in range(m - 1) for j in range(m - 1 - i)]
    return np.array(pts)


def mesh(sea, depth, N, bins, m=6, sun=(0, 0, -1)):
    """Area-ratio caustics: move the grid's vertices to the floor, spread each triangle's flux over its landed shape."""
    L = sea.L
    g = np.arange(N + 1) * L / N
    x, y = np.meshgrid(g, g)
    px, py, _ = land(sea, x, y, depth, sun)
    P = np.stack([px, py], -1)
    a, b, c, d = P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]
    tris = [(a, b, c), (a, c, d)]
    uv = sub_points(m)
    A0 = 0.5 * (L / N) ** 2
    out = np.zeros((bins, bins)); signed = []
    for p0, p1, p2 in tris:
        e1, e2 = p1 - p0, p2 - p0
        signed.append(0.5 * (e1[..., 0] * e2[..., 1] - e1[..., 1] * e2[..., 0]))
        pts = p0[..., None, :] + uv[:, 0, None] * e1[..., None, :] + uv[:, 1, None] * e2[..., None, :]
        out += deposit(pts[..., 0], pts[..., 1], A0 / len(uv), L, bins)
    return out, np.concatenate([s.ravel() for s in signed]) / A0


def random_sea(rng, L, nwaves=14, kmin=2, kmax=7, steep=0.025):
    waves = []
    for _ in range(nwaves):
        while True:
            m, n = rng.integers(-kmax, kmax + 1, 2)
            if kmin <= np.hypot(m, n) <= kmax:
                break
        kx, ky = 2 * np.pi * m / L, 2 * np.pi * n / L
        k = np.hypot(kx, ky)
        waves.append((kx, ky, steep / k * rng.uniform(0.4, 1.0), rng.uniform(0, 2 * np.pi)))
    return Sea(L, waves)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="water_caustics.png")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    rng = np.random.default_rng(a.seed)
    L = 4.0

    # 1 Snell's law
    d = rng.normal(size=(500, 3)); d[:, 2] = -np.abs(d[:, 2]) - 0.2; d /= np.linalg.norm(d, axis=1, keepdims=True)
    nr = rng.normal(size=(500, 3)) * 0.3; nr[:, 2] = 1; nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    t = refract(d, nr, 1 / N_WATER)
    s1 = np.linalg.norm(np.cross(d, nr), axis=1); s2 = np.linalg.norm(np.cross(t, nr), axis=1)
    copl = np.abs((np.cross(d, nr) * t).sum(1)).max()
    check(1, "Snell", np.abs(np.linalg.norm(t, axis=1) - 1).max() < 1e-12 and np.abs(s1 - N_WATER * s2).max() < 1e-12 and copl < 1e-12,
          f"500 random rays: |t| = 1 to {np.abs(np.linalg.norm(t, axis=1) - 1).max():.0e}, sin i - n sin r {np.abs(s1 - N_WATER * s2).max():.0e}, in the plane of incidence {copl:.0e}")

    # 2 flat water: uniform floor, and slanted sun shifts it by depth * tan(refracted angle)
    flat = Sea(L, [])
    img, sg = mesh(flat, 1.0, 32, 32)
    th = np.radians(30); sun = (np.sin(th), 0.0, -np.cos(th))
    px, py, _ = land(flat, np.array([0.3]), np.array([0.2]), 1.5, sun)
    shift = 1.5 * np.tan(np.arcsin(np.sin(th) / N_WATER))
    check(2, "flat water", np.abs(img - 1).max() < 1e-9 and np.abs(px[0] - 0.3 - shift) < 1e-12,
          f"floor irradiance 1 everywhere (max error {np.abs(img - 1).max():.0e}); 30 deg sun lands {px[0] - 0.3:.6f} along, depth x tan(r) = {shift:.6f}")

    # 3 flux is conserved (periodic floor)
    sea = random_sea(np.random.default_rng(a.seed), L, steep=0.06)
    img, sg = mesh(sea, 2.5, 128, 128)
    ph = photons(sea, 2.5, 128, 128)
    check(3, "flux conserved", abs(img.mean() - 1) < 1e-12 and abs(ph.mean() - 1) < 1e-12,
          f"mean floor irradiance {img.mean():.15f} (mesh), {ph.mean():.15f} (photons); peak {img.max():.1f}x the mean")

    # 4 focal depth of a single crest matches n / ((n - 1) a k^2)
    k = 2 * np.pi * 8 / L; amp = 0.012
    one = Sea(L, [(k, 0.0, amp, 0.0)])
    xs = np.linspace(-0.02, 0.02, 2001)

    def min_jac(D):
        lx, _, _ = land(one, xs, np.zeros_like(xs), D)
        return (np.diff(lx) / np.diff(xs)).min()

    lo, hi = 0.1, 20.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if min_jac(mid) > 0 else (lo, mid)
    f_pred = N_WATER / ((N_WATER - 1) * amp * k ** 2)
    check(4, "focal depth", abs(lo - f_pred) / f_pred < 0.02,
          f"crest of a = {amp}, k = {k:.2f}: light first focuses {lo:.3f} below, n / ((n-1) a k^2) = {f_pred:.3f} ({(lo - f_pred) / f_pred:+.2%}; the crest sits a above the floor's reference)")

    # 5 + 6 folds appear only past the focus; peak brightness climbs toward it
    folds, peaks = {}, []
    for fr in (0.3, 0.6, 0.9, 1.1, 1.5):
        im, sg = mesh(one, fr * f_pred, 256, 256, m=3)
        folds[fr] = int((sg < 0).sum()); peaks.append(im.max())
    check(5, "folds past focus", folds[0.3] == folds[0.6] == folds[0.9] == 0 and folds[1.1] > 0 and folds[1.5] > folds[1.1],
          f"inverted triangles at 0.3/0.6/0.9/1.1/1.5 x focal depth: {list(folds.values())} (light has crossed itself)")
    check(6, "brighter toward focus", peaks[0] < peaks[1] < peaks[2],
          f"peak irradiance at 0.3/0.6/0.9 x focal depth: {peaks[0]:.2f}, {peaks[1]:.2f}, {peaks[2]:.2f} (256 bins; at the fold it is limited only by bin size)")

    # 7 the mesh beats photons at the same number of surface samples
    D = 2.5
    ref = photons(sea, D, 2048, 64)
    errs = {}
    for nm, im in (("photons 64^2 rays", photons(sea, D, 64, 64, jitter=np.random.default_rng(1))),
                   ("mesh 64^2 vertices", mesh(sea, D, 64, 64)[0])):
        errs[nm] = np.abs(im - ref).mean()
    e_ph, e_me = errs["photons 64^2 rays"], errs["mesh 64^2 vertices"]
    check(7, "mesh vs photons", e_me < 0.25 * e_ph,
          f"mean abs error against 4.2M photons on a 64x64 floor: photons {e_ph:.3f}, mesh {e_me:.3f} ({e_ph / e_me:.0f}x less) with the same 4096 surface samples")

    # 8 contrast grows with depth, then fades once many folds overlap
    cons = []
    depths = (0.1, 0.3, 0.6, 1.2, 2.5, 6.0, 15.0, 40.0)
    for Dd in depths:
        im = mesh(sea, Dd, 128, 128)[0]; cons.append(im.std() / im.mean())
    imax = int(np.argmax(cons))
    check(8, "contrast vs depth", cons[0] < cons[1] < cons[2] and 0 < imax < len(depths) - 1 and cons[-1] < 0.8 * cons[imax],
          "std/mean of the floor at depth " + ", ".join(f"{dd:g}: {c:.2f}" for dd, c in zip(depths, cons)))

    # 9 a slanted sun moves and stretches the pattern
    im0 = mesh(sea, D, 128, 128)[0]
    th = np.radians(35); sun = (np.sin(th), 0.0, -np.cos(th))
    im1 = mesh(sea, D, 128, 128, sun=sun)[0]
    F = np.fft.ifft2(np.fft.fft2(im1 - 1) * np.conj(np.fft.fft2(im0 - 1))).real
    iy, ix = np.unravel_index(np.argmax(F), F.shape)
    sx = (ix if ix < 64 else ix - 128) * L / 128
    pred = D * np.tan(np.arcsin(np.sin(th) / N_WATER))
    check(9, "slanted sun", abs(sx - pred) <= 2 * L / 128 and iy in (0, 127, 1),
          f"35 deg sun: pattern moves {sx:.3f} along the sun's direction by cross-correlation, depth x tan(r) = {pred:.3f}")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    big = mesh(sea, 3.0, 384, 384, m=4)[0]
    fig = plt.figure(figsize=(11.2, 7.2), dpi=100, facecolor="#06121a")
    ax = fig.add_axes([0.01, 0.06, 0.55, 0.86])
    v = np.clip(big / np.percentile(big, 99.5), 0, 1) ** 0.8
    rgb = np.stack([0.05 + 0.85 * v ** 1.6, 0.25 + 0.75 * v, 0.35 + 0.65 * v ** 0.7], -1)
    ax.imshow(np.clip(rgb, 0, 1), origin="lower", extent=[0, L, 0, L]); ax.set_axis_off()
    ax.set_title("pool floor 3 below a 14-wave sea (mesh method, 385x385 vertices)", color="#cde", fontsize=9)
    ax = fig.add_axes([0.6, 0.55, 0.18, 0.37])
    phm = photons(sea, D, 64, 64, jitter=np.random.default_rng(1))
    ax.imshow(phm, origin="lower", cmap="magma", vmax=np.percentile(ref, 99.5)); ax.set_axis_off()
    ax.set_title(f"4096 photons: error {e_ph:.2f}", color="#cde", fontsize=8)
    ax = fig.add_axes([0.8, 0.55, 0.18, 0.37])
    ax.imshow(mesh(sea, D, 64, 64)[0], origin="lower", cmap="magma", vmax=np.percentile(ref, 99.5)); ax.set_axis_off()
    ax.set_title(f"4096-vertex mesh: error {e_me:.2f}", color="#cde", fontsize=8)
    ax = fig.add_axes([0.63, 0.08, 0.34, 0.36], facecolor="#06121a")
    xs2 = np.linspace(-L / 16, L / 16, 121)
    for Dd in np.linspace(0, 1.8 * f_pred, 28):
        lx, _, _ = land(one, xs2, np.zeros_like(xs2), Dd)
        ax.plot(lx, np.full_like(lx, -Dd), ",", color="#7fd3ff")
    for xx in xs2[::6]:
        lxs = [land(one, np.array([xx]), np.zeros(1), Dd)[0][0] for Dd in (0, 1.8 * f_pred)]
        ax.plot(lxs, [0, -1.8 * f_pred], color="#7fd3ff", lw=0.4, alpha=0.6)
    ax.axhline(-f_pred, color="#ff9e4a", lw=0.8); ax.text(-L / 16 + 0.01, -f_pred * 0.93, "n / ((n-1) a k^2)", color="#ff9e4a", fontsize=7)
    ax.set_xlim(-L / 16, L / 16); ax.tick_params(colors="#9ab", labelsize=6)
    for sp in ax.spines.values(): sp.set_color("#345")
    ax.set_title("rays under one crest cross at the predicted depth", color="#cde", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor()); plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
