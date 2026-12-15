// A recursive tree of cubes drawn with an OpenGL-style matrix stack (pushMatrix / rotate / translate /
// popMatrix), lit with lightgl-style GLSL built-ins (gl_Vertex, gl_Normal, gl_NormalMatrix,
// gl_ModelViewProjectionMatrix), on an immediate-mode ground grid (begin / color / vertex / end).
// Runs on headless-gl (WebGL1) under xvfb through our lgl.mjs engine.
// Usage: node lightgl-matrix-tree.mjs [--out tree.png] [--size 800x600] [--seed 5] [--depth 7]
//        node lightgl-matrix-tree.mjs --selftest
import { ensureDisplay, createContext, readPixels, writePNG, checkGL, opt, rng } from '../../scripts/headless.mjs';
import { wrap, Mesh, M, MODELVIEW, PROJECTION, mangle } from './lgl.mjs';
ensureDisplay();

const selftest = process.argv.includes('--selftest');
const [W, H] = (selftest ? '160x120' : opt('size', '800x600')).split('x').map(Number);
const { gl } = createContext(W, H);
const L = wrap(gl);

const litVS = `varying vec3 n; varying float h;
void main() { n = normalize(gl_NormalMatrix * gl_Normal); h = gl_Vertex.y; gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex; }`;
const litFS = `uniform vec3 tint; varying vec3 n; varying float h;
void main() {
  vec3 l = normalize(vec3(0.5, 0.8, 0.4));                      // light in view space
  float d = max(dot(normalize(n), l), 0.0);
  float rim = pow(1.0 - abs(normalize(n).z), 2.0);
  gl_FragColor = vec4(tint * (0.22 + 0.78 * d) + rim * 0.25 * vec3(0.6, 0.7, 1.0), 1.0);
}`;

function camera() {
  L.matrixMode(PROJECTION).loadIdentity().perspective(40, W / H, 0.1, 100);
  L.matrixMode(MODELVIEW).loadIdentity().lookAt(0, 3.2, 11, 0, 3.0, 0, 0, 1, 0);
}

