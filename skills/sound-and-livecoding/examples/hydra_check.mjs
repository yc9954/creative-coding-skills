// Generate the GLSL that hydra-synth 1.4.0 builds for each sketch (no WebGL needed) and compile it
// with glslangValidator (GLSL ES 1.00 fragment shader), if installed. Also proves typos are caught.
// Usage: node hydra_check.mjs <depsDir> <outDir>
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process';
import { pathToFileURL } from 'url';
import { sketches } from './hydra-sketches.js';
const [DEPS, OUT] = process.argv.slice(2);
const src = path.resolve(DEPS, 'node_modules/hydra-synth/src');
const { default: Generator } = await import(pathToFileURL(path.join(src, 'generator-factory.js')).href);

let validator = null;
try { execFileSync('glslangValidator', ['--version'], { stdio: 'ignore' }); validator = 'glslangValidator'; } catch {}
const warnings = []; console.warn = (...x) => warnings.push(x.join(' '));   // hydra's out() swallows errors
let fails = 0;

function namespace() {
  const passes = [];
  const output = (name) => ({ name, precision: 'highp', render: (p) => passes.push({ name, frag: p[0].frag, uniforms: p[0].uniforms }), getTexture: () => null });
  const g = new Generator({ defaultUniforms: { time: 0, resolution: [1280, 720] }, defaultOutput: output('o0') });
  const h = { ...g.generators, passes };
  for (const o of ['o0', 'o1', 'o2', 'o3']) h[o] = output(o);
  for (const s of ['s0', 's1', 's2', 's3']) h[s] = { getTexture: () => null };
  return h;
}
const a = { fft: [0.8, 0.5, 0.3, 0.1], setBins() {}, setSmooth() {}, setCutoff() {}, setScale() {} };

const all = new Generator({ defaultOutput: { render() {} } }).glslTransforms, byType = {};
for (const [k, t] of Object.entries(all)) (byType[t.type] ??= []).push(k);
console.log(`hydra-synth defines ${Object.keys(all).length} functions:`);
for (const [t, ks] of Object.entries(byType)) console.log(`  ${t}: ${ks.join(' ')}`);
for (const [name, sketch] of Object.entries(sketches)) {
  const h = namespace(); warnings.length = 0;
  try { sketch(h, a); } catch (e) { console.log(`FAIL ${name}: ${e.message}`); fails++; continue; }
  if (warnings.length || !h.passes.length) { console.log(`FAIL ${name}: ${warnings.join('; ') || 'no output'}`); fails++; continue; }
  for (const p of h.passes) {
    const file = path.join(OUT, `hydra_${name}_${p.name}.frag`);
    fs.writeFileSync(file, '#version 100\n' + p.frag);
    // uniform values: numbers, arrays or functions (re-evaluated each frame) that must return numbers
    const bad = Object.entries(p.uniforms).filter(([, v]) => typeof v === 'function' && typeof v({ time: 1, bpm: 120 }) !== 'number' && v() !== null);
    let compiled = 'not compiled (no glslangValidator)';
    if (validator) {
      try { execFileSync(validator, ['-S', 'frag', file], { stdio: 'pipe' }); compiled = 'compiles (GLSL ES 1.00)'; }
      catch (e) { compiled = 'COMPILE ERROR ' + e.stdout; fails++; }
    }
    if (bad.length) { fails++; compiled += ` bad uniforms ${bad.map(([k]) => k)}`; }
    console.log(`${compiled.startsWith('compiles') && !bad.length ? 'ok  ' : (validator ? 'FAIL' : 'ok? ')} ${name} -> ${p.name}: ${p.frag.split('\n').length} lines, ${Object.keys(p.uniforms).length} uniforms, ${compiled}`);
  }
}
// Negative control: a misspelled function must be detected.
const h = namespace();
try { h.osc(10).kaleidoscope(4).out(h.o0); console.log('FAIL negative control: typo not detected'); fails++; }
catch (e) { console.log(`ok   negative control: typo throws "${e.message}"`); }
console.log(fails ? `${fails} HYDRA CHECKS FAILED` : 'ALL HYDRA CHECKS PASSED');
process.exit(fails ? 1 : 0);
