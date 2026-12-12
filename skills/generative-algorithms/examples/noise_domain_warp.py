#!/usr/bin/env python3
"""Perlin gradient noise -> fBm -> two-level domain warping (Inigo Quilez style), coloured IQ-style by
mixing tones with the intermediate warp vectors q and r. numpy + Pillow only.  python3 noise_domain_warp.py --seed 3 --out warp.png"""
import argparse
import numpy as np
from PIL import Image


def make_perlin(rng):
    perm = rng.permutation(256)
    perm = np.concatenate([perm, perm])                    # 512 entries: no modulo on the second lookup
    ang = rng.uniform(0, 2 * np.pi, 256)
    gx, gy = np.cos(ang), np.sin(ang)                      # 256 random unit gradients

    def noise(x, y):
        xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        xf, yf = x - xi, y - yi
        xi, yi = xi & 255, yi & 255
        u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)       # quintic fade 6t^5-15t^4+10t^3
        v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)

        def dot(ix, iy, dx, dy):
            h = perm[perm[ix] + iy]
            return gx[h] * dx + gy[h] * dy
        n00 = dot(xi, yi, xf, yf)
        n10 = dot(xi + 1, yi, xf - 1, yf)
        n01 = dot(xi, yi + 1, xf, yf - 1)
        n11 = dot(xi + 1, yi + 1, xf - 1, yf - 1)
        nx0 = n00 + u * (n10 - n00)
        nx1 = n01 + u * (n11 - n01)
        return (nx0 + v * (nx1 - nx0)) * 1.4               # roughly [-1, 1]
    return noise


def make_fbm(noise, octaves=6, lacunarity=2.0, gain=0.5):
    c, s = np.cos(0.5), np.sin(0.5)                        # rotate each octave: hides grid artefacts

    def fbm(x, y):
        total, amp, norm = 0.0, 0.5, 0.0
        for _ in range(octaves):
            total = total + amp * noise(x, y)
            norm += amp
            x, y = c * x - s * y + 17.3, s * x + c * y + 9.1   # rotate + offset, then scale
            x, y = x * lacunarity, y * lacunarity
            amp *= gain
        return total / norm
    return fbm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--out", default="noise_domain_warp.png")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--scale", type=float, default=1.6, help="noise frequency across the canvas")
    ap.add_argument("--warp", type=float, default=4.0, help="warp strength (IQ uses 4.0)")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    fbm = make_fbm(make_perlin(rng))

    n = a.size
    ys, xs = np.mgrid[0:n, 0:n] / n * a.scale
    # f(p) = fbm(p + 4 r),  r = fbm2(p + 4 q),  q = fbm2(p)   -- offsets decorrelate components
    qx, qy = fbm(xs, ys), fbm(xs + 5.2, ys + 1.3)
    rx = fbm(xs + a.warp * qx + 1.7, ys + a.warp * qy + 9.2)
    ry = fbm(xs + a.warp * qx + 8.3, ys + a.warp * qy + 2.8)
    f = fbm(xs + a.warp * rx, ys + a.warp * ry)

    # normalise by percentiles, not min/max (robust to outliers -> better contrast)
    def norm(v):
        lo, hi = np.percentile(v, [1, 99])
        return np.clip((v - lo) / (hi - lo), 0, 1)
    fn, qn, rn = norm(f), norm(np.hypot(qx, qy)), norm(ry)

    # IQ's colouring idea: density f drives the base ramp, |q| and r.x blend toward other tones
    c1, c2 = np.array([0.10, 0.62, 0.67]), np.array([0.67, 0.67, 0.50])   # teal -> sand
    c3, c4 = np.array([0.00, 0.00, 0.16]), np.array([0.67, 0.18, 0.10])   # ink -> rust
    col = c1 + (c2 - c1) * np.clip(fn * fn * 4, 0, 1)[..., None]
    col = col + (c3 - col) * qn[..., None] * 0.9
    col = col + (c4 - col) * np.clip(np.abs(rn - 0.5) * 1.6, 0, 1)[..., None] * 0.7
    shade = (fn ** 3 + 0.6 * fn ** 2 + 0.5 * fn)[..., None]
    col = np.clip(col * (0.35 + 1.1 * shade), 0, 1) ** (1 / 1.2)
    Image.fromarray((col * 255).astype(np.uint8)).save(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
