"""Latent-space walks: lerp vs slerp, and a seamless looping walk, rendered through the CPPN.
Usage: python3 latent_walk.py <outdir>   -> latent_walk.png (rows: lerp, slerp, loop), latent_report.json"""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cppn


def lerp(a, b, t):
    return (1 - t) * a + t * b


def slerp(a, b, t):
    """Spherical interpolation: moves along the great circle between a and b (norms interpolated linearly)."""
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    ua, ub = a / na, b / nb
    om = np.arccos(np.clip(ua @ ub, -1, 1))
    if om < 1e-6:
        return lerp(a, b, t)
    u = (np.sin((1 - t) * om) * ua + np.sin(t * om) * ub) / np.sin(om)
    return u * ((1 - t) * na + t * nb)


def loop(a, b, t):
    """Closed loop on the 2-D plane spanned by a, b (orthonormalised), radius sqrt(d): t=0 and t=1 coincide."""
    u = a / np.linalg.norm(a)
    v = b - (b @ u) * u; v /= np.linalg.norm(v)
    return np.sqrt(len(a)) * (np.cos(2 * np.pi * t) * u + np.sin(2 * np.pi * t) * v)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(11)
    # 1) norm statistics in a 512-d gaussian latent (typical GAN / VAE prior)
    d = 512
    A, B = rng.standard_normal((200, d)), rng.standard_normal((200, d))
    mid_l = np.linalg.norm(lerp(A, B, 0.5), axis=1)
    mid_s = np.array([np.linalg.norm(slerp(a, b, 0.5)) for a, b in zip(A, B)])
    ends = np.linalg.norm(A, axis=1)
    ua, ub = A[0] / np.linalg.norm(A[0]), B[0] / np.linalg.norm(B[0])
    unit_dev = max(abs(np.linalg.norm(slerp(ua, ub, t)) - 1) for t in np.linspace(0, 1, 101))
    # 2) render walks through the CPPN latent (8-d) -> 3 rows x 8 frames
    W = cppn.make_weights(7)
    z0 = rng.standard_normal(cppn.ZDIM) * 1.2; z1 = rng.standard_normal(cppn.ZDIM) * 1.2
    ts = np.linspace(0, 1, 8)
    rows, loop_frames = [], []
    for f in (lerp, slerp, loop):
        frames = [cppn.render(128, 128, f(z0, z1, t), W) for t in ts]
        rows.append(np.concatenate(frames, 1))
        if f is loop:
            loop_frames = frames
    img = np.concatenate(rows, 0)
    Image.fromarray((img * 255).round().astype(np.uint8)).save(os.path.join(out, "latent_walk.png"))
    rep = {"dim": d, "endpoint_norm_mean": float(ends.mean()), "sqrt_d": float(np.sqrt(d)),
           "lerp_midpoint_norm_mean": float(mid_l.mean()), "slerp_midpoint_norm_mean": float(mid_s.mean()),
           "slerp_unit_vectors_max_norm_dev": float(unit_dev),
           "loop_closure_max_abs_diff": float(np.abs(loop_frames[0] - loop_frames[-1]).max())}
    json.dump(rep, open(os.path.join(out, "latent_report.json"), "w"), indent=1)
    print(json.dumps(rep))
