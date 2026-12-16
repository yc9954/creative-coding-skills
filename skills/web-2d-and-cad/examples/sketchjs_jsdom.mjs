// sketch.js (soulwire, MIT, npm sketch-js 1.1.3) run unchanged inside jsdom with node-canvas, with a manual
// animation-frame queue and a fake clock so every frame is reproducible. Written here.
// Checks what the library does, measured:
//   1. the sketch IS the 2D context (fillRect on it), fullscreen takes the window size, fullscreen:false keeps yours
//   2. lifecycle: setup once, resize once, then update before draw every frame; dt/millis follow the clock
//   3. autoclear clears every frame (one dot), autoclear:false keeps earlier frames (control)
//   4. interval: 3 runs update/draw on every 3rd animation frame
//   5. one input standard: a mouse event also fires the touch callback and a touch fires the mouse one;
//      mouse = touches[0], dx/dy, dragging between down and up
//   6. keys map: keydown SPACE sets keys.SPACE and keys[32], keyup clears them
//   7. autopause: window blur stops update/draw, focus resumes; stop()/start()
//   8. globals: PI, TWO_PI, map, lerp and random(min,max) / random(array) installed on the window
// then renders a seeded particle sketch to PNG twice (identical).
// Usage: node sketchjs_jsdom.mjs --out sketchjs_particles.png   (npm install in ../scripts)
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
const require = createRequire(new URL('../scripts/package.json', import.meta.url));
const { JSDOM } = require('jsdom');
const LIB = readFileSync(require.resolve('sketch-js'), 'utf8');

let fails = 0;
const ok = (c, m) => { console.log((c ? 'OK   ' : 'FAIL ') + m); if (!c) fails++; };

// A fresh window per test: manual rAF queue, a clock we advance, a seeded Math.random.
function makeWindow(seed = 1) {
  const dom = new JSDOM('<!doctype html><body></body>', { runScripts: 'outside-only', pretendToBeVisual: false });
  const w = dom.window;
  let now = 1_000_000, queue = [];
  const RealDate = w.Date;
  w.Date = class extends RealDate { constructor(...a) { super(...(a.length ? a : [now])); } static now() { return now; } };
  w.requestAnimationFrame = (cb) => { queue.push(cb); return queue.length; };
  w.cancelAnimationFrame = () => { queue = []; };
  let s = seed >>> 0;
  w.Math.random = () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  w.eval(LIB);                                     // the library, unchanged, as a browser global
  const frame = (ms = 16) => { now += ms; const q = queue; queue = []; q.forEach((cb) => cb(now)); };
  return { w, frame, Sketch: w.Sketch };
}
const px = (ctx, x, y) => Array.from(ctx.getImageData(x, y, 1, 1).data);

// 1. the sketch is the context ---------------------------------------------------------------
{
  const { w, Sketch } = makeWindow();
  const full = Sketch.create({ globals: false });
  const own = Sketch.create({ fullscreen: false, width: 200, height: 120, globals: false });
  own.fillStyle = '#ff3366'; own.fillRect(10, 10, 20, 20);
  ok(full.canvas.width === w.innerWidth && full.canvas.height === w.innerHeight && own.canvas.width === 200 &&
     own.canvas.height === 120 && typeof own.fillRect === 'function' && px(own, 15, 15).join() === '255,51,102,255' &&
     own.canvas.className.includes('sketch') && w.document.body.querySelectorAll('canvas').length === 2,
    `the sketch is a CanvasRenderingContext2D: fullscreen ${full.canvas.width}x${full.canvas.height} (window ${w.innerWidth}x${w.innerHeight}), ` +
    `fullscreen:false 200x120, fillRect on the sketch -> ${px(own, 15, 15)}, canvas class "${own.canvas.className.trim()}", appended to body`);
}

// 2. lifecycle and clock ----------------------------------------------------------------------
{
  const { frame, Sketch } = makeWindow();
  const log = [];
  const sk = Sketch.create({ fullscreen: false, width: 64, height: 64, globals: false,
    setup() { log.push('setup'); }, resize() { log.push('resize'); },
    update() { log.push('update'); }, draw() { log.push('draw'); } });
  const first = log.slice();                         // create() already ran one update() synchronously
  for (let i = 0; i < 3; i++) frame(20);
  ok(first.join() === 'setup,resize,update,draw' && log.slice(4).join() === 'update,draw,update,draw,update,draw' &&
     sk.dt === 20 && sk.millis === 60,
    `lifecycle: create() runs "${first.join(' ')}" at once, then each frame "update draw"; 3 frames of 20 ms -> dt ${sk.dt}, millis ${sk.millis} ` +
    `(the first frame's dt is 0: now is set at start)`);
}

