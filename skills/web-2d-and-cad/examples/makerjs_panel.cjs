// Maker.js parametric laser-cut panel -> SVG + DXF (mm). Rounded plate, mounting bolt circle,
// a ring of star cut-outs and a central slot, with separate layers for cut and engrave.
// Prints extents and chain counts so the geometry can be checked before it goes to the cutter.
// Usage: node makerjs_panel.cjs --out panel   (writes panel.svg, panel.dxf)
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const makerjs = req('makerjs');

const P = { w: 160, h: 110, r: 8, bolts: 4, boltR: 2.6, stars: 7, starR: 9, ringR: 32 };

function panel(p) {
  const m = { units: makerjs.unitType.Millimeter, models: {} };
  m.models.plate = new makerjs.models.RoundRectangle(p.w, p.h, p.r);
  m.models.bolts = new makerjs.models.BoltRectangle(p.w - 16, p.h - 16, p.boltR);
  makerjs.model.move(m.models.bolts, [8, 8]);
  const cx = p.w / 2, cy = p.h / 2;
  for (let k = 0; k < p.stars; k++) {          // star cut-outs on a circle, alternating size
    const a = (2 * Math.PI * k) / p.stars;
    const s = new makerjs.models.Star(5, p.starR * (k % 2 ? 0.75 : 1), p.starR * 0.42);
    makerjs.model.rotate(s, (a * 180) / Math.PI);
    makerjs.model.move(s, [cx + p.ringR * Math.cos(a), cy + p.ringR * Math.sin(a)]);
    m.models['star' + k] = s;
  }
  const slot = new makerjs.models.Slot([cx - 10, cy], [cx + 10, cy], 4);
  m.models.slot = slot;
  const label = new makerjs.models.Ring(p.ringR + 14, p.ringR + 13);   // engraved guide ring
  makerjs.model.move(label, [cx, cy]);
  label.layer = 'engrave';
  m.models.guide = label;
  return m;
}

const outIdx = process.argv.indexOf('--out');
const base = outIdx > 0 ? process.argv[outIdx + 1] : 'panel';
const model = panel(P);
for (const k of Object.keys(model.models)) if (k !== 'guide') model.models[k].layer = 'cut';   // laser: red = cut

const ext = makerjs.measure.modelExtents(model);
const chains = makerjs.model.findChains(model);
const closed = chains.filter((c) => c.endless).length;
console.log(`panel ${P.w}x${P.h} mm: extents [${ext.low.map((v) => v.toFixed(3))}] .. [${ext.high.map((v) => v.toFixed(3))}]`);
console.log(`  chains: ${chains.length} (${closed} closed); expected ${1 + 4 + P.stars + 1 + 2}`);
const ok = Math.abs(ext.high[0] - P.w) < 1e-9 && Math.abs(ext.high[1] - P.h) < 1e-9 &&
  closed === chains.length && chains.length === 1 + 4 + P.stars + 1 + 2;

const svg = makerjs.exporter.toSVG(model, {
  units: makerjs.unitType.Millimeter, strokeWidth: '0.2mm', fill: 'none',
  layerOptions: { engrave: { stroke: '#2f6db5' }, cut: { stroke: '#d0402a' } },
});
const dxf = makerjs.exporter.toDXF(model, { units: makerjs.unitType.Millimeter,
  layerOptions: { cut: { color: makerjs.exporter.colors.red }, engrave: { color: makerjs.exporter.colors.blue } } });
const count = (t) => dxf.split('\n').filter((l) => l.trim() === t).length;   // DXF entity census
const want = { LINE: 4 + 10 * P.stars + 2, ARC: 4 + 2, CIRCLE: 4 + 2 };
const got = { LINE: count('LINE'), ARC: count('ARC'), CIRCLE: count('CIRCLE') };
console.log(`  DXF entities ${JSON.stringify(got)} expected ${JSON.stringify(want)}`);
const dxfOk = Object.keys(want).every((k) => want[k] === got[k]);
fs.writeFileSync(base + '.svg', svg);
fs.writeFileSync(base + '.dxf', dxf);
console.log(`  wrote ${base}.svg (${svg.length} bytes), ${base}.dxf (${dxf.length} bytes)`);
if (!ok || !dxfOk) { console.error('FAIL: geometry check'); process.exit(1); }
