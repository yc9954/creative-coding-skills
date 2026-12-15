// The same 3D rigid-body scenes in Oimo.js (npm `oimo`, MIT) and Ammo.js (Bullet via Emscripten, npm
// `ammojs-typed`, MIT wrapper around zlib-licensed ammo.js), headless in Node with a fixed 1/60 s step.
// Measures what each engine does and checks it against numbers worked out here:
//   1. free fall: which integrator the trajectory follows (semi-implicit Euler, explicit Euler, exact)
//   2. bounce: how the two restitution values combine (product, sqrt of product, min, max, mean)
//   3. a resting stack of 5 boxes: stays up; drift and sink after 3 s
//   4. a domino row: all 12 fall; control: spaced wider than their height, only the first falls
//   5. same run twice: identical numbers
// Usage: node rigid3d_oimo_ammo.mjs --out rigid3d.png   (run `npm install` in ../scripts first)
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
const require = createRequire(new URL('../scripts/package.json', import.meta.url));
const OIMO = require('oimo');
const { createCanvas } = require('@napi-rs/canvas');
const AmmoInit = (await import(require.resolve('ammojs-typed'))).default;
const A = await AmmoInit();

const DT = 1 / 60, G = 9.8;
let fails = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fails++; };
const deg = (r) => r * 180 / Math.PI;

// ---- one tiny interface over both engines: box/sphere, step, read position + quaternion ----------
function oimoWorld() {
  const w = new OIMO.World({ timestep: DT, iterations: 10, broadphase: 2, worldscale: 1, random: false,
    info: false, gravity: [0, -G, 0] });
  return {
    name: 'Oimo.js',
    box(size, pos, o = {}) {
      return w.add({ type: 'box', size, pos, rot: [0, 0, o.rotZ || 0], move: !o.fixed, density: 1,
        friction: o.friction ?? 0.5, restitution: o.restitution ?? 0 });
    },
    sphere(r, pos, o = {}) {
      return w.add({ type: 'sphere', size: [r], pos, move: !o.fixed, density: 1,
        friction: o.friction ?? 0.5, restitution: o.restitution ?? 0 });
    },
    step() { w.step(); },
    pos(b) { const p = b.getPosition(); return [p.x, p.y, p.z]; },
    quat(b) { const q = b.getQuaternion(); return [q.x, q.y, q.z, q.w]; },
  };
}

function ammoWorld() {
  const cfg = new A.btDefaultCollisionConfiguration();
  const w = new A.btDiscreteDynamicsWorld(new A.btCollisionDispatcher(cfg), new A.btDbvtBroadphase(),
    new A.btSequentialImpulseConstraintSolver(), cfg);
  w.setGravity(new A.btVector3(0, -G, 0));
  function add(shape, mass, pos, o) {
    const t = new A.btTransform(); t.setIdentity();
    t.setOrigin(new A.btVector3(...pos));
    const a = (o.rotZ || 0) * Math.PI / 360;                    // half angle, degrees -> radians
    t.setRotation(new A.btQuaternion(0, 0, Math.sin(a), Math.cos(a)));
    const inertia = new A.btVector3(0, 0, 0);
    if (mass > 0) shape.calculateLocalInertia(mass, inertia);
    const b = new A.btRigidBody(new A.btRigidBodyConstructionInfo(mass, new A.btDefaultMotionState(t), shape, inertia));
    b.setFriction(o.friction ?? 0.5); b.setRestitution(o.restitution ?? 0);
    w.addRigidBody(b);
    return b;
  }
  return {
    name: 'Ammo.js',
    box(size, pos, o = {}) {
      const s = new A.btBoxShape(new A.btVector3(size[0] / 2, size[1] / 2, size[2] / 2));
      return add(s, o.fixed ? 0 : size[0] * size[1] * size[2], pos, o);   // density 1 like Oimo
    },
    sphere(r, pos, o = {}) {
      return add(new A.btSphereShape(r), o.fixed ? 0 : 4 / 3 * Math.PI * r ** 3, pos, o);
    },
    step() { w.stepSimulation(DT, 1, DT); },                    // exactly one fixed substep per call
    pos(b) { const p = b.getWorldTransform().getOrigin(); return [p.x(), p.y(), p.z()]; },
    quat(b) { const q = b.getWorldTransform().getRotation(); return [q.x(), q.y(), q.z(), q.w()]; },
  };
}
const ENGINES = [oimoWorld, ammoWorld];

// ---- scenes -------------------------------------------------------------------------------------
function freeFall(make) {
  const e = make(); const s = e.sphere(0.5, [0, 100, 0]);
  const ys = [];
  for (let n = 1; n <= 30; n++) { e.step(); ys.push(e.pos(s)[1]); }
  return ys;
}

