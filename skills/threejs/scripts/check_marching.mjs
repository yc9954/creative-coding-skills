#!/usr/bin/env node
// Checks for three's MarchingCubes addon (r162, the headless harness version): the mesh it builds is read
// straight from its buffers in plain Node (no GL) and compared with closed forms.
//   node check_marching.mjs
// Facts used, from the addon's source and the three.js docs page: the field lives on a resolution^3 grid,
// addBall(x, y, z, strength, subtract) takes x, y, z in 0..1 of the grid and adds strength / d^2 - subtract
// where that is positive (d also in grid units over resolution), the surface is where the field equals
// `isolation` (default 80), the mesh spans -1..1 in object space, it is a triangle soup with at most
// maxPolyCount triangles (default 10000), and vertex normals are central differences of the field.
import path from 'node:path';

const here = path.dirname(new URL(import.meta.url).pathname);
const THREE = await import(path.join(here, 'node_modules/three/build/three.module.js'));
const { MarchingCubes } = await import(path.join(here, 'node_modules/three/examples/jsm/objects/MarchingCubes.js'));
let bad = 0, total = 0;
const check = (ok, msg) => { total++; console.log((ok ? 'OK   ' : 'FAIL ') + msg); if (!ok) bad++; };

const mat = new THREE.MeshStandardMaterial();
function build(res, balls, { maxPoly = 400000, iso = 80, reset = true, mc = null } = {}) {
  mc = mc ?? new MarchingCubes(res, mat, false, false, maxPoly);
  mc.isolation = iso;
  if (reset) mc.reset();
  for (const b of balls) mc.addBall(...b);
  mc.update();
  return mc;
}
function soup(mc) {
  const n = Math.min(mc.count, mc.positionArray.length / 3);      // vertices actually stored
  return { P: mc.positionArray.subarray(0, n * 3), N: mc.normalArray.subarray(0, n * 3), tris: n / 3, wanted: mc.count / 3 };
}
function measures({ P, tris }) {
  let A = 0, V = 0;
  for (let t = 0; t < tris; t++) {
    const o = 9 * t;
    const ax = P[o], ay = P[o + 1], az = P[o + 2], bx = P[o + 3], by = P[o + 4], bz = P[o + 5], cx = P[o + 6], cy = P[o + 7], cz = P[o + 8];
    const ux = bx - ax, uy = by - ay, uz = bz - az, vx = cx - ax, vy = cy - ay, vz = cz - az;
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    A += 0.5 * Math.hypot(nx, ny, nz);
    V += (ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)) / 6;
  }
  return { A, V };
}
function weld({ P, tris }) {               // shared vertices by position, then Euler characteristic and edge use
  const id = new Map(); const f = [];
  const key = (i) => `${Math.round(P[i] * 1e5)},${Math.round(P[i + 1] * 1e5)},${Math.round(P[i + 2] * 1e5)}`;
  for (let v = 0; v < tris * 3; v++) { const k = key(3 * v); if (!id.has(k)) id.set(k, id.size); f.push(id.get(k)); }
  const edges = new Map(); let degenerate = 0;
  for (let t = 0; t < tris; t++) {
    const a = f[3 * t], b = f[3 * t + 1], c = f[3 * t + 2];
    if (a === b || b === c || a === c) { degenerate++; continue; }
    for (const [u, v] of [[a, b], [b, c], [c, a]]) { const k = u < v ? `${u},${v}` : `${v},${u}`; edges.set(k, (edges.get(k) ?? 0) + 1); }
  }
  const counts = [...edges.values()];
  const used = new Set(f);
  return { chi: used.size - edges.size + (tris - degenerate), closed: counts.every((c) => c === 2), V: used.size, degenerate };
}

// 1. one ball: radius in object space = 2 sqrt(strength / (subtract + isolation)); convergence with resolution
const s = 8.28, sub = 12, r = 2 * Math.sqrt(s / (sub + 80));
const rows = [];
for (const res of [24, 48, 96]) {
  const m = soup(build(res, [[0.5, 0.5, 0.5, s, sub]]));
  rows.push({ res, ...measures(m), tris: m.tris, top: weld(m) });
}
const A0 = 4 * Math.PI * r * r, V0 = 4 / 3 * Math.PI * r ** 3;
const ea = rows.map((x) => x.A / A0 - 1), ev = rows.map((x) => x.V / V0 - 1);
check(Math.abs(ev[2]) < 0.01 && Math.abs(ev[2]) < Math.abs(ev[0]) && rows.every((x) => x.top.chi === 2 && x.top.closed),
  `one ball (strength ${s}, subtract ${sub}, isolation 80): surface radius 2 sqrt(s / (subtract + isolation)) = ${r.toFixed(4)} in ` +
  `object space; area error ${ea.map((e) => (100 * e).toFixed(2) + '%').join(' / ')}, volume error ` +
  `${ev.map((e) => (100 * e).toFixed(2) + '%').join(' / ')} at resolution 24 / 48 / 96 (${rows.map((x) => x.tris).join(' / ')} triangles); ` +
  `welded, every mesh is closed with V - E + F = 2`);

