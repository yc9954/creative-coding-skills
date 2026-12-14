# Vertex shader art (vertexshaderart.com style)

The idea: draw with **no geometry**. The host gives the vertex shader only an index per vertex
(`vertexId`, 0..count-1) plus a few uniforms, and the shader decides where every vertex goes, how big a
point is and what colour it has. A fixed fragment shader just writes the colour. Thousands of vertices
then make dot clouds, line webs or triangle meshes from one formula.

## Contract used by `scripts/vsa-render.mjs`
Names follow the vertexshaderart convention as documented by ossia score's Vertex Shader Art process.

| Name | Kind | Meaning |
| --- | --- | --- |
| `vertexId` | `attribute float` | index of this vertex, 0..vertexCount-1 (a float, not `gl_VertexID`) |
| `vertexCount` | `uniform float` | number of vertices drawn (`--count`) |
| `time` | `uniform float` | seconds (`--time`, advanced by `--frames`/`--fps`) |
| `resolution` | `uniform vec2` | canvas size in pixels |
| `mouse` | `uniform vec2` | clip space -1..1 (`--mouse x,y`, default 0,0) |
| `background` | `uniform vec4` | clear colour (`--bg r,g,b,a`) |
| `v_color` | `varying vec4` | output colour; alpha blends over the background |

You write `void main()` setting `gl_Position`, `v_color`, and `gl_PointSize` for POINTS. The renderer
declares any of the names above that the file does not declare itself, so a file can also carry its own
declarations. An optional first-line comment `// MODE: POINTS COUNT: 24000` sets the defaults.

Primitive modes: POINTS, LINES, LINE_STRIP, LINE_LOOP, TRIANGLES, TRI_STRIP, TRI_FAN.

## Why a float attribute
WebGL1 / GLSL ES 1.00 has no `gl_VertexID`, so the host uploads a buffer of 0,1,2,...,n-1 floats and
binds it as `vertexId` (webglfundamentals, "Drawing without data"). Floats are exact up to 2^24, which
`vsa-render.mjs` respects by capping `--count` at 2,000,000. In WebGL2 you could use `gl_VertexID` instead.

## Patterns
- **Grid of points**: `float across = floor(sqrt(vertexCount)); vec2 cell = vec2(mod(vertexId, across), floor(vertexId / across)) / (across - 1.0);` then map to -1..1.
- **Circle / spiral**: `float u = vertexId / vertexCount; float a = u * 2.0*PI*turns;` For even density use
  the golden-angle (Vogel) spiral: `a = vertexId * 2.39996; r = sqrt(u);` (`examples/vertexshaderart/phyllotaxis-bloom.vert`).
- **Curves**: LINE_STRIP with `vertexId` as the parameter of a curve (Lissajous, harmonograph,
  rose) gives one continuous line (`examples/vertexshaderart/harmonograph-strip.vert`).
- **Triangles from ids**: `float tri = floor(vertexId / 3.0); float corner = mod(vertexId, 3.0);` pick a
  corner offset per `corner`, place the triangle by `tri`. `step(corner, 1.5)`-style tricks avoid branches.
- **Many shapes**: split the id into shape index and point-in-shape, e.g. 20 circles of 24 points:
  `float circle = floor(vertexId / 24.0); float pt = mod(vertexId, 24.0);`.
- **Aspect**: multiply x by `resolution.y / resolution.x` so circles stay round.
- **Hiding vertices**: put a vertex outside clip space (e.g. `gl_Position = vec4(0, 0, 2, 1)`) or give it
  zero alpha to drop it.

## Gotchas
- `gl_PointSize` has a hardware maximum (`gl.ALIASED_POINT_SIZE_RANGE`); sizes above it are clamped and
  points are always screen-aligned squares. Scale it with `resolution` so output looks the same at any size.
- Points and lines are 1 pixel wide in most WebGL implementations; `lineWidth` > 1 is usually ignored, so
  thickness comes from more lines or from triangles.
- With alpha blending, draw order is vertex order: later ids paint over earlier ones.
- The site's extra inputs (`sound`, `floatSound`, `touch` textures, `soundRes`) are not provided by
  `vsa-render.mjs`; shaders that sample them are untested here.

## Other hosts
- ossia score has a Vertex Shader Art process with an ISF-like JSON header
  (`"MODE": "VERTEX_SHADER_ART"`, `POINT_COUNT`, `PRIMITIVE_MODE`, `LINE_SIZE`, `BACKGROUND_COLOR`, `INPUTS`).
  Not run here.
- In three.js, a `THREE.Points` / `LineSegments` with a `BufferGeometry` that has only a float `vertexId`
  attribute and a `ShaderMaterial` follows the same pattern (see the threejs skill).
