// Headless stand-in for the canvas-sketch runtime: loads canvas_sketch_poster.js, sizes an
// @napi-rs/canvas from its settings (A4 = 21 x 29.7 cm; px = cm / 2.54 * pixelsPerInch), scales the
// context so the sketch draws in cm, and calls sketch() then render() once.
// Not the real library: the CLI also handles export naming, bleed, animation loops and hot reload.
// Usage: node canvas_sketch_shim.cjs --out poster.png [--ppi 72]
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const { createCanvas } = req('@napi-rs/canvas');
const { sketch, settings } = require('./canvas_sketch_poster.js');

const PAPER = { A4: [21, 29.7], A3: [29.7, 42], letter: [21.59, 27.94] };   // cm, portrait
const arg = (k, d) => (process.argv.includes(k) ? process.argv[process.argv.indexOf(k) + 1] : d);
const ppi = Number(arg('--ppi', settings.pixelsPerInch));
let [w, h] = typeof settings.dimensions === 'string' ? PAPER[settings.dimensions] : settings.dimensions;
if (settings.orientation === 'landscape') [w, h] = [h, w];
const pxPerUnit = settings.units === 'cm' ? ppi / 2.54 : settings.units === 'mm' ? ppi / 25.4 : 1;
const W = Math.round(w * pxPerUnit), H = Math.round(h * pxPerUnit);

const canvas = createCanvas(W, H);
const context = canvas.getContext('2d');
context.scale(W / w, H / h);
const render = sketch({ context, width: w, height: h, canvas });
render({ context, width: w, height: h, canvas, playhead: 0, frame: 0, time: 0 });
const out = arg('--out', 'poster.png');
fs.writeFileSync(out, canvas.toBuffer('image/png'));
const expect = [Math.round((21 / 2.54) * ppi), Math.round((29.7 / 2.54) * ppi)];
console.log(`canvas-sketch shim: ${settings.dimensions} ${w}x${h} ${settings.units} @ ${ppi} ppi -> ${W}x${H} px (expected ${expect.join('x')}) -> ${out}`);
process.exit(W === expect[0] && H === expect[1] ? 0 : 1);
