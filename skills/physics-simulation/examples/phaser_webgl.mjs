// Phaser 4 (MIT) WebGLRenderer in Node: the same Arcade Physics scene drawn by Phaser's CanvasRenderer
// (jsdom + @napi-rs/canvas) and by its WebGLRenderer on headless-gl (the `gl` package, WebGL 1 under
// xvfb), then a WebGL-only camera filter. See ../scripts/phaser-node.mjs for the setup.
//
// Scene: 60 balls of 8 colours (textures made with Graphics.generateTexture), one sprite rotated,
// scaled and tinted, three static bars; Arcade bounces everything inside the world bounds for 240 steps.
//
// Checks (exit 1 on failure):
//   1. the WEBGL game really uses WebGLRenderer (and the CANVAS game CanvasRenderer)
//   2. physics does not depend on the renderer: after 240 steps every ball has bit-identical x, y, vx, vy
//   3. pixels: the background corner and the centre of every ball are the same colour in both renderers
//      (within 2 levels), and >= 97 % of all pixels agree within 8 levels (edges are antialiased differently)
//   4. tint: in WebGL the white sprite tinted 0xff4060 reads (255, 64, 96) at its centre; the
//      CanvasRenderer ignores the tint and draws it white (the one visible difference between the panels)
//   5. a second WebGL run gives a byte-identical frame
//   6. WebGL-only filter: with the camera's Pixelate filter (amount 6 = 8 px cells), >= 95 % of the 8x8
//      cells that hold an edge in the plain frame become one colour, and the mean colour stays within 3 levels
// Usage: node phaser_webgl.mjs --out phaser_webgl.png   (run `npm install` in ../scripts first;
// re-runs itself under xvfb-run when there is no $DISPLAY)
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { setupPhaser } from '../scripts/phaser-node.mjs';

if (process.platform === 'linux' && !process.env.DISPLAY) {
  const r = spawnSync('xvfb-run', ['-a', '-s', '-screen 0 1280x1024x24', process.execPath, ...process.argv.slice(1)],
    { stdio: 'inherit' });
  if (r.error) { console.log('SKIPPED: no X display and no xvfb-run (headless-gl needs one)'); process.exit(0); }
  process.exit(r.status ?? 1);
}

const require = createRequire(new URL('../scripts/', import.meta.url));
const createGL = require('gl');
const { createCanvas } = require('@napi-rs/canvas');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : d; };
const OUT = opt('out', 'phaser_webgl.png');
const { Phaser, makeGame } = await setupPhaser({ createGL });

const W = 480, H = 320, N = 60, R = 9, STEPS = 240, BG = 0x14161f;
const COLORS = [0xf25f5c, 0xffe066, 0x70c1b3, 0x247ba0, 0xb388eb, 0xff9f1c, 0x9be564, 0xf7f7ff];
let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };

class Bounce extends Phaser.Scene {
  init(data) { this.pixelate = data.pixelate; }
  create() {
    this.cameras.main.setBackgroundColor(BG);
    if (this.pixelate) this.cameras.main.filters.internal.addPixelate(6);
    COLORS.forEach((c, i) => {
      const g = this.make.graphics({ add: false });
      g.fillStyle(c, 1).fillCircle(R, R, R).generateTexture(`ball${i}`, 2 * R, 2 * R).destroy();
    });
    const w = this.make.graphics({ add: false });
    w.fillStyle(0xffffff, 1).fillRect(0, 0, 40, 40).generateTexture('white', 40, 40).destroy();
    this.tinted = this.add.image(400, 60, 'white').setScale(1.2).setAngle(30).setTint(0xff4060);
    const bars = this.physics.add.staticGroup();
    for (const [x, y, w2] of [[120, 230, 140], [330, 170, 120], [240, 95, 90]])
      bars.add(this.add.rectangle(x, y, w2, 10, 0x5c6378));
    this.balls = [];
    const rnd = new Phaser.Math.RandomDataGenerator(['phaser-webgl']);
    for (let i = 0; i < N; i++) {
      const b = this.physics.add.image(rnd.between(20, W - 20), rnd.between(20, H - 20), `ball${i % COLORS.length}`);
      b.setCircle(R).setBounce(1).setCollideWorldBounds(true).setVelocity(rnd.between(-220, 220), rnd.between(-220, 220));
      b.colour = COLORS[i % COLORS.length];
      this.balls.push(b);
    }
    this.physics.add.collider(this.balls, bars);
  }
}

async function run(type, pixelate = false) {
  const game = await makeGame({ type, width: W, height: H, physics: { default: 'arcade' },
    scene: [] });
  game.scene.add('b', Bounce, true, { pixelate });
  game.stepFrame();
  for (let i = 0; i < STEPS; i++) game.stepFrame();
  const scene = game.scene.getScene('b');
  let px;
  if (type === Phaser.WEBGL) {
    const gl = game.renderer.gl, raw = new Uint8Array(W * H * 4);
    gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, raw);
    px = new Uint8Array(W * H * 4);                       // flip: GL rows are bottom-up
    for (let y = 0; y < H; y++) px.set(raw.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
  } else {
    px = new Uint8Array(game.canvas.getContext('2d').getImageData(0, 0, W, H).data);
  }
  const state = scene.balls.map((b) => [b.x, b.y, b.body.velocity.x, b.body.velocity.y]);
  const balls = scene.balls.map((b) => ({ x: Math.round(b.body.center.x), y: Math.round(b.body.center.y), c: b.colour }));
  const renderer = game.renderer.constructor.name || (game.renderer.type === Phaser.WEBGL ? 'WebGLRenderer' : 'CanvasRenderer');
  return { px, state, balls, renderer, rendererType: game.renderer.type, tinted: scene.tinted };
}

