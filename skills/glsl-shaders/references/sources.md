# Sources (opened while writing this skill, 2026-12)

## Language rules (portable subset)
- https://registry.khronos.org/OpenGL/specs/es/2.0/GLSL_ES_Specification_1.00.pdf — ES 1.00: `%`, shifts and bitwise operators reserved/illegal; `switch`/`unsigned` reserved; highp optional in fragment shaders (`GL_FRAGMENT_PRECISION_HIGH`). (Only sections 1–5 were readable through the fetch tool.)
- https://registry.khronos.org/OpenGL/specs/es/3.0/GLSL_ES_Specification_3.00.pdf — `#version 300 es` must be the first line; no `#version` = 1.00; 3.00 and 1.00 shaders cannot be linked together.
- https://registry.khronos.org/webgl/specs/latest/1.0/index.html — WebGL1 accepts GLSL ES 1.00 only; `for` loops must follow Appendix A; `while`/`do-while` disallowed; only Appendix A indexing forms.
- https://math.hws.edu/graphicsbook/c6/s3.html — readable summary of the ES 1.00 loop/index restrictions (constant init/bound, loop variable not modified, index = constants and loop variables).
- Built-in availability (round, trunc, tanh, inverse, determinant, isnan, fma, mat2x2, array constructors, implicit int→float) was established empirically with glslangValidator in this repo, not from prose.

## ShaderToy
- https://www.shadertoy.com/howto — input uniforms (`iResolution`, `iTime`, `iTimeDelta`, `iFrame`, `iChannelTime`, `iMouse`, `iDate`, `iSampleRate`, `iChannelResolution`, `iChannelN`), `mainImage` signature, fragCoord range 0.5..res-0.5.

## Techniques
- https://iquilezles.org/articles/distfunctions — 3D SDF primitives and operators (union/subtraction/intersection, round, onion, repetition, elongation, twist).
- https://iquilezles.org/articles/distfunctions2d — 2D SDFs (circle, box, rounded box, segment, hexagon, star5, equilateral triangle, heart, ring, arc).
- https://iquilezles.org/articles/smin — polynomial (quadratic, cubic) and exponential smooth minimum; k = blend size.
- https://iquilezles.org/articles/rmshadows — soft shadow `res = min(res, k*h/t)` and the improved variant.
- https://iquilezles.org/articles/normalsSDF — central-difference and tetrahedron normals; non-inlining loop trick (`min(iFrame,0)`).
- https://iquilezles.org/articles/palettes — cosine palette formula and the preset parameter sets.
- https://iquilezles.org/articles/warp — domain warping `fbm(p + 4*fbm(...))` with offset constants.
- https://thebookofshaders.com/12/ — cellular noise: 3x3 neighbour search, min distance, Worley 1996 credit.
- https://thebookofshaders.com/13/ — fBm, lacunarity/gain, turbulence (abs) and ridge noise.
- https://raw.githubusercontent.com/stegu/webgl-noise/master/src/noise2D.glsl and https://raw.githubusercontent.com/stegu/webgl-noise/master/LICENSE — 2D simplex noise source (Ashima Arts / Stefan Gustavson, MIT).

## Colour
- https://nayuki.io/page/srgb-transform-library — exact sRGB transfer functions and thresholds.
- https://bruop.github.io/tonemapping — Reinhard operator; gamma correction after tone mapping.
- https://scrapbox.io/0b5vr/ACES_Filmic_Tonemapping — Narkowicz ACES fit `(2.51x²+0.03x)/(2.43x²+0.59x+0.14)`.

