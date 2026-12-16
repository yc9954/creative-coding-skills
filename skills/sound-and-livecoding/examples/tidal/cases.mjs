// The same patterns as TidalCases.hs `shared`, queried with Strudel (@strudel/core + @strudel/mini),
// printed in the same "name<TAB>onsets" format, so compare_tidal_strudel.py can diff the two engines.
// Usage: node cases.mjs <depsDir>   (depsDir has node_modules with @strudel/core and @strudel/mini)
import path from 'path'; import { createRequire } from 'module'; import { pathToFileURL } from 'url';
const req = createRequire(path.resolve(process.argv[2], 'package.json'));
const imp = (n) => import(pathToFileURL(req.resolve(n)).href);
const S = await imp('@strudel/core'); const M = await imp('@strudel/mini');
const m = M.mini;
const { rev, fast, slow } = S;

const onsets = (p, c0, c1) => p.queryArc(c0, c1).filter((h) => h.hasOnset())
  .sort((a, b) => a.whole.begin.valueOf() - b.whole.begin.valueOf())
  .map((h) => `${h.whole.begin.toFraction()}:${h.value}`).join(' ');

const cases = [
  ['subdivide', onsets(m('bd*2 [sn cp]'), 0, 1)],
  ['euclid 3,8', onsets(m('bd(3,8)'), 0, 1)],
  ['euclid 5,8,2', onsets(m('bd(5,8,2)'), 0, 1)],
  ['euclid n-r', onsets(m('bd(5,8,6)'), 0, 1)], // Tidal's (5,8,2) written with Strudel's rotation direction
  ['alternate', onsets(m('<a b c>'), 0, 6)],
  ['fast 2', onsets(m('a b').fast(2), 0, 1)],
  ['slow 2', onsets(m('a b').slow(2), 0, 2)],
  ['rev', onsets(m('a b c').rev(), 0, 1)],
  ['polymeter %4', onsets(m('{a b c}%4'), 0, 2)],
  ['polymeter', onsets(m('{a b, c d e}'), 0, 1)],
  ['elongate @', onsets(m('a@3 b'), 0, 1)],
  ['replicate !', onsets(m('a!2 b'), 0, 1)],
  ['ply 2', onsets(m('a b').ply(2), 0, 1)],
  ['iter 4', onsets(m('a b c d').iter(4), 0, 4)],
  ['every 3 rev', onsets(m('a b').firstOf(3, rev), 0, 4)],
  ['random ?', onsets(m('x*8?'), 0, 4)],
  ['degradeBy 0.5', onsets(m('x*8').degradeBy(0.5), 0, 4)],
  ['choose |', onsets(m('[a|b|c]*4'), 0, 4)],
];
for (const [n, s] of cases) console.log(`${n}\t${s}`);
