# WGSL vs GLSL: porting table

The `wgsl` blocks in this file are compiled by `scripts/verify.sh` (Tint via Dawn + wgsl_reflect).
For the GLSL side see the glsl-shaders skill.

| GLSL (ES 3.00 / ShaderToy) | WGSL |
|---|---|
| `float`, `int`, `uint`, `bool` | `f32`, `i32`, `u32`, `bool` (`f16` needs `enable f16;` + the `shader-f16` feature) |
| `vec2/3/4`, `ivec3`, `uvec2` | `vec2f/vec3f/vec4f`, `vec3i`, `vec2u` (aliases of `vec3<f32>` etc.) |
| `mat3`, `mat4` | `mat3x3f`, `mat4x4f`; columns: `m[c]`; `m * v` works like GLSL |
| `vec3(1.0)` splat | `vec3f(1.0)` or `vec3(1.0)` (type inferred) |
| `float x = 1.0;` | `var x: f32 = 1.0;` (mutable) / `let x = 1.0;` (immutable) / `const` (compile-time) |
| `2 * 0.5` (error in ES) | `2 * 0.5` is fine: literals are *abstract* until used; **variables** never convert: `f32(i)` |
| `uniform float t;` | `@group(0) @binding(0) var<uniform> u: U;` — uniforms live in structs in buffers |
| `in vec2 vUv;` / `out vec4 c;` | entry-point parameters and return values with `@location(n)` |
| `gl_FragCoord` | `@builtin(position) pos: vec4f` in the fragment stage — **origin top-left, y down** |
| `gl_VertexID`, `gl_InstanceID` | `@builtin(vertex_index)`, `@builtin(instance_index)` (`u32`) |
| `texture(tex, uv)` | `textureSample(tex, samp, uv)` — texture and sampler are separate bindings |
| `texelFetch(tex, ivec2, 0)` | `textureLoad(tex, vec2i, 0)` (no sampler; works on unfilterable formats) |
| `imageStore` | `textureStore(storageTex, coord, value)` on `texture_storage_2d<format, write>` |
| `mod(x, y)` (floor) | `x % y` **truncates** (like C `fmod`); floor-mod: `x - y * floor(x / y)` |
| `fract`, `mix`, `clamp`, `smoothstep`, `step` | same names (`step(edge, x)` argument order like GLSL) |
| `atan(y, x)` | `atan2(y, x)`; `atan(x)` is the 1-argument form |
| `inversesqrt` | `inverseSqrt` |
| `dFdx/dFdy/fwidth` | `dpdx/dpdy/fwidth` — only in uniform control flow (fragment stage) |
| `cond ? a : b` | `select(b, a, cond)` — note the argument order (false value first) |
| `for (int i = 0; i < n; i++)` | `for (var i = 0; i < n; i++) { }` — braces mandatory; bounds need not be constant; also `loop { }` and `while` |
| `x++` as expression | `x++` / `x += 1` are statements only |
| `#define`, `#include` | none: use `const`, `fn`, `override` (pipeline constants) or string assembly in JS |
| `discard` | `discard` (fragment only) |
| `void main()` | `@vertex`/`@fragment`/`@compute @workgroup_size(x, y, z)` functions with any names |
| ShaderToy `mainImage(out vec4 c, in vec2 p)` | `@fragment fn fs(@builtin(position) pos: vec4f) -> @location(0) vec4f` |

## ShaderToy port skeleton
Flip y to match ShaderToy's bottom-left `fragCoord`, keep the rest of the math:

```wgsl
struct Uniforms { resolution: vec2f, time: f32, frame: u32 }
@group(0) @binding(0) var<uniform> u: Uniforms;

@vertex fn vs_main(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
  let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u));
  return vec4f(p * 2.0 - 1.0, 0.0, 1.0);          // one oversized triangle covers the viewport
}

fn mainImage(fragCoord: vec2f) -> vec4f {          // ShaderToy-style body
  let uv = fragCoord / u.resolution;
  let col = 0.5 + 0.5 * cos(u.time + uv.xyx + vec3f(0.0, 2.0, 4.0));
  return vec4f(col, 1.0);
}

@fragment fn fs_main(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  return mainImage(vec2f(pos.x, u.resolution.y - pos.y));
}
```

## Things that bite when porting
- **No implicit conversions** between typed values: `f32 * i32` is a compile error
  (`no matching overload for 'operator * (f32, i32)'`). Convert explicitly.
- **Swizzle assignment** (`v.xy = ...`) is only allowed where the `swizzle_assignment` language feature
  exists; portable code rebuilds the vector: `v = vec3f(newXY, v.z);`.
- **Uniformity analysis**: `workgroupBarrier()`, `textureSample`, `dpdx` must be in uniform control flow.
  Tint reports `'workgroupBarrier' must only be called from uniform control flow`. Compute the
  condition but keep the call outside the `if`; use `textureSampleLevel` in non-uniform code.
- **Hashes**: integer hashes are available (`u32` ops, `<<`, `^`), e.g. PCG; they are more stable than
  `fract(sin(x)*43758.5)` across GPUs:

```wgsl
fn pcg(v: u32) -> u32 {
  let state = v * 747796405u + 2891336453u;
  let word = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
  return (word >> 22u) ^ word;
}
fn rand01(seed: u32) -> f32 { return f32(pcg(seed)) / 4294967295.0; }
@compute @workgroup_size(1) fn main() { _ = rand01(1u); }
```
- **Precision**: WGSL `f32` is always 32-bit (no `mediump`); `f16` is opt-in.
- **Entry points can share one module**: several `@compute fn`s per file is normal (see examples).
