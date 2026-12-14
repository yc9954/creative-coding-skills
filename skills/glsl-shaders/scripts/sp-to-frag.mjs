#!/usr/bin/env node
// Shader Park sculpt code -> GLSL. Compiles a Shader Park sculpture (the JS dialect used on shaderpark.com)
// with shader-park-core's sculptToGLSL / sculptToFullGLSLSource, then ports the generated GLSL ES 3.00
// fragment shader to a ShaderToy-style mainImage() that compiles as GLSL ES 1.00 and 3.00, so render.mjs
// (headless-gl, WebGL1), validate.sh and ShaderToy itself can run it.
// Usage:
//   node sp-to-frag.mjs sculpture.sp.js --out port.frag [--es300 generated.frag] [--bg r,g,b]
//   --es300  also write Shader Park's own GLSL ES 3.00 output unchanged (to check it with glslangValidator)
//   --bg     replace the miss branch's `discard` with this background colour (0..1 floats); without it,
//            missed pixels are discarded exactly as Shader Park does and show whatever the host clears to
// The port (what changes and why):
//   #version 300 es / out vec4 pc_fragColor   -> mainImage(out vec4 fragColor, ...), pc_fragColor -> fragColor
//   in vec3 sculptureCenter (vertex varying)  -> const vec3(0.0)   (Shader Park's minimal renderer sets 0.0)
//   uniform time / resolution                 -> #define to iTime / iResolution.xy
//   uniform mouse, opacity, _scale, stepSize and every input() slider -> const at its default value
//   round() is ES 3.00 only                   -> shim added for ES 1.00 when the sculpture uses it
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
const args = process.argv.slice(2);
if (!args.length || args[0].startsWith('-')) {
  console.log('usage: node sp-to-frag.mjs sculpture.sp.js --out port.frag [--es300 generated.frag] [--bg r,g,b]');
  process.exit(1);
}
const opt = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 ? args[i + 1] : d; };
const file = path.resolve(args[0]);
const out = path.resolve(opt('out', file.replace(/(\.sp)?\.js$/, '') + '.frag'));
const es300 = opt('es300', null);
const bg = opt('bg', null);

// shader-park-core prints its version on import; keep stdout for our own report
const log = console.log; console.log = () => {};
const sp = await import(require.resolve('shader-park-core'));
console.log = log;

const sculpt = fs.readFileSync(file, 'utf8');
const gen = sp.sculptToGLSL(sculpt);              // { uniforms, geoGLSL, colorGLSL, maxIterations, ... }
if (gen.error) { console.error('Shader Park compile error: ' + gen.error); process.exit(2); }
const full = sp.sculptToFullGLSLSource(sculpt);   // header + PBR + uniforms + starter + sculpture + footer
if (es300) { fs.mkdirSync(path.dirname(path.resolve(es300)), { recursive: true }); fs.writeFileSync(es300, full); }

const fail = (m) => { console.error('port: ' + m); process.exit(3); };
let s = full;
const sub = (from, to, what) => { if (!s.includes(from)) fail('expected ' + what + ' in Shader Park output'); s = s.replace(from, to); };
sub('#version 300 es\n', '', '#version 300 es');
s = s.replace(/^\s*precision\s+\w+\s+float\s*;\s*$/m, '');            // the host adds its own precision line
sub('uniform mat4 projectionMatrix;\n', '', 'projectionMatrix');      // declared, never read
sub('in vec3 sculptureCenter;', 'const vec3 sculptureCenter = vec3(0.0);', 'sculptureCenter varying');
sub('out vec4 pc_fragColor;', '#define pc_fragColor fragColor', 'pc_fragColor output');
const lit = (v) => Array.isArray(v) ? `vec${v.length}(${v.map((x) => Number(x).toFixed(6)).join(', ')})` : Number(v).toFixed(6);
const frozen = [];
for (const u of gen.uniforms) {
  const decl = new RegExp(`^uniform\\s+${u.type}\\s+${u.name}\\s*;`, 'm');
  if (!decl.test(s)) fail(`uniform ${u.type} ${u.name} not found`);
  let rep;
  if (u.name === 'time') rep = '#define time iTime';
  else if (u.name === 'resolution') rep = '#define resolution iResolution.xy';
  else { rep = `const ${u.type} ${u.name} = ${lit(u.value)};`; frozen.push(`${u.name}=${JSON.stringify(u.value)}`); }
  s = s.replace(decl, rep);
}
if (/\bround\s*\(/.test(gen.geoGLSL + gen.colorGLSL)) {
  s = s.replace('#define pc_fragColor fragColor', '#define pc_fragColor fragColor\n#if __VERSION__ < 300\n' +
    'float round(float x){return floor(x+0.5);}\nvec2 round(vec2 x){return floor(x+0.5);}\n' +
    'vec3 round(vec3 x){return floor(x+0.5);}\nvec4 round(vec4 x){return floor(x+0.5);}\n#endif');
}
const mains = s.match(/void\s+main\s*\(\s*\)/g) || [];
if (mains.length !== 1) fail('expected exactly one main() in the footer, found ' + mains.length);
s = s.replace(/void\s+main\s*\(\s*\)/, 'void mainImage(out vec4 fragColor, in vec2 fragCoord)');
if (bg) {
  const c = bg.split(',').map(Number);
  if (c.length !== 3 || c.some((x) => !(x >= 0 && x <= 1))) fail('--bg needs r,g,b in 0..1');
  const n = (s.match(/\bdiscard\s*;/g) || []).length;
  if (n !== 1) fail('expected one discard in the footer, found ' + n);
  s = s.replace(/\bdiscard\s*;/, `fragColor = vec4(${c.map((x) => x.toFixed(4)).join(', ')}, 1.0); return;`);
}
if (/^\s*uniform\s/m.test(s.replace(/\/\/.*$/gm, ''))) fail('a uniform is left after the port');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, `// Generated by scripts/sp-to-frag.mjs from ${path.basename(file)} (shader-park-core). Do not edit.\n` + s);
log(`sp-to-frag: ${path.basename(file)} -> ${out} ` +
  `(maxIterations ${gen.maxIterations}, stepSize ${gen.stepSizeConstant}, uniforms ${gen.uniforms.map((u) => u.name).join(',')}; ` +
  `frozen ${frozen.join(' ')}${bg ? '; background ' + bg : ''})`);
