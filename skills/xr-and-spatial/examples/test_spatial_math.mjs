// Node test of spatial_math.js. Usage: node test_spatial_math.mjs <out.json>
import { writeFileSync } from 'node:fs';
import { azimuthDeg, equalPowerGains, distanceGain } from './spatial_math.js';
let fails = 0;
const ok = (cond, msg) => { console.log(`  ${cond ? 'ok  ' : 'FAIL'} ${msg}`); if (!cond) fails++; };
const az = []; const gl = []; const gr = []; let worstPower = 0;
for (let a = -180; a <= 180; a += 1) {
  const { gL, gR } = equalPowerGains(a);
  az.push(a); gl.push(gL); gr.push(gR);
  worstPower = Math.max(worstPower, Math.abs(gL * gL + gR * gR - 1));
}
ok(worstPower < 1e-12, `equal-power: |gL^2+gR^2-1| max ${worstPower.toExponential(2)} over 361 azimuths`);
const c = equalPowerGains(0);
ok(Math.abs(c.gL - Math.SQRT1_2) < 1e-12 && Math.abs(c.gR - Math.SQRT1_2) < 1e-12, 'centre = -3 dB each side (0.7071)');
ok(Math.abs(equalPowerGains(30).gR - equalPowerGains(150).gR) < 1e-12, 'front/back fold: 30 deg == 150 deg');
const pos = { right: [1, 0, 0], left: [-1, 0, 0], ahead: [0, 0, -2], behind: [0, 0, 3], upRight: [1, 5, 0] };
const azs = Object.fromEntries(Object.entries(pos).map(([k, p]) => [k, azimuthDeg(p)]));
ok(Math.abs(azs.right - 90) < 1e-9 && Math.abs(azs.left + 90) < 1e-9, `azimuth right/left = ${azs.right}/${azs.left}`);
ok(Math.abs(azs.ahead) < 1e-9 && Math.abs(Math.abs(azs.behind) - 180) < 1e-9, `azimuth ahead/behind = ${azs.ahead}/${azs.behind}`);
ok(Math.abs(azs.upRight - 90) < 1e-9, 'elevation ignored: (1,5,0) -> 90');
const inv = [0.5, 1, 2, 4, 8].map((d) => distanceGain('inverse', d));
ok(inv[0] === 1 && inv[1] === 1 && Math.abs(inv[2] - 0.5) < 1e-12 && Math.abs(inv[4] - 0.125) < 1e-12, `inverse: ${inv.join(', ')}`);
ok(Math.abs(distanceGain('linear', 10000, { rolloffFactor: 1 })) < 1e-12, 'linear reaches 0 at maxDistance (rolloff 1)');
ok(Math.abs(distanceGain('exponential', 4, { rolloffFactor: 2 }) - 1 / 16) < 1e-12, 'exponential: (4/1)^-2 = 1/16');
writeFileSync(process.argv[2], JSON.stringify({ az, gl, gr, worstPower,
  inverse: Array.from({ length: 50 }, (_, i) => distanceGain('inverse', 1 + i * 0.4)),
  linear: Array.from({ length: 50 }, (_, i) => distanceGain('linear', 1 + i * 0.4, { maxDistance: 20 })),
  exponential: Array.from({ length: 50 }, (_, i) => distanceGain('exponential', 1 + i * 0.4, { rolloffFactor: 0.5 })) }));
process.exit(fails ? 1 : 0);
