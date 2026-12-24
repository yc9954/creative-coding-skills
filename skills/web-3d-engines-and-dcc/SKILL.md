---
name: web-3d-engines-and-dcc
description: Builds 3D creative-coding work beyond three.js — the WebGL helpers twgl.js, regl, OGL, luma.gl and Alfrid (instancing, framebuffers, raw GLSL), a lightgl.js-style matrix stack, Babylon.js (scene graph, keyframe animation, Node Material in code, NullEngine tests) and PlayCanvas (run on WebGPU) on the web, plus engine and DCC tools — Unity (GPU instancing with RenderMeshInstanced, VFX Graph and Shader Graph, Keijiro's Klak packages; Euler order, fixed timestep, event order and SmoothDamp checked in a Python model), Godot 4 and 3.5 (MultiMesh, GDScript, shaders, headless), Blender Python (bpy procedural meshes, Geometry Nodes built from Python, headless Cycles render with blender -b -P or pip bpy), Houdini (hython), Unreal (Python, Niagara), TiXL / Notch. Includes headless renderers (headless-gl, Dawn WebGPU). Use when the user mentions Babylon, babylon.js, OGL, regl, twgl, luma.gl, picogl, Alfrid, lightgl.js, stack.gl, glslify, PlayCanvas, Unity, VFX Graph, FixedUpdate, Mathf.SmoothDamp, eulerAngles, Godot, gdshader, Blender Python, bpy, geometry nodes, Houdini, Unreal, TiXL, Notch, or 바빌론 / 유니티 / 고도 / 블렌더 파이썬 / 지오메트리 노드 / 언리얼 / 후디니.
---

# Web 3D engines and DCC tools (beyond three.js)

## When to use
- A web 3D sketch where three.js is not the right fit: you want a thin WebGL layer (**twgl.js**), a
  functional and stateless pipeline (**regl**), a tiny scene graph with raw GLSL (**OGL**), one API over
  WebGPU and WebGL2 with WGSL or GLSL (**luma.gl**, the layer under deck.gl), a thin WebGL2 state wrapper
  (**PicoGL.js**: uniform buffers, transform feedback, MRT), Yi-Wen Lin's toolkit (**Alfrid**: default
  attributes and matrix uniforms, FrameBuffer, Draw chains), an OpenGL-style matrix stack with immediate
  mode and `gl_Vertex`-style built-ins (**lightgl.js** model), small npm modules plus GLSL from npm (**stack.gl**:
  glslify, gl-shader, gl-fbo), or a full engine
  with tooling (**Babylon.js**, **PlayCanvas**).
- Procedural content in **Blender** through Python (bpy), meaning meshes, Geometry Nodes and batch renders.
- Rendering **3D Gaussian splats** (captured scenes as PLY: projection, depth-sorted alpha blending, the file
  format): `examples/gaussian_splats/splats.py`, `references/gaussian-splatting.md`.
- Porting a creative idea into **Unity**, **Godot**, **Houdini**, **Unreal**, **TiXL** or **Notch**.
- Not for three.js itself (use the `threejs` skill), WebGPU/WGSL compute (`webgpu-wgsl`), or a single 2D
  fragment shader (`glsl-shaders`).

