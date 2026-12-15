// The same 3D rigid-body scenes as rigid3d_oimo_ammo.mjs, run in Rapier (npm @dimforge/rapier3d-compat,
// Apache-2.0, Rust compiled to WASM) and cannon-es (npm cannon-es, MIT), headless in Node, fixed 1/60 s step.
// Measures each engine and checks it against numbers worked out here:
//   1. free fall: which integrator the trajectory follows (semi-implicit Euler, explicit Euler, exact)
//   2. bounce: how the two restitution values combine (product, sqrt of product, min, max, mean)
//      control: switch the rule (Rapier: Multiply on both colliders; cannon-es: a ContactMaterial with e = 0.5)
//   3. a resting stack of 5 boxes: stays up; drift and sink after 3 s
//   4. a domino row: all 12 fall; control: spaced wider than their height, only the first falls
//   5. same run twice: identical numbers
// The scene code is repeated here on purpose so each file runs alone.
// Usage: node rigid3d_rapier_cannon.mjs --out rigid3d_rc.png   (run `npm install` in ../scripts first)
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
const require = createRequire(new URL('../scripts/package.json', import.meta.url));
const CANNON = require('cannon-es');
const { createCanvas } = require('@napi-rs/canvas');
const RAPIER = require('@dimforge/rapier3d-compat');
await RAPIER.init();

const DT = 1 / 60, G = 9.8;
let fails = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fails++; };
const deg = (r) => r * 180 / Math.PI;
const zquat = (rotZ = 0) => { const a = rotZ * Math.PI / 360; return [0, 0, Math.sin(a), Math.cos(a)]; };

// ---- one tiny interface over both engines: box/sphere, step, read position + quaternion ----------
// o.combine (Rapier only): restitution combine rule name; o.contactE (cannon-es only): use a shared
// material with no restitution of its own and a ContactMaterial that sets e for the pair.
function rapierWorld(opt = {}) {
  const w = new RAPIER.World({ x: 0, y: -G, z: 0 });
  w.timestep = DT;
  if (opt.solverIters) w.integrationParameters.numSolverIterations = opt.solverIters;
  function add(cd, pos, o) {
    const [x, y, z, qw] = zquat(o.rotZ);
    const rb = w.createRigidBody((o.fixed ? RAPIER.RigidBodyDesc.fixed() : RAPIER.RigidBodyDesc.dynamic())
      .setTranslation(...pos).setRotation({ x, y, z, w: qw }));
    cd.setDensity(1).setFriction(o.friction ?? 0.5).setRestitution(o.restitution ?? 0);
    if (o.combine) cd.setRestitutionCombineRule(RAPIER.CoefficientCombineRule[o.combine]);
    w.createCollider(cd, rb);
    return rb;
  }
  return {
    name: 'Rapier', solverIters: w.integrationParameters.numSolverIterations,
    control: { opts: { combine: 'Multiply' }, label: 'Multiply rule set on both colliders', e: E_GROUND * E_BALL },
    box(size, pos, o = {}) { return add(RAPIER.ColliderDesc.cuboid(size[0] / 2, size[1] / 2, size[2] / 2), pos, o); },
    sphere(r, pos, o = {}) { return add(RAPIER.ColliderDesc.ball(r), pos, o); },
    step() { w.step(); },
    pos(b) { const p = b.translation(); return [p.x, p.y, p.z]; },
    quat(b) { const q = b.rotation(); return [q.x, q.y, q.z, q.w]; },
  };
}

