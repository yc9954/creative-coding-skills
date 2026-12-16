// Matter physics inside Phaser 4 (MIT) in Node: Phaser's bundled Matter (matter-js 0.20.0) compared
// with the standalone matter-js 0.20.0 package, how Phaser decides how many Matter steps a game frame
// gets, and a wrecking-ball scene drawn by Phaser's CanvasRenderer on jsdom (../scripts/phaser-node.mjs).
//
// Checks (exit 1 on failure):
//   1. same body, same steps: Phaser's Matter and standalone matter-js give bit-identical position and
//      velocity after 120 steps (Phaser adds no physics of its own)
//   2. step count: World.update runs Matter's Runner (fixed 1000/60 ms steps, a 1.5-step buffer
//      margin, frame-delta smoothing): the first game frame runs 0 steps, then 1 per frame at 60 Hz; at
//      144 Hz about 0.42 per frame (120 in 2 s); at 30 Hz 2 per frame once the smoothing settles, but
//      the start-up frames lose steps (about 115 in 2 s)
//   3. manual stepping: with `autoUpdate: false` and `world.step(1000/60)` every call is exactly one step
//      from the first frame, matching standalone matter-js bit for bit
//   4. scene: a ball on a world constraint swings into a 15-box pyramid; the rope (stiffness 1) holds its
//      length to 1e-6, >= 8 boxes are knocked > 20 px, boxes rotate and every game object's
//      rotation equals its body's angle
//   5. renderer independence and determinism: CANVAS and HEADLESS runs end with identical body states;
//      corner pixel = background
// Usage: node phaser_matter.mjs --out phaser_matter.png   (run `npm install` in ../scripts first)
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { setupPhaser } from '../scripts/phaser-node.mjs';

const require = createRequire(new URL('../scripts/', import.meta.url));
const MatterJS = require('matter-js');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : d; };
const OUT = opt('out', 'phaser_matter.png');
const { Phaser, makeGame } = await setupPhaser();

let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };
const DT = 1000 / 60;

// standalone reference: one 20x20 box at (100, 50), default gravity, n steps of 1000/60 ms
function standalone(n) {
  const e = MatterJS.Engine.create();
  const b = MatterJS.Bodies.rectangle(100, 50, 20, 20);
  MatterJS.Composite.add(e.world, b);
  for (let i = 0; i < n; i++) MatterJS.Engine.update(e, DT);
  return [b.position.x, b.position.y, b.velocity.x, b.velocity.y];
}
const state = (b) => [b.position.x, b.position.y, b.velocity.x, b.velocity.y];
const sameBits = (a, b) => a.length === b.length && a.every((v, i) => Object.is(v, b[i]));

// one HEADLESS game with a single falling box; frames are stepped by hand at `hz`
async function fallGame(matterConfig = {}) {
  class Fall extends Phaser.Scene {
    create() {
      this.b = this.matter.add.rectangle(100, 50, 20, 20);
      this.steps = 0;
      this.matter.world.on('afterupdate', () => this.steps++);
    }
  }
  const game = await makeGame({ type: Phaser.HEADLESS, width: 400, height: 4000,
    physics: { default: 'matter', matter: matterConfig }, scene: Fall });
  return { game, scene: game.scene.scenes[0] };
}

// ---- 1 + 2a. 60 Hz frames: steps per frame, then parity with standalone
{
  const { game, scene } = await fallGame();
  const per = [];
  let t = 0;
  for (let f = 0; f < 121; f++) { const s = scene.steps; t += DT; game.headlessStep(t, DT); per.push(scene.steps - s); }
  check(per[0] === 0 && per.slice(1).every((n) => n === 1), `60 Hz: first frame ${per[0]} steps, then ${[...new Set(per.slice(1))]} per frame (${scene.steps} steps in 121 frames)`);
  const ref = standalone(scene.steps);
  check(sameBits(state(scene.b), ref), `after ${scene.steps} steps Phaser Matter == standalone matter-js 0.20.0 bit for bit (y ${scene.b.position.y.toFixed(6)}, vy ${scene.b.velocity.y.toFixed(6)})`);
  game.destroy(true);
}

// ---- 2b. other frame rates over 2 s of game time
const rates = {};
for (const hz of [30, 144]) {
  const { game, scene } = await fallGame();
  const dt = 1000 / hz, frames = 2 * hz, per = [];
  let t = 0;
  for (let f = 0; f < frames; f++) { const s = scene.steps; t += dt; game.headlessStep(t, dt); per.push(scene.steps - s); }
  rates[hz] = { steps: scene.steps, perFrame: per, same: sameBits(state(scene.b), standalone(scene.steps)) };
  game.destroy(true);
}
const r30 = rates[30], r144 = rates[144];
// at 30 Hz the Runner's frame-delta smoothing starts from its 60 Hz fallback, so the first frames run
// 0-1 steps and game time is lost once (115 steps in 2 s here, not 120); steady state is 2 per frame
const steady30 = r30.perFrame.findIndex((n, i) => r30.perFrame.slice(i).every((m) => m === 2));
check(steady30 >= 0 && steady30 <= 10 && r30.steps >= 110 && r30.same,
  `30 Hz: ${r30.steps} steps in 60 frames (per frame ${r30.perFrame.slice(0, 8).join('')}..., 2 per frame from frame ${steady30}); state == standalone at that count`);
