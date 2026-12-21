# 3D Gaussian splatting (rendering)

Captured scenes (phone scans, Luma, Polycam, Postshot, the reference trainer) increasingly ship as Gaussian
splats rather than meshes: a few hundred thousand to millions of soft, coloured, anisotropic blobs. This skill's
`examples/gaussian_splats/splats.py` implements the rendering half in NumPy, so the maths can be read and checked;
real-time viewers do the same per frame on the GPU (PlayCanvas reads splat PLY files natively).

## The model (Kerbl, Kopanas, Leimkuehler, Drettakis 2023)
- Each splat: mean mu, covariance `Sigma = R S S^T R^T` (unit quaternion w, x, y, z and three scales), opacity,
  colour from spherical harmonics (degree 0 = a plain colour; higher degrees make it depend on view direction).
- Screen covariance `Sigma' = J W Sigma W^T J^T`: W the view rotation, J the Jacobian of the perspective
  projection at the splat's camera-space centre (the local affine approximation of EWA splatting); keep the 2x2.
- Sort by depth, composite front to back per pixel: `C = sum c_i a_i prod_{j<i} (1 - a_j)`,
  `a_i = opacity_i exp(-1/2 d^T Sigma'^-1 d)`. GPU rasterizers split the screen into 16x16 tiles, duplicate each
  splat per tile it touches, radix-sort by (tile, depth) and stop a pixel when its transmittance runs out.
- Activations: sigmoid for opacity, exp for scales, normalised quaternion.

## File format (PLY, as trainers export it)
`x y z` (often `nx ny nz` too), `f_dc_0..2`, `f_rest_0..44` (degree 1-3 SH, 45 floats), `opacity` (a logit),
`scale_0..2` (logs), `rot_0..3` (w first). Colour from degree 0: `0.5 + C0 f_dc` with `C0 = 1/(2 sqrt(pi)) =
0.28209479`, the constant of the degree-0 real spherical harmonic. `read_ply` reads binary little-endian files with
float properties and ignores `f_rest_*` (view-dependent colour is not rendered here).

## What the selftest measured (`splats.py --selftest`, 10 checks, a few seconds)
- Quaternions: R R^T = I and det 1 to 1e-15 for 500 random ones; q, -q and 3q give the same rotation.
- Projection: an isotropic sigma 0.2 at distance 10 becomes `(f s / z)^2 I` exactly. Against 400000 points pushed
  through the real perspective, the projected covariance is 0.0% off for a small splat far away and 17.8% off for
  a big one 3 units from the camera: the affine approximation is local, so very close or very large splats are
  drawn wrong in every splat renderer.
- Compositing: front-to-back accumulation equals back-to-front "over" to 3e-16; composited in the wrong order a far
  blue splat shows through a near red one (centre 0.986 blue instead of 0.988 red).
- A faint splat's summed alpha is `o 2 pi sqrt(det Sigma')` minus exactly the share the 1/255 cut removes
  (`1/(255 o)`, 7.8% at opacity 0.05): measured within 0.2%.
- Stopping pixels once T < 0.01 moves them by at most 0.0094 (bound 0.01 x max colour).
- A splat 0.1 px wide falls between pixel centres and vanishes (summed alpha 0.000); adding 0.3 px^2 to the screen
  covariance, as many viewers do, keeps it at about one pixel (1.68). This dilation is not in the paper's text.
- PLY: 4000 splats written and read back to 1.2e-7 through the log, logit and f_dc conversions.
- 12000 splats at 400x300 in about 1 s on the CPU.

## Not covered
Training (differentiable rasterization and densification), view-dependent SH colour, anti-aliased variants
(Mip-Splatting), sorting artifacts when splats pop in depth order between frames, compressed formats.