## Quick start
```bash
cd skills/web-3d-engines-and-dcc/scripts && npm install      # gl, ogl, regl, twgl.js, babylonjs, @luma.gl/*, webgpu, picogl, stack.gl modules
node ../examples/regl/regl-phyllotaxis.mjs --out regl.png --size 800x800   # re-runs itself under xvfb-run
node ../examples/ogl/ogl-instanced-city.mjs --out ogl.png
node ../examples/twgl/twgl-torus-ring.mjs --out twgl.png --time 0.6
node ../examples/stackgl/stackgl-noise-bloom.mjs --out stackgl.png   # glslify + gl-shader + gl-fbo, 3 passes
node ../examples/babylon/babylon-nullengine.mjs              # scene logic checks, no GPU
node ../examples/luma/luma-instanced-field.mjs --out-dir .   # luma.gl on headless WebGPU (Dawn), 2 PNGs + checks
node ../examples/playcanvas/playcanvas-wave-columns.mjs --out-dir .   # PlayCanvas AppBase on headless WebGPU, PNG + checks
node ../examples/playcanvas/playcanvas-gltf-roundtrip.mjs --out-dir .  # glTF in (container asset), anim, GltfExporter out
node ../examples/picogl/check-picogl.mjs                     # picogl: shader compile + recorded GL calls, no pixels
node ../examples/alfrid/alfrid-orbit-spheres.mjs --out alfrid.png   # Alfrid 0.4.0 on headless-gl, FBO + Draw post pass
node ../examples/lightgl/lightgl-matrix-tree.mjs --out tree.png     # lightgl.js-style matrix stack (our lgl.mjs); --selftest
python -m venv v && v/bin/pip install bpy                    # Python must match the wheel (bpy 5.3 = 3.13)
v/bin/python ../examples/blender/bpy_knot_beads.py --out knot.png    # or: blender -b -P file.py -- --out knot.png
bash verify.sh                                               # everything -> gallery/web-3d-engines-and-dcc/
```

## Choosing a tool
| Need | Use |
|---|---|
| Raw GLSL, no framework, little boilerplate | twgl.js (`createProgramInfo`, `primitives`, `m4`, `createFramebufferInfo`) |
| Many passes, instancing, data-viz, predictable state | regl (`regl({...})` commands with `regl.prop`) |
| Small scene graph, your own shaders | OGL (Renderer/Camera/Transform/Mesh/Program) |
| One codebase for WebGPU and WebGL2, WGSL, GPU data-viz layers | luma.gl (`Device` + engine `Model`, shader modules with uniform blocks) |
| Shader building blocks from npm (noise, colour, blur), tiny single-purpose GL wrappers | stack.gl (glslify + gl-shader, gl-fbo, a-big-triangle) |
| Raw WebGL2 features with less boilerplate: UBOs, transform feedback, MRT, instancing | PicoGL.js (`createApp`, `createDrawCall`, `createUniformBuffer`, `createTransformFeedback`) |
| Engine with PBR, physics, GUI, node materials, XR, WebGPU | Babylon.js; PlayCanvas if you want an editor workflow |
| Offline procedural modelling and final-quality stills or animation | Blender bpy + Geometry Nodes + Cycles |
| Native interactive installation, game-engine VFX | Unity (VFX Graph) or Godot (MultiMesh + shaders); Unreal (Niagara) |
| Procedural assets with a node-based simulation workflow | Houdini (hython) |
| Live VJ or show visuals in a node graph | TiXL (open source) or Notch (commercial) |

## Workflow
1. Prototype the look as a shader or small web sketch. Verify it headlessly where you can, then move it to the target engine.
2. Make every example deterministic. Seed RNGs (`mulberry32`, `RandomNumberGenerator.seed`, a VFX `startSeed`,
   `cycles.seed`), and drive animation by frame number (`ctx.tick`, `Time.frameCount`, `goToFrame`).
3. Check numbers, not just pixels:
   - world positions after parenting
   - animation values at fixed frames
   - evaluated vertex counts in Blender
   - a projected point in twgl
4. Render a PNG and **look at it**. Then run the repo's `scripts/check_image.py`, which catches blank output.

## Core patterns (details in references/)
- **twgl:** `programInfo` plus `bufferInfo`, then `setBuffersAndAttributes`, `setUniforms` and `drawBufferInfo`.
  Render-to-texture is `createFramebufferInfo`, `bindFramebufferInfo(gl, fbi)`, then a blit with `bindFramebufferInfo(gl, null)`.
- **regl:** describe a command once (vert, frag, attributes with `divisor: 1` for instances, uniforms and
  framebuffer), then call it with props each frame. `regl.framebuffer` gives offscreen passes and ping-pong.
- **OGL:** create `new Renderer({ webgl: 2 })` and check `renderer.isWebgl2` to choose the GLSL dialect. Mark instanced attributes with `instanced: 1`.
- **Babylon:** for headless tests, use `new NullEngine()` with `new Scene(engine)`, and read
  `TransformNode.getAbsolutePosition()` and `Animation.evaluate(frame)`.
  Build Node Materials in code from InputBlock, TransformBlock and the Vertex/FragmentOutputBlock, then call
  `addOutputNode` and `build()`. `serialize()` and `NodeMaterial.Parse()` round-trip the graph.
