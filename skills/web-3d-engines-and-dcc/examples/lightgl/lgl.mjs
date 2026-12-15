// lgl.mjs - our own small engine on lightgl.js's model (Evan Wallace's lightgl.js, MIT, 2011), written
// from its README and source docs, not copied. lightgl.js is not on npm (the npm "lightgl.js" is an
// unrelated fork), so instead of vendoring it this module rebuilds its three ideas on plain WebGL1:
//   1. OpenGL's fixed-function matrix stack: matrixMode(MODELVIEW|PROJECTION), loadIdentity,
//      pushMatrix/popMatrix, translate, rotate(degrees, x, y, z), scale, perspective, ortho, lookAt
//   2. GLSL "built-ins" put back: shaders may use gl_Vertex, gl_Normal, gl_TexCoord, gl_Color,
//      gl_ModelViewMatrix, gl_ProjectionMatrix, gl_ModelViewProjectionMatrix, gl_NormalMatrix and
//      ftransform(). Names starting with gl_ are reserved in GLSL ES, so the shader text is rewritten
//      to an LGL_ prefix and the matrices are filled from the stack on every draw.
//   3. Immediate mode: begin(mode), color(), texCoord(), normal(), vertex() ... end()
// plus Mesh.plane / cube / sphere and Shader.uniforms({...}).draw(mesh) chaining.
// Matrices are column-major Float32Array(16), as WebGL expects.

export const MODELVIEW = 0x1700, PROJECTION = 0x1701;

