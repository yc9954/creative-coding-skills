#!/usr/bin/env python3
"""Gray-Scott reaction-diffusion (Karl Sims' formulation) on a wrapped grid, coloured with an OKLab
gradient.  python3 reaction_diffusion.py --preset coral --seed 1 --out rd.png
  A' = A + (dA*lap(A) - A*B^2 + f*(1-A)) * dt
  B' = B + (dB*lap(B) + A*B^2 - (k+f)*B) * dt        dA=1.0, dB=0.5, dt=1.0"""
import argparse
import time
import numpy as np
from PIL import Image

PRESETS = {                       # (feed f, kill k)
    "coral": (0.0545, 0.062),     # Karl Sims: coral growth
    "mitosis": (0.0367, 0.0649),  # Karl Sims: dividing spots
    "maze": (0.029, 0.057),       # Pearson theta-ish: connected stripes / labyrinth
    "worms": (0.046, 0.065),      # Pearson mu: worms -> parallel stripes
    "spots": (0.030, 0.062),      # stable dots
    "holes": (0.039, 0.058),      # negative spots
}


def lap(Z):
    """3x3 Laplacian, weights: centre -1, edge-neighbours 0.2, diagonals 0.05 (wraps around)."""
    up, dn = np.roll(Z, 1, 0), np.roll(Z, -1, 0)
    return (0.2 * (up + dn + np.roll(Z, 1, 1) + np.roll(Z, -1, 1))
            + 0.05 * (np.roll(up, 1, 1) + np.roll(up, -1, 1) + np.roll(dn, 1, 1) + np.roll(dn, -1, 1)) - Z)


def srgb_to_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],     # linear sRGB -> LMS (Ottosson)
               [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],    # LMS^(1/3) -> OKLab
               [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])


def to_oklab(rgb):
    return np.cbrt(srgb_to_lin(rgb) @ M1.T) @ M2.T


def from_oklab(lab):
    return lin_to_srgb((lab @ np.linalg.inv(M2).T) ** 3 @ np.linalg.inv(M1).T)


def oklab_gradient(t, stops):
    """Piecewise-linear gradient through hex stops, interpolated in OKLab (no muddy midpoints)."""
    labs = to_oklab(np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for h in stops]))
    x = np.clip(t, 0, 1) * (len(stops) - 1)
    i = np.minimum(x.astype(int), len(stops) - 2)
    w = (x - i)[..., None]
    return from_oklab(labs[i] * (1 - w) + labs[i + 1] * w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="reaction_diffusion.png")
    ap.add_argument("--preset", choices=PRESETS, default="coral")
    ap.add_argument("--grid", type=int, default=320, help="simulation resolution (upscaled to --size)")
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--steps", type=int, default=6000)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    f, k = PRESETS[a.preset]
    n = a.grid
    A = np.ones((n, n), np.float32)
    B = np.zeros((n, n), np.float32)
    for _ in range(14):        # seed squares with (A, B) = (0.5, 0.25); A=1,B=1 seeds plus extra
        x, y, r = rng.integers(0, n), rng.integers(0, n), rng.integers(3, 8)   # noise can overshoot
        A[max(y - r, 0):y + r, max(x - r, 0):x + r] = 0.5
        B[max(y - r, 0):y + r, max(x - r, 0):x + r] = 0.25
    B += rng.uniform(0, 0.01, B.shape).astype(np.float32) * (B > 0)  # tiny noise breaks symmetry
    t0 = time.time()
    for _ in range(a.steps):
        ABB = A * B * B
        A += 1.0 * lap(A) - ABB + f * (1 - A)
        B += 0.5 * lap(B) + ABB - (k + f) * B
    print(f"{a.steps} steps on {n}x{n} in {time.time() - t0:.1f}s")

    img = Image.fromarray(np.clip(B / max(B.max(), 1e-6), 0, 1) * 255).convert("L")
    v = np.asarray(img.resize((a.size, a.size), Image.BICUBIC), float) / 255   # smooth upscale
    v = np.clip((v - 0.08) / 0.75, 0, 1)                 # contrast: background vs. pattern
    col = oklab_gradient(v, ["#0b1d2a", "#1f5f73", "#e8c07d", "#f7efe1"])
    Image.fromarray((col * 255).astype(np.uint8)).save(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
