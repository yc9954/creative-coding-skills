"""CPPN (compositional pattern-producing network): a random MLP f(x, y, r, z) -> RGB, queried per pixel.
Because it is a continuous function of coordinates, one network renders at any resolution or zoom.
Usage: python3 cppn.py <outdir> [--seed 7] [--size 1024]   -> cppn.png, cppn_zoom.png, cppn_weights.json, cppn_report.json"""
import argparse, hashlib, json, os
import numpy as np
from PIL import Image

ZDIM = 8


def make_weights(seed=7, width=32, depth=4, scale=3.0):
    """Unit-gaussian-ish weights (as in hardmaru's CPPN demo); scale sets how busy the image is."""
    rng = np.random.default_rng(seed)
    sizes = [3 + ZDIM] + [width] * depth + [3]
    Ws = [rng.standard_normal((a, b)) * scale / np.sqrt(a) * (2.0 if i == 0 else 1.0)
          for i, (a, b) in enumerate(zip(sizes[:-1], sizes[1:]))]
    bs = [rng.standard_normal(b) * 0.3 for b in sizes[1:]]
    return Ws, bs


def coords(w, h, center=(0.0, 0.0), zoom=1.0):
    """Pixel-centre coordinates; the shorter side spans [-1, 1] / zoom."""
    s = 2.0 / min(w, h) / zoom
    xs = (np.arange(w) + 0.5 - w / 2) * s + center[0]
    ys = (np.arange(h) + 0.5 - h / 2) * s + center[1]
    x, y = np.meshgrid(xs, ys)
    return x, y


def cppn(x, y, z, weights):
    Ws, bs = weights
    r = np.sqrt(x ** 2 + y ** 2)
    feats = np.stack([x, y, r], -1).reshape(-1, 3) * 2.0           # input gain = feature size
    h = np.concatenate([feats, np.broadcast_to(z, (feats.shape[0], ZDIM))], 1)
    for i, (W, b) in enumerate(zip(Ws, bs)):
        h = h @ W + b
        if i < len(Ws) - 1:
            h = np.tanh(h) if i % 2 == 0 else np.sin(h)       # mix activations for variety
    rgb = 1.0 / (1.0 + np.exp(-h))                           # sigmoid -> 0..1
    return rgb.reshape(x.shape + (3,))


def render(w, h, z, weights, **kw):
    x, y = coords(w, h, **kw)
    return cppn(x, y, z, weights)


def to_png(img, path):
    Image.fromarray((np.clip(img, 0, 1) * 255).round().astype(np.uint8)).save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--seed", type=int, default=7); ap.add_argument("--size", type=int, default=1024)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    wts = make_weights(a.seed)
    z = np.random.default_rng(a.seed + 1).standard_normal(ZDIM) * 0.8
    big = render(a.size, a.size, z, wts)
    to_png(big, os.path.join(a.out, "cppn.png"))
    again = render(a.size, a.size, z, wts)
    small = render(a.size // 4, a.size // 4, z, wts)
    down = big.reshape(a.size // 4, 4, a.size // 4, 4, 3).mean(axis=(1, 3))   # box filter 4x4
    err = np.abs(down - small) * 255
    zoom = render(512, 512, z, wts, center=(0.05, 0.1), zoom=4.0)             # 4x zoom: re-render, no upscaling
    to_png(zoom, os.path.join(a.out, "cppn_zoom.png"))
    json.dump({"seed": a.seed, "z": z.tolist(), "W": [w.tolist() for w in wts[0]], "b": [b.tolist() for b in wts[1]]},
              open(os.path.join(a.out, "cppn_weights.json"), "w"))
    rep = {"deterministic": hashlib.sha256(big.tobytes()).hexdigest() == hashlib.sha256(again.tobytes()).hexdigest(),
           "res_independence_mean_abs_err_0_255": float(err.mean()), "p99_abs_err": float(np.percentile(err, 99)),
           "sha256_first16": hashlib.sha256((np.clip(big, 0, 1) * 255).round().astype(np.uint8).tobytes()).hexdigest()[:16]}
    json.dump(rep, open(os.path.join(a.out, "cppn_report.json"), "w"), indent=1)
    print(json.dumps(rep))
