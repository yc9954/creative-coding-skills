// PixiJS v8 rendered in Node with @pixi/node (headless-gl WebGL 1 + node-canvas), run under xvfb-run.
// Written here. Checks what the WebGL renderer actually writes, then renders a flow-field poster from
// one ParticleContainer with additive blending.
//   1. renderer: WebGL, version 1 (headless-gl has no WebGL 2; Pixi v8 falls back)
//   2. Graphics fills: exact colour, background exact, 50 % alpha = src*a + dst*(1-a)
//   3. blend modes: 'add' sums colours where two rects overlap; control 'normal' shows the top one
//   4. ParticleContainer: 19,200 tinted 4x4 particles tile the canvas, every cell's centre = its tint;
//      static alpha change is ignored until update(), shown after it (only position is dynamic by default)
//   5. extract.pixels(container) is cropped to the container's bounds, not the canvas
//   6. the poster renders twice to identical pixels
// Usage: xvfb-run -a node pixi_node_particles.mjs --out pixi_particles.png   (npm install in ../scripts)
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
const require = createRequire(new URL('../scripts/package.json', import.meta.url));
const PIXI = await import(require.resolve('@pixi/node').replace(/index\.js$/, 'index.mjs'));
const { Application, Container, Graphics, ParticleContainer, Particle, Rectangle, RenderTexture } = PIXI;

const W = 640, H = 480, BG = 0x0b0d17;
let fails = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fails++; };
const rgb = (c) => [(c >> 16) & 255, (c >> 8) & 255, c & 255];
const hex = (a) => '#' + a.slice(0, 3).map((v) => v.toString(16).padStart(2, '0')).join('');

const app = new Application();
await app.init({ width: W, height: H, background: BG, antialias: false, preference: 'webgl', resolution: 1 });
const R = app.renderer;

// render a container into a full-canvas render texture and read it back (top-left origin, RGBA)
const rt = RenderTexture.create({ width: W, height: H });
function grab(container) {
  R.render({ container, target: rt, clear: true, clearColor: BG });
  const { pixels } = R.extract.pixels({ target: rt, frame: new Rectangle(0, 0, W, H) });
  return { at: (x, y) => Array.from(pixels.slice((y * W + x) * 4, (y * W + x) * 4 + 4)), pixels };
}
const near = (a, b, t = 1) => a.slice(0, 3).every((v, i) => Math.abs(v - b[i]) <= t);

// 1. renderer -------------------------------------------------------------------------------------
ok(R.type === 1 && R.name === 'webgl' && R.context.webGLVersion === 1,
  `renderer: ${R.name} (type ${R.type}), WebGL ${R.context.webGLVersion} through headless-gl`);

// 2. Graphics fills ------------------------------------------------------------------------------
{
  const s = new Container();
  s.addChild(new Graphics().rect(20, 20, 100, 80).fill(0xff3366));
  s.addChild(new Graphics().rect(200, 20, 100, 80).fill({ color: 0x00ff00, alpha: 0.5 }));
  const p = grab(s);
  const half = rgb(BG).map((d, i) => [0, 255, 0][i] * 0.5 + d * 0.5);
  ok(near(p.at(70, 60), rgb(0xff3366), 0) && near(p.at(5, 5), rgb(BG), 0) && near(p.at(250, 60), half, 1),
    `fills: solid ${hex(p.at(70, 60))} (want #ff3366), background ${hex(p.at(5, 5))}, 50 % green over it ${hex(p.at(250, 60))} ` +
    `(want ${half.map((v) => v.toFixed(1)).join(', ')})`);
}

// 3. blend modes ---------------------------------------------------------------------------------
function twoRects(mode) {
  const s = new Container();
  for (const x of [20, 80]) { const g = new Graphics().rect(x, 150, 100, 80).fill(0x604020); g.blendMode = mode; s.addChild(g); }
  return grab(s);
}
{
  const add = twoRects('add'), nor = twoRects('normal');
  const one = rgb(BG).map((d, i) => Math.min(255, d + rgb(0x604020)[i])), two = one.map((v, i) => Math.min(255, v + rgb(0x604020)[i]));
  ok(near(add.at(50, 190), one, 1) && near(add.at(100, 190), two, 1) && near(nor.at(100, 190), rgb(0x604020), 0),
    `blend 'add': one rect ${hex(add.at(50, 190))} (bg + colour ${hex(one)}), overlap ${hex(add.at(100, 190))} (bg + 2 colours ${hex(two)}); ` +
    `control 'normal': overlap ${hex(nor.at(100, 190))}`);
}