// 2. winding and normals: vertex normals point out of the ball; triangle winding agrees with them
{
  const m = soup(build(48, [[0.5, 0.5, 0.5, s, sub]]));
  let worst = 0, sum = 0, agree = 0;
  for (let v = 0; v < m.tris * 3; v++) {
    const px = m.P[3 * v], py = m.P[3 * v + 1], pz = m.P[3 * v + 2];
    const nx = m.N[3 * v], ny = m.N[3 * v + 1], nz = m.N[3 * v + 2];
    const c = (px * nx + py * ny + pz * nz) / (Math.hypot(px, py, pz) * Math.hypot(nx, ny, nz));
    const ang = Math.acos(Math.min(1, c)) * 180 / Math.PI;
    worst = Math.max(worst, ang); sum += ang;
  }
  for (let t = 0; t < m.tris; t++) {
    const o = 9 * t, P = m.P;
    const ux = P[o + 3] - P[o], uy = P[o + 4] - P[o + 1], uz = P[o + 5] - P[o + 2];
    const vx = P[o + 6] - P[o], vy = P[o + 7] - P[o + 1], vz = P[o + 8] - P[o + 2];
    const fx = uy * vz - uz * vy, fy = uz * vx - ux * vz, fz = ux * vy - uy * vx;
    if (fx * m.N[o] + fy * m.N[o + 1] + fz * m.N[o + 2] > 0) agree++;
  }
  check(worst < 5 && agree === m.tris,
    `normals (central differences of the field, unnormalised in the buffer): mean ${(sum / (m.tris * 3)).toFixed(2)} deg, worst ` +
    `${worst.toFixed(2)} deg from the true radial normal at resolution 48; all ${m.tris} triangles wind counter-clockwise seen ` +
    `from outside, so the default FrontSide material draws them`);
}

// 3. the triangle budget: more triangles than maxPolyCount are dropped without any error
{
  const mc = build(96, [[0.5, 0.5, 0.5, s, sub]], { maxPoly: 10000 });
  const m = soup(mc);
  const vol = measures(m).V;
  check(m.wanted > 10000 && m.tris === 10000 && vol < 0.8 * V0,
    `default maxPolyCount 10000 at resolution 96: the ball needs ${m.wanted} triangles, the buffers hold ${m.tris}; count still ` +
    `reports ${mc.count} vertices, one console warning and no exception, so ${(100 * (1 - m.tris / m.wanted)).toFixed(0)}% of the surface is silently ` +
    `missing (enclosed volume ${(100 * vol / V0).toFixed(0)}% of the ball). Size maxPolyCount for the largest frame`);
}

// 4. reset(): without it the field accumulates frame after frame
{
  const mc = build(48, [[0.5, 0.5, 0.5, s, sub]]);
  const v1 = measures(soup(mc)).V;
  build(48, [[0.5, 0.5, 0.5, s, sub]], { reset: false, mc });
  const v2 = measures(soup(mc)).V;
  // two copies: 2 s / d^2 - 2 subtract = 80  ->  d = sqrt(2 s / (2 subtract + 80))
  const r2 = 2 * Math.sqrt(2 * s / (2 * sub + 80));
  const ratio = v2 / v1, predicted = (r2 / r) ** 3;
  check(Math.abs(ratio / predicted - 1) < 0.03,
    `forgetting reset() between frames adds the ball again: volume x${ratio.toFixed(3)} after one extra update, vs ` +
    `(r2 / r)^3 = ${predicted.toFixed(3)} for two summed copies; the blob keeps growing every frame`);
}

// 5. two balls fuse when the midpoint field reaches the isolation
{
  // equal balls at distance D (grid units / resolution): midpoint field 2 (s / (D/2)^2 - subtract)
  const s2 = 2.0;                // smaller balls, so both stay inside the grid
  const Dmerge = 2 * Math.sqrt(2 * s2 / (80 + 2 * sub));
  const comps = (D) => {
    const m = soup(build(64, [[0.5 - D / 2, 0.5, 0.5, s2, sub], [0.5 + D / 2, 0.5, 0.5, s2, sub]]));
    return weld(m).chi;          // two spheres: chi 4, one blob: chi 2
  };
  const apart = comps(Dmerge * 1.06), joined = comps(Dmerge * 0.94);
  check(apart === 4 && joined === 2,
    `two equal balls fuse when 2 (s / (D/2)^2 - subtract) reaches the isolation, D = ${Dmerge.toFixed(4)}: at 1.06 D they are ` +
    `two closed pieces (chi ${apart}), at 0.94 D one blob (chi ${joined})`);
}

// 6. speed: one update at resolution 64 with 8 balls, as in the example
{
  const balls = Array.from({ length: 8 }, (_, i) => [0.5 + 0.25 * Math.cos(i), 0.5 + 0.2 * Math.sin(1.7 * i), 0.5 + 0.2 * Math.cos(2.3 * i), 1.2, 12]);
  const mc = new MarchingCubes(64, mat, false, false, 200000);
  const t0 = performance.now();
  for (let k = 0; k < 5; k++) build(64, balls, { mc });
  const ms = (performance.now() - t0) / 5;
  check(ms < 2000, `resolution 64 with 8 balls: reset + addBall x 8 + update in ${ms.toFixed(0)} ms per frame on the CPU ` +
    `(${soup(mc).tris} triangles); the field is size^3, so resolution 128 costs about 8x`);
}

console.log(bad ? `check_marching: ${bad} of ${total} FAILED` : `check_marching: all ${total} passed`);
process.exit(bad ? 1 : 0);
