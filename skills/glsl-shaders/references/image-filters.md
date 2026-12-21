# Image filters on an input picture (Kuwahara family)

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
