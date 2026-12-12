# Colour and "make it look good"

## Cosine palettes (Inigo Quilez)
`color(t) = a + b * cos(2*pi*(c*t + d))`, a, b, c, d are RGB vectors, t in [0, 1].
- a = offset (mean brightness), b = amplitude (contrast), c = frequency (how many cycles over t),
  d = phase per channel (hue shift). With c = 1 the palette loops seamlessly (good for cyclic data).
- IQ's example sets (a, b, c, d):
  - (0.5,0.5,0.5) (0.5,0.5,0.5) (1,1,1) (0.00,0.33,0.67)  rainbow
  - (0.5,0.5,0.5) (0.5,0.5,0.5) (1,1,1) (0.00,0.10,0.20)  warm-cool
  - (0.5,0.5,0.5) (0.5,0.5,0.5) (1,1,1) (0.30,0.20,0.20)
  - (0.5,0.5,0.5) (0.5,0.5,0.5) (1,1,0.5) (0.80,0.90,0.30)
  - (0.5,0.5,0.5) (0.5,0.5,0.5) (1,0.7,0.4) (0.00,0.15,0.20)
  - (0.5,0.5,0.5) (0.5,0.5,0.5) (2,1,0) (0.50,0.20,0.25)
  - (0.8,0.5,0.4) (0.2,0.4,0.2) (2,1,1) (0.00,0.25,0.25)
- Use only a sub-range of t (e.g. 0.15..0.7) to avoid the palette's harshest region.

## OKLab interpolation (Bjorn Ottosson)
- sRGB -> linear (undo gamma) -> LMS (3x3) -> cube root -> OKLab (3x3). Coefficients are in
  `js-snippets.md` and `examples/reaction_diffusion.py`.
- Interpolating in OKLab keeps perceived lightness even: red -> blue passes through a purple instead of
  a dark muddy grey; interpolating gamma-encoded sRGB directly makes mid-tones too dark.
- OKLCh (polar OKLab) is good for hue rotations at constant lightness/chroma; clamp the result to the
  sRGB gamut.

## Curated palettes beat random colours
- Pick 3-6 colours: one dark, one light (often an off-white "paper" like #f2ebdc rather than #fff),
  1-3 saturated accents. Weight them (e.g. 5:3:2:1) instead of using them equally.
- Choose colours **by region** (low-frequency noise or position -> palette index, rank-normalised so
  the weights hold), plus a little per-element jitter. Pure random per element = confetti.
- Colour per *connected structure* (union-find over strands/components) when the eye should follow it.
- Map data through percentiles (1 %..99 %), not min/max, so outliers do not crush contrast.

## Composition heuristics that reliably help
- **Margins**: leave 6-12 % empty border (or bleed deliberately). Crop overhangs to a clean frame.
- **Hierarchy**: one focal area of high density/detail, calmer elsewhere (density-biased seeds,
  weighted Lloyd, a sun/disc, big circles with rings vs small plain ones).
- **Scale variety**: power-law sizes (few large, many small); vary stroke width with importance
  (pipe model for branches, length for flow lines).
- **Controlled randomness**: jittered grids / Poisson samples instead of uniform random; small angle
  and length jitter on regular structures.
- **Contrast**: dark background + light marks or the reverse; avoid mid-grey on mid-grey. Check the
  grayscale stddev (the verify script flags < 3 as blank; good images here score 20-90).
- **Texture**: supersample 2x then downscale with LANCZOS for anti-aliasing in Pillow; add subtle
  grain or paper colour, never pure #000 / #fff.
- **Iterate on seeds**: render 8-16 seeds, keep the best; expose the 2-3 parameters that matter as
  flags. Always LOOK at the output before calling it done.
