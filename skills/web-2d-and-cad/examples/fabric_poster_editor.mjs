// Fabric.js 7 run in Node (fabric/node = jsdom window + node-canvas). Written for this repo.
// A small "sticker poster" editor scene, then the things an editor relies on, each checked:
//   1. pixels: the centre of a rect is its fill; the background is the background colour
//   2. geometry: a 45-degree rect's bounding box is (w+h)/sqrt(2) wide (closed form)
//   3. interaction: mouse events on the interactive Canvas drag an object by exactly the pointer delta,
//      select it and fire object:modified; a drag on empty canvas moves nothing (control)
//   4. groups: scaling a group by 2 doubles the distance of a child from the group centre
//   5. save/load: toJSON -> loadFromJSON on a fresh canvas renders pixel-identical
//   6. SVG export: toSVG rasterized by cairosvg (scripts/svg2png.py) is close to Fabric's own render,
//      and a scene with one object moved is clearly farther (control)
//   7. filters: Grayscale on an image made from a coloured canvas gives r == g == b everywhere
// Usage: node fabric_poster_editor.mjs --out poster.png [--svg poster.svg]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(path.join(here, '../scripts/package.json'));
const fabric = await import(require.resolve('fabric/node'));

const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const out = arg('--out', 'fabric_poster_editor.png');
const svgOut = arg('--svg', null);

const W = 640, H = 480, BG = '#f6f3ec';
let failed = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) failed++; };

// Fabric 7: originX/originY default to 'center', so left/top below are object CENTRES.
function buildScene(canvas, { shiftSun = 0 } = {}) {
  const ink = '#2b2d42';
  canvas.backgroundColor = BG;
  const card = new fabric.Rect({ left: 190, top: 210, width: 220, height: 150, rx: 18, ry: 18, fill: '#ef476f', angle: -8 });
  const sun = new fabric.Circle({ left: 450 + shiftSun, top: 150, radius: 70, fill: '#ffd166', stroke: ink, strokeWidth: 6 });
  const pts = [];
  for (let i = 0; i < 10; i++) { const r = i % 2 ? 26 : 62, a = -Math.PI / 2 + i * Math.PI / 5; pts.push({ x: r * Math.cos(a), y: r * Math.sin(a) }); }
  const star = new fabric.Polygon(pts, { left: 470, top: 360, fill: '#06d6a0', stroke: ink, strokeWidth: 4, angle: 12 });
  const stripes = [];
  for (let i = 0; i < 5; i++) stripes.push(new fabric.Rect({ left: 0, top: i * 22, width: 160, height: 12, fill: i % 2 ? '#118ab2' : ink }));
  const badge = new fabric.Group(stripes, { left: 140, top: 400, angle: 4 });
  const line = new fabric.Line([40, 60, 330, 40], { stroke: ink, strokeWidth: 8, strokeLineCap: 'round' });
  canvas.add(card, sun, star, badge, line);
  return { card, sun, star, badge, line };
}

const pixel = (canvas, x, y) => Array.from(canvas.getContext().getImageData(x, y, 1, 1).data);
const rgbOf = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const same = (a, b, tol = 1) => a.every((v, i) => Math.abs(v - b[i]) <= tol);
const rgba = (canvas) => canvas.getContext().getImageData(0, 0, W, H).data;

// ---- 1. render + pixels -------------------------------------------------------------
const sc = new fabric.StaticCanvas(null, { width: W, height: H, enableRetinaScaling: false });
const obj = buildScene(sc); sc.renderAll();
check(same(pixel(sc, 190, 210).slice(0, 3), rgbOf('#ef476f')), `card centre pixel is its fill ${pixel(sc, 190, 210).slice(0, 3)}`);
check(same(pixel(sc, 5, 470).slice(0, 3), rgbOf(BG)), 'corner pixel is the background colour');

// ---- 2. bounding box of a rotated rect ---------------------------------------------
const probe = new fabric.Rect({ left: 0, top: 0, width: 120, height: 40, angle: 45, strokeWidth: 0 });
const bb = probe.getBoundingRect();
const want = (120 + 40) / Math.SQRT2;
check(Math.abs(bb.width - want) < 1e-9 && Math.abs(bb.height - want) < 1e-9, `45-degree 120x40 rect bbox ${bb.width.toFixed(6)} = (w+h)/sqrt2 ${want.toFixed(6)}`);

// ---- 3. interaction on the interactive Canvas ---------------------------------------
const ic = new fabric.Canvas(null, { width: W, height: H, enableRetinaScaling: false });
const io = buildScene(ic); ic.renderAll();
const el = ic.upperCanvasEl, doc = el.ownerDocument, win = doc.defaultView;
const mouse = (type, x, y, t) => t.dispatchEvent(new win.MouseEvent(type, { clientX: x, clientY: y, bubbles: true, button: 0, buttons: type === 'mouseup' ? 0 : 1 }));
const drag = (x0, y0, x1, y1) => { mouse('mousedown', x0, y0, el); for (let k = 1; k <= 4; k++) mouse('mousemove', x0 + (x1 - x0) * k / 4, y0 + (y1 - y0) * k / 4, doc); mouse('mouseup', x1, y1, doc); };
let modified = [];
ic.on('object:modified', (e) => modified.push(e.target));
const s0 = io.sun.getCenterPoint();
drag(450, 150, 450 - 73, 150 + 41);
const s1 = io.sun.getCenterPoint();
check(s1.x - s0.x === -73 && s1.y - s0.y === 41 && modified.length === 1 && modified[0] === io.sun && ic.getActiveObject() === io.sun,
  `drag on the sun moved it by (${s1.x - s0.x}, ${s1.y - s0.y}) = pointer delta, selected it, one object:modified`);
