# Sources

Only pages and files actually opened while writing this skill (2026-12). Web pages were read as data.
Some pages could not be fetched (docs.blender.org returned robots-disallowed). Blender facts come from
the Arch man page, the PyPI page and the local `bpy` 5.3.1 module itself.

## Web
- https://raw.githubusercontent.com/oframe/ogl/master/README.md (OGL: Renderer/Camera/Program/Mesh, WebGL2 with WebGL1 fallback, extras)
- https://app.unpkg.com/regl@2.1.1/files/API.md (regl commands, props/context, framebuffers, instancing via ANGLE_instanced_arrays)
- https://raw.githubusercontent.com/greggman/twgl.js/main/README.md (twgl: programInfo, bufferInfo, setUniforms, framebufferInfo)
- https://twgljs.org/docs/module-twgl_primitives.html (primitive creators and their attribute names)
- https://documentation-epx38z8s4-babylonjs.vercel.app/setup/support/serverSide (Babylon NullEngine for server-side / headless use)
- https://documentation-8jdwu8ka4-babylonjs.vercel.app/divingDeeper/materials/node_material/nodeMaterial (Node Material: blocks, connectTo, build, snippets, editor)
- https://cdn.jsdelivr.net/npm/playcanvas@2.24.2/README.md (PlayCanvas: WebGPU/WebGL2, AppBase example, MIT, React/web components)
- https://man.archlinux.org/man/blender.1.en.txt (blender CLI: -b, -P, -o, -f, -E, --python-exit-code, `--`, argument order)
- https://pypi.org/project/bpy/ (bpy 5.3.1 wheel, one Python version per release (3.13), platforms)
- https://docs.godotengine.org/de/4.4/_sources/tutorials/editor/command_line_tutorial.rst.txt (Godot --headless, --export-release, -s, --write-movie, --fixed-fps)
- https://docs.godotengine.org/fr/4.5/_sources/tutorials/performance/using_multimesh.rst.txt (MultiMesh: set the format before instance_count, visible_instance_count)
- https://docs.godotengine.org/it/4.4/_sources/tutorials/shaders/shader_reference/spatial_shader.rst.txt (spatial shader built-ins and render modes)
- https://godot-de.readthedocs.io/de/3.5/_sources/tutorials/editor/command_line_tutorial.rst.txt (Godot 3.5 command line, opened 2026-12-15: -s runs a script that inherits SceneTree or MainLoop, --path, --no-window, --fixed-fps, --video-driver, --resolution, --audio-driver)
- Not from a page: the Godot 3 MultiMesh/shader names, the upside-down viewport image, linear instance colours in COLOR and sRGB output were seen directly with the Ubuntu godot3 3.5.2 package (installed with apt-get), checked by examples/godot3/check_godot.py.
- https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/graphics/rendermeshinstanced (RenderMeshInstanced signature, 1023/511 limits, enableInstancing)
- https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@12.1/manual/ComponentAPI.html (VisualEffect: Set*/Has*, SendEvent, Reinit, seeds)
- https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@12.1/manual/ExposedPropertyHelper.html (ExposedProperty name -> id)
- https://github.com/keijiro/KlakSpout (KlakSpout: Spout for Unity, Windows D3D11/12, scoped registry)
- https://github.com/keijiro/OscKlak (OscKlak: OSC input extension for Klak, port 9000)
- https://openupm.com/packages/jp.keijiro.klak.motion/ (Klak Motion: procedural motion library package)
- https://www.sidefx.com/docs/houdini/hom/commandline.html (hython, importing hou from Python, licensing)
- https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python (editor-only Python, -run=pythonscript, init_unreal.py)
- https://raw.githubusercontent.com/tixl3d/tixl/main/README.md (TiXL / Tooll3 features, MIT)
- https://notch.one/ (Notch: real-time node-based motion graphics, Windows, licensing pages)
- https://luma.gl/ (luma.gl home: WebGPU and WebGL2 toolkit, package list)
- https://luma.gl/docs/getting-started (createDevice with webgpu/webgl2 adapters, Model with WGSL source, AnimationLoopTemplate, render pass)
- https://luma.gl/docs/packages/engine (engine package: Model, Geometry, ShaderInputs, AnimationLoop)
- https://luma.gl/docs/api-guide/engine/cookbook (shaderInputs.setProps, setInstanceCount)
- https://luma.gl/docs/packages/engine/api/model (ModelProps: source, modules, vertexCount, instanceCount, attributes; draw, setInstanceCount, destroy)
- Failed to fetch (not used as sources): docs.blender.org API and manual pages (robots-disallowed),
  docs.godotengine.org class_multimesh / using_multi_mesh_instance (body truncated), sources.debian.org (JS wall).

## Local packages (scripts/node_modules and the bpy venv)
- npm: gl 8.1.6, ogl 1.0.11, regl 2.1.1, twgl.js 7.0.5, babylonjs 9.39.0 (read: package entry points, `NodeMaterial`
  `build`/`onBuildObservable`/`compiledShaders`, `Animation.evaluate`).