// 3. autoclear vs not -------------------------------------------------------------------------
{
  const dots = (autoclear) => {
    const { frame, Sketch } = makeWindow();
    let i = 0;
    const sk = Sketch.create({ fullscreen: false, width: 80, height: 20, globals: false, autoclear,
      draw() { this.fillStyle = '#fff'; this.fillRect(4 + 16 * i++, 6, 8, 8); } });
    for (let k = 0; k < 3; k++) frame();
    return [0, 1, 2, 3].filter((j) => px(sk, 8 + 16 * j, 10)[3] > 0).length;
  };
  const a = dots(true), b = dots(false);
  ok(a === 1 && b === 4, `autoclear: ${a} dot left after 4 draws (each frame clears); control autoclear:false keeps ${b}`);
}

// 4. interval ---------------------------------------------------------------------------------
{
  const { frame, Sketch } = makeWindow();
  let draws = 0;
  Sketch.create({ fullscreen: false, width: 8, height: 8, globals: false, interval: 3, draw() { draws++; } });
  for (let k = 0; k < 9; k++) frame();
  ok(draws === 4, `interval 3: ${draws} draws in 1 + 9 animation frames (frames 0, 3, 6, 9)`);
}

// 5. mouse and touch are one standard ---------------------------------------------------------
{
  const { w, Sketch } = makeWindow();
  const got = [];
  const sk = Sketch.create({ fullscreen: false, width: 100, height: 100, globals: false,
    mousedown() { got.push('mousedown'); }, touchstart() { got.push('touchstart'); },
    mousemove() { got.push('mousemove'); }, touchmove() { got.push('touchmove'); },
    mouseup() { got.push('mouseup'); }, touchend() { got.push('touchend'); }, click() { got.push('click'); } });
  const ev = (type, x, y) => { const e = new w.MouseEvent(type, { clientX: x, clientY: y, bubbles: true, cancelable: true });
    sk.canvas.dispatchEvent(e); };   // jsdom: pageX = clientX (no scroll), getBoundingClientRect() all 0
  ev('mousedown', 30, 40); const dragDown = sk.dragging;
  ev('mousemove', 45, 32); const m = { ...sk.mouse };
  ev('mouseup', 45, 32);
  const mouseOrder = got.join(' ');
  // a touch event (jsdom has no TouchEvent constructor: an Event with a touches list is what the library reads)
  got.length = 0;
  const t = new w.Event('touchstart', { bubbles: true, cancelable: true });
  t.touches = [{ pageX: 12, pageY: 70 }, { pageX: 80, pageY: 20 }];
  sk.canvas.dispatchEvent(t);
  ok(mouseOrder === 'mousedown touchstart mousemove touchmove mouseup touchend' && got.join(' ') === 'mousedown touchstart' &&
     dragDown === true && sk.dragging === true && m.x === 45 && m.y === 32 && m.dx === 15 && m.dy === -8 &&
     sk.touches.length === 2 && sk.mouse.x === 12 && sk.touches[1].x === 80,
    `input: mouse events fire "${mouseOrder}"; a touchstart fires "${got.join(' ')}"; mouse after the move (${m.x},${m.y}) dx ${m.dx} dy ${m.dy}; ` +
    `dragging true after down, false after up, true again on touchstart; 2 touches, mouse copies touches[0] (${sk.mouse.x},${sk.mouse.y})`);
}

// 6. keys -------------------------------------------------------------------------------------
{
  const { w, Sketch } = makeWindow();
  const sk = Sketch.create({ fullscreen: false, width: 8, height: 8, globals: false });
  const key = (type, code) => { const e = new w.KeyboardEvent(type, { bubbles: true }); Object.defineProperty(e, 'keyCode', { value: code }); w.document.dispatchEvent(e); };
  key('keydown', 32); const down = [sk.keys.SPACE, sk.keys[32]];
  key('keyup', 32); const up = [sk.keys.SPACE, sk.keys[32]];
  key('keydown', 65);
  ok(down.join() === 'true,true' && up.join() === 'false,false' && sk.keys.A === true,
    `keys: keydown 32 -> keys.SPACE ${down[0]}, keys[32] ${down[1]}; keyup -> ${up}; keydown 65 -> keys.A ${sk.keys.A} (String.fromCharCode)`);
}