- **Blender:** `mesh.from_pydata`, then a Geometry Nodes group created with
  `bpy.data.node_groups.new(name, 'GeometryNodeTree')` and `interface.new_socket(...)`.
  Attach it with `obj.modifiers.new(name, 'NODES').node_group = ng`, read the result with
  `evaluated_get(depsgraph).to_mesh()`, and render with Cycles on the CPU (`bpy.ops.render.render(write_still=True)`).
- **Unity:** `Graphics.RenderMeshInstanced(rp, mesh, 0, matrices, count, start)` every frame, in batches of 511 or fewer.
  For VFX Graph, use `ExposedProperty` and `SetFloat/SetVector3`, plus `SendEvent` for bursts.
- **luma.gl (v10):** get a `Device` (`luma.createDevice({ adapters: [webgpuAdapter, webgl2Adapter] })` in a browser,
  or `webgpuAdapter.attach(gpuDevice)` around a device you already have). Build `new Model(device, { source, modules,
  vertexCount, instanceCount, bufferLayout, attributes })`, where `source` is one WGSL string with both stages.
  Uniforms live in a shader module (`{ name: 'app', uniformTypes: { time: 'f32' } }`) set by
  `model.shaderInputs.setProps({ app: { time } })`. Draw with `device.beginRenderPass({ framebuffer, clearColor })`,
  `model.draw(pass)`, `pass.end()`, `device.submit()`. Instances: one interleaved buffer with
  `stepMode: 'instance'`, and `model.setInstanceCount(n)` to draw fewer.
- **PicoGL.js (WebGL2 only):** `PicoGL.createApp(canvas)`, then `await app.createPrograms([vs, fs, { transformFeedbackVaryings }], ...)`.
  A `VertexArray` takes `vertexAttributeBuffer(loc, buf)` and `instanceAttributeBuffer(loc, buf)` (divisor 1), and the
  `DrawCall` takes its vertex and instance counts from it. GPU particles: two buffer pairs, a `TransformFeedback` that
  writes the other pair, `app.enable(PicoGL.RASTERIZER_DISCARD)` around the update draw, then swap.
  `createUniformBuffer([PicoGL.FLOAT_VEC4, ...]).set(i, v).update()` and `drawCall.uniformBlock('Name', ub)`.
- **stack.gl:** `#pragma glslify: snoise = require(glsl-noise/simplex/3d)` in a shader, then
  `glslify.compile(src, { basedir })` inlines the module with renamed symbols. `createShader(gl, vs, fs)` reflects
  uniforms and attributes (`shader.uniforms.time = t` after `bind()`; a sampler takes `fbo.color[0].bind(unit)`).
  `createFBO(gl, [w, h], { depth: false })`, `fbo.bind()`, and `bigTriangle(gl)` for every full-screen pass.
- **Godot:** set the `MultiMesh` format, then `instance_count`, then `set_instance_transform` and `set_instance_color`.
  The `.gdshader` uses `INSTANCE_ID` for per-instance phase.

## Gotchas
- **Godot 3 under xvfb can die with "Illegal instruction" in Mesa's llvmpipe** (seen 2026-12-24 on an AVX-512
  cloud host, no image written, while softpipe rendered the scene). `examples/godot3/check_godot.py` now retries
  with `GALLIUM_DRIVER=softpipe` when no PNG appears, and all its checks pass that way.
- Gaussian splats: sort by depth before compositing (the same formula in the wrong order shows the far splat);
  splats near the camera are drawn with the local affine projection, 17.8% off the true covariance for a big splat
  3 units away; a splat thinner than a pixel disappears unless about 0.3 px^2 is added to its screen covariance;
  trained PLY files store opacity as a logit and scales as logs.
- **headless-gl is WebGL 1 only** and needs an X server. `scripts/headless.mjs` re-runs the script under
  `xvfb-run -a` and supplies a fake canvas. Libraries that need WebGL2, such as three r163+, can't draw on it.
