// thi.ng/umbrella in plain Node: a seeded geometry poster built with @thi.ng/geom (shapes, clipping,
// resampling, simplification, hulls, SVG) and @thi.ng/random (seeded PRNG), with the geometry checked
// against closed-form areas and an independent shoelace sum before the SVG is written.
//
// Poster: a grid of cells; each cell holds a star or a smoothed polygon, rotated by the seeded PRNG and
// clipped (clipConvex) to a 48-gon window, plus the convex hull outline of a jittered point cloud.
// Usage: node thing_geom_poster.mjs --out poster.svg [--seed 7]
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const mod = (p) => import(pathToFileURL(path.join(here, '../scripts/node_modules/@thi.ng', p, 'index.js')).href);
const g = await mod('geom');
const { Smush32 } = await mod('random');

const args = process.argv.slice(2);
const opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const out = opt('--out', 'thing_geom_poster.svg');
const seed = Number(opt('--seed', 7));

let fails = 0;
const check = (name, ok, info = '') => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${name} ${info}`); fails += !ok; };
const close = (a, b, tol = 1e-9) => Math.abs(a - b) <= tol * Math.max(1, Math.abs(b));
const shoelace = (pts) => { let s = 0; for (let i = 0; i < pts.length; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[(i + 1) % pts.length]; s += x0 * y1 - x1 * y0; } return Math.abs(s) / 2; };

// ---- closed-form checks of the library calls the poster uses
const r = 10;
check('circle area = pi r^2', close(g.area(g.circle([0, 0], r)), Math.PI * r * r));
check('circle arcLength = 2 pi r', close(g.arcLength(g.circle([0, 0], r)), 2 * Math.PI * r));
for (const n of [5, 7, 11]) {
  const s = g.star(r, n, [1, 0.45]);
  check(`star(${n}) area = n r1 r2 sin(pi/n)`, close(g.area(s), n * r * 0.45 * r * Math.sin(Math.PI / n)), `(${g.area(s).toFixed(4)})`);
}
const N = 48;
const ngon = (cx, cy, rr) => g.asPolygon(g.circle([cx, cy], rr), N)[0];
check(`asPolygon(circle, ${N}) area = N/2 r^2 sin(2pi/N)`, close(g.area(ngon(0, 0, r)), (N / 2) * r * r * Math.sin((2 * Math.PI) / N)));
const sq = () => g.polygon([[0, 0], [10, 0], [10, 10], [0, 10]]);
check('clipConvex(square, shifted square) = 25', close(g.area(g.clipConvex(sq(), g.polygon([[5, 5], [15, 5], [15, 15], [5, 15]]))[0]), 25));
check(`clipConvex(square, ${N}-gon at its corner) = quarter of the ${N}-gon`,
  close(g.area(g.clipConvex(sq(), ngon(10, 10, 6))[0]), g.area(ngon(10, 10, 6)) / 4));
check('convexHull of a square plus an inner point = the square',
  close(g.area(g.convexHull(g.polygon([[0, 0], [10, 0], [5, 5], [10, 10], [0, 10]]))), 100));
const rs = g.resample(g.circle([0, 0], r), { num: 400 });
const simp = g.simplify(rs, 0.05);
check('simplify(resample(circle, 400), 0.05) keeps the area within 1%', Math.abs(g.area(simp) / g.area(rs) - 1) < 0.01,
  `(${g.vertices(rs).length} -> ${g.vertices(simp).length} vertices)`);
// gotcha measured in 8.3.39: offset() on a polygon edits the input in place and moves each vertex by d
// along the bisector, so it is not a mitred parallel offset. Use it on a copy, or offset by hand.
{
  const a = sq(); const before = JSON.stringify(a.points); const o = g.offset(a, 2);
  console.log(`note offset(square 10, 2): area ${g.area(o).toFixed(2)} (mitred offset would be 196), input changed: ${JSON.stringify(a.points) !== before}`);
}

// ---- poster
const rnd = new Smush32(seed);
const W = 600, H = 800, cols = 4, rows = 5, cell = 120, ox = (W - cols * cell) / 2, oy = 60;
const ink = ['#1d3557', '#e63946', '#2a9d8f', '#f4a261', '#264653'];
const shapes = [];
let shapeCount = 0, areaMismatch = 0;
for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
  const cx = ox + (i + 0.5) * cell, cy = oy + (j + 0.5) * cell;
  const win = ngon(cx, cy, cell * 0.42);
  shapes.push(g.withAttribs(win, { fill: 'none', stroke: '#c9c2b4', 'stroke-width': 1 }));
  let s;
  if (rnd.float() < 0.55) s = g.star(cell * (0.4 + 0.25 * rnd.float()), 5 + Math.floor(rnd.float() * 8), [1, 0.3 + 0.4 * rnd.float()]);
  else {
    const k = 3 + Math.floor(rnd.float() * 5);
    s = g.smoothPolygon(Array.from({ length: k }, (_, q) => {
      const t = (q / k) * Math.PI * 2, rr = cell * (0.3 + 0.35 * rnd.float());
      return [rr * Math.cos(t), rr * Math.sin(t)];
    }));
  }
  s = g.translate(g.rotate(s, rnd.float() * Math.PI), [cx, cy]);
  const clipped = g.clipConvex(s, win);         // the window is convex; the subject need not be
  for (const c of clipped) {
    shapeCount++;
    if (!close(g.area(c), shoelace(g.vertices(c)), 1e-9)) areaMismatch++;
    shapes.push(g.withAttribs(c, { fill: ink[Math.floor(rnd.float() * ink.length)], 'fill-opacity': 0.85, stroke: 'none' }));
  }
}
const cloud = g.polygon(Array.from({ length: 60 }, () => [ox + rnd.float() * cols * cell, oy + rows * cell + 20 + rnd.float() * 60]));
const hull = g.convexHull(cloud);
const hv = g.vertices(hull);                        // own test: every cloud point on the inner side of every hull edge
const sgn = Math.sign(hv.reduce((s, [x0, y0], k) => { const [x1, y1] = hv[(k + 1) % hv.length]; return s + x0 * y1 - x1 * y0; }, 0));
const inside = g.vertices(cloud).every(([px, py]) => hv.every(([x0, y0], k) => {
  const [x1, y1] = hv[(k + 1) % hv.length]; return sgn * ((x1 - x0) * (py - y0) - (y1 - y0) * (px - x0)) >= -1e-9; }));
shapes.push(g.withAttribs(hull, { fill: 'none', stroke: '#1d3557', 'stroke-width': 2 }));
for (const p of g.vertices(cloud)) shapes.push(g.withAttribs(g.circle(p, 2), { fill: '#1d3557' }));
check(`every clipped poster shape: library area = own shoelace (${shapeCount} shapes)`, areaMismatch === 0 && shapeCount >= cols * rows);
check('convex hull contains all 60 cloud points (own edge test)', g.area(hull) > 0 && g.vertices(hull).length < 60 && inside,
  `(${g.vertices(hull).length} hull vertices)`);

const svg = g.asSvg(g.svgDoc({ width: W, height: H, viewBox: `0 0 ${W} ${H}` },
  g.withAttribs(g.rect([0, 0], [W, H]), { fill: '#f6f3ec' }), g.group({}, shapes)));
fs.writeFileSync(out, svg);
console.log(`wrote ${out}: ${shapes.length} shapes, ${svg.length} bytes, seed ${seed}`);
if (fails) { console.log(`${fails} check(s) FAILED`); process.exit(1); }
