// PlayCanvas engine (v2, MIT) rendered headlessly in Node through WebGPU (Dawn on llvmpipe).
// A 12x12 grid of box columns whose heights follow a travelling sine wave, lit StandardMaterial
// with a hue ramp, one directional light, and one unlit emissive red marker floating above the grid.
// The app is an AppBase with only the render/camera/light component systems (no input, no asset
// loaders), stepped by hand: setTime(t) moves the columns, then app.update(0) + app.render().
//
// Checks (exit 1 on failure, exit 4 = SKIPPED when no WebGPU adapter exists):
//   1. the device really is WebGPU, and the top-left corner pixel equals the camera clear colour
//   2. the marker shows up red at the pixel camera.worldToScreen() gives for its world position
//   3. negative control: marker.enabled = false -> that pixel is no longer red
//   4. the same time rendered twice gives identical bytes; t=0 vs t=1 differ on > 5% of pixels
//   5. coverage: columns cover a sane share of the frame (not empty, not all one colour)
// Usage: node playcanvas-wave-columns.mjs [--out-dir dir] [--size 720x450]
// In a browser you would write `const app = new pc.Application(canvas); app.start();` and let the
// engine's own requestAnimationFrame loop drive update/render; that path is not run here.
import { ensureEnv, writePNG, opt } from '../../scripts/webgpu-node.mjs';
import { createPlayCanvasApp } from '../../scripts/playcanvas-node.mjs';
ensureEnv();

const outDir = opt('out-dir', '.');
const [W, H] = opt('size', '720x450').split('x').map(Number);
const CLEAR = [0.06, 0.07, 0.09];
const ctx = await createPlayCanvasApp({ width: W, height: H, clear: CLEAR });
if (!ctx) { console.log('SKIPPED playcanvas (no WebGPU adapter)'); process.exit(4); }
const { pc, app, device } = ctx;
console.log('adapter', ctx.label, '| playcanvas', pc.version, '| deviceType', device.deviceType);

let fail = 0;
const check = (ok, msg) => { console.log(`${ok ? 'OK  ' : 'FAIL'} ${msg}`); if (!ok) fail = 1; };

// ---- scene
app.scene.ambientLight = new pc.Color(0.18, 0.18, 0.22);
const camera = new pc.Entity('camera');
camera.addComponent('camera', { clearColor: new pc.Color(...CLEAR), fov: 40, farClip: 100 });
camera.setPosition(0, 9, 14);
camera.lookAt(0, 0, 0);
app.root.addChild(camera);

const light = new pc.Entity('sun');
light.addComponent('light', { type: 'directional', color: new pc.Color(1, 0.96, 0.9), intensity: 1.2 });
light.setEulerAngles(50, 30, 0);
app.root.addChild(light);

const N = 12, GAP = 0.8;
const columns = [];
const hsv = (h) => { // h in [0,1) -> rgb, s = 0.6, v = 0.95
  const f = (n) => { const k = (n + h * 6) % 6; return 0.95 - 0.95 * 0.6 * Math.max(0, Math.min(k, 4 - k, 1)); };
  return [f(5), f(3), f(1)];
};
for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
  const m = new pc.StandardMaterial();
  m.diffuse = new pc.Color(...hsv((i + j) / (2 * N) * 0.7 + 0.5));
  m.gloss = 0.4;
  m.update();
  const e = new pc.Entity(`col-${i}-${j}`);
  e.addComponent('render', { type: 'box', material: m });
  const x = (i - (N - 1) / 2) * GAP, z = (j - (N - 1) / 2) * GAP;
  e.setPosition(x, 0, z);
  app.root.addChild(e);
  columns.push({ e, x, z });
}
const heightAt = (x, z, t) => 0.3 + 1.2 * (0.5 + 0.5 * Math.sin(Math.hypot(x, z) * 1.3 - t * 2.4));
function setTime(t) {
  for (const c of columns) {
    const h = heightAt(c.x, c.z, t);
    c.e.setLocalScale(GAP * 0.82, h, GAP * 0.82);
    c.e.setLocalPosition(c.x, h / 2, c.z);
  }
}

// unlit marker: emissive red, no lighting, so its pixel is predictable
const red = new pc.StandardMaterial();
red.useLighting = false; red.diffuse = new pc.Color(0, 0, 0); red.emissive = new pc.Color(1, 0, 0);
red.update();
const marker = new pc.Entity('marker');
marker.addComponent('render', { type: 'sphere', material: red });
marker.setLocalScale(0.7, 0.7, 0.7);
const MARKER_POS = new pc.Vec3(1.6, 3.6, 2.0);
marker.setPosition(MARKER_POS);
app.root.addChild(marker);

async function renderAt(t) { setTime(t); ctx.frame(0); return new Uint8Array(await ctx.read()); }
const px = (img, x, y) => [...img.subarray((y * W + x) * 4, (y * W + x) * 4 + 4)];
const near = (a, b, tol = 3) => a.every((v, i) => Math.abs(v - b[i]) <= tol);
const clear8 = [...CLEAR.map((c) => Math.round(c * 255)), 255];

// ---- checks
const img0 = await renderAt(0);
check(device.isWebGPU === true, `PlayCanvas device is WebGPU (deviceType ${device.deviceType})`);
check(near(px(img0, 2, 2), clear8), `corner = clear colour ${clear8} (got ${px(img0, 2, 2)})`);

const sp = camera.camera.worldToScreen(MARKER_POS, new pc.Vec3());
const mx = Math.round(sp.x), my = Math.round(sp.y);
const mp = px(img0, mx, my);
const isRed = (p) => p[0] > 200 && p[1] < 60 && p[2] < 60;
check(mx > 0 && mx < W && my > 0 && my < H && isRed(mp), `marker red at worldToScreen (${mx},${my}): ${mp}`);

marker.enabled = false;
const imgNo = await renderAt(0);
check(!isRed(px(imgNo, mx, my)), `negative control: marker disabled -> (${mx},${my}) not red (${px(imgNo, mx, my)})`);
marker.enabled = true;

const img0b = await renderAt(0);
check(Buffer.compare(Buffer.from(img0), Buffer.from(img0b)) === 0, 'same time twice -> identical bytes');
const img1 = await renderAt(1);
let diff = 0, cover = 0;
for (let k = 0; k < W * H; k++) {
  const o = k * 4;
  if (Math.abs(img0[o] - img1[o]) + Math.abs(img0[o + 1] - img1[o + 1]) + Math.abs(img0[o + 2] - img1[o + 2]) > 6) diff++;
  if (!near(px(img1, k % W, (k / W) | 0), clear8, 2)) cover++;
}
check(diff / (W * H) > 0.05, `t=0 vs t=1 differ on ${(100 * diff / (W * H)).toFixed(1)}% of pixels (> 5%)`);
check(cover / (W * H) > 0.15 && cover / (W * H) < 0.9, `non-background coverage ${(100 * cover / (W * H)).toFixed(1)}% (15..90%)`);

writePNG(`${outDir}/playcanvas-wave-columns.png`, W, H, img1);
console.log('wrote', `${outDir}/playcanvas-wave-columns.png`);
app.destroy?.();
process.exit(fail);
