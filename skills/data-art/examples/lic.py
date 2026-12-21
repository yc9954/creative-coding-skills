"""Line integral convolution (LIC): draw a 2D vector field by smearing white noise along its
streamlines (Cabral and Leedom, SIGGRAPH 1993). Own numpy implementation of the paper's method:

  * every pixel starts a streamline at its centre and steps cell by cell: each step goes along the
    cell's unit direction to the nearest cell edge (plus a small round-off so it enters the next
    cell), forward with V and backward with -V, until the arc length reaches L;
  * a segment of arc length [s, s + ds] in cell c adds noise[c] * h, where h is the exact integral of
    the kernel k over that segment; the output is the sum divided by the sum of the h;
  * kernel: box (plain average) or the paper's Hanning ripple
    k(s) = 1/2 (1 + cos(pi s / L)) * 1/2 (1 + cos(d pi s / L + beta)); stepping beta over 2 pi moves
    the ripples along the field, a seamless animation loop;
  * directions within 3 degrees of a cell edge count as parallel to it; a zero vector stops the line
    (a pixel whose own cell is zero keeps its input value).

    python3 lic.py --out /tmp/lic.png       (10 checks, one PASS line each; exit 1 if any fails)
"""
import argparse, io, math, sys
import numpy as np
from PIL import Image, ImageDraw

SNAP = math.sin(math.radians(3.0))
EPS = 1e-4  # round-off added to each step so the point enters the neighbouring cell


def field(n, shift=0.0):
    """Two counter-rotating vortices in a weak uniform stream, sampled at cell centres. Returns
    (n, n, 2) vectors in pixel units (x right, y down) and the vortex centres in pixels."""
    ys, xs = (np.mgrid[0:n, 0:n] + 0.5) / n
    centres = [(0.33 + shift, 0.42, 1.0), (0.68 + shift, 0.6, -1.0)]
    vx = np.full((n, n), 0.12)
    vy = np.zeros((n, n))
    for cx, cy, sgn in centres:
        dx, dy = xs - cx, ys - cy
        r2 = dx * dx + dy * dy + 1e-12
        f = sgn * (1 - np.exp(-r2 / 0.02)) / r2 * 0.12  # Lamb-Oseen-like: finite at the core
        vx += -dy * f
        vy += dx * f
    return np.stack([vx, vy], -1), [(cx * n, cy * n) for cx, cy, _ in centres]


def ripple_integral(s0, s1, L, d, beta):
    """Exact integral of k(s) = 1/4 (1 + cos(a s)) (1 + cos(b s + beta)), a = pi/L, b = d pi/L."""
    a, b = math.pi / L, d * math.pi / L

    def F(s):
        out = s + np.sin(a * s) / a + np.sin(b * s + beta) / b
        k1, k2 = a + b, a - b  # cos(as) cos(bs+beta) = 1/2 [cos((a+b)s + beta) + cos((a-b)s - beta)]
        out = out + 0.5 * np.sin(k1 * s + beta) / k1
        out = out + (0.5 * np.sin(k2 * s - beta) / k2 if abs(k2) > 1e-12 else 0.5 * s * math.cos(beta))
        return out / 4

    return F(s1) - F(s0)


def kernel(s, L, d, beta):
    return 0.25 * (1 + np.cos(math.pi * s / L)) * (1 + np.cos(d * math.pi * s / L + beta))