// ---- 4x4 matrices -----------------------------------------------------------------------------
export const M = {
  identity: () => { const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; },
  mul(a, b) { // a * b
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
      let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s;
    }
    return o;
  },
  translate: (x, y, z) => { const m = M.identity(); m[12] = x; m[13] = y; m[14] = z; return m; },
  scale: (x, y, z) => { const m = M.identity(); m[0] = x; m[5] = y; m[10] = z; return m; },
  rotate(deg, x, y, z) {
    const l = Math.hypot(x, y, z); if (!l) return M.identity();
    x /= l; y /= l; z /= l;
    const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), t = 1 - c, m = M.identity();
    m[0] = x * x * t + c;     m[4] = x * y * t - z * s; m[8] = x * z * t + y * s;
    m[1] = y * x * t + z * s; m[5] = y * y * t + c;     m[9] = y * z * t - x * s;
    m[2] = z * x * t - y * s; m[6] = z * y * t + x * s; m[10] = z * z * t + c;
    return m;
  },
  perspective(fovDeg, aspect, near, far) {
    const f = 1 / Math.tan(fovDeg * Math.PI / 360), m = new Float32Array(16);
    m[0] = f / aspect; m[5] = f; m[10] = (far + near) / (near - far); m[11] = -1; m[14] = 2 * far * near / (near - far);
    return m;
  },
  ortho(l, r, b, t, n, f) {
    const m = M.identity();
    m[0] = 2 / (r - l); m[5] = 2 / (t - b); m[10] = -2 / (f - n);
    m[12] = -(r + l) / (r - l); m[13] = -(t + b) / (t - b); m[14] = -(f + n) / (f - n);
    return m;
  },
  lookAt(ex, ey, ez, cx, cy, cz, ux, uy, uz) {
    let fx = cx - ex, fy = cy - ey, fz = cz - ez; const fl = Math.hypot(fx, fy, fz); fx /= fl; fy /= fl; fz /= fl;
    let sx = fy * uz - fz * uy, sy = fz * ux - fx * uz, sz = fx * uy - fy * ux; const sl = Math.hypot(sx, sy, sz); sx /= sl; sy /= sl; sz /= sl;
    const vx = sy * fz - sz * fy, vy = sz * fx - sx * fz, vz = sx * fy - sy * fx, m = M.identity();
    m[0] = sx; m[4] = sy; m[8] = sz; m[1] = vx; m[5] = vy; m[9] = vz; m[2] = -fx; m[6] = -fy; m[10] = -fz;
    m[12] = -(sx * ex + sy * ey + sz * ez); m[13] = -(vx * ex + vy * ey + vz * ez); m[14] = fx * ex + fy * ey + fz * ez;
    return m;
  },
  invert(m) { // general 4x4 inverse (cofactors)
    const i = new Float32Array(16), a = m;
    i[0] = a[5]*a[10]*a[15]-a[5]*a[11]*a[14]-a[9]*a[6]*a[15]+a[9]*a[7]*a[14]+a[13]*a[6]*a[11]-a[13]*a[7]*a[10];
    i[4] = -a[4]*a[10]*a[15]+a[4]*a[11]*a[14]+a[8]*a[6]*a[15]-a[8]*a[7]*a[14]-a[12]*a[6]*a[11]+a[12]*a[7]*a[10];
    i[8] = a[4]*a[9]*a[15]-a[4]*a[11]*a[13]-a[8]*a[5]*a[15]+a[8]*a[7]*a[13]+a[12]*a[5]*a[11]-a[12]*a[7]*a[9];
    i[12] = -a[4]*a[9]*a[14]+a[4]*a[10]*a[13]+a[8]*a[5]*a[14]-a[8]*a[6]*a[13]-a[12]*a[5]*a[10]+a[12]*a[6]*a[9];
    i[1] = -a[1]*a[10]*a[15]+a[1]*a[11]*a[14]+a[9]*a[2]*a[15]-a[9]*a[3]*a[14]-a[13]*a[2]*a[11]+a[13]*a[3]*a[10];
    i[5] = a[0]*a[10]*a[15]-a[0]*a[11]*a[14]-a[8]*a[2]*a[15]+a[8]*a[3]*a[14]+a[12]*a[2]*a[11]-a[12]*a[3]*a[10];
    i[9] = -a[0]*a[9]*a[15]+a[0]*a[11]*a[13]+a[8]*a[1]*a[15]-a[8]*a[3]*a[13]-a[12]*a[1]*a[11]+a[12]*a[3]*a[9];
    i[13] = a[0]*a[9]*a[14]-a[0]*a[10]*a[13]-a[8]*a[1]*a[14]+a[8]*a[2]*a[13]+a[12]*a[1]*a[10]-a[12]*a[2]*a[9];
    i[2] = a[1]*a[6]*a[15]-a[1]*a[7]*a[14]-a[5]*a[2]*a[15]+a[5]*a[3]*a[14]+a[13]*a[2]*a[7]-a[13]*a[3]*a[6];
    i[6] = -a[0]*a[6]*a[15]+a[0]*a[7]*a[14]+a[4]*a[2]*a[15]-a[4]*a[3]*a[14]-a[12]*a[2]*a[7]+a[12]*a[3]*a[6];
    i[10] = a[0]*a[5]*a[15]-a[0]*a[7]*a[13]-a[4]*a[1]*a[15]+a[4]*a[3]*a[13]+a[12]*a[1]*a[7]-a[12]*a[3]*a[5];
    i[14] = -a[0]*a[5]*a[14]+a[0]*a[6]*a[13]+a[4]*a[1]*a[14]-a[4]*a[2]*a[13]-a[12]*a[1]*a[6]+a[12]*a[2]*a[5];
    i[3] = -a[1]*a[6]*a[11]+a[1]*a[7]*a[10]+a[5]*a[2]*a[11]-a[5]*a[3]*a[10]-a[9]*a[2]*a[7]+a[9]*a[3]*a[6];
    i[7] = a[0]*a[6]*a[11]-a[0]*a[7]*a[10]-a[4]*a[2]*a[11]+a[4]*a[3]*a[10]+a[8]*a[2]*a[7]-a[8]*a[3]*a[6];
    i[11] = -a[0]*a[5]*a[11]+a[0]*a[7]*a[9]+a[4]*a[1]*a[11]-a[4]*a[3]*a[9]-a[8]*a[1]*a[7]+a[8]*a[3]*a[5];
    i[15] = a[0]*a[5]*a[10]-a[0]*a[6]*a[9]-a[4]*a[1]*a[10]+a[4]*a[2]*a[9]+a[8]*a[1]*a[6]-a[8]*a[2]*a[5];
    const det = a[0] * i[0] + a[1] * i[4] + a[2] * i[8] + a[3] * i[12];
    if (!det) throw new Error('matrix not invertible');
    for (let k = 0; k < 16; k++) i[k] /= det;
    return i;
  },
  apply(m, [x, y, z, w = 1]) {
    return [0, 1, 2, 3].map((r) => m[r] * x + m[4 + r] * y + m[8 + r] * z + m[12 + r] * w);
  },
  normal3(mv) { // transpose(inverse(mat3(mv))) as a mat3 Float32Array(9)
    const i = M.invert(mv);
    return new Float32Array([i[0], i[4], i[8], i[1], i[5], i[9], i[2], i[6], i[10]]);
  },
};

