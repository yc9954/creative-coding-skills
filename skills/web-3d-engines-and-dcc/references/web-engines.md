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

## PlayCanvas (pointer, not run here)
- `npm install playcanvas`, or scaffold a project with `npm create playcanvas@latest`. MIT license. Runs on WebGPU or WebGL2: `pc.createGraphicsDevice(canvas, { deviceTypes: ['webgpu', 'webgl2'] })`.
- Build the app with `AppBase` + `AppOptions`, registering only the component systems you use (render, camera, light). Add `Entity` objects to `app.root` and animate on `app.on('update', dt => ...)`.
- Declarative options: `@playcanvas/react` and `@playcanvas/web-components`. The editor runs in the browser at playcanvas.com.

## Headless harness (scripts/headless.mjs)
- `gl` (headless-gl) gives **WebGL 1 only**, and it needs an X display, so the script re-runs itself under `xvfb-run -a` (exit code 4 means SKIPPED when xvfb is missing).
- The fake canvas returns the same context for `getContext('webgl')`, and null for `webgl2`, so libraries fall back.
- `readPixels` flips rows (GL's origin is bottom-left). `writePNG` has no dependencies.
- Libraries that need WebGL2 (three r163+, PlayCanvas) cannot draw on headless-gl. Babylon pixel rendering on headless-gl was not attempted here. Test engine logic with NullEngine, and check pixels in a browser.
