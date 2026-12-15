// Render a LiveCodeLab-style program headlessly, or run the self-test.
//   node lcl-render.mjs program.lcl out.png [--frames 4] [--dt 0.35]
//   node lcl-render.mjs --selftest
import { readFileSync } from 'node:fs';
import { runFrame, render, LiveSession, apply4 } from './lcl-lang.mjs';
import { Image } from './raster.mjs';

const near = (a, b, e = 1e-9) => Math.abs(a - b) < e;
const pos = (it) => apply4(it.m, [0, 0, 0]);

function selftest() {
  const checks = [];
  const ok = (name, cond, info = '') => { checks.push(cond); console.log(`${cond ? 'PASS' : 'FAIL'} ${name}${info ? ' ' + info : ''}`); };
  let r = runFrame('box'); ok('bare "box" draws one box', r.world.items.length === 1 && r.world.items[0].kind === 'box');
  r = runFrame('move 1, 0, 0 >> box\nball');
  ok('scoped move: block gets it, next line does not', near(pos(r.world.items[0])[0], 1) && near(pos(r.world.items[1])[0], 0));
  r = runFrame('move 1, 0, 0\nbox\nball');
  ok('unscoped move persists for later lines', near(pos(r.world.items[0])[0], 1) && near(pos(r.world.items[1])[0], 1));
  r = runFrame('move 2\nbox');
  ok('one argument repeats to x, y, z (move 2 = move 2,2,2)', pos(r.world.items[0]).every(v => near(v, 2)));
  r = runFrame('move 1, 0, 0\n\tbox\n\tball\npeg');
  ok('indented block is scoped like >>', near(pos(r.world.items[1])[0], 1) && near(pos(r.world.items[2])[0], 0));
  r = runFrame('move 1, 0, 0 >> move 0, 1, 0 >> box');
  ok('>> chains nest transforms', near(pos(r.world.items[0])[0], 1) && near(pos(r.world.items[0])[1], 1));
  r = runFrame('rotate >> move 1, 0, 0 >> box', { time: 1, bpm: 120 });   // beat 2 -> rotate pi/2 about x and y
  const p = pos(r.world.items[0]);
  ok('rotate with no numbers uses the beat (beat/4*pi on x and y: Rx(pi/2)Ry(pi/2) takes +x to +y)', near(p[0], 0, 1e-9) && near(p[1], 1, 1e-9) && near(p[2], 0, 1e-9), `pos=${p.map(v => v.toFixed(3))}`);
  r = runFrame('scale >> box', { time: 0.25, bpm: 120 });
  const pulse = Math.exp(-Math.pow(Math.pow(0.5, 0.3) - 0.5, 2) / 0.05);
  ok('scale with no numbers uses 0.5 + pulse', near(r.world.items[0].m[0], 0.5 + pulse, 1e-9), `sx=${r.world.items[0].m[0].toFixed(4)}`);
  r = runFrame('move wave 2, 0, 0 >> box\nmove wave(), 0, 0 >> box', { time: 1 / 6, bpm: 120 });   // beat 1/3
  ok('wave f = sin(beat*f*pi), default f = 1', near(pos(r.world.items[0])[0], Math.sin(2 / 3 * Math.PI)) && near(pos(r.world.items[1])[0], Math.sin(Math.PI / 3)));
  r = runFrame('5 times with i\n\tbox i\n', { time: 0 });
  ok('times with loop variable 0..4', r.world.items.map(it => it.m[0]).join(',') === '0,1,2,3,4');
  r = runFrame('3 times >> rotate 0.1 >> box');
  ok('inline times loop', r.world.items.length === 3);
  r = runFrame('a = 2\nif a > 1\n\tbox\nelse\n\tball\nif a > 5 then peg else rect');
  ok('if / else blocks and if-then-else', r.world.items.map(i => i.kind).join() === 'box,rect');
  r = runFrame('double = (v) -> v * 2\nk = [10, 20, 30][1]\nbox double k');
  ok('lambda call and list index', near(r.world.items[0].m[0], 40));
  r = runFrame('flash = <scale 0.5>\nflash >> ball');
  ok('lazy lambda acts as an inlinable', near(r.world.items[0].m[0], 0.5));
  r = runFrame('fill red >> box\nbox\nnoFill >> ball');
  ok('fill scoped to its block, noFill', r.world.items[0].fill.join() === '255,0,0' && r.world.items[1].fill.join() === '255,255,255' && r.world.items[2].fill === null);
  r = runFrame('stroke 0, 255, 0\nbox');
  ok('stroke r, g, b persists', r.world.items[0].stroke.join() === '0,255,0');
  r = runFrame('doOnce bpm 60\n✓ doOnce bpm 30\nx = beat()', { time: 3 });
  ok('doOnce runs, ✓ doOnce is skipped', r.world.bpm === 60);
  let threw = ''; try { runFrame('box\n\t\tball'); } catch (e) { threw = e.message; }
  ok('bad indentation is a SyntaxError with a line number', /line 2/.test(threw), JSON.stringify(threw));
  // run as you type: feed every prefix of a program, frame by frame
  const target = 'rotate 0.3, 0.6, 0\n\tbox 1.5\n\tmove 1, 0, 0 >> ball 0.5';
  const live = new LiveSession(); let good = 0, kept = 0, blank = 0;
  for (let k = 1; k <= target.length; k++) {
    live.edit(target.slice(0, k)); const f = live.frame(0);
    if (!f) blank++; else if (f.live) good++; else kept++;
  }
  ok('run-as-you-type never crashes; broken prefixes keep the last good frame', good > 0 && kept > 0 && live.good === target, `live=${good} kept=${kept} empty=${blank} errors=${live.errors}`);
  const last = live.frame(0); ok('final live frame equals a fresh run', last.world.items.length === runFrame(target).world.items.length);
  const live2 = new LiveSession(); live2.edit('doOnce bpm 90\nbox'); live2.frame(0);
  ok('editor marks a doOnce that ran with ✓', live2.source.startsWith('✓ doOnce') && live2.frame(1).world.bpm === 120);
  const img = render(runFrame('fill orange\nbox 2').world, 64, 48);
  ok('renderer: centre pixel is lit box, corner is background', img.at(32, 24)[0] > 60 && img.at(1, 1).join() === '16,18,28', `centre=${img.at(32, 24)}`);
  const bad = checks.filter(c => !c).length;
  console.log(bad ? `${bad} self-test check(s) FAILED` : `LiveCodeLab-style self-test: ${checks.length} checks passed`);
  return bad ? 4 : 0;
}

const argv = process.argv.slice(2);
if (argv[0] === '--selftest') process.exit(selftest());
const [src, out] = argv;
const opt = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? Number(argv[i + 1]) : d; };
const frames = opt('--frames', 4), dt = opt('--dt', 0.35), W = 320, H = 240;
const code = readFileSync(src, 'utf8');
const sheet = new Image(W * frames + 8 * (frames - 1), H, [255, 255, 255]);
let items = 0;
for (let k = 0; k < frames; k++) {
  const { world } = runFrame(code, { time: k * dt });
  items += world.items.length;
  sheet.paste(render(world, W, H), k * (W + 8), 0);
}
sheet.save(out);
const st = sheet.stats();
console.log(`lcl render: ${frames} frames, ${items / frames} items per frame, stddev ${st.std.toFixed(1)} -> ${out}`);
if (st.std < 20) { console.error('FAIL lcl render: image looks blank'); process.exit(1); }
