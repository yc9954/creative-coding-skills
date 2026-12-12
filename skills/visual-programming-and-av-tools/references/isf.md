# ISF (Interactive Shader Format)

An ISF file is a GLSL fragment shader whose first thing is a `/* { JSON } */` comment that tells the
host (VDMX, Resolume and others) what controls to show.

## Header keys
- `ISFVSN` (spec version, "2"), `VSN` (your file version), `DESCRIPTION`, `CREDIT`, `CATEGORIES`.
- `INPUTS`: list of `{NAME, TYPE, DEFAULT, MIN, MAX, LABEL}`. Types: `event` (momentary bool), `bool`,
  `long` (popup: `VALUES` + `LABELS`), `float`, `point2D`, `color` (RGBA float array), `image`,
  `audio`, `audioFFT` (audio arrive as images: rows = channels).
- `PASSES`: multi-pass rendering, each with `TARGET` (buffer name), `PERSISTENT` (keep between frames,
  for feedback), `FLOAT`, `WIDTH`/`HEIGHT` expressions using `$WIDTH`, `$HEIGHT` and input names.
- `IMPORTED`: images loaded from files next to the shader.

## What the host declares for you
`TIME`, `TIMEDELTA`, `FRAMEINDEX`, `RENDERSIZE` (vec2), `PASSINDEX`, `DATE` (vec4),
`isf_FragNormCoord` (0..1, origin bottom-left), and the functions `IMG_PIXEL(img, pixelCoord)`,
`IMG_NORM_PIXEL(img, normCoord)`, `IMG_SIZE(img)`. Write `gl_FragColor` in `main()`.

## Converting
`scripts/isf.py convert in.fs out.frag` maps those names onto ShaderToy-style uniforms (`iTime`,
`iResolution`, `iFrame`, `iTimeDelta`) with `#define`s, turns every input into a `const` set to its
default (or `--set name=value`), and refuses image/audio inputs and multi-pass files. The result renders
with `scripts/render.mjs` (headless WebGL1) and validates with `glslangValidator`. Going the other way
(ShaderToy → ISF) is the same mapping reversed: rename `iTime`→`TIME`, `iResolution.xy`→`RENDERSIZE`,
`fragCoord`→`gl_FragCoord.xy`, wrap `mainImage` in `main`, and add a header listing the tweakables.

## Gotchas
- The JSON must be strict (no trailing commas, double quotes) or the host won't load the file.
- Input names become GLSL identifiers: no spaces, no clashes with GLSL keywords.
- `long` inputs are ints in GLSL: compare with `==`, not with floats.
- Keep generators resolution-independent (use `RENDERSIZE`), because the host decides the size.
