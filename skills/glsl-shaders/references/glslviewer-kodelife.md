# glslViewer and KodeLife: desktop shader live coding

Both run a fragment shader in a window and reload it on save. The effect code can stay a `mainImage`
function in this skill's portable subset; only a thin wrapper differs (`scripts/port-host.mjs`).

## glslViewer (terminal, by Patricio Gonzalez Vivo)
Run `glslViewer shader.frag` (add `image.png` arguments for textures). It watches the file and recompiles.

Uniforms it feeds when you declare them (wiki "GlslViewer UNIFORMS"):

| uniform | type | meaning |
|---|---|---|
| `u_time` | float | seconds since start |
| `u_delta` | float | seconds since the previous frame |
| `u_frame` | int | frame number |
| `u_date` | vec4 | year, month, day, seconds |
| `u_resolution` | vec2 | viewport in pixels |
| `u_mouse` | vec2 | mouse in pixels (ShaderToy's `iMouse` is vec4) |
| `u_tex0`, `u_tex1`, ... | sampler2D | textures in command-line order; `u_tex0Resolution` vec2 each |
| `u_bufferN` | sampler2D | output of the `BUFFER_N` pass |
| `u_doubleBufferN` | sampler2D | ping-pong output of the `DOUBLE_BUFFER_N` pass (its own last frame) |
| `u_scene`, `u_sceneDepth` | sampler2D | 3D scene colour and depth in the `POSTPROCESSING` pass |

Named textures: `glslViewer shader.frag -imageExample image.png` pairs with `uniform sampler2D imageExample;`
and `uniform vec2 imageExampleResolution;`.

### One file, several passes (wiki "GlslViewer DEFINES" and "Multiple render passes and Buffers")
Declaring `uniform sampler2D u_buffer0;` makes glslViewer compile the same source again with
`#define BUFFER_0` on top and render it to `u_buffer0`; `u_doubleBuffer0` adds a ping-pong pass under
`#define DOUBLE_BUFFER_0`. Branch with the preprocessor:
```glsl
uniform sampler2D u_buffer0;
uniform sampler2D u_doubleBuffer0;
void main() {
#if defined(BUFFER_0)
  // draw sources
#elif defined(DOUBLE_BUFFER_0)
  // read u_doubleBuffer0 (last frame) and u_buffer0, write the new state
#else
  // show the result
#endif
}
```
Other defines: `GLSLVIEWER` (version number without dots), `PLATFORM_OSX`, `PLATFORM_LINUX`,
`PLATFORM_RPI`, `PLATFORM_WEBGL`; with 3D models `BACKGROUND`, `FLOOR`, `POSTPROCESSING` and
`MODEL_VERTEX_*` / `MATERIAL_*` flags. `-D<KEYWORD>` adds your own define, `-I<folder>` an include path.
The wiki doesn't state the pass order or the buffer pixel format.

### Export without a window (wiki "Using GlslViewer" and "Interacting with GlslViewer")
- `--headless` renders without a window; `-w`/`-h` set the size; `--fps` fixes the frame rate.
- `-e <command>` queues console commands, `-E <command>` runs one and exits:
  `glslViewer shader.frag -e wait,6 -e screenshot,image.png` (wait 6 s, then save).
- Commands: `screenshot[,file]`, `secs,A,B[,fps]` and `frames,A,B[,fps]` (image sequences),
  `record,file.mp4|gif,A,B[,fps]`, `define,KEY[,VALUE]`, `undefine,KEY`, `defines`, `uniforms[,all|active]`,
  `buffers[,on|off]`, `wait,seconds`, `quit`.
- `-p <port>` listens for OSC; `-l` is live-coding mode.

### Checked here without glslViewer
glslViewer is not in this machine's apt or PyPI (it builds from source), so
`scripts/glslviewer-render.mjs` re-implements the parts above on headless-gl: declared-sampler detection,
`BUFFER_N` / `DOUBLE_BUFFER_N` recompiles, the `u_*` uniforms, `-D` defines. It is a stand-in, so differences
from the app are possible in: pass order (it runs buffers, then double buffers, then main), 8-bit buffers
(the app may use float targets), the fixed `u_date`, GLSL ES 1.00 instead of desktop GLSL, and no
textures, `#include`, models or `POSTPROCESSING`. Example: `examples/glslviewer/ink-swirl.frag`.

## KodeLife (hexler, desktop app)
- Projects (`.klproj`) hold one or more render passes; each pass has shader stages and a parameter
  panel. Built-in parameters (manual, "Parameters / Built-In"): Clock, Date, Time, Frame Number,
  Frame Delta (ms), Frame Resolution, Frame Previous Frame (sampler of the last output frame),
  Frame Previous Render Pass, Frame Editor (the editor text as a texture), Transform matrices,
  Audio Spectrum Split (vec3 of three bands), Audio Spectrum Full (texture), Input Mouse Simple,
  Input MIDI Channel (texture), Input Gamepad (texture).
- The GLSL name of each is the parameter's name in the panel. Published KodeLife sketches use
  `#version 150` with `uniform float time;`, `uniform vec2 resolution;`, `uniform vec3 spectrum;`,
  `uniform sampler2D prevFrame;` and `out vec4 fragColor;` (some also read an `in VertexData { ... } inData;`
  block from the default vertex stage). Match the names to your project; `port-host.mjs --to kodelife`
  emits these.
- Feedback without extra passes: sample `prevFrame` (Frame Previous Frame). For a separate buffer, add a
  render pass and read it with Frame Previous Render Pass.
- Not run here (desktop app, no headless mode found in the pages read). The wrapper is only
  compile-checked as GLSL 150 with glslangValidator.

## Mapping from ShaderToy names
| ShaderToy | glslViewer | KodeLife (port-host.mjs) |
|---|---|---|
| `iTime` | `u_time` | `time` |
| `iTimeDelta` | `u_delta` | `1.0/60.0` (or a Frame Delta parameter, in ms) |
| `iFrame` | `u_frame` | `int(time*60.0)` approximation |
| `iResolution` | `vec3(u_resolution, 1.0)` | `vec3(resolution, 1.0)` |
| `iMouse` | `vec4(u_mouse, 0.0, 0.0)` | `vec4(0.0)` (add an Input Mouse parameter by hand) |
| `iChannel0` as self-feedback | `u_doubleBuffer0` in a `DOUBLE_BUFFER_0` pass | `prevFrame` |
| `fragColor` | `gl_FragColor` | `out vec4 fragColor` |
