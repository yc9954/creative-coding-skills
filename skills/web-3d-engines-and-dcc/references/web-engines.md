# Web 3D engines and WebGL helpers beyond three.js

Pick by how much engine you want. Each one is a different trade-off between control and convenience.

| Library | What it is | Pick it when | Headless here |
|---|---|---|---|
| **twgl.js** 7 | Thin helpers over raw WebGL (programs, buffers, uniforms, FBOs, `m4`, `primitives`) | You want raw GLSL and no scene graph, but not the boilerplate | Yes: WebGL1 on headless-gl |
| **regl** 2 | Functional and stateless: every draw call is a command built from a plain object | Many passes, instancing, data-viz, ping-pong; you want state you can predict | Yes: WebGL1 on headless-gl |
| **OGL** 1 | Small three-like scene graph (Renderer, Camera, Transform, Mesh, Program) with raw GLSL | You want a scene graph and transforms but write the shaders yourself | Yes: falls back to WebGL1 |
| **Babylon.js** 9 | Full engine: PBR, physics, GUI, Node Material Editor, WebGL2 and WebGPU | Games, product viewers, XR, node-based materials, tooling (Inspector) | Scene logic only: `NullEngine` |
| **PlayCanvas** 2 | Full engine (MIT) with a browser editor, WebGL2 and WebGPU, ECS (`Entity` + components) | Team or editor workflow, glTF-heavy apps, `@playcanvas/react` or web components | Not run here (pointer) |

three.js has its own skill (`threejs`). WebGPU and WGSL are covered by the `webgpu-wgsl` skill.

## twgl.js
```js
const programInfo = twgl.createProgramInfo(gl, [vs, fs]);
const torus = twgl.primitives.createTorusBufferInfo(gl, 1, 0.25, 48, 24);
const fbi = twgl.createFramebufferInfo(gl, undefined, W, H);   // colour + depth attachments
twgl.bindFramebufferInfo(gl, fbi);
gl.useProgram(programInfo.program);
twgl.setBuffersAndAttributes(gl, programInfo, torus);
twgl.setUniforms(programInfo, { u_world: m4.rotationY(t), u_viewProjection: vp });
twgl.drawBufferInfo(gl, torus);
twgl.bindFramebufferInfo(gl, null);                             // back to the canvas
```
- `m4.perspective`, `m4.lookAt` and `m4.inverse` give the view-projection (`m4.multiply(proj, m4.inverse(camera))`).
- Attribute names in `primitives` are `position`, `normal` and `texcoord`, and the shader must use the same names.
- Headless gotcha: twgl checks attachment types with `instanceof WebGLTexture` and with `Symbol.toStringTag`. Under headless-gl, `scripts/headless.mjs` defines the global `WebGL*` constructors and the tags for it.

## regl
```js
const draw = regl({
  vert, frag,
  attributes: { corner: quad, offset: { buffer: offsets, divisor: 1 } },   // ANGLE_instanced_arrays
  uniforms: { time: regl.prop('time'), aspect: (ctx) => ctx.viewportWidth / ctx.viewportHeight },
  count: 6, instances: N, framebuffer: regl.prop('fbo'),
  depth: { enable: false }, blend: { enable: true, func: { src: 'src alpha', dst: 'one minus src alpha' } },
});
const fbo = regl.framebuffer({ width: W, height: H });
regl.clear({ color: [0, 0, 0, 1], depth: 1, framebuffer: fbo });   // clear depth too
draw({ time: 1.0, fbo });
```
- `regl({ gl, extensions: ['ANGLE_instanced_arrays'] })` wraps an existing context. Ask for any extension you use, or the command throws.
- **Gotcha (seen here):** a `regl.framebuffer` has a depth buffer. If you never clear it (`depth: 1`) or disable depth testing, nothing shows up.
- Use dynamic props (`regl.prop`) and context (`ctx.tick`, `ctx.viewportWidth`) for animation. Drive the animation by `tick` for deterministic output.

## OGL
```js
const renderer = new Renderer({ canvas, width: W, height: H, webgl: 2, dpr: 1 });   // falls back to 1
const gl = renderer.gl; gl.clearColor(0.04, 0.05, 0.08, 1);
const camera = new Camera(gl, { fov: 35 }); camera.position.set(17, 15, 23); camera.lookAt([0, 0, 0]);
const geometry = new Box(gl, { attributes: { offset: { instanced: 1, size: 3, data: offsets } } });
const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: t } } });
const mesh = new Mesh(gl, { geometry, program }); mesh.setParent(scene);
renderer.render({ scene, camera });
```
- Shaders are raw GLSL. With WebGL2, write `#version 300 es`. With the WebGL1 fallback, use GLSL 100 (`attribute`/`varying`). Check `renderer.isWebgl2`.
- Instancing is an attribute with `instanced: 1`. OGL picks the WebGL2 call or `ANGLE_instanced_arrays` for you.
- Extras: `Orbit`, `Post`, `GPGPU`, `Flowmap`, `Text`, `GLTFLoader`, `Raycast`.

