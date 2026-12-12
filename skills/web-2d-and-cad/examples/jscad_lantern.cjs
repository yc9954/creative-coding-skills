// JSCAD parametric lantern shade -> ASCII STL for 3D printing.
// Hollow cylinder (wall + floor) with rows of round windows cut through the wall, then a twisted
// rib band added by union. Prints JSCAD's own volume so stl_tool.py can cross-check the STL.
// Usage: node jscad_lantern.cjs --out lantern.stl
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const { primitives, booleans, transforms, measurements, extrusions, modifiers } = req('@jscad/modeling');
const stlSerializer = req('@jscad/stl-serializer');
const { cylinder, circle } = primitives;
const { subtract, union } = booleans;
const { rotate, translate } = transforms;

const P = { r: 30, h: 70, wall: 2.4, floor: 3, rows: 4, perRow: 10, hole: 4.2, seg: 72 };

function lantern(p) {
  const outer = cylinder({ radius: p.r, height: p.h, center: [0, 0, p.h / 2], segments: p.seg });
  const inner = cylinder({ radius: p.r - p.wall, height: p.h, center: [0, 0, p.h / 2 + p.floor], segments: p.seg });
  let shell = subtract(outer, inner);
  const holes = [];
  for (let row = 0; row < p.rows; row++) {
    const z = p.floor + 10 + row * ((p.h - p.floor - 20) / (p.rows - 1));
    for (let k = 0; k < p.perRow; k++) {
      const a = (2 * Math.PI * (k + (row % 2) * 0.5)) / p.perRow;   // staggered rows
      const drill = cylinder({ radius: p.hole, height: p.wall * 4, segments: 24 });
      holes.push(translate([p.r * Math.cos(a), p.r * Math.sin(a), z], rotate([0, Math.PI / 2, a], drill)));
    }
  }
  shell = subtract(shell, ...holes);
  // decorative twisted band near the rim: a thin ring profile extruded with a twist
  const ring = subtract(circle({ radius: p.r + 1.2, segments: p.seg }), circle({ radius: p.r - 0.5, segments: p.seg }));
  const band = translate([0, 0, p.h - 6], extrusions.extrudeLinear({ height: 4, twistAngle: Math.PI / 12, twistSteps: 4 }, ring));
  return union(shell, band);
}

const outIdx = process.argv.indexOf('--out');
const out = outIdx > 0 ? process.argv[outIdx + 1] : 'lantern.stl';
// CSG booleans leave T-junctions (a vertex lying on a neighbour's edge, no shared edge): slicers
// usually cope, but the mesh fails a strict edge-pairing test. stl_tool.py --allow-tjunctions checks
// closure (sum of face vector areas ~ 0) instead. generalize() triangulates for the STL writer.
const solid = modifiers.generalize({ snap: true, triangulate: true }, lantern(P));
const vol = measurements.measureVolume(solid);
const bb = measurements.measureBoundingBox(solid);
fs.writeFileSync(out, stlSerializer.serialize({ binary: false }, solid).join(''));
console.log(`lantern r=${P.r} h=${P.h} wall=${P.wall}: ${P.rows * P.perRow} windows`);
console.log(`  JSCAD measureVolume ${vol.toFixed(4)} mm^3, bbox ${JSON.stringify(bb.map((v) => v.map((x) => +x.toFixed(3))))}`);
console.log(`  wrote ${out}`);
