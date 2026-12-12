"""Stable Fluids (Jos Stam) on a periodic 2D grid in vectorized numpy. Same step structure as Stam's
"Real-Time Fluid Dynamics for Games" (add forces -> diffuse -> project -> self-advect -> project, then
add dye -> advect dye), but the projection is solved exactly with an FFT, using the wavenumbers of the
central difference so the discrete divergence really goes to ~0. Also measures Stam's 20-iteration
Gauss-Seidel projection on the same field for comparison.
Usage: python3 stable_fluids.py --out stable_fluids.png"""
import argparse
import numpy as np
from PIL import Image

N = 256                                          # grid cells per side, domain [0,1)^2, h = 1/N
DT, VISC, STEPS = 0.08, 1e-5, 150
k = 2 * np.pi * np.fft.fftfreq(N, d=1.0 / N)
KX, KY = np.meshgrid(k, k, indexing='ij')
SX, SY = np.sin(KX / N) * N, np.sin(KY / N) * N   # symbol of the central difference (i*sin(kh)/h)
S2 = SX ** 2 + SY ** 2
S2[S2 == 0] = 1.0                                # mean flow / Nyquist modes: leave untouched


def div_c(u, v):
    """Central-difference divergence, the same operator Stam's project() uses."""
    return (np.roll(u, -1, 0) - np.roll(u, 1, 0) + np.roll(v, -1, 1) - np.roll(v, 1, 1)) * 0.5 * N


def project_fft(u, v):
    uh, vh = np.fft.fft2(u), np.fft.fft2(v)
    dot = (SX * uh + SY * vh) / S2               # remove the gradient part: u -= grad(p)
    return np.real(np.fft.ifft2(uh - SX * dot)), np.real(np.fft.ifft2(vh - SY * dot))


def project_gs(u, v, iters=20):
    """Stam's projection (Gauss-Seidel on the compact 5-point Laplacian, Jacobi-ordered here)."""
    h = 1.0 / N
    div = -0.5 * h * (np.roll(u, -1, 0) - np.roll(u, 1, 0) + np.roll(v, -1, 1) - np.roll(v, 1, 1))
    p = np.zeros_like(u)
    for _ in range(iters):
        p = (div + np.roll(p, 1, 0) + np.roll(p, -1, 0) + np.roll(p, 1, 1) + np.roll(p, -1, 1)) / 4
    return (u - 0.5 * (np.roll(p, -1, 0) - np.roll(p, 1, 0)) / h,
            v - 0.5 * (np.roll(p, -1, 1) - np.roll(p, 1, 1)) / h)


def diffuse_fft(x, diff):
    """Implicit diffusion (x - dt*diff*lap x = x0), exact in Fourier space: stable for any dt."""
    return np.real(np.fft.ifft2(np.fft.fft2(x) / (1 + DT * diff * (KX ** 2 + KY ** 2))))


def advect(d0, u, v):
    """Semi-Lagrangian: trace each cell centre back along the velocity, bilinear sample (wraps)."""
    I, J = np.meshgrid(np.arange(N), np.arange(N), indexing='ij')
    x = I - DT * N * u
    y = J - DT * N * v
    i0, j0 = np.floor(x).astype(int), np.floor(y).astype(int)
    s, t = x - i0, y - j0
    i0, j0, i1, j1 = i0 % N, j0 % N, (i0 + 1) % N, (j0 + 1) % N
    return ((1 - s) * ((1 - t) * d0[..., i0, j0] + t * d0[..., i0, j1]) +
            s * ((1 - t) * d0[..., i1, j0] + t * d0[..., i1, j1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='stable_fluids.png')
    a = ap.parse_args()
    u, v = np.zeros((N, N)), np.zeros((N, N))
    dye = np.zeros((3, N, N))
    I, J = np.meshgrid(np.arange(N), np.arange(N), indexing='ij')
    jets = [(0.20, 0.32, 0.9, 0.5, (1.0, 0.35, 0.1)),   # (x, y, dir u, dir v, colour)
            (0.80, 0.32, -0.9, 0.5, (0.1, 0.55, 1.0)),
            (0.50, 0.85, 0.08, -1.0, (1.0, 0.85, 0.2))]
    ratios = []
    for step in range(STEPS):
        if step < 110:
            for cx, cy, ju, jv, col in jets:
                wob = 0.25 * np.sin(step * 0.06 + cx * 9)
                blob = np.exp(-((I - cx * N) ** 2 + (J - cy * N) ** 2) / (2 * (N * 0.018) ** 2))
                u += DT * blob * 2.0 * (ju + wob * jv)
                v += DT * blob * 2.0 * (jv - wob * ju)
                dye += DT * np.array(col)[:, None, None] * blob * 4.0
        u, v = diffuse_fft(u, VISC), diffuse_fft(v, VISC)
        u, v = project_fft(u, v)
        u, v = advect(np.stack([u, v]), u, v)
        before = np.abs(div_c(u, v)).mean()
        u, v = project_fft(u, v)
        ratios.append(np.abs(div_c(u, v)).mean() / before)
        dye = advect(dye, u, v) * 0.998
    ug, vg = advect(np.stack([u, v]), u, v)        # one more advected (divergent) field for comparison
    b = np.abs(div_c(ug, vg)).mean()
    gs = np.abs(div_c(*project_gs(ug, vg, 20))).mean() / b
    gs200 = np.abs(div_c(*project_gs(ug, vg, 200))).mean() / b
    ff = np.abs(div_c(*project_fft(ug, vg))).mean() / b
    print(f'stable fluids {N}x{N} periodic, {STEPS} steps, dt={DT}')
    print(f'  mean |div u| after/before projection (FFT, every step): worst {max(ratios):.2e}')
    print(f'  same field: FFT {ff:.2e} | Stam GS 20 iters {gs:.3f} | GS 200 iters {gs200:.3f}')
    assert max(ratios) < 1e-10 and gs200 < gs < 1.0
    img = dye.transpose(2, 1, 0)[::-1]           # (x, y up) -> image rows
    img = 1 - np.exp(-2.2 * img)
    img = np.clip(img + np.array([0.03, 0.03, 0.06]) * (1 - img.max(-1, keepdims=True)), 0, 1)
    Image.fromarray((img ** (1 / 1.2) * 255).astype(np.uint8)).resize((800, 800), Image.BICUBIC).save(a.out)
    print('wrote', a.out)


if __name__ == '__main__':
    main()
