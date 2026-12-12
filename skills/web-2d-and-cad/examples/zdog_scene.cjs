// Zdog pseudo-3D scene rendered headless: build the scene graph on a Zdog.Anchor (no Illustration,
// which wants a DOM element), then anchor.updateGraph() + anchor.renderGraphCanvas(ctx) with an
// @napi-rs/canvas 2D context. Draws a 5-frame turntable strip. Deterministic (no randomness).
// In a browser use new Zdog.Illustration({ element: '.zdog-canvas', dragRotate: true }) instead.
// Usage: node zdog_scene.cjs --out zdog.png
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const Zdog = req('zdog');
const { createCanvas } = req('@napi-rs/canvas');

const FW = 300, FH = 320, N = 5, TAU = Zdog.TAU;
const C = { ink: '#2b2d42', red: '#ef476f', gold: '#ffd166', teal: '#06d6a0', blue: '#118ab2', cream: '#fdf6e3' };

function scene() {
  const root = new Zdog.Anchor();
  const ground = new Zdog.Ellipse({ addTo: root, diameter: 200, quarters: 4, stroke: 6, color: '#d9d2c3',
    fill: true, rotate: { x: TAU / 4 }, translate: { y: 70 } });
  new Zdog.Box({ addTo: root, width: 60, height: 60, depth: 60, stroke: false, translate: { x: -50, y: 40 },
    color: C.red, leftFace: C.gold, rightFace: C.teal, topFace: C.cream, bottomFace: C.blue, rearFace: C.blue });
  new Zdog.Cylinder({ addTo: root, diameter: 50, length: 70, stroke: false, color: C.blue, backface: C.teal,
    rotate: { x: TAU / 4 }, translate: { x: 50, y: 35 } });
  new Zdog.Hemisphere({ addTo: root, diameter: 60, stroke: false, color: C.gold, backface: C.red,
    rotate: { x: -TAU / 4 }, translate: { x: 50, y: -2 } });
  new Zdog.Cone({ addTo: root, diameter: 44, length: 60, stroke: false, color: C.teal, backface: C.ink,
    rotate: { x: TAU / 4 }, translate: { z: 60, y: 70 } });
  const ring = new Zdog.Ellipse({ addTo: root, diameter: 150, stroke: 5, color: C.ink, translate: { y: -30 },
    rotate: { x: TAU / 4 } });
  for (let k = 0; k < 6; k++)
    new Zdog.Shape({ addTo: ring, stroke: 14, color: [C.red, C.gold, C.teal][k % 3],
      translate: { x: 75 * Math.cos((TAU * k) / 6), y: 75 * Math.sin((TAU * k) / 6) } });
  return { root, ground };
}

const canvas = createCanvas(FW * N, FH + 40);
const ctx = canvas.getContext('2d');
ctx.fillStyle = '#f6f3ec';
ctx.fillRect(0, 0, canvas.width, canvas.height);
const { root } = scene();
for (let f = 0; f < N; f++) {
  root.rotate.x = -0.35;                               // look slightly down
  root.rotate.y = (TAU * f) / N;
  root.updateGraph();
  ctx.save();
  ctx.translate(FW * f + FW / 2, FH / 2 + 10);          // Zdog draws around the origin
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  root.renderGraphCanvas(ctx);
  ctx.restore();
  ctx.fillStyle = C.ink; ctx.font = '18px sans-serif'; ctx.textAlign = 'center';
  ctx.fillText(`rotate.y = ${(360 * f / N).toFixed(0)}°`, FW * f + FW / 2, FH + 22);
}
let count = 0;
root.flatGraph.forEach(() => count++);
const outIdx = process.argv.indexOf('--out');
const out = outIdx > 0 ? process.argv[outIdx + 1] : 'zdog.png';
fs.writeFileSync(out, canvas.toBuffer('image/png'));
console.log(`zdog turntable: ${N} frames, ${count} items in the flattened graph -> ${out}`);
