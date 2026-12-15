// Tiny software rasterizer + PNG writer (no dependencies, node >= 18).
// Used by the LiveCodeLab-style and Shelly-style examples so they render headlessly.
import { deflateSync } from 'node:zlib';
import { writeFileSync } from 'node:fs';

const CRC = new Uint32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
function crc32(buf) { let c = 0xffffffff; for (const b of buf) c = CRC[(c ^ b) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
function chunk(type, data) {
  const out = Buffer.alloc(12 + data.length);
  out.writeUInt32BE(data.length, 0); out.write(type, 4, 'ascii'); data.copy(out, 8);
  out.writeUInt32BE(crc32(out.subarray(4, 8 + data.length)), 8 + data.length);
  return out;
}

export class Image {
  constructor(w, h, bg = [0, 0, 0]) {
    this.w = w; this.h = h; this.px = new Float32Array(w * h * 3); this.z = new Float32Array(w * h).fill(Infinity);
    this.clear(bg);
  }
  clear(rgb) { for (let i = 0; i < this.w * this.h; i++) { this.px[i * 3] = rgb[0]; this.px[i * 3 + 1] = rgb[1]; this.px[i * 3 + 2] = rgb[2]; } this.z.fill(Infinity); }
  blend(x, y, rgb, a = 1) {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h || a <= 0) return;
    const i = (y * this.w + x) * 3;
    for (let c = 0; c < 3; c++) this.px[i + c] += (rgb[c] - this.px[i + c]) * Math.min(1, a);
  }
  // screen-space triangle with per-pixel depth test; p = [x, y, z] (smaller z is nearer)
  triangle(p0, p1, p2, rgb) {
    const minx = Math.max(0, Math.floor(Math.min(p0[0], p1[0], p2[0]))), maxx = Math.min(this.w - 1, Math.ceil(Math.max(p0[0], p1[0], p2[0])));
    const miny = Math.max(0, Math.floor(Math.min(p0[1], p1[1], p2[1]))), maxy = Math.min(this.h - 1, Math.ceil(Math.max(p0[1], p1[1], p2[1])));
    const area = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (p1[1] - p0[1]);
    if (Math.abs(area) < 1e-9) return 0;
    let n = 0;
    for (let y = miny; y <= maxy; y++) for (let x = minx; x <= maxx; x++) {
      const px = x + 0.5, py = y + 0.5;
      const w0 = ((p1[0] - px) * (p2[1] - py) - (p2[0] - px) * (p1[1] - py)) / area;
      const w1 = ((p2[0] - px) * (p0[1] - py) - (p0[0] - px) * (p2[1] - py)) / area;
      const w2 = 1 - w0 - w1;
      if (w0 < 0 || w1 < 0 || w2 < 0) continue;
      const z = w0 * p0[2] + w1 * p1[2] + w2 * p2[2], i = y * this.w + x;
      if (z >= this.z[i]) continue;
      this.z[i] = z; this.blend(x, y, rgb); n++;
    }
    return n;
  }
  // anti-aliased thick segment (distance to segment), no depth
  line(x0, y0, x1, y1, width, rgb) {
    const r = width / 2 + 1, dx = x1 - x0, dy = y1 - y0, L2 = dx * dx + dy * dy || 1e-9;
    for (let y = Math.floor(Math.min(y0, y1) - r); y <= Math.ceil(Math.max(y0, y1) + r); y++)
      for (let x = Math.floor(Math.min(x0, x1) - r); x <= Math.ceil(Math.max(x0, x1) + r); x++) {
        const t = Math.max(0, Math.min(1, ((x + 0.5 - x0) * dx + (y + 0.5 - y0) * dy) / L2));
        const d = Math.hypot(x + 0.5 - (x0 + t * dx), y + 0.5 - (y0 + t * dy));
        this.blend(x, y, rgb, width / 2 + 0.5 - d);
      }
  }
  // even-odd scanline fill of a closed polygon [[x, y], ...]
  polygon(pts, rgb) {
    if (pts.length < 3) return;
    const ys = pts.map(p => p[1]);
    for (let y = Math.max(0, Math.floor(Math.min(...ys))); y <= Math.min(this.h - 1, Math.ceil(Math.max(...ys))); y++) {
      const sy = y + 0.5, xs = [];
      for (let i = 0; i < pts.length; i++) {
        const [ax, ay] = pts[i], [bx, by] = pts[(i + 1) % pts.length];
        if ((ay <= sy) !== (by <= sy)) xs.push(ax + (sy - ay) / (by - ay) * (bx - ax));
      }
      xs.sort((a, b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2)
        for (let x = Math.ceil(xs[k] - 0.5); x <= Math.floor(xs[k + 1] - 0.5); x++) this.blend(x, y, rgb);
    }
  }
  stats() {
    let s = 0, s2 = 0; const n = this.px.length;
    for (const v of this.px) { s += v; s2 += v * v; }
    return { mean: s / n, std: Math.sqrt(Math.max(0, s2 / n - (s / n) ** 2)) };
  }
  at(x, y) { const i = (y * this.w + x) * 3; return [this.px[i], this.px[i + 1], this.px[i + 2]].map(Math.round); }
  png() {
    const raw = Buffer.alloc((this.w * 3 + 1) * this.h);
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w * 3; x++)
      raw[y * (this.w * 3 + 1) + 1 + x] = Math.max(0, Math.min(255, Math.round(this.px[y * this.w * 3 + x])));
    const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(this.w, 0); ihdr.writeUInt32BE(this.h, 4); ihdr[8] = 8; ihdr[9] = 2;
    return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
  }
  save(path) { writeFileSync(path, this.png()); }
  // paste another image at (ox, oy)
  paste(img, ox, oy) { for (let y = 0; y < img.h; y++) for (let x = 0; x < img.w; x++) this.blend(ox + x, oy + y, img.at(x, y)); }
}
