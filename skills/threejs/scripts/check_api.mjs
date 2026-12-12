#!/usr/bin/env node
// Static API check for the three.js sketches in this skill (no GPU needed):
//  - syntax check of each inline module script (node --check)
//  - every `THREE.Name` used must be exported by three r187 (current) AND r162 (headless renderer)
//  - every `three/addons/...` import must exist in both versions and export the imported names
//  - importmap entries must pin the same three version (warns if it is not the current one)
//  - warns when a used THREE class is marked @deprecated in the current source
// Usage: node check_api.mjs file.html [...]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const here = path.dirname(new URL(import.meta.url).pathname);
const dirs = { latest: path.join(here, 'node_modules', 'three-latest'), r162: path.join(here, 'node_modules', 'three') };
const pkgVersion = (d) => JSON.parse(fs.readFileSync(path.join(d, 'package.json'), 'utf8')).version;
const versions = { latest: pkgVersion(dirs.latest), r162: pkgVersion(dirs.r162) };
const coreExports = {};
for (const [k, d] of Object.entries(dirs)) coreExports[k] = new Set(Object.keys(await import(path.join(d, 'build', 'three.module.js'))));
const addonExports = (dir, rel) => {
  const f = path.join(dir, 'examples', 'jsm', rel);
  if (!fs.existsSync(f)) return null;
  const src = fs.readFileSync(f, 'utf8'); const names = new Set();
  for (const m of src.matchAll(/export\s*\{([^}]*)\}/g)) m[1].split(',').forEach((s) => { const n = s.trim().split(/\s+as\s+/).pop(); if (n) names.add(n); });
  for (const m of src.matchAll(/export\s+(?:default\s+)?(?:class|function|const|let|var)\s+(\w+)/g)) names.add(m[1]);
  return names;
};
const findSrc = (name) => {   // locate src/**/Name.js in the current release
  const stack = [path.join(dirs.latest, 'src')];
  while (stack.length) { const d = stack.pop(); for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, e.name); if (e.isDirectory()) stack.push(p); else if (e.name === name + '.js') return p; } }
  return null;
};

let errors = 0, warnings = 0;
const err = (f, m) => { errors++; console.log(`ERROR ${f}: ${m}`); };
const warn = (f, m) => { warnings++; console.log(`WARN  ${f}: ${m}`); };
for (const file of process.argv.slice(2)) {
  const rel = path.relative(process.cwd(), file); const before = errors;
  const html = fs.readFileSync(file, 'utf8');
  const code = [...html.matchAll(/<script\s+type=["']module["'][^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]).join('\n');
  if (!code) { err(rel, 'no <script type="module">'); continue; }
  // 1. syntax
  const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'chk-')), 'm.mjs'); fs.writeFileSync(tmp, code);
  const r = spawnSync(process.execPath, ['--check', tmp], { encoding: 'utf8' });
  if (r.status !== 0) err(rel, 'syntax: ' + (r.stderr || '').split('\n').slice(0, 5).join(' | '));
  if (!/export\s+(async\s+)?function\s+sketch\s*\(/.test(code)) err(rel, 'missing `export function sketch(...)` (needed for headless rendering)');
  // 2. importmap version pin
  const map = html.match(/<script\s+type=["']importmap["'][^>]*>([\s\S]*?)<\/script>/);
  if (!map) err(rel, 'no importmap'); else {
    const vs = [...map[1].matchAll(/three@([\d.]+)/g)].map((m) => m[1]);
    if (!vs.length || new Set(vs).size !== 1) err(rel, `importmap must pin one version for "three" and "three/addons/" (found ${vs.join(', ') || 'none'})`);
    else if (vs[0] !== versions.latest) warn(rel, `importmap pins three@${vs[0]}, current npm release is ${versions.latest}`);
  }
  // 3. THREE.* names
  const used = new Set([...code.matchAll(/\bTHREE\.([A-Za-z_]\w*)/g)].map((m) => m[1]));
  for (const n of used) {
    for (const k of ['latest', 'r162']) if (!coreExports[k].has(n)) err(rel, `THREE.${n} is not exported by three ${versions[k]}`);
    const src = coreExports.latest.has(n) && findSrc(n);
    if (src && /@deprecated|has been deprecated/.test(fs.readFileSync(src, 'utf8').slice(0, 1500)))
      warn(rel, `THREE.${n} is marked deprecated in ${versions.latest}`);
  }
  // 4. addon imports
  for (const m of code.matchAll(/import\s*\{([^}]*)\}\s*from\s*['"]three\/addons\/([^'"]+)['"]/g)) {
    const names = m[1].split(',').map((s) => s.trim().split(/\s+as\s+/)[0]).filter(Boolean);
    for (const k of ['latest', 'r162']) {
      const ex = addonExports(dirs[k], m[2]);
      if (!ex) { err(rel, `three/addons/${m[2]} does not exist in three ${versions[k]}`); continue; }
      for (const n of names) if (!ex.has(n)) err(rel, `${n} is not exported by three/addons/${m[2]} in ${versions[k]}`);
    }
  }
  console.log(`${errors > before ? "FAIL" : "OK  "} ${rel}: ${used.size} THREE.* names checked against ${versions.latest} and ${versions.r162}`);
}
console.log(`api check: ${errors} error(s), ${warnings} warning(s)`);
process.exit(errors ? 1 : 0);
