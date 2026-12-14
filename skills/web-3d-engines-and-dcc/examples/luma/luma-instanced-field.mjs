// luma.gl v10 (engine `Model` + core `Device`) rendered headlessly through WebGPU in Node.
// 4000 instanced discs on a phyllotaxis spiral; one per-instance buffer (center, size, hue) described
// by a bufferLayout, a WGSL shader, and a uniform block (`app.time`, `app.spin`) fed by shaderInputs.
// The swirl is a time-dependent rotation that is stronger near the centre.
//
// Checks (exit 1 on failure, exit 4 = SKIPPED when no WebGPU adapter exists):
//   1. smoke: a one-triangle Model whose colour comes from a uniform; centre pixel = that colour, corner = clear
//   2. same `time` twice gives identical pixels; time 0 vs 1.5 differs on > 5% of pixels
//   3. corner pixel = clear colour; disc coverage inside an expected band
//   4. model.setInstanceCount(N/2) draws fewer pixels than N instances
// Usage: node luma-instanced-field.mjs [--out-dir dir] [--size 720]
// In a browser you would use `luma.createDevice({ adapters: [webgpuAdapter, webgl2Adapter], createCanvasContext: true })`
// and an AnimationLoopTemplate; that path is not run here (see SKILL.md, Verification status).
import { ensureEnv, getDevice, readTextureRGBA8, writePNG, opt, load } from '../../scripts/webgpu-node.mjs';
ensureEnv();

const outDir = opt('out-dir', '.');
const S = Number(opt('size', '720'));
const g = await getDevice();
if (!g) { console.log('SKIPPED luma.gl (no WebGPU adapter)'); process.exit(4); }
console.log('adapter', g.label);

// luma's WebGPU device asks navigator.gpu for the preferred canvas format; Node has no navigator.gpu,
// so point it at the Dawn instance we already created. Then wrap our GPUDevice in a luma Device.
Object.defineProperty(globalThis.navigator, 'gpu', { value: g.gpu, configurable: true });
const { webgpuAdapter } = await load('@luma.gl/core/webgpu');
const { Model } = await load('@luma.gl/engine');
const device = await webgpuAdapter.attach(g.device);

const CLEAR = [0.06, 0.07, 0.09, 1];
const usage = 0x10 | 0x01 | 0x04;   // RENDER_ATTACHMENT | COPY_SRC | TEXTURE_BINDING
const target = (w, h) => {
  const tex = device.createTexture({ format: 'rgba8unorm', width: w, height: h, usage });
  return { tex, fb: device.createFramebuffer({ width: w, height: h, colorAttachments: [tex] }), w, h };
};
const render = async (t, model) => {
  const pass = device.beginRenderPass({ framebuffer: t.fb, clearColor: CLEAR });
  model.draw(pass); pass.end(); device.submit();
  return readTextureRGBA8(g.device, t.tex.handle, t.w, t.h);
};
const px = (img, w, x, y) => [...img.subarray((y * w + x) * 4, (y * w + x) * 4 + 4)];
const near = (a, b, tol = 2) => a.every((v, i) => Math.abs(v - b[i]) <= tol);
const clear8 = CLEAR.map((c) => Math.round(c * 255));
let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };
const fmt = 'rgba8unorm';

// ---- 1. smoke test: uniform-coloured triangle
{
  const tint = { name: 'tint', uniformTypes: { color: 'vec4<f32>' } };
  const tri = new Model(device, {
    source: /* wgsl */`
      struct TintUniforms { color : vec4<f32> };
      @group(0) @binding(0) var<uniform> tint : TintUniforms;
      @vertex fn vertexMain(@builtin(vertex_index) i : u32) -> @builtin(position) vec4<f32> {
        var p = array<vec2<f32>, 3>(vec2(0.0, 0.7), vec2(-0.7, -0.6), vec2(0.7, -0.6));
        return vec4<f32>(p[i], 0.0, 1.0);
      }
      @fragment fn fragmentMain() -> @location(0) vec4<f32> { return tint.color; }`,
    modules: [tint], vertexCount: 3, topology: 'triangle-list',
    colorAttachmentFormats: [fmt], depthStencilAttachmentFormat: undefined,
  });
  tri.shaderInputs.setProps({ tint: { color: [0.9, 0.4, 0.3, 1] } });
  const t = target(256, 256);
  const img = await render(t, tri);
  check(near(px(img, 256, 128, 128), [230, 102, 77, 255]), `triangle centre ${px(img, 256, 128, 128)} = uniform colour`);
  check(near(px(img, 256, 2, 2), clear8), `triangle corner ${px(img, 256, 2, 2)} = clear colour`);
  tri.destroy();
}