// ---- meshes -----------------------------------------------------------------------------------
export class Mesh {
  constructor() { this.vertices = []; this.normals = []; this.coords = []; this.colors = []; this.triangles = []; this._buf = null; }
  static plane(detail = 1) { // in the xy plane, -1..1, facing +z
    const m = new Mesh();
    for (let y = 0; y <= detail; y++) for (let x = 0; x <= detail; x++) {
      const u = x / detail, v = y / detail;
      m.vertices.push([2 * u - 1, 2 * v - 1, 0]); m.normals.push([0, 0, 1]); m.coords.push([u, v]);
      if (x < detail && y < detail) { const i = y * (detail + 1) + x; m.triangles.push([i, i + 1, i + detail + 1], [i + detail + 1, i + 1, i + detail + 2]); }
    }
    return m;
  }
  static cube() { // -1..1, flat normals, 24 vertices
    const m = new Mesh();
    const faces = [[0, -1], [0, 1], [1, -1], [1, 1], [2, -1], [2, 1]];
    for (const [axis, sign] of faces) {
      const n = [0, 0, 0]; n[axis] = sign;
      const u = (axis + 1) % 3, w = (axis + 2) % 3, base = m.vertices.length;
      for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
        const p = [0, 0, 0]; p[axis] = sign; p[u] = a; p[w] = b * sign; // flip winding with the sign
        m.vertices.push(p); m.normals.push(n.slice()); m.coords.push([(a + 1) / 2, (b + 1) / 2]);
      }
      m.triangles.push([base, base + 1, base + 2], [base + 2, base + 1, base + 3]);
    }
    return m;
  }
  static sphere(detail = 24) { // unit sphere, lat/long grid
    const m = new Mesh();
    for (let i = 0; i <= detail; i++) for (let j = 0; j <= 2 * detail; j++) {
      const th = (i / detail) * Math.PI, ph = (j / (2 * detail)) * 2 * Math.PI;
      const p = [Math.sin(th) * Math.cos(ph), Math.cos(th), Math.sin(th) * Math.sin(ph)];
      m.vertices.push(p); m.normals.push(p.slice()); m.coords.push([j / (2 * detail), 1 - i / detail]);
      if (i < detail && j < 2 * detail) { const a = i * (2 * detail + 1) + j, b = a + 2 * detail + 1; m.triangles.push([a, a + 1, b], [b, a + 1, b + 1]); }
    }
    return m;
  }
  upload(gl) {
    const mk = (arr, n) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arr.flat()), gl.STATIC_DRAW); b.n = n; return b; };
    this._buf = { LGL_Vertex: mk(this.vertices, 3), LGL_Normal: mk(this.normals, 3), LGL_TexCoord: mk(this.coords, 2) };
    if (this.colors.length) this._buf.LGL_Color = mk(this.colors, 4);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(this.triangles.flat()), gl.STATIC_DRAW);
    this._buf.index = ib; this._buf.count = this.triangles.length * 3;
    return this;
  }
}

