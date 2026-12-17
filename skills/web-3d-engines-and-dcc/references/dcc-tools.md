# Engines and DCC tools: Unity, Godot, Blender, Houdini, Unreal, TiXL, Notch

Only the Blender example (the `bpy` wheel on Python 3.13) and the Godot 3.5 port in `examples/godot3` were run
here. The Unity, Godot 4, Houdini, Unreal, TiXL and Notch notes are references only, and none of them was run in
this repo.

## Blender Python (bpy) — run here
- **Two ways to run.** (1) The Blender binary: `blender -b --factory-startup -P script.py -- --out x.png`.
  `-b` means background (no UI). Arguments are processed **in order**, so with a .blend file use
  `blender -b file.blend -o //out_ -f 1`: the output (`-o`) has to come after the file and before the frame (`-f`).
  Everything after `--` goes to the script's `sys.argv`. `--python-exit-code 1` makes a Python exception fail the process.
  (2) **`pip install bpy`**: Blender as a Python module. Each release supports exactly one Python version (5.3.x needs CPython 3.13).
  It has Linux, Windows and macOS-arm64 wheels. The wheel is about 430 MB.
- **Procedural mesh:** `mesh.from_pydata(verts, edges, faces)`, then `mesh.update()`,
  `obj = bpy.data.objects.new(name, mesh)` and `scene.collection.objects.link(obj)`. Use `bmesh` for topology edits.
- **Geometry Nodes from Python:**
  ```python
  ng = bpy.data.node_groups.new('GN', 'GeometryNodeTree')
  ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
  ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
  n = ng.nodes.new('GeometryNodeInstanceOnPoints'); ng.links.new(a.outputs['Points'], n.inputs['Points'])
  obj.modifiers.new('GN', 'NODES').node_group = ng
  ```
  Node type ids are the class names, such as `GeometryNodeMeshToCurve`, `GeometryNodeCurveToMesh`,
  `GeometryNodeRealizeInstances`, `FunctionNodeRandomValue` and `ShaderNodeMath`. Look up sockets **by name**.
  Since 4.x, sockets change with `data_type` (a Compare node set to INT exposes only `A` and `B`), so an index such as `inputs[2]` breaks.
- **Read the result** before rendering:
  `ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()`, then `len(ev.vertices)`, then `to_mesh_clear()`.
  The example checks 240 tube rings × 12 + 60 beads × 162 = **12600 verts**.
  Note the off-by-one: an Ico Sphere with `Subdivisions` 1 has 12 verts, 2 has 42 and 3 has 162.
- **Render:** `scene.render.engine = 'CYCLES'`, `scene.cycles.device = 'CPU'`, a small `samples`, and a fixed
  `cycles.seed`. Set `use_denoising = False` for reproducible output. `view_settings.view_transform = 'Standard'` gives
  predictable contrast (the default AgX lifts the blacks). Then `scene.render.filepath = path` and `bpy.ops.render.render(write_still=True)`.
- **5.x changes seen here:** materials and worlds come with a node tree, and `Material.use_nodes` is deprecated (it warns and will be removed in 6.0).
  Aim cameras and lights with `(-loc).to_track_quat('-Z', 'Y').to_euler()`.

## Unity (C#) — reference only
- **GPU instancing:** `Graphics.RenderMeshInstanced(in RenderParams rp, Mesh, submesh, T[] data, count, start)`.
  It draws **for this frame only**, so call it every `Update`. The material needs `enableInstancing = true`, or the call throws
  `InvalidOperationException`. The limit is 1023 instances per call, or **511 by default** (each instance also stores worldToObject)
  unless the shader has `#pragma instancing_options assumeuniformscaling`. Check `SystemInfo.supportsInstancing`. See `examples/unity/InstancedPhyllotaxis.cs`.
- **Visual Effect Graph** (package `com.unity.visualeffectgraph`, URP or HDRP) is GPU particles in a node graph. Drive it from C# through
  exposed properties: `vfx.SetFloat/SetVector3/SetTexture(prop, v)` with `static readonly ExposedProperty p = "Name"`
  (cached int id), `HasFloat`, and `SendEvent(name, attr)`, which runs on the next VFX update (after LateUpdate). `Reinit()` resets
  TotalTime. For reproducible captures, set `resetSeedOnPlay = false` and pick a `startSeed`. See `examples/unity/VfxGraphDriver.cs`.
- **Shader Graph** is node-based materials for URP/HDRP. Use a Custom Function node for HLSL snippets.
- **Keijiro Takahashi's Klak family** (packages in the "Keijiro" scoped registry or OpenUPM):
  - `jp.keijiro.klak.motion`: procedural motion
  - KlakSpout (`jp.keijiro.klak.spout`): Spout video sharing, Windows D3D11/12, Unity 2022.3+
  - KlakNDI and KlakHap
  - OscKlak: OSC input on UDP port 9000
- **Batch mode:** `Unity -batchmode -quit -projectPath P -executeMethod Class.Method` (not run here).
- **Engine rules a port must respect** (manual and scripting reference, modelled in `examples/unity_style/unitymodel.py`):
  Euler rotations apply Z, then X, then Y; `Time.deltaTime` is capped by `Time.maximumDeltaTime` (default 0.3333333)
  and Time.time never catches up after a hitch; fixed updates run while Time.time is a whole fixed step ahead of the
  fixed clock, so 0..N per frame; Awake order across objects is not deterministic; Start runs before an object's
  first Update; `yield return null` resumes after all Updates; LateUpdate runs after Update. `Mathf.SmoothDamp` is
  the Game Programming Gems 4 ch. 1.10 spring-damper with smoothTime clamped to 0.0001 and maxSpeed default infinity.

