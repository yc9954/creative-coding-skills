# GLSL in TouchDesigner (GLSL TOP, GLSL MAT)

Source: docs.derivative.ca "Write a GLSL TOP", "Write a GLSL Material", "GLSL TOP".
For general shader technique (noise, SDFs, domain warping) see the glsl-shaders skill; this
file is only about TD's conventions.

## Rules that differ from plain GLSL / ShaderToy
- **No `#version` line.** TD inserts it; adding one causes compile errors. Pick the version
  with the GLSL TOP's `glslversion` parameter.
- **Declare your own output**: `layout(location = 0) out vec4 fragColor;` (no `gl_FragColor`).
- **Pass every colour through `TDOutputSwizzle()`** before writing it (keeps channel order
  correct for e.g. single-channel formats on all platforms). Compute shaders write with
  `TDImageStoreOutput()` instead and need no swizzle.
- `vUV` (use `vUV.st`) is declared for you in the pixel shader when you don't supply a vertex
  shader.
- Inputs are arrays: `sTD2DInputs[i]` (sampler2D) with `uTD2DInfos[i]` (TDTexInfo);
  output info in `uTDOutputInfo`. Other input types (3D, array, cube) have their own sampler arrays: see the docs page.
- `TDTexInfo { vec4 res; vec4 depth; }` where `res = (1/w, 1/h, w, h)`.
- Built-ins usable in any TD shader: `TDSimplexNoise(vec2|vec3|vec4)`,
  `TDPerlinNoise(vec2|vec3|vec4)`, `TDHSVToRGB(vec3)`, among others (full list on the page).

## GLSL TOP (image shader)
Minimal pixel shader:
```glsl
uniform vec4 uParams;                       // set on the Vectors page
layout(location = 0) out vec4 fragColor;
void main() {
    vec4 src = texture(sTD2DInputs[0], vUV.st);
    vec2 px = uTD2DInfos[0].res.xy;         // one-pixel step of input 0
    fragColor = TDOutputSwizzle(vec4(src.rgb * (0.5 + 0.5 * sin(uParams.x)), src.a));
}
```
Parameters (Python names): `pixeldat` (DAT holding the pixel shader), `vertexdat`,
`computedat`, `mode` (`vertexpixel` | `compute`), `glslversion`, `outputresolution`
(`custom` + `resolutionw`/`resolutionh`), `format` (pixel format; use 16/32-bit float for
feedback/simulation buffers), `numcolorbufs` (multiple render targets: declare more
`layout(location = N) out` and read them with a Render Select TOP).

### Uniforms
Declare `uniform float/vec2/vec3/vec4 uName;` and fill it on the **Vectors** page: the
sequence `vec` has `vec0name` (uniform name as in the shader) and `vec0valuex..w`.
```python
g = op('glsl1')
g.par.vec0name = 'uParams'
g.par.vec0valuex.expr = 'absTime.seconds'     # time: there is no automatic iTime
g.par.vec0valuey = 0.02
```
Only index 0 is verified here; more uniforms are more blocks of the same sequence (add them
in the UI or via the Sequence API). Packing up to 4 floats into one vec4 avoids that.
Other pages exist for arrays (CHOP-driven uniform arrays), matrices, atomic counters, and
extra samplers — read the GLSL TOP page before using them.

### Errors
A failing compile turns the node red; `op('glsl1').errors()` returns the message. Shaders
live in DATs, so keep them in external files (Text DAT `file` + `syncfile` = live reload
from your editor and clean git diffs). Example: `examples/build_glsl_top.py`.

### Porting a ShaderToy shader
`fragCoord` -> `vUV.st * uTDOutputInfo.res.zw`; `iResolution.xy` -> `uTDOutputInfo.res.zw`;
`iTime` -> a uniform you feed from `absTime.seconds`; `iChannel0` -> `sTD2DInputs[0]`;
`fragColor = ...` -> `fragColor = TDOutputSwizzle(...)`; remove `#version`/`precision`.

## Feedback / simulation in a GLSL TOP
Wire a Feedback TOP into input 1 and the GLSL TOP's own output (through a Null) as the
Feedback TOP's target; read last frame with `texture(sTD2DInputs[1], vUV.st)`. Use a float
pixel format so values don't quantise. See realtime-patterns.md.

## GLSL MAT (geometry shader material)
Minimal pair (from "Write a GLSL Material"):
```glsl
// vertex
void main() { gl_Position = TDWorldToProj(TDDeform(TDPos())); }
// pixel
out vec4 fragColor;
void main() { fragColor = TDOutputSwizzle(vec4(1, 0, 0, 1)); }
```
Vertex helpers: `TDPos()`, `TDNormal()`, `TDTexCoord(uint layer)`, `TDPointColor()`
(instead of `Cd`), `TDDeform(...)` (applies skinning/instance transform -> world space),
`TDDeformNorm(vec3)`, `TDWorldToProj(...)`. Custom attributes: declare on the GLSL MAT's
Attributes page and read with `TDAttrib_<Name>()`.
Pixel helpers: `TDLighting()` (Phong) / `TDLightingPBR()`, `TDDither(vec4)` near the end.

Doc inconsistency: one section lists `vec4 TDDeform(vec3)`, another `vec3 TDDeform(vec3)`.
Passing a vec4 (`TDDeform(vec4(TDPos(), 1.0))`) is unambiguous.

### Instancing in a GLSL MAT
- `TDDeform()` already applies the per-instance transform when the Geometry COMP has
  instancing on.
- Use `TDInstanceID()`, never `gl_InstanceID`. Pass it on as `flat out int vInstanceID;`.
- `TDInstanceColor(TDPointColor())` applies the Instance 2 page colour;
  `TDInstanceTexCoord(vec3)` applies per-instance texture coordinates.
Example pair: `examples/shaders/instance_color.vert` / `.frag`.

## Checking shaders offline
`scripts/check_examples.sh` prepends stub declarations of the TD built-ins and runs
`glslangValidator` (GLSL 4.60). This only proves the shader is valid GLSL against the
documented signatures; it does not prove TD accepts it (TD's real preamble may differ).