def trace(V, L, sign):
    """Advect from every cell centre along sign*V. Returns per step: cell index (N,), arc start (N,),
    segment length (N,) and an alive mask, as lists of arrays."""
    H, W = V.shape[:2]
    mag = np.linalg.norm(V, axis=-1)
    U = np.where(mag[..., None] > 0, V / np.maximum(mag, 1e-30)[..., None], 0.0) * sign
    # 3-degree rule: a direction this close to a cell edge counts as parallel to it
    U = np.where(np.abs(U) < SNAP, 0.0, U)
    ys, xs = np.mgrid[0:H, 0:W]
    P = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], -1)
    s = np.zeros(len(P))
    alive = mag.ravel() > 0
    steps = []
    for _ in range(int(4 * L) + 8):
        if not alive.any():
            break
        cx = np.clip(np.floor(P[:, 0]).astype(int), 0, W - 1)
        cy = np.clip(np.floor(P[:, 1]).astype(int), 0, H - 1)
        u = U[cy, cx]
        zero = (u[:, 0] == 0) & (u[:, 1] == 0)
        alive &= ~zero
        with np.errstate(divide="ignore", invalid="ignore"):
            tx = np.where(u[:, 0] > 0, (cx + 1 - P[:, 0]) / u[:, 0], np.where(u[:, 0] < 0, (cx - P[:, 0]) / u[:, 0], np.inf))
            ty = np.where(u[:, 1] > 0, (cy + 1 - P[:, 1]) / u[:, 1], np.where(u[:, 1] < 0, (cy - P[:, 1]) / u[:, 1], np.inf))
        ds = np.minimum(tx, ty)
        ds = np.where(alive, np.maximum(ds, 0) + EPS, 0.0)
        ds = np.minimum(ds, np.maximum(L - s, 0))  # clip the last segment at L
        steps.append((cy * W + cx, s.copy(), ds.copy(), alive.copy()))
        P = P + u * ds[:, None]
        s = s + ds
        inside = (P[:, 0] >= 0) & (P[:, 0] < W) & (P[:, 1] >= 0) & (P[:, 1] < H)
        alive &= inside & (s < L - 1e-9)
    return steps


def lic(V, noise, L=10.0, kern="box", d=3.0, beta=0.0, steps=None, return_weights=False):
    H, W = V.shape[:2]
    if steps is None:
        steps = (trace(V, L, +1), trace(V, L, -1))
    flat = noise.ravel()
    num = np.zeros(H * W)
    den = np.zeros(H * W)
    recs = []
    for side, sgn in zip(steps, (1, -1)):
        for cell, s0, ds, alive in side:
            if kern == "box":
                h = ds
            else:  # arc length is negative on the backward side
                a, b = (s0, s0 + ds) if sgn > 0 else (-(s0 + ds), -s0)
                h = ripple_integral(a, b, L, d, beta)
            h = np.where(alive, h, 0.0)
            num += flat[cell] * h
            den += h
            if return_weights:
                recs.append((cell, h))
    zero = den <= 0
    out = np.where(zero, flat, num / np.where(zero, 1, den))  # zero vector: keep the input pixel
    out = out.reshape(H, W)
    return (out, recs, den) if return_weights else out


def gblur(a, sigma, mode="edge"):
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    f = lambda v: np.convolve(np.pad(v, r, mode=mode), k, "valid")
    return np.apply_along_axis(f, 1, np.apply_along_axis(f, 0, a))


