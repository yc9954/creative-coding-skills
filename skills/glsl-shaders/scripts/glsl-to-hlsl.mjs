#!/usr/bin/env node
// Port a ShaderToy-style GLSL shader (mainImage, no textures) to an HLSL pixel shader for HLSL hosts:
// ShaderTool's HLSL mode, DirectX 11 apps, and the HLSL used by Unity / Unreal custom nodes.
//   node glsl-to-hlsl.mjs in.frag [--out out.hlsl] [--naive-mod] [--naive-mat] [--no-flip]
// The switches reproduce common porting mistakes (fmod for mod, mul(L, R) in GLSL's operand order, no y flip); hlsl_roundtrip.py uses them as
// negative controls.
//
// What changes, and why:
//   vecN/ivecN/bvecN/matN -> floatN/intN/boolN/floatNxN        fract -> frac, mix -> lerp, atan(y,x) -> atan2,
//   inversesqrt -> rsqrt, dFdx/dFdy -> ddx/ddy.
//   mod(x, y) -> glsl_mod(x, y): GLSL mod is x - y*floor(x/y) (sign of y); HLSL fmod keeps the sign of x,
//     so a plain rename breaks every tiling on negative coordinates.
//   matN(a,b,c,d) keeps its argument order but HLSL fills rows where GLSL fills columns, so the HLSL
//     matrix is the transpose: GLSL m*v -> mul(v, m), v*m -> mul(m, v), m1*m2 -> mul(m2, m1). HLSL `*` on
//     a matrix is component-wise, so every matrix product must become mul().
//   floatN(x) with one argument -> ((floatN)(x)): a cast splats a scalar like GLSL's constructor does.
//   Mutable globals need `static` (a bare HLSL global is a uniform); const globals become static const.
//   fragCoord: SV_Position has its origin top-left; ShaderToy's fragCoord is bottom-left, so y is flipped.
// Refused (exit 2, with the line): textures/iChannel, arrays, .stpq swizzles, GLSL-only built-ins
// (lessThan..., matrixCompMult), and matrix products the translator can't see the operands of.
import fs from 'node:fs';

const args = process.argv.slice(2);
const flag = (f) => args.includes(f);
const outIdx = args.indexOf('--out');
const inFile = args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--out');
if (!inFile) { console.error('usage: glsl-to-hlsl.mjs in.frag [--out out.hlsl]'); process.exit(64); }
let src = fs.readFileSync(inFile, 'utf8');

