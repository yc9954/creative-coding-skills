// Run a Shelly-style turtle program headlessly, or the self-test.
//   node turtle-render.mjs program.turtle out.png      (final drawing + four "as you type" frames)
//   node turtle-render.mjs --selftest
import { readFileSync } from 'node:fs';
import { parse, runTrampolined, runNaive, draw, TurtleLive, BudgetExceeded } from './turtle-lang.mjs';
import { Image } from './raster.mjs';

function selftest() {
  const checks = [];
  const ok = (name, cond, info = '') => { checks.push(cond); console.log(`${cond ? 'PASS' : 'FAIL'} ${name}${info ? ' ' + info : ''}`); };
  const close = (a, b) => Math.abs(a - b) < 1e-9;
  let T = runTrampolined(parse('repeat 4\n  forward 10\n  right 90\nend'));
  ok('square: 4 segments, turtle back home facing up', T.segs.length === 4 && close(T.x, 0) && close(T.y, 0) && T.h % 360 === 0);
  T = runTrampolined(parse('right 90\nforward 5'));
  ok('heading 0 is up, right turns clockwise', close(T.x, 5) && close(T.y, 0));
  T = runTrampolined(parse('def f(n)\n  if n < 2\n    return n\n  end\n  return f(n - 1) + f(n - 2)\nend\nlet x = f(15)\nforward x'));
  ok('recursive function with return values (fib 15 = 610)', close(T.y, 610));
  T = runTrampolined(parse('let a = 3\nif a > 2\n  pen red\nelse\n  pen blue\nend\nforward 1'));
  ok('if / else picks a branch', T.segs[0][4].join() === '220,50,47');
  T = runTrampolined(parse('penup\nforward 5\npendown\nfill gold\n  repeat 3\n    forward 10\n    right 120\n  end\nend'));
  ok('fill block records a closed polygon, penup draws nothing', T.fills.length === 1 && T.fills[0][0].length === 4 && T.segs.length === 3);
  // the point of trampolining: recursion 100000 deep
  const deep = parse('def walk(n)\n  if n > 0\n    forward 0.01\n    walk(n - 1)\n  end\nend\nwalk(100000)');
  let naive = '';
  try { runNaive(deep); naive = 'finished'; } catch (e) { naive = e instanceof RangeError ? 'RangeError' : e.message; }
  ok('negative control: a directly recursive runner overflows the JS stack at depth 100000', naive === 'RangeError', `(${naive})`);
  T = runTrampolined(deep, { budget: 5e7 });
  ok('trampolined runner finishes the same program', T.segs.length === 100000 && Math.abs(T.y - 1000) < 1e-6, `steps=${T.steps}`);
  const prog = parse(readFileSync(new URL('./garden.turtle', import.meta.url), 'utf8'));
  const a = runTrampolined(prog, { budget: 5e7 }), b = runNaive(prog);
  ok('trampolined and direct runners draw the same garden', a.segs.length === b.segs.length && a.segs.every((s, i) => s.slice(0, 4).every((v, j) => close(v, b.segs[i][j]))), `${a.segs.length} segments`);
  let caught = '';
  try { runTrampolined(parse('repeat 1000000000\n  forward 1\nend'), { budget: 1e5 }); } catch (e) { caught = e instanceof BudgetExceeded ? 'budget' : e.message; }
  ok('a runaway loop stops at the step budget instead of hanging', caught === 'budget');
  const src = readFileSync(new URL('./garden.turtle', import.meta.url), 'utf8');
  const live = new TurtleLive(); let liveFrames = 0, kept = 0;
  for (let k = 1; k <= src.length; k++) { const r = live.edit(src.slice(0, k)); if (r.live) liveFrames++; else kept++; }
  ok('run as you type: every prefix is safe, final frame equals the full run', live.good && live.good.segs.length === a.segs.length, `live=${liveFrames} kept=${kept} errors=${live.errors} budget=${live.timeouts}`);
  const bad = checks.filter(c => !c).length;
  console.log(bad ? `${bad} self-test check(s) FAILED` : `turtle self-test: ${checks.length} checks passed`);
  return bad ? 4 : 0;
}

const argv = process.argv.slice(2);
if (argv[0] === '--selftest') process.exit(selftest());
const [file, out] = argv;
const src = readFileSync(file, 'utf8');
const T = runTrampolined(parse(src), { budget: 5e7 });
const big = draw(T, 360, 360);
// four frames of typing the program: the canvas shows the last version that ran
const live = new TurtleLive(5e6), cuts = [0.35, 0.55, 0.75, 1].map(f => Math.round(src.length * f));
const sheet = new Image(360 + 8 + 2 * 176 + 8, 360, [255, 255, 255]);
sheet.paste(big, 0, 0);
let k = 0; const states = [];
for (let n = 1; n <= src.length; n++) {
  const r = live.edit(src.slice(0, n));
  if (n === cuts[k]) { states.push(r.live ? 'live' : 'kept'); sheet.paste(draw(r.T ?? { segs: [], fills: [] }, 176, 176), 368 + (k % 2) * 184, Math.floor(k / 2) * 184); k++; }
}
sheet.save(out);
const st = big.stats();
console.log(`turtle render: ${T.segs.length} segments, ${T.fills.length} fills, ${T.steps} trampoline steps, typing frames ${states.join('/')}, stddev ${st.std.toFixed(1)} -> ${out}`);
if (st.std < 20) { console.error('FAIL turtle render: image looks blank'); process.exit(1); }
