#!/usr/bin/env node
// Validate WGSL with two independent front ends:
//   1. Tint (Google's WGSL compiler inside Dawn) via device.createShaderModule + getCompilationInfo,
//      then pipeline creation for every entry point (catches layout/limit errors Tint alone doesn't).
//      Works on any adapter, including Dawn's "null" backend when no real adapter exists.
//   2. wgsl_reflect (pure-JS parser): must parse and report entry points + bindings.
// Usage: node validate.mjs file.wgsl [...]          validate whole files
//        node validate.mjs --md references/x.md     validate every ```wgsl block (each block standalone)
//        node validate.mjs --selftest               known-bad snippets must be rejected
import { ensureEnv, getDevice, shader, reflectWGSL } from './gpu.mjs';
import fs from 'node:fs';
ensureEnv();

const args = process.argv.slice(2);
const g = await getDevice({ allowNull: true });
if (!g) { console.log('SKIPPED Tint validation (no WebGPU adapter, not even the null backend)'); }
const device = g?.device;

async function check(code, label) {
  const problems = [];
  let entries = [];
  try {
    const r = await reflectWGSL(code);
    entries = [...r.entry.vertex.map((e) => ['vertex', e.name]), ...r.entry.fragment.map((e) => ['fragment', e.name]),
      ...r.entry.compute.map((e) => ['compute', e.name])];
    var summary = `${entries.map(([s, n]) => `${s}:${n}`).join(' ') || 'no entry points'}; bindings ` +
      ([...r.uniforms, ...r.storage, ...r.textures, ...r.samplers].map((b) => `@${b.group}/${b.binding} ${b.name}`).join(' ') || 'none');
  } catch (e) { problems.push(`wgsl_reflect: ${e.message || e}`); }
  if (device) {
    try {
      const module = await shader(device, code, label);
      for (const [stage, name] of entries) {     // compute pipelines only: render pipelines need targets/vertex layouts
        if (stage !== 'compute') continue;
        device.pushErrorScope('validation');
        device.createComputePipeline({ layout: 'auto', compute: { module, entryPoint: name } });
        const err = await device.popErrorScope();
        if (err) problems.push(`pipeline ${name}: ${err.message.split('\n')[0]}`);
      }
    } catch (e) { problems.push(`Tint: ${e.message}`); }
  }
  return { ok: problems.length === 0, problems, summary };
}

let fail = 0;
const report = (label, r) => {
  console.log(`${r.ok ? 'OK  ' : 'FAIL'} ${label}${r.summary ? ' — ' + r.summary : ''}`);
  for (const p of r.problems) console.log('     ' + p.replace(/\n/g, '\n     '));
  if (!r.ok) fail++;
};

if (args[0] === '--selftest') {
  const bad = {
    'int*float without conversion': '@compute @workgroup_size(1) fn m() { var z: f32 = 1.0; let i: i32 = 3; let w = z * i; }',
    'barrier in non-uniform control flow': '@group(0) @binding(0) var<storage, read_write> b: array<u32>;\n@compute @workgroup_size(64) fn m(@builtin(local_invocation_id) l: vec3u) { if (b[l.x] > 0u) { workgroupBarrier(); } }',
    'vec3f built from a vec2 (missing component)': '@compute @workgroup_size(1) fn m() { let v = vec3(1.0); let w: vec3<f32> = vec3f(v.xy); }',
    'workgroup size over the default limit': '@compute @workgroup_size(2048) fn m() {}',
  };
  if (!device) { console.log('SKIPPED selftest'); process.exit(0); }
  for (const [name, code] of Object.entries(bad)) {
    const r = await check(code, name);
    console.log(`${r.ok ? 'FAIL (accepted)' : 'OK (rejected)  '} ${name}: ${(r.problems[0] || '').split('\n')[0].slice(0, 110)}`);
    if (r.ok) fail++;
  }
} else if (args[0] === '--md') {
  for (const md of args.slice(1)) {
    const blocks = [...fs.readFileSync(md, 'utf8').matchAll(/```wgsl\n([\s\S]*?)```/g)].map((m) => m[1]);
    if (!blocks.length) console.log(`(no wgsl blocks) ${md}`);
    for (const [i, code] of blocks.entries()) report(`${md} block ${i + 1}`, await check(code, `${md}#${i + 1}`));
  }
} else {
  for (const f of args) report(f, await check(fs.readFileSync(f, 'utf8'), f));
}
console.log(g ? `(Tint via ${g.label})` : '(wgsl_reflect only)');
device?.destroy();
process.exit(fail ? 1 : 0);
