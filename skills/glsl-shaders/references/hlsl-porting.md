# Porting ShaderToy GLSL to HLSL (ShaderTool, DirectX 11, Unity/Unreal custom nodes)

ShaderTool (Stefan Kraus and Timo Armbruster, BiteTheBytes GmbH, Steam, Windows only, released
2014-04-01, store page says "FINAL STATUS") is a shader IDE with HLSL and GLSL editors, a node-based
render pipeline, drag-and-drop models, textures and audio (audio streams as shader input) and export of
shaders for DirectX and OpenGL apps. It needs Windows 7/8/8.1 with DirectX 11 or OpenGL 4.3, so the app
itself cannot run here. Its GLSL side is covered by the rest of this skill. Its HLSL side is covered by
`scripts/glsl-to-hlsl.mjs` plus a pixel check through the reference compilers.

## Run it

```bash
node scripts/glsl-to-hlsl.mjs examples/raymarch-scene.frag --out /tmp/raymarch.hlsl
# compile as a pixel shader, entry point main (what ShaderTool / D3D11 / Unity custom HLSL consume)
glslangValidator -D -V -S frag -e main /tmp/raymarch.hlsl -o /tmp/raymarch.spv
# full check of all examples, with three deliberately wrong ports that must differ
python3 scripts/hlsl_roundtrip.py /tmp/hlsl          # needs spirv-cross and spirv-dis (apt)
```

Output: the ported shader, the uniforms `iResolution` (float3), `iTime`, `iMouse` (float4), `iFrame`, and
`float4 main(float4 pos : SV_Position) : SV_Target` calling your `mainImage`. Bind the uniforms in your
host's constant buffer; ShaderTool and engines name them differently, so rename there, not in the body.

## What changes

| GLSL | HLSL | Why it matters |
|---|---|---|
| `vec2/3/4`, `ivecN`, `bvecN`, `matN` | `float2/3/4`, `intN`, `boolN`, `floatNxN` | plain rename |
| `fract`, `mix`, `inversesqrt`, `dFdx/dFdy` | `frac`, `lerp`, `rsqrt`, `ddx/ddy` | plain rename |
| `atan(y, x)` | `atan2(y, x)` | HLSL `atan` takes one argument |
| `mod(x, y)` | `glsl_mod(x, y)` = `x - y*floor(x/y)` | a truncating fmod (C semantics, sign of x) gives `fmod(-1.5, 1) = -0.5` where `mod(-1.5, 1) = 0.5`. Every tiling on negative coordinates breaks with a plain rename |
| `m * v`, `v * m`, `m1 * m2` | `mul(v, m)`, `mul(m, v)`, `mul(m2, m1)` | `matN(a,b,c,d)` fills columns in GLSL and rows in HLSL, so the same constructor gives the transpose; and HLSL `*` on matrices is component-wise |
| `v *= m` | `v = mul(m, v)` | same rule |
| `vec3(0.5)` | `((float3)(0.5))` | a cast splats a scalar; `float3(0.5)` does not compile |
| mutable global `float g;` | `static float g;` | a bare HLSL global is a uniform |
| `fragCoord` (origin bottom-left) | `float2(pos.x, iResolution.y - pos.y)` | `SV_Position` has its origin top-left in Direct3D |

Refused with the line number (exit 2): textures and `iChannelN` (bind `Texture2D` + `SamplerState` by
hand), arrays and array constructors, `.stpq` swizzles, `lessThan`-family and `matrixCompMult`, and a
matrix product whose operands the translator cannot see.

## How it is checked

`hlsl_roundtrip.py` never trusts our own reading of the HLSL. Per example it renders the original GLSL,
then compiles the HLSL with glslangValidator's HLSL front end to SPIR-V, decompiles that with
spirv-cross to GLSL ES 1.00 and renders it with the same renderer (y flipped back for `SV_Position`).
Pass: mean |diff| < 0.5 and 99.9th percentile <= 3 on 0..255. Result here: all 10 examples identical
(mean 0.000). Negative controls, each must differ by mean > 2: matrix products kept in GLSL operand
order on `sdf-2d-shapes` (10.6) and `domain-warp-fbm` (46.6), and no y flip (40.7).

Blind spot: glslang lowers HLSL `fmod` to SPIR-V `OpFMod`, which has GLSL `mod` semantics, so "fmod
instead of mod" is invisible in this pipeline. Direct3D's fmod is usually described as truncating (sign of x); that
could not be checked here because fxc/dxc and a D3D device are not available. The checker prints the
blind spot every run. Keep `glsl_mod`, which is correct under either reading.

## Untested

The ShaderTool app, fxc/dxc and a DirectX 11 device, and Unity / Unreal custom nodes were not run. Shader
model differences (e.g. loop unrolling limits in ps_4_0 / ps_5_0) are not covered by the round trip.
