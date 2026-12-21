#!/usr/bin/env python3
"""3D Gaussian splatting, the rendering half (Kerbl, Kopanas, Leimkuehler, Drettakis 2023), in NumPy.

A scene is a cloud of 3D Gaussians: mean mu, covariance Sigma = R S S^T R^T from a unit quaternion (w, x, y, z)
and per-axis scales, an opacity and a colour. To draw it:
  1. world -> camera with the view matrix W; t = W mu (camera looks down +z here);
  2. screen covariance Sigma' = J W Sigma W^T J^T, J the Jacobian of the perspective projection at t
     (the affine approximation used by EWA splatting); keep the 2 x 2 block, add a 0.3 px^2 dilation so tiny
     splats still cover a pixel (a common viewer choice; switch it off with dilation=0);
  3. sort by camera depth and composite front to back per pixel:
     alpha = min(0.99, opacity * exp(-1/2 d^T Sigma'^-1 d)), C += T alpha c, T *= 1 - alpha, skipping
     alpha < 1/255 and stopping a pixel once T < 1e-4.
Trained scenes come as PLY files (x y z, f_dc_0..2, opacity as a logit, scale_0..2 as logs, rot_0..3 with
w first, optional f_rest_* for view-dependent colour): colour = 0.5 + C0 f_dc with C0 = 1 / (2 sqrt(pi)), the
constant of the degree-0 spherical harmonic. read_ply / write_ply handle that layout (degree 0 only).
Our own code from the paper's formulas; nothing copied from the reference implementation.

  python3 splats.py --selftest                 # 10 checks, a few seconds
  python3 splats.py --out splats.png            # two views of a procedural splat scene
  python3 splats.py --ply scene.ply --out view.png [--size 640x480]   # a trained scene (degree-0 colour)
"""
import argparse
import math
import struct
import sys
import time
import numpy as np
from PIL import Image

C0 = 0.5 / math.sqrt(math.pi)


# ------------------------------------------------------------------ geometry
def quat_to_rot(q):
    q = np.asarray(q, float); q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    w, x, y, z = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def covariance(scale, quat):
    R = quat_to_rot(quat); M = R * np.asarray(scale, float)[..., None, :]
    return M @ np.swapaxes(M, -1, -2)


def look_at(eye, target, up=(0, 1, 0)):
    """World -> camera rotation and translation, camera looking down +z, x right, y down (image rows)."""
    eye = np.asarray(eye, float); f = np.asarray(target, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); d = np.cross(f, r)
    Rw = np.stack([r, d, f]); return Rw, -Rw @ eye


class Camera:
    def __init__(self, eye, target, W, H, fov_y=45.0):
        self.Rw, self.tw = look_at(eye, target); self.W, self.H = W, H
        self.fy = 0.5 * H / math.tan(math.radians(fov_y) / 2); self.fx = self.fy
        self.cx, self.cy = W / 2, H / 2

    def to_cam(self, p):
        return p @ self.Rw.T + self.tw

    def project_points(self, p):
        t = self.to_cam(p)
        return np.stack([self.fx * t[..., 0] / t[..., 2] + self.cx, self.fy * t[..., 1] / t[..., 2] + self.cy], -1), t[..., 2]


def project(cam, mu, cov, dilation=0.3):
    """Screen means, 2x2 covariances and depths (EWA affine approximation)."""
    t = cam.to_cam(mu); z = t[:, 2]
    J = np.zeros((len(mu), 2, 3))
    J[:, 0, 0] = cam.fx / z; J[:, 0, 2] = -cam.fx * t[:, 0] / z ** 2
    J[:, 1, 1] = cam.fy / z; J[:, 1, 2] = -cam.fy * t[:, 1] / z ** 2
    T = J @ cam.Rw
    S2 = T @ cov @ np.swapaxes(T, -1, -2) + dilation * np.eye(2)
    m2 = np.stack([cam.fx * t[:, 0] / z + cam.cx, cam.fy * t[:, 1] / z + cam.cy], -1)
    return m2, S2, z