- twgl's FBO code does `instanceof WebGLTexture` checks. Without browser globals it throws "unknown attachment type",
  so the harness defines the `WebGL*` globals and `Symbol.toStringTag`.
- **regl framebuffers have depth.** Clear depth (`regl.clear({depth: 1, framebuffer})`) or set `depth: {enable: false}`.
  Otherwise the second frame, or a never-cleared buffer, shows nothing.
- `readPixels` is bottom-up, so flip the rows before writing a PNG.
- **luma.gl in Node:** its WebGPU device calls `navigator.gpu.getPreferredCanvasFormat()`, which Node lacks. Define
  `navigator.gpu` as the Dawn instance from the `webgpu` package before `webgpuAdapter.attach()`.
- **PlayCanvas in Node:** it renders only through a canvas context. `scripts/playcanvas-node.mjs` gives it a fake
  canvas whose `getContext('webgpu')` returns an object with `configure()` and `getCurrentTexture()`; add
  `COPY_SRC` to the texture usage so you can read it back, and read with the device from `configure()` (PlayCanvas's
  own), not the one you created: textures can't cross devices. Hand it `navigator.gpu` with a `requestAdapter` that
  keeps Dawn's `featureLevel`. Its built-in shaders are WGSL, so glslang/twgsl are only needed for GLSL user shaders.