const before = ic.getObjects().map((o) => [o.left, o.top]);
modified = [];
ic.discardActiveObject();
drag(600, 30, 620, 60); // empty corner: rubber-band selection, nothing should move
const after = ic.getObjects().map((o) => [o.left, o.top]);
check(JSON.stringify(before) === JSON.stringify(after) && modified.length === 0, 'control: drag on empty canvas moves nothing, no object:modified');

// ---- 4. group scaling ----------------------------------------------------------------
const g = obj.badge, child = g.getObjects()[0];
const dist = () => { const c = child.getCenterPoint(), gc = g.getCenterPoint(); return Math.hypot(c.x - gc.x, c.y - gc.y); };
const d1 = dist(); g.set({ scaleX: 2, scaleY: 2 }); g.setCoords(); const d2 = dist(); g.set({ scaleX: 1, scaleY: 1 }); g.setCoords();
check(Math.abs(d2 - 2 * d1) < 1e-9, `group scaled x2: child distance from group centre ${d1.toFixed(4)} -> ${d2.toFixed(4)}`);

// ---- 5. JSON round trip --------------------------------------------------------------
const json = JSON.stringify(sc.toJSON());
const sc2 = new fabric.StaticCanvas(null, { width: W, height: H, enableRetinaScaling: false });
await sc2.loadFromJSON(json); sc2.renderAll();
const a = rgba(sc), b = rgba(sc2);
let diff = 0; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) diff++;
check(diff === 0 && sc2.getObjects().length === 5, `toJSON (${json.length} chars) -> loadFromJSON: ${sc2.getObjects().length} objects, ${diff} differing bytes`);

// ---- 6. SVG export vs Fabric's render ------------------------------------------------
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'fabric-'));
const pngBuf = (canvas) => Buffer.from(canvas.toDataURL({ format: 'png' }).split(',')[1], 'base64');
fs.writeFileSync(out, pngBuf(sc));
const svg = sc.toSVG();
if (svgOut) fs.writeFileSync(svgOut, svg);
fs.writeFileSync(path.join(tmp, 'a.svg'), svg);
const moved = new fabric.StaticCanvas(null, { width: W, height: H, enableRetinaScaling: false });
buildScene(moved, { shiftSun: -60 }); moved.renderAll();
fs.writeFileSync(path.join(tmp, 'b.svg'), moved.toSVG());
const cmp = execFileSync('python3', ['-I', '-c', `
import sys, io, numpy as np, cairosvg
from PIL import Image
ref = np.asarray(Image.open(sys.argv[1]).convert('RGB'), dtype=float)
def r(p):
    png = cairosvg.svg2png(url=p, output_width=${W}, output_height=${H})
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    return np.asarray(bg.convert('RGB'), dtype=float)
for p in sys.argv[2:]:
    d = np.abs(r(p) - ref).max(axis=2)
    print(f"{d.mean():.3f} {(d > 48).mean() * 100:.3f}")
`, out, path.join(tmp, 'a.svg'), path.join(tmp, 'b.svg')]).toString().trim().split('\n').map((l) => l.split(' ').map(Number));
const [[meanA, farA], [meanB, farB]] = cmp;
check(meanA < 1.5 && farA < 1.0, `toSVG via cairosvg vs Fabric's own render: mean |diff| ${meanA}, ${farA}% of pixels off by >48`);
check(farB > 5 * Math.max(farA, 0.2), `control: SVG with the sun moved 60 px is farther (${farB}% of pixels off)`);

// ---- 7. Grayscale filter on an image built from a canvas -------------------------------
const src = fabric.util.createCanvasElement(); src.width = 64; src.height = 64;
const ctx = src.getContext('2d');
const grad = ctx.createLinearGradient(0, 0, 64, 0); grad.addColorStop(0, '#ef476f'); grad.addColorStop(1, '#118ab2');
ctx.fillStyle = grad; ctx.fillRect(0, 0, 64, 64);
const img = new fabric.FabricImage(src, { left: 32, top: 32 });
img.filters = [new fabric.filters.Grayscale()]; img.applyFilters();
const fd = img.getElement().getContext('2d').getImageData(0, 0, 64, 64).data;
let grey = true, colourIn = false;
for (let i = 0; i < fd.length; i += 4) if (fd[i] !== fd[i + 1] || fd[i + 1] !== fd[i + 2]) grey = false;
const sd = ctx.getImageData(0, 0, 64, 64).data;
for (let i = 0; i < sd.length; i += 4) if (sd[i] !== sd[i + 2]) colourIn = true;
check(grey && colourIn, `Grayscale filter (${fabric.getFilterBackend().constructor.name}): source is coloured, every output pixel has r == g == b`);

fs.rmSync(tmp, { recursive: true, force: true });
console.log(failed ? `fabric: ${failed} FAILED` : `fabric: all checks passed -> ${out}`);
process.exit(failed ? 1 : 0);
