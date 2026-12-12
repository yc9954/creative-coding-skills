# Porting a ShaderToy-style shader between hosts

Write effects as `void mainImage(out vec4 fragColor, in vec2 fragCoord)` using the portable
subset (SKILL.md). Then only a small host-specific wrapper changes. Uniform names below are the
ShaderToy ones (`iResolution`, `iTime`, `iTimeDelta`, `iFrame`, `iMouse`, `iChannel0..3`).

| Host | GLSL version | Output | Pixel coords | Inputs / textures | Time |
|---|---|---|---|---|---|
| ShaderToy | WebGL2 (ES 3.00) | `fragColor` param | `fragCoord` (pixels, +0.5 centres) | `iChannel0..3`, `texture()` | `iTime` |
| Plain WebGL1 | ES 1.00 (no `#version`) | `gl_FragColor` | `gl_FragCoord.xy` | `texture2D()` | your uniform |
| Plain WebGL2 | `#version 300 es` (line 1) | `out vec4 x;` | `gl_FragCoord.xy` | `texture()` | your uniform |
| three.js `ShaderMaterial` | compiled as ES 3.00 by three | `gl_FragColor` (aliased) or `out` with `glslVersion: THREE.GLSL3` | `gl_FragCoord.xy` or `vUv` | `uniforms: { name: { value } }` | your uniform |
| three.js `RawShaderMaterial` | what you write (`glslVersion: THREE.GLSL3` adds `#version 300 es`) | yours | yours | nothing is prepended | your uniform |
| p5.js 2.x `createShader` | ES 1.00 or 3.00 (p5 2.x asks for WebGL2 by default, falls back to WebGL1) | yours | `gl_FragCoord` / `vTexCoord` | `setUniform()` | `millis()/1000` |
| p5.js `createFilterShader` | same | `gl_FragColor` | `vTexCoord` (0..1) | `tex0`, `canvasSize`, `texelSize` | `setUniform()` |
| TouchDesigner GLSL TOP | GLSL 4.60 (TD adds `#version`; do not write one) | `layout(location = 0) out vec4 fragColor;` + `TDOutputSwizzle()` | `vUV.st` (0..1) or `gl_FragCoord` | `sTD2DInputs[i]`, `uTD2DInfos[i].res` | uniform from Vectors page = `absTime.seconds` |
| ISF (VDMX, Resolume, MadMapper…) | GLSL 1.x style | `gl_FragColor` | `isf_FragNormCoord` (0..1), `gl_FragCoord` | `IMG_NORM_PIXEL(img, uv)`, `IMG_THIS_PIXEL(img)` | `TIME`, size `RENDERSIZE` |
| Hydra | function body snippets | `return vec4(...)` | `_st` | `_c0`, `_c1` | `time` (used in docs examples) |

## ShaderToy -> plain WebGL2 (fragment shader)
```glsl
#version 300 es
precision highp float;
uniform vec3 iResolution;
uniform float iTime;
uniform vec4 iMouse;
out vec4 outColor;
// ... paste the ShaderToy code (functions + mainImage) here ...
void main(){ mainImage(outColor, gl_FragCoord.xy); }
```
JS: draw one full-screen triangle `[-1,-1, 3,-1, -1,3]` with a pass-through vertex shader, set
`iResolution = [canvas.width, canvas.height, 1]` (drawing-buffer pixels, i.e. CSS size ×
`devicePixelRatio`), update `iTime` each `requestAnimationFrame`. `scripts/render.mjs` is exactly
this pattern for WebGL1 (`gl_FragColor`, no `#version`).

## ShaderToy -> three.js
```js
const material = new THREE.ShaderMaterial({
  uniforms: {
    iTime: { value: 0 },
    iResolution: { value: new THREE.Vector3(w * dpr, h * dpr, 1) },
    iMouse: { value: new THREE.Vector4() },
  },
  vertexShader: /* glsl */`void main(){ gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: /* glsl */`
    uniform vec3 iResolution; uniform float iTime; uniform vec4 iMouse;
    ${shadertoyCode}
    void main(){ mainImage(gl_FragColor, gl_FragCoord.xy); }`,
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material); // with an OrthographicCamera(-1,1,1,-1,0,1)
// per frame: material.uniforms.iTime.value = clock.getElapsedTime();
```
- three.js compiles every `ShaderMaterial` as `#version 300 es` and adds
  `#define gl_FragColor pc_fragColor` and `#define texture2D texture` (unless you set
  `glslVersion: THREE.GLSL3`, in which case declare your own `out vec4`). It also prepends
  `modelMatrix, modelViewMatrix, projectionMatrix, viewMatrix, normalMatrix, cameraPosition`
  and the attributes `position, normal, uv` — do not redeclare them. `RawShaderMaterial` prepends nothing.
- On a mesh (not full-screen), use `vUv` (pass `uv` from the vertex shader) instead of `fragCoord`:
  `mainImage(gl_FragColor, vUv * iResolution.xy)` with `iResolution` = the "virtual" texture size.