- **PlayCanvas glTF:** a GLB needs no server: `new pc.Asset(name, 'container', { url: name, filename: name, contents:
  arrayBuffer })` is loaded by the real ContainerHandler (register `pc.ContainerHandler`, and `pc.AnimComponentSystem`
  to play clips). Three surprises, all measured: LINEAR rotation keys are blended component-wise and normalised (nlerp),
  not slerped, up to 2.2 deg off between 120 deg keys, so key rotations closer together if the path matters;
  `KHR_materials_unlit` turns lighting off but leaves diffuse white, so scene ambient is still added (set the unlit
  material's `diffuse` to black for exact colours); `GltfExporter` writes the current pose without the animation and
  writes a mesh shared by two nodes twice.
- **stack.gl:** `glsl-fast-gaussian-blur` assumes LINEAR filtering; gl-fbo textures default to NEAREST, so set
  `fbo.color[0].minFilter = magFilter = gl.LINEAR`. glslify's `basedir` must be the folder whose `node_modules`
  holds the GLSL packages. Most stack.gl modules are CommonJS from 2014-2018: load them with `require`.
- **PicoGL `createUniformBuffer` pads a vec3 to four floats**, so a `FLOAT` after a `FLOAT_VEC3` lands at float
  offset 4, while GLSL std140 packs it at 3. Use `vec4`, or put scalars before the vec3 (checked in `check-picogl.mjs`).
- PicoGL in Node: the package `main` (UMD) touches `self` and fails; import `picogl/build/module/picogl.js`.
  The README's instanced-drawing snippet has a stray `;` mid-chain and calls `offsets` `offset`.
- luma.gl `bufferLayout` attribute entries take `attribute:` (the type in `buffer-layout.d.ts`), not `name:`.
  Offscreen models need `colorAttachmentFormats: ['rgba8unorm']` and `depthStencilAttachmentFormat: undefined`
  to match a framebuffer with no depth texture.
- Babylon `NodeMaterial.build()` is **asynchronous** under NullEngine. Wait for `onBuildObservable`. Until then,
  `compiledShaders` holds only comment headers, and the console says "Build is already in progress".
- Babylon in Node: `require('babylonjs')` (UMD). It logs a "Babylon.js vX - Null engine" banner, which you can filter out in CI.
- **Blender argument order matters:** in `blender -b file.blend -o out -f 1`, the output must come before the frame and after the file.
  Script arguments go after `--`. Add `--python-exit-code 1` so errors fail the process.
- **pip bpy** supports exactly one Python minor version per release, and the wheel is large (about 430 MB, 1.1 GB installed).
- Blender 4.x/5.x node sockets depend on `data_type` (Compare INT has only `A` and `B`), so address sockets **by name**.
  Ico Sphere `Subdivisions = 1` is the 12-vertex base icosahedron, so Subdivisions 3 gives 162 verts.
- Blender 5.x deprecates `Material.use_nodes`, because new materials and worlds already have node trees.
  The default AgX view transform lifts the blacks, so set `view_transform = 'Standard'` for graphic looks.
- Unity throws if the material lacks `enableInstancing`. RenderMeshInstanced draws only in the current frame.
- Unity Euler angles rotate about **Z, then X, then Y**. A rotation ported from a ZYX / XYZ tool (Blender's
  default XYZ, three.js 'XYZ') lands elsewhere unless the order is converted; Euler(90, 0, 90) on forward points down
  in Unity and along +X in XYZ order. Values read back from `eulerAngles` may differ from what you set (180,0,0
  equals 0,180,180), so keep your own angle and assign the whole vector, or multiply quaternions.
- Unity time: `Time.deltaTime` is capped at `Time.maximumDeltaTime` (default 1/3 s), so after a hitch `Time.time`
  lags the wall clock for good; drive installation shows that must stay in sync from `Time.unscaledTime` or
  `Time.realtimeSinceStartupAsDouble`. FixedUpdate runs 0 or 1 times per frame above 50 fps and 1 or 2 at 30 fps
  (fixedDeltaTime 0.02), and up to maximumDeltaTime / fixedDeltaTime (17) times after a hitch: put physics and
  per-step simulation there, input and visuals in Update. Awake order across objects is not defined; read other
  objects in Start. An object instantiated in Update starts on the next frame.
- `Mathf.SmoothDamp` keeps state in `ref currentVelocity`: keep one velocity field per smoothed value, and never call it
  with deltaTime 0 (the reference says the velocity becomes NaN). `smoothTime` is approximate: the value is about 59%
  of the way after one smoothTime and 98% after three. `Mathf.PerlinNoise` can return slightly below 0 or above 1:
  clamp it before using it as a colour or index.
- Godot: changing `MultiMesh.transform_format` after `instance_count` is not allowed.
- Godot 3 (seen in 3.5.2 GLES3): MultiMesh instance colours arrive in the shader's `COLOR` as linear values
  and the frame is sRGB-encoded on output, so `Color(0.2, ...)` shows as about 124/255, not 51; with
  `color_format` left at NONE, `COLOR` is 1. `root.get_texture().get_data()` is upside down: call `flip_y()`.
  Godot 3 names: `Spatial`, `Transform`, `MultiMeshInstance`, `set_shader_param`, `hint_color`, `.shader`.
  `TIME` in shaders wraps at 3600 s, so derive animation from your own uniform for long shows.
- Unreal Python runs only in the editor, never in packaged builds. Houdini's `import hou` takes a licence.

## Where to look next
- `references/web-engines.md`: twgl, regl, OGL, Babylon and PlayCanvas patterns, plus how the headless harness works.
- `references/gaussian-splatting.md`: splat maths, the PLY layout, what the checks measured.
- `references/dcc-tools.md`: Blender bpy (CLI, Geometry Nodes, Cycles), Unity, Godot, Houdini, Unreal, TiXL and Notch.
- `references/sources.md`: pages actually opened.
- Examples:
  - `examples/ogl/ogl-instanced-city.mjs`: 576 instanced boxes, wave height
  - `examples/regl/regl-phyllotaxis.mjs`: 3000 instanced petals into an FBO, then a post pass
  - `examples/twgl/twgl-torus-ring.mjs`: primitives, FBO, blit
  - `examples/stackgl/stackgl-noise-bloom.mjs`: glslify (noise, hsl2rgb, gaussian blur) + gl-shader + gl-fbo, 3-pass bloom
  - `examples/babylon/babylon-nullengine.mjs`: graph, animation and Node Material checks
  - `examples/luma/luma-instanced-field.mjs`: luma.gl Model, 4000 instanced discs, uniform swirl, pixel checks
  - `examples/playcanvas/playcanvas-wave-columns.mjs` + `scripts/playcanvas-node.mjs`: PlayCanvas AppBase, 144
    lit StandardMaterial columns on a sine wave, an unlit marker found with `camera.worldToScreen`, pixel checks
  - `examples/playcanvas/playcanvas-gltf-roundtrip.mjs`: a GLB written byte by byte (hierarchy, two materials, LINEAR /
    STEP / CUBICSPLINE samplers) loaded as a container asset, played on the anim component, exported with
    `pc.GltfExporter`, read back with an independent GLB reader and loaded again
  - `examples/picogl/`: PicoGL transform-feedback particles + instanced draw with a uniform block (`index.html` for the
    browser, `check-picogl.mjs` for Node)
  - `examples/alfrid/alfrid-orbit-spheres.mjs`: Alfrid GL/GLShader/Geom/FrameBuffer/Draw, depth fix for WebGL1 FBOs
  - `examples/lightgl/lgl.mjs` + `lightgl-matrix-tree.mjs`: our engine on lightgl.js's model (matrix stack,
    `gl_` built-ins, immediate mode), a recursive tree drawn with push/pop
  - `examples/blender/bpy_knot_beads.py`: trefoil tube plus random beads via Geometry Nodes, rendered with Cycles
  - `examples/godot3/`: Godot 3.5 port of the knot beads (MultiMesh, INSTANCE_ID pulse, instance colour), run under
    xvfb with GLES3 by `check_godot.py`, which measures the renders
  - `examples/unity/*.cs`, `examples/godot/*` (Godot 4): code only
  - `examples/gaussian_splats/splats.py`: Gaussian splat renderer in NumPy (EWA projection, front-to-back
    compositing with the 1/255 cut and early stop, PLY read/write; `--selftest`, 10 checks)
  - `examples/unity_style/unitymodel.py`: Unity's Euler order, frame and fixed-step clock, event order and
    SmoothDamp modelled in Python from the manual and scripting reference (`--selftest`, 12 checks)
