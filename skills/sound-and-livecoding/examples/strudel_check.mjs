// Executable spec of Strudel / Tidal mini-notation, checked against @strudel/core + @strudel/mini 1.3.0.
// Usage: node strudel_check.mjs <depsDir>     (every row in references/strudel-tidal.md comes from here)
import path from 'path'; import { createRequire } from 'module'; import { pathToFileURL } from 'url';
import { groove } from './strudel-groove.js';
const req = createRequire(path.resolve(process.argv[2], 'package.json'));
const imp = (n) => import(pathToFileURL(req.resolve(n)).href);
const S = await imp('@strudel/core'); const M = await imp('@strudel/mini'); M.miniAllStrings();
const { s, note, n, stack, cat, seq } = S;

// Onsets in [c0, c1) as "time:value" strings, sorted by time.
const ev = (p, c0 = 0, c1 = 1) => p.queryArc(c0, c1).filter((h) => h.hasOnset())
  .sort((a, b) => a.whole.begin.valueOf() - b.whole.begin.valueOf())
  .map((h) => `${h.whole.begin.toFraction()}:${[h.value.note ?? h.value.s, h.value.n].filter((x) => x !== undefined).join(':')}`).join(' ');
let fails = 0;
const expect = (label, got, want) => { const ok = got === want; fails += !ok;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${label.padEnd(30)} ${got}${ok ? '' : '   (want ' + want + ')'}`); };

expect("s('bd sd')", ev(s('bd sd')), '0:bd 1/2:sd');
expect("s('bd*2 sd')", ev(s('bd*2 sd')), '0:bd 1/4:bd 1/2:sd');
expect("s('[bd bd] sd')", ev(s('[bd bd] sd')), '0:bd 1/4:bd 1/2:sd');
expect("s('bd . sd sd')", ev(s('bd . sd sd')), '0:bd 1/2:sd 3/4:sd');
expect("s('<bd sd cp>') cycles 0-3", ev(s('<bd sd cp>'), 0, 3), '0:bd 1:sd 2:cp');
expect("s('bd ~ sd -')", ev(s('bd ~ sd -')), '0:bd 1/2:sd');
expect("s('[bd,hh] sd')", ev(s('[bd,hh] sd')), '0:bd 0:hh 1/2:sd');
expect("s('bd!3 sd')", ev(s('bd!3 sd')), '0:bd 1/4:bd 1/2:bd 3/4:sd');
expect("s('bd@3 sd')", ev(s('bd@3 sd')), '0:bd 3/4:sd');
expect("s('bd _ _ sd')", ev(s('bd _ _ sd')), '0:bd 3/4:sd');
expect("s('bd(3,8)')", ev(s('bd(3,8)')), '0:bd 3/8:bd 3/4:bd');
expect("s('bd(3,8,2)')", ev(s('bd(3,8,2)')), '0:bd 1/4:bd 5/8:bd');
expect("s('bd sd/2') cycles 0-2", ev(s('bd sd/2'), 0, 2), '0:bd 1/2:sd 1:bd');
expect("s('bd:3 sd')", ev(s('bd:3 sd')), '0:bd:3 1/2:sd');
expect("note('<c e g>*2')", ev(note('<c e g>*2')), '0:c 1/2:e');
expect("note('[c,e,g] ~ a*2')", ev(note('[c,e,g] ~ a*2')), '0:c 0:e 0:g 2/3:a 5/6:a');
expect("n('0 .. 3')", ev(n('0 .. 3')), '0:0 1/4:1 1/2:2 3/4:3');
expect("s('bd sd').fast(2)", ev(s('bd sd').fast(2)), '0:bd 1/4:sd 1/2:bd 3/4:sd');
expect("s('bd sd').slow(2) cycles 0-2", ev(s('bd sd').slow(2), 0, 2), '0:bd 1:sd');
expect("cat(s('bd'), s('sd sd'))", ev(cat(s('bd'), s('sd sd')), 0, 2), '0:bd 1:sd 3/2:sd');
expect("seq('bd', 'sd') (= 'bd sd')", ev(seq(s('bd'), s('sd'))), '0:bd 1/2:sd');
expect("s('bd sd').rev()", ev(s('bd sd').rev()), '0:sd 1/2:bd');
expect("s('bd sd').firstOf(2, fast(2))", ev(s('bd sd').firstOf(2, (x) => x.fast(2)), 0, 2), '0:bd 1/4:sd 1/2:bd 3/4:sd 1:bd 3/2:sd');

// Randomness is deterministic (seeded by cycle position): same query -> same result.
const r1 = ev(s('hh*16?'), 0, 4), r2 = ev(s('hh*16?'), 0, 4), cnt = r1.split(' ').filter(Boolean).length;
expect("s('hh*16?') deterministic", String(r1 === r2 && cnt > 16 && cnt < 48), 'true');
const pick = ev(s('[bd|sd|cp]*8'), 0, 2);
expect("s('[bd|sd|cp]*8') varied", String(new Set(pick.split(' ').map((x) => x.split(':')[1])).size > 1), 'true');

// The groove used by the examples: counts per 4 cycles.
const g = groove(S).queryArc(0, 4).filter((h) => h.hasOnset());
const count = (name) => g.filter((h) => h.value.s === name).length;
expect('groove counts bd/sd/hh/pluck/bell', [count('bd'), count('sd'), count('hh'), count('pluck'), count('bell')].join('/'), '16/8/16/32/6');
console.log(fails ? `${fails} FAILED` : 'ALL MINI-NOTATION CHECKS PASSED');
process.exit(fails ? 1 : 0);
