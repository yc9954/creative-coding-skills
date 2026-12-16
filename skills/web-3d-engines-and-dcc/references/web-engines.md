# Web 3D engines and WebGL helpers beyond three.js

Pick by how much engine you want. Each one is a different trade-off between control and convenience.

| Library | What it is | Pick it when | Headless here |
|---|---|---|---|
| **twgl.js** 7 | Thin helpers over raw WebGL (programs, buffers, uniforms, FBOs, `m4`, `primitives`) | You want raw GLSL and no scene graph, but not the boilerplate | Yes: WebGL1 on headless-gl |
| **regl** 2 | Functional and stateless: every draw call is a command built from a plain object | Many passes, instancing, data-viz, ping-pong; you want state you can predict | Yes: WebGL1 on headless-gl |
| **OGL** 1 | Small three-like scene graph (Renderer, Camera, Transform, Mesh, Program) with raw GLSL | You want a scene graph and transforms but write the shaders yourself | Yes: falls back to WebGL1 |
| **Babylon.js** 9 | Full engine: PBR, physics, GUI, Node Material Editor, WebGL2 and WebGPU | Games, product viewers, XR, node-based materials, tooling (Inspector) | Scene logic only: `NullEngine` |
| **PlayCanvas** 2 | Full engine (MIT) with a browser editor, WebGL2 and WebGPU, ECS (`Entity` + components) | Team or editor workflow, glTF-heavy apps, `@playcanvas/react` or web components | Run on headless WebGPU (Dawn), PNG + pixel checks |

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