- Helpers: `scripts/headless.mjs` (context, fake canvas, PNG writer), `scripts/webgpu-node.mjs` (Dawn device,
  texture readback; trimmed copy of the webgpu-wgsl skill's helper), `scripts/fake-webgl2.mjs` (a recording WebGL2
  stand-in that draws nothing) and `scripts/verify.sh`.

## Verification status
Added 2026-12-21: `examples/gaussian_splats/splats.py --selftest` 10/10 in a few seconds (quaternions, projection
exact for an isotropic splat and 0.0% vs 17.8% off a Monte Carlo projection far vs near, compositing order, summed
alpha within 0.2% of the closed form with the 1/255 cut, early stop bound, sub-pixel dilation, PLY round trip to
1.2e-7, 12000 splats at 400x300 in about 1 s); the two-view render `gallery/web-3d-engines-and-dcc/gaussian-splats.png`
inspected. Untested: a trained scene from a real capture, view-dependent colour, GPU viewers.

Run in this repo on Linux (node 22, Mesa llvmpipe, xvfb-run), 2026-12-12. `bash skills/web-3d-engines-and-dcc/scripts/verify.sh` printed `verify: ALL PASSED` in about 6 s:
- **Rendered headlessly on headless-gl (WebGL1) and inspected visually:**
  - OGL: 576 instances in one draw, WebGL1 fallback, 46.8% coverage
  - regl: 3000 instances, 69.6% coverage
  - twgl: origin projects to (0, 0); the centre pixel is the purple torus, rgb(187,114,255)
  - All pass `check_image.py`, with stddev 37.6, 40.2 and 54.1.
- **Babylon.js 9.39 NullEngine:** 10 numeric checks pass:
  - child world position (2, 1, -2) under a rotated, scaled parent
  - AABB 2×2
  - linear and eased keyframes at fixed frames (π/2, 3π/2, 1.5, 0.375)
  - `goToFrame(20)` sets 2π/3
  - generated Node Material GLSL contains the uniform and the transform chain
  - `serialize`/`Parse` round-trips 8 blocks
