# Render targets, feedback, GPGPU

## Render to texture

```js
const size = renderer.getDrawingBufferSize(new THREE.Vector2());
const rt = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType });
renderer.setRenderTarget(rt);   renderer.render(sceneA, cameraA);   // into the texture
renderer.setRenderTarget(null); renderer.render(sceneB, cameraB);   // to the canvas; sample rt.texture in sceneB
```

- Size render targets in drawing-buffer pixels and resize them in `resize()` (`rt.setSize(w, h)`; the
  content is lost).
- `HalfFloatType` for decaying feedback and HDR (feedback, bloom input, simulations). 8-bit targets
  band and leave ghost trails because small decays round to zero. A long running mean (progressive
  accumulation) needs `FloatType`: see below. `FloatType` for simulation state that
  needs precision (positions); it is what `GPUComputationRenderer` uses by default.
- Rendering into a target skips tone mapping and the sRGB encode; apply them once in the final pass
  (`#include <tonemapping_fragment>` + `#include <colorspace_fragment>`, or `OutputPass`).
- `depthBuffer: false` for full-screen passes saves memory. `samples: 4` gives MSAA in WebGL2 targets.
- A texture cannot be read and written in the same draw: use two targets and swap (ping-pong).

## Feedback (trails, echoes, reaction-diffusion)

Recipe (verified: `examples/feedback-trails.html`):

1. Render the live scene into `sceneRT`.
2. Draw a full-screen quad into `rtWrite` with a shader that samples `rtRead` at transformed UVs
   (slight zoom/rotate/offset), multiplies by a decay (0.9-0.99), and combines with `sceneRT`
   (`max(prev * decay, curr)` keeps heads crisp; `prev * decay + curr` blooms out).
3. Draw `rtWrite` to the screen with tone mapping + colour-space includes.
4. Swap `rtRead`/`rtWrite`.

A feedback sketch depends on every previous frame: animate with a fixed step when exporting and mark it
`stateful: true` so `scripts/render.mjs` simulates from t=0 instead of jumping to the requested time.
`AfterimagePass(damp)` in `three/addons/postprocessing/` is a ready-made, simpler version (not exercised here).

## Progressive accumulation (path tracers, stochastic AA, soft shadows)

Recipe (verified: `examples/progressive-accumulation.html`, `scripts/check_accum.mjs`):

1. Each frame draw one new sample per pixel (one path, one jittered sub-pixel position) into `rtWrite` with
   `mix`-style running mean: `acc = n == 1 ? s : prev + (s - prev) / n` reading `rtRead`; swap.
2. Feed the sample index into the random seed. With the same seed every frame the mean never moves
   (64 spp came out bit-identical to 1 spp).
3. Reset `n` to 1 whenever the camera, the scene or the size changes. Without a reset the image is
   (n-1)/n old view + 1/n new: after 32 samples the moved view still shows the old one almost unchanged.
4. Display with tone mapping + gamma in a separate pass; the accumulation target stays linear HDR.

Precision of the accumulation target:
- `FloatType` (32-bit): the running mean matched the arithmetic mean of 8 separate samples to 5e-7 and the
  error fell as 1/sqrt(N) (ratios 2.02 / 1.95 / 2.04 / 1.96 per 4x samples up to 256 spp).
- 8-bit: values clamp at 1 and an update only lands when `|s - mean| / n >= 0.5/255`. Dark samples stop
  pulling the mean down first while bright HDR samples still push it up, so the mean drifts upward: error
  0.113 at 256 spp but 0.379 at 1024, mean bias +0.34 (float: 0.043, bias 0.0004).
- `HalfFloatType` (fp16) has the same failure later: in a CPU model of a 0/3 sample stream (mean 0.3) the zeros
  stop counting past n = 0.3 * 2^13 = 2458, and the mean sits about 0.39 too high from 16000 samples on.
  Use `FloatType` for accumulation (WebGL1 needs OES_texture_float, WebGL2 EXT_color_buffer_float to render
  to it), or keep a sum and divide at display, or stop at a fixed sample count. This harness serves half
  float as 32-bit float, so the fp16 result is from the model only.

## GPGPU with GPUComputationRenderer

`three/addons/misc/GPUComputationRenderer.js` (present in 0.187.0 and 0.162.0). Each "variable" is an
RGBA float texture of size W x H (one texel per particle or cell) with ping-pong targets and a fragment
shader that computes the next state. Verified: `examples/gpgpu-flow.html` (65,536 particles advected
through a flow field, rendered as Points that read their position from the texture).

```js
const gpu = new GPUComputationRenderer(N, N, renderer);
const pos0 = gpu.createTexture();                       // DataTexture, fill pos0.image.data (Float32Array, RGBA)
const posVar = gpu.addVariable('texturePosition', fragSrc, pos0);
gpu.setVariableDependencies(posVar, [posVar]);          // add velVar etc. for multi-variable systems
posVar.material.uniforms.uTime = { value: 0 };
const err = gpu.init(); if (err !== null) throw new Error(err);
// per frame:
gpu.compute();
pointsMat.uniforms.tPos.value = gpu.getCurrentRenderTarget(posVar).texture;
```

In the compute shader the helper defines `resolution` (vec2) and a sampler uniform for every dependency,
named after the variable:

```glsl
uniform float uTime;
void main(){
  vec2 uv = gl_FragCoord.xy / resolution.xy;
  vec4 s = texture2D(texturePosition, uv);
  gl_FragColor = vec4(s.xyz + 0.01 * vec3(sin(s.y + uTime), cos(s.z), sin(s.x)), s.w);
}
```

Rendering side: a `BufferGeometry` with one vertex per texel and an attribute holding that texel's UV
centre (`(i % N + 0.5) / N, (floor(i / N) + 0.5) / N`); the vertex shader does
`vec3 p = texture2D(tPos, ref).xyz;`. Set `points.frustumCulled = false` (bounds are unknown).

Typical systems: position + velocity (boids, n-body light), reaction-diffusion (one variable, Laplacian of
neighbours via `texture2D(tex, uv + vec2(dx, 0))`), cellular automata (use `NearestFilter`, the default),
fluid stable-fluids (several variables and passes).

WebGL2 renders to float textures through `EXT_color_buffer_float`, which three enables when available.
Where it is not supported, use `HalfFloatType` via `gpu.setDataType(THREE.HalfFloatType)`.
