# Image filters on an input picture (Kuwahara family, XDoG lines)

`examples/kuwahara.frag` reads a picture from `iChannel0` and turns it into flat painted patches while
keeping edges. Render on any image with

```bash
node scripts/render.mjs examples/kuwahara.frag --image photo.png --size 800x600 --out painted.png
```

`--image` resizes the file to the output size and binds it with NEAREST filtering, so
`texture(iChannel0, (fragCoord + offset) / iResolution.xy)` with whole-pixel offsets reads exact texels.
In ShaderToy, bind a picture to iChannel0 and set its filter to nearest; in three.js pass a texture with
`NearestFilter`; in TouchDesigner use a GLSL TOP with the picture as input 0.

## The three filters

| MODE | Filter | Windows | Output |
| --- | --- | --- | --- |
| 0 | classic Kuwahara | four (R+1)x(R+1) squares that share the pixel's row and column | mean of the square with the smallest variance |
| 1 | generalized (Papari) | 8 smooth sectors of a disc of radius R, polynomial weights (Kyprianidis 2010) under a radial Gaussian | sector means weighted by 1 / (1 + 255 s)^Q |
| 2 | anisotropic (Kyprianidis 2009) | the same sectors on an ellipse stretched along the local edge | same blend |

- Sector weight before normalisation: `max(0, (x + zeta) - eta y^2)^2` in the sector's own frame, with
  `zeta = 2/R` and `eta = (zeta + cos t) / sin^2 t`, `t = 3 pi / (2N)` (eta = 3.77 for N = 8). Dividing by the sum
  over sectors and multiplying by `exp(-3.125 r^2)` (r in units of the radius) makes the sectors split a Gaussian.
- Structure tensor: Sobel derivatives of R, G and B, products summed over the channels, smoothed with a Gaussian
  of sigma 2 (9x9). Edge direction = eigenvector of the smaller eigenvalue, `(l1 - E, -F)`.
  Anisotropy `A = (l1 - l2)/(l1 + l2)`; half axes `a = R (alpha + A)/alpha` along the edge, `b = R alpha/(alpha + A)`
  across it. `alpha = 1` allows 2:1 each way.
- `Q` sets how hard the blend picks the calmest sector: Q = 0 is a Gaussian blur (checked), Q = 8 is the papers'
  choice. The papers' standard deviations are in 0..255 units. With colours in 0..1 and no rescaling, Q = 8 barely
  selects: the step-edge test blurred to 2.6 px instead of 0.8 px. The example multiplies by `SIGMA_SCALE` = 255.

## What the checks showed (`scripts/check_kuwahara.py`)
- On a noisy step edge all three keep the edge at 0.8 px (10-90%) and cut the noise from 12.7 to about 1.8 levels;
  a 13x13 box blur gets the noise to 1.0 but widens the edge to 10.5 px.
- A 1-pixel line: the classic filter keeps exactly 7/49 = 14.3% of its contrast, because the line runs through all
  four squares on its own column (beside it, the clean side wins). Generalized keeps 6.5%; anisotropic 22%, since its
  ellipse lies along the line. Fine detail is what these filters remove; that is the painted look.
- Stripes at 30 degrees under noise: the tensor's direction is 1.3 degrees off (median). Anisotropic keeps 98% of
  the stripe contrast with RMS error 6.6 levels; generalized 83% and 25.1; a box blur of the same size erases them.
- The classic filter's square choice flips on near-ties: in fp32 vs fp64, 0.01% of values differed (up to 11 levels).
  The papers name this instability and the square-shaped blocks as its weaknesses.

## Cost
Classic: (2R+1)^2 reads. Sectors: up to (4R+1)^2 reads with N weights each; anisotropic adds 81 x 8 reads for the
tensor. Here (llvmpipe) a 400x300 frame at R = 6 took under a second in every mode. On a GPU, compute the tensor
in its own pass at reduced size, as the paper does, for video.

# XDoG line drawing (`examples/xdog.frag`)

Winnemoeller, Kyprianidis and Olsen (2012) turn a difference of Gaussians into a stylisation tool:

- `S = (1 + p) G_sigma * L - p G_(1.6 sigma) * L`, the blur plus p times the DoG. p sharpens without moving the
  average brightness (p = tau / (1 - tau) of the older `G_sigma - tau G_k sigma` form).
- `T = 1` where `S >= eps`, else `1 + tanh(phi (S - eps))`. Small phi gives grey ramps, large phi near-binary ink.
- The paper's numbers are for Lab L* in 0..100 (eps around 70-100, phi around 0.01-10, sigma about 1.4, p 15-22
  for lines). With luminance in 0..1 divide eps by 100 and multiply phi by 100. Start eps near the picture's
  midtone: on the dark metaball render eps 0.6 left almost everything black.
- MODE 0 is the isotropic 2D version. MODE 1 runs the DoG in 1D across the edge (structure tensor, sigma 2) and
  averages it along the edge with a Gaussian of SIGMA_M. It follows a straight tangent line, not the curved flow
  line of the paper's flow-based DoG, so it costs one pass; very curved edges get less smoothing than FDoG gives.
- `COLOR 1` multiplies the result onto the input colours. Kuwahara first, then XDoG with COLOR 1, gives the
  cartoon look of the gallery picture (`gallery/glsl-shaders/xdog.png`, eps 0.35).
- GLSL ES 1.00 has no `tanh`; the example defines `tanh_` as `sign(x) (1 - e) / (1 + e)` with `e = exp(-2|x|)`.

What `scripts/check_xdog.py` measured:
- GPU = NumPy reference within 0.5/255 in both modes.
- A flat field of value c comes out as exactly `T(c)` (the DoG of a constant is 0), and a linear ramp crosses 0.5
  at the predicted pixel (x = 71.97 and 72.03 against 72.00), because the DoG of a linear function is also 0.
- An edge between two light greys (0.7 and 0.9, both above eps 0.65) gets a line only from the sharpening: none at
  p = 0, 3 px on the darker side at sigma 1, 6 px at sigma 2. Line width follows sigma.
- Noise: with noise 0.025 the isotropic version leaves 1.31% dark specks away from a slanted edge, the edge-aligned
  one 0%, both keep the line in every row. In flat noise near eps, p = 0 / 20 / 60 draws 0 / 8.7 / 32.7% of pixels
  dark: p amplifies noise into texture (as on the noisy path-traced walls), so denoise or abstract first.

