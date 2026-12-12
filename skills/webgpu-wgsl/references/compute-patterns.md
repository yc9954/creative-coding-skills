# Compute patterns for creative coding

Each pattern points at a verified example (`examples/*.mjs` + `.wgsl`).

## Cellular automata / grid sims — ping-pong storage buffers (`game-of-life`)
- Two buffers A/B and two bind groups (A→B, B→A); alternate per step. Never read and write the same
  buffer in one dispatch (neighbours would see half-updated state).
- `@workgroup_size(8, 8)` with `id.xy` as the cell; wrap with `((x + w) % w)` on `i32`
  (`%` truncates, so add `w` first).
- Draw by writing an `rgba8unorm` storage texture in a second entry point, or render instanced quads.

## Continuous fields — ping-pong storage textures (`reaction-diffusion`)
- Read `texture_2d<f32>` with `textureLoad` (no sampler needed; `rgba32float` is unfilterable, which
  `textureSample` would reject), write `texture_storage_2d<rgba32float, write>` with `textureStore`.
- Rates as `override` constants, set per pipeline with `constants: { feed: 0.055 }`.
- Gray-Scott with a 3×3 Laplacian (centre −1, edges 0.2, corners 0.05), dt = 1, dA = 1, dB = 0.5;
  feed/kill pairs give the pattern family (0.055/0.062 = labyrinth/coral).

## Particles — storage buffer + atomics splatting (`particles`)
- Positions in `array<vec2f>`; advect in one pass, `atomicAdd(&density[idx], 1u)` per particle.
- Never clearing the density buffer gives free long-exposure trails; tone-map with
  `1 - exp(-d * exposure)` in a separate pass into a storage texture.
- Atomics exist only for `i32`/`u32` (`atomic<u32>`); accumulate float quantities in fixed point
  (`u32(value * 1024.0)`).
- Clear buffers with `encoder.clearBuffer(buf)`; new buffers start zeroed.

## Agents with neighbour rules — boids (`boids`)
- O(N²) brute force is the simplest correct version (1024 agents on CPU-emulated llvmpipe here:
  1500 steps in ~3 s). Cost grows with N²: for large flocks bin agents into a grid with a counting
  sort (built on the prefix sum below) and only test neighbouring cells.
- Render with the particle buffer bound as an instance-rate **vertex** buffer
  (`usage: STORAGE | VERTEX`): portable even where the vertex stage can't read storage buffers.

## Reductions and scans — workgroup memory (`prefix-sum`)
- `var<workgroup> tmp: array<array<u32, 128>, 2>;` double-buffered Hillis–Steele scan with
  `workgroupBarrier()` between steps; three passes for arrays larger than one workgroup
  (block scan → scan of block totals → add offsets).
- `workgroupBarrier()` must be reached by all invocations: load a neutral value for out-of-range
  threads instead of returning early.
- Workgroup memory limit: `device.limits.maxComputeWorkgroupStorageSize` (16384 bytes on the device here).

## Image processing / post FX on storage textures
```wgsl
@group(0) @binding(0) var src: texture_2d<f32>;
@group(0) @binding(1) var dst: texture_storage_2d<rgba8unorm, write>;
@compute @workgroup_size(8, 8)
fn blur(@builtin(global_invocation_id) id: vec3u) {
  let size = vec2i(textureDimensions(src));
  let p = vec2i(id.xy);
  if (p.x >= size.x || p.y >= size.y) { return; }
  var acc = vec4f(0.0);
  for (var dy = -2; dy <= 2; dy++) {
    for (var dx = -2; dx <= 2; dx++) {
      acc += textureLoad(src, clamp(p + vec2i(dx, dy), vec2i(0), size - 1), 0);
    }
  }
  textureStore(dst, p, acc / 25.0);
}
```
- `bgra8unorm` (the usual canvas format) is not storage-capable without the `bgra8unorm-storage` feature
  (Dawn: "StorageBinding ... incompatible with the format BGRA8Unorm"): compute into an `rgba8unorm`
  storage texture and blit with a fullscreen-triangle render pass (or `copyTextureToTexture` when
  formats match).

## Performance notes
- Batch many passes in one command encoder; submit once per frame.
- Keep per-frame `writeBuffer` small; build static data once.
- Choose workgroup sizes of 64 (1D) or 8×8 (2D) — portable within compatibility limits (128).
- Readbacks (`mapAsync`) stall the pipeline: use them for tests/export, not every frame.
