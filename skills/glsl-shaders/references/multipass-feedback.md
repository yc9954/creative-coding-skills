# Multipass and feedback (buffers, ping-pong, simulations)

A single fragment shader is stateless: every pixel is recomputed from uniforms each frame.
State (trails, simulations, accumulation) needs **render-to-texture**: render into an offscreen
texture, then sample it next frame. Reading and writing the same texture in one pass is not
allowed, so you keep two textures and swap them every frame (**ping-pong**).

## Concepts by host
| Host | How |
|---|---|
| ShaderToy | Tabs "Buffer A..D" + "Image". Set a buffer's iChannel to itself for feedback; the Image tab samples the buffer. Buffers are float textures. |
| This repo's renderer | `node scripts/render.mjs image.frag --bufA bufA.frag --time 4` — Buffer A reads its previous frame as `iChannel0`, Image reads Buffer A. RGBA8 only (headless-gl), simulated from frame 0 at `--fps` up to `--time`. |
| three.js | Two `WebGLRenderTarget`s, render a full-screen quad with the previous target's `.texture` as a uniform, swap. GPGPU addon: `GPUComputationRenderer`. See the threejs skill (`examples/feedback-trails.html`). |
| p5.js | `createFramebuffer()` (WEBGL) — draw into it inside `fb.begin()/fb.end()`, sample `fb` as a texture; two framebuffers to ping-pong. See the p5js skill. |
| TouchDesigner | Feedback TOP pointing at the GLSL TOP's output; use 32-bit float pixel format for simulations. |

## Feedback recipe (trails / video feedback)
```glsl
// Buffer A (iChannel0 = Buffer A itself)
vec3 prev = texture(iChannel0, transform(uv)).rgb;   // transform: slight zoom / rotate / displace by noise
vec3 col  = max(prev*decay - 1.5/255.0, 0.0);        // decay < 1; the subtraction stops 8-bit "ghosts"
if (iFrame == 0) col = vec3(0.0);                    // initialise
col += newStuff(p);                                  // draw this frame's marks
fragColor = vec4(col, 1.0);
```
Tested version: `examples/feedback/bufA.frag` + `examples/feedback/image.frag`.

## Gotchas
- **8-bit buffers quantise**: `x*0.97` stops changing for small x (rounding), leaving permanent
  faint trails. Subtract a constant, or use float/half-float targets (WebGL2 render-to-float needs
  `EXT_color_buffer_float`; WebGL1 needs `OES_texture_float` + `WEBGL_color_buffer_float`).
- **Initial state**: branch on `iFrame == 0` (or a `uReset` uniform) to seed the buffer.
- **Texture coordinates**: sample with `fragCoord/iResolution.xy` (texel centres). For exact
  per-texel reads in a simulation, use NEAREST filtering; for smooth zoom feedback, LINEAR.
- **Edges**: CLAMP_TO_EDGE smears edge pixels inward under zoom-out; REPEAT wraps (needs
  power-of-two sizes in WebGL1).
- **Frame-rate dependence**: feedback advances per frame, not per second. For deterministic output
  render at a fixed fps (the renderer simulates every frame from 0).
- **Resolution changes** clear the history: reallocate both targets and re-seed.
- **Alpha**: keep alpha = 1 unless you store data in it (simulations often store 4 channels of state).

## Typical feedback/simulation patterns
- **Reaction–diffusion (Gray–Scott)**: store (A, B) in RG; each frame apply a 3x3 Laplacian and
  `A += (Da*lapA - A*B*B + f*(1-A))*dt`, `B += (Db*lapB + A*B*B - (k+f)*B)*dt`. Needs float buffers
  and several iterations per displayed frame (Da≈1.0, Db≈0.5, f≈0.055, k≈0.062 give "coral").
- **Particles / boids on the GPU**: positions and velocities in two float textures (one texel per
  particle), updated by a fragment shader, read back in the vertex shader of a `Points` draw.
- **Accumulation / progressive rendering**: `mix(prev, current, 1.0/float(iFrame+1))` averages
  jittered samples into a noise-free image (path tracing, DOF).
- **Blur / bloom**: separate horizontal and vertical Gaussian passes at reduced resolution, add
  back to the scene (three.js `UnrealBloomPass` does this with a mip chain).
