#!/usr/bin/env node
// Wrap a ShaderToy-style `mainImage` shader (this skill's portable subset) for two desktop live-coding hosts:
//
//   node port-host.mjs effect.frag --to glslviewer --out effect.gv.frag   # glslViewer (u_* uniforms)
//   node port-host.mjs effect.frag --to kodelife   --out effect.kl.fs     # KodeLife (#version 150)
//
// glslViewer: GLSL 1.20-style source with the u_* uniforms from its wiki (u_time, u_delta, u_frame,
//   u_resolution, u_mouse). If the effect reads iChannel0 as its own previous frame (feedback, like this
//   skill's examples/feedback/bufA.frag), it becomes a DOUBLE_BUFFER_0 pass reading u_doubleBuffer0,
//   and the main pass shows that buffer. Run: glslViewer effect.gv.frag  (or render it headlessly with
//   scripts/glslviewer-render.mjs here).
// KodeLife: a `#version 150` fragment with `out vec4 fragColor` and parameters named time, resolution
//   and prevFrame, the names used in published KodeLife sketches. In KodeLife these are parameters you
//   add or rename in the panel (Clock/Time, Frame Resolution, Frame Previous Frame); match the names.
//   iMouse reads as 0 and iFrame is approximated from time at 60 fps (first frame = 0 for feedback clears).
import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 ? args[i + 1] : d; };
if (!args.length || args[0].startsWith('-') || !['glslviewer', 'kodelife'].includes(opt('to'))) {
  console.log('usage: node port-host.mjs effect.frag --to glslviewer|kodelife [--out file]'); process.exit(1);
}
const file = path.resolve(args[0]);
const to = opt('to');
let src = fs.readFileSync(file, 'utf8').replace(/^\s*precision\s+\w+\s+float\s*;\s*$/gm, '');
const code = src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
if (!/void\s+mainImage\s*\(/.test(code)) { console.error('needs void mainImage(out vec4, in vec2)'); process.exit(2); }
if (/\biChannel[1-3]\b/.test(code)) { console.error('only iChannel0 (self-feedback) is mapped'); process.exit(2); }
const feedback = /\biChannel0\b/.test(code);
const name = path.basename(file);

let outSrc;
if (to === 'glslviewer') {
  outSrc = `// ${name} wrapped for glslViewer by port-host.mjs. Run: glslViewer <this file>
#ifdef GL_ES
precision highp float;
#endif
uniform float u_time;
uniform float u_delta;
uniform int u_frame;
uniform vec2 u_resolution;
uniform vec2 u_mouse;
${feedback ? 'uniform sampler2D u_doubleBuffer0;   // declaring it makes glslViewer add a DOUBLE_BUFFER_0 pass\n' : ''}#define iTime u_time
#define iTimeDelta u_delta
#define iFrame u_frame
#define iResolution vec3(u_resolution, 1.0)
#define iMouse vec4(u_mouse, 0.0, 0.0)
${feedback ? '#define iChannel0 u_doubleBuffer0\n' : ''}#define texture texture2D

${src.trim()}

void main() {
${feedback ? `#if defined(DOUBLE_BUFFER_0)
  vec4 c = vec4(0.0, 0.0, 0.0, 1.0);
  mainImage(c, gl_FragCoord.xy);
  gl_FragColor = c;                       // this pass's output becomes u_doubleBuffer0 next frame
#else
  gl_FragColor = vec4(texture2D(u_doubleBuffer0, gl_FragCoord.xy / u_resolution).rgb, 1.0);
#endif` : `  vec4 c = vec4(0.0, 0.0, 0.0, 1.0);
  mainImage(c, gl_FragCoord.xy);
  gl_FragColor = vec4(c.rgb, 1.0);`}
}
`;
} else {
  outSrc = `#version 150
// ${name} wrapped for KodeLife by port-host.mjs. Parameter names must match the project's panel.
uniform float time;
uniform vec2 resolution;
${feedback ? 'uniform sampler2D prevFrame;            // Frame > Previous Frame\n' : ''}out vec4 fragColor;
#define iTime time
#define iTimeDelta (1.0 / 60.0)
#define iFrame int(time * 60.0)          // approximate: KodeLife frame number parameter not mapped
#define iResolution vec3(resolution, 1.0)
#define iMouse vec4(0.0)
${feedback ? '#define iChannel0 prevFrame\n' : ''}#define texture2D texture

${src.trim()}

void main() {
  vec4 c = vec4(0.0, 0.0, 0.0, 1.0);
  mainImage(c, gl_FragCoord.xy);
  fragColor = vec4(c.rgb, 1.0);
}
`;
}
const out = opt('out', null);
if (out) { fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true }); fs.writeFileSync(out, outSrc); console.log(`${to}: ${name} -> ${out}${feedback ? ' (feedback mapped)' : ''}`); }
else process.stdout.write(outSrc);