const refuse = (why) => { console.error(`glsl-to-hlsl: cannot port ${inFile}: ${why}`); process.exit(2); };
const lineOf = (s, i) => s.slice(0, i).split('\n').length;
for (const [re, why] of [[/\b(texture|texture2D|textureLod|texelFetch)\s*\(|\biChannel\d/, 'textures / iChannels (bind a Texture2D + SamplerState by hand)'],
  [/\b(lessThan|lessThanEqual|greaterThan|greaterThanEqual|equal|notEqual|matrixCompMult|outerProduct)\s*\(/, 'GLSL-only vector built-in'],
  [/\.(s|t|p|q){1,4}\b(?!\w)/, 'stpq swizzle'], [/\b\w+\s*\[\s*\d*\s*\]\s*\(/, 'array constructor']]) {
  const m = re.exec(src.replace(/\/\/.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, ''));
  if (m) refuse(`${why} near "${m[0]}"`);
}

// ---------- tokens ----------
const TOK = /\s+|\/\/[^\n]*|\/\*[\s\S]*?\*\/|#[^\n]*|[A-Za-z_]\w*|\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?|\*=|[-+*/=<>!&|^%]=?|&&|\|\||\+\+|--|[(){}\[\],;.?:~]/y;
function lex(s) { const t = []; TOK.lastIndex = 0; while (TOK.lastIndex < s.length) { const p = TOK.lastIndex, m = TOK.exec(s); if (!m) refuse(`unexpected character at line ${lineOf(s, p)}`); t.push(m[0]); } return t; }
const isWs = (t) => /^\s|^\/[/*]|^#/.test(t);
const isId = (t) => /^[A-Za-z_]\w*$/.test(t);
let T = lex(src);

const TYPES = { vec2: 'float2', vec3: 'float3', vec4: 'float4', ivec2: 'int2', ivec3: 'int3', ivec4: 'int4', bvec2: 'bool2', bvec3: 'bool3', bvec4: 'bool4', mat2: 'float2x2', mat3: 'float3x3', mat4: 'float4x4' };
const FUNCS = { fract: 'frac', mix: 'lerp', inversesqrt: 'rsqrt', dFdx: 'ddx', dFdy: 'ddy' };
const MAT = new Set(['mat2', 'mat3', 'mat4']);
const next = (i) => { do i++; while (i < T.length && isWs(T[i])); return i; };
const prev = (i) => { do i--; while (i >= 0 && isWs(T[i])); return i; };
const match = (i, open, close, dir) => { let d = 0; for (; i >= 0 && i < T.length; i += dir) { if (T[i] === open) d++; else if (T[i] === close && --d === 0) return i; } refuse('unbalanced brackets'); };

// ---------- matrix products -> mul() (scoped per top-level function) ----------
const matFuncs = new Set();
for (let i = 0; i < T.length; i++) if (MAT.has(T[i])) { const n = next(i); if (isId(T[n]) && T[next(n)] === '(') matFuncs.add(T[n]); }
function operandLeft(i) {            // i = index of last token of the left operand
  let s = i;
  for (;;) {
    if (T[s] === ')' || T[s] === ']') { s = match(s, T[s] === ')' ? ')' : ']', T[s] === ')' ? '(' : '[', -1); const p = prev(s); if (isId(T[p]) && !['return'].includes(T[p])) s = p; }
    const p = prev(s); if (p >= 0 && T[p] === '.') { s = prev(p); continue; }
    return s;
  }
}
function operandRight(i) {           // i = index of first token of the right operand
  let e = i;
  if (T[e] === '-' || T[e] === '+') e = next(e);
  if (T[e] === '(') e = match(e, '(', ')', 1);
  else if (isId(T[e]) && T[next(e)] === '(') e = match(next(e), '(', ')', 1);
  for (;;) { const n = next(e); if (T[n] === '.' && isId(T[next(n)])) { e = next(n); continue; } if (T[n] === '[') { e = match(n, '[', ']', 1); continue; } return e; }
}
function isMatTerm(a, b, mats) {
  const t = T.slice(a, b + 1).filter(x => !isWs(x));
  const closes = (k) => { let d = 0; for (let j = k; j < t.length; j++) { if (t[j] === '(') d++; else if (t[j] === ')' && --d === 0) return j; } return -1; };
  if (t.length === 1) return mats.has(t[0]);
  if ((MAT.has(t[0]) || matFuncs.has(t[0])) && t[1] === '(') return closes(1) === t.length - 1;
  if (t[0] === '(' && closes(0) === t.length - 1) { const inner = t.slice(1, -1); return inner.length === 1 ? mats.has(inner[0]) : (MAT.has(inner[0]) || matFuncs.has(inner[0])) && inner[1] === '('; }
  return false;
}
{
  let depth = 0, mats = new Set(), changed = true;
  for (let guard = 0; changed && guard < 500; guard++) {
    changed = false; depth = 0; mats = new Set();
    for (let i = 0; i < T.length; i++) {
      if (T[i] === '{') depth++; if (T[i] === '}') { depth--; if (depth === 0) mats = new Set(); }
      if (MAT.has(T[i]) && depth > 0) { let n = next(i); while (isId(T[n])) { mats.add(T[n]); n = next(n); if (T[n] === '=') { while (T[n] !== ',' && T[n] !== ';') n = T[n] === '(' ? match(n, '(', ')', 1) + 1 : n + 1; } if (T[n] === ',') n = next(n); else break; } }
      if (depth === 0) continue;
      if (T[i] === '*' || T[i] === '*=') {
        const lE = prev(i), lS = operandLeft(lE), rS = next(i), rE = operandRight(rS);
        const lm = isMatTerm(lS, lE, mats), rm = isMatTerm(rS, rE, mats);
        if (!lm && !rm) continue;
        const L = T.slice(lS, lE + 1).join(''), R = T.slice(rS, rE + 1).join('');
        if (T[i] === '*=') {                                       // v *= m  ->  v = mul(m, v)  (GLSL v*m)
          if (!rm) refuse(`matrix *= by a non-matrix at line ${lineOf(T.join(''), T.slice(0, i).join('').length)}`);
          T.splice(lS, rE - lS + 1, `${L} = mul(${R}, ${L})`);
        } else T.splice(lS, rE - lS + 1, flag('--naive-mat') ? `mul(${L}, ${R})` : `mul(${R}, ${L})`);   // GLSL L*R -> HLSL mul(R, L)
        T = lex(T.join('')); changed = true; break;
      }
    }
  }
}

// ---------- renames, constructors, mod, atan, globals ----------
let out = [];
for (let i = 0; i < T.length; i++) {
  const t = T[i];
  if (t === 'mod' && T[next(i)] === '(' ) { out.push(flag('--naive-mod') ? 'fmod' : 'glsl_mod'); continue; }
  if (t === 'atan' && T[next(i)] === '(') {
    const c = match(next(i), '(', ')', 1); let d = 0, commas = 0;
    for (let k = next(i); k <= c; k++) { if (T[k] === '(') d++; else if (T[k] === ')') d--; else if (T[k] === ',' && d === 1) commas++; }
    out.push(commas ? 'atan2' : 'atan'); continue;
  }
  if (FUNCS[t] && T[next(i)] === '(') { out.push(FUNCS[t]); continue; }
  if (TYPES[t] || t === 'float' || t === 'int') {
    const ty = TYPES[t] || t, o = next(i);
    if (T[o] === '(' && T[prev(i)] !== '.') {
      const c = match(o, '(', ')', 1); let d = 0, commas = 0;
      for (let k = o; k <= c; k++) { if (T[k] === '(') d++; else if (T[k] === ')') d--; else if (T[k] === ',' && d === 1) commas++; }
      if (commas === 0 && !ty.includes('x')) { out.push(`((${ty})`); T.splice(c + 1, 0, ')'); continue; }
    }
    out.push(ty); continue;
  }
  out.push(t);
}
let body = out.join('');
// globals at brace depth 0: `const T x = ...;` -> static const, `T x = ...;` / `T x;` -> static
{
  const lines = []; let depth = 0;
  for (const seg of body.split(/(\n)/)) {
    let s = seg;
    if (depth === 0 && /^\s*(const\s+)?(float[234]?(x[234])?|int[234]?|bool[234]?)\s+[A-Za-z_]\w*\s*(=|;|,)/.test(s)) s = s.replace(/^(\s*)/, '$1static ');
    for (const ch of seg) { if (ch === '{') depth++; else if (ch === '}') depth--; }
    lines.push(s);
  }
  body = lines.join('');
}
if (!/void\s+mainImage\s*\(/.test(body)) refuse('no mainImage(out vec4, in vec2)');
const usesMod = /\bglsl_mod\s*\(/.test(body);
const modLib = ['float', 'float2', 'float3', 'float4'].map(ty => `${ty} glsl_mod(${ty} x, ${ty} y) { return x - y * floor(x / y); }`)
  .concat(['float2', 'float3', 'float4'].map(ty => `${ty} glsl_mod(${ty} x, float y) { return x - y * floor(x / y); }`)).join('\n');
const flip = flag('--no-flip') ? 'pos.y' : 'iResolution.y - pos.y';
const hlsl = `// HLSL port of ${inFile.split('/').pop()} (glsl-to-hlsl.mjs). Entry point: main, pixel shader.
// Set iResolution (width, height, 1) and iTime from the host; fragCoord is ShaderToy's (origin bottom-left).
uniform float3 iResolution;
uniform float iTime;
uniform float4 iMouse;
uniform int iFrame;
${usesMod ? modLib + '\n' : ''}
${body.trim()}

float4 main(float4 pos : SV_Position) : SV_Target {
  float4 fragColor = float4(0.0, 0.0, 0.0, 1.0);
  mainImage(fragColor, float2(pos.x, ${flip}));
  return fragColor;
}
`;
if (outIdx >= 0) fs.writeFileSync(args[outIdx + 1], hlsl); else process.stdout.write(hlsl);