// ---- 2-4. instanced phyllotaxis field
const N = 4000;
const inst = new Float32Array(N * 4);                        // x, y, size, hue (16-byte stride)
for (let i = 0; i < N; i++) {
  const a = i * 137.50776 * Math.PI / 180, r = 0.9 * Math.sqrt(i / N);
  inst.set([r * Math.cos(a), r * Math.sin(a), 0.006 + 0.018 * Math.sqrt(i / N), (i / N) * 0.6 + 0.5], i * 4);
}
const instances = device.createBuffer({ data: inst });
const app = { name: 'app', uniformTypes: { time: 'f32', spin: 'f32' } };   // a shader module that only carries uniforms
const source = /* wgsl */`
struct AppUniforms { time : f32, spin : f32 };
@group(0) @binding(0) var<uniform> app : AppUniforms;
struct VOut { @builtin(position) pos : vec4<f32>, @location(0) uv : vec2<f32>, @location(1) hue : f32 };

@vertex fn vertexMain(@builtin(vertex_index) v : u32,
                      @location(0) center : vec2<f32>, @location(1) size : f32, @location(2) hue : f32) -> VOut {
  var corners = array<vec2<f32>, 6>(vec2(-1., -1.), vec2(1., -1.), vec2(1., 1.), vec2(-1., -1.), vec2(1., 1.), vec2(-1., 1.));
  let c = corners[v];
  let a = app.time * app.spin * (1.0 - length(center));      // inner rings turn further: a swirl
  let p = vec2(center.x * cos(a) - center.y * sin(a), center.x * sin(a) + center.y * cos(a));
  var o : VOut;
  o.pos = vec4(p + c * size, 0.0, 1.0); o.uv = c; o.hue = hue;
  return o;
}
fn hsv(h : f32, s : f32, v : f32) -> vec3<f32> {
  let rgb = clamp(abs(fract(vec3(h) + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0, vec3(0.0), vec3(1.0));
  return v * mix(vec3(1.0), rgb, s);
}
@fragment fn fragmentMain(i : VOut) -> @location(0) vec4<f32> {
  let d = length(i.uv);
  if (d > 1.0) { discard; }
  return vec4(hsv(fract(i.hue), 0.55, 0.95) * (1.0 - 0.35 * d * d), 1.0);
}`;
const field = new Model(device, {
  source, modules: [app], vertexCount: 6, instanceCount: N, topology: 'triangle-list',
  // attribute entries use `attribute:` (the type in buffer-layout.d.ts), not `name:`
  bufferLayout: [{ name: 'instances', stepMode: 'instance', byteStride: 16, attributes: [
    { attribute: 'center', format: 'float32x2', byteOffset: 0 },
    { attribute: 'size', format: 'float32', byteOffset: 8 },
    { attribute: 'hue', format: 'float32', byteOffset: 12 }] }],
  attributes: { instances },
  colorAttachmentFormats: [fmt], depthStencilAttachmentFormat: undefined,
});
const t = target(S, S);
const frame = async (time) => { field.shaderInputs.setProps({ app: { time, spin: 1.2 } }); return render(t, field); };
const coverage = (img) => { let n = 0; for (let i = 0; i < img.length; i += 4) if (!near(img.subarray(i, i + 4), clear8, 1)) n++; return n / (img.length / 4); };

const a0 = await frame(0), a0b = await frame(0), a1 = await frame(1.5);
writePNG(`${outDir}/luma-field-t0.png`, S, S, a0);
writePNG(`${outDir}/luma-field-t1.5.png`, S, S, a1);
check(Buffer.compare(Buffer.from(a0), Buffer.from(a0b)) === 0, 'time 0 rendered twice: identical pixels');
let diff = 0; for (let i = 0; i < a0.length; i += 4) if (!near(a0.subarray(i, i + 4), a1.subarray(i, i + 4), 3)) diff++;
check(diff / (S * S) > 0.05, `time 0 vs 1.5 differ on ${(100 * diff / (S * S)).toFixed(1)}% of pixels (> 5%)`);
check(near(px(a0, S, 3, 3), clear8), `field corner ${px(a0, S, 3, 3)} = clear colour`);
const cov = coverage(a0);
check(cov > 0.35 && cov < 0.7, `disc coverage ${(100 * cov).toFixed(1)}% (expected 35-70%)`);
field.setInstanceCount(N / 2);
const half = coverage(await frame(0));
check(half < cov * 0.8, `setInstanceCount(${N / 2}) coverage ${(100 * half).toFixed(1)}% < 80% of full`);
console.log(fail ? 'luma.gl: FAILED' : 'luma.gl: all checks passed');
process.exit(fail);