# ------------------------------------------------------------------ rasterizer
def render(cam, mu, cov, color, opacity, dilation=0.3, t_stop=1e-4, order="front", background=(0, 0, 0)):
    m2, S2, z = project(cam, mu, cov, dilation)
    keep = z > 0.05
    idx = np.nonzero(keep)[0]
    idx = idx[np.argsort(z[idx])] if order == "front" else idx[np.argsort(-z[idx])] if order == "back" else idx
    Wd, Hd = cam.W, cam.H
    C = np.zeros((Hd, Wd, 3)); T = np.ones((Hd, Wd))
    inv = np.linalg.inv(S2[idx]); lam = np.linalg.eigvalsh(S2[idx])[:, 1]
    rad = np.ceil(3 * np.sqrt(lam)).astype(int)
    for n, g in enumerate(idx):
        cxg, cyg = m2[g]; r = rad[n]
        x0, x1 = max(int(cxg) - r, 0), min(int(cxg) + r + 1, Wd); y0, y1 = max(int(cyg) - r, 0), min(int(cyg) + r + 1, Hd)
        if x0 >= x1 or y0 >= y1:
            continue
        ys, xs = np.mgrid[y0:y1, x0:x1]
        dx, dy = xs + 0.5 - cxg, ys + 0.5 - cyg
        a, b, c = inv[n, 0, 0], inv[n, 0, 1], inv[n, 1, 1]
        alpha = np.minimum(0.99, opacity[g] * np.exp(-0.5 * (a * dx * dx + 2 * b * dx * dy + c * dy * dy)))
        Tp = T[y0:y1, x0:x1]
        alpha = np.where((alpha >= 1 / 255) & (Tp >= t_stop), alpha, 0.0)
        C[y0:y1, x0:x1] += (Tp * alpha)[..., None] * color[g]
        T[y0:y1, x0:x1] = Tp * (1 - alpha)
    return C + T[..., None] * np.asarray(background, float), T


# ------------------------------------------------------------------ PLY
def write_ply(path, mu, scale, quat, color, opacity):
    n = len(mu)
    props = ["x", "y", "z", "nx", "ny", "nz", "f_dc_0", "f_dc_1", "f_dc_2", "opacity",
             "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3"]
    head = "ply\nformat binary_little_endian 1.0\nelement vertex %d\n" % n + "".join(f"property float {p}\n" for p in props) + "end_header\n"
    o = np.clip(opacity, 1e-6, 1 - 1e-6)
    data = np.concatenate([mu, np.zeros((n, 3)), (np.asarray(color) - 0.5) / C0, np.log(o / (1 - o))[:, None],
                           np.log(scale), quat], 1).astype("<f4")
    with open(path, "wb") as f:
        f.write(head.encode("ascii")); f.write(data.tobytes())


def read_ply(path):
    with open(path, "rb") as f:
        raw = f.read()
    end = raw.index(b"end_header\n") + len(b"end_header\n")
    header = raw[:end].decode("ascii").splitlines()
    if "format binary_little_endian 1.0" not in header:
        raise ValueError("only binary_little_endian PLY is read here")
    n = int(next(l for l in header if l.startswith("element vertex")).split()[-1])
    props = [l.split() for l in header if l.startswith("property")]
    if any(p[1] != "float" for p in props):
        raise ValueError("expected float properties")
    names = [p[2] for p in props]
    arr = np.frombuffer(raw, "<f4", count=n * len(names), offset=end).reshape(n, len(names)).astype(float)
    col = lambda *ks: arr[:, [names.index(k) for k in ks]]
    mu = col("x", "y", "z"); scale = np.exp(col("scale_0", "scale_1", "scale_2"))
    quat = col("rot_0", "rot_1", "rot_2", "rot_3"); quat /= np.linalg.norm(quat, axis=1, keepdims=True)
    color = np.clip(0.5 + C0 * col("f_dc_0", "f_dc_1", "f_dc_2"), 0, 1)
    opacity = 1 / (1 + np.exp(-col("opacity")[:, 0]))
    return mu, scale, quat, color, opacity