// 4. ParticleContainer tiling --------------------------------------------------------------------
const white = R.generateTexture(new Graphics().rect(0, 0, 4, 4).fill(0xffffff));
const COLS = W / 4, ROWS = H / 4, N = COLS * ROWS;
const tintOf = (i) => (((i * 2654435761) >>> 0) & 0xffffff) | 0x404040;     // hashed, never darker than #404040
{
  const pc = new ParticleContainer({ dynamicProperties: { position: true, color: false } });
  for (let i = 0; i < N; i++) pc.addParticle(new Particle({ texture: white, x: (i % COLS) * 4, y: Math.floor(i / COLS) * 4, tint: tintOf(i) }));
  const s = new Container(); s.addChild(pc);
  const cellOk = (p, hidden) => { let bad = 0; for (let i = 0; i < N; i++) {
    const want = hidden(i) ? rgb(BG) : rgb(tintOf(i)); if (!near(p.at((i % COLS) * 4 + 2, Math.floor(i / COLS) * 4 + 2), want, 0)) bad++; } return bad; };
  const bad0 = cellOk(grab(s), () => false);
  const hide = (i) => i % 7 === 0;
  pc.particleChildren.forEach((q, i) => { if (hide(i)) q.alpha = 0; });
  const badStale = cellOk(grab(s), () => false);                 // alpha is static: not uploaded yet
  pc.update();
  const badAfter = cellOk(grab(s), hide);
  ok(pc.particleChildren.length === N && bad0 === 0 && badStale === 0 && badAfter === 0,
    `ParticleContainer: ${N} particles tile the canvas, ${N - bad0}/${N} cell centres equal their tint; alpha 0 on every 7th ` +
    `is ignored before update() (${N - badStale}/${N} unchanged) and shown after it (${N - badAfter}/${N} as expected)`);
}

// 5. extract crops to bounds ---------------------------------------------------------------------
{
  const s = new Container(); s.addChild(new Graphics().rect(120, 20, 40, 60).fill(0xffffff));
  const e = R.extract.pixels(s);
  ok(e.width === 40 && e.height === 60, `extract.pixels(container) returns ${e.width}x${e.height} (the content bounds), ` +
    `not ${W}x${H}; pass a frame or render to a texture for canvas coordinates`);
}

// 6. poster: flow-field streaks, one ParticleContainer, additive -----------------------------------
function rng(seed) { return () => { seed = (seed + 0x6d2b79f5) >>> 0; let t = seed; t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const dot = R.generateTexture(new Graphics().circle(2, 2, 2).fill(0xffffff));
function poster(seed = 3) {
  const rnd = rng(seed), pc = new ParticleContainer({ dynamicProperties: { position: false } });
  pc.blendMode = 'add';
  const field = (x, y) => 2.2 * Math.sin(x * 0.011 + Math.cos(y * 0.013) * 1.7) + 1.3 * Math.cos(y * 0.009 - x * 0.004);
  let count = 0;
  for (let k = 0; k < 5000; k++) {
    let x = rnd() * W, y = rnd() * H;
    for (let s = 0; s < 40; s++) {
      const a = field(x, y); x += Math.cos(a) * 2.2; y += Math.sin(a) * 2.2;
      if (x < 0 || y < 0 || x > W || y > H) break;
      const h = (a / (2 * Math.PI) + 1) % 1;
      const c = [0, 1, 2].map((j) => Math.round(255 * (0.5 + 0.5 * Math.cos(2 * Math.PI * (h + j / 3)))));
      pc.addParticle(new Particle({ texture: dot, x: x - 2, y: y - 2, tint: (c[0] << 16) | (c[1] << 8) | c[2], alpha: 0.11 }));
      count++;
    }
  }
  const s = new Container(); s.addChild(pc);
  return { p: grab(s), count };
}
const A = poster(), Bp = poster();
let lit = 0; for (let i = 0; i < W * H; i++) if (!near(Array.from(A.p.pixels.slice(i * 4, i * 4 + 3)), rgb(BG), 3)) lit++;
ok(Buffer.compare(Buffer.from(A.p.pixels), Buffer.from(Bp.p.pixels)) === 0 && lit > W * H * 0.3,
  `poster: ${A.count} particles in one additive ParticleContainer, ${(100 * lit / (W * H)).toFixed(1)} % of pixels lit; second render identical`);

// write the poster PNG through node-canvas (the canvas @pixi/node already depends on)
const { createCanvas } = require('canvas');
const cv = createCanvas(W, H), ctx = cv.getContext('2d'), img = ctx.createImageData(W, H);
img.data.set(A.p.pixels); ctx.putImageData(img, 0, 0);
const out = process.argv[process.argv.indexOf('--out') + 1] || 'pixi_particles.png';
writeFileSync(out, cv.toBuffer('image/png'));
console.log('poster ->', out);
console.log(fails ? `pixi_node_particles: ${fails} FAILED` : 'pixi_node_particles: ALL PASSED');
process.exit(fails ? 1 : 0);
