// Node test for motion.js on synthetic frames (no webcam): a 12x12 px square moves on a noisy background.
// Frame-difference centroid lies between the old and new square position (both edges change), so it is
// compared with the MIDPOINT of consecutive truth positions. Also checks OneEuro and applyHomography.
// Usage: node test_motion_node.mjs   (exit 1 on failure)
import { MotionDetector, OneEuro, applyHomography } from './motion.js';

const W = 160; const H = 120; const S = 12; let seed = 42;
const rand = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32); // deterministic LCG
const gauss = () => Math.sqrt(-2 * Math.log(rand() + 1e-12)) * Math.cos(2 * Math.PI * rand());
const bg = Float32Array.from({ length: W * H }, () => 90 + 40 * rand());

function frame(px, py) {
  const d = new Uint8ClampedArray(W * H * 4);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const inside = x >= px && x < px + S && y >= py && y < py + S;
      const v = (inside ? 230 : bg[y * W + x]) + 5 * gauss();
      const i = (y * W + x) * 4; d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255;
    }
  }
  return d;
}

const md = new MotionDetector({ width: W, height: H, threshold: 30 });
const pos = (t) => [Math.round(70 + 50 * Math.cos(t / 9)), Math.round(50 + 35 * Math.sin(t / 6))];
let errs = []; let quietEnergy = 0; let prev = pos(0);
md.update(frame(...prev));
quietEnergy = md.update(frame(...prev)).energy; // nothing moved: energy should be ~0
for (let t = 1; t < 120; t++) {
  const p = pos(t); const m = md.update(frame(...p));
  if (p[0] !== prev[0] || p[1] !== prev[1]) {
    const mx = ((prev[0] + p[0]) / 2 + S / 2) / W; const my = ((prev[1] + p[1]) / 2 + S / 2) / H;
    errs.push(Math.hypot((m.cx - mx) * W, (m.cy - my) * H));
  }
  prev = p;
}
errs = errs.filter((e) => !Number.isNaN(e));
const mean = errs.reduce((a, b) => a + b, 0) / errs.length; const max = Math.max(...errs);
console.log(`motion.js centroid vs midpoint truth: n=${errs.length} mean=${mean.toFixed(2)} px max=${max.toFixed(2)} px; static-scene energy=${quietEnergy.toFixed(4)}`);

// OneEuro: constant signal + noise -> output variance far below input variance
const f = new OneEuro(30, 0.5, 0.0); let vin = 0; let vout = 0;
for (let i = 0; i < 300; i++) { const n = 3 * gauss(); const y = f.filter(100 + n); if (i > 60) { vin += n * n; vout += (y - 100) ** 2; } }
const ratio = Math.sqrt(vout / vin);
console.log(`OneEuro(0.5 Hz) residual jitter ratio at rest: ${ratio.toFixed(3)}`);

// applyHomography: identity and a pure scale
const [hx, hy] = applyHomography([3, 0, 10, 0, 2, 5, 0, 0, 1], 4, 6);
const homOk = hx === 22 && hy === 17;
console.log(`applyHomography scale+offset: (${hx}, ${hy}) ${homOk ? 'OK' : 'WRONG'}`);

const ok = mean < 2.0 && max < 6 && quietEnergy < 0.001 && ratio < 0.4 && homOk;
console.log(ok ? 'PASS motion.js' : 'FAIL motion.js'); process.exit(ok ? 0 : 1);