# ------------------------------------------------------------------ a procedural scene
def scene(n=12000, seed=4):
    """Splats along a (2,3) torus knot tube, oriented along the curve, over a disc of flat splats."""
    rng = np.random.default_rng(seed)
    m = int(n * 0.75); t = rng.uniform(0, 2 * np.pi, m)
    p, q, R0, r0 = 2, 3, 1.0, 0.42
    def knot(t):
        return np.stack([(R0 + r0 * np.cos(q * t)) * np.cos(p * t), -r0 * np.sin(q * t) + 1.0, (R0 + r0 * np.cos(q * t)) * np.sin(p * t)], -1)
    c = knot(t); tang = knot(t + 1e-3) - knot(t - 1e-3); tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    ph = rng.uniform(0, 2 * np.pi, m); a = np.cross(tang, [0.0, 1.0, 0.0]); a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(tang, a); off = 0.12 * (np.cos(ph)[:, None] * a + np.sin(ph)[:, None] * b)
    mu1 = c + off
    # quaternion turning +x onto the tangent (stretch along the curve)
    ax = np.cross([1.0, 0, 0], tang); s = np.linalg.norm(ax, axis=1); cth = tang[:, 0]
    ang = np.arctan2(s, cth); ax = ax / np.maximum(s, 1e-12)[:, None]
    q1 = np.concatenate([np.cos(ang / 2)[:, None], ax * np.sin(ang / 2)[:, None]], 1)
    sc1 = np.stack([np.full(m, 0.06), np.full(m, 0.025), np.full(m, 0.025)], 1)
    hue = (t / (2 * np.pi)) % 1.0
    col1 = 0.5 + 0.45 * np.stack([np.cos(2 * np.pi * (hue + k / 3)) for k in range(3)], 1)
    shade = 0.55 + 0.45 * (np.cos(ph) * 0.5 + 0.5)
    col1 *= shade[:, None]
    k = n - m; rr = 2.2 * np.sqrt(rng.random(k)); th = rng.uniform(0, 2 * np.pi, k)
    mu2 = np.stack([rr * np.cos(th), np.full(k, 0.0), rr * np.sin(th)], 1)
    q2 = np.tile([math.cos(math.pi / 4), math.sin(math.pi / 4), 0, 0], (k, 1))   # flat in x-z (thin along y)
    sc2 = np.stack([np.full(k, 0.07), np.full(k, 0.07), np.full(k, 0.004)], 1)
    chk = ((np.floor(mu2[:, 0] / 0.5) + np.floor(mu2[:, 2] / 0.5)) % 2)[:, None]
    col2 = np.where(chk > 0, [0.78, 0.76, 0.7], [0.32, 0.33, 0.36]) * (1 - 0.25 * rr / 2.2)[:, None]
    mu = np.concatenate([mu1, mu2]); quat = np.concatenate([q1, q2]); scale = np.concatenate([sc1, sc2])
    color = np.concatenate([col1, col2]); opacity = np.concatenate([np.full(m, 0.85), np.full(k, 0.9)])
    return mu, scale, quat, color, opacity