function cannonWorld(opt = {}) {
  const w = new CANNON.World({ gravity: new CANNON.Vec3(0, -G, 0) });
  if (opt.iters) w.solver.iterations = opt.iters;
  const relax = (cm) => { if (opt.relax) cm.contactEquationRelaxation = opt.relax; return cm; };
  relax(w.defaultContactMaterial);
  let shared = null;
  function add(shape, mass, pos, o) {
    let material;
    if (o.contactE !== undefined) {
      if (!shared) {
        shared = new CANNON.Material('shared');                 // friction and restitution stay -1 (unset)
        w.addContactMaterial(relax(new CANNON.ContactMaterial(shared, shared, { friction: 0.5, restitution: o.contactE })));
      }
      material = shared;
    } else {
      material = new CANNON.Material({ friction: o.friction ?? 0.5, restitution: o.restitution ?? 0 });
    }
    const b = new CANNON.Body({ mass: o.fixed ? 0 : mass, shape, material,
      position: new CANNON.Vec3(...pos), quaternion: new CANNON.Quaternion(...zquat(o.rotZ)) });
    if (!opt.keepDamping) { b.linearDamping = 0; b.angularDamping = 0; }   // defaults are 0.01, see check
    w.addBody(b);
    return b;
  }
  return {
    name: 'cannon-es',
    control: { opts: { contactE: 0.5 }, label: 'ContactMaterial with e = 0.5 for the pair', e: 0.5 },
    box(size, pos, o = {}) {
      return add(new CANNON.Box(new CANNON.Vec3(size[0] / 2, size[1] / 2, size[2] / 2)), size[0] * size[1] * size[2], pos, o);
    },
    sphere(r, pos, o = {}) { return add(new CANNON.Sphere(r), 4 / 3 * Math.PI * r ** 3, pos, o); },
    step() { w.step(DT); },                                     // no timeSinceLastCalled: one fixed step
    pos(b) { return [b.position.x, b.position.y, b.position.z]; },
    quat(b) { return [b.quaternion.x, b.quaternion.y, b.quaternion.z, b.quaternion.w]; },
  };
}
const ENGINES = [rapierWorld, cannonWorld];

// ---- scenes -------------------------------------------------------------------------------------
function freeFall(make) {
  const e = make(); const s = e.sphere(0.5, [0, 100, 0]);
  const ys = [];
  for (let n = 1; n <= 30; n++) { e.step(); ys.push(e.pos(s)[1]); }
  return ys;
}