// 7. autopause and stop/start -----------------------------------------------------------------
{
  const { w, frame, Sketch } = makeWindow();
  let draws = 0;
  const sk = Sketch.create({ fullscreen: false, width: 8, height: 8, globals: false, draw() { draws++; } });
  frame(); const a = draws;
  w.dispatchEvent(new w.Event('blur')); frame(); frame(); const b = draws;
  w.dispatchEvent(new w.Event('focus')); frame(); const c = draws;
  sk.stop(); frame(); const d = draws; sk.start(); frame();
  ok(a === 2 && b === 2 && c === 3 && d === 3 && draws === 4,
    `autopause: draws ${a} -> blur, 2 frames -> ${b} -> focus, 1 frame -> ${c}; stop() holds at ${d}, start() resumes (${draws})`);
}

// 8. globals ----------------------------------------------------------------------------------
{
  const { w, Sketch } = makeWindow(7);
  Sketch.create({ fullscreen: false, width: 8, height: 8 });     // globals: true is the default
  const picks = new Set(); for (let i = 0; i < 200; i++) picks.add(w.random(['a', 'b', 'c']));
  let inRange = true; for (let i = 0; i < 200; i++) { const r = w.random(5, 9); if (r < 5 || r >= 9) inRange = false; }
  ok(w.PI === Math.PI && w.TWO_PI === 2 * Math.PI && w.map(5, 0, 10, 100, 200) === 150 && w.lerp(2, 4, 0.25) === 2.5 &&
     picks.size === 3 && inRange && typeof w.sin === 'function',
    `globals on window: PI, TWO_PI, sin...; map(5,0,10,100,200) = ${w.map(5, 0, 10, 100, 200)}, lerp(2,4,0.25) = ${w.lerp(2, 4, 0.25)}, ` +
    `random(['a','b','c']) hit ${[...picks].sort()}, random(5,9) stays in [5,9)`);
}

// gallery: seeded particles with trails (autoclear false + a translucent wash), 240 frames ---------
function poster() {
  const { frame, Sketch, w } = makeWindow(11);
  const W = 640, H = 400;
  const sk = Sketch.create({ fullscreen: false, width: W, height: H, autoclear: false,
    setup() {
      this.ps = Array.from({ length: 360 }, () => ({ x: w.random(W), y: w.random(H), a: w.random(w.TWO_PI), hue: w.random([195, 215, 330, 20]) }));
      this.fillStyle = '#0b0d17'; this.fillRect(0, 0, W, H);
    },
    update() {
      for (const p of this.ps) {
        p.a += 0.08 * w.sin(p.x * 0.011 + this.millis * 0.0004) + 0.05 * w.cos(p.y * 0.013);
        p.x = (p.x + 1.6 * w.cos(p.a) + W) % W; p.y = (p.y + 1.6 * w.sin(p.a) + H) % H;
      }
    },
    draw() {
      this.fillStyle = 'rgba(11,13,23,0.035)'; this.fillRect(0, 0, W, H);
      this.globalCompositeOperation = 'lighter';
      for (const p of this.ps) { this.fillStyle = `hsla(${p.hue},85%,60%,0.22)`; this.beginPath(); this.arc(p.x, p.y, 1.6, 0, w.TWO_PI); this.fill(); }
      this.globalCompositeOperation = 'source-over';
    } });
  for (let i = 0; i < 240; i++) frame(16);
  return sk;
}
const p1 = poster(), p2 = poster();
const img = (sk) => Buffer.from(sk.getImageData(0, 0, sk.canvas.width, sk.canvas.height).data);
const b1 = img(p1); let lit = 0; for (let i = 0; i < b1.length; i += 4) if (b1[i] + b1[i + 1] + b1[i + 2] > 80) lit++;
ok(Buffer.compare(b1, img(p2)) === 0 && lit > 0.05 * b1.length / 4,
  `poster: 360 particles x 240 frames with trails, ${(100 * lit / (b1.length / 4)).toFixed(1)} % of pixels lit; seeded second run identical`);
const out = process.argv[process.argv.indexOf('--out') + 1] || 'sketchjs_particles.png';
writeFileSync(out, Buffer.from(p1.canvas.toDataURL('image/png').split(',')[1], 'base64'));
console.log('poster ->', out.split('/').pop());
console.log(fails ? `sketchjs_jsdom: ${fails} FAILED` : 'sketchjs_jsdom: ALL PASSED');
process.exit(fails ? 1 : 0);