# ------------------------------------------------------------------ checks
def selftest():
    ok_all = True
    def check(ok, msg):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(("PASS " if ok else "FAIL ") + msg)
    rng = np.random.default_rng(2); t0 = time.time()

    # 1. quaternions give rotations; q and -q agree; unnormalised input is normalised
    qs = rng.normal(size=(500, 4)); R = quat_to_rot(qs)
    orth = np.abs(R @ np.swapaxes(R, -1, -2) - np.eye(3)).max(); det = np.abs(np.linalg.det(R) - 1).max()
    check(orth < 1e-12 and det < 1e-12 and np.abs(quat_to_rot(-qs) - R).max() < 1e-12 and np.abs(quat_to_rot(3 * qs) - R).max() < 1e-12,
          f"500 random quaternions: R R^T = I to {orth:.0e}, det 1 to {det:.0e}, q and -q and 3q give the same R")

    # 2. an isotropic Gaussian on the axis projects to a circle of sigma f s / z
    cam = Camera((0, 0, -10), (0, 0, 0), 400, 300)
    m2, S2, z = project(cam, np.zeros((1, 3)), np.eye(3)[None] * 0.2 ** 2, dilation=0.0)
    pred = (cam.fx * 0.2 / 10) ** 2
    check(np.abs(S2[0] - pred * np.eye(2)).max() < 1e-9 and np.allclose(m2[0], [200, 150]),
          f"isotropic sigma 0.2 at distance 10: screen covariance {S2[0, 0, 0]:.4f} I = (f s / z)^2 = {pred:.4f}, centred")

    # 3. projected covariance vs Monte Carlo through the true perspective
    def mc(mu, scale, q, n=400000):
        cov = covariance(scale, q); L = np.linalg.cholesky(cov)
        pts = mu + rng.normal(size=(n, 3)) @ L.T
        p2, _ = cam.project_points(pts)
        return np.cov(p2.T), project(cam, mu[None], cov[None], 0.0)[1][0]
    far = mc(np.array([1.5, -0.8, 2.0]), np.array([0.3, 0.1, 0.05]), np.array([0.9, 0.2, 0.3, 0.1]))
    near = mc(np.array([1.5, -0.8, -7.0]), np.array([0.8, 0.3, 0.2]), np.array([0.9, 0.2, 0.3, 0.1]))
    e_far = np.abs(far[0] - far[1]).max() / np.abs(far[0]).max(); e_near = np.abs(near[0] - near[1]).max() / np.abs(near[0]).max()
    check(e_far < 0.02 and e_near > 3 * e_far,
          f"screen covariance vs 400000 sampled points through the real projection: {100 * e_far:.1f}% off for a small splat "
          f"12 units away, {100 * e_near:.1f}% for a big one 3 units away (the affine approximation is local)")

    # 4. front-to-back accumulation = back-to-front 'over' compositing
    a = rng.uniform(0, 0.9, 50); c = rng.random((50, 3))
    T = 1.0; f2b = np.zeros(3)
    for ai, ci in zip(a, c):
        f2b += T * ai * ci; T *= 1 - ai
    b2f = np.zeros(3)
    for ai, ci in zip(a[::-1], c[::-1]):
        b2f = ai * ci + (1 - ai) * b2f
    check(np.abs(f2b - b2f).max() < 1e-12, f"50 layers: front-to-back sum = back-to-front over, max diff {np.abs(f2b - b2f).max():.1e}")

    # 5. one faint splat: summed alpha = opacity x 2 pi sqrt(det Sigma')
    cov = covariance([0.15, 0.06, 0.04], [0.8, 0.1, 0.5, 0.2])[None]
    img, Tm = render(cam, np.zeros((1, 3)), cov, np.ones((1, 3)), np.array([0.05]), t_stop=0)
    _, S2, _ = project(cam, np.zeros((1, 3)), cov)
    full = 0.05 * 2 * math.pi * math.sqrt(np.linalg.det(S2[0]))
    cut = 1 / (255 * 0.05)                    # alpha < 1/255 is skipped: exp(-r^2/2) < cut, which holds that share of the mass
    pred = full * (1 - cut)
    got = (1 - Tm).sum()
    check(abs(got - pred) / pred < 0.01, f"faint splat (opacity 0.05): summed alpha {got:.3f}; 2 pi o sqrt(det) = {full:.3f}, minus the "
          f"{100 * cut:.1f}% the 1/255 cut drops = {pred:.3f} ({100 * (got / pred - 1):+.2f}%)")

    # 6. depth order: a near splat hides a far one; compositing in the wrong order shows the far one
    mu = np.array([[0, 0, 0.0], [0, 0, 3.0]]); covs = np.stack([np.eye(3) * 0.3 ** 2] * 2)
    col = np.array([[1, 0, 0], [0, 0, 1.0]]); op = np.array([0.99, 0.99])
    good, _ = render(cam, mu, covs, col, op); bad, _ = render(cam, mu, covs, col, op, order="back")
    check(good[150, 200, 0] > 0.95 and bad[150, 200, 2] > 0.95,
          f"red splat in front of a blue one: sorted front to back the centre is {np.round(good[150, 200], 3).tolist()}, "
          f"composited back to front with the same formula {np.round(bad[150, 200], 3).tolist()}")

    # 7. early termination changes a pixel by at most T_stop x max colour
    mu, scale, quat, color, opacity = scene(4000, 1)
    cam2 = Camera((3.2, 2.6, -3.6), (0, 0.7, 0), 160, 120)
    covs = covariance(scale, quat)
    full, _ = render(cam2, mu, covs, color, opacity, t_stop=0.0)
    stop, _ = render(cam2, mu, covs, color, opacity, t_stop=1e-2)
    d = np.abs(full - stop).max()
    check(d <= 1e-2 * color.max() + 1e-12, f"stopping a pixel once T < 0.01 changes it by at most {d:.4f} (bound 0.01 x max colour)")

    # 8. PLY round trip with the standard activations
    import tempfile, os
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "s.ply"); write_ply(p, mu, scale, quat / np.linalg.norm(quat, axis=1, keepdims=True), color, opacity)
        mu_b, sc_b, q_b, col_b, op_b = read_ply(p); size = os.path.getsize(p)
    errs = [np.abs(x - y).max() for x, y in [(mu, mu_b), (scale, sc_b), (quat / np.linalg.norm(quat, axis=1, keepdims=True), q_b), (color, col_b), (opacity, op_b)]]
    check(max(errs) < 2e-6, f"PLY write/read of {len(mu)} splats ({size} bytes, 17 floats each): max error {max(errs):.1e} "
          f"through log scales, logit opacity and f_dc = (colour - 0.5) / C0, C0 = {C0:.8f}")

    # 9. the dilation: a splat smaller than a pixel still covers about one pixel
    tiny = covariance([0.001] * 3, [1, 0, 0, 0])[None]
    _, T0 = render(cam, np.zeros((1, 3)), tiny, np.ones((1, 3)), np.array([0.9]), dilation=0.0)
    _, T3 = render(cam, np.zeros((1, 3)), tiny, np.ones((1, 3)), np.array([0.9]), dilation=0.3)
    check((1 - T0).sum() < 0.05 and (1 - T3).sum() > 1.0,
          f"a splat 0.1 px wide: summed alpha {(1 - T0).sum():.3f} without dilation (it falls between pixel centres), "
          f"{(1 - T3).sum():.2f} with 0.3 px^2 added")

    # 10. speed
    t = time.time(); mu, scale, quat, color, opacity = scene(12000, 4)
    img, _ = render(Camera((3.2, 2.6, -3.6), (0, 0.7, 0), 400, 300), mu, covariance(scale, quat), color, opacity)
    dt = time.time() - t
    check(dt < 60, f"12000 splats at 400x300 in {dt:.1f} s (one NumPy block per splat; a GPU tile rasterizer does this per frame)")
    print(f"selftest finished in {time.time() - t0:.1f} s")
    return ok_all


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--ply")
    ap.add_argument("--size", default="480x360")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if not a.out:
        ap.error("--out or --selftest")
    W, H = map(int, a.size.split("x"))
    if a.ply:
        mu, scale, quat, color, opacity = read_ply(a.ply)
        c = mu.mean(0); r = np.percentile(np.linalg.norm(mu - c, axis=1), 90)
        cams = [Camera(c + np.array([0, -0.3 * r, -2.5 * r]), c, W, H)]
    else:
        mu, scale, quat, color, opacity = scene()
        cams = [Camera((3.2, 2.6, -3.6), (0, 0.7, 0), W, H), Camera((-1.2, 4.2, 3.0), (0, 0.6, 0), W, H)]
    cov = covariance(scale, quat)
    tiles = [render(cam, mu, cov, color, opacity, background=(0.06, 0.06, 0.08))[0] for cam in cams]
    img = np.concatenate([np.pad(t, ((0, 0), (0, 8), (0, 0)), constant_values=0.06) for t in tiles], 1)[:, :-8]
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(a.out)
    print(f"wrote {a.out} ({len(mu)} splats, {len(cams)} views)")


if __name__ == "__main__":
    main()