const E_GROUND = 0.9, E_BALL = 0.5, H0 = 3.0, R = 0.5;
function bounce(make, extra = {}, eg = E_GROUND, eb = E_BALL) {
  const e = make();
  e.box([20, 1, 20], [0, -0.5, 0], { fixed: true, restitution: eg, ...extra });
  const s = e.sphere(R, [0, R + H0, 0], { restitution: eb, ...extra });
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
const firstPeak = (b) => {
  const k = b.findIndex((y, i) => i > 0 && b[i] > b[i - 1]);   // first step moving up again
  let peak = -1; for (let i = k; i < b.length && b[i] >= peak; i++) peak = b[i];
  return peak / H0;
};
// k substeps of semi-implicit Euler per frame: m = k n steps of h = DT / k
const subEuler = (k) => (n) => 100 - G * DT * DT * n * (k * n + 1) / (2 * k);
const LAWS = {
  'semi-implicit Euler': subEuler(1), 'semi-implicit Euler, 2 substeps': subEuler(2),
  'semi-implicit Euler, 4 substeps': subEuler(4), 'semi-implicit Euler, 8 substeps': subEuler(8),
  'explicit Euler': (n) => 100 - G * DT * DT * n * (n - 1) / 2, 'exact': (n) => 100 - G * (n * DT) ** 2 / 2,
};
function fitLaw(ys) {
  const errs = Object.entries(LAWS).map(([k, f]) => [k, Math.max(...ys.map((y, i) => Math.abs(y - f(i + 1))))]);
  return errs.sort((a, b) => a[1] - b[1]);
}
const RULES = { product: (a, b) => a * b, 'sqrt(product)': (a, b) => Math.sqrt(a * b), mean: (a, b) => (a + b) / 2,
  min: Math.min, max: Math.max };
const PAIRS = [[0.9, 0.5], [0.5, 0.9], [1.0, 0.45], [0.7, 0.7]];   // equal product: 1-3; equal mean: 1, 2, 4

const results = {};
for (const make of ENGINES) {
  const name = make().name; const r = (results[name] = {});

  const ys = freeFall(make);
  const fit = fitLaw(ys);
  r.integrator = fit[0][0];
  ok(fit[0][1] < 1e-4 && fit[1][1] > 1e-3, `${name} free fall follows ${fit[0][0]} (max error ${fit[0][1].toExponential(1)} m over 30 steps; ` +
    `next best ${fit[1][0]} ${fit[1][1].toFixed(4)}, exact ${fit.find(([k]) => k === 'exact')[1].toFixed(3)})`);

  // restitution rule: which rule's grouping and ordering of the four pairs the bounce peaks follow
  const peaks = PAIRS.map(([a, b]) => firstPeak(bounce(make, {}, a, b)));
  const holds = Object.entries(RULES).filter(([, f]) => {
    const es = PAIRS.map(([a, b]) => f(a, b));
    for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) {
      const de = es[i] - es[j], dp = peaks[i] - peaks[j];
      if (Math.abs(de) < 1e-9 ? Math.abs(dp) > 3e-3 : (Math.sign(de) !== Math.sign(dp) || Math.abs(dp) < 0.01)) return false;
    }
    return true;
  }).map(([k]) => k);
  const pick = holds.sort((a, b) => Math.abs(peaks[0] - RULES[a](...PAIRS[0]) ** 2) - Math.abs(peaks[0] - RULES[b](...PAIRS[0]) ** 2))[0];
  r.restitution = pick; r.peaks = peaks;
  ok(pick && !(holds.includes('product') && holds.includes('mean')), `${name} restitution rule: peaks ${peaks.map((p) => p.toFixed(3)).join(', ')} for pairs ` +
    `${PAIRS.map((p) => p.join('/')).join(', ')} are grouped and ordered as the ${pick} rule predicts (rules that fit: ${holds.join(', ')})`);
  const extra = peaks.map((p, i) => p - RULES[pick](...PAIRS[i]) ** 2);
  r.extra = extra;
  if (name === 'Rapier') ok(Math.max(...extra.map(Math.abs)) < 0.02, `${name} bounce height is e^2 of the drop within ${Math.max(...extra.map(Math.abs)).toFixed(3)}`);
  else ok(Math.min(...extra) > 0.02, `${name} bounce overshoots e^2 by ${Math.min(...extra).toFixed(3)} to ${Math.max(...extra).toFixed(3)} of the drop ` +
    '(soft SPOOK contacts push the ball out of the overlap as well)');

  const b = bounce(make); r.bounce = b;
  const ctl = firstPeak(bounce(make, make().control.opts));
  if (name === 'Rapier') {
    ok(Math.abs(ctl - make().control.e ** 2) < 0.02, `${name} control, ${make().control.label}: peak ${ctl.toFixed(3)}, expected e^2 = ` +
      `${(make().control.e ** 2).toFixed(3)} (default Average gave ${peaks[0].toFixed(3)})`);
    const one = fitLaw(freeFall(() => rapierWorld({ solverIters: 1 })))[0];
    ok(make().solverIters === 4 && one[0] === 'semi-implicit Euler' && one[1] < 1e-4, `${name} control: the substep count is ` +
      `integrationParameters.numSolverIterations (default ${make().solverIters}); set to 1, free fall follows ${one[0]}`);
  } else {
    const ref = firstPeak(bounce(make, {}, 1.0, 0.5));
    ok(Math.abs(ctl - ref) < 3e-3, `${name} control, ${make().control.label}: peak ${ctl.toFixed(3)}, same as materials 1.0 x 0.5 ` +
      `(${ref.toFixed(3)}); the ContactMaterial value is used as is`);
    const yd = freeFall(() => cannonWorld({ keepDamping: true }));
    const d = Math.pow(1 - 0.01, DT); let v = 0, y = 100, errB = 0, errA = 0, va = 0, ya = 100;
    yd.forEach((yy) => { v = d * v - G * DT; y += v * DT; errB = Math.max(errB, Math.abs(yy - y));
      va = d * (va - G * DT); ya += va * DT; errA = Math.max(errA, Math.abs(yy - ya)); });
    ok(errB < 1e-9 && errA > 1e-5, `${name} default damping 0.01: v <- (1 - 0.01)^dt * v, then gravity (error ${errB.toExponential(1)} m; ` +
      `damping after gravity off by ${errA.toExponential(1)}); 30 steps fall ${(100 - yd[29]).toFixed(4)} m vs ${(100 - ys[29]).toFixed(4)} undamped`);
  }

  const st = stack(make);
  const drift = Math.max(...st.map((s) => s.drift)), sink = Math.max(...st.map((s) => Math.abs(s.dy)));
  r.stack = { drift, sink };
  if (name === 'Rapier') {
    ok(drift < 0.02 && sink < 0.03, `${name} stack of 5 boxes after 3 s stays up: horizontal drift ${(drift * 1000).toFixed(1)} mm, ` +
      `largest height error ${(sink * 1000).toFixed(1)} mm`);
  } else {
    const d30 = Math.max(...stack(() => cannonWorld({ iters: 30 })).map((s) => s.drift)); r.stack.drift30 = d30;
    ok(drift < 0.5 && sink < 0.03 && d30 < drift / 2, `${name} stack of 5 boxes after 3 s stays up but creeps sideways: top box ${(drift * 1000).toFixed(1)} mm ` +
      `(height error ${(sink * 1000).toFixed(1)} mm); 30 solver iterations instead of 10: ${(d30 * 1000).toFixed(1)} mm`);
  }

  const dm = dominoes(make, 0.6, true); r.dom = dm;
  const fallen = dm.tilt.filter((t) => t > 60).length; r.fallen = fallen;
  if (name === 'Rapier') {
    ok(fallen === N_DOM, `${name} dominoes 0.6 m apart: ${fallen}/${N_DOM} tipped past 60 deg after 5 s (min tilt ${Math.min(...dm.tilt).toFixed(0)} deg)`);
  } else {
    const stiff = dominoes(() => cannonWorld({ relax: 1, iters: 20 }), 0.6, false).tilt.filter((t) => t > 60).length;
    r.fallenStiff = stiff;
    ok(fallen < N_DOM && dm.tilt[N_DOM - 1] < 5 && stiff > fallen, `${name} dominoes 0.6 m apart stall with default contacts: ${fallen}/${N_DOM} past 60 deg ` +
      `after 5 s, tilts ${dm.tilt.slice(0, 5).map((t) => t.toFixed(0)).join(', ')} deg...; contact relaxation 1 and 20 iterations: ${stiff}/${N_DOM}`);
  }
  const c = dominoes(make, 1.3, false);
  const fallenC = c.tilt.filter((t) => t > 60).length;
  ok(fallenC === 1 && c.tilt[0] > 60, `${name} control, 1.3 m apart (taller than the gap): ${fallenC} fell, the others stay at ` +
    `${Math.max(...c.tilt.slice(1)).toFixed(2)} deg or less`);

  const again = [freeFall(make), bounce(make), dominoes(make, 0.6, false).tilt];
  ok(JSON.stringify(again) === JSON.stringify([ys, b, dm.tilt]), `${name} second run: identical numbers`);
}