// ---- built-in names ---------------------------------------------------------------------------
const UNIFORM_BUILTINS = ['gl_ModelViewProjectionMatrix', 'gl_ModelViewMatrix', 'gl_ProjectionMatrix', 'gl_NormalMatrix'];
const ATTRIB_BUILTINS = ['gl_Vertex', 'gl_Normal', 'gl_TexCoord', 'gl_Color'];
export function mangle(src) { // gl_X -> LGL_X for our built-ins only (gl_Position, gl_FragColor stay)
  return src.replace(/\bgl_(ModelViewProjectionMatrix|ModelViewMatrix|ProjectionMatrix|NormalMatrix|Vertex|Normal|TexCoord|Color)\b/g, 'LGL_$1');
}
const HEADER = 'uniform mat4 LGL_ModelViewProjectionMatrix; uniform mat4 LGL_ModelViewMatrix; uniform mat4 LGL_ProjectionMatrix; uniform mat3 LGL_NormalMatrix;\n';
const VHEADER = 'precision highp float;\n' + HEADER + 'attribute vec4 LGL_Vertex; attribute vec3 LGL_Normal; attribute vec2 LGL_TexCoord; attribute vec4 LGL_Color;\nvec4 ftransform() { return LGL_ModelViewProjectionMatrix * LGL_Vertex; }\n';
const FHEADER = 'precision highp float;\n' + HEADER;

