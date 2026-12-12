// Cross-check the browser corner-pin math (scripts/cornerpin.js) against pmlib.py's homography.
// Run: node examples/cornerpin_check.mjs  (prints JSON; verify.sh compares it with Python)
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { homography, applyH, cssMatrix3d } = require('../scripts/cornerpin.js');
const dst = [[230, 140], [1090, 95], [1180, 700], [140, 640]];
const H = homography([[0, 0], [800, 0], [800, 500], [0, 500]], dst);
const probe = [[400, 250], [123, 456], [799, 1]].map((p) => applyH(H, p));
console.log(JSON.stringify({ H, probe, css: cssMatrix3d(800, 500, dst) }));
