#!/usr/bin/env node
// Compile every example with esbuild (TSX/JSX/JS) into scripts/.build/ as ESM with npm packages left
// external, so tests import them with the same React/GSAP/Motion instances. Fails on syntax errors,
// unresolved imports and missing named exports. Also bundles the demo page's module script with its
// importmap specifiers aliased to the locally installed packages (proves every import name exists).
import * as esbuild from 'esbuild';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const skill = path.resolve(here, '..');
const ex = path.join(skill, 'examples');
const out = path.join(here, '.build');
fs.rmSync(out, { recursive: true, force: true });
const external = ['react', 'react-dom', 'react/jsx-runtime', 'gsap', 'gsap/*', '@gsap/react', 'motion', 'motion/*', 'ogl', 'matter-js'];
const entries = [
  ...fs.readdirSync(path.join(ex, 'react')).filter((f) => /\.(tsx|jsx)$/.test(f)).map((f) => path.join(ex, 'react', f)),
  ...fs.readdirSync(path.join(ex, 'vanilla')).filter((f) => f.endsWith('.js')).map((f) => path.join(ex, 'vanilla', f)),
  ...fs.readdirSync(path.join(ex, 'lib')).filter((f) => f.endsWith('.js')).map((f) => path.join(ex, 'lib', f)),
];
let n = 0;
for (const file of entries) {
  const rel = path.relative(ex, file).replace(/\.(tsx|jsx|js)$/, '.mjs');
  await esbuild.build({
    entryPoints: [file], outfile: path.join(out, rel), bundle: true, format: 'esm', platform: 'node',
    jsx: 'automatic', external, logLevel: 'error', target: 'node20',
  });
  n++;
}
// CSS: esbuild parses it (syntax errors fail the build); keep the minified size as a sanity number.
const css = await esbuild.build({ entryPoints: [path.join(ex, 'vanilla', 'motion.css')], bundle: true, write: false, minify: true, logLevel: 'error' });
const cssText = css.outputFiles[0].text;

// Demo page: extract importmap + module script, alias CDN specifiers to node_modules, bundle.
const html = fs.readFileSync(path.join(ex, 'demo.html'), 'utf8');
const map = JSON.parse(html.match(/<script type="importmap">([\s\S]*?)<\/script>/)[1]).imports;
const mod = html.match(/<script type="module">([\s\S]*?)<\/script>/)[1];
const alias = {}; for (const k of Object.keys(map)) alias[k] = k === 'gsap/ScrollTrigger' ? path.join(here, 'node_modules/gsap/ScrollTrigger.js') : path.join(here, 'node_modules', k);
const demo = await esbuild.build({
  stdin: { contents: mod, resolveDir: ex, sourcefile: 'demo.html#module', loader: 'js' },
  bundle: true, write: false, format: 'esm', platform: 'browser', target: 'es2022', alias, logLevel: 'error',
});
const cdn = Object.values(map).every((u) => u.startsWith('https://'));
console.log(`build: ${n} example modules compiled, motion.css parsed (${cssText.length} bytes minified), demo module bundled (${(demo.outputFiles[0].text.length / 1024).toFixed(0)} KiB, ${Object.keys(map).length} importmap entries, https=${cdn})`);
