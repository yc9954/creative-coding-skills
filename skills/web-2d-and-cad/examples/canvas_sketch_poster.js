// A canvas-sketch sketch (A4 poster in cm, ridgeline "joy plot" from seeded noise).
// Browser / print workflow (untested here, no browser): npx canvas-sketch-cli canvas_sketch_poster.js --open
// then Cmd/Ctrl+S exports a PNG at pixelsPerInch. Headless: canvas_sketch_shim.cjs imports this
// file and calls sketch() / render() itself with an @napi-rs/canvas context, mimicking the unit scaling.
const settings = { dimensions: 'A4', units: 'cm', pixelsPerInch: 72, orientation: 'portrait' };

function mulberry32(a) {
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const sketch = () => {
  const rnd = mulberry32(1979);
  const knots = Array.from({ length: 64 }, () => Array.from({ length: 24 }, () => rnd()));   // value noise
  const noise = (row, u) => {
    const x = u * 23, i = Math.floor(x), f = x - i, s = f * f * (3 - 2 * f);
    return knots[row][i] * (1 - s) + knots[row][Math.min(i + 1, 23)] * s;
  };
  return ({ context: ctx, width, height }) => {       // width, height in cm
    ctx.fillStyle = '#0d0d0d';
    ctx.fillRect(0, 0, width, height);
    const margin = 3, rows = 48, top = 8, bottom = height - 4.5;
    const gap = (bottom - top) / rows;
    ctx.lineWidth = 0.04;
    ctx.lineJoin = 'round';
    for (let r = 0; r < rows; r++) {
      const y0 = top + r * gap;
      const pts = [];
      for (let k = 0; k <= 200; k++) {
        const u = k / 200, x = margin + u * (width - 2 * margin);
        const env = Math.exp(-((u - 0.5) ** 2) / 0.018);           // peaks only in the middle band
        pts.push([x, y0 - env * (noise(r, u) * 1.3 + noise((r + 7) % 64, u * 0.5) ** 3 * 2.6)]);
      }
      ctx.beginPath();                                            // fill below the ridge: hides rows behind
      pts.forEach(([x, y], k) => (k ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.lineTo(width - margin, y0 + gap * 4);
      ctx.lineTo(margin, y0 + gap * 4);
      ctx.fillStyle = '#0d0d0d';
      ctx.fill();
      ctx.beginPath();                                            // stroke the ridge only
      pts.forEach(([x, y], k) => (k ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.strokeStyle = '#f2efe6';
      ctx.stroke();
    }
    ctx.fillStyle = '#f2efe6';
    ctx.font = '0.7px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('48 ROWS OF SEEDED VALUE NOISE', width / 2, 3.2);
    ctx.font = '0.45px sans-serif';
    ctx.fillText('canvas-sketch  ·  A4  ·  units: cm', width / 2, height - 2.4);
  };
};

if (typeof window !== 'undefined') require('canvas-sketch')(sketch, settings);   // browser / CLI only
module.exports = { sketch, settings };
