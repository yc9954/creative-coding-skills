# Shader Park

Shader Park (shaderpark.com, npm `shader-park-core`, Apache-2.0) lets you write a raymarched SDF sculpture
in a small JavaScript dialect. `sculptToGLSL` runs that code once on the CPU, records every call and emits
GLSL: a `surfaceDistance(p)` function for the geometry and a `shade` function for colour and lighting.
The JS runs only at compile time, so control flow must not depend on per-pixel values: `if` on a GLSL value
or a loop bound taken from `noise()` will not do what plain JS suggests.

Read from the shader-park-core 0.2.8 package (README and `dist/shader-park-core.esm.js`); the API list
below is what the bundle defines, and every call used in `examples/shader-park/coral-bloom.sp.js` was
compiled and rendered here.

## Sculpt code
- **Shapes** (placed at the current space): `sphere(r)`, `box(x, y, z)`, `torus(R, r)`, `cylinder(r, h)`,
  `boxFrame(size, edge)`, `line`, `cone`, `roundCone`, `plane`, `grid(num, scale, roundness)`.
- **Combining** (mode for the shapes that follow): `union()` (default), `difference()`, `intersect()`,
  `blend(k)` (smooth union), `mixGeo(t)`. `shape(() => { ... })()` groups calls into one shape so its
  transforms stay local.
- **Space**: `displace(x, y, z)`, `rotateX/Y/Z(a)`, `getSpace()`, `setSpace(v)`, `mirrorX()`,
  `mirrorN(iterations, scale)`, `repeatRadial(n)` (returns the copy index), `repeatLinear(scale, spacing,
  counts)` (returns `{ index, local }`), `expand(d)`, `shell(t)`.
- **Look**: `color(vec3)`, `metal(m)`, `shine(s)`, `occlusion(amount)`, `lightDirection(x, y, z)`,
  `backgroundColor(...)` (used for the metallic rim glow, not the page background), `noLighting()`.
- **Values**: `time`, `normal` (in colour code), `noise(vec3)`, `fractalNoise`, `nsin`, `ncos`,
  `hsv2rgb`, `rgb2hsv`, `vec2/vec3/vec4`; `+ - * /` on vectors work because the compiler rewrites the
  operators.
- **Uniforms**: `let k = input(value, min, max)` becomes `uniform float k;` (a slider in the editor).
  The name comes from the variable; there is no name argument.
- **Quality**: `setMaxIterations(n)` (raymarch steps), `setStepSize(f)` (fraction of the SDF per step;
  lower it for displaced or blended shapes).

## Output and hosts
`sculptToFullGLSLSource(code)` returns a complete `#version 300 es` fragment shader: header, PBR lighting,
uniforms (`time`, `opacity`, `_scale`, `mouse`, `stepSize`, `resolution` and any `input()`), the starter
library and a `main()` that raymarches from `cameraPosition = (0, 0, -2)` and `discard`s on a miss.
The camera is fixed: rotate the sculpture, not the view.

Other exports (not run here): `sculptToThreeJSMesh` / `sculptToThreeJSMaterial` (a bounding mesh with the
shader), `sculptToMinimalRenderer(canvas, code)` (WebGL2 page), `sculptToTouchDesignerShaderSource`,
`sculptToHydraGLSL`, `sculptToRawSDF4Meshing` (SDF only, for marching cubes), and `dist/shader-park-p5.js`.

## `scripts/sp-to-frag.mjs` (the port used here)
headless-gl is WebGL1, so the ES 3.00 output is ported to a ShaderToy `mainImage`:
- `#version 300 es` removed; `out vec4 pc_fragColor` → `#define pc_fragColor fragColor`; `main()` →
  `mainImage(out vec4 fragColor, in vec2 fragCoord)` (the body still reads `gl_FragCoord`, same value).
- `in vec3 sculptureCenter` → `const vec3(0.0)`, as Shader Park's minimal renderer sets it.
- `time` → `iTime`, `resolution` → `iResolution.xy`; every other uniform → `const` at its default.
- `round()` shim for ES 1.00 when the sculpture uses it.
- `--bg r,g,b` replaces the miss `discard` with a solid colour.
The script fails loudly if Shader Park's output stops matching these patterns (for example after a
version change), instead of emitting a broken shader.