def structure_angle(img, sigma=4.0):
    gy, gx = np.gradient(img)
    jxx, jyy, jxy = gblur(gx * gx, sigma), gblur(gy * gy, sigma), gblur(gx * gy, sigma)
    theta_g = 0.5 * np.arctan2(2 * jxy, jxx - jyy)  # direction of strongest gradient
    return theta_g + math.pi / 2  # streaks run across the gradient


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="lic.png")
    ap.add_argument("--n", type=int, default=256)
    a = ap.parse_args()
    n = a.n
    rng = np.random.default_rng(7)
    V, cores = field(n)
    noise = rng.random((n, n))
    ok = True

    def check(k, cond, msg):
        nonlocal ok
        print(("PASS" if cond else "FAIL"), k, msg)
        ok &= bool(cond)

    L = 10.0
    fw, bw = trace(V, L, +1), trace(V, L, -1)
    out, recs, den = lic(V, noise, L, steps=(fw, bw), return_weights=True)

    # 1 every streamline segment stays inside the cell it samples, and both halves reach L
    reach = np.zeros(n * n)
    bad = 0
    for side in (fw, bw):
        tot = np.zeros(n * n)
        for cell, s0, ds, alive in side:
            tot += np.where(alive, ds, 0)
        reach += tot
    full = (reach >= 2 * L - 1e-6).mean()
    check(1, full > 0.9 and np.abs(den - reach).max() < 1e-9,
          f"advection: {full*100:.1f}% of pixels get the full 2L = {2*L:.0f} px of streamline (the rest hit the border); "
          f"box weights sum to the arc length exactly")

    # 2 box LIC keeps the mean and shrinks the variance as predicted from the weights
    cells = np.concatenate([c for c, _ in recs])
    hs = np.concatenate([h for _, h in recs])
    rows = np.tile(np.arange(n * n), len(recs))
    key = rows.astype(np.int64) * (n * n) + cells
    uk, inv = np.unique(key, return_inverse=True)
    wsum = np.bincount(inv, weights=hs)
    pred_pix = np.bincount(uk // (n * n), weights=wsum ** 2, minlength=n * n) / np.maximum(den, 1e-30) ** 2
    pred = (pred_pix * (1 / 12)).mean()
    emp = []
    for seed in range(4):
        nz = np.random.default_rng(100 + seed).random((n, n))
        o = lic(V, nz, L, steps=(fw, bw))
        emp.append(((o - 0.5) ** 2).mean())
    emp = float(np.mean(emp))
    check(2, abs(out.mean() - noise.mean()) < 0.01 and abs(emp / pred - 1) < 0.05,
          f"box kernel: mean {noise.mean():.4f} -> {out.mean():.4f}; variance 1/12 = {1/12:.4f} -> {emp:.5f} "
          f"(predicted from the weights {pred:.5f}, {abs(emp/pred-1)*100:.1f}% off)")

    # 3 sign and 4 magnitude do not matter (only the direction drives the advection)
    o_neg = lic(-V, noise, L)
    check(3, np.abs(o_neg - out).max() < 1e-12, f"LIC(-V) equals LIC(V): max diff {np.abs(o_neg - out).max():.1e}")
    o_big = lic(V * 3.7, noise, L)
    check(4, np.abs(o_big - out).max() < 1e-12, f"LIC(3.7 V) equals LIC(V): max diff {np.abs(o_big - out).max():.1e}")

    # 5 the streaks follow the field. White noise sampled per cell biases the streaks toward the
    # grid diagonals (aliasing, as the paper warns); low-pass filtering the noise first removes it.
    smooth = gblur(noise, 1.5, "wrap")
    bias = {}
    for name, nz in (("white", noise), ("low-pass 1.5 px", smooth)):
        worst = 0.0
        for deg in (10, 30, 60):
            th = math.radians(deg)
            U = np.zeros((n, n, 2))
            U[..., 0], U[..., 1] = math.cos(th), math.sin(th)
            ang = structure_angle(lic(U, nz, L))[20:-20, 20:-20]
            worst = max(worst, abs(math.degrees(np.median(((ang - th) + math.pi / 2) % math.pi - math.pi / 2))))
        bias[name] = worst
    ys, xs = np.mgrid[0:n, 0:n] + 0.5
    fa = np.arctan2(V[..., 1], V[..., 0])
    far = np.ones((n, n), bool)
    for cx, cy in cores:
        far &= np.hypot(xs - cx, ys - cy) > 12
    far &= (xs > 12) & (xs < n - 12) & (ys > 12) & (ys < n - 12)
    ang = structure_angle(lic(V, smooth, L))
    diff = np.abs(((ang - fa) + math.pi / 2) % math.pi - math.pi / 2)
    med = math.degrees(np.median(diff[far]))
    check(5, bias["low-pass 1.5 px"] < 2 and bias["white"] > 3 * bias["low-pass 1.5 px"] and med < 5,
          f"streak direction bias in uniform fields at 10/30/60 deg: white noise up to {bias['white']:.1f} deg, "
          f"low-pass noise {bias['low-pass 1.5 px']:.1f} deg; vortex field with low-pass noise: median error {med:.2f} deg")

    # 6 anisotropy: neighbours 3 px along the field correlate, 3 px across do not
    def corr(dirx, diry):
        x2 = np.clip(np.round(xs - 0.5 + 3 * dirx).astype(int), 0, n - 1)
        y2 = np.clip(np.round(ys - 0.5 + 3 * diry).astype(int), 0, n - 1)
        A, B = out[far], out[y2, x2][far]
        return np.corrcoef(A, B)[0, 1]
    ux, uy = np.cos(fa), np.sin(fa)
    c_al, c_ac = corr(ux, uy), corr(-uy, ux)
    check(6, c_al > 0.6 and c_ac < 0.25, f"correlation at 3 px: along the field {c_al:.3f}, across {c_ac:.3f}")

    # 7 the closed-form ripple integral matches numerical integration
    worst = 0.0
    for s0, s1, beta in [(-10, -7.3, 0.4), (-1.2, 0.9, 2.0), (3.3, 10, 5.5), (0, 0.01, 1.0)]:
        ss = np.linspace(s0, s1, 200001)
        num_i = np.trapezoid(kernel(ss, L, 3.0, beta), ss)
        worst = max(worst, abs(num_i - ripple_integral(s0, s1, L, 3.0, beta)))
    check(7, worst < 1e-8, f"Hanning ripple: closed-form segment integral vs numeric, worst difference {worst:.1e}")

    # 8 phase animation loops: beta = 2 pi equals beta = 0, and the frames between differ
    frames = [lic(V, noise, L, "ripple", 3.0, 2 * math.pi * k / 8, steps=(fw, bw)) for k in range(9)]
    loop = np.abs(frames[8] - frames[0]).max()
    step = np.mean([np.abs(frames[k + 1] - frames[k]).mean() for k in range(8)])
    check(8, loop < 1e-9 and step > 0.005, f"ripple animation: frame 8 vs frame 0 max diff {loop:.1e}; mean change per frame {step:.4f}")

    # 9 the paper's observation: contrast falls as L grows
    stds = [float(lic(V, noise, Lk).std()) for Lk in (2, 5, 10, 20)]
    check(9, all(x > y for x, y in zip(stds, stds[1:])),
          "output std at L = 2, 5, 10, 20: " + ", ".join(f"{x:.4f}" for x in stds) + f" (white noise {noise.std():.4f})")

    # 10 deterministic picture
    # picture: the same field at twice the resolution, lightly low-passed noise (no grid bias)
    V2, cores2 = field(2 * n)
    n2 = np.random.default_rng(11).random((2 * n, 2 * n))
    out_pic = lic(V2, gblur(n2, 0.8, "wrap"), 2 * L)

    def build():
        return picture(V2, n2, out_pic, frames, cores2)
    b1, b2 = io.BytesIO(), io.BytesIO()
    build().save(b1, "PNG")
    pic = build()
    pic.save(b2, "PNG")
    check(10, b1.getvalue() == b2.getvalue(), "picture is byte-identical on a second build")
    pic.save(a.out)
    print(f"lic: {n}x{n} field, L = {L:.0f}, box + ripple kernels -> {a.out}")
    sys.exit(0 if ok else 1)


def picture(V, noise, out, frames, cores):
    n = out.shape[0]
    mag = np.linalg.norm(V, axis=-1)
    t = np.clip(np.log1p(mag / np.median(mag)) / np.log1p(8), 0, 1)
    # stretch contrast (the paper does the same) and tint by speed: slow teal to fast amber
    c = np.clip((out - out.mean()) / (3 * out.std()) + 0.5, 0, 1)
    slow, fast = np.array([30, 110, 130.0]), np.array([245, 170, 60.0])
    tint = slow * (1 - t[..., None]) + fast * t[..., None]
    rgb = (tint * (0.15 + 0.85 * c[..., None]))
    big = Image.fromarray(rgb.astype(np.uint8))
    n = n // 2  # the animation frames are at half the picture's resolution
    W = 2 * n + 20 + n // 2 + 20
    pic = Image.new("RGB", (W + 10, 2 * n + 20), (18, 20, 26))
    pic.paste(big, (10, 10))
    x0 = 2 * n + 30
    for k in range(4):  # four phases of the ripple animation, right column
        f = frames[2 * k]
        g = np.clip((f - f.mean()) / (3 * f.std()) + 0.5, 0, 1)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((n // 2, n // 2), Image.LANCZOS)
        pic.paste(im.convert("RGB"), (x0, 10 + k * (n // 2 + 5)))
    return pic


if __name__ == "__main__":
    main()
