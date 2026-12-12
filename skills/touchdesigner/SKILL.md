---
name: touchdesigner
description: Builds and edits TouchDesigner (TD, 터치디자이너) networks for real-time visuals, interactive installations and projection mapping. Covers TOP/CHOP/SOP/POP/DAT/MAT/COMP operator choice, TD Python (op(), parent(), .par, expressions/exports/binds, Execute and CHOP Execute DATs, Script TOP/CHOP, creating and wiring operators from code), GLSL TOP/GLSL MAT conventions, feedback loops, Geometry COMP instancing, audio-reactive visuals, Kinect/Azure Kinect/OAK/MediaPipe/webcam/OSC/TouchOSC input, projection mapping in TouchDesigner (Kantan Mapper, Stoner, camSchnappr, projectorBlend, Window COMP, multi-projector, edge blending, table projection like Le Petit Chef), performance (cook time, Perform CHOP, GPU memory) and git-friendly project structure. Also explains how an AI agent drives TD through MCP servers (Derivative TDMCP, touchdesigner-mcp). Use whenever the user mentions TouchDesigner, TD, .toe/.tox, TOPs/CHOPs, real-time visuals for an installation, or projection mapping in TouchDesigner.
---

# TouchDesigner

TouchDesigner is a node-based real-time environment (Windows/macOS). You cannot run it in a
Linux container: write Python that the user (or an MCP server) runs **inside** TD, and
verify there. Everything here was checked against docs.derivative.ca; anything not verified
is marked as such.

## When to use
- The user names TouchDesigner/TD/터치디자이너, `.toe`/`.tox`, TOPs/CHOPs/POPs, or wants a
  live visual system for an installation, stage, club, or projection-mapped object/table.
- For a browser sketch use the p5js skill; for pure shader technique use glsl-shaders; for
  Processing/openFrameworks/nannou use native-frameworks.

## Quick start (agent workflow)
1. **Find out how you can act**: MCP server connected (TDMCP `execute_code`, or
   touchdesigner-mcp `execute_python_script`)? If not, hand the user a script to paste into a
   Text DAT and *Run Script*. See `references/agent-control-mcp.md`.
2. **Inspect first**: list operators under the target COMP, read errors. Do not assume
   `/project1` exists; ask or check.
3. **Build in a fresh Base COMP, idempotently** — destroy and recreate it each run — using
   the pattern in `examples/build_*.py` (helpers `make()` and `wire()`).
4. **Use verified parameter names** (tables in references, or `get_help` /
   `get_td_node_parameters` / `op(x).pars()` live). Menu parameters take menu *names*.
5. **Verify in TD**: `op(x).errors(recurse=True)`, sample values, look at the output image
   (MCP `view_operator` / `get_top_image`), check fps with a Perform CHOP.
6. End every chain in a **Null** and tell the user which path to reference.

## Core Python (verified)
```python
base = op('/project1').create(baseCOMP, 'fx')      # create() is a COMP method
n = base.create(noiseTOP, 'noise1')
lv = base.create(levelTOP, 'level1')
n.nodeX, n.nodeY = 0, 0; lv.nodeX, lv.nodeY = 150, 0
lv.inputConnectors[0].connect(n)                   # or n.outputConnectors[0].connect(lv)
comp.setInputs([a, b])                             # multi-input OPs
n.par.type = 'simplex3d'                           # constant (menu NAME)
n.par.tz.expr = 'absTime.seconds * 0.2'            # expression
lv.par.opacity.bindExpr = "op('ui').par.Fade"      # bind (two-way)
op('feedback1').par.top = op('null_fb').path       # OP references as paths
op('moviein1').par.reload.pulse()
debug(lv.errors(), lv.cpuCookTime, lv.gpuCookTime)
```
Type tokens = lowercase name + family: `noiseTOP`, `glslTOP`, `audiospectrumCHOP`,
`geometryCOMP`, `windowCOMP`, `cornerpinTOP`, `textDAT`, `boxSOP`, `phongMAT`.
Callbacks: Execute DAT `onFrameStart(frame)`; CHOP Execute
`onValueChange(channel, sampleIndex, val, prev)`; Parameter Execute `onValueChange(par, prev)`;
Script CHOP/TOP `onCook(scriptOp)`. Details: `references/python-api.md`.

## Picking operators
TOP = GPU images (everything that ends on a screen). CHOP = numbers over time (audio,
sensors, control). POP = GPU points/particles (2025 Official+; preferred over SOPs for big
geometry). SOP = CPU geometry. DAT = text/tables/Python/networking. MAT = materials.
COMP = containers, 3D objects, windows, reusable `.tox`. See
`references/operator-families.md`.

## Core patterns
- **Feedback**: `source -> Feedback TOP -> Transform -> Level(opacity<1) -> Composite -> Null`,
  Feedback `top` = that Null. Float pixel format for slow decays.
  `examples/build_feedback_network.py`.