const at = (px, x, y) => [...px.subarray((y * W + x) * 4, (y * W + x) * 4 + 3)];
const near = (a, b, tol) => a.every((v, i) => Math.abs(v - b[i]) <= tol);
const rgb = (c) => [(c >> 16) & 255, (c >> 8) & 255, c & 255];

const cv = await run(Phaser.CANVAS);
const wg = await run(Phaser.WEBGL);
check(wg.rendererType === Phaser.WEBGL && cv.rendererType === Phaser.CANVAS,
  `renderers: WEBGL game -> type ${wg.rendererType} (WEBGL=${Phaser.WEBGL}), CANVAS game -> type ${cv.rendererType}`);

const same = cv.state.every((s, i) => s.every((v, k) => Object.is(v, wg.state[i][k])));
check(same, `Arcade state of ${N} balls after ${STEPS} steps bit-identical under both renderers`);

const corner = [at(cv.px, 2, 2), at(wg.px, 2, 2)];
const centres = wg.balls.filter((b) => b.x > R && b.x < W - R && b.y > R && b.y < H - R);
const centreOK = centres.filter((b) => near(at(cv.px, b.x, b.y), at(wg.px, b.x, b.y), 2)).length;
let agree = 0, sum = 0;
for (let i = 0; i < W * H; i++) {
  let m = 0;
  for (let k = 0; k < 3; k++) { const d = Math.abs(cv.px[i * 4 + k] - wg.px[i * 4 + k]); m = Math.max(m, d); sum += d; }
  if (m <= 8) agree++;
}
check(near(corner[0], rgb(BG), 0) && near(corner[1], rgb(BG), 0), `background corner canvas ${corner[0]}, webgl ${corner[1]} (expect ${rgb(BG)})`);
check(centreOK === centres.length, `ball centres same colour in both renderers: ${centreOK}/${centres.length}`);
check(agree / (W * H) >= 0.97, `pixels within 8 levels: ${(100 * agree / (W * H)).toFixed(2)} %, mean abs diff ${(sum / (W * H * 3)).toFixed(3)}`);

const tintPx = at(wg.px, 400, 60), tintCv = at(cv.px, 400, 60);
check(near(tintPx, [255, 64, 96], 1) && near(tintCv, [255, 255, 255], 0),
  `tint 0xff4060 on a white texture: WebGL ${tintPx}, Canvas ${tintCv} (CanvasRenderer draws images untinted)`);

const wg2 = await run(Phaser.WEBGL);
check(Buffer.compare(Buffer.from(wg.px), Buffer.from(wg2.px)) === 0, 'second WebGL run: byte-identical frame');

const pix = await run(Phaser.WEBGL, true);
// 8x8 cells (from the top-left corner) that hold one colour (within 1 level)
const cellUniform = (px, cx, cy) => {
  const ref = at(px, cx, cy);
  for (let y = cy; y < cy + 8; y++) for (let x = cx; x < cx + 8; x++) if (!near(at(px, x, y), ref, 1)) return false;
  return true;
};
let edgeCells = 0, flattened = 0;
for (let cy = 0; cy + 8 <= H; cy += 8) for (let cx = 0; cx + 8 <= W; cx += 8)
  if (!cellUniform(wg.px, cx, cy)) { edgeCells++; if (cellUniform(pix.px, cx, cy)) flattened++; }
const meanOf = (px) => [0, 1, 2].map((k) => { let s = 0; for (let i = 0; i < W * H; i++) s += px[i * 4 + k]; return s / (W * H); });
const mPlain = meanOf(wg.px), mPix = meanOf(pix.px);
check(edgeCells > 100 && flattened / edgeCells >= 0.95 && mPlain.every((v, k) => Math.abs(v - mPix[k]) < 3),
  `Pixelate(6) camera filter: ${flattened}/${edgeCells} cells with edges in the plain frame become one colour; ` +
  `mean RGB ${mPlain.map((v) => v.toFixed(1))} -> ${mPix.map((v) => v.toFixed(1))}`);

// gallery: canvas | webgl | webgl + pixelate, labelled
const sheet = createCanvas(W * 3 + 20, H + 30), ctx = sheet.getContext('2d');
ctx.fillStyle = '#0b0c10'; ctx.fillRect(0, 0, sheet.width, sheet.height);
[[cv.px, 'CanvasRenderer'], [wg.px, 'WebGLRenderer (headless-gl)'], [pix.px, 'WebGL + Pixelate filter']].forEach(([px, label], i) => {
  const img = ctx.createImageData(W, H);
  for (let k = 0; k < W * H; k++) { img.data[k * 4] = px[k * 4]; img.data[k * 4 + 1] = px[k * 4 + 1]; img.data[k * 4 + 2] = px[k * 4 + 2]; img.data[k * 4 + 3] = 255; }
  ctx.putImageData(img, i * (W + 10), 30);
  ctx.fillStyle = '#d8dbe5'; ctx.font = '16px sans-serif'; ctx.fillText(label, i * (W + 10) + 6, 21);
});
const { writeFileSync } = await import('node:fs');
writeFileSync(OUT, sheet.toBuffer('image/png'));
console.log(`wrote ${OUT}`);
process.exit(fail);
