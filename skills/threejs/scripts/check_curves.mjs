#!/usr/bin/env node
// Checks for curves, tubes, fat lines and raycasting in three r162 (the headless harness version).
//   node check_curves.mjs            (renders tests/line-widths.html through render.mjs for the pixel part)
// Math parts run in plain Node (no GL); the line-width part reads pixels from a headless render.
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import os from 'node:os';
import fs from 'node:fs';

const here = path.dirname(new URL(import.meta.url).pathname);
const require = createRequire(path.join(here, 'package.json'));
const THREE = await import(path.join(here, 'node_modules/three/build/three.module.js'));
const { loadImage, createCanvas } = require('@napi-rs/canvas');
const V = (x, y, z = 0) => new THREE.Vector3(x, y, z);
let bad = 0, total = 0;
const check = (ok, msg) => { total++; console.log((ok ? 'OK   ' : 'FAIL ') + msg); if (!ok) bad++; };

// 1. Catmull-Rom curves pass through their points: open curves at t = i / (n - 1), closed at t = i / n
const pts = [V(0, 0, 0), V(3, 0, 0), V(3.2, 2, 0), V(0, 4, 1), V(-2, 1, 0)];
let pass = 0;
for (const type of ['centripetal', 'chordal', 'catmullrom']) {
  for (const closed of [false, true]) {
    const c = new THREE.CatmullRomCurve3(pts, closed, type, 0.5);
    const n = closed ? pts.length : pts.length - 1;
    pass = Math.max(pass, ...pts.map((p, i) => c.getPoint(i / n).distanceTo(p)));
  }
}
check(pass < 1e-12, `CatmullRomCurve3 (centripetal, chordal, catmullrom; open and closed) passes through every control point at t = i/(n-1) or i/n (max ${pass.toExponential(0)})`);

// 2. overshoot with uneven spacing: two close points between two far ones
const uneven = [V(0, 0), V(1, 2), V(1.2, 2), V(2.2, 0)];
const peak = {};
for (const type of ['catmullrom', 'centripetal', 'chordal']) {
  const c = new THREE.CatmullRomCurve3(uneven, false, type, 0.5);
  let m = -Infinity;
  for (let i = 0; i <= 600; i++) m = Math.max(m, c.getPoint(1 / 3 + i / 1800).y);
  peak[type] = m;
}
check(peak.catmullrom > 2.2 && peak.centripetal < 2.05 && peak.chordal < peak.centripetal,
  `between two close control points at y = 2 the uniform curve ('catmullrom', tension 0.5) bulges to y ${peak.catmullrom.toFixed(4)}, ` +
  `centripetal (the default) to ${peak.centripetal.toFixed(4)}, chordal to ${peak.chordal.toFixed(4)}`);

// 3. even spacing: getSpacedPoints (arc length) vs getPoints (parameter)
const k = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
const spread = (P) => { const d = P.slice(1).map((p, i) => p.distanceTo(P[i])); const m = d.reduce((a, b) => a + b) / d.length; return (Math.max(...d) - Math.min(...d)) / m; };
const sP = spread(k.getPoints(50));
const sS = spread(k.getSpacedPoints(50));
k.arcLengthDivisions = 20000; k.updateArcLengths();
const sS2 = spread(k.getSpacedPoints(50));
const L200 = new THREE.CatmullRomCurve3(pts, false, 'centripetal').getLength();
check(sP > 0.5 && sS < 0.01 && sS2 < sS,
  `51 points by parameter (getPoints) vary ${(100 * sP).toFixed(0)}% in spacing; by arc length (getSpacedPoints, arcLengthDivisions 200) ` +
  `${(100 * sS).toFixed(2)}%, with 20000 divisions ${(100 * sS2).toFixed(2)}% (the rest is chord vs arc on bends); length ${L200.toFixed(4)} with 200 divisions vs ${k.getLength().toFixed(4)}`);

