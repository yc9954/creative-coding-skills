// Maker.js finger-joint box flat pattern for a laser cutter -> SVG + DXF (mm).
// Six panels (bottom, 2 long sides, 2 short sides, lid) whose edges interlock; kerf compensation
// grows every tab by kerf/2 so press-fit joints stay tight. Checks the pattern numerically.
// Usage: node makerjs_finger_box.cjs --out box   (writes box.svg, box.dxf)
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const makerjs = req('makerjs');

const B = { L: 120, W: 80, H: 50, t: 3, finger: 10, kerf: 0.15 };

// Depth profile of one edge: n (odd) equal segments, depth 0 = tab (material), t = slot (cut in).
// Mating edges use opposite phases, so their depths sum to t everywhere (checked below).
function depths(len, t, finger, phase) {
  let n = Math.max(3, Math.round(len / finger)); if (n % 2 === 0) n += 1;
  return Array.from({ length: n }, (_, i) => ((i % 2 === 0) === phase ? 0 : t));
}

// Closed outline of a w x h panel, edges counter-clockwise from the bottom-left corner. Each edge is
// offset inward by its depth; corner points take the neighbour edge's depth so nothing self-crosses.
function fingerPanel(w, h, phases, t, finger) {
  const lens = [w, h, w, h];
  const dir = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  const org = [[0, 0], [w, 0], [w, h], [0, h]];
  const D = lens.map((len, k) => depths(len, t, finger, phases[k]));
  const pts = [];
  for (let k = 0; k < 4; k++) {
    const d = D[k], n = d.length, seg = lens[k] / n, inw = dir[(k + 1) % 4];
    const prevLast = D[(k + 3) % 4].at(-1), nextFirst = D[(k + 1) % 4][0];
    for (let i = 0; i < n; i++) {
      const s0 = i === 0 ? prevLast : i * seg, s1 = i === n - 1 ? lens[k] - nextFirst : (i + 1) * seg;
      for (const s of [s0, s1])
        pts.push([org[k][0] + s * dir[k][0] + d[i] * inw[0], org[k][1] + s * dir[k][1] + d[i] * inw[1]]);
    }
  }
  const clean = pts.filter((p, i) => Math.hypot(p[0] - pts[(i + pts.length - 1) % pts.length][0],
    p[1] - pts[(i + pts.length - 1) % pts.length][1]) > 1e-9);
  return { model: new makerjs.models.ConnectTheDots(true, clean), D };
}

const outIdx = process.argv.indexOf('--out');
const base = outIdx > 0 ? process.argv[outIdx + 1] : 'box';
const { L, W, H, t, finger, kerf } = B;
// phases: bottom/lid edges are tabs at the ends (true); sides mate with them (false) on top/bottom
// edges; vertical corners: long sides true, short sides false.
const spec = { bottom: [L, W, [true, true, true, true]], lid: [L, W, [true, true, true, true]],
  longA: [L, H, [false, true, false, true]], longB: [L, H, [false, true, false, true]],
  shortA: [W, H, [false, false, false, false]], shortB: [W, H, [false, false, false, false]] };
const parts = Object.fromEntries(Object.entries(spec).map(([k, [w, h, ph]]) => [k, fingerPanel(w, h, ph, t, finger)]));
const mates = [['bottom', 0, 'longA', 0], ['bottom', 1, 'shortA', 0], ['lid', 0, 'longB', 2],
  ['longA', 1, 'shortA', 3], ['longA', 3, 'shortB', 1]];
let mateErr = 0;
for (const [a, ea, b, eb] of mates) {
  const da = parts[a].D[ea], db = parts[b].D[eb];
  if (da.length !== db.length) mateErr = Infinity;
  else da.forEach((v, i) => { mateErr = Math.max(mateErr, Math.abs(v + db[i] - t)); });
}
const model = { units: makerjs.unitType.Millimeter, models: {} };
let x = 0, y = 0, rowH = 0;
for (const [name, { model: m }] of Object.entries(parts)) {   // shelf layout, 6 mm gaps, 300 mm sheet
  makerjs.model.zero(m);
  const e = makerjs.measure.modelExtents(m), pw = e.high[0], ph = e.high[1];
  if (x + pw > 300) { x = 0; y += rowH + 6; rowH = 0; }
  makerjs.model.move(m, [x, y]);
  x += pw + 6; rowH = Math.max(rowH, ph);
  const cut = kerf > 0 ? makerjs.model.outline(m, kerf / 2) : m;   // kerf: offset the cut path outward
  cut.layer = 'cut';
  model.models[name] = cut;
}
const chains = makerjs.model.findChains(model);
const ext = makerjs.measure.modelExtents(model);
const svg = makerjs.exporter.toSVG(model, { units: makerjs.unitType.Millimeter, strokeWidth: '0.2mm',
  layerOptions: { cut: { stroke: '#d0402a' } } });
const dxf = makerjs.exporter.toDXF(model, { units: makerjs.unitType.Millimeter });
const lines = dxf.split('\n').filter((l) => l.trim() === 'LINE').length;
// model.outline() rounds every convex corner with an arc of radius kerf/2 (like the beam itself)
const arcs = dxf.split('\n').filter((l) => l.trim() === 'ARC').length;
console.log(`finger box ${L}x${W}x${H} mm, t=${t}, finger~${finger}, kerf=${kerf}`);
console.log(`  mating edges complementary (depth_a + depth_b = t): max error ${mateErr}`);
console.log(`  closed outlines: ${chains.filter((c) => c.endless).length}/${chains.length} (expected 6)`);
console.log(`  sheet extents ${(ext.high[0] - ext.low[0]).toFixed(2)} x ${(ext.high[1] - ext.low[1]).toFixed(2)} mm, DXF entities: ${lines} LINE + ${arcs} ARC (kerf corner rounds)`);
fs.writeFileSync(base + '.svg', svg);
fs.writeFileSync(base + '.dxf', dxf);
console.log(`  wrote ${base}.svg, ${base}.dxf`);
if (mateErr > 1e-12 || chains.length !== 6 || !chains.every((c) => c.endless) || lines < 6 * 20) { console.error('FAIL'); process.exit(1); }