## Hosts (porting)
- https://threejs.org/docs/pages/ShaderMaterial.html.md — uniforms `{ value }`, `glslVersion`, built-ins prepended unless RawShaderMaterial, `defines`.
- https://threejs.org/docs/pages/RawShaderMaterial.html — nothing is prepended.
- three.js r187 source `src/renderers/webgl/WebGLProgram.js` (npm package three@0.187.0, read locally) — ShaderMaterial is compiled as `#version 300 es` with `#define gl_FragColor pc_fragColor` / `texture2D texture` unless `glslVersion` is GLSL3; prepended uniforms/attributes; `linearToOutputTexel` for `colorspace_fragment`.
- https://p5js.org/reference/p5/createShader/ — createShader(vert, frag); only filter shaders work in 2D mode.
- https://p5js.org/reference/p5/createFilterShader — `tex0`, `canvasSize`, `texelSize`, `vTexCoord`; used with `filter()`.
- https://p5js.org/zh-Hans/tutorials/intro-to-shaders — p5 default vertex shader attribute/uniform names (`aPosition`, `aTexCoord`, `uModelViewMatrix`, `uProjectionMatrix`).
- https://p5js.org/reference/p5/setAttributes/ — WebGL2 requested by default, falls back to WebGL1.
- https://p5js.org/reference/p5/webglVersion/ — `webglVersion` constant.
- https://p5js.org/reference/p5/createFramebuffer/ — WEBGL-only framebuffers, `format: FLOAT/HALF_FLOAT`, texture filtering.
- https://derivative.ca/UserGuide/Write_a_GLSL_TOP — `layout(location = 0) out vec4 fragColor`, `TDOutputSwizzle`, `vUV`, `sTD2DInputs`, `uTD2DInfos[i].res = (1/w,1/h,w,h)`, `uTDOutputInfo`, GLSL 4.60, do not write `#version`.
- https://docs.derivative.ca:443/GLSL_TOP — GLSL TOP parameters: Vectors (uniforms), pixel format `rgba32float`, Input Extend Mode, Info DAT for errors.
- https://nvoid.gitbooks.io/introduction-to-touchdesigner/content/GLSL/12-6-Importing-Shadertoy.html — ShaderToy → TD steps (iChannel → sTD2DInputs, time via `absTime.seconds`, iFrame via `absTime.frame`, Feedback TOP for buffers).
- https://docs.isf.video/primer_chapter_2 — ISF JSON header, `isf_FragNormCoord`, `TIME`, `RENDERSIZE`, `IMG_THIS_PIXEL`, `IMG_NORM_PIXEL`, `gl_FragColor`.
- https://hydra.ojack.xyz/docs/docs/learning/extending-hydra/glsl — Hydra `setFunction` types (src, coord, color, combine, combineCoord) and their variables.

## Shader Park
- npm package shader-park-core 0.2.8 (README and `dist/shader-park-core.esm.js`, read locally): `sculptToGLSL`, `sculptToFullGLSLSource`, the `#version 300 es` header and footer, `input()` naming from the variable declaration, `repeatRadial`, `mirrorN`, `grid` and the other sculpt functions. No web page opened.

## Vertex shader art
- https://webglfundamentals.org/webgl/lessons/webgl-drawing-without-data.html — vertexId as a float attribute in WebGL1, circles/triangles/grids from the id, aspect correction, point size limits.
- https://ossia.io/score-docs/processes/vertex-shader-art.html — ossia score's Vertex Shader Art process.
- https://ossia.io/score-docs/reference/languages/vertex-shader-art.html — input/output names (`vertexId`, `time`, `resolution`, `mouse`, `v_color`), primitive modes and the JSON header.