- **luma.gl 10.0.5 on headless WebGPU** (2026-12-14; `webgpu` 0.6.2 = Dawn, OpenGL compatibility backend on llvmpipe):
  - a one-triangle Model whose colour comes from a uniform block reads back rgb(230,102,76) at the centre
  - the instanced field renders the same pixels for the same `time` and differs on 60.9% of pixels at time 1.5
  - corner pixel is the clear colour; coverage 60.5%; `setInstanceCount(2000)` drops it to 27.5%
  - both frames inspected visually, stddev 58.3 and 58.6
  - Not run: the WebGL2 adapter, a browser canvas context, `AnimationLoopTemplate`, core-feature WebGPU on a real GPU.
- **PlayCanvas 2.24.4 on headless WebGPU** (2026-12-15; same Dawn/llvmpipe path, fake canvas context):
  - `device.isWebGPU` is true; corner pixel equals the clear colour
  - the unlit red marker reads (255,0,0) at the pixel `camera.worldToScreen` gives; disabling the marker removes it
  - same time twice gives identical bytes; t=0 vs t=1 differ on 22.1% of pixels; coverage 25.3%; frame inspected visually
  - Not run: `pc.Application` with its own rAF loop in a browser, the WebGL2 device, textures and images inside
    glTF (no `createImageBitmap` in Node), skinning and morph targets, `@playcanvas/react`, web components and the editor.
- **PlayCanvas glTF in and out** (2026-12-16, 2.24.4, same WebGPU path): `playcanvas-gltf-roundtrip.mjs` passes 25 checks.
  - a 5160-byte hand-written GLB loads as a container asset from memory: 2 renders, 2 materials, 1 animation; vertex and
    index counts (38/72, 24/36) and every node's name, parent, translation and scale equal what was written
  - baseColorFactor (linear) becomes `diffuse` = sRGB-encoded factor (1e-6); roughness becomes gloss with glossInvert;
    the unlit material gets `useLighting = false` with the colour in `emissive` and diffuse left white
  - LINEAR rotation equals nlerp to 2.4e-6 deg and is up to 2.21 deg off slerp between 120 deg keys (0 at the keys);
    a key stored as +350 deg turns the short way (-5 deg at mid-time); STEP holds each key; CUBICSPLINE scale equals the
    glTF Hermite formula with tangents times key spacing (2e-8); the clip loops after 2 s
  - the unlit beacon reads 89,188,252 under ambient 0.25,0.25,0.3 = sRGB(factor + linear ambient), and 63,179,243 =
    sRGB(factor) once its diffuse is black; the clear colour is written unencoded (0.07 -> 18)
  - `GltfExporter` output (4036 bytes) parses with our own reader: names, counts, KHR_materials_unlit and the linear
    factors back to 1e-6; it has no animations and 3 meshes for 2 (arm and tip each get a copy); loaded again it renders
    byte-identically to the original; the 4-pose strip renders identically twice
- **stack.gl** (2026-12-14; glslify 7.1.1, gl-shader 4.3.1, gl-fbo 2.0.5, a-big-triangle 1.0.3, glsl-noise, glsl-hsl2rgb,
  glsl-fast-gaussian-blur) on headless-gl: 7 checks pass (no `#pragma` left, noise and hsl2rgb code inlined, gl-shader
  reflection, same time gives identical pixels, time +2 differs on 87.1%, bloom raises mean brightness 41.7 to 48.9);
  800x600 render inspected visually.
- **PicoGL.js 0.17.9** (2026-12-14), **partial: no pixels.** No WebGL2 exists headless here (headless-gl is WebGL1, no browser).
  - `glslangValidator` compiles all four GLSL ES 3.00 shaders.
  - The library's own code runs on a recording stub, and 13 call checks pass: varyings `vPos`/`vVel` in SEPARATE_ATTRIBS,
    RASTERIZER_DISCARD around a POINTS draw of N, transform-feedback objects alternating per frame, an instanced
    6-vertex draw of N with divisors 1, 32 uniform-block bytes in std140 order bound at base 0, `uniform1f` for the sim.
  - Seeded initial data is identical for the same seed; the vec3-then-float packing mismatch is reproduced.
  - Untested: anything drawn, `index.html` in a browser, the simulation's look.