## Godot 4 — reference only
- **Instancing:** `MultiMesh`. Set `transform_format` (and `use_colors`/`use_custom_data`) **before**
  `instance_count`, because the format can't change after resizing. Then call `set_instance_transform(i, Transform3D)` and
  `set_instance_color`. To show fewer instances, lower `visible_instance_count` instead of reallocating. See `examples/godot/knot_multimesh.gd`.
- **Shaders** (`.gdshader`, `shader_type spatial;`) have a `vertex()` stage (`VERTEX`, `NORMAL`, `COLOR`,
  `INSTANCE_ID`, `INSTANCE_CUSTOM`, `MODEL_MATRIX`, `TIME`) and a `fragment()` stage (`ALBEDO`, `EMISSION`,
  `METALLIC`, `ROUGHNESS`, `RIM`). Uniforms use hints such as `: source_color` and `: hint_range(a, b)`. `TIME` wraps every 3600 s.
  See `examples/godot/bead.gdshader`. The per-instance colour in `COLOR` is our assumption, so check it on your Godot version.
- **Headless:** `godot --headless` equals `--display-driver headless --audio-driver Dummy`.
  - Run a script: `godot --headless -s res://tool.gd`. The script `extends SceneTree` or `MainLoop`.
  - Export: `godot --headless --export-release "<preset>" path/out.x86_64`. The preset must exist in `export_presets.cfg` and the target folder must exist. This also implies `--import`.
  - Offline video: `--write-movie out.png --fixed-fps 60 --quit-after N` writes a deterministic frame sequence. It probably needs a real rendering driver rather than `--headless` (untested).

## Godot 3.5 — run here (Ubuntu godot3 3.5.2, GLES3 on llvmpipe under xvfb)
- **Run a script with no scene:** `xvfb-run -a godot3 --path DIR --video-driver GLES3 --audio-driver Dummy
  --resolution 640x480 -s tool.gd -- args`. The script `extends SceneTree`, builds nodes in `_init()` and adds them
  to `root`; `_idle(delta)` runs once a frame, so grab the frame after a few frames, then `quit()`. Arguments after
  `--` come back in `OS.get_cmdline_args()`. A bare `project.godot` (`config_version=4`) gives `res://`.
- **Saving a frame:** `root.get_texture().get_data()` returns the image upside down; `flip_y()` then `save_png()`.
- **Instancing:** same rules as Godot 4 under Godot 3 names: `MultiMeshInstance`, `transform_format`,
  `color_format = MultiMesh.COLOR_FLOAT` (Godot 4: `use_colors`), both before `instance_count`; `Transform` not
  `Transform3D`.
- **Shaders:** `.shader` files (Godot 4: `.gdshader`), `hint_color` (Godot 4: `source_color`),
  `set_shader_param` (Godot 4: `set_shader_parameter`). `INSTANCE_ID` works in `vertex()` on GLES3. The instance
  colour is in `COLOR` in `vertex()` as a linear value, and the 3D frame is sRGB-encoded on output: our check
  measured sRGB(colour) within 1.1/255 and colour as written off by 73/255. With `color_format` NONE, `COLOR` is 1.
- See `examples/godot3/knot_beads.gd` and `check_godot.py`. GLES2 was not tried.

## Houdini — reference only
- `hython` is Houdini's Python, with `hou` already imported. For plain Python, add `$HFS/houdini/pythonX.Ylibs` to `sys.path`
  (or source `houdini_setup`), then `import hou`. That checks out a licence (Batch first, then FX), and `hou.releaseLicense()` frees it early.
- Typical uses: `hou.hipFile.load`, `hou.node('/obj/geo1').parm('...').set(...)`, then cooking or rendering ROPs from a script.

## Unreal Engine — reference only
- Python works **in the editor only**, not in PIE or packaged games, so it suits asset and pipeline automation. Enable the
  "Python Editor Script Plugin" (and "Editor Scripting Utilities").
- Headless: `UnrealEditor-Cmd <proj>.uproject -run=pythonscript -script="file.py"`. This is faster and loads no level.
  `-ExecutePythonScript=` opens the full editor instead. A `Content/Python/init_unreal.py` file runs at startup.
- Creative visuals: Niagara (GPU particles, node-based) and the Material Editor (with custom HLSL nodes).

## TiXL (formerly Tooll3) and Notch — reference only
- **TiXL**: open source (MIT) real-time motion graphics with a node graph, keyframes, fragment and compute shaders, and audio-reactive
  VJ use. Inputs: MIDI, OSC and Spout. It can export standalone executables. The download is a Windows `.exe`.
- **Notch**: commercial, Windows-only, GPU node-based real-time motion graphics for live events and broadcast. "Notch Blocks"
  play back inside media servers. It has a free trial and paid playback licences.
- Neither has a headless or scripting path that could be tested here. Prototype the look as a shader in the `glsl-shaders`
  or `webgpu-wgsl` skill, then rebuild it in the tool's node graph.
