// Phaser 4 (MIT) in Node: a Galton board in Arcade Physics, drawn by Phaser's own CanvasRenderer
// (jsdom + @napi-rs/canvas, see ../scripts/phaser-node.mjs). Static circle pegs, bin walls, a floor,
// and balls dropped one at a time from the top centre with a seeded jitter (game config `seed`).
//
// Checks (exit 1 on failure):
//   1. Arcade's integrator, in a HEADLESS game: a body under gravity g after n fixed steps has
//      vy = g*n*dt and y = y0 + g*dt^2*n(n+1)/2 exactly (semi-implicit Euler)
//   2. the CANVAS game really uses CanvasRenderer; corner = background colour; the pixel at a
//      settled ball's body centre has that ball's fill colour
//   3. every ball ends inside a bin (none lost, none still among the pegs), spread over >= 5 bins, mean bin near the centre
//   4. the same seed run in a HEADLESS game gives exactly the same final positions (physics does
//      not depend on the renderer, and the run is deterministic)
//   5. negative control: without the peg collider the first 20 balls all enter the bin under the
//      drop point, while on the board they enter >= 4 different bins (entry = first crossing of the bin tops)
// Usage: node phaser_galton.mjs --out phaser_galton.png   (run `npm install` in ../scripts first)
import { writeFileSync } from 'node:fs';
import { setupPhaser } from '../scripts/phaser-node.mjs';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : d; };
const OUT = opt('out', 'phaser_galton.png');
const { Phaser, makeGame } = await setupPhaser();

const W = 480, H = 720, BALLS = 100, BALL_R = 6, PEG_R = 5, ROWS = 10, PITCH = 40;
const BIN_TOP = 470, FLOOR = H - 12, STEPS = 4200, BG = 0x0f1419;
let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };

// ---- 1. Arcade integrator closed form (HEADLESS)
{
  const g = 900, n = 45;
  class Fall extends Phaser.Scene {
    create() { this.b = this.add.rectangle(100, 50, 10, 10); this.physics.add.existing(this.b); }
  }
  const game = await makeGame({ type: Phaser.HEADLESS, width: 200, height: 4000,
    physics: { default: 'arcade', arcade: { gravity: { y: g } } }, scene: Fall });
  const b = game.scene.scenes[0].b;
  const y0 = b.y;
  for (let i = 0; i < n; i++) game.stepFrame();
  const dt = 1 / 60, vy = g * n * dt, y = y0 + g * dt * dt * n * (n + 1) / 2;
  check(Math.abs(b.body.velocity.y - vy) < 1e-9 && Math.abs(b.y - y) < 1e-9,
    `Arcade free fall after ${n} steps: vy ${b.body.velocity.y.toFixed(6)} (expect ${vy}), y ${b.y.toFixed(6)} (expect ${y.toFixed(6)})`);
  game.destroy(true);
}

// ---- the board
const hue = (i) => Phaser.Display.Color.HSVToRGB(0.55 + 0.4 * (i / BALLS), 0.65, 1).color;
class Galton extends Phaser.Scene {
  init(data) { this.withPegs = data.withPegs; }
  create() {
    this.cameras.main.setBackgroundColor(BG);
    const statics = this.physics.add.staticGroup();
    this.pegs = this.physics.add.staticGroup();
    for (let r = 0; r < ROWS; r++) {
      const n = r % 2 ? 11 : 12, x0 = r % 2 ? PITCH : PITCH / 2;
      for (let c = 0; c < n; c++) {
        const peg = this.add.circle(x0 + c * PITCH, 110 + r * 34, PEG_R, 0x8a93a6);
        this.pegs.add(peg);
        peg.body.setCircle(PEG_R);
      }
    }
    // bin walls at 20, 60, ... so the drop point (x = 240) is the middle of a bin; a round cap on each
    // wall stops balls from balancing on a flat top
    for (let k = 0; k < W / PITCH; k++) {
      const x = PITCH / 2 + k * PITCH;
      statics.add(this.add.rectangle(x, (BIN_TOP + FLOOR) / 2, 4, FLOOR - BIN_TOP, 0x3a4252));
      const cap = this.add.circle(x, BIN_TOP, 3, 0x3a4252);
      statics.add(cap); cap.body.setCircle(3);
    }
    // the floor is the world's bottom bound: Arcade separates against bounds more firmly than against
    // a thin static body, which a heavy pile can push balls through
    this.physics.world.setBounds(0, 0, W, FLOOR);
    this.add.rectangle(W / 2, (FLOOR + H) / 2, W, H - FLOOR, 0x3a4252);
    this.balls = this.physics.add.group({ bounceX: 0.4, bounceY: 0.3, collideWorldBounds: true });
    if (this.withPegs) this.physics.add.collider(this.balls, this.pegs);
    this.physics.add.collider(this.balls, statics);
    this.physics.add.collider(this.balls, this.balls);
    this.spawned = 0;
    this.entry = new Map();
    this.frame = 0;
  }
  update() {
    for (const b of this.balls.getChildren())
      if (!this.entry.has(b) && b.body.center.y > BIN_TOP) this.entry.set(b, binOf(b.body.center.x));
    if (this.frame++ % 20 === 0 && this.spawned < BALLS) {   // 20 frames: the last ball has fallen ~33 px, clear of the spawn point
      const x = W / 2 + Phaser.Math.RND.realInRange(-3, 3);   // game config `seed` makes this repeatable
      const ball = this.add.circle(x, 24, BALL_R, hue(this.spawned));
      this.balls.add(ball);
      ball.body.setCircle(BALL_R);
      this.spawned++;
    }
  }
}

