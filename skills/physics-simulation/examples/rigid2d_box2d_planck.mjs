// Box2D 2.4.1 compiled to WebAssembly (npm box2d-wasm, Zlib, links MIT Box2D) next to Planck.js (npm planck,
// MIT, a JavaScript rewrite of Box2D), headless in Node with a fixed 1/60 s step, 8 velocity and 3 position
// iterations (the counts the Box2D and Planck docs suggest). Same 2D scenes in both, measured and checked:
//   1. free fall: which integrator the trajectory follows
//   2. bounce: how two restitution values combine (pairs with equal max, equal product, equal mean)
//   3. restitution threshold: an impact slower than 1 m/s does not bounce; control: lower the threshold
//   4. speed cap: a body never moves more than 2 m per step (120 m/s at 60 Hz); control: 60 m/s is untouched
//   5. a stack of 5 boxes; 6. a domino row, control spaced wider than their height; 7. same run twice
// Usage: node rigid2d_box2d_planck.mjs --out rigid2d.png   (run `npm install` in ../scripts first)
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
const require = createRequire(new URL('../scripts/package.json', import.meta.url));
const { createCanvas } = require('@napi-rs/canvas');
const P = require('planck');
// box2d-wasm's loader fetch()es the .wasm by file path, which Node's fetch rejects: hand it the bytes.
// Its entry picks the SIMD build when WebAssembly SIMD validates; read the same file it will load.
const B2DIR = dirname(require.resolve('box2d-wasm'));
const SIMD = WebAssembly.validate(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0, 10, 10, 1, 8, 0, 65, 0, 253, 15, 253, 98, 11]));
const B = await require('box2d-wasm')({ wasmBinary: readFileSync(join(B2DIR, SIMD ? 'Box2D.simd.wasm' : 'Box2D.wasm')) });

const DT = 1 / 60, G = 9.8, VI = 8, PI_ = 3;
let fails = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fails++; };
const deg = (r) => r * 180 / Math.PI;

// ---- one small interface over both engines -----------------------------------------------------
// o: fixed, angle (rad), friction, restitution, vel [vx, vy], threshold (restitution threshold, m/s)
function box2dWorld() {
  const w = new B.b2World(new B.b2Vec2(0, -G));
  function add(shape, pos, o) {
    const bd = new B.b2BodyDef();
    bd.set_type(o.fixed ? B.b2_staticBody : B.b2_dynamicBody);
    bd.set_position(new B.b2Vec2(pos[0], pos[1])); bd.set_angle(o.angle || 0);
    const b = w.CreateBody(bd);
    const fd = new B.b2FixtureDef();
    fd.set_shape(shape); fd.set_density(1); fd.set_friction(o.friction ?? 0.5); fd.set_restitution(o.restitution ?? 0);
    if (o.threshold !== undefined) fd.set_restitutionThreshold(o.threshold);   // mixed with min() per contact
    b.CreateFixture(fd);
    if (o.vel) b.SetLinearVelocity(new B.b2Vec2(o.vel[0], o.vel[1]));
    return b;
  }
  return {
    name: 'Box2D (box2d-wasm)',
    box(size, pos, o = {}) { const s = new B.b2PolygonShape(); s.SetAsBox(size[0] / 2, size[1] / 2); return add(s, pos, o); },
    circle(r, pos, o = {}) { const s = new B.b2CircleShape(); s.set_m_radius(r); return add(s, pos, o); },
    step() { w.Step(DT, VI, PI_); },
    pos(b) { const p = b.GetPosition(); return [p.get_x(), p.get_y()]; },
    angle(b) { return b.GetAngle(); },
    vel(b) { const v = b.GetLinearVelocity(); return [v.get_x(), v.get_y()]; },
  };
}