- **Alfrid 0.4.0** (2026-12-15, npm, MIT) run for real on headless-gl (WebGL1): 5 checks pass (not blank, lit centre
  sphere, vignette, nearest ball overlaps the centre sphere, depth test in the FBO). Negative control: without our depth
  renderbuffer the depth check fails, which shows the WebGL1 FrameBuffer gotcha is real. Untested: WebGL2 path,
  OrbitalControl / Scheduler loop in a browser, loaders (glTF, OBJ, HDR).
- **lightgl.js** (2026-12-15): the library itself is untested (not on npm; the npm `lightgl.js` is an unrelated fork, not
  installed). `examples/lightgl/lgl.mjs` is our own engine on its model; `--selftest` passes 16 checks (degrees in
  rotate, post-multiply order, push/pop and per-mode stacks, perspective near/far, inverse, `gl_` name rewriting,
  README cube draws red, `project()` matches the GPU, immediate-mode triangle, normal matrix under non-uniform scale,
  stack left empty); the 800x600 tree render inspected visually.
- **Blender bpy 5.3.1** (pip wheel, Python 3.13 venv, no Blender binary):
  - Geometry Nodes evaluated to exactly 12600 vertices (expected count)
  - Cycles CPU rendered at 24 samples, 640×480, in about 3 s, stddev 65.2, inspected visually
  - `verify.sh` looks for `$CC_BPY_PYTHON`, then `~/.cache/cc-bpy-venv`, then `blender`, and prints SKIPPED if none exists
  - The `blender -b -P` path itself was not run (no binary).
- **Godot 3.5.2** (Ubuntu godot3 package, added 2026-12-15): `check_godot.py` runs `knot_beads.gd` 6 times
  (`xvfb-run godot3 --video-driver GLES3 -s knot_beads.gd -- out.png MODE SEED`, llvmpipe). BEAD positions
  match the knot formula; in the unshaded top view 83 unblocked bead centres sit where the orthographic camera
  maths puts them (x mirrored: 12/83) and show the instance colour sRGB-encoded within 1.1/255 (as written: off by
  73/255); 29 isolated beads have radius 0.12*scale within 0.6 px; the INSTANCE_ID pulse fits 21/21 within
  0.13 px (reversed order 9/21, no pulse 4/21); with MultiMesh colours off every centre is white (254);
  seed 7 twice gives identical pixels. `gallery/web-3d-engines-and-dcc/godot3-knot-beads.png`.
- **Unity behaviour model** (added 2026-12-17): `examples/unity_style/unitymodel.py --selftest` passes 12 checks,
  run by `scripts/verify.sh`: yaw 90 turns forward into +X and pitch 90 turns up into forward; Euler(90,0,90) on
  forward is down in ZXY and +X in XYZ; 1, 361 and -359 give one rotation; (180,0,0) equals (0,180,180); at 120 fps
  each frame has 0 or 1 FixedUpdate and at 30 fps 1 or 2, 50 per second in both; a 1.016 s hitch gives
  deltaTime 1/3, Time.time 0.683 s behind real time and 17 fixed steps (the bound); Awake/OnEnable, Start,
  FixedUpdate, Update, resumed coroutine, LateUpdate in that order, and an object spawned in Update starts next
  frame; SmoothDamp 0 -> 10 with smoothTime 0.3 is monotonic, never past 10, 5.93 at 0.3 s against 5.94 for the
  critically damped curve; maxSpeed 5 holds the speed at 4.86/s and reaches 9.9 at frame 144 instead of 60;
  smoothTime 0 acts as 0.0001; a fast approach stops at the target with zero velocity. The render
  `gallery/web-3d-engines-and-dcc/unity-time-euler-damp.png` is identical twice and not blank. Our reading: the
  axis sign conventions, the overshoot guard and the 0.02 s fixed step default; Unity itself not run.
- **Untested (code only, no runtime here):**
  - Unity C# (`InstancedPhyllotaxis.cs`, `VfxGraphDriver.cs`)
  - Godot 4 GDScript + `.gdshader` (the Godot 3 port runs), `--headless`, export, and Godot 3 with GLES2
  - Houdini, Unreal, TiXL and Notch notes
  - Babylon pixel rendering (not attempted; NullEngine draws nothing)