function scene(seed, depth) {
  const rand = rng(seed);
  const cube = Mesh.cube(), ball = Mesh.sphere(20), shader = L.Shader(litVS, litFS);
  gl.enable(gl.DEPTH_TEST);
  gl.clearColor(0.03, 0.035, 0.05, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  camera();
  // immediate-mode ground grid
  L.begin(gl.LINES);
  for (let i = -10; i <= 10; i++) {
    const a = 0.35 * (1 - Math.abs(i) / 11);
    L.color(0.3 * a, 0.45 * a, 0.8 * a); L.vertex(i, 0, -10); L.vertex(i, 0, 10); L.vertex(-10, 0, i); L.vertex(10, 0, i);
  }
  L.end();
  let segments = 0, maxStack = 0;
  const branch = (len, d) => {
    maxStack = Math.max(maxStack, L._stack[MODELVIEW].length);
    const k = d / depth;
    L.pushMatrix().translate(0, len / 2, 0).scale(0.09 * len * (0.5 + k), len / 2, 0.09 * len * (0.5 + k));
    shader.uniforms({ tint: [0.55 + 0.4 * (1 - k), 0.35 + 0.45 * (1 - k) * (1 - k) + 0.2 * k, 0.25 + 0.5 * (1 - k)] }).draw(cube);
    L.popMatrix(); segments++;
    if (d === 0) {
      L.pushMatrix().translate(0, len, 0).scale(0.14, 0.14, 0.14);
      shader.uniforms({ tint: [1.0, 0.55 + 0.3 * rand(), 0.7] }).draw(ball);
      L.popMatrix(); return;
    }
    L.pushMatrix().translate(0, len, 0);
    const n = d > depth - 2 ? 3 : 2;
    for (let i = 0; i < n; i++) {
      L.pushMatrix().rotate(i * 360 / n + 40 * rand(), 0, 1, 0).rotate(24 + 18 * rand(), 0, 0, 1);
      branch(len * (0.68 + 0.1 * rand()), d - 1);
      L.popMatrix();
    }
    L.popMatrix();
  };
  L.pushMatrix();
  branch(1.9, depth);
  L.popMatrix();
  checkGL(gl, 'tree');
  return { segments, maxStack, stackLeft: L._stack[MODELVIEW].length };
}

if (!selftest) {
  const seed = Number(opt('seed', 5)), depth = Number(opt('depth', 7)), out = opt('out', 'lightgl-tree.png');
  const info = scene(seed, depth);
  const px = readPixels(gl, W, H);
  writePNG(out, W, H, px);
  let s = 0, s2 = 0; for (let i = 0; i < px.length; i += 4) { const l = px[i] + px[i + 1] + px[i + 2]; s += l; s2 += l * l; }
  const n = px.length / 4, sd = Math.sqrt(s2 / n - (s / n) ** 2);
  camera(); const trunk = L.project([0, 0.9, 0]).map(Math.round);
  const tp = ((trunk[1] * W) + trunk[0]) * 4, trunkPx = [px[tp], px[tp + 1], px[tp + 2]];
  const ok = sd > 12 && info.stackLeft === 0 && trunkPx[0] > 60;
  console.log(`${ok ? 'OK' : 'FAIL'}   lightgl-style tree ${W}x${H} segments=${info.segments} max stack=${info.maxStack} stddev=${sd.toFixed(1)} trunk=${trunkPx} -> ${out}`);
  process.exit(ok ? 0 : 1);
}

// ---------------------------------------------------------------------------- self-test
const fails = [];
const check = (name, cond, detail = '') => { console.log(`${cond ? 'OK  ' : 'FAIL'} ${name}${detail ? '  (' + detail + ')' : ''}`); if (!cond) fails.push(name); };
const close = (a, b, e = 1e-5) => a.every((v, i) => Math.abs(v - b[i]) < e);

L.matrixMode(MODELVIEW).loadIdentity().rotate(90, 0, 0, 1);
check('rotate(90, 0,0,1) turns +x into +y (degrees, like OpenGL)', close(M.apply(L.modelviewMatrix, [1, 0, 0]), [0, 1, 0, 1]));
L.loadIdentity().translate(1, 2, 3).scale(2, 2, 2);
check('calls post-multiply: translate then scale scales first', close(M.apply(L.modelviewMatrix, [1, 1, 1]), [3, 4, 5, 1]));
const before = new Float32Array(L.modelviewMatrix);
L.pushMatrix().rotate(33, 1, 1, 0).translate(5, 0, 0).popMatrix();
check('pushMatrix/popMatrix restores the matrix', close(L.modelviewMatrix, before));
L.matrixMode(PROJECTION).loadIdentity().pushMatrix().perspective(60, 1, 1, 10);
check('stacks are per matrix mode', L._stack[MODELVIEW].length === 0 && L._stack[PROJECTION].length === 1);
const pn = M.apply(L.projectionMatrix, [0, 0, -1]), pf = M.apply(L.projectionMatrix, [0, 0, -10]);
check('perspective maps near to z=-1 and far to z=+1', Math.abs(pn[2] / pn[3] + 1) < 1e-5 && Math.abs(pf[2] / pf[3] - 1) < 1e-5);
L.popMatrix();
let threw = false; try { L.popMatrix(); } catch { threw = true; }
check('popMatrix on an empty stack throws', threw);
const R = M.mul(M.rotate(30, 0, 1, 0), M.translate(1, 2, 3));
check('invert(R) * R = identity', close(M.mul(M.invert(R), R), M.identity(), 1e-5));
check('mangle rewrites only our built-ins',
  mangle('gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex; gl_FragColor = vec4(gl_Normal, 1.0);')
  === 'gl_Position = LGL_ModelViewProjectionMatrix * LGL_Vertex; gl_FragColor = vec4(LGL_Normal, 1.0);');

const red = L.Shader('void main() { gl_Position = ftransform(); }', 'void main() { gl_FragColor = vec4(1.0, 0.0, 0.0, 1.0); }');
check('README-style shader with ftransform() compiles and links', !!red.program);
gl.disable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
L.matrixMode(PROJECTION).loadIdentity().perspective(45, W / H, 0.1, 100);
L.matrixMode(MODELVIEW).loadIdentity().translate(0, 0, -5).rotate(30, 1, 0, 0).rotate(45, 0, 1, 0);
red.draw(Mesh.cube());
let px = readPixels(gl, W, H);
const pix = (x, y) => { const i = (y * W + x) * 4; return [px[i], px[i + 1], px[i + 2]]; };
check('the README cube draws red in the centre, black in the corner', pix(W >> 1, H >> 1)[0] === 255 && pix(2, 2)[0] === 0);
L.translate(0, 0, 0);
const c = L.project([1, 1, 1]);
check('project() agrees with where the GPU drew a cube corner', c[0] > 0 && c[0] < W && pix(Math.round(c[0]) - 2 * Math.sign(c[0] - W / 2), Math.round(c[1]) - 2 * Math.sign(c[1] - H / 2))[0] === 255,
  `corner at ${c[0].toFixed(1)},${c[1].toFixed(1)}`);

gl.clear(gl.COLOR_BUFFER_BIT);
L.matrixMode(PROJECTION).loadIdentity().ortho(0, W, 0, H, -1, 1);
L.matrixMode(MODELVIEW).loadIdentity();
L.begin(gl.TRIANGLES).color(0, 1, 0).vertex(10, 10).vertex(W - 10, 10).color(0, 0, 1).vertex(W / 2, H - 10).end();
px = readPixels(gl, W, H);
const mid = pix(W >> 1, H >> 1);
check('immediate mode: begin/color/vertex/end draws a triangle with interpolated colour', mid[1] > 40 && mid[2] > 40 && pix(3, 3)[1] === 0, `${mid}`);
threw = false; try { L.vertex(0, 0); } catch { threw = true; }
check('vertex() outside begin/end throws', threw);

const nm = L.Shader('varying vec3 n; void main() { n = gl_NormalMatrix * gl_Normal; gl_Position = ftransform(); }', 'varying vec3 n; void main() { gl_FragColor = vec4(n * 0.5 + 0.5, 1.0); }');
check('only the built-ins a shader uses are tracked', nm.usedBuiltins.has('gl_NormalMatrix') && !nm.usedBuiltins.has('gl_ProjectionMatrix'));
L.matrixMode(MODELVIEW).loadIdentity().scale(1, 3, 1);
const N = M.normal3(L.modelviewMatrix);
check('normal matrix undoes non-uniform scale (inverse transpose)', Math.abs(N[4] - 1 / 3) < 1e-6 && Math.abs(N[0] - 1) < 1e-6);

const t = scene(5, 4);
check('recursive tree leaves the matrix stack empty', t.stackLeft === 0 && t.maxStack >= 4, `segments ${t.segments}, max depth ${t.maxStack}`);
checkGL(gl, 'selftest');
console.log(`${fails.length} failed`);
process.exit(fails.length ? 1 : 0);