const E_GROUND = 0.9, E_BALL = 0.5, H0 = 3.0, R = 0.5;
function bounce(make) {
  const e = make();
  e.box([20, 1, 20], [0, -0.5, 0], { fixed: true, restitution: E_GROUND });
  const s = e.sphere(R, [0, R + H0, 0], { restitution: E_BALL });
  const ys = [];
  for (let n = 0; n < 150; n++) { e.step(); ys.push(e.pos(s)[1] - R); }
  return ys;
}

function stack(make) {
  const e = make();
  e.box([20, 1, 20], [0, -0.5, 0], { fixed: true });
  const bs = [];
  for (let i = 0; i < 5; i++) bs.push(e.box([1, 1, 1], [0, 0.5 + i, 0]));
  for (let n = 0; n < 180; n++) e.step();
  return bs.map((b, i) => { const p = e.pos(b); return { drift: Math.hypot(p[0], p[2]), dy: p[1] - (0.5 + i) }; });
}

const N_DOM = 12, DOM = [0.1, 1.0, 0.5];
function dominoes(make, spacing, keep) {
  const e = make();
  e.box([40, 1, 20], [5, -0.5, 0], { fixed: true, friction: 0.6 });
  const bs = [];
  for (let i = 0; i < N_DOM; i++) {
    const rotZ = i === 0 ? -15 : 0;                            // first one leans toward +x
    const x = i * spacing + (i === 0 ? 0.5 * Math.sin(15 * Math.PI / 180) : 0);
    const y = i === 0 ? 0.5 * Math.cos(15 * Math.PI / 180) + 0.05 * Math.sin(15 * Math.PI / 180) : 0.5;
    bs.push(e.box(DOM, [x, y + 0.001, 0], { rotZ, friction: 0.4 }));
  }
  const frames = [];
  for (let n = 0; n <= 300; n++) {
    if (keep && n % 30 === 0) frames.push(bs.map((b) => ({ p: e.pos(b), q: e.quat(b) })));
    e.step();
  }
  const tilt = bs.map((b) => { const [x, , z] = e.quat(b); return deg(Math.acos(Math.max(-1, Math.min(1, 1 - 2 * (x * x + z * z))))); });
  return { tilt, frames };
}

// ---- checks -------------------------------------------------------------------------------------
const results = {};
for (const make of ENGINES) {
  const name = make().name; const r = (results[name] = {});

  const ys = freeFall(make);
  const law = {
    'semi-implicit Euler': (n) => 100 - G * DT * DT * n * (n + 1) / 2,
    'explicit Euler': (n) => 100 - G * DT * DT * n * (n - 1) / 2,
    'exact': (n) => 100 - G * (n * DT) ** 2 / 2,
  };
  const errs = Object.fromEntries(Object.entries(law).map(([k, f]) => [k, Math.max(...ys.map((y, i) => Math.abs(y - f(i + 1))))]));
  const best = Object.entries(errs).sort((a, b) => a[1] - b[1]);
  r.integrator = best[0][0];
  ok(best[0][1] < 1e-4 && best[1][1] > 1e-2, `${name} free fall follows ${best[0][0]} (max error ${best[0][1].toExponential(1)} m over 30 steps; ` +
    Object.entries(errs).filter(([k]) => k !== best[0][0]).map(([k, v]) => `${k} ${v.toFixed(3)}`).join(', ') + ')');

  const b = bounce(make); r.bounce = b;
  let k = b.findIndex((y, i) => i > 0 && b[i] > b[i - 1]);         // first step moving up again
  let peak = -1; for (let i = k; i < b.length && b[i] >= peak; i++) peak = b[i];
  const ratio = peak / H0;
  const rules = { product: E_GROUND * E_BALL, 'sqrt(product)': Math.sqrt(E_GROUND * E_BALL), min: Math.min(E_GROUND, E_BALL),
    max: Math.max(E_GROUND, E_BALL), mean: (E_GROUND + E_BALL) / 2 };
  const fit = Object.entries(rules).map(([k2, e]) => [k2, Math.abs(ratio - e * e)]).sort((a, c) => a[1] - c[1]);
  r.restitution = fit[0][0];
  ok(fit[0][1] < 0.02 && fit[1][1] > 0.025, `${name} bounce: peak after the first bounce is ${ratio.toFixed(3)} of the drop, ` +
    `which fits e = ${fit[0][0]} of ${E_GROUND} and ${E_BALL} (e^2 = ${(rules[fit[0][0]] ** 2).toFixed(3)}); next best ${fit[1][0]} off by ${fit[1][1].toFixed(3)}`);

  const st = stack(make);
  const drift = Math.max(...st.map((s) => s.drift)), sink = Math.max(...st.map((s) => Math.abs(s.dy)));
  r.stack = { drift, sink };
  ok(drift < 0.02 && sink < 0.03, `${name} stack of 5 boxes after 3 s stays up: horizontal drift ${(drift * 1000).toFixed(1)} mm (a perfectly centred stack still slides), ` +
    `largest height error ${(sink * 1000).toFixed(1)} mm`);

  const d = dominoes(make, 0.6, true); r.dom = d;
  const fallen = d.tilt.filter((t) => t > 60).length;
  ok(fallen === N_DOM, `${name} dominoes 0.6 m apart: ${fallen}/${N_DOM} tipped past 60 deg after 5 s (min tilt ${Math.min(...d.tilt).toFixed(0)} deg)`);
  const c = dominoes(make, 1.3, false);
  const fallenC = c.tilt.filter((t) => t > 60).length;
  ok(fallenC === 1 && c.tilt[0] > 60, `${name} control, 1.3 m apart (taller than the gap): ${fallenC} fell, the others stay at ` +
    `${Math.max(...c.tilt.slice(1)).toFixed(2)} deg or less`);

  const again = [freeFall(make), bounce(make), dominoes(make, 0.6, false).tilt];
  ok(JSON.stringify(again) === JSON.stringify([ys, b, d.tilt]), `${name} second run: identical numbers`);
}

