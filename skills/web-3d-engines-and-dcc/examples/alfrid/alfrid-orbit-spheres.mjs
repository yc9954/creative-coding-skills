// Alfrid 0.4.0 (Yi-Wen Lin's WebGL toolkit, MIT) run for real on headless-gl (WebGL1) under xvfb:
// GL.init on a fake canvas, CameraPerspective, Geom.sphere / Geom.plane meshes, a GLShader that uses
// Alfrid's default attributes (aVertexPosition, aNormal, aTextureCoord) and the matrix uniforms that
// GL.draw fills in (uProjectionMatrix, uViewMatrix, uModelMatrix, uNormalMatrix), GL.rotate for the
// model matrix, render-to-texture with FrameBuffer, then a Draw chain on Geom.bigTriangle for the
// post pass (vignette + grain). Reads the pixels back, writes a PNG and checks them.
// Usage: node alfrid-orbit-spheres.mjs [--out alfrid.png] [--size 800x600] [--time 0.8] [--seed 3] [--no-depth-fix]
// (--no-depth-fix skips the depth renderbuffer below; the depth check must then FAIL - negative control)
import { ensureDisplay, createContext, readPixels, writePNG, checkGL, opt, rng, loadCJS } from '../../scripts/headless.mjs';
ensureDisplay();
const [W, H] = opt('size', '800x600').split('x').map(Number);
const t = Number(opt('time', 0.8)), out = opt('out', 'alfrid.png'), seed = Number(opt('seed', 3));
const { gl, canvas } = createContext(W, H);
globalThis.window ??= globalThis;                      // Alfrid reads window.innerWidth / innerHeight in init
globalThis.innerWidth = W; globalThis.innerHeight = H;
globalThis.requestAnimationFrame = () => 0;           // Alfrid's Scheduler starts a rAF loop on import; we draw one frame by hand
const alfrid = loadCJS('alfrid');
const { GL, GLShader, Geom, FrameBuffer, Draw, CameraPerspective } = alfrid;
const glm = alfrid.default.glm;                         // gl-matrix, bundled; Alfrid also copies mat4, vec3... onto window

GL.init(canvas, { preserveDrawingBuffer: true });
if (GL.gl !== gl) throw new Error('Alfrid did not take the headless context');
if (GL.webgl2) throw new Error('expected the WebGL1 path');

const vs = `precision highp float;
attribute vec3 aVertexPosition; attribute vec3 aNormal; attribute vec2 aTextureCoord;
uniform mat4 uModelMatrix, uViewMatrix, uProjectionMatrix; uniform mat3 uNormalMatrix;
uniform vec3 uOffset; uniform float uScale;
varying vec3 vNormal; varying vec3 vWorld; varying vec2 vUV;
void main() {
  vec3 p = aVertexPosition * uScale + uOffset;
  vec4 wp = uModelMatrix * vec4(p, 1.0);
  vWorld = wp.xyz; vUV = aTextureCoord;
  vNormal = normalize(uNormalMatrix * aNormal);          // view-space normal (Alfrid builds it from view*model)
  gl_Position = uProjectionMatrix * uViewMatrix * wp;
}`;
const fs = `precision highp float;
varying vec3 vNormal; varying vec3 vWorld; varying vec2 vUV;
uniform vec3 uColor; uniform float uFloor;
void main() {
  vec3 n = normalize(vNormal);
  float key = max(dot(n, normalize(vec3(0.4, 0.7, 0.6))), 0.0);
  float rim = pow(1.0 - max(n.z, 0.0), 2.5);
  vec3 col = uColor * (0.18 + 0.82 * key) + rim * vec3(0.35, 0.45, 0.7);
  if (uFloor > 0.5) {                                    // floor: checker that fades with distance
    float c = mod(floor(vWorld.x * 2.0) + floor(vWorld.z * 2.0), 2.0);
    col = mix(vec3(0.07, 0.08, 0.11), vec3(0.13, 0.14, 0.2), c) * (1.0 - smoothstep(2.0, 9.0, length(vWorld.xz)));
  }
  gl_FragColor = vec4(col, 1.0);
}`;
const postFs = `precision highp float;
varying vec2 vTextureCoord; uniform sampler2D uScene; uniform float uSeed;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + uSeed) * 43758.5453); }
void main() {
  vec3 c = texture2D(uScene, vTextureCoord).rgb;
  float v = smoothstep(1.15, 0.35, length(vTextureCoord - 0.5) * 1.6);
  c = c * v + (hash(vTextureCoord * 800.0) - 0.5) * 0.035;
  gl_FragColor = vec4(pow(max(c, 0.0), vec3(0.9)), 1.0);
}`;

const camera = new CameraPerspective();
camera.setPerspective(45 * Math.PI / 180, W / H, 0.1, 100);
camera.lookAt([0, 2.6, 7.5], [0, 0.4, 0], [0, 1, 0]);

