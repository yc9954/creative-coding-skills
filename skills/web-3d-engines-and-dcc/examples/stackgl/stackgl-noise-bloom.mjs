// stack.gl: small single-purpose npm modules glued together. glslify inlines GLSL modules from npm
// (glsl-noise simplex 3D, glsl-hsl2rgb, glsl-fast-gaussian-blur); gl-shader wraps programs with
// reflected uniforms/attributes; gl-fbo gives offscreen targets; a-big-triangle draws the full screen.
// Three passes on headless-gl (WebGL1):
//   1. field: domain-warped simplex noise, coloured with hsl2rgb, bright contour bands  -> fbo A
//   2. horizontal 9-tap gaussian of A                                                   -> fbo B
//   3. composite to the screen: A + vertical blur of B * bloom
// Checks: glslify left no #pragma and inlined the module code; same time -> identical pixels, other
// time differs; bloom on is brighter than bloom off. Usage: node stackgl-noise-bloom.mjs [--out f.png] [--size 800x600] [--time 1.3]
import { ensureDisplay, createContext, readPixels, writePNG, checkGL, opt, loadCJS } from '../../scripts/headless.mjs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
ensureDisplay();
const glslify = loadCJS('glslify');
const createShader = loadCJS('gl-shader');
const createFBO = loadCJS('gl-fbo');
const bigTriangle = loadCJS('a-big-triangle');

const [W, H] = opt('size', '800x600').split('x').map(Number);
const out = opt('out', 'stackgl.png');
const T = Number(opt('time', '1.3'));
const basedir = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../scripts');   // where node_modules lives
const glsl = (src) => glslify.compile(src, { basedir });

const VERT = `precision highp float;
attribute vec2 position;
varying vec2 uv;
void main() { uv = 0.5 * (position + 1.0); gl_Position = vec4(position, 0.0, 1.0); }`;

const FIELD = glsl(`precision highp float;
#pragma glslify: snoise = require(glsl-noise/simplex/3d)
#pragma glslify: hsl2rgb = require(glsl-hsl2rgb)
uniform float time;
uniform vec2 resolution;
varying vec2 uv;
void main() {
  vec2 p = (uv - 0.5) * vec2(resolution.x / resolution.y, 1.0) * 2.2;
  vec2 q = vec2(snoise(vec3(p, time * 0.2)), snoise(vec3(p + 5.2, time * 0.2)));   // domain warp
  float n = snoise(vec3(p + 1.6 * q, time * 0.1));
  float bands = smoothstep(0.43, 0.49, abs(fract(n * 4.0) - 0.5));                    // thin contour lines
  vec3 base = hsl2rgb(0.62 + 0.18 * n, 0.55, 0.12 + 0.10 * n);
  vec3 line = hsl2rgb(0.08 + 0.10 * q.x, 0.9, 0.62);
  gl_FragColor = vec4(base + line * bands, 1.0);
}`);

const BLUR_H = glsl(`precision highp float;
#pragma glslify: blur = require(glsl-fast-gaussian-blur/9)
uniform sampler2D src;
uniform vec2 resolution;
varying vec2 uv;
void main() {
  vec3 c = blur(src, uv, resolution, vec2(2.0, 0.0)).rgb;
  gl_FragColor = vec4(max(c - 0.25, 0.0) * 1.6, 1.0);        // keep only the bright part for bloom
}`);

const COMPOSITE = glsl(`precision highp float;
#pragma glslify: blur = require(glsl-fast-gaussian-blur/9)
uniform sampler2D base;
uniform sampler2D glow;
uniform vec2 resolution;
uniform float bloom;
varying vec2 uv;
void main() {
  vec3 b = texture2D(base, uv).rgb;
  vec3 g = blur(glow, uv, resolution, vec2(0.0, 2.0)).rgb;
  gl_FragColor = vec4(b + g * bloom, 1.0);
}`);

const { gl } = createContext(W, H);
const field = createShader(gl, VERT, FIELD);
const blurH = createShader(gl, VERT, BLUR_H);
const comp = createShader(gl, VERT, COMPOSITE);
const fboA = createFBO(gl, [W, H], { depth: false });
const fboB = createFBO(gl, [W, H], { depth: false });
for (const f of [fboA, fboB]) { f.color[0].minFilter = gl.LINEAR; f.color[0].magFilter = gl.LINEAR; }   // blur needs LINEAR

function render(time, bloom) {
  fboA.bind(); gl.viewport(0, 0, W, H);
  field.bind(); field.uniforms.time = time; field.uniforms.resolution = [W, H];
  bigTriangle(gl);
  fboB.bind();
  blurH.bind(); blurH.uniforms.src = fboA.color[0].bind(0); blurH.uniforms.resolution = [W, H];
  bigTriangle(gl);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
  comp.bind();
  comp.uniforms.base = fboA.color[0].bind(0); comp.uniforms.glow = fboB.color[0].bind(1);
  comp.uniforms.resolution = [W, H]; comp.uniforms.bloom = bloom;
  bigTriangle(gl);
  checkGL(gl, 'render');
  return readPixels(gl, W, H);
}

let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };
const all = FIELD + BLUR_H + COMPOSITE;
check(!/#pragma\s+glslify/.test(all), 'glslify resolved every #pragma');
check(/taylorInvSqrt/.test(FIELD) && /mod289/.test(FIELD), 'glsl-noise simplex 3D code is inlined in the field shader');
check((FIELD.match(/hsl2rgb|hue2rgb/g) || []).length > 2, 'glsl-hsl2rgb code is inlined');
check(['time', 'resolution'].every((u) => u in field.types.uniforms) && 'position' in field.types.attributes,
  `gl-shader reflected uniforms: ${Object.keys(field.types.uniforms).join(', ')}`);

const img = render(T, 1.4);
writePNG(out, W, H, img);
const again = render(T, 1.4), other = render(T + 2.0, 1.4), flat = render(T, 0.0);
check(Buffer.compare(Buffer.from(img), Buffer.from(again)) === 0, 'same time twice: identical pixels');
let diff = 0; for (let i = 0; i < img.length; i += 4) if (Math.abs(img[i] - other[i]) + Math.abs(img[i + 1] - other[i + 1]) > 6) diff++;
check(diff / (W * H) > 0.2, `time +2 differs on ${(100 * diff / (W * H)).toFixed(1)}% of pixels`);
const mean = (a) => { let s = 0; for (let i = 0; i < a.length; i += 4) s += a[i] + a[i + 1] + a[i + 2]; return s / (a.length / 4) / 3; };
check(mean(img) > mean(flat) + 2, `bloom raises mean brightness ${mean(flat).toFixed(1)} -> ${mean(img).toFixed(1)}`);
console.log(fail ? 'stack.gl: FAILED' : `stack.gl: all checks passed, wrote ${out}`);
process.exit(fail);
