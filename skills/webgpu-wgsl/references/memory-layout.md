# WGSL memory layout: alignment, padding, packing from JS

Every number below is checked in this repo by `examples/uniform-layout.mjs` (wgsl_reflect's computed
offsets, plus Tint/Dawn reading a uniform buffer packed from JS) — not copied from memory.

## Alignment and size of common host-shareable types (4-byte scalars)

| WGSL type | align | size | note |
|---|---|---|---|
| `f32`, `i32`, `u32` | 4 | 4 | |
| `vec2f` | 8 | 8 | |
| `vec3f` | **16** | 12 | the next scalar may sit in its 4-byte tail |
| `vec4f` | 16 | 16 | |
| `mat3x3f` | 16 | **48** | 3 columns, each a `vec3f` padded to 16 |
| `mat4x4f` | 16 | 64 | column-major: `m[col][row]` |
| `array<T, N>` | align(T) | N × stride | stride = roundUp(align(T), size(T)): `array<vec3f>` stride is 16 |
| `struct` | max member align | roundUp(align, end of last member) | trailing padding counts |

Worked example (the struct in `examples/uniform-layout.wgsl`):

```wgsl
struct Params {
  a: vec3f,             // @0
  b: f32,               // @12  fills the vec3 tail
  c: vec2f,             // @16
  d: vec3f,             // @32  not 24: vec3f aligns to 16
  m: mat3x3f,           // @48  size 48
  e: array<vec4f, 2>,   // @96
  f: f32,               // @128
}                       // size 144 (struct align 16)
@group(0) @binding(0) var<uniform> p: Params;
@compute @workgroup_size(1) fn main() { _ = p.f; }
```

Packing it from JS — index = byte offset / 4:
```js
const f = new Float32Array(144 / 4);
f.set(a, 0); f[3] = b; f.set(c, 4); f.set(d, 8);
m.forEach((col, i) => f.set(col, 12 + i * 4));   // each mat3 column occupies 4 floats
f.set(e0, 24); f.set(e1, 28); f[32] = fval;
device.queue.writeBuffer(ubuf, 0, f);
```
A naive tightly packed array (`[...a, b, ...c, ...d, ...m.flat(), ...]`) put 17 of 24 values in the
wrong place in the test — the classic "my uniforms are garbage" bug.

## Rules of thumb
- Order struct members large-to-small (`vec4f`/`vec3f` first, then `vec2f`, then scalars) and put a
  scalar right after each `vec3f`. Or avoid `vec3f` in buffers entirely: use `vec4f` and ignore `.w`.
- Mixed `f32`/`u32` fields: fill one `ArrayBuffer` through two views
  (`new Float32Array(ab, 0, 3)`, `new Uint32Array(ab, 12, 1)`) — see `scripts/render.mjs`.
- Buffer `size` must cover the struct's padded size (144, not 132). Uniform buffers: keep sizes a
  multiple of 16.
- Bind-group buffer offsets (and dynamic offsets) must be multiples of `minUniformBufferOffsetAlignment`
  / `minStorageBufferOffsetAlignment` (default limit 256 bytes) — pack several objects' uniforms at
  256-byte strides, not at struct-size strides.
- `vec3f` vertex attributes in a vertex buffer are different: vertex formats (`float32x3`) are tightly
  packed with your chosen `arrayStride`; the 16-byte rule applies to uniform/storage buffers.
- Uniform buffers and arrays: the original WGSL rules require uniform-buffer array strides that are
  multiples of 16 (so `array<f32, N>` in a uniform was an error; use `array<vec4f, N/4>`).
  The `uniform_buffer_standard_layout` language extension (shipping in Chrome 144) removes that:
  Dawn here accepts `array<f32, 4>` in a uniform with stride 4. Check
  `navigator.gpu.wgslLanguageFeatures.has('uniform_buffer_standard_layout')`, or stay portable with
  `vec4f` arrays / storage buffers.
- Storage buffers (`var<storage>`) never had the extra uniform restrictions; runtime-sized
  `array<T>` must be the last member; `arrayLength(&buf)` gives the element count.
- Use `wgsl_reflect` (in `scripts/`) to print offsets for any struct instead of computing by hand:
  `(await reflectWGSL(code)).uniforms[0].members.map(m => [m.name, m.offset, m.size])`.
