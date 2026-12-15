#!/usr/bin/env node
// Resolve `#include "path"` in GLSL the way Lygia-style libraries expect (one function per file,
// relative includes, #ifndef FNC_NAME guards), and write one self-contained shader.
// Usage:
//   node glsl-include.mjs in.frag --out out.frag [-I dir]... [-D NAME=VALUE]... [--no-dedupe] [--strip-guards]
// - A path is looked up relative to the including file first, then in each -I directory, so a
//   library cloned as ./lygia works with `#include "lygia/generative/fbm.glsl"` and `-I .`.
// - Default: each file is inlined once (like #pragma once). --no-dedupe inlines every #include, so the
//   FNC_ guards alone must stop redefinitions. --strip-guards neutralises the FNC_ guards (a test of them).
// - -D NAME=VALUE is written as `#define NAME VALUE` at the very top, before any library option default.
// - Errors (exit 1): a file it cannot find (with file:line), an include cycle (with the chain).
// Lines like `#include <foo>` (angle brackets) are left alone. Comments around #include are not parsed.
import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
let input = null, out = null, dedupe = true, stripGuards = false;
const incDirs = [], defines = [];
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--out') out = args[++i];
  else if (a === '-I') incDirs.push(path.resolve(args[++i]));
  else if (a.startsWith('-I')) incDirs.push(path.resolve(a.slice(2)));
  else if (a === '-D') defines.push(args[++i]);
  else if (a.startsWith('-D')) defines.push(a.slice(2));
  else if (a === '--no-dedupe') dedupe = false;
  else if (a === '--strip-guards') stripGuards = true;
  else if (!input) input = a;
  else { console.error(`unexpected argument ${a}`); process.exit(2); }
}
if (!input) { console.error('usage: glsl-include.mjs in.frag --out out.frag [-I dir] [-D N=V] [--no-dedupe] [--strip-guards]'); process.exit(2); }

const seen = new Set();
const INCLUDE = /^\s*#\s*include\s+"([^"]+)"\s*(\/\/.*)?$/;

const show = (f) => { const r = path.relative(process.cwd(), f); return r.startsWith('..') ? f : r; };

function find(name, fromDir) {
  for (const d of [fromDir, ...incDirs]) {
    const p = path.resolve(d, name);
    if (fs.existsSync(p) && fs.statSync(p).isFile()) return p;
  }
  return null;
}

function expand(file, stack) {
  if (stack.includes(file)) {
    const chain = [...stack.slice(stack.indexOf(file)), file].map(show);
    throw new Error(`include cycle: ${chain.join(' -> ')}`);
  }
  if (dedupe && seen.has(file)) return [];
  seen.add(file);
  const lines = fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n').split('\n');
  const outLines = [];
  lines.forEach((line, k) => {
    const m = INCLUDE.exec(line);
    if (m) {
      const target = find(m[1], path.dirname(file));
      if (!target) throw new Error(`${show(file)}:${k + 1}: cannot find "${m[1]}"`);
      outLines.push(...expand(target, [...stack, file]));
      return;
    }
    if (stripGuards) {
      if (/^\s*#\s*ifndef\s+FNC_\w+/.test(line)) { outLines.push('#if 1'); return; }
      if (/^\s*#\s*define\s+FNC_\w+\s*$/.test(line)) return;
    }
    outLines.push(line);
  });
  return outLines;
}

try {
  const head = defines.map((d) => { const [n, ...v] = d.split('='); return `#define ${n} ${v.join('=')}`.trimEnd(); });
  const body = expand(path.resolve(input), []);
  const text = [...head, ...body].join('\n').replace(/\n{3,}/g, '\n\n') + '\n';
  if (out) fs.writeFileSync(out, text); else process.stdout.write(text);
  if (out) console.log(`resolved ${input} -> ${out} (${seen.size} files, ${text.split('\n').length} lines)`);
} catch (e) {
  console.error(`glsl-include: ${e.message}`);
  process.exit(1);
}