const shader = new GLShader(vs, fs);
const sphere = Geom.sphere(1, 32);
const floor = Geom.plane(20, 20, 1, 'xz');
const fbo = new FrameBuffer(W, H);
// Gotcha (WebGL1 without WEBGL_depth_texture, as on headless-gl and some phones): Alfrid 0.4.0 still
// tries to make a DEPTH_COMPONENT texture (GL error INVALID_ENUM) and attaches no depth to the FBO, so
// 3D drawn into it has no depth test. Drain that one error and attach a depth renderbuffer ourselves.
const depthTex = GL.checkExtension('WEBGL_depth_texture');
const fboErr = gl.getError();
if (!depthTex && !process.argv.includes('--no-depth-fix')) {   // --no-depth-fix: negative control
  if (fboErr !== gl.INVALID_ENUM && fboErr !== gl.NO_ERROR) throw new Error('unexpected GL error 0x' + fboErr.toString(16));
  const rb = gl.createRenderbuffer();
  gl.bindRenderbuffer(gl.RENDERBUFFER, rb);
  gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, W, H);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo.frameBuffer);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb);
  if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('FBO incomplete');
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindRenderbuffer(gl.RENDERBUFFER, null);
}
checkGL(gl, 'alfrid FrameBuffer');
const rand = rng(seed);
const balls = Array.from({ length: 9 }, (_, i) => ({
  a: (i / 9) * Math.PI * 2, r: 2.2 + 0.25 * Math.sin(i * 1.7), y: 0.45 + 0.6 * rand(), s: 0.28 + 0.22 * rand(),
  c: [0.55 + 0.45 * Math.cos(i * 0.7), 0.5 + 0.4 * Math.sin(i * 1.3 + 1), 0.9 - 0.05 * i],
}));

fbo.bind();
GL.clear(0.02, 0.02, 0.035, 1);
GL.setMatrices(camera);
shader.bind();                                           // also tells GL which shader GL.draw fills (do not call GL.useShader first: bind() then skips useProgram)
const model = glm.mat4.create();
glm.mat4.fromYRotation(model, t * 0.6);
GL.rotate(model);                                        // Alfrid's way to set the model matrix
shader.uniform({ uOffset: [0, 0, 0], uScale: 1, uColor: [1, 1, 1], uFloor: 1 });
GL.draw(floor);
shader.uniform('uFloor', 'float', 0);
for (const b of balls) {
  shader.uniform('uOffset', 'vec3', [Math.cos(b.a) * b.r, b.y + b.s, Math.sin(b.a) * b.r]);
  shader.uniform('uScale', 'float', b.s);
  shader.uniform('uColor', 'vec3', b.c);
  GL.draw(sphere);
}
shader.uniform('uOffset', 'vec3', [0, 0.9, 0]); shader.uniform('uScale', 'float', 0.9);
shader.uniform('uColor', 'vec3', [0.95, 0.85, 0.75]);
GL.draw(sphere);
fbo.unbind();

GL.viewport(0, 0, W, H);
new Draw()
  .setMesh(Geom.bigTriangle())
  .useProgram(alfrid.ShaderLibs.bigTriangleVert, postFs)
  .uniformTexture('uScene', fbo.texture, 0)
  .uniform('uSeed', 'float', seed)
  .setClearColor(0, 0, 0, 1)
  .draw();
checkGL(gl, 'alfrid draw');

const px = readPixels(gl, W, H);
writePNG(out, W, H, px);
// checks: not blank; the centre sphere is lit and warm; corners darker (vignette); and depth works in
// the FBO: the ball nearest the camera is drawn BEFORE the big centre sphere, so without a depth
// buffer the centre sphere would paint over it. Project that ball's centre and check its colour shows.
const at = (x, y) => { const i = (Math.round(y) * W + Math.round(x)) * 4; return [px[i], px[i + 1], px[i + 2]]; };
const project = (p) => {
  const v = glm.vec4.fromValues(p[0], p[1], p[2], 1);
  glm.vec4.transformMat4(v, v, model); glm.vec4.transformMat4(v, v, camera.matrix); glm.vec4.transformMat4(v, v, camera.projection);
  return [(v[0] / v[3] * 0.5 + 0.5) * W, (0.5 - v[1] / v[3] * 0.5) * H, v[3]];
};
const centres = balls.map((b) => ({ b, s: project([Math.cos(b.a) * b.r, b.y + b.s, Math.sin(b.a) * b.r]) }));
const near = centres.reduce((m, c) => (c.s[2] < m.s[2] ? c : m));
const big = project([0, 0.9, 0]);
let sum = 0, sum2 = 0; for (let i = 0; i < px.length; i += 4) { const l = px[i] + px[i + 1] + px[i + 2]; sum += l; sum2 += l * l; }
const n = px.length / 4, sd = Math.sqrt(sum2 / n - (sum / n) ** 2);
const centre = at(big[0], big[1] - 0.25 * H * 0.15), corner = at(4, 4), front = at(near.s[0], near.s[1]);
const overlaps = Math.hypot(near.s[0] - big[0], near.s[1] - big[1]) < 0.2 * H;
const hueMatch = (c, ref) => { const m = Math.max(...c), r = Math.max(...ref); return m > 40 && c.every((v, k) => Math.abs(v / m - ref[k] / r) < 0.35); };
const checks = {
  'not blank': sd > 15,
  'centre sphere lit and warm': centre[0] > 120 && centre[0] >= centre[2],
  'corners darker (vignette)': corner.reduce((a, b) => a + b) < centre.reduce((a, b) => a + b) / 4,
  'nearest ball overlaps the centre sphere on screen': overlaps,
  'depth test in the FBO: nearest ball shows in front': hueMatch(front, near.b.c),
};
for (const [k, v] of Object.entries(checks)) console.log(`${v ? 'OK  ' : 'FAIL'} alfrid: ${k}`);
const ok = Object.values(checks).every(Boolean);
console.log(`${ok ? 'OK' : 'FAIL'}   alfrid ${W}x${H} stddev=${sd.toFixed(1)} centre=${centre} front=${front} corner=${corner} -> ${out}`);
process.exit(ok ? 0 : 1);