function planckWorld() {
  const w = new P.World({ gravity: P.Vec2(0, -G) });
  let threshold;
  function add(shape, pos, o) {
    if (o.threshold !== undefined) threshold = o.threshold;               // a global Setting in Planck
    const b = w.createBody({ type: o.fixed ? 'static' : 'dynamic', position: P.Vec2(pos[0], pos[1]), angle: o.angle || 0 });
    b.createFixture({ shape, density: 1, friction: o.friction ?? 0.5, restitution: o.restitution ?? 0 });
    if (o.vel) b.setLinearVelocity(P.Vec2(o.vel[0], o.vel[1]));
    return b;
  }
  return {
    name: 'Planck.js',
    box(size, pos, o = {}) { return add(P.Box(size[0] / 2, size[1] / 2), pos, o); },
    circle(r, pos, o = {}) { return add(P.Circle(r), pos, o); },
    step() {
      if (threshold === undefined) { w.step(DT, VI, PI_); return; }
      const keep = P.Settings.velocityThreshold;
      P.Settings.velocityThreshold = threshold; w.step(DT, VI, PI_); P.Settings.velocityThreshold = keep;
    },
    pos(b) { const p = b.getPosition(); return [p.x, p.y]; },
    angle(b) { return b.getAngle(); },
    vel(b) { const v = b.getLinearVelocity(); return [v.x, v.y]; },
  };
}
const ENGINES = [box2dWorld, planckWorld];

// ---- scenes -------------------------------------------------------------------------------------
function freeFall(make) {
  const e = make(); const s = e.circle(0.5, [0, 100]);
  const ys = [];
  for (let n = 1; n <= 30; n++) { e.step(); ys.push(e.pos(s)[1]); }
  return ys;
}

const R = 0.5, H0 = 3.0;
function drop(make, eg, eb, h = H0, extra = {}, steps = 150) {
  const e = make();
  e.box([20, 1], [0, -0.5], { fixed: true, restitution: eg, ...extra });
  const s = e.circle(R, [0, R + h], { restitution: eb, ...extra });
  const ys = [], vs = [];
  for (let n = 0; n < steps; n++) { e.step(); ys.push(e.pos(s)[1] - R); vs.push(e.vel(s)[1]); }
  ys.vs = vs;
  return ys;
}
// rebound speed over impact speed, from the velocities (no position correction in them). The solver sees the
// approach speed after this step's gravity, so the impact speed is the last downward speed plus g dt.
const vIn = (ys) => -Math.min(...ys.vs) + G * DT;
const vRatio = (ys) => Math.max(0, ...ys.vs) / vIn(ys);
// height of the first rebound as a fraction of the drop (0 if it never moves up again)
function firstPeak(ys, h = H0) {
  const k = ys.findIndex((y, i) => i > 0 && ys[i] > ys[i - 1] + 1e-5);
  if (k < 0) return 0;
  let peak = -1; for (let i = k; i < ys.length && ys[i] >= peak; i++) peak = ys[i];
  return peak / h;
}

function stack(make) {
  const e = make();
  e.box([20, 1], [0, -0.5], { fixed: true });
  const bs = [];
  for (let i = 0; i < 5; i++) bs.push(e.box([1, 1], [0, 0.5 + i]));
  for (let n = 0; n < 180; n++) e.step();
  return bs.map((b, i) => { const p = e.pos(b); return { drift: Math.abs(p[0]), dy: p[1] - (0.5 + i) }; });
}

const N_DOM = 12, DOM = [0.1, 1.0];
function dominoes(make, spacing, keep) {
  const e = make();
  e.box([40, 1], [5, -0.5], { fixed: true, friction: 0.6 });
  const bs = [], a = 15 * Math.PI / 180;
  for (let i = 0; i < N_DOM; i++) {
    const first = i === 0;                                    // the first leans 15 deg toward +x
    const x = i * spacing + (first ? 0.5 * Math.sin(a) : 0);
    const y = first ? 0.5 * Math.cos(a) + 0.05 * Math.sin(a) : 0.5;
    bs.push(e.box(DOM, [x, y + 0.001], { angle: first ? -a : 0, friction: 0.4 }));
  }
  const frames = [];
  for (let n = 0; n <= 300; n++) {
    if (keep && n % 30 === 0) frames.push(bs.map((b) => ({ p: e.pos(b), a: e.angle(b) })));
    e.step();
  }
  return { tilt: bs.map((b) => Math.abs(deg(e.angle(b)))), frames };
}

