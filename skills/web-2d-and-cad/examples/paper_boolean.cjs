// Paper.js boolean operations, headless via paper-jsdom (no canvas needed for geometry + SVG export).
// Checks every boolean area against the analytic value, then exports an SVG poster of a
// "venn knot": three circles combined with unite / intersect / subtract / exclude.
// Paper circles are 4 cubic Beziers, so r=100 has area 31424.7 vs pi r^2 = 31415.9 (+0.028 %):
// compare against the Bezier circle area, not pi r^2.
// Usage: node paper_boolean.cjs --out booleans.svg
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const paper = req('paper-jsdom');

const W = 1200, H = 420;
paper.setup(new paper.Size(W, H));
const { Path, Point, Color, Group } = paper;

const BEZ = 31424.71 / 31415.93;   // Bezier circle / exact circle area, re-measured by the last check
const circleArea = (r) => Math.PI * r * r * BEZ;
// lens (intersection of two circles radius r, centre distance d), exact formula
const lens = (r, d) => 2 * r * r * Math.acos(d / (2 * r)) - (d / 2) * Math.sqrt(4 * r * r - d * d);

const r = 80, d = 80;
const rows = [];
function check(name, item, expected, tol) {
  const got = Math.abs(item.area);
  const rel = Math.abs(got - expected) / expected;
  rows.push({ name, got, expected, rel, ok: rel < tol });
}

const panels = [
  ['unite', (a, b) => a.unite(b), 2 * circleArea(r) - lens(r, d)],
  ['intersect', (a, b) => a.intersect(b), lens(r, d)],
  ['subtract', (a, b) => a.subtract(b), circleArea(r) - lens(r, d)],
  ['exclude', (a, b) => a.exclude(b), 2 * circleArea(r) - 2 * lens(r, d)],
];
const pal = ['#e4572e', '#17bebb', '#ffc914', '#76b041'];
panels.forEach(([name, op, expected], i) => {
  const cx = 150 + i * 300, cy = 190;
  const a = new Path.Circle(new Point(cx - d / 2, cy), r);
  const b = new Path.Circle(new Point(cx + d / 2, cy), r);
  const res = op(a, b);
  check(name, res, expected, 2e-3);                    // lens uses exact arcs: Bezier error ~3e-4
  for (const g of [a, b]) { g.strokeColor = new Color('#2b2d42'); g.dashArray = [4, 5]; g.strokeWidth = 1.2; }
  res.fillColor = new Color(pal[i]);
  res.strokeColor = new Color('#2b2d42');
  res.strokeWidth = 2;
  res.bringToFront();
  const t = new paper.PointText(new Point(cx, 330));
  t.content = name; t.justification = 'center'; t.fontSize = 26; t.fontFamily = 'sans-serif';
  t.fillColor = new Color('#2b2d42');
});

// exact polygon case: square 200x200 minus rotated square -> analytic area (no Bezier error)
const sq = new Path.Rectangle(new Point(0, 0), new Point(200, 200));
const dia = new Path.RegularPolygon(new Point(100, 100), 4, 100);   // diamond, area 2*100^2
const ring = sq.subtract(dia);
check('square - diamond (polygons)', ring, 200 * 200 - 2 * 100 * 100, 1e-9);
ring.remove(); sq.remove(); dia.remove();
// exact circle area check, the calibration used above
const c100 = new Path.Circle(new Point(0, 0), 100);
check('Bezier circle r=100 vs pi r^2', c100, Math.PI * 100 * 100, 5e-4); c100.remove();

const outIdx = process.argv.indexOf('--out');
const out = outIdx > 0 ? process.argv[outIdx + 1] : 'booleans.svg';
const bg = new Path.Rectangle(new Point(0, 0), new Point(W, H));
bg.fillColor = new Color('#f6f3ec'); bg.sendToBack();
const svg = paper.project.exportSVG({ asString: true });
fs.writeFileSync(out, `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">` +
  svg.replace(/^<svg[^>]*>/, ''));
let ok = true;
for (const x of rows) {
  console.log(`  ${x.name.padEnd(30)} area ${x.got.toFixed(2).padStart(10)}  expected ${x.expected.toFixed(2).padStart(10)}  rel ${x.rel.toExponential(2)} ${x.ok ? 'ok' : 'FAIL'}`);
  ok = ok && x.ok;
}
console.log(`  paths in SVG: ${(svg.match(/<path/g) || []).length + (svg.match(/<circle/g) || []).length}; wrote ${out}`);
process.exit(ok ? 0 : 1);
