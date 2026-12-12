---
name: creative-coding
description: Start here for any creative-coding, generative art, interactive visual or motion-design request. Routes to the right medium and sibling skill (p5js, glsl-shaders, threejs, webgpu-wgsl, web-3d-engines-and-dcc, web-2d-and-cad, web-motion-ui, generative-algorithms, data-art, typography-and-textmode, physics-simulation, creative-ml, plotter-svg, projection-mapping, xr-and-spatial, touchdesigner, visual-programming-and-av-tools, native-frameworks, audio-reactive, computer-vision-input, sound-and-livecoding, physical-computing, export-and-delivery) and gives the shared workflow - concept, parameters, seed, render, look, iterate, deliver. Use for 크리에이티브 코딩, 제너러티브 아트, generative art, creative coding, interactive installation, 인터랙티브 설치, media art, 미디어 아트, visual design in code, VJ, art piece, "make something beautiful", when unsure which tool fits.
---

# Creative coding (hub)

This skill decides **what to build with** and **how to work**; the sibling skills hold the code.
Every sibling has `SKILL.md`, `references/`, runnable `examples/` and `scripts/verify.sh`.

## 1. Pick the medium
| The piece is… | Use skill | Why |
|---|---|---|
| 2D still or animation for the web, quick to share | `p5js` | Fast to write, seeded, headless renderer included |
| Per-pixel fields: noise, SDF, raymarching, feedback | `glsl-shaders` | GPU, ShaderToy-compatible, validator + renderer |
| 3D scene, particles, post-processing in a browser | `threejs` | Single HTML + importmap, headless render pinned for checks |
| An algorithm (flow field, reaction-diffusion, L-system, Voronoi, packing, DLA, WFC…) | `generative-algorithms` | Engine-agnostic numpy + JS snippets |
| Pen plotter, laser, vinyl, print line art | `plotter-svg` | Clean SVG, path ordering, pen-up savings |
| Projected onto a table, wall or object | `projection-mapping` | Corner pin, table cm space, edge blend, calibration |
| Real-time show / installation with node workflow | `touchdesigner` | Python builder scripts for TD networks |
| Native app (Processing, openFrameworks, nannou) | `native-frameworks` | When the browser is not enough |
| Reacts to music or a mic | `audio-reactive` | FFT bands, onsets, beat-synced render |
| Reacts to people via camera | `computer-vision-input` | Tracking, optical flow, homography |
| Makes sound / live coding (Tone.js, Strudel, Hydra) | `sound-and-livecoding` | Synthesis and audio-visual sync |
| Needs MP4 / GIF / ProRes / print files | `export-and-delivery` | Frames → files, loop check, print sizes |
| GPU compute (particles, simulation, compute shaders) or WebGPU | `webgpu-wgsl` | WGSL validated by Tint, compute run headless |
| 3D with OGL, regl, twgl, Babylon.js, PlayCanvas, Blender (bpy), Unity, Godot | `web-3d-engines-and-dcc` | When three.js is not the tool |
| 2D vector/canvas libraries (Paper.js, Two.js, Zdog, Rough.js, Pixi, Pts) or CAD for laser/3D print (Maker.js, JSCAD) | `web-2d-and-cad` | Booleans, DXF/STL output checked |
| Animated website UI: text effects, cursors, scroll, backgrounds, React Bits-style components | `web-motion-ui` | Original React/vanilla components, React Bits install pointers |
| Data visualisation as art (D3, Observable Plot, Vega-Lite, maps) | `data-art` | Layouts checked numerically |
| Generative typography, kinetic type, ASCII, dithering, pixel art | `typography-and-textmode` | opentype.js outlines, textmode effects |
| Physics: cloth, ropes, soft bodies, fluids, rigid bodies, springs | `physics-simulation` | Energy and constraint checks |
| Machine learning as material (CPPN, neural cellular automata, latent walks, diffusion) | `creative-ml` | Small models trained and checked locally |
| VR/AR/WebXR, 360 and dome content, spatial audio | `xr-and-spatial` | Projection maths verified |
| Sensors, Arduino/ESP32/Pi, LEDs, OSC, MIDI, DMX (Art-Net, sACN) | `physical-computing` | Protocol bytes cross-checked |
| VJ apps (ISF for Resolume/VDMX), Pure Data, Max, vvvv, live-coding languages, Syphon/Spout/NDI | `visual-programming-and-av-tools` | ISF converted and rendered, Pd patches checked |

Combine freely: e.g. a table dinner show = `threejs` or `glsl-shaders` content → `projection-mapping`
(table cm space, corner pin, blend) → `export-and-delivery` (ProRes at projector resolution), with
`audio-reactive` if it follows the soundtrack.

## 2. Workflow (same for every medium)
1. **Concept in one sentence**: subject, motion, mood, palette, constraint (e.g. "ink flow on
   cream paper, slow, two colours, loops in 8 s").
2. **Parameters**: put every tunable number in one object at the top (`P = {...}`); no magic numbers
   in the drawing code. Name them by effect (`turbulence`, not `k2`).
3. **Seed everything**: one integer seed drives all randomness and noise, readable from
   `?seed=` / CLI. Same seed → same output; save seeds of good outputs.
4. **Render headless and look**: use the skill's renderer to write a PNG (or frames), then open the
   image and judge it. Check composition (balance, focal point, margins), value contrast, colour,
   density. Render 3 to 6 seeds before judging; one good seed is luck.
5. **Iterate on one variable at a time**, keeping a short log of what changed and why.
6. **Verify**: run the skill's `scripts/verify.sh`; for shaders also the validator.
7. **Deliver** with `export-and-delivery`, and keep seed + parameters with the file.

## 3. Taste rules that hold across media
- Constrain the palette (2 to 5 colours, one accent); pick from a reference image or a known palette
  rather than random HSL. Vary value (light/dark) more than hue.
- Leave margins and negative space; a framed composition reads as intentional.
- Layer scales: one large structure, a mid-scale rhythm, fine texture/grain.
- Motion: ease everything; loops use `t = frame / N` with periodic functions (see export skill).
- Prefer one strong idea executed cleanly over many effects stacked.

## 4. Prior art for agents (see references/prior-art.md)
Anthropic's `algorithmic-art` skill (p5.js + seeded viewer), Nous Research Hermes `p5js` skill,
TouchDesigner MCP servers, ShaderToy MCP. Use them alongside this repo if installed.

## Coverage
`docs/coverage.md` maps every category in awesome-creative-coding and React Bits to a skill, with
verified / partial / reference / gap status. Check it when a request names a tool you don't see above.

## Verification status
This hub has no code of its own. Each sibling skill states what it verified; `scripts/verify-all.sh`
at the repo root runs all of them.
