# Fluids for art: Stable Fluids, PBF, SPH-lite

## Stable Fluids (Jos Stam) — grid, smoke/ink look
Per step (Stam, "Real-Time Fluid Dynamics for Games", GDC 2003):
- **vel_step**: add forces → diffuse (implicit, Gauss-Seidel, `a = dt*visc*N*N`, divide by `1+4a`)
  → **project** → self-advect (semi-Lagrangian: trace back `x - dt*N*u`, bilinear sample)
  → **project** again.
- **dens_step**: add source → diffuse → advect along the velocity.
- **project**: `div = -0.5 h (du/dx + dv/dy)` (central differences), solve `4p - sum(nbrs) = div`
  (20 GS sweeps in the paper), `u -= 0.5 (p[i+1]-p[i-1]) / h`.
- `set_bnd`: walls flip the normal velocity component in the ghost layer; corners average.
Unconditionally stable for any dt, but numerically diffusive (detail smears out over time).

What `examples/stable_fluids.py` does and measured:
- Periodic 256² grid, FFT projection using the central-difference symbol `i sin(k h)/h`, so the
  discrete divergence after projection is ~2e-14 of its value before (machine precision).
- The same advected field projected with Stam's compact-Laplacian iteration lowers the
  central-difference divergence only by ~8 % (20 iterations) and ~35 % (200 iterations): on a
  collocated grid the compact Laplacian does not match the wide (2h) stencil that central
  divergence + central gradient produce, so checkerboard modes survive. It still looks right (the
  large-scale part is removed), but do not expect `div = 0` to print. For walls + exactness use a
  staggered (MAC) grid; for art, periodic + FFT is simple and exact.
- Look: inject dye and velocity in soft Gaussian blobs, wobble the jet direction with a slow sine,
  tone-map dye with `1 - exp(-k*dye)`. Stop injecting before everything mixes to brown.
- Vorticity confinement (not implemented here) restores small swirls lost to diffusion.

## Position Based Fluids (Macklin & Mueller 2013) — particles, splashy liquid
Per frame: apply gravity, predict `p = x + dt v`, find neighbours, then K iterations of:
- density `rho_i = sum_j W_poly6(p_i - p_j, h)`; constraint `C_i = rho_i / rho0 - 1`;
- `lambda_i = -C_i / (sum_k |grad_pk C_i|² + eps)` (eps = CFM relaxation: avoids blow-ups when a
  particle has few neighbours);
- `dp_i = (1/rho0) sum_j (lambda_i + lambda_j + s_corr) grad W_spiky(p_i - p_j, h)` with the Spiky
  gradient (does not vanish near r = 0, prevents clumping) and artificial pressure
  `s_corr = -k (W(r)/W(dq))^n` (small k, unit-dependent: 1e-4 here in metres; n = 4; dq = 0.2 h here): anti-clumping
  near the surface, gives a surface-tension look;
- clamp to the box;
then `v = (p - x)/dt`, XSPH viscosity `v_i += c sum_j (v_j - v_i) W`, `x = p`.
2D kernel constants: poly6 `4/(pi h^8) (h²-r²)³`, spiky gradient `-30/(pi h^5) (h-r)² r_hat`.
Measured in `examples/pbf.py` (600 particles, dam break): mean compression error at one frame falls
3.9 % → 2.1 % → 1.1 % for 0 → 4 → 16 iterations. Use a spatial hash grid (cell = h) beyond ~2 k
particles; the example uses brute-force pairs once per frame.

## SPH-lite (when PBF is overkill)
Pressure as a stiff spring on density (`P = k (rho - rho0)`), force `-sum m (Pi + Pj)/(2 rho_j) grad W`,
plus viscosity. Explicit, so it needs small dt; PBF tolerates big steps. Fine for blobby metaballs.

## Rendering particle fluids
Splat particles into a density grid and threshold (metaballs), or draw circles coloured by speed
(as in pbf.py). For screen-space liquid in WebGL see the glsl-shaders skill.