## glslViewer and KodeLife (2026-12-14)
- https://github.com/patriciogonzalezvivo/glslViewer/wiki/Using-GlslViewer — command-line flags (`--headless`, `-w`, `-h`, `-e`, `-E`, `-D`, `-I`), textures as `u_texN` and named textures.
- https://github.com/patriciogonzalezvivo/glslViewer/wiki/Interacting-with-GlslViewer — console commands (`screenshot`, `secs`, `frames`, `record`, `define`, `buffers`, `wait`).
- https://github.com/patriciogonzalezvivo/glslViewer/wiki/GlslViewer-UNIFORMS — uniform names and types.
- https://github.com/patriciogonzalezvivo/glslViewer/wiki/GlslViewer-DEFINES — `BUFFER_N`, `DOUBLE_BUFFER_N`, platform, scene and model defines.
- https://github.com/patriciogonzalezvivo/glslViewer/wiki/Multiple-render-passes-and-Buffers — one-file passes with `#ifdef BUFFER_N`, `BACKGROUND`, `POSTPROCESSING`.
- https://www.github.com/patriciogonzalezvivo/glslViewer/wiki — wiki index.
- https://cdn.jsdelivr.net/gh/patriciogonzalezvivo/glslviewer@main/README.md — README (features; points to the wiki for install).
- https://hexler.net/kodelife/manual/parameters — KodeLife parameter categories (built-in vs constant).
- https://hexler.net/docs/kodelife-parameters-built-in — KodeLife built-in parameters (time, frame, previous frame, previous render pass, audio, input).
- https://gist.github.com/keijiro/07eea800c0758a7f81871fb9d81f7cc1 — a KodeLife sketch header (`#version 150`, `time`, `resolution`, `spectrum`, `prevFrame`, `out vec4 fragColor`); read for names only.
- https://gist.github.com/CharStiles/b3df69a4e4a31a943a2153db550a606f — a KodeLife sketch with the `in VertexData` block and `prevFrame`; read for names only.

## HLSL porting (ShaderTool)
- https://raw.githubusercontent.com/terkelg/awesome-creative-coding/master/README.md — ShaderTool entry: "Modern shader IDE for programmers and FX artists", Windows.
- https://store.steampowered.com/app/314720/ — ShaderTool store page: developers, publisher, release date, Windows 7/8/8.1 + DX11 / OpenGL 4.3, HLSL/GLSL editors, node pipeline, audio input, export for DirectX/OpenGL apps, "FINAL STATUS".
- HLSL semantics in the mapping table (row-filled matrix constructors, component-wise `*`, `fmod` sign) were checked empirically with glslangValidator's HLSL front end, spirv-dis and spirv-cross in this repo, not taken from prose.

## Lygia-style modular GLSL (2026-12-15)
- https://raw.githubusercontent.com/patriciogonzalezvivo/lygia/main/README.md — how to include it, local clone vs the lygia.xyz resolver (`resolveLygia`, `resolveLygiaAsync`, versioned paths), bundler plugins, dual license and how sponsors/contributors get the Patron license.
- https://raw.githubusercontent.com/patriciogonzalezvivo/lygia/main/LICENSE.md — Prosperity Public License 3.0.0: noncommercial use, a 30-day commercial trial per company.
- https://raw.githubusercontent.com/patriciogonzalezvivo/lygia/main/DESIGN.md — one function per file, collection files, multi-language files, header fields, `FNC_` guards, `#define` options prefixed with the function name, argument order.
No Lygia code was copied; `examples/modular/lib/` is written for this repo.

## Path tracing (2026-12-21)
- https://pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/Path_Tracing.html — paths built from the camera one
  vertex at a time, the per-vertex factor f |cos| / pdf, emission added where a path hits an emitter, Russian
  roulette (stop with probability q, weight survivors by 1/(1-q); unbiased because every term can still be reached).
- https://raytracing.github.io/books/RayTracingInOneWeekend.html — Lambertian scattering as normal + random unit
  vector, the zero-vector edge case, shadow acne and ignoring hits closer than 0.001, gamma 2 output. No code copied;
  `examples/path-tracer.frag` is written for this repo (Wichmann-Hill random numbers are the 1982 published algorithm).

- https://pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/A_Better_Path_Tracer (2026-12-21) — one light
  sample and one BSDF sample per non-specular vertex, power-heuristic weights for each, emission from a BSDF-sampled
  ray that hits a light weighted by its MIS weight, emission added unweighted at depth 0 and after a specular bounce.
- https://pbr-book.org/4ed/Monte_Carlo_Integration/Improving_Efficiency (2026-12-21) — the MIS estimator, the balance
  heuristic and the power heuristic with exponent 2; Russian roulette never reduces variance, only cost.

