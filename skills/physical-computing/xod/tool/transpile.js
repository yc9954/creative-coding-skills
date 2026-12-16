// Transpile a XOD project the way `xodc transpile` does (xod-fs loadProject -> xod-arduino
// transformProject -> transpile, entry patch @/main), but print real errors: with xod-cli 0.35.3 on
// Node 22 `xodc transpile` exits with "The error has no formatter" and no detail.
// usage: node transpile.js <node_modules dir> <workspace> <project dir> <out.cpp>
const path = require('path');
const [nm, ws, proj, out] = process.argv.slice(2);
const r = m => require(path.join(nm, m));
const xf = r('xod-fs'), xa = r('xod-arduino'), ft = r('xod-func-tools'), R = r('ramda'), fs = require('fs');
(async () => {
  const project = await xf.loadProject([ws], proj);
  const t = xa.transformProject(project, '@/main', xa.LIVENESS.NONE, {});
  const code = ft.foldEither(e => { throw e; }, R.identity, R.map(xa.transpile, t));
  fs.writeFileSync(out, code);
  console.log('wrote', out, code.length);
})().catch(e => { console.error('ERR', e && (e.stack || JSON.stringify(e, null, 1).slice(0, 3000))); process.exit(1); });