## Alfrid (Yi-Wen Lin's WebGL toolkit)
- npm `alfrid` 0.4.0 (2020), MIT. Bundled UMD build `build/alfrid.js` with gl-matrix inside; WebGL1 by default,
  WebGL2 with `GL.init(canvas, { useWebgl2: true })` (falls back to WebGL1 when it can't get one).
- One global `GL` (a GLTool): `GL.init(canvas)`, `GL.clear(r, g, b, a)`, `GL.setMatrices(camera)`, `GL.rotate(mat4)`
  sets the model matrix, `GL.draw(mesh)` fills the default uniforms `uProjectionMatrix`, `uViewMatrix`, `uModelMatrix`,
  `uNormalMatrix` (mat3 from view*model, so normals come out in view space) and `uModelViewMatrixInverse`.
- Meshes use the default attributes `aVertexPosition`, `aTextureCoord`, `aNormal`. `Geom.plane(w, h, segs, 'xz')`,
  `Geom.sphere(size, segs)`, `Geom.cube(w, h, d)`, `Geom.bigTriangle()` (full-screen pass, attribute `aPosition`,
  varying `vTextureCoord`, vertex shader in `ShaderLibs.bigTriangleVert`).
- `new GLShader(vs, fs)`, `shader.bind()`, `shader.uniform(name, type, value)` or `shader.uniform({ name: value })`
  (type guessed from length). `new FrameBuffer(w, h)`, `fbo.bind()` / `unbind()`, `fbo.texture`.
- `new Draw().setMesh(m).useProgram(vs, fs).uniform(...).uniformTexture(name, tex, unit).bindFrameBuffer(fbo).draw()`
  chains a whole pass. Also `CameraPerspective` (`setPerspective(fovRadians, aspect, near, far)`, `lookAt(eye, target, up)`),
  `OrbitalControl`, `FboPingPong`, `EaseNumber`/`TweenNumber`, `Scheduler.addEF(fn)` for the frame loop, glTF/OBJ/HDR loaders.
- Gotchas found running it here (`examples/alfrid/alfrid-orbit-spheres.mjs`):
  - In WebGL1 without `WEBGL_depth_texture`, `FrameBuffer` still tries a `DEPTH_COMPONENT` texture (one INVALID_ENUM) and
    attaches no depth, so 3D drawn into it has no depth test. Attach a `DEPTH_COMPONENT16` renderbuffer yourself
    (the example does; `--no-depth-fix` shows the broken result).
  - `GL.useShader(s)` before `s.bind()` makes `bind()` skip `useProgram`; just call `shader.bind()`.
  - A sampler named `texture` fails to compile on desktop Mesa (clashes with `texture()`); name it `uScene` or similar.
  - In Node, importing the bundle starts `Scheduler`'s requestAnimationFrame loop; stub `requestAnimationFrame` and set
    `window.innerWidth/innerHeight` (GL.init reads them). The bundle's `default.glm` is gl-matrix.

## lightgl.js model (Evan Wallace, MIT, 2011)
- "Lower level than many WebGL libraries", no scene graph. It brings back OpenGL's modelview/projection matrix stack,
  GLSL built-ins and immediate mode. The original is a single `lightgl.js` built from `src/` with `python build.py`;
  it is not on npm (the npm package of that name is someone else's fork).
- API shape: `var gl = GL.create()`, `GL.Mesh.cube()` / `plane()` / `sphere()`, `new GL.Shader(vs, fs)`,
  `shader.uniforms({...}).draw(mesh)`, `gl.onupdate = (seconds) => ...`, `gl.ondraw = () => ...`, `gl.animate()`,
  `gl.loadIdentity()`, `gl.translate()`, `gl.rotate(degrees, x, y, z)`, `gl.pushMatrix()` / `popMatrix()`,
  `gl.matrixMode(gl.PROJECTION)`, `gl.perspective()`, `gl.begin(gl.LINES)` ... `gl.vertex()` ... `gl.end()`.
- Shaders may use `gl_Vertex`, `gl_Normal`, `gl_TexCoord`, `gl_Color`, `gl_ModelViewMatrix`, `gl_ProjectionMatrix`,
  `gl_ModelViewProjectionMatrix`, `gl_NormalMatrix` and `ftransform()`. GLSL ES reserves `gl_`, so lightgl rewrites those
  names to a `LIGHTGL` prefix and uploads only the matrices a shader mentions.
- Here: `examples/lightgl/lgl.mjs` is our own engine on that model (`wrap(gl)` adds the stack, `L.Shader`, `Mesh`,
  begin/end; `gl_TexCoord` is a vec2 here, vec4 in lightgl). `lightgl-matrix-tree.mjs` draws a recursive tree with
  push/pop and has `--selftest`. Good for teaching transforms and for porting old OpenGL sketches line by line.

## PlayCanvas (run on headless WebGPU)
- `npm install playcanvas`, or scaffold a project with `npm create playcanvas@latest`. MIT license. Runs on WebGPU or WebGL2: `pc.createGraphicsDevice(canvas, { deviceTypes: ['webgpu', 'webgl2'] })`.
- Build the app with `AppBase` + `AppOptions`, registering only the component systems you use (render, camera, light). Add `Entity` objects to `app.root` and animate on `app.on('update', dt => ...)`.
- Declarative options: `@playcanvas/react` and `@playcanvas/web-components`. The editor runs in the browser at playcanvas.com.
- In Node (`examples/playcanvas/playcanvas-wave-columns.mjs`): `createPlayCanvasApp()` in `scripts/playcanvas-node.mjs`
  sets up a fake canvas and `navigator.gpu` over Dawn, then `pc.createGraphicsDevice(canvas, { deviceTypes: ['webgpu'] })`
  and an `AppBase` with render/camera/light systems. Step frames yourself with `app.update(dt); app.render();`
  instead of the rAF loop, then copy `getCurrentTexture()` back with the device PlayCanvas configured.
- Unlit colour you can test against: `StandardMaterial` with `useLighting = false`, black `diffuse` and an `emissive`
  colour reads back exactly; `camera.camera.worldToScreen(pos)` gives the pixel to look at (y is top-down).

### glTF in and out (`examples/playcanvas/playcanvas-gltf-roundtrip.mjs`)
```js
const ctx = await createPlayCanvasApp({ width, height, systems: ['AnimComponentSystem'], handlers: ['ContainerHandler'] });
const asset = new pc.Asset('totem.glb', 'container', { url: 'totem.glb', filename: 'totem.glb', contents: glbArrayBuffer });
asset.once('load', () => {
  const e = asset.resource.instantiateRenderEntity(); app.root.addChild(e);
  e.addComponent('anim', { activate: true });
  e.anim.assignAnimation('spin', asset.resource.animations[0].resource);
  e.anim.baseLayer.activeStateCurrentTime = 1.25;   // pose at a chosen time, then app.update(0)
});
app.assets.add(asset); app.assets.load(asset);       // `contents` skips the download, the real GlbParser runs
const glb = await new pc.GltfExporter().build(entity); // ArrayBuffer, the current pose
```
Measured (all asserted):
- Materials: glTF `baseColorFactor` and `emissiveFactor` are linear and PlayCanvas stores colours sRGB-encoded, so
  `material.diffuse` = sRGB(factor); the exporter converts back (1e-6). `roughnessFactor` lands in `gloss` with
  `glossInvert = true`.
- `KHR_materials_unlit`: `useLighting = false`, colour moved to `emissive`, `diffuse` left at white, and the ambient
  term still uses diffuse. Under ambient 0.25,0.25,0.3 the beacon read sRGB(factor + linear ambient). Set the
  material's `diffuse` to black after loading for true unlit colour.
- Samplers: LINEAR on `rotation` is component lerp + normalise (nlerp), not the slerp the glTF sampler schema says
  should be used: up to 2.21 deg off between keys 120 deg apart, 0 at keys. The parser flips the sign of a key whose dot
  with the previous one is negative, so a +350 deg key goes the short way (-10 deg). STEP and CUBICSPLINE match the
  spec formulas; clips loop by default.
- The camera clear colour is written as given (no sRGB encoding), unlike material colours.
- `GltfExporter.build(entity)` returns a GLB of the current pose: no animations, and one mesh per mesh instance (a
  mesh shared by two nodes comes out twice). Re-imported, it renders byte-identically to the original.
- Not run: textures and images inside glTF (the parser decodes images with `createImageBitmap`/`Image`, which Node
  lacks), skinning, morph targets, Draco/meshopt compression.

## Headless harness (scripts/headless.mjs)
- `gl` (headless-gl) gives **WebGL 1 only**, and it needs an X display, so the script re-runs itself under `xvfb-run -a` (exit code 4 means SKIPPED when xvfb is missing).
- The fake canvas returns the same context for `getContext('webgl')`, and null for `webgl2`, so libraries fall back.
- `readPixels` flips rows (GL's origin is bottom-left). `writePNG` has no dependencies.
- Libraries that need WebGL2 (three r163+, PlayCanvas) cannot draw on headless-gl; PlayCanvas draws on headless WebGPU instead (see above). Babylon pixel rendering on headless-gl was not attempted here. Test engine logic with NullEngine, and check pixels in a browser.
