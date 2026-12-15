# Coverage map

Which skill covers each category of creative coding, and how far it is checked.
Sources mapped: [terkelg/awesome-creative-coding](https://github.com/terkelg/awesome-creative-coding)
(readme.md, read 2026-12-12) and [DavidHDev/react-bits](https://github.com/DavidHDev/react-bits)
(source tree, read 2026-12-12), plus the categories added from general practice (data art,
physics, creative ML, XR, physical computing, fabrication).

Status words used below:

- **verified**: a runnable example in the repo is executed by the skill's `scripts/verify.sh`
  and its output is checked (image stats, numeric tolerances, round trips, compilers).
- **partial**: some examples are verified, others are syntax-checked only or need a browser /
  device / app that the headless checker does not have.
- **reference**: the skill explains how to work with it (API, workflow, gotchas) but the repo has
  no executed example. Usually a GUI app, hardware, or a paid tool.
- **gap**: not covered yet. The daily knowledge routine picks from `## Gap queue` first.

`scripts/verify-all.sh` runs every skill's checker; its last full result is in the README.

## awesome-creative-coding: Tools

### Frameworks, Libraries, Ecosystems

| Entry | Skill | Status |
|---|---|---|
| Processing | native-frameworks | reference (needs Java/Processing 4) |
| py5 | native-frameworks | verified (flow-field sketch rendered under xvfb, same seed gives identical pixels) |
| Cinder | native-frameworks | reference |
| openFrameworks | native-frameworks | partial (example source, not built headless) |
| NAP | native-frameworks | reference |
| C4 | native-frameworks | reference |
| Unity | web-3d-engines-and-dcc | reference (C# source, not compiled) |
| Godot | web-3d-engines-and-dcc | reference |
| PlayCanvas | web-3d-engines-and-dcc | partial |
| hg_sdf | glsl-shaders | partial (same SDF operators written from scratch, hg_sdf itself not vendored) |
| nannou | native-frameworks | reference (Rust source, not built) |
| thi.ng | web-2d-and-cad | partial (@thi.ng/geom + @thi.ng/random poster run in Node, areas checked against closed forms; other umbrella packages notes only) |
| PixelKit | native-frameworks | partial (archived Swift library; its PIX chain model, operators and y-up coordinates run in our NumPy engine, PixelKit itself untested) |
| OPENRNDR | native-frameworks | verified (Kotlin/Gradle project built, rendered under xvfb, same seed gives identical pixels) |
| Phaser | physics-simulation | partial |
| canvas-sketch | web-2d-and-cad | verified (shim run in Node) |
| AsyncGraphics | native-frameworks | partial (Swift/Metal, not run here; same Graphic chain model runs in our NumPy engine with a 26-check self-test) |
| Lygia | glsl-shaders, webgpu-wgsl | partial (conventions applied to our own #include module library, resolved and compile/render-checked; Lygia itself not vendored for licence reasons) |
| Fragment.tools | web-2d-and-cad | partial (2d sketch format run through a lifecycle shim and checked; the Fragment CLI/GUI and its shader renderer not run) |

### Visual programming languages

| Entry | Skill | Status |
|---|---|---|
| vvvv | visual-programming-and-av-tools | reference |
| NodeBox | visual-programming-and-av-tools | reference |
| TouchDesigner | touchdesigner | partial (Python/GLSL checked, .toe needs the app) |
| Quartz Composer | visual-programming-and-av-tools | reference (deprecated by Apple) |
| Vuo | visual-programming-and-av-tools | reference |
| Max | visual-programming-and-av-tools | reference |
| Pure Data | visual-programming-and-av-tools | verified (patch generated and checked by `pdpatch.py`; not opened in Pd) |
| ossia score | visual-programming-and-av-tools | reference |
| TiXL | visual-programming-and-av-tools | reference |
| XOD | physical-computing | reference |
| Isadora | visual-programming-and-av-tools | reference |
| cables | visual-programming-and-av-tools | reference |
| eternal | visual-programming-and-av-tools | partial (own eternal-style dataflow engine and JSON patch verified; the eternal web app not run) |
| Notch Builder | visual-programming-and-av-tools | reference |
| JOY.JS | web-2d-and-cad | partial (own JOY.JS-style action-list engine with URL saving verified; the JOY.JS browser library not run) |
| TIC-80 | typography-and-textmode | verified (palette + 240x136 constraint emulated in Python) |

### Sound programming languages

| Entry | Skill | Status |
|---|---|---|
| SuperCollider | sound-and-livecoding | verified for non-realtime rendering (sclang + scsynth 3.13 from apt: a Pbind turned into a Score and rendered with `scsynth -N`; note times, sustains, pitches, sample-exact OffsetOut onsets and seeded determinism measured in the audio; realtime server, scide and the live OSC sketch untested) |
| ChucK | visual-programming-and-av-tools | verified (chuck 1.5.2.1 from apt runs with --silent and records with WvOut; sample-exact clicks from two shreds, per-voice onsets of a 3-against-4 polyrhythm, pitch and seeded determinism measured in the audio; sound card, miniAudicle, chugins untested) |
| TidalCycles / Strudel | sound-and-livecoding, visual-programming-and-av-tools | partial (Strudel mini-notation examples; Tidal snippet only) |
| Sonic Pi | visual-programming-and-av-tools | reference (snippet) |
| Csound | visual-programming-and-av-tools | verified (csound 6.18 from apt renders offline; pitch, FM sidebands vs Bessel, Euclidean onsets and seeded determinism measured in the audio; realtime I/O and front ends untested) |
| Orca | visual-programming-and-av-tools | partial: own headless interpreter for most operators, patch notes checked, MIDI/WAV out; the app untested |
| handel | sound-and-livecoding | verified (example run through handel-pl in Node to .mid, notes checked; browser playback untested) |
| Overtone | visual-programming-and-av-tools | reference (snippet) |
| Melrose | sound-and-livecoding | verified (example exported headlessly to .mid with melrose as a Go library, 21 notes checked) |
| Glicol | visual-programming-and-av-tools | reference (snippet) |
| Tone.js / Web Audio | sound-and-livecoding | verified (offline render) |

### Web programming libraries

| Entry | Skill | Status |
|---|---|---|
| three.js | threejs | verified (headless WebGL render) |
| regl | web-3d-engines-and-dcc | verified |
| stack.gl | web-3d-engines-and-dcc | verified (glslify + gl-shader + gl-fbo 3-pass render on headless-gl) |
| Paper.js | web-2d-and-cad | verified (boolean areas checked) |
| Pixi.js | web-2d-and-cad | partial (browser page, syntax only) |
| p5.js | p5js | verified |
| Pts.js | web-2d-and-cad | verified |
| Fabric.js | web-2d-and-cad | verified (Fabric 7 via fabric/node: render, mouse-event drag, groups, JSON round trip, SVG export and a filter checked in Node; the browser page itself untested) |
| Maker.js | web-2d-and-cad | verified (DXF output) |
| JSCAD | web-2d-and-cad | verified (watertight STL check) |
| Sketch.js | web-2d-and-cad | reference |
| Two.js | web-2d-and-cad | verified |
| lightgl.js | web-3d-engines-and-dcc | partial (not on npm, library not run; our engine on its model, matrix stack + `gl_` built-ins + immediate mode, rendered on headless-gl with a 16-check self-test) |
| picogl.js | web-3d-engines-and-dcc | partial (shaders compiled, library run on a recording WebGL2 stub; no pixels) |
| Alfrid | web-3d-engines-and-dcc | verified (0.4.0 from npm rendered on headless-gl, WebGL1 FBO depth gotcha shown with a negative control) |
| Babylon.js | web-3d-engines-and-dcc | verified (NullEngine tests) |
| twgl.js | web-3d-engines-and-dcc | verified |
| luma.gl | web-3d-engines-and-dcc | verified (WebGPU via Dawn headless; WebGL2 adapter and browser untested) |
| css-doodle | web-motion-ui | partial (generator + @svg renders checked; page needs a browser) |
| OGL | web-3d-engines-and-dcc, web-motion-ui | verified |
| Zdog | web-2d-and-cad | verified |
| Oimo.js / Ammo.js | physics-simulation | reference (matter-js and own solvers verified instead) |
| Theatre.js | web-motion-ui | partial: @theatre/core keyframes from a hand-written saved state, checked headless; studio untested |
| textmode.js | typography-and-textmode | partial (same effects in Python, library not run) |
| WebGPU / WGSL (not in the list) | webgpu-wgsl | verified (Dawn on llvmpipe) |

### Projection mapping, VJing

| Entry | Skill | Status |
|---|---|---|
| MadMapper, Millumin, Resolume, VDMX, Modul8, Smode, Veejay, VirtualMapper | projection-mapping, visual-programming-and-av-tools, export-and-delivery | reference for the apps; homography, edge blend, Gray-code calibration, ISF and delivery codecs are verified |
| ISF shaders for these apps | visual-programming-and-av-tools | verified (converted to GLSL and rendered) |

### Online editors and playgrounds

Shadertoy, Shader Park, GLSL Sandbox, Shdr, CodePen, Shadershop, Vertexshaderart, Cyos, GlslEditor,
OpenProcessing, p5.js Editor, LiveCodeLab, Turtletoy, ShaderGif, P5LIVE, NEORT, Shelly, tixy.land,
BBC Micro bot, Hydra, editor.textmode.art, synth.textmode.art.

These are places to run code, not techniques. Shadertoy-style `mainImage` (glsl-shaders, verified),
Turtletoy-style turtle and tixy.land formulas (web-2d-and-cad, verified), Hydra (sound-and-livecoding,
reference), OpenProcessing / p5 editor sketches (p5js, verified) and Shader Park sculptures (glsl-shaders,
verified: compiled with shader-park-core, ported to ES 1.00 and rendered) and Vertexshaderart-style
vertexId-only shaders (glsl-shaders, verified: `vsa-render.mjs`, two examples rendered) are covered.
LiveCodeLab-style programs (tab blocks, `>>` inlinable chains, beat-driven defaults, doOnce) and Shelly-style
turtle programs (trampolined runner, run as you type) are covered by our own runnable languages
(sound-and-livecoding, partial: the real LiveCodeLab and Shelly are untested). LiveCodeLab's `play`/`bpm`
sound path (16th-note patterns on a quarter-beat clock, queue rebuilt every frame) renders offline to audio
with onsets checked against the schedule (`lcl-sound.mjs`; its own samples and browser timing untested).

### Hardware

| Entry | Skill | Status |
|---|---|---|
| Arduino | physical-computing | partial (framing code compiled and tested on host with g++; board compile untested) |
| Raspberry Pi | physical-computing | partial (systemd unit, serial reader self-test) |
| Teensy | physical-computing | reference |
| Puck.js, BeagleBoard, Phidgets | physical-computing | partial (Puck.js beacon run against an Espruino stand-in and decoded; Phidgets and libgpiod examples self-tested without hardware) |
| Makey Makey, Leap Motion | physical-computing, computer-vision-input | reference |
| AxiDraw | plotter-svg | verified (plot-ready SVG checks) |
| Lightform | projection-mapping | partial (own scan -> projector image -> magic wand -> Canny edge pipeline verified on a simulated rig; Lightform hardware and Creator untested, company closed 2022) |
| OSC, MIDI files, Art-Net, sACN, COBS, SLIP | physical-computing | verified (loopback and cross-checks) |

### Other tools

| Entry | Skill | Status |
|---|---|---|
| Structure Synth | generative-algorithms | verified (own EisenScript-subset interpreter, not the app) |
| F3 (Form From Function, Reza Ali) | web-2d-and-cad | partial (own F3-style SDF modeller: live-coded scene file, blends, morphs, materials, sphere-traced preview, watertight STL/OBJ export verified; F3 itself untested, off sale since 2020) |
| ShaderTool, KodeLife, glslViewer | glsl-shaders | partial (glslViewer and KodeLife wrappers compile; glslViewer one-file multipass checked with a headless stand-in; ShaderTool's HLSL side covered by `glsl-to-hlsl.mjs`, all 10 ports pixel-identical through glslang's HLSL front end + spirv-cross; none of the three apps run) |
| Syphon / Spout / NDI | visual-programming-and-av-tools | reference |
| ISF | visual-programming-and-av-tools | verified |
| shoebot, DrawBot, basil.js | typography-and-textmode | partial (DrawBot API via drawbot-skia and shoebot rendered and verified; basil.js notes only, needs InDesign) |
| Klak | visual-programming-and-av-tools | reference |
| Konstrukt | generative-algorithms | partial (own Konstrukt-style seamless SVG pattern generator verified; Konstrukt binary not run here) |

## awesome-creative-coding: Learning sections

| Section | Where it lands | Status |
|---|---|---|
| Books, Online Books, Courses, Videos, Talks | not code; key ideas folded into the skills' references | reference |
| Articles: Shaders, OpenGL, WebGL | glsl-shaders, webgpu-wgsl, threejs | verified |
| Articles: Canvas | p5js, web-2d-and-cad | verified |
| Articles: Hardware | physical-computing | partial |
| Interactive explainers | generative-algorithms, glsl-shaders | verified (techniques reimplemented) |
| Cheat sheets | each skill's `references/` | reference |
| Math (easing, lerp, vectors, matrices, Perlin noise, image kernels, L-systems, random shepherding) | generative-algorithms, web-motion-ui (`motion-math.js`), glsl-shaders | verified |
| Machine Learning, Computer Vision, AI (ml4a, ml5.js, TensorFlow.js, Teachable Machine, Wekinator, Tesseract.js, Runway) | creative-ml, computer-vision-input | partial (CPPN, NCA, latent walks, kNN and TF.js parity verified; hosted tools reference only) |
| Inspiration, Events, Museums, Schools, Blogs, Communities, Related | not implementable | out of scope |

## React Bits

React Bits code is MIT + Commons Clause and may not be redistributed, ported or bundled.
The web-motion-ui skill therefore holds original implementations of the same effect
categories and points to React Bits' own CLI for the real components.

| React Bits category | Skill | Status |
|---|---|---|
| Text Animations (split, blur, scramble, shiny, glitch, rotating, count-up, scroll reveal ...) | web-motion-ui | verified (SSR + jsdom interaction tests) |
| Animations (cursor trails, magnet, click spark, pixel transition, fade, ...) | web-motion-ui | verified |
| Components (cards, docks, galleries, carousels, masonry, ...) | web-motion-ui | partial (rendered in jsdom, not in a browser) |
| Backgrounds (aurora, waves, particles, iridescence, ...) | web-motion-ui, glsl-shaders | verified (10 shaders rendered headless) |
| Installing the real React Bits components | web-motion-ui | reference (`npx shadcn@latest add @react-bits/<Name>-TS-TW`) |

## Categories beyond the two lists

| Category | Skill | Status |
|---|---|---|
| Generative algorithms (noise, flow fields, L-systems, DLA, RD, WFC, packing, ...) | generative-algorithms | verified |
| Plotter and laser line art | plotter-svg | verified |
| Projection mapping math | projection-mapping | verified |
| Audio-reactive visuals | audio-reactive | verified |
| Camera input and tracking | computer-vision-input | partial (MediaPipe needs a browser) |
| Export and delivery (MP4, ProRes, GIF, print) | export-and-delivery | verified |
| Data art and information design | data-art | verified |
| Typography, ASCII and pixel art | typography-and-textmode | verified |
| Physics for art and UI | physics-simulation | verified |
| 2D vector graphics and parametric CAD | web-2d-and-cad | verified |
| GPU compute | webgpu-wgsl | verified |
| Blender / DCC scripting | web-3d-engines-and-dcc | verified when a bpy venv is present |
| Creative ML | creative-ml | partial |
| XR, 360 and dome content, spatial audio | xr-and-spatial | partial (image math verified, WebXR pages syntax only) |
| Physical computing and show control | physical-computing | partial |

## Gap queue

The daily knowledge routine takes the first open item, adds a runnable example where the
environment allows it (or a sourced reference where it doesn't), updates the row above and
logs it in `docs/learning-log.md`.

When only blocked items are left, a run picks a `reference` or thin `partial` row above that can be run here.

1. Real-browser checks for the partial rows (blocked here: browser downloads are disabled in this environment; needs a checker with a browser)