- **Audio reactive**: Audio Device In -> Math (`chanop='avg'`) -> Analyze (`rmspower`) -> Lag
  for loudness; Audio Spectrum (`outputmenu='setmanually'`, `outlength=32`) for bands.
  Reference Nulls in expressions: `op('null_level')[0]`.
- **Instancing**: Geometry COMP `instancing=True`, `instanceop`=CHOP/DAT/TOP/POP,
  `instancetx/ty/tz`, `instancesy`, `instancecolorop` + `instancer/g/b`.
  `examples/build_audio_instancing.py` (Script CHOP turns a spectrum into tx ty tz sy r g b).
- **GLSL TOP**: no `#version`; `layout(location = 0) out vec4 fragColor;`;
  `texture(sTD2DInputs[0], vUV.st)`; `uTDOutputInfo.res.zw` = output size; write
  `TDOutputSwizzle(color)`; uniforms via Vectors page (`vec0name`, `vec0valuex..w`) —
  there is no automatic time uniform. Keep shaders in files (Text DAT `file` + `syncfile`).
  `examples/build_glsl_top.py`, `references/glsl.md`.
- **GLSL MAT**: `gl_Position = TDWorldToProj(TDDeform(...))`, `TDInstanceID()`,
  `TDInstanceColor(TDPointColor())`. `examples/shaders/instance_color.vert/.frag`.
- **Projection output**: content (in table/object space) -> mask -> warp (Corner Pin /
  Stoner / camSchnappr) -> Null -> **one** Window COMP (borders off, native res, projector
  display, Perform mode). `examples/build_projection_output.py`,
  `references/projection-mapping.md` (table-show workflow, throw-ratio math, multi-projector).
- **Sensors**: Kinect Azure TOP (Windows), Kinect TOP (v1/v2, Windows), OAK Device CHOP
  (TDOAK), Video Device In TOP, MediaPipe plugin (webcam pose/hands/face), OSC In CHOP/DAT
  for TouchOSC/phones. Smooth with Lag, end in a Null. `references/sensors-io.md`.

## Gotchas
- `create()`, `copy()`, `loadTox()` are called on the **parent COMP**, not on `op`.
- Input connectors *replace*, output connectors *append*.
- Unwatched OPs don't cook; time-dependent OPs recook their whole downstream chain.
- Menu values are names (`'custom'`, `'maximum'`), not labels.
- Audio Device In channel names vary by driver — don't hard-code `chan1`.
- `TDDeform(vec3)` return type is documented inconsistently; pass a vec4.
- TD ships Python 3.11 (2025 Official): no 3.12+ syntax.
- Projector keystone off; fix geometry physically, then Corner Pin/Stoner.
- MCP servers execute arbitrary Python in the user's TD: stay on localhost, confirm before
  destructive actions (deleting OPs, saving over the .toe).

## Where to look next
- `references/operator-families.md` — families, POP status, cooking model, converters.
- `references/python-api.md` — OP/COMP/Par/Connector API, callbacks, Script ops, extensions.
- `references/glsl.md` — GLSL TOP/MAT conventions, uniforms, porting ShaderToy.
- `references/realtime-patterns.md` — feedback, instancing, audio analysis, POP particles.
- `references/sensors-io.md` — cameras, depth sensors, MediaPipe, OSC/TouchOSC.
- `references/projection-mapping.md` — Kantan, Stoner, camSchnappr, projectorBlend, table show.
- `references/performance-and-organisation.md` — profiling, cheap wins, .tox/git layout.
- `references/agent-control-mcp.md` — TDMCP, touchdesigner-mcp, tdmcp: install + tools.
- `references/sources.md` — every URL used.
- `examples/` — four network builders + five shaders; `scripts/check_examples.sh`.

## Verification status
Checked here (Linux, no TouchDesigner): `scripts/check_examples.sh` passes:
1. `python3 -m py_compile` on all example and helper Python (syntax only; Python 3.13 here,
   TD uses 3.11 — no 3.12+ syntax is used).
2. `scripts/mock_td.py` runs each `examples/build_*.py` against a strict mock whose
   parameter names and menu values were copied from the docs.derivative.ca pages listed in
   `references/sources.md`; it rejects unknown parameters/menu values, wrong-family wiring and
   expressions that are not valid Python, and executes the generated Script CHOP `onCook`
   with a fake spectrum (numpy). This checks names and script logic, not TD behaviour.
3. `glslangValidator` (GLSL 4.60) on all shaders after prepending stub declarations of the TD
   built-ins with their documented signatures.
**Not tested**: nothing has run inside TouchDesigner. Runtime behaviour, visual results,
default contents of newly created COMPs, Script CHOP/Audio Spectrum interplay, palette file
locations under `app.paletteFolder`, and the MCP install steps (copied from the READMEs as of
2026-12-12) are untested.
