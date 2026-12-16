// thi.ng/umbrella for print and pen plotting, in plain Node, no hardware:
//   1. @thi.ng/pixel + @thi.ng/pixel-dither: Floyd-Steinberg, Atkinson and 8x8 Bayer dithering of a
//      shaded sphere, compared pixel for pixel with a reference written here from the same integer rules,
//      plus flat-field tests of how much grey each method keeps.
//   2. @thi.ng/geom-axidraw + @thi.ng/axidraw: a stipple of the dithered sphere plus a frame and a circle,
//      turned into AxiDraw (EBB) serial commands on the package's MockSerial. The recorded XM/SP lines
//      are replayed to check pen-down counts, draw distance, move timing and where the carriage ends up.
// Writes a PNG: the four dither panels and the plot rebuilt from the recorded serial commands.
// Usage: node thing_dither_plot.mjs --out thing_dither_plot.png
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const NM = path.join(here, '../scripts/node_modules');
const mod = (p) => import(pathToFileURL(path.join(NM, '@thi.ng', p, 'index.js')).href);
const { intBuffer, GRAY8 } = await mod('pixel');
const { ditherWith, orderedDither, FLOYD_STEINBERG, ATKINSON } = await mod('pixel-dither');
const { AxiDraw, MOCK_SERIAL } = await mod('axidraw');
const { asAxiDraw } = await mod('geom-axidraw');
const g = await mod('geom');
const { NULL_LOGGER } = await mod('logger');
const { createCanvas } = await import(pathToFileURL(path.join(NM, '@napi-rs/canvas/index.js')).href);