async function runBoard(type, withPegs) {
  const game = await makeGame({ type, width: W, height: H, seed: ['galton-board'],
    physics: { default: 'arcade', arcade: { gravity: { y: 600 } } } });
  game.scene.add('board', Galton, true, { withPegs });
  game.stepFrame();
  const scene = game.scene.getScene('board');
  for (let i = 0; i < STEPS; i++) game.stepFrame();
  const balls = scene.balls.getChildren().map((b) => ({ x: b.body.center.x, y: b.body.center.y, color: b.fillColor, entry: scene.entry.get(b) }));
  return { game, balls };
}
const binOf = (x) => Math.floor((x + PITCH / 2) / PITCH);   // 0..12, bin 6 is under the drop point
const histogram = (balls) => { const h = new Array(W / PITCH + 1).fill(0); for (const b of balls) h[binOf(b.x)]++; return h; };

// ---- 2 + 3. CANVAS run
const main = await runBoard(Phaser.CANVAS, true);
const ctx = main.game.canvas.getContext('2d');
const px = (x, y) => [...ctx.getImageData(Math.round(x), Math.round(y), 1, 1).data];
check(main.game.renderer?.constructor?.name === 'CanvasRenderer', `renderer: ${main.game.renderer?.constructor?.name}`);
const bg = [(BG >> 16) & 255, (BG >> 8) & 255, BG & 255, 255];
check(px(2, 2).join() === bg.join(), `corner = background ${bg} (got ${px(2, 2)})`);
const probe = main.balls.reduce((a, b) => (b.y > a.y ? b : a));   // lowest ball, at rest on the floor
const want = [(probe.color >> 16) & 255, (probe.color >> 8) & 255, probe.color & 255];
const got = px(probe.x, probe.y);
check(want.every((v, i) => Math.abs(v - got[i]) <= 2), `pixel at a settled ball's body centre = its fill ${want} (got ${got.slice(0, 3)})`);

const inBins = main.balls.filter((b) => b.y > BIN_TOP && b.y < FLOOR).length;
const hist = histogram(main.balls);
const mean = main.balls.reduce((s, b) => s + binOf(b.x), 0) / BALLS;
console.log('bins', hist.join(' '));
check(main.balls.length === BALLS && inBins === BALLS, `all ${BALLS} balls spawned and inside the bins after ${STEPS} steps (${inBins})`);
const sd = (balls) => { const m = balls.reduce((s, b) => s + binOf(b.x), 0) / balls.length;
  return Math.sqrt(balls.reduce((s, b) => s + (binOf(b.x) - m) ** 2, 0) / balls.length); };
check(hist.filter((v) => v > 0).length >= 5 && Math.abs(mean - 6) < 1,
  `spread over ${hist.filter((v) => v > 0).length} bins, mean bin ${mean.toFixed(2)} (drop point: bin 6), sd ${sd(main.balls).toFixed(2)} bins`);

// ---- 4. HEADLESS rerun, same seed
const again = await runBoard(Phaser.HEADLESS, true);
check(again.balls.every((b, i) => b.x === main.balls[i].x && b.y === main.balls[i].y),
  'HEADLESS rerun with the same seed: identical final positions for every ball');

// ---- 5. negative control: no peg collider
const control = await runBoard(Phaser.HEADLESS, false);
const ch = histogram(control.balls);
const firstEntries = (r) => r.balls.slice(0, 20).map((b) => b.entry);
const boardEntry = new Set(firstEntries(main)), controlEntry = firstEntries(control);
console.log('control bins', ch.join(' '));
check(boardEntry.size >= 4, `board: first 20 balls enter ${boardEntry.size} different bins (${[...boardEntry].sort((a, b) => a - b)})`);
check(controlEntry.every((e) => e === 6), `negative control (no pegs): first 20 balls all enter bin 6 (${controlEntry.join('')})`);

const url = main.game.canvas.toDataURL('image/png');
writeFileSync(OUT, Buffer.from(url.split(',')[1], 'base64'));
console.log('wrote', OUT);
process.exit(fail);
