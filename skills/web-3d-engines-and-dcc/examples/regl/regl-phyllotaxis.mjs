// regl (functional WebGL): 3000 instanced quads on a phyllotaxis spiral drawn into a framebuffer,
// then a fullscreen post pass (radial chromatic offset + vignette) reads it as a texture.
// Usage: node regl-phyllotaxis.mjs [--out regl.png] [--size 800x800]
import { ensureDisplay, createContext, readPixels, writePNG, checkGL, opt, loadCJS } from '../../scripts/headless.mjs';
ensureDisplay();
const createREGL = loadCJS('regl');
const [W, H] = opt('size', '800x800').split('x').map(Number);
const out = opt('out', 'regl.png');
const { gl } = createContext(W, H);
const regl = createREGL({ gl, extensions: ['ANGLE_instanced_arrays'] });   // fail fast if instancing is missing

const N = 3000, golden = Math.PI * (3 - Math.sqrt(5));
const centers = [], sizes = [], hues = [];
for (let i = 0; i < N; i++) {
  const r = Math.sqrt(i / N) * 0.92, a = i * golden;
  centers.push([r * Math.cos(a), r * Math.sin(a)]);
  sizes.push(0.006 + 0.018 * Math.sqrt(i / N));
  hues.push((i / N) * 0.8 + 0.1 * Math.sin(a * 3));
}
const fbo = regl.framebuffer({ width: W, height: H });
const drawPetals = regl({
  vert: `
    precision highp float;
    attribute vec2 corner; attribute vec2 center; attribute float size; attribute float hue;
    varying vec2 vUv; varying float vHue;
    void main() {
      float a = atan(center.y, center.x);                         // orient each quad along its radius
      mat2 R = mat2(cos(a), sin(a), -sin(a), cos(a));
      vUv = corner; vHue = hue;
      gl_Position = vec4(center + R * (corner * vec2(2.2, 1.0) * size), 0.0, 1.0);
    }`,
  frag: `
    precision highp float;
    varying vec2 vUv; varying float vHue;
    void main() {
      float d = length(vUv);
      if (d > 1.0) discard;
      vec3 col = 0.5 + 0.5 * cos(6.28318 * (vHue + vec3(0.0, 0.33, 0.67)));
      gl_FragColor = vec4(col * (1.0 - 0.6 * d * d), 1.0);
    }`,
  attributes: {
    corner: [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]],
    center: { buffer: regl.buffer(centers), divisor: 1 },
    size: { buffer: regl.buffer(sizes), divisor: 1 },
    hue: { buffer: regl.buffer(hues), divisor: 1 },
  },
  count: 6,
  instances: N,
  framebuffer: fbo,
  depth: { enable: false },        // 2D layering by draw order; the fbo's depth buffer is never cleared here
});
const post = regl({
  vert: 'precision highp float; attribute vec2 p; varying vec2 uv; void main(){ uv = 0.5 * p + 0.5; gl_Position = vec4(p, 0.0, 1.0); }',
  frag: `
    precision highp float; uniform sampler2D tex; varying vec2 uv;
    void main() {
      vec2 d = uv - 0.5; float k = 0.012 * length(d);
      vec3 c = vec3(texture2D(tex, uv + d * k).r, texture2D(tex, uv).g, texture2D(tex, uv - d * k).b);
      gl_FragColor = vec4(c * (1.0 - 0.9 * dot(d, d)), 1.0);
    }`,
  attributes: { p: [[-1, -1], [3, -1], [-1, 3]] },
  uniforms: { tex: fbo },
  count: 3,
  depth: { enable: false },
});

regl.clear({ color: [0.03, 0.03, 0.06, 1], framebuffer: fbo });
drawPetals();
const offscreen = regl.read({ framebuffer: fbo });              // Uint8Array, bottom-up rows
let covered = 0; for (let i = 0; i < W * H; i++) covered += offscreen[i * 4] + offscreen[i * 4 + 1] > 40 ? 1 : 0;
regl.clear({ color: [0, 0, 0, 1] });
post();
checkGL(gl, 'regl draw');
console.log(`regl: ${N} instances, framebuffer coverage ${(100 * covered / (W * H)).toFixed(1)}%`);
writePNG(out, W, H, readPixels(gl, W, H));
console.log(`wrote ${out}`);
regl.destroy();
process.exit(covered > W * H * 0.2 ? 0 : 1);