function speedCap(make, v0) {
  const e = make();
  const s = e.circle(0.5, [0, 1000], { vel: [0, -v0] });
  const y0 = e.pos(s)[1]; e.step();
  return { dy: y0 - e.pos(s)[1], v: -e.vel(s)[1] };
}

// ---- checks -------------------------------------------------------------------------------------
const LAWS = {
  'semi-implicit Euler': (n) => 100 - G * DT * DT * n * (n + 1) / 2,
  'explicit Euler': (n) => 100 - G * DT * DT * n * (n - 1) / 2,
  exact: (n) => 100 - G * (n * DT) ** 2 / 2,
};
const RULES = { max: Math.max, product: (a, b) => a * b, 'sqrt(product)': (a, b) => Math.sqrt(a * b),
  mean: (a, b) => (a + b) / 2, min: Math.min };
const PAIRS = [[0.9, 0.5], [0.5, 0.9], [0.9, 0.1], [0.7, 0.7]];   // equal max: 1-3; equal mean: 1, 2, 4

const results = {}, frees = {};
for (const make of ENGINES) {
  const name = make().name; const r = (results[name] = {});

  const ys = freeFall(make); frees[name] = ys;
  const errs = Object.entries(LAWS).map(([k, f]) => [k, Math.max(...ys.map((y, i) => Math.abs(y - f(i + 1))))]).sort((a, b) => a[1] - b[1]);
  ok(errs[0][1] < 1e-4 && errs[1][1] > 1e-2, `${name} free fall follows ${errs[0][0]} (max error ${errs[0][1].toExponential(1)} m over 30 steps; ` +
    errs.slice(1).map(([k, v]) => `${k} ${v.toFixed(3)}`).join(', ') + ')');

  const peaks = PAIRS.map(([a, b]) => firstPeak(drop(make, a, b)));
  const holds = Object.entries(RULES).filter(([, f]) => {
    const es = PAIRS.map(([a, b]) => f(a, b));
    for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) {
      const de = es[i] - es[j], dp = peaks[i] - peaks[j];
      if (Math.abs(de) < 1e-9 ? Math.abs(dp) > 3e-3 : (Math.sign(de) !== Math.sign(dp) || Math.abs(dp) < 0.01)) return false;
    }
    return true;
  }).map(([k]) => k);
  r.rule = holds[0]; r.peaks = peaks;
  const off = Math.max(...peaks.map((p, i) => Math.abs(p - RULES.max(...PAIRS[i]) ** 2)));
  ok(holds.length === 1 && holds[0] === 'max' && off < 0.02, `${name} restitution: peaks ${peaks.map((p) => p.toFixed(3)).join(', ')} for pairs ` +
    `${PAIRS.map((p) => p.join('/')).join(', ')} follow the max rule only (rules that fit: ${holds.join(', ') || 'none'}); ` +
    `bounce = max(e)^2 of the drop within ${off.toFixed(3)}`);
  r.bounce = drop(make, 0.9, 0.5); r.bounceP = drop(make, 0.5, 0.5);

  // threshold: two drops with e = 0.9, one hitting below the default 1 m/s, one above.
  // Compared as rebound speed / impact speed: heights this small are swamped by the contact skin.
  const hSlow = 0.75 ** 2 / (2 * G), hFast = 0.2;
  const dS = drop(make, 0.9, 0.9, hSlow, {}, 40), dF = drop(make, 0.9, 0.9, hFast, {}, 40);
  const slow = vRatio(dS), fast = vRatio(dF);
  const slowLow = vRatio(drop(make, 0.9, 0.9, hSlow, { threshold: 0.5 }, 40));
  r.threshold = { slow, fast, slowLow };
  ok(vIn(dS) < 1 && vIn(dF) > 1 && slow < 0.01 && Math.abs(fast - 0.9) < 5e-3 && Math.abs(slowLow - 0.9) < 5e-3,
    `${name} restitution threshold 1 m/s, e 0.9: a ${vIn(dS).toFixed(2)} m/s impact leaves at ${slow.toFixed(3)} of its speed, ` +
    `a ${vIn(dF).toFixed(2)} m/s impact at ${fast.toFixed(3)}; control, threshold 0.5 m/s: the slow impact leaves at ${slowLow.toFixed(3)}`);

  // contact skin: Box2D polygons carry a radius of 2 linear slops (0.01 m) and contacts settle at one slop
  // of overlap (0.005 m), so a box rests 0.015 m above the ground and a circle 0.005 m above it
  { const e = make(); e.box([20, 1], [0, -0.5], { fixed: true });
    const b = e.box([1, 1], [0, 0.5]), cc = e.circle(0.5, [3, 0.5]);
    for (let n = 0; n < 120; n++) e.step();
    const gb = e.pos(b)[1] - 0.5, gc = e.pos(cc)[1] - 0.5; r.skin = { gb, gc };
    ok(Math.abs(gb - 0.015) < 2e-4 && Math.abs(gc - 0.005) < 2e-4, `${name} contact skin: a resting box sits ${(gb * 1000).toFixed(1)} mm above the ground ` +
      `(2 x 0.01 polygon radius - 0.005 slop = 15 mm), a circle ${(gc * 1000).toFixed(1)} mm (0.01 - 0.005 = 5 mm)`); }

  const cap = speedCap(make, 300), free = speedCap(make, 60);
  r.cap = cap;
  ok(Math.abs(cap.dy - 2) < 1e-4 && Math.abs(cap.v - 120) < 1e-2 && Math.abs(free.dy - (60 + G * DT) * DT) < 1e-4,
    `${name} speed cap: launched at 300 m/s it moves ${cap.dy.toFixed(4)} m in one step and leaves at ${cap.v.toFixed(2)} m/s ` +
    `(2 m per step = 120 m/s); control at 60 m/s moves ${free.dy.toFixed(4)} m, (60 + g dt) dt = ${((60 + G * DT) * DT).toFixed(4)}`);

  const st = stack(make);
  const drift = Math.max(...st.map((s) => s.drift)), sink = Math.max(...st.map((s) => Math.abs(s.dy)));
  r.stack = { drift, sink };
  const gaps = st.map((s2, i) => s2.dy - (i ? st[i - 1].dy : 0));
  ok(drift < 1e-3 && gaps.every((x) => x > 0.005 && x < 0.016), `${name} stack of 5 boxes after 3 s: horizontal drift ${(drift * 1000).toFixed(3)} mm; ` +
    `the top box sits ${(sink * 1000).toFixed(1)} mm high, the skin adds ${gaps.map((x) => (x * 1000).toFixed(1)).join(', ')} mm per contact (bottom up)`);

  const d = dominoes(make, 0.6, true); r.dom = d;
  const fallen = d.tilt.filter((t) => t > 60).length; r.fallen = fallen;
  ok(fallen === N_DOM, `${name} dominoes 0.6 m apart: ${fallen}/${N_DOM} tipped past 60 deg after 5 s (min tilt ${Math.min(...d.tilt).toFixed(0)} deg)`);
  const c = dominoes(make, 1.3, false);
  const fallenC = c.tilt.filter((t) => t > 60).length;
  ok(fallenC === 1 && c.tilt[0] > 60, `${name} control, 1.3 m apart (taller than the gap): ${fallenC} fell, the others stay at ` +
    `${Math.max(...c.tilt.slice(1)).toFixed(2)} deg or less`);

  const again = [freeFall(make), drop(make, 0.9, 0.5), dominoes(make, 0.6, false).tilt];
  ok(JSON.stringify(again) === JSON.stringify([ys, r.bounce, d.tilt]), `${name} second run: identical numbers`);
}
const [fa, fb] = Object.values(frees);
const gap = Math.max(...fa.map((y, i) => Math.abs(y - fb[i])));
ok(gap > 0 && gap < 1e-4, `Box2D (32-bit floats) and Planck (64-bit) free fall agree to ${gap.toExponential(1)} m but are not bit-identical`);

