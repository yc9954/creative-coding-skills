// twgl.js (thin WebGL helper): a ring of tori + a centre sphere using twgl.primitives, twgl.m4 and a
// hemisphere/rim-light shader, rendered via createFramebufferInfo (render-to-texture) then a blit pass.
// Usage: node twgl-torus-ring.mjs [--out twgl.png] [--size 800x600] [--time 0.6]
import { ensureDisplay, createContext, readPixels, writePNG, checkGL, opt, loadCJS } from '../../scripts/headless.mjs';
ensureDisplay();
const twgl = loadCJS('twgl.js');
const { m4, primitives } = twgl;
const [W, H] = opt('size', '800x600').split('x').map(Number);
const t = Number(opt('time', 0.6)), out = opt('out', 'twgl.png');
const { gl } = createContext(W, H);

const vs = `
  attribute vec4 position; attribute vec3 normal;
  uniform mat4 u_world; uniform mat4 u_viewProjection; uniform vec3 u_eye;
  varying vec3 v_normal; varying vec3 v_toEye;
  void main() {
    vec4 wp = u_world * position;
    v_normal = mat3(u_world) * normal;            // uniform scale only, so no inverse-transpose needed
    v_toEye = u_eye - wp.xyz;
    gl_Position = u_viewProjection * wp;
  }`;
const fs = `
  precision highp float;
  varying vec3 v_normal; varying vec3 v_toEye; uniform vec3 u_color;
  void main() {
    vec3 n = normalize(v_normal), e = normalize(v_toEye);
    float hemi = 0.5 + 0.5 * n.y;                                    // sky/ground ambient
    float key = max(dot(n, normalize(vec3(0.5, 0.8, 0.6))), 0.0);
    float rim = pow(1.0 - max(dot(n, e), 0.0), 3.0);
    vec3 col = u_color * (0.25 + 0.35 * hemi + 0.6 * key) + rim * vec3(0.6, 0.8, 1.0);
    gl_FragColor = vec4(pow(col, vec3(1.0 / 1.2)), 1.0);
  }`;
const programInfo = twgl.createProgramInfo(gl, [vs, fs], (msg) => { throw new Error(msg); });
const torus = primitives.createTorusBufferInfo(gl, 1.0, 0.22, 48, 24);
const sphere = primitives.createSphereBufferInfo(gl, 0.9, 48, 24);

// Offscreen target (colour texture + depth renderbuffer), then a textured fullscreen blit.
const fbi = twgl.createFramebufferInfo(gl, undefined, W, H);
const blit = twgl.createProgramInfo(gl, [
  'attribute vec2 position; varying vec2 uv; void main(){ uv = position * 0.5 + 0.5; gl_Position = vec4(position, 0.0, 1.0); }',
  'precision highp float; uniform sampler2D u_tex; varying vec2 uv; void main(){ vec2 d = uv - 0.5; gl_FragColor = vec4(texture2D(u_tex, uv).rgb * (1.0 - 0.7 * dot(d, d)), 1.0); }']);
const quad = twgl.createBufferInfoFromArrays(gl, { position: { numComponents: 2, data: [-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1] } });

const eye = [0, 4.5, 9];
const viewProjection = m4.multiply(m4.perspective((40 * Math.PI) / 180, W / H, 0.1, 50), m4.inverse(m4.lookAt(eye, [0, 0, 0], [0, 1, 0])));
twgl.bindFramebufferInfo(gl, fbi);
gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE);
gl.clearColor(0.06, 0.05, 0.08, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
gl.useProgram(programInfo.program);
const draw = (bufferInfo, world, color) => {
  twgl.setBuffersAndAttributes(gl, programInfo, bufferInfo);
  twgl.setUniforms(programInfo, { u_world: world, u_viewProjection: viewProjection, u_eye: eye, u_color: color });
  twgl.drawBufferInfo(gl, bufferInfo);
};
const K = 7;
for (let i = 0; i < K; i++) {
  const a = (i / K) * Math.PI * 2 + t;
  let w = m4.translation([Math.cos(a) * 2.6, 0, Math.sin(a) * 2.6]);
  w = m4.rotateY(w, -a);
  w = m4.rotateX(w, Math.PI / 2 + 0.6 * Math.sin(a * 2.0));
  draw(torus, w, [0.5 + 0.5 * Math.cos(a), 0.5 + 0.5 * Math.cos(a + 2.1), 0.5 + 0.5 * Math.cos(a + 4.2)]);
}
draw(sphere, m4.identity(), [0.9, 0.85, 0.8]);

twgl.bindFramebufferInfo(gl, null);
gl.disable(gl.DEPTH_TEST);
gl.useProgram(blit.program);
twgl.setBuffersAndAttributes(gl, blit, quad);
twgl.setUniforms(blit, { u_tex: fbi.attachments[0] });
twgl.drawBufferInfo(gl, quad);
checkGL(gl, 'twgl draw');

// m4 sanity check: projecting the origin must land at the screen centre.
const c = m4.transformPoint(viewProjection, [0, 0, 0]);
const centred = Math.abs(c[0]) < 1e-6 && Math.abs(c[1]) < 1e-6;
const px = readPixels(gl, W, H);
const mid = ((H >> 1) * W + (W >> 1)) * 4;
console.log(`twgl: ${K} tori + sphere via FBO; origin projects to (${c[0].toFixed(3)}, ${c[1].toFixed(3)}); centre pixel rgb(${px[mid]},${px[mid + 1]},${px[mid + 2]})`);
writePNG(out, W, H, px);
console.log(`wrote ${out}`);
process.exit(centred && px[mid] > 100 ? 0 : 1);   // centre pixel must be lit geometry, not the dark background
