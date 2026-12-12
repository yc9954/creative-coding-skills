// OGL (minimal WebGL library): a 24x24 field of instanced boxes whose heights follow a deterministic wave,
// lit in a custom GLSL ES 1.00 Program. Runs headless on WebGL1 (headless-gl); OGL falls back from WebGL2.
// Usage: node ogl-instanced-city.mjs [--out ogl.png] [--size 800x600] [--time 1.5]
import { ensureDisplay, createContext, readPixels, writePNG, checkGL, opt, load } from '../../scripts/headless.mjs';
ensureDisplay();
const { Renderer, Camera, Transform, Program, Mesh, Box, Geometry } = await load('ogl');
const [W, H] = opt('size', '800x600').split('x').map(Number);
const t = Number(opt('time', 1.5)), out = opt('out', 'ogl.png');

const { canvas, gl: rawGL } = createContext(W, H);
const renderer = new Renderer({ canvas, width: W, height: H, dpr: 1, webgl: 2 }); // asks webgl2, gets webgl1
const gl = renderer.gl;
gl.clearColor(0.05, 0.06, 0.1, 1);
const camera = new Camera(gl, { fov: 35, aspect: W / H, near: 0.1, far: 100 });
camera.position.set(17, 15, 23);
camera.lookAt([0, 0, 0]);
const scene = new Transform();

// Instanced attributes: one offset (xz) + height per box, divisor 1 via `instanced: 1`.
const N = 24, count = N * N;
const offsets = new Float32Array(count * 3), heights = new Float32Array(count);
for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
  const k = i * N + j, x = (i - N / 2 + 0.5) * 0.9, z = (j - N / 2 + 0.5) * 0.9;
  offsets.set([x, 0, z], k * 3);
  heights[k] = 0.3 + 2.2 * (0.5 + 0.5 * Math.sin(Math.hypot(x, z) * 0.7 - t * 2.0)) * (1 - Math.hypot(x, z) / 16);
}
const box = new Box(gl, { width: 0.75, height: 1, depth: 0.75 });
const geometry = new Geometry(gl, {
  position: { size: 3, data: box.attributes.position.data },
  normal: { size: 3, data: box.attributes.normal.data },
  index: { data: box.attributes.index.data },
  offset: { instanced: 1, size: 3, data: offsets },
  height: { instanced: 1, size: 1, data: heights },
});
const program = new Program(gl, {
  vertex: /* glsl */ `
    attribute vec3 position; attribute vec3 normal; attribute vec3 offset; attribute float height;
    uniform mat4 modelViewMatrix; uniform mat4 projectionMatrix; uniform mat3 normalMatrix;
    varying vec3 vNormal; varying float vH;
    void main() {
      vec3 p = position; p.y = (p.y + 0.5) * height;        // grow from the ground
      vNormal = normalize(normalMatrix * normal); vH = height;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p + offset, 1.0);
    }`,
  fragment: /* glsl */ `
    precision highp float;
    varying vec3 vNormal; varying float vH;
    void main() {
      vec3 base = mix(vec3(0.15, 0.35, 0.9), vec3(1.0, 0.45, 0.25), clamp(vH / 2.5, 0.0, 1.0));
      float lit = 0.35 + 0.65 * max(dot(vNormal, normalize(vec3(0.4, 0.8, 0.3))), 0.0);
      gl_FragColor = vec4(base * lit, 1.0);
    }`,
});
const mesh = new Mesh(gl, { geometry, program });
mesh.setParent(scene);
renderer.render({ scene, camera });
checkGL(rawGL, 'render');

const px = readPixels(rawGL, W, H);
let lit = 0; for (let i = 0; i < W * H; i++) lit += px[i * 4] + px[i * 4 + 1] + px[i * 4 + 2] > 60 ? 1 : 0;
console.log(`OGL ${renderer.isWebgl2 ? 'WebGL2' : 'WebGL1'}: ${count} instances in 1 draw, coverage ${(100 * lit / (W * H)).toFixed(1)}% of pixels`);
writePNG(out, W, H, px);
console.log(`wrote ${out}`);
process.exit(lit > W * H * 0.1 && !renderer.isWebgl2 ? 0 : 1);
