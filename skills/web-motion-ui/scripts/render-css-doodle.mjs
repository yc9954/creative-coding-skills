// Checks for examples/vanilla/css-doodle (css-doodle 0.74, MIT), all offline:
//  1. @svg code (svg/*.cssd) -> css-doodle's own generator -> plain SVG -> resvg -> PNG in <outdir>.
//     Same seed must give identical SVG, another seed a different one.
//  2. The <css-doodle> grid doodles in index.html -> generator image() (standalone SVG with the CSS
//     inside a foreignObject): cell count = grid size, same seed identical, other seed differs,
//     nothing that needs the runtime, no warnings, leaves picks only from its palette.
//     These SVGs need a browser to paint (foreignObject), so they are not rasterized here.
//  3. Optional: if a Chromium is available (CHROME_PATH, or a playwright-core browser install), load
//     index.html, serve the CDN script from node_modules, screenshot each doodle. Prints SKIPPED otherwise.
// Usage: node render-css-doodle.mjs <outdir>
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { svg, image } from 'css-doodle/generator';
import { Resvg } from '@resvg/resvg-js';

const here = path.dirname(fileURLToPath(import.meta.url));
const ex = path.join(here, '../examples/vanilla/css-doodle');
const out = path.resolve(process.argv[2] || path.join(here, '../../../gallery/web-motion-ui'));
fs.mkdirSync(out, { recursive: true });
let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };

// 1. @svg
for (const f of fs.readdirSync(path.join(ex, 'svg')).filter(f => f.endsWith('.cssd')).sort()) {
  const code = fs.readFileSync(path.join(ex, 'svg', f), 'utf8'), name = f.replace('.cssd', '');
  const a = svg(code, { seed: 7 }), b = svg(code, { seed: 7 }), c = svg(code, { seed: 8 });
  const png = new Resvg(a, { fitTo: { mode: 'width', value: 720 } }).render().asPng();
  fs.writeFileSync(path.join(out, `css-doodle-svg-${name}.png`), png);
  check(a.startsWith('<svg') && a === b, `@svg ${name}: ${a.length} chars of SVG, same seed identical`);
  if (/@[rp]\(/.test(code)) check(a !== c, `@svg ${name}: seed 8 differs`);
}

// 2. grid doodles
const html = fs.readFileSync(path.join(ex, 'index.html'), 'utf8');
const doodles = [...html.matchAll(/<css-doodle id="(\w+)" seed="(\d+)">([\s\S]*?)<\/css-doodle>/g)];
check(doodles.length === 3, `index.html: ${doodles.length} doodles found`);
for (const [, id, seed, code] of doodles) {
  const n = +code.match(/@grid:\s*(\d+)/)[1];
  const a = await image(code, { seed }), b = await image(code, { seed }), c = await image(code, { seed: +seed + 1 });
  const cells = (a.svg.match(/<cell /g) || []).length;
  check(cells === n * n && a.svg === b.svg && a.svg !== c.svg && !a.needs.length && !a.warnings.length,
    `<css-doodle id=${id}>: ${cells} cells (grid ${n}x${n}), same seed identical, seed ${+seed + 1} differs, needs=[${a.needs}] warnings=${a.warnings.length}`);
  if (id === 'leaves') {
    const palette = code.match(/background: @p\(([^)]*)\)/)[1].split(',').map(s => s.trim());
    const gridBg = code.match(/@grid:[^;]*\/\s*(#[0-9a-f]{6})/)[1];   // the container's own background
    const used = new Set([...a.svg.matchAll(/background:(#[0-9a-f]{6})/g)].map(m => m[1]).filter(c => c !== gridBg));
    check(used.size > 1 && [...used].every(u => palette.includes(u)), `leaves: cell colours ${[...used].join(' ')} all from the palette`);
  }
}

// 3. optional real-browser screenshots
let chromium = null;
try { ({ chromium } = await import('playwright-core')); } catch {}
const exe = process.env.CHROME_PATH || chromium?.executablePath();
if (!chromium || !exe || !fs.existsSync(exe)) {
  console.log('SKIPPED browser screenshots of index.html (no Chromium; set CHROME_PATH to run them)');
} else {
  const browser = await chromium.launch({ executablePath: exe, args: ['--no-sandbox'] });
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 460 } });
  await ctx.route(/cdn\.jsdelivr\.net\/npm\/css-doodle/, r => r.fulfill({ path: path.join(here, 'node_modules/css-doodle/css-doodle.min.js'), contentType: 'text/javascript' }));
  await ctx.route(/^https?:/, r => r.abort());
  const page = await ctx.newPage();
  await page.goto(pathToFileURL(path.join(ex, 'index.html')).href);
  await page.waitForFunction(() => customElements.get('css-doodle'));
  await page.waitForTimeout(500);
  for (const [, id] of doodles) await page.locator('#' + id).screenshot({ path: path.join(out, `css-doodle-browser-${id}.png`) });
  await browser.close();
  console.log('OK   browser screenshots written (css-doodle-browser-*.png)');
}
console.log(fail ? 'css-doodle: FAIL' : 'css-doodle: OK');
process.exit(fail);