const args = process.argv.slice(2);
const out = args.includes('--out') ? args[args.indexOf('--out') + 1] : 'thing_dither_plot.png';
let fails = 0;
const check = (name, ok, info = '') => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${name} ${info}`); fails += !ok; };

// ---------- 1. dithering ----------
// Shaded sphere on a soft background ramp, 8-bit grey.
const S = 128;
const sphere = (x, y) => {
  const dx = (x - 60) / 46, dy = (y - 66) / 46, d2 = dx * dx + dy * dy;
  if (d2 > 1) return Math.round(40 + 150 * (y / (S - 1)));
  const nz = Math.sqrt(1 - d2), lam = Math.max(0, -0.45 * dx - 0.55 * dy + 0.7 * nz);
  return Math.round(Math.min(255, 20 + 225 * lam ** 1.4));
};
const makeImg = (w, h, f) => {
  const img = intBuffer(w, h, GRAY8);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) img.data[x + y * w] = f(x, y);
  return img;
};
const src = makeImg(S, S, sphere);

// Reference error diffusion, written from the same integer rules: threshold num*0.5 = 128, error goes to
// neighbours as (err * w) >> shift (an arithmetic shift, so negative shares round toward minus infinity),
// plain left-to-right scan.
const refDiffuse = (vals, w, h, { ox, oy, weights, shift }) => {
  const d = Int32Array.from(vals);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = x + y * w, p = d[i] < 128 ? 0 : 255, err = d[i] - p;
    d[i] = p;
    for (let j = 0; j < ox.length; j++) {
      const xx = x + ox[j], yy = y + oy[j];
      if (xx >= 0 && xx < w && yy >= 0 && yy < h) d[xx + yy * w] += (err * weights[j]) >> shift;
    }
  }
  return d;
};
// Reference 8x8 Bayer: standard recursive index matrix, out = 1 when trunc(2v/256 + m/64 - 0.5) >= 1.
const bayer = (n) => { let m = [[0]]; while (m.length < n) { const k = m.length; m = Array.from({ length: 2 * k }, (_, y) => Array.from({ length: 2 * k }, (_, x) => 4 * m[y % k][x % k] + [[0, 2], [3, 1]][(y / k) | 0][(x / k) | 0])); } return m; };
const B8 = bayer(8);
const refBayer = (vals, w) => Int32Array.from(vals, (v, i) => (Math.trunc((2 * v) / 256 + B8[((i / w) | 0) & 7][i % w & 7] / 64 - 0.5) >= 1 ? 255 : 0));

const run = {
  fs: (img) => ditherWith(FLOYD_STEINBERG, img.copy()),
  atk: (img) => ditherWith(ATKINSON, img.copy()),
  bayer: (img) => orderedDither(img.copy(), 8, 2),
};
const ref = {
  fs: (img) => refDiffuse(img.data, img.width, img.height, FLOYD_STEINBERG),
  atk: (img) => refDiffuse(img.data, img.width, img.height, ATKINSON),
  bayer: (img) => refBayer(img.data, img.width),
};
const res = {};
for (const k of ['fs', 'atk', 'bayer']) {
  const a = run[k](src).data, b = ref[k](src);
  let diff = 0; for (let i = 0; i < a.length; i++) diff += a[i] !== b[i];
  check(`${k}: library = reference, pixel for pixel`, diff === 0, `(${diff} of ${a.length} differ)`);
  check(`${k}: output is pure black/white`, a.every((v) => v === 0 || v === 255));
  check(`${k}: same result on a second run`, run[k](src).data.every((v, i) => v === a[i]));
  res[k] = a;
}
res.remap = orderedDither(makeImg(S, S, (x, y) => 64 + (sphere(x, y) >> 1)), 8, 2).data;
// The matrix the library built is the textbook one (checked through its output above) and a permutation of 0..63.
check('Bayer 8x8 index matrix holds 0..63 once each', B8.flat().slice().sort((p, q) => p - q).every((v, i) => v === i));

// Flat fields: how much of each grey level survives as white-pixel coverage.
const levels = [8, 16, 32, 64, 96, 128, 160, 192, 224, 240, 248];
const F = 64, rows = [];
let fsWorst = 0, atkDark = 0, atkLight = 1, bayerExact = true, bayerLow = 0, bayerHigh = 1, remapWorst = 0;
for (const L of levels) {
  const flat = makeImg(F, F, () => L);
  const cov = (k) => run[k](flat).data.reduce((s, v) => s + (v === 255), 0) / (F * F);
  const want = L / 255, c = { fs: cov('fs'), atk: cov('atk'), bayer: cov('bayer') };
  const bayerCells = B8.flat().filter((m) => Math.trunc((2 * L) / 256 + m / 64 - 0.5) >= 1).length / 64;
  bayerExact &&= c.bayer === bayerCells;
  fsWorst = Math.max(fsWorst, Math.abs(c.fs - want));
  if (L <= 32) atkDark = Math.max(atkDark, c.atk);
  if (L >= 224) atkLight = Math.min(atkLight, c.atk);
  if (L <= 64) bayerLow = Math.max(bayerLow, c.bayer);
  if (L >= 192) bayerHigh = Math.min(bayerHigh, c.bayer);
  const remap = orderedDither(makeImg(F, F, () => 64 + (L >> 1)), 8, 2).data.reduce((s, v) => s + (v === 255), 0) / (F * F);
  remapWorst = Math.max(remapWorst, Math.abs(remap - L / 256));
  rows.push(`  L=${String(L).padStart(3)} want ${want.toFixed(3)}  fs ${c.fs.toFixed(3)}  atkinson ${c.atk.toFixed(3)}  bayer ${c.bayer.toFixed(3)}  bayer(64+L/2) ${remap.toFixed(3)}`);
}
console.log('flat-field white coverage (64x64):\n' + rows.join('\n'));
check('Floyd-Steinberg keeps every flat level within 0.02 of L/255', fsWorst <= 0.02, `(worst ${fsWorst.toFixed(4)})`);
check('Bayer coverage = closed-form count of matrix cells / 64 at every level', bayerExact);
// Atkinson passes on only 6/8 of the error, so a flat field settles at about 4L before thresholding:
// a level needs 4L >= 128 to make any white (L > 32) and 4(255 - L) >= 128 to make any black (L < 224).
check('Atkinson: flat L <= 32 is solid black and L >= 224 solid white', atkDark === 0 && atkLight === 1, `(L=32 wants ${(32 / 255).toFixed(3)} white)`);
// thi.ng's ordered dither computes trunc(n*v/256 + m - 0.5) with n = numColors. For n = 2 that is white
// coverage clamp(2L/256 - 0.5, 0, 1): contrast doubled around mid grey, flat black below 64, white above 192.
check('Bayer, 2 colours: coverage 0 for L <= 64 and 1 for L >= 192 (contrast doubled)', bayerLow === 0 && bayerHigh === 1);
check('Bayer, 2 colours, input remapped to 64 + L/2: coverage within 1/64 of L/256 at every level', remapWorst <= 1 / 64 + 1e-9, `(worst ${remapWorst.toFixed(4)})`);

// ---------- 2. AxiDraw commands on the mock serial port ----------
const MM = 80; // default stepsPerInch 2032 / unitsPerInch 25.4 = 80 steps per mm
const P = 48, cell = 2.5, origin = [20, 20]; // 48x48 stipple, 2.5 mm pitch, 20 mm margin
const small = makeImg(P, P, (x, y) => sphere((x * S) / P, (y * S) / P));
const dots = [];
const fsSmall = run.fs(small).data;
for (let i = 0; i < fsSmall.length; i++) if (!fsSmall[i]) dots.push([origin[0] + (i % P) * cell, origin[1] + ((i / P) | 0) * cell]);

const frame = g.rect([origin[0] - 5, origin[1] - 5], [P * cell + 10, P * cell + 10]);
const ring = g.asPolygon(g.circle([origin[0] + 60 * (P * cell) / S, origin[1] + 66 * (P * cell) / S], 49 * (P * cell) / S), 96)[0];

async function plot(shapes, opts = {}) {
  const axi = new AxiDraw({ serial: MOCK_SERIAL, logger: NULL_LOGGER, sigint: false, delayUp: 0, delayDown: 0, speedUp: 4e6, speedDown: 4e6, ...opts });
  await axi.connect('mock');
  const cmds = shapes.flatMap((s) => [...asAxiDraw(s)]);
  const metrics = await axi.draw(cmds);
  return { sent: axi.serial.sent, metrics, axi };
}
const replay = (sent) => {
  let x = 0, y = 0, down = false, downs = 0, segs = [];
  for (const line of sent) {
    const [op, ...a] = line.trim().split(',');
    if (op === 'SP') { down = a[0] === '0'; downs += down; }
    if (op === 'XM') { const nx = x + +a[1], ny = y + +a[2]; segs.push([x, y, nx, ny, down]); x = nx; y = ny; }
  }
  return { x, y, downs, segs };
};
const perim = (pts) => pts.reduce((s, p, i) => s + Math.hypot(...pts[(i + 1) % pts.length].map((v, j) => v - p[j])), 0);

// Same picture twice: once with stipple points on the 1/80 mm step grid (2.5 mm = 200 steps), once with
// each point nudged by a fixed pseudo-random fraction of a step (under 1/80 mm, invisible on paper).
const scene = (d) => [frame, ring, g.points(d)];
const onGrid = await plot(scene(dots));
const jit = (i) => (((i * 2654435761) >>> 0) % 1000) / 1000 / MM;
const offGrid = await plot(scene(dots.map(([x, y], i) => [x + jit(i), y + jit(i + 7)])));
const rOn = replay(onGrid.sent), rOff = replay(offGrid.sent);

check('pen-down commands = stipple dots + frame + circle', rOn.downs === dots.length + 2, `(${rOn.downs} = ${dots.length} + 2)`);
check('metrics.penCommands counts every SP sent', onGrid.metrics.penCommands === onGrid.sent.filter((l) => l.startsWith('SP,')).length);
const wantDraw = perim(frame.points ?? g.vertices(frame)) + perim(ring.points);
check('draw distance = frame perimeter + 96-gon perimeter (stipple adds none)', Math.abs(onGrid.metrics.drawDist - wantDraw) < 1e-6, `(${onGrid.metrics.drawDist.toFixed(4)} mm vs ${wantDraw.toFixed(4)})`);
check('every XM duration = 1000 * max(|dx|,|dy|) / speed, truncated', onGrid.sent.filter((l) => l.startsWith('XM,')).every((l) => { const [, t, dx, dy] = l.trim().split(',').map(Number); return t === Math.trunc((1000 * Math.max(Math.abs(dx), Math.abs(dy))) / 4e6); }));
check('on the 1/80 mm grid, replayed serial moves end exactly at home', rOn.x === 0 && rOn.y === 0);
const drift = Math.hypot(rOff.x, rOff.y);
check('off the grid, truncated XM steps leave the carriage away from home', drift > 0, `(${rOff.x}, ${rOff.y}) steps = ${(drift / MM).toFixed(3)} mm after ${rOff.segs.length} moves`);
check('...while the library still reports the same pen-down count and draw distance', offGrid.metrics.penCommands === onGrid.metrics.penCommands && Math.abs(offGrid.metrics.drawDist - onGrid.metrics.drawDist) < 1e-9);
// Raster order vs the default nearest-neighbour ordering of points().
const travel = (r) => r.segs.filter((s) => !s[4]).reduce((t, s) => t + Math.hypot(s[2] - s[0], s[3] - s[1]), 0) / MM;
const raster = replay((await plot([frame, ring, g.points(dots, { __axi: { sort: false } })])).sent);
check('nearest-neighbour ordering travels less than raster order', travel(rOn) < travel(raster), `(${travel(rOn).toFixed(0)} mm vs ${travel(raster).toFixed(0)} mm pen-up travel)`);

// ---------- 3. picture ----------
const Z = 2, pad = 16, plotW = 560;
const cv = createCanvas(pad + 5 * (S * Z + pad), pad + S * Z + pad + plotW + pad);
const ctx = cv.getContext('2d');
ctx.fillStyle = '#f4f1ea'; ctx.fillRect(0, 0, cv.width, cv.height);
const panel = (data, i) => {
  const im = ctx.createImageData(S, S);
  for (let p = 0; p < S * S; p++) { im.data.set([data[p], data[p], data[p], 255], p * 4); }
  const c2 = createCanvas(S, S); c2.getContext('2d').putImageData(im, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(c2, pad + i * (S * Z + pad), pad, S * Z, S * Z);
};
[src.data, res.fs, res.atk, res.bayer, res.remap].forEach(panel);
const sc = plotW / ((P * cell + 30) * MM), oy = pad + S * Z + pad;
const x0p = (cv.width - 2 * plotW - pad) / 2;
const X = (v) => x0p + (v - (origin[0] - 15) * MM) * sc, Y = (v) => oy + (v - (origin[1] - 15) * MM) * sc;
ctx.save(); ctx.beginPath(); ctx.rect(x0p, oy, 2 * plotW + pad, plotW); ctx.clip();
ctx.lineWidth = 0.5; ctx.strokeStyle = 'rgba(200,60,50,0.35)';
for (const [x0, y0, x1, y1, d] of raster.segs) if (!d) { ctx.beginPath(); ctx.moveTo(X(x0) + plotW + pad, Y(y0)); ctx.lineTo(X(x1) + plotW + pad, Y(y1)); ctx.stroke(); }
for (const [r, dx] of [[rOn, 0], [raster, plotW + pad]]) {
  ctx.strokeStyle = 'rgba(40,90,180,0.45)';
  if (r === rOn) for (const [x0, y0, x1, y1, d] of r.segs) if (!d) { ctx.beginPath(); ctx.moveTo(X(x0), Y(y0)); ctx.lineTo(X(x1), Y(y1)); ctx.stroke(); }
  ctx.strokeStyle = '#1b1b1b'; ctx.lineWidth = 1.2;
  for (const [x0, y0, x1, y1, d] of r.segs) if (d) { ctx.beginPath(); ctx.moveTo(X(x0) + dx, Y(y0)); ctx.lineTo(X(x1) + dx, Y(y1)); ctx.stroke(); }
  ctx.fillStyle = '#1b1b1b';
  for (const [x, y] of dots) { ctx.beginPath(); ctx.arc(X(x * MM) + dx, Y(y * MM), 1.6, 0, 2 * Math.PI); ctx.fill(); }
  ctx.lineWidth = 0.5;
}
ctx.restore();
fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
fs.writeFileSync(out, cv.toBuffer('image/png'));
console.log(`wrote ${out} (${cv.width}x${cv.height}); ${dots.length} stipple dots, ${onGrid.sent.length} serial lines`);
if (fails) { console.error(`${fails} check(s) failed`); process.exit(1); }
