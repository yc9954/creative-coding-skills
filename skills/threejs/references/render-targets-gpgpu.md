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
- `HalfFloatType` for anything accumulated or HDR (feedback, bloom input, simulations). 8-bit targets
  band and leave ghost trails because small decays round to zero. `FloatType` for simulation state that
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