- https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission.html (2026-12-21) — Snell's law
  with relative IOR, the refracted direction, the dielectric Fresnel terms r_par and r_perp with F = (r_par^2 +
  r_perp^2)/2, total internal reflection when sin^2(theta_t) >= 1, inverting eta when the ray starts inside.

## Mandelbulb (2026-12-17)
- https://mathworld.wolfram.com/Mandelbulb.html — definition of the n-th spherical (triplex) power with r, phi = arg(x + iy), theta = arccos(z/r), and the iteration v -> v^n + c from 0.
- https://blog.hvidtfeldts.net/index.php/2011/09/distance-estimated-3d-fractals-v-the-mandelbulb-different-de-approximations/ — the running scalar derivative dr = n r^(n-1) dr + 1, DE = 0.5 ln(r) r / dr, gradient-based alternatives and their relative cost, and the caveat that all of them are approximations. Read only; no code copied.
- https://en.wikipedia.org/wiki/Mandelbulb — history (White and Nylander, 2009), power 8 as the usual choice; its formulas did not come through, so MathWorld's are the ones used.

## Kuwahara filters (2026-12-21)
- https://umsl.edu/~kangh/Papers/kang_cgf09.pdf -- Kyprianidis, Kang, Doellner, "Image and Video Abstraction by
  Anisotropic Kuwahara Filtering" (2009): classic filter and its instability and blocks, Papari's generalized filter
  (N sectors, weights 1/(1+s)^q, q = 8), smoothed structure tensor (sigma 2), anisotropy A, ellipse axes with alpha = 1,
  parameters N = 8, q = 8, alpha = 1. Formulas used, no code copied.
- https://www.umsl.edu/~kangh/Papers/kang-tpcg2010.pdf -- Kyprianidis, Semmo, Kang, Doellner, "Anisotropic Kuwahara
  Filtering with Polynomial Weighting Functions" (2010): sector weight ((x + zeta) - eta y^2)^2, zeta = 2/r, eta from
  the zero-crossing angle, normalisation under a radial Gaussian, blend weights. Formulas used, no code copied.

## XDoG (2026-12-21)
- https://users.cs.northwestern.edu/~sco590/winnemoeller-cag2012.pdf -- Winnemoeller, Kyprianidis, Olsen, "XDoG: An
  eXtended difference-of-Gaussians compendium" (2012): DoG with tau, the p form (1 + p) G_sigma - p G_k sigma, k = 1.6,
  the soft threshold with eps and phi, parameter ranges in Lab units, the flow-based DoG (structure tensor sigma_c,
  1D DoG across edges, line integral convolution sigma_m). Formulas used, no code copied.

## Depth of field (2026-12-23)
- https://developer.nvidia.com/gpugems/gpugems/part-iv-image-processing/chapter-23-depth-field-survey-techniques --
  Demers, "Depth of Field: A Survey of Techniques", GPU Gems ch. 23: thin-lens CoC = |a f (z - z_f) / (z (z_f - f))|,
  distributed ray tracing, accumulation buffer, layers, forward-mapped (scatter) z-buffer blending only into farther
  pixels, reverse-mapped (gather) mip blur and its artifacts (foreground not blurring over a sharp midground, bilinear
  blocks, in-focus pixels bleeding). Formula used; the scatter-as-gather weighting and depth rule are our own.

## CRT look (2026-12-24)
- https://docs.libretro.com/shader/crt_royale/ -- libretro docs, CRT-Royale: Gaussian and generalised Gaussian
  scanline beams, aperture grille / slot / shadow masks with typical triad pitches and a 2-pixel minimum triad,
  phosphor bloom to win back the brightness the mask takes, halation and diffusion, spherical and cylindrical
  curvature, sRGB framebuffers to avoid banding. No code read or copied.
- https://gamedeveloper.com/programming/shader-tutorial-crt-emulation -- Svyatoslav Cherkasov, "Shader tutorial:
  CRT emulation" (Game Developer, 2014): per-column RGB mask with leak coefficients, darkened scanline rows,
  brightness and contrast after the mask, an external bloom pass. Ideas only; our beam normalisation, mask boost,
  curvature and aberration formulas are our own.
