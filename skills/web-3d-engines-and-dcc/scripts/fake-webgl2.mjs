// A recording stand-in for a WebGL2 context, used to run picogl.js in Node where no WebGL2 exists
// (headless-gl is WebGL1 only and this environment has no browser). It draws NOTHING. It lets the
// library's own JavaScript run (program reflection, std140 uniform-buffer packing, vertex-array
// instance counts, transform-feedback binding, draw-call dispatch) and records every GL call so a
// test can assert what would reach the GPU. Shader compiling is not done here: validate GLSL with
// glslangValidator separately.
//
// Reflection: at linkProgram the attached shader sources are parsed for `uniform Block { ... }`
// and plain `uniform type name;` declarations, so getActiveUniform / getActiveUniformBlockName
// answer the way a driver would for simple shaders (no structs, no arrays of blocks).

const TYPE = {   // GLSL type -> GL enum (WebGL2 values)
  float: 0x1406, int: 0x1404, uint: 0x1405, bool: 0x8b56,
  vec2: 0x8b50, vec3: 0x8b51, vec4: 0x8b52, ivec2: 0x8b53, ivec3: 0x8b54, ivec4: 0x8b55,
  mat2: 0x8b5a, mat3: 0x8b5b, mat4: 0x8b5c,
  sampler2D: 0x8b5e, sampler3D: 0x8b5f, samplerCube: 0x8b60, sampler2DArray: 0x8dc1,
};

function reflect(src) {
  const code = src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  const blocks = [...code.matchAll(/\buniform\s+(\w+)\s*\{[^}]*\}\s*\w*\s*;/g)].map((m) => m[1]);
  const plain = code.replace(/\buniform\s+\w+\s*\{[^}]*\}\s*\w*\s*;/g, '');
  const uniforms = [...plain.matchAll(/\buniform\s+(?:(?:lowp|mediump|highp)\s+)?(\w+)\s+(\w+)\s*(?:\[(\d+)\])?\s*;/g)]
    .map((m) => ({ name: m[3] ? m[2] + '[0]' : m[2], type: TYPE[m[1]], size: m[3] ? Number(m[3]) : 1 }));
  return { blocks, uniforms };
}

/** constants: an object of GL enum names -> values (pass PicoGL itself, which carries them all). */
export function fakeWebGL2(width, height, constants) {
  const calls = [];
  let nextId = 1;
  const handle = (kind) => ({ kind, id: nextId++ });
  const shaderSrc = new Map(), attached = new Map(), info = new Map(), tfVaryings = new Map();
  const C = constants;
  const params = {
    [C.MAX_COMBINED_TEXTURE_IMAGE_UNITS]: 32, [C.MAX_UNIFORM_BUFFER_BINDINGS]: 24,
    [C.MAX_VERTEX_UNIFORM_VECTORS]: 1024, [C.MAX_FRAGMENT_UNIFORM_VECTORS]: 1024, [C.SAMPLES]: 0,
    [C.MAX_DRAW_BUFFERS]: 8, [C.MAX_COLOR_ATTACHMENTS]: 8, [C.VERSION]: 'WebGL 2.0 (recording stub)',
  };
  const impl = {
    canvas: null, drawingBufferWidth: width, drawingBufferHeight: height,
    isContextLost: () => false,
    getExtension: () => null,            // no extensions: no parallel compile, no multi-draw
    getParameter: (p) => (p in params ? params[p] : 16),
    createShader: (type) => handle(type === C.VERTEX_SHADER ? 'vs' : 'fs'),
    shaderSource: (s, src) => shaderSrc.set(s, src),
    getShaderParameter: () => true,
    createProgram: () => { const p = handle('program'); attached.set(p, []); return p; },
    attachShader: (p, s) => attached.get(p).push(s),
    transformFeedbackVaryings: (p, v) => tfVaryings.set(p, [...v]),
    linkProgram: (p) => {
      const r = attached.get(p).map((s) => reflect(shaderSrc.get(s)));
      const blocks = [...new Set(r.flatMap((x) => x.blocks))];
      const byName = new Map(); r.flatMap((x) => x.uniforms).forEach((u) => byName.set(u.name, u));
      info.set(p, { blocks, uniforms: [...byName.values()] });
    },
    getProgramParameter: (p, what) => {
      if (what === C.LINK_STATUS) return true;
      if (what === C.ACTIVE_UNIFORMS) return info.get(p).uniforms.length;
      if (what === C.ACTIVE_UNIFORM_BLOCKS) return info.get(p).blocks.length;
      return 0;
    },
    getActiveUniform: (p, i) => info.get(p).uniforms[i],
    getUniformLocation: (p, name) => ({ kind: 'location', name }),
    getActiveUniformBlockName: (p, i) => info.get(p).blocks[i],
    getUniformBlockIndex: (p, name) => info.get(p).blocks.indexOf(name),
  };
  for (const kind of ['Buffer', 'VertexArray', 'Texture', 'Framebuffer', 'Renderbuffer', 'TransformFeedback', 'Query', 'Sampler']) {
    impl['create' + kind] = () => handle(kind);
  }
  const gl = new Proxy(impl, {
    get(target, prop) {
      if (typeof prop === 'symbol') return target[prop];
      if (prop in C && typeof C[prop] === 'number') return C[prop];
      const f = target[prop];
      if (typeof f === 'function') return (...a) => { calls.push([prop, ...a]); return f(...a); };
      if (f !== undefined) return f;
      return (...a) => { calls.push([prop, ...a]); };      // any other GL call: record, return nothing
    },
  });
  // picogl.createApp checks tagName === 'CANVAS' to decide between a canvas and a context.
  const canvas = { tagName: 'CANVAS', width, height, getContext: (type) => (type === 'webgl2' ? gl : null) };
  impl.canvas = canvas;
  return { gl, canvas, calls, tfVaryings, info };
}