// ---- the context wrapper ----------------------------------------------------------------------
export function wrap(gl) {
  const L = { gl, _mode: MODELVIEW, _mv: M.identity(), _proj: M.identity(), _stack: { [MODELVIEW]: [], [PROJECTION]: [] } };
  const cur = () => (L._mode === MODELVIEW ? '_mv' : '_proj');
  const post = (m) => { L[cur()] = M.mul(L[cur()], m); return L; };
  Object.assign(L, {
    matrixMode(m) { if (m !== MODELVIEW && m !== PROJECTION) throw new Error('matrixMode: MODELVIEW or PROJECTION'); L._mode = m; return L; },
    loadIdentity() { L[cur()] = M.identity(); return L; },
    loadMatrix(m) { L[cur()] = new Float32Array(m); return L; },
    multMatrix: (m) => post(m),
    pushMatrix() { L._stack[L._mode].push(new Float32Array(L[cur()])); return L; },
    popMatrix() { const s = L._stack[L._mode]; if (!s.length) throw new Error('popMatrix: stack empty'); L[cur()] = s.pop(); return L; },
    translate: (x, y, z) => post(M.translate(x, y, z)),
    rotate: (deg, x, y, z) => post(M.rotate(deg, x, y, z)),
    scale: (x, y, z) => post(M.scale(x, y, z ?? 1)),
    perspective: (fov, aspect, near, far) => post(M.perspective(fov, aspect, near, far)),
    ortho: (...a) => post(M.ortho(...a)),
    lookAt: (...a) => post(M.lookAt(...a)),
    project(p) { const c = M.apply(M.mul(L._proj, L._mv), p); const [W, H] = [gl.drawingBufferWidth, gl.drawingBufferHeight];
      return [(c[0] / c[3] * 0.5 + 0.5) * W, (0.5 - c[1] / c[3] * 0.5) * H, c[2] / c[3]]; },
  });

  Object.defineProperties(L, { // getters (Object.assign would copy their value once)
    modelviewMatrix: { get: () => L._mv }, projectionMatrix: { get: () => L._proj } });

  // immediate mode: collect vertices between begin/end, draw them with a built-in shader
  let imm = null, immShader = null;
  const state = { color: [1, 1, 1, 1], coord: [0, 0], normal: [0, 0, 1] };
  Object.assign(L, {
    begin(mode) { if (imm) throw new Error('begin inside begin'); imm = { mode, v: [], c: [], t: [], n: [] }; return L; },
    color(r, g, b, a = 1) { state.color = [r, g, b, a]; return L; },
    texCoord(s, t) { state.coord = [s, t]; return L; },
    normal(x, y, z) { state.normal = [x, y, z]; return L; },
    vertex(x, y, z = 0) { if (!imm) throw new Error('vertex outside begin/end'); imm.v.push([x, y, z]); imm.c.push(state.color); imm.t.push(state.coord); imm.n.push(state.normal); return L; },
    end() {
      if (!imm) throw new Error('end without begin');
      immShader ??= L.Shader('varying vec4 c; void main() { c = gl_Color; gl_PointSize = 3.0; gl_Position = ftransform(); }',
        'varying vec4 c; void main() { gl_FragColor = c; }');
      const m = new Mesh(); m.vertices = imm.v; m.colors = imm.c; m.coords = imm.t; m.normals = imm.n;
      m.triangles = []; m.upload(gl); m._buf.count = imm.v.length;
      immShader.draw(m, imm.mode, true);
      for (const k of ['LGL_Vertex', 'LGL_Normal', 'LGL_TexCoord', 'LGL_Color']) if (m._buf[k]) gl.deleteBuffer(m._buf[k]);
      gl.deleteBuffer(m._buf.index);
      imm = null; return L;
    },
  });

  L.Shader = (vsrc, fsrc) => {
    const compile = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('compile error: ' + gl.getShaderInfoLog(s) + '\n' + src); return s; };
    const prog = gl.createProgram();
    gl.attachShader(prog, compile(gl.VERTEX_SHADER, VHEADER + mangle(vsrc)));
    gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FHEADER + mangle(fsrc)));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error('link error: ' + gl.getProgramInfoLog(prog));
    const used = new Set([...UNIFORM_BUILTINS, ...ATTRIB_BUILTINS].filter((n) => (vsrc + fsrc).includes(n) || n === 'gl_Vertex' || (n === 'gl_ModelViewProjectionMatrix' && /ftransform/.test(vsrc))));
    const values = {};
    const sh = {
      program: prog, usedBuiltins: used,
      uniforms(obj) { Object.assign(values, obj); return sh; },
      draw(mesh, mode = gl.TRIANGLES, arrays = false) {
        if (!mesh._buf) mesh.upload(gl);
        gl.useProgram(prog);
        const set = (name, v) => { const loc = gl.getUniformLocation(prog, name); if (loc === null) return;
          if (typeof v === 'number') gl.uniform1f(loc, v);
          else if (v.length === 16) gl.uniformMatrix4fv(loc, false, v);
          else if (v.length === 9) gl.uniformMatrix3fv(loc, false, v);
          else gl[`uniform${v.length}fv`](loc, v); };
        // built-in matrices, computed only when the shader text mentions them (lightgl does the same)
        if (used.has('gl_ModelViewProjectionMatrix')) set('LGL_ModelViewProjectionMatrix', M.mul(L._proj, L._mv));
        if (used.has('gl_ModelViewMatrix')) set('LGL_ModelViewMatrix', L._mv);
        if (used.has('gl_ProjectionMatrix')) set('LGL_ProjectionMatrix', L._proj);
        if (used.has('gl_NormalMatrix')) set('LGL_NormalMatrix', M.normal3(L._mv));
        for (const [k, v] of Object.entries(values)) set(k, v);
        const enabled = [];
        for (const name of ['LGL_Vertex', 'LGL_Normal', 'LGL_TexCoord', 'LGL_Color']) {
          const loc = gl.getAttribLocation(prog, name), b = mesh._buf[name];
          if (loc < 0 || !b) continue;
          gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, b.n, gl.FLOAT, false, 0, 0); enabled.push(loc);
        }
        if (arrays) gl.drawArrays(mode, 0, mesh._buf.count);
        else { gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, mesh._buf.index); gl.drawElements(mode, mesh._buf.count, gl.UNSIGNED_SHORT, 0); }
        for (const loc of enabled) gl.disableVertexAttribArray(loc);
        return sh;
      },
    };
    return sh;
  };
  return L;
}