// ---- figure: dominoes over time in both engines, bounce height vs time -------------------------
const out = process.argv[process.argv.indexOf('--out') + 1] || 'rigid2d.png';
const W = 960, H = 600, cv = createCanvas(W, H), g = cv.getContext('2d');
g.fillStyle = '#101018'; g.fillRect(0, 0, W, H);
g.font = '14px sans-serif';
Object.entries(results).forEach(([name, r], k) => {
  const ox = 30 + k * 470, oy = 200, S = 52;
  g.fillStyle = '#ddd'; g.fillText(`${name}: 12 dominoes, every 0.5 s (${r.fallen}/12 fell)`, ox, 24);
  g.strokeStyle = '#555'; g.beginPath(); g.moveTo(ox - 10, oy); g.lineTo(ox + 440, oy); g.stroke();
  r.dom.frames.forEach((fr, fi) => {
    g.strokeStyle = `hsla(${120 + fi * 12}, 75%, 62%, ${0.25 + 0.75 * fi / (r.dom.frames.length - 1)})`;
    for (const { p, a } of fr) {
      g.save(); g.translate(ox + 10 + p[0] * S, oy - p[1] * S); g.rotate(-a);
      g.strokeRect(-DOM[0] / 2 * S, -DOM[1] / 2 * S, DOM[0] * S, DOM[1] * S); g.restore();
    }
  });
});
const px0 = 60, py0 = 560, sx = 830 / 150, sy = 260 / 3.2;
g.fillStyle = '#ddd'; g.fillText('bounce: ball bottom height (m) vs step, drop 3 m; solid e 0.9 on 0.5, faint e 0.5 on 0.5; dashed: max(e)^2 and product^2', px0, 290);
g.strokeStyle = '#555'; g.beginPath(); g.moveTo(px0, py0); g.lineTo(px0 + 830, py0); g.moveTo(px0, py0); g.lineTo(px0, py0 - 260); g.stroke();
const cols = ['#7be08a', '#ffb35c'];
Object.entries(results).forEach(([name, r], k) => {
  for (const [ys, wdt, al] of [[r.bounce, 2, 1], [r.bounceP, 1.5, 0.45]]) {
    g.globalAlpha = al; g.strokeStyle = cols[k]; g.lineWidth = wdt; g.beginPath();
    ys.forEach((y, i) => (i ? g.lineTo : g.moveTo).call(g, px0 + i * sx + k * 2, py0 - y * sy)); g.stroke();
  }
  g.globalAlpha = 1; g.fillStyle = cols[k]; g.fillText(`${name} (${r.rule})`, px0 + 560, 330 + k * 20);
});
g.lineWidth = 1; g.setLineDash([4, 4]); g.strokeStyle = '#999';
for (const e of [0.9, 0.45]) { const y = py0 - 3 * e * e * sy; g.beginPath(); g.moveTo(px0, y); g.lineTo(px0 + 830, y); g.stroke(); }
writeFileSync(out, cv.toBuffer('image/png'));
console.log('figure ->', out);
console.log(fails ? `rigid2d_box2d_planck: ${fails} FAILED` : 'rigid2d_box2d_planck: ALL PASSED');
process.exit(fails ? 1 : 0);