// 4. TubeGeometry: ring sizes, radius and frames
const TS = 120, RS = 24, R = 0.3;
const tube = new THREE.TubeGeometry(k, TS, R, RS, false);
const pos = tube.attributes.position, nor = tube.attributes.normal;
let rErr = 0, nErr = 0, tErr = 0;
for (let i = 0; i <= TS; i++) {
  const c = k.getPointAt(i / TS), t = k.getTangentAt(i / TS);
  for (let j = 0; j <= RS; j++) {
    const idx = i * (RS + 1) + j;
    const p = V(pos.getX(idx), pos.getY(idx), pos.getZ(idx)), n = V(nor.getX(idx), nor.getY(idx), nor.getZ(idx));
    rErr = Math.max(rErr, Math.abs(p.distanceTo(c) - R));
    nErr = Math.max(nErr, Math.abs(n.length() - 1), p.clone().sub(c).normalize().distanceTo(n));
    tErr = Math.max(tErr, Math.abs(n.dot(t)));
  }
}
const fr = k.computeFrenetFrames(TS, false);
let ortho = 0;
for (let i = 0; i <= TS; i++) ortho = Math.max(ortho, Math.abs(fr.tangents[i].dot(fr.normals[i])), Math.abs(fr.tangents[i].dot(fr.binormals[i])), Math.abs(fr.normals[i].dot(fr.binormals[i])));
check(pos.count === (TS + 1) * (RS + 1) && rErr < 1e-6 && nErr < 1e-6 && tErr < 1e-6 && ortho < 1e-6,
  `TubeGeometry(curve, ${TS}, ${R}, ${RS}): ${pos.count} vertices = (tubular + 1)(radial + 1), every ring vertex ${R} from curve.getPointAt(i/${TS}) ` +
  `(max error ${rErr.toExponential(0)}), normals unit and radial (${nErr.toExponential(0)}), perpendicular to the tangent (${tErr.toExponential(0)}), Frenet frames orthonormal (${ortho.toExponential(0)})`);

// 5. raycasting against a tube
const straight = new THREE.Mesh(new THREE.TubeGeometry(new THREE.LineCurve3(V(-5, 0, 0), V(5, 0, 0)), 8, 1, 64), new THREE.MeshBasicMaterial());
straight.updateMatrixWorld();
const rc = new THREE.Raycaster(V(0.3, 0, 10), V(0, 0, -1));
const hits = rc.intersectObject(straight);
straight.material.side = THREE.DoubleSide;
const both = rc.intersectObject(straight);
const facet = 1 - Math.cos(Math.PI / 64);
check(hits.length === 1 && Math.abs(hits[0].distance - 9) <= facet + 1e-9 && hits[0].face && hits[0].uv
  && both.length === 2 && Math.abs(both[0].distance - 9) <= facet + 1e-9 && Math.abs(both[1].distance - 11) <= facet + 1e-9,
  `Raycaster through a radius-1 tube (64 sides) along x: with the default FrontSide material 1 hit at ${hits[0]?.distance.toFixed(5)} (the far wall faces away), ` +
  `with DoubleSide ${both.length} hits at ${both.map((h) => h.distance.toFixed(5)).join(' and ')} (cylinder: 9 and 11, facet tolerance ${facet.toFixed(5)}), sorted near to far, with face and uv`);

// 6. pixels: Line2 widths, LineBasicMaterial and a tube, through the headless renderer
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'curves-'));
const png = path.join(tmp, 'lw.png');
const r = spawnSync(process.execPath, [path.join(here, 'render.mjs'), path.join(here, 'tests/line-widths.html'), '--out', png, '--size', '400x300'], { encoding: 'utf8' });
if (r.status !== 0) { console.log(r.stdout, r.stderr); check(false, 'line-widths render'); }
else {
  const img = await loadImage(fs.readFileSync(png));
  const cv = createCanvas(img.width, img.height); const ctx = cv.getContext('2d'); ctx.drawImage(img, 0, 0);
  const d = ctx.getImageData(0, 0, img.width, img.height).data;
  const runs = (x) => { const out = []; let s = -1; for (let y = 0; y <= img.height; y++) { const on = y < img.height && d[(y * img.width + x) * 4] > 128; if (on && s < 0) s = y; if (!on && s >= 0) { out.push([s, y - s]); s = -1; } } return out; };
  const left = runs(100), right = runs(280);
  const gl = require('gl')(2, 2);
  const range = gl ? Array.from(gl.getParameter(gl.ALIASED_LINE_WIDTH_RANGE)) : null;
  check(JSON.stringify(left) === JSON.stringify([[66, 9], [146, 9], [228, 4]]) && JSON.stringify(right) === JSON.stringify([[138, 24]]),
    `pixels (orthographic camera, 1 unit = 1 px): Line2 linewidth 9 and 4 draw ${left[0]?.[1]} and ${left[2]?.[1]} px bands centred on their lines, a radius-12 tube ${right[0]?.[1]} px; ` +
    `LineBasicMaterial linewidth 9 also draws ${left[1]?.[1]} px here because three passes it to gl.lineWidth and headless-gl allows widths ${range ? range.join('-') : '?'}, ` +
    'while three documents WebGL lines as always 1 px, so only Line2 or tubes are portable');
}
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`${total - bad}/${total} checks passed`);
process.exit(bad ? 1 : 0);
