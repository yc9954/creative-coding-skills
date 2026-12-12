// JSCAD twisted star vase -> ASCII STL. Boolean-free (a single extrudeLinear), so the mesh is strictly
// manifold; prints the analytic volume (star area x height) for stl_tool.py --expect-volume.
// A twist keeps every cross-section congruent (Cavalieri), so volume = area * h up to the facets.
// Print it in "vase mode" (spiral, single wall) or as a solid paperweight.
// Usage: node jscad_twist_vase.cjs --out vase.stl
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const { primitives, extrusions, measurements, modifiers } = req('@jscad/modeling');
const stlSerializer = req('@jscad/stl-serializer');

const P = { points: 7, outer: 30, inner: 19, h: 90, twist: Math.PI / 2, steps: 60 };

const star = primitives.star({ vertices: P.points, outerRadius: P.outer, innerRadius: P.inner });
const vase = extrusions.extrudeLinear({ height: P.h, twistAngle: P.twist, twistSteps: P.steps }, star);
const solid = modifiers.generalize({ triangulate: true }, vase);

// star polygon = 2n triangles (centre, outer_k, inner_k): area = n * R * r * sin(pi / n)
const area = P.points * P.outer * P.inner * Math.sin(Math.PI / P.points);
const analytic = area * P.h;
const vol = measurements.measureVolume(solid);

const outIdx = process.argv.indexOf('--out');
const out = outIdx > 0 ? process.argv[outIdx + 1] : 'vase.stl';
fs.writeFileSync(out, stlSerializer.serialize({ binary: false }, solid).join(''));
console.log(`twist vase: ${P.points}-point star R=${P.outer} r=${P.inner}, h=${P.h}, twist ${(P.twist * 180 / Math.PI).toFixed(0)} deg in ${P.steps} steps`);
console.log(`  analytic volume ${analytic.toFixed(4)} mm^3, JSCAD measureVolume ${vol.toFixed(4)} (rel ${(Math.abs(vol - analytic) / analytic).toExponential(2)})`);
console.log(`  wrote ${out}`);
// side quads are non-planar and split along one diagonal every step, so the error is first order:
// 15 steps 1.8e-2, 60 steps 4.2e-3, 240 steps 1.0e-3 (measured)
if (Math.abs(vol - analytic) / analytic > 1e-2) process.exit(1);