// ---- figure: dominoes over time for both engines, bounce height vs time ------------------------
const out = process.argv[process.argv.indexOf('--out') + 1] || 'rigid3d.png';
const W = 960, H = 600, cv = createCanvas(W, H), g = cv.getContext('2d');
g.fillStyle = '#101018'; g.fillRect(0, 0, W, H);
g.font = '14px sans-serif';
Object.values(results).forEach((r, k) => {
  const name = Object.keys(results)[k], ox = 30 + k * 470, oy = 200, S = 52;
  g.fillStyle = '#ddd'; g.fillText(`${name}: 12 dominoes, side view every 0.5 s`, ox, 24);
  g.strokeStyle = '#555'; g.beginPath(); g.moveTo(ox - 10, oy); g.lineTo(ox + 440, oy); g.stroke();
  r.dom.frames.forEach((fr, fi) => {
    const a = 0.25 + 0.75 * fi / (r.dom.frames.length - 1);
    g.strokeStyle = `hsla(${200 + fi * 12}, 80%, 65%, ${a})`;
    for (const { p, q } of fr) {
      const ang = 2 * Math.atan2(q[2], q[3]);                    // rotation about z
      g.save(); g.translate(ox + 10 + p[0] * S, oy - p[1] * S); g.rotate(-ang);
      g.strokeRect(-DOM[0] / 2 * S, -DOM[1] / 2 * S, DOM[0] * S, DOM[1] * S); g.restore();
    }
  });
});
const px0 = 60, py0 = 560, sx = 830 / 150, sy = 260 / 3.2;
g.fillStyle = '#ddd'; g.fillText('bounce: sphere bottom height (m) vs step, drop 3 m, e_ground 0.9, e_ball 0.5; dashed: product and sqrt rules', px0, 290);
g.strokeStyle = '#555'; g.beginPath(); g.moveTo(px0, py0); g.lineTo(px0 + 830, py0); g.moveTo(px0, py0); g.lineTo(px0, py0 - 260); g.stroke();
const cols = ['#ff8a5c', '#5cc8ff'];
Object.values(results).forEach((r, k) => {
  g.strokeStyle = cols[k]; g.lineWidth = 2; g.beginPath();
  r.bounce.forEach((y, i) => (i ? g.lineTo : g.moveTo).call(g, px0 + i * sx, py0 - y * sy)); g.stroke();
  g.fillStyle = cols[k]; g.fillText(`${Object.keys(results)[k]} (${r.restitution})`, px0 + 600, 330 + k * 20);
});
g.lineWidth = 1; g.setLineDash([4, 4]); g.strokeStyle = '#999';
for (const e of [E_GROUND * E_BALL, Math.sqrt(E_GROUND * E_BALL)]) { const y = py0 - 3 * e * e * sy; g.beginPath(); g.moveTo(px0, y); g.lineTo(px0 + 830, y); g.stroke(); }
writeFileSync(out, cv.toBuffer('image/png'));
console.log('figure ->', out);
console.log(fails ? `rigid3d: ${fails} FAILED` : 'rigid3d: ALL PASSED');
process.exit(fails ? 1 : 0);