check(r144.steps >= 118 && r144.steps <= 120 && r144.perFrame.every((n) => n <= 1) && r144.same,
  `144 Hz: ${r144.steps} steps in 288 frames (${(r144.steps / 288).toFixed(3)} per frame, never 2), state == standalone at that count`);

// ---- 3. manual stepping
{
  const { game, scene } = await fallGame({ autoUpdate: false });
  let t = 0;
  for (let f = 0; f < 50; f++) { t += DT; game.headlessStep(t, DT); }
  const untouched = scene.steps;
  for (let i = 0; i < 120; i++) scene.matter.world.step(DT);
  check(untouched === 0 && scene.steps === 120 && sameBits(state(scene.b), standalone(120)),
    `autoUpdate false: 50 game frames -> ${untouched} steps; 120 world.step(1000/60) calls -> ${scene.steps} steps, == standalone`);
  game.destroy(true);
}

// ---- 4 + 5. wrecking ball
const W = 720, H = 420, BG = 0x10131a, GROUND = H - 20, BOX = 30, ROPE = 330, ANCHOR = { x: 300, y: 40 };
const SHADES = [0xe76f51, 0xf4a261, 0xe9c46a, 0x2a9d8f, 0x8ab17d];
class Wreck extends Phaser.Scene {
  create() {
    this.cameras.main.setBackgroundColor(BG);
    this.matter.world.setBounds(0, -400, W, GROUND + 400);
    this.add.rectangle(W / 2, GROUND + 10, W, 20, 0x3d4454);
    this.boxes = [];
    for (let row = 0; row < 5; row++)
      for (let i = 0; i < 5 - row; i++) {
        const x = 500 + (i - (4 - row) / 2) * (BOX + 1), y = GROUND - BOX / 2 - row * BOX;
        const r = this.add.rectangle(x, y, BOX, BOX, SHADES[row]);
        this.matter.add.gameObject(r, { friction: 0.6 });
        r.start = { x, y };
        this.boxes.push(r);
      }
    // ball released 55 degrees out to the left of the anchor
    const a = -55 * Math.PI / 180;
    this.ball = this.add.circle(ANCHOR.x + ROPE * Math.sin(a), ANCHOR.y + ROPE * Math.cos(a), 26, 0xdfe3ec);
    this.matter.add.gameObject(this.ball, { shape: { type: 'circle', radius: 26 }, density: 0.02, frictionAir: 0 });
    this.rope = this.matter.add.worldConstraint(this.ball.body, ROPE, 1, { pointA: ANCHOR });
    this.line = this.add.graphics();
    this.maxRopeErr = 0;
    this.matter.world.on('afterupdate', () => {
      const p = this.ball.body.position;
      this.maxRopeErr = Math.max(this.maxRopeErr, Math.abs(Math.hypot(p.x - ANCHOR.x, p.y - ANCHOR.y) - ROPE) / ROPE);
    });
  }
  update() {
    const p = this.ball.body.position;
    this.line.clear().lineStyle(3, 0x9aa3b5, 1).lineBetween(ANCHOR.x, ANCHOR.y, p.x, p.y).fillStyle(0x9aa3b5, 1).fillCircle(ANCHOR.x, ANCHOR.y, 5);
  }
}
async function wreck(type, frames) {
  const game = await makeGame({ type, width: W, height: H, physics: { default: 'matter', matter: { gravity: { y: 1 } } }, scene: Wreck });
  for (let f = 0; f < frames; f++) game.stepFrame();
  return { game, scene: game.scene.scenes[0] };
}
const FRAMES = 150;
const cv = await wreck(Phaser.CANVAS, FRAMES);
const hl = await wreck(Phaser.HEADLESS, FRAMES);
const sc = cv.scene;
const moved = sc.boxes.filter((b) => Math.hypot(b.x - b.start.x, b.y - b.start.y) > 20).length;
const turned = sc.boxes.filter((b) => Math.abs(b.body.angle) > 0.3).length;
const synced = [...sc.boxes, sc.ball].every((o) => o.rotation === o.body.angle && o.x === o.body.position.x && o.y === o.body.position.y);
check(sc.maxRopeErr < 1e-6, `rope length error max ${(100 * sc.maxRopeErr).toExponential(1)} % of ${ROPE} px over ${FRAMES} frames`);
check(moved >= 8 && turned >= 3, `pyramid hit: ${moved}/15 boxes moved > 20 px, ${turned} rotated > 0.3 rad`);
check(synced, 'every game object x, y and rotation equal its Matter body position and angle');
const bodies = (s) => [...s.boxes, s.ball].flatMap((o) => [o.body.position.x, o.body.position.y, o.body.angle]);
check(sameBits(bodies(cv.scene), bodies(hl.scene)), `CANVAS and HEADLESS runs: all 16 bodies identical after ${FRAMES} frames`);
const corner = [...cv.game.canvas.getContext('2d').getImageData(2, 2, 1, 1).data.slice(0, 3)];
check(corner.join() === [(BG >> 16) & 255, (BG >> 8) & 255, BG & 255].join(), `corner pixel ${corner} = background`);

writeFileSync(OUT, Buffer.from(cv.game.canvas.toDataURL('image/png').split(',')[1], 'base64'));
console.log(`wrote ${OUT}`);
process.exit(fail);
