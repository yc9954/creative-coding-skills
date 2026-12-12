// motion.js - webcam motion for installations, no ML: frame differencing -> motion energy, centroid,
// bounding box; plus a One Euro filter for any jittery 2D signal (MediaPipe landmarks too).
// ES module, no dependencies. Tested in Node by test_motion_node.mjs on synthetic RGBA frames.
//
//   const md = new MotionDetector({ width: 160, height: 120, threshold: 30 });
//   ctx.drawImage(video, 0, 0, 160, 120);                 // analyse a SMALL copy of the frame
//   const m = md.update(ctx.getImageData(0, 0, 160, 120).data);
//   // m = { energy: 0..1 fraction of changed pixels, cx, cy (0..1, NaN if none), box: [x0,y0,x1,y1] | null }

export class MotionDetector {
  constructor({ width, height, threshold = 30, minPixels = 20 }) {
    Object.assign(this, { width, height, threshold, minPixels });
    this.prev = null; this.mask = new Uint8Array(width * height);
  }
  update(rgba) { // rgba: Uint8ClampedArray from getImageData (length w*h*4)
    const { width: w, height: h } = this; const n = w * h;
    const gray = new Float32Array(n);
    for (let i = 0, j = 0; i < n; i++, j += 4) gray[i] = 0.299 * rgba[j] + 0.587 * rgba[j + 1] + 0.114 * rgba[j + 2];
    if (!this.prev) { this.prev = gray; return { energy: 0, cx: NaN, cy: NaN, box: null }; }
    let count = 0; let sx = 0; let sy = 0; let x0 = w; let y0 = h; let x1 = -1; let y1 = -1;
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const i = y * w + x; const on = Math.abs(gray[i] - this.prev[i]) > this.threshold;
        this.mask[i] = on ? 255 : 0;
        if (on) { count++; sx += x; sy += y; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
      }
    }
    this.prev = gray;
    const ok = count >= this.minPixels;
    return { energy: count / n, cx: ok ? (sx / count + 0.5) / w : NaN, cy: ok ? (sy / count + 0.5) / h : NaN,
      box: ok ? [x0 / w, y0 / h, (x1 + 1) / w, (y1 + 1) / h] : null };
  }
}

/** Running-average background model (cheap alternative to MOG2): bg += alpha*(frame-bg). */
export class RunningBackground {
  constructor(n, alpha = 0.02) { this.bg = null; this.alpha = alpha; this.n = n; }
  update(gray) {
    if (!this.bg) this.bg = Float32Array.from(gray);
    const fg = new Uint8Array(this.n);
    for (let i = 0; i < this.n; i++) { fg[i] = Math.abs(gray[i] - this.bg[i]) > 30 ? 255 : 0; this.bg[i] += this.alpha * (gray[i] - this.bg[i]); }
    return fg;
  }
}

/** 1-euro filter (Casiez, Roussel, Vogel, CHI 2012). freq = samples/s. Tune: beta=0, lower mincutoff
 *  until jitter is gone at rest; then raise beta until fast moves stop lagging. */
export class OneEuro {
  constructor(freq, mincutoff = 1.0, beta = 0.05, dcutoff = 1.0) { Object.assign(this, { freq, mincutoff, beta, dcutoff }); this.x = null; this.dx = 0; }
  alpha(cutoff) { const tau = 1 / (2 * Math.PI * cutoff); return 1 / (1 + tau * this.freq); }
  filter(x) {
    if (this.x === null || Number.isNaN(this.x)) { this.x = x; this.dx = 0; return x; }
    const dx = (x - this.x) * this.freq;
    this.dx += this.alpha(this.dcutoff) * (dx - this.dx);
    this.x += this.alpha(this.mincutoff + this.beta * Math.abs(this.dx)) * (x - this.x);
    return this.x;
  }
}

/** Map a normalised camera point (0..1) to projector pixels with a 3x3 homography (row-major array of 9),
 *  e.g. the H_cam_to_proj printed by homography.py after scaling the camera coords to pixels. */
export function applyHomography(H, x, y) {
  const w = H[6] * x + H[7] * y + H[8];
  return [(H[0] * x + H[1] * y + H[2]) / w, (H[3] * x + H[4] * y + H[5]) / w];
}