// ---- figure: dominoes over time for both engines, bounce height vs time ------------------------
const out = process.argv[process.argv.indexOf('--out') + 1] || 'rigid3d_rc.png';
const W = 960, H = 600, cv = createCanvas(W, H), g = cv.getContext('2d');
g.fillStyle = '#101018'; g.fillRect(0, 0, W, H);
g.font = '14px sans-serif';
Object.values(results).forEach((r, k) => {
  const name = Object.keys(results)[k], ox = 30 + k * 470, oy = 200, S = 52;
  g.fillStyle = '#ddd'; g.fillText(`${name}: 12 dominoes, side view every 0.5 s (${results[name].fallen}/12 fell)`, ox, 24);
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
g.fillStyle = '#ddd'; g.fillText('bounce: sphere bottom height (m) vs step, drop 3 m, e_ground 0.9, e_ball 0.5; dashed: product and mean rules', px0, 290);
g.strokeStyle = '#555'; g.beginPath(); g.moveTo(px0, py0); g.lineTo(px0 + 830, py0); g.moveTo(px0, py0); g.lineTo(px0, py0 - 260); g.stroke();
const cols = ['#ff8a5c', '#5cc8ff'];
Object.values(results).forEach((r, k) => {
  g.strokeStyle = cols[k]; g.lineWidth = 2; g.beginPath();
  r.bounce.forEach((y, i) => (i ? g.lineTo : g.moveTo).call(g, px0 + i * sx, py0 - y * sy)); g.stroke();
  g.fillStyle = cols[k]; g.fillText(`${Object.keys(results)[k]} (${r.restitution})`, px0 + 600, 330 + k * 20);
});
g.lineWidth = 1; g.setLineDash([4, 4]); g.strokeStyle = '#999';
for (const e of [E_GROUND * E_BALL, (E_GROUND + E_BALL) / 2]) { const y = py0 - 3 * e * e * sy; g.beginPath(); g.moveTo(px0, y); g.lineTo(px0 + 830, y); g.stroke(); }
writeFileSync(out, cv.toBuffer('image/png'));
console.log('figure ->', out);
console.log(fails ? `rigid3d_rapier_cannon: ${fails} FAILED` : 'rigid3d_rapier_cannon: ALL PASSED');
process.exit(fails ? 1 : 0);