- npm (luma.gl, 2026-12-14): @luma.gl/core 10.0.5, @luma.gl/engine 10.0.5 (MIT), webgpu 0.6.2 (read: `buffer-layout.d.ts`
  attribute entries use `attribute`, `webgpuAdapter.attach`, the WebGPU device's `navigator.gpu` call).
- npm (PicoGL.js, 2026-12-14): picogl 0.17.9 (MIT): README.md, CHANGELOG.md, build/types.d.ts and build/module/*.js
  (read: createApp canvas check, Program reflection, UniformBuffer offset rules, DrawCall.draw dispatch).
  No web page was opened for PicoGL in this run.
- npm (stack.gl, 2026-12-14): READMEs of glslify 7.1.1, gl-shader 4.3.1, gl-fbo 2.0.5, a-big-triangle 1.0.3, gl-buffer 2.1.2,
  glsl-noise 0.0.0, glsl-hsl2rgb 1.1.0, glsl-fast-gaussian-blur 1.0.2 (all MIT). No web page opened.
- PyPI: bpy 5.3.1 (introspected node socket names per `data_type`, `Material.use_nodes` deprecation warning).
- Alfrid and lightgl.js (2026-12-15):
  - https://github.com/yiwenl/Alfrid — README: "A WebGL tool set", default attributes and matrix uniforms, MIT.
  - https://awesome.ecosyste.ms/projects/github.com%2Fyiwenl%2FAlfrid — repo facts (MIT, created 2014, last push 2022-12, listed in awesome-creative-coding).
  - npm `alfrid` 0.4.0 tarball (registry), read locally: `src/alfrid/GLTool.js`, `GLShader.js`, `FrameBuffer.js`, `Geom.js`, `helpers/Draw.js`, `shaders/bigTriangle.vert`, `alfrid.js` exports.
  - https://github.com/evanw/lightgl.js — README: purpose, matrix stack, built-ins, immediate mode, build with `python build.py`, sample cube, MIT.
  - lightgl.js `src/*.js` and `LICENSE` read from raw.githubusercontent.com (evanw/lightgl.js master), for the `gl_` header and the `LIGHTGL` name mangling. Not vendored, not run.
  - npm registry metadata: `lightgl.js` 1.0.1 points to a different repository (juliendargelos/lightgl.js), so it was not installed.

## PlayCanvas glTF (2026-12-16)
- https://github.com/KhronosGroup/glTF/blob/27988cbe931308c7b57bdfae3e4ca9e1a34292e1/specification/2.0/schema/animation.sampler.schema.json — glTF 2.0 sampler schema: LINEAR ("When targeting a rotation, spherical linear interpolation (slerp) should be used"), STEP, CUBICSPLINE (in-tangent, value, out-tangent per key).
- npm package playcanvas@2.24.4 (MIT), `build/playcanvas.mjs` read locally: `Asset.fetchArrayBuffer` (uses `file.contents` when present), `GlbContainerParser`/`GlbParser.parse`, material creation (`baseColorFactor` -> `diffuse.gamma()`), `KHR_materials_unlit`, animation track creation (quaternion sign flip), `AnimCache` (LINEAR = per-component lerp, CUBIC Hermite weights), `GltfExporter.build` and `writeStandardMaterial`, `linearToSrgb`.

## Unity engine rules (2026-12-17)
- https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/transform/eulerangles — rotation order Z, X, Y; modulo 360; values read back may differ; don't set one axis alone.
- https://docs.unity.com/en-us/engine/current/manual/scripting/managing-time-and-frame-rate/fixed-updates — 0 or 1 fixed updates per frame at high frame rates, a backlog of several at low ones.
- https://docs.unity.com/en-us/engine/6000.0/manual/scripting/managing-time-and-frame-rate/time-handling-variations — maximumDeltaTime default 0.3333333; deltaTime and Time.time capped after a hitch; time-logic flowchart caption.
- https://docs.unity3d.com/ja/ScriptReference/Time-maximumDeltaTime.html — bounds FixedUpdate calls per frame to maximumDeltaTime / fixedDeltaTime.
- https://docs.unity3d.com/es//ScriptReference/Time-fixedDeltaTime.html — deltaTime inside FixedUpdate returns the fixed step (2019.4 page; no default stated).
- https://docs.unity3d.com/2022.3/Documentation/Manual/ExecutionOrder.html — Awake, OnEnable, Start, FixedUpdate, Update, yield null, LateUpdate; Awake order across objects not deterministic; Start of objects instantiated mid-frame.
- https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/mathf/smoothdamp — parameters, smoothTime minimum 0.0001, maxSpeed default infinity, Game Programming Gems 4 ch. 1.10, avoids overshoot, NaN with deltaTime 0.
- https://docs.unity.com/en-us/engine/current/script-reference/unityengine/mathf/perlinnoise — returns may be slightly below 0 or above 1; same coordinates give the same value.

## Gaussian splatting (2026-12-21)
- https://ar5iv.labs.arxiv.org/html/2308.04079 -- Kerbl, Kopanas, Leimkuehler, Drettakis, "3D Gaussian Splatting for
  Real-Time Radiance Field Rendering" (2023): Gaussian primitive, Sigma = R S S^T R^T, Sigma' = J W Sigma W^T J^T, front-to-
  back alpha blending, activations, 16x16 tile rasterizer with a depth/tile sort and early stop. Formulas used, no code read.
- https://developer.playcanvas.com/user-manual/gaussian-splatting/formats/ply/ -- the splat PLY property list (x y z,
  scale_0..2, rot_0..3, opacity, f_dc_0..2, f_rest_0..44) and the SH band layout.
- https://docs.rs/crate/tang/0.2.0/source/src/splatting/ply.rs -- a loader's notes on the stored forms: opacity as a logit,
  scales as logs, rot_0 = w. Facts only, no code copied.