## Babylon.js
- `new BABYLON.Engine(canvas)` in the browser. For WebGPU, use `const e = new BABYLON.WebGPUEngine(canvas); await e.initAsync();`.
- **Headless:** `new BABYLON.NullEngine()` runs the whole scene graph, animations, Node Material compiling and serialization with no GPU. Use it for CI tests and servers. It draws no pixels.
- **Node Material in code:** create `InputBlock`s (`setAsAttribute('position')`, `setAsSystemValue(NodeMaterialSystemValues.World)`), then `TransformBlock`s, then `VertexOutputBlock` and `FragmentOutputBlock`. Wire them with `a.connectTo(b)`, then call `nm.addOutputNode(out)` and `nm.build()`. Under NullEngine, `build()` finishes asynchronously, so wait for `nm.onBuildObservable` before you read `nm.compiledShaders`. `build(true)` logs the shaders.
- Save a graph with `nm.serialize()` and load it with `NodeMaterial.Parse(json, scene)`. `NodeMaterial.ParseFromSnippetAsync(id, scene)` loads a graph from the Node Material Editor's snippet server, which needs the network. In the browser, `nm.edit()` opens the editor.
- Animation: `new Animation(name, 'rotation.y', fps, ANIMATIONTYPE_FLOAT, LOOPMODE)` with `setKeys`. `animation.evaluate(frame)` returns the value at a frame with no scene clock, and `scene.beginAnimation(...).goToFrame(f)` applies it. Easing functions follow `EasingFunction.EASINGMODE_*`.
- In Node, use the UMD `babylonjs` package through `require`. `@babylonjs/core` is the ES-module version for bundlers.

## luma.gl (v10)
- What it is: "the open-source WebGPU and WebGL2 toolkit" from the vis.gl group, and the GPU layer under deck.gl. MIT.
  Packages: `@luma.gl/core` (Device, Buffer, Texture, Framebuffer, RenderPass, the adapters), `@luma.gl/engine`
  (Model, Geometry, ShaderInputs, AnimationLoop), `@luma.gl/shaders` (shader modules).
- **Device:** in a browser, `await luma.createDevice({ adapters: [webgpuAdapter, webgl2Adapter], createCanvasContext: true })`
  picks WebGPU when it exists and falls back to WebGL2. To wrap a `GPUDevice` you already own, use
  `await webgpuAdapter.attach(gpuDevice)` (`webgpuAdapter` comes from `@luma.gl/core/webgpu` in v10.0.5).
- **Model:** `new Model(device, { source, modules, vertexCount, instanceCount, topology, bufferLayout, attributes })`.
  `source` is one WGSL string with `vertexMain` and `fragmentMain` (`vs`/`fs` for GLSL on WebGL2).
  `attributes` maps buffer names to `Buffer`s; `bufferLayout` describes interleaving:
  `{ name: 'instances', stepMode: 'instance', byteStride: 16, attributes: [{ attribute: 'center', format: 'float32x2', byteOffset: 0 }, ...] }`.
- **Uniforms:** a shader module can carry only uniforms, `{ name: 'app', uniformTypes: { time: 'f32', spin: 'f32' } }`.
  The WGSL declares a matching `struct` and `@group(0) @binding(0) var<uniform> app : AppUniforms;`.
  Update with `model.shaderInputs.setProps({ app: { time } })` before `draw`.
- **Drawing offscreen:** `device.createTexture({ format: 'rgba8unorm', width, height, usage })`,
  `device.createFramebuffer({ width, height, colorAttachments: [tex] })`, then
  `const pass = device.beginRenderPass({ framebuffer, clearColor }); model.draw(pass); pass.end(); device.submit();`.
  Read pixels back with the raw WebGPU texture (`tex.handle`) and `copyTextureToBuffer`.
- In a browser, `AnimationLoopTemplate` + `makeAnimationLoop(Template).start()` gives `onInitialize` / `onRender({ device, time })`.
  Not run here.
- **Node headless (examples/luma):** `scripts/webgpu-node.mjs` creates a Dawn device (Vulkan if present, else
  OpenGL compatibility mode on Mesa llvmpipe). Define `navigator.gpu` as that Dawn instance before `attach`, because
  luma asks it for the preferred canvas format. Exit code 4 means SKIPPED when no adapter exists.

## stack.gl (modules + glslify)
- Not a framework: a set of small npm modules for WebGL (gl-shader, gl-buffer, gl-texture2d, gl-fbo, a-big-triangle,
  ndarray-based data) plus **glslify**, "a node.js-style module system for GLSL" that pulls shader functions from npm.
  headless-gl (`gl`) itself comes from this ecosystem.
