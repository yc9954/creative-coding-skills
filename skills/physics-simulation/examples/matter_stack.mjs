// matter-js rigid bodies, headless in Node: a box pyramid, a domino row and a few balls, stepped with a
// fixed delta (no Runner, no Render). Checks the scene comes to rest and that two runs are identical.
// Renders start / mid / rest frames with @napi-rs/canvas.
// Usage: node matter_stack.mjs --out matter_stack.png   (run `npm install` in ../scripts first)
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
const require = createRequire(new URL('../scripts/package.json', import.meta.url));
const Matter = require('matter-js');
const { createCanvas } = require('@napi-rs/canvas');
const { Engine, Bodies, Composite, Body, Common } = Matter;

const W = 900, H = 520, DELTA = 1000 / 60, STEPS = 900, SC = 0.6;   // SC: panel scale

function lcg(seed) {           // our own seeded RNG; also seed matter's Common.random
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

function build(seed) {
  Common._seed = seed;                                   // matter-js internal seed (used by Common.random)
  const rnd = lcg(seed);
  const engine = Engine.create({ positionIterations: 10, velocityIterations: 8, enableSleeping: false });
  const ground = Bodies.rectangle(W / 2, H - 10, W + 40, 40, { isStatic: true, label: 'ground' });
  const wallL = Bodies.rectangle(-10, H / 2, 40, H * 2, { isStatic: true });
  const wallR = Bodies.rectangle(W + 10, H / 2, 40, H * 2, { isStatic: true });
  const bodies = [];
  const size = 34;
  for (let row = 0; row < 7; row++)                       // pyramid
    for (let c = 0; c <= row; c++)
      bodies.push(Bodies.rectangle(230 + (c - row / 2) * (size + 1), H - 30 - (6 - row) * size - size / 2,
        size, size, { friction: 0.8, label: 'box' }));
  for (let k = 0; k < 9; k++)                             // dominoes
    bodies.push(Bodies.rectangle(520 + k * 34, H - 30 - 35, 10, 70, { friction: 0.6, label: 'domino' }));
  const balls = [];
  for (let k = 0; k < 5; k++) {
    const b = Bodies.circle(150 + rnd() * 160, 40 + k * 30, 12 + rnd() * 10, { restitution: 0.3, friction: 0.5, label: 'ball' });
    balls.push(b);
  }
  const striker = Bodies.circle(470, 395, 14, { density: 0.01, label: 'ball' });   // knocks the first domino
  Body.setVelocity(striker, { x: 9, y: 0 });
  Composite.add(engine.world, [ground, wallL, wallR, ...bodies, ...balls, striker]);
  return engine;
}

function draw(ctx, engine, ox) {
  ctx.save(); ctx.translate(ox, 0); ctx.scale(SC, SC);
  ctx.fillStyle = '#f4f1ea'; ctx.fillRect(0, 0, W, H);
  const pal = { box: '#e0614a', domino: '#2f6db5', ball: '#f2b134', ground: '#3b3a45' };
  for (const b of Composite.allBodies(engine.world)) {
    ctx.beginPath();
    b.vertices.forEach((v, i) => (i ? ctx.lineTo(v.x, v.y) : ctx.moveTo(v.x, v.y)));
    ctx.closePath();
    ctx.fillStyle = pal[b.label] || '#3b3a45';
    ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = '#1d1c22'; ctx.stroke();
  }
  ctx.restore();
}

function simulate(seed, onFrame) {
  const engine = build(seed);
  for (let s = 0; s <= STEPS; s++) {
    if (onFrame) onFrame(engine, s);
    Engine.update(engine, DELTA);                          // fixed delta every call
  }
  return engine;
}

const out = process.argv.includes('--out') ? process.argv[process.argv.indexOf('--out') + 1] : 'matter_stack.png';
const big = createCanvas(Math.ceil(3 * W * SC) + 20, Math.ceil(H * SC));
const ctx = big.getContext('2d');
ctx.fillStyle = '#1d1c22'; ctx.fillRect(0, 0, big.width, big.height);
const snaps = { 0: 0, 75: W * SC + 10, [STEPS]: 2 * (W * SC + 10) };
const e1 = simulate(42, (engine, s) => { if (s in snaps) draw(ctx, engine, snaps[s]); });
const e2 = simulate(42);
const dyn = (e) => Composite.allBodies(e.world).filter((b) => !b.isStatic);
const maxSpeed = Math.max(...dyn(e1).map((b) => b.speed));
const maxAng = Math.max(...dyn(e1).map((b) => Math.abs(b.angularSpeed)));
const same = dyn(e1).every((b, i) => b.position.x === dyn(e2)[i].position.x && b.position.y === dyn(e2)[i].position.y);
const fallen = dyn(e1).filter((b) => b.label === 'domino' && Math.abs(Math.sin(b.angle)) > 0.5).length;
console.log(`matter-js ${Matter.version}: ${dyn(e1).length} dynamic bodies, ${STEPS} steps of ${DELTA.toFixed(3)} ms`);
console.log(`  at rest: max speed ${maxSpeed.toExponential(2)} px/step, max angular speed ${maxAng.toExponential(2)} rad/step`);
console.log(`  dominoes toppled: ${fallen}/9; two runs with the same seed bit-identical: ${same}`);
if (!(maxSpeed < 0.05 && maxAng < 0.01 && same)) { console.error('FAIL'); process.exit(1); }
writeFileSync(out, big.toBuffer('image/png'));
console.log('wrote', out);