- Colour: three's built-in materials convert to sRGB on output; a `ShaderMaterial` writes raw values.
  Add `#include <tonemapping_fragment>` and `#include <colorspace_fragment>` at the end of `main()` to
  get the renderer's tone mapping / output colour space (then your shader works in linear space).
- See the threejs skill (`examples/fullscreen-shader.html`) for a tested version of this wrapper.

## ShaderToy -> p5.js 2.x
```js
let sh;
const vert = `
precision highp float;
attribute vec3 aPosition;
attribute vec2 aTexCoord;
uniform mat4 uModelViewMatrix;
uniform mat4 uProjectionMatrix;
varying vec2 vTexCoord;
void main(){ vTexCoord = aTexCoord; gl_Position = uProjectionMatrix * uModelViewMatrix * vec4(aPosition, 1.0); }`;
const frag = `
precision highp float;
uniform vec3 iResolution; uniform float iTime;
varying vec2 vTexCoord;
${shadertoyCode}
void main(){ mainImage(gl_FragColor, vTexCoord * iResolution.xy); }`;
function setup(){ createCanvas(600, 600, WEBGL); pixelDensity(1); sh = createShader(vert, frag); noStroke(); }
function draw(){
  shader(sh);
  sh.setUniform('iResolution', [width, height, 1]);
  sh.setUniform('iTime', millis() / 1000);
  plane(width, height);
}
```
- Use `vTexCoord * iResolution.xy` rather than `gl_FragCoord` so `pixelDensity()` and the plane's
  placement don't matter. If the result is upside down, flip with `vec2(vTexCoord.x, 1.0 - vTexCoord.y)`.
- Post-processing a sketch (2D or WEBGL): `const f = createFilterShader(fragSrc); filter(f);` —
  the shader gets `sampler2D tex0` (the canvas), `vec2 canvasSize`, `vec2 texelSize` and `varying vec2 vTexCoord`.
- Only filter shaders work in 2D mode; `shader()` needs a WEBGL canvas (p5.js reference).
- See the p5js skill for tested sketches.

## ShaderToy -> TouchDesigner GLSL TOP
```glsl
// pixel shader DAT of a GLSL TOP. No #version line: TouchDesigner adds it.
uniform float iTime;            // GLSL TOP > Vectors page: name iTime, value expression absTime.seconds
layout(location = 0) out vec4 fragColor;
vec3 iResolution;               // global so the pasted mainImage() can read it; set in main()
// ... paste the ShaderToy functions and mainImage() here, unchanged ...
void main(){
  iResolution = vec3(uTDOutputInfo.res.zw, 1.0);       // res = (1/w, 1/h, w, h)
  vec4 c = vec4(0.0);
  mainImage(c, vUV.st * iResolution.xy);               // vUV runs 0..1 across the output
  fragColor = TDOutputSwizzle(c);                      // keeps channel order right on every OS
}
```
- `iChannel0` -> `sTD2DInputs[0]` (wire a TOP into input 0); input size -> `uTD2DInfos[0].res.zw`.
- `iFrame` -> uniform fed with `absTime.frame`; `iMouse` -> uniform fed from a Panel/Mouse CHOP.
- Multipass buffers -> one GLSL TOP per buffer, Feedback TOP for self-reference.
- Use 32-bit float pixel format (`rgba32float`) for feedback/simulation buffers; set Input Extend
  Mode UV = Repeat if the original relied on wrapping. Compile errors show in an Info DAT.

## ShaderToy -> ISF
```glsl
/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "ported from ShaderToy",
  "CATEGORIES": ["Generator"],
  "INPUTS": [ { "NAME": "speed", "TYPE": "float", "DEFAULT": 1.0, "MIN": 0.0, "MAX": 4.0 } ]
}*/
#define iTime (TIME*speed)
#define iResolution vec3(RENDERSIZE, 1.0)
// ... ShaderToy functions + mainImage ...
void main(){ mainImage(gl_FragColor, gl_FragCoord.xy); }
```
Image inputs are declared as `"TYPE": "image"` and sampled with `IMG_NORM_PIXEL(name, uv)`.

## ShaderToy -> Hydra (custom function)
Hydra shaders are composable snippets, not full programs:
```js
setFunction({ name: 'rings', type: 'src', inputs: [{ type: 'float', name: 'freq', default: 20 }],
  glsl: `return vec4(vec3(0.5 + 0.5*cos(freq*length(_st - 0.5) - time)), 1.0);` });
rings(30).out();
```
Types: `src` (gets `_st`, returns vec4), `coord` (`_st` -> vec2), `color` (`_c0` -> vec4),
`combine` (`_c0`, `_c1`), `combineCoord` (`_st`, `_c0`). Port only the core colour function.

## Reverse direction (anything -> ShaderToy)
Replace host inputs by `iResolution/iTime/iChannelN`, normalised UV by `fragCoord/iResolution.xy`,
and the output by the `fragColor` parameter. Keep the portable subset and it runs everywhere above.