- **glslify:** write `#pragma glslify: name = require(package/path)` in GLSL. `glslify.compile(src, { basedir })` (Node),
  the `glslify` CLI (`glslify in.glsl -o out.glsl`) or the browserify transform (`-t glslify`) inlines the module and
  renames its internal symbols so two modules can't clash. Useful modules: `glsl-noise` (simplex / classic / periodic
  2D-4D, from webgl-noise), `glsl-hsl2rgb`, `glsl-fast-gaussian-blur` (/13, /9, /5 taps; separable, wants LINEAR).
- **gl-shader:** `createShader(gl, vs, fs)` reflects uniforms and attributes. After `shader.bind()`, assign
  `shader.uniforms.x = value` (vectors as arrays, matrices flattened); `shader.attributes.position.pointer()` binds the
  current ARRAY_BUFFER. `shader.types.uniforms` lists the reflected types.
- **gl-fbo:** `createFBO(gl, [w, h], { float, color: n, depth })`, `fbo.bind()`, `fbo.color[i]` are gl-texture2d objects
  (`tex.bind(unit)` returns the unit for a sampler uniform; set `minFilter`/`magFilter` as properties).
- **a-big-triangle:** `bigTriangle(gl)` draws one triangle that covers the viewport (cheaper than a quad); the shader gets
  an attribute named `position` in clip space.
- Most modules are CommonJS and many date from 2014-2018; they target WebGL1, which is why they run on headless-gl.

## PicoGL.js (WebGL2 state wrapper)
- "A minimal WebGL 2 rendering library" (package README), MIT, by Tarek Sherif. Not a scene graph: no transforms,
  materials or hierarchy, only objects that hold GL state (App, Program, VertexBuffer, VertexArray, UniformBuffer,
  Texture, Framebuffer, TransformFeedback, DrawCall, Query/Timer).
- `PicoGL.createApp(canvasOrContext)` (v0.16+ accepts an external context). `app.createPrograms([vs, fs, opts], ...)`
  returns a Promise and compiles in parallel when `KHR_parallel_shader_compile` exists. Options:
  `attributeLocations` and `transformFeedbackVaryings` (v0.17 moved these into an options object), plus
  `transformFeedbackMode` (default `SEPARATE_ATTRIBS`).
- Draw state lives on the `DrawCall`: `.uniform(name, v)`, `.uniformBlock(name, ub)`, `.texture(name, tex)`,
  `.transformFeedback(tf)`, `.primitive(mode)`, `.drawRanges([offset, count, instances], ...)`. Since v0.17.5 the counts
  follow the current VertexArray unless `drawRanges` is set. With `WEBGL_multi_draw_instanced`, `draw()` uses one
  multi-draw call.
- App state: `app.enable(cap)`, `blendFunc`, `depthFunc`, `drawFramebuffer(fb)` / `defaultDrawFramebuffer()`, `clear()`,
  `readPixel(x, y, out)`.
- Uniform buffers: `createUniformBuffer(layout)` computes offsets in JS. It treats vec3 like vec4 (4 floats), so a float
  after a vec3 does not match GLSL std140 (offset 4 vs 3). Lay blocks out with vec4s or put scalars first.
- MRT: `app.createFramebuffer().colorTarget(0, tex0).colorTarget(1, tex1).depthTarget(depthTex)`, then bind the
  textures to the next pass with `drawCall.texture(...)`.
- Headless: no WebGL2 here, so `examples/picogl/check-picogl.mjs` runs PicoGL on `scripts/fake-webgl2.mjs`, which
  parses uniforms and uniform blocks from the shader sources at link time and records every call. It proves the wiring,
  not the image.

## PlayCanvas (pointer, not run here)
- `npm install playcanvas`, or scaffold a project with `npm create playcanvas@latest`. MIT license. Runs on WebGPU or WebGL2: `pc.createGraphicsDevice(canvas, { deviceTypes: ['webgpu', 'webgl2'] })`.
- Build the app with `AppBase` + `AppOptions`, registering only the component systems you use (render, camera, light). Add `Entity` objects to `app.root` and animate on `app.on('update', dt => ...)`.
- Declarative options: `@playcanvas/react` and `@playcanvas/web-components`. The editor runs in the browser at playcanvas.com.

## Headless harness (scripts/headless.mjs)
- `gl` (headless-gl) gives **WebGL 1 only**, and it needs an X display, so the script re-runs itself under `xvfb-run -a` (exit code 4 means SKIPPED when xvfb is missing).
- The fake canvas returns the same context for `getContext('webgl')`, and null for `webgl2`, so libraries fall back.
- `readPixels` flips rows (GL's origin is bottom-left). `writePNG` has no dependencies.
- Libraries that need WebGL2 (three r163+, PlayCanvas) cannot draw on headless-gl. Babylon pixel rendering on headless-gl was not attempted here. Test engine logic with NullEngine, and check pixels in a browser.
