// Two.js headless: Two.Utils.polyfill() patches an @napi-rs/canvas Canvas so Two's canvas renderer
// can draw into it; two.update() renders one frame. Scene: a spiral of rotated, scaled polygons
// (Two.Group transforms) - deterministic, 1 frame. In the browser use type: Two.Types.svg and
// two.appendTo(el); two.bind('update', fn).play() for animation.
// Usage: node two_scene.cjs --out two.png
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const Two = req('two.js');
const { Canvas, Image } = req('@napi-rs/canvas');

const W = 900, H = 600;
const canvas = new Canvas(W, H);
Two.Utils.polyfill(canvas, Image);
const two = new Two({ width: W, height: H, domElement: canvas, type: Two.Types.canvas });

const bg = two.makeRectangle(W / 2, H / 2, W, H);
bg.fill = '#14213d'; bg.noStroke();
const pal = ['#fca311', '#e5e5e5', '#ef476f', '#06d6a0', '#118ab2'];

// a dashed orbit path through the three centres
const curve = two.makeCurve(60, 520, 180, 300, 450, 290, 720, 300, 860, 80, true);
curve.closed = false; curve.noFill(); curve.stroke = '#e5e5e5'; curve.linewidth = 3; curve.dashes = [10, 8];
curve.opacity = 0.6;
function spiral(cx, cy, sides, n, colorShift) {
  const g = two.makeGroup();
  g.translation.set(cx, cy);
  for (let k = n; k >= 1; k--) {
    const p = two.makePolygon(0, 0, 6 * k, sides);
    p.rotation = k * 0.11;
    p.fill = pal[(k + colorShift) % pal.length];
    p.opacity = 0.9;
    p.stroke = '#14213d';
    p.linewidth = 2;
    g.add(p);
  }
  return g;
}
const groups = [spiral(180, 300, 3, 22, 0), spiral(450, 290, 4, 20, 2), spiral(720, 300, 6, 18, 4)];
groups[1].scale = 0.9;
const label = two.makeText('Two.js on @napi-rs/canvas', W / 2, H - 30, { size: 22, fill: '#e5e5e5', family: 'sans-serif' });

two.update();
const shapes = groups.reduce((s, g) => s + g.children.length, 0);
const outIdx = process.argv.indexOf('--out');
const out = outIdx > 0 ? process.argv[outIdx + 1] : 'two.png';
fs.writeFileSync(out, canvas.toBuffer('image/png'));
console.log(`two.js: ${groups.length} groups, ${shapes} polygons, text "${label.value}" -> ${out}`);
