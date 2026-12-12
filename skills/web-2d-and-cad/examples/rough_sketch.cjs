// Rough.js hand-drawn skyline -> SVG, headless: rough.generator() needs no DOM; toPaths() turns each
// drawable into {d, stroke, fill} path records. Every shape gets an explicit seed, so output is
// byte-identical across runs (checked), and changing the seed changes the wobble (checked).
// Gotcha (roughjs 4.6.6 source): fillStyle 'dots' jitters with Math.random() even when seeded, so
// it is left out here; toPaths() prints full-precision floats, so coordinates are rounded to 0.01.
// Usage: node rough_sketch.cjs --out rough.svg
const path = require('node:path');
const fs = require('node:fs');
const req = require('node:module').createRequire(path.join(__dirname, '../scripts/package.json'));
const rough = req('roughjs');

const W = 1000, H = 560;

function mulberry32(a) {           // tiny seeded PRNG for the layout itself
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function sketch(seed) {
  const gen = rough.generator();
  const rnd = mulberry32(seed);
  const ink = '#26303b';
  const fills = ['#e76f51', '#f4a261', '#2a9d8f', '#e9c46a', '#8ab17d', '#577590'];
  const shapes = [];
  let s = seed * 1000;
  const o = (extra) => ({ seed: ++s, stroke: ink, strokeWidth: 1.6, roughness: 1.4, ...extra });
  shapes.push(gen.circle(800, 120, 110, o({ fill: '#f9c74f', fillStyle: 'zigzag', hachureGap: 7 })));
  let x = 40;
  while (x < W - 100) {
    const w = Math.min(60 + rnd() * 70, W - 40 - x), h = 120 + rnd() * 260;
    const fill = fills[Math.floor(rnd() * fills.length)];
    const style = ['hachure', 'cross-hatch', 'dashed', 'solid'][Math.floor(rnd() * 4)];
    shapes.push(gen.rectangle(x, H - 60 - h, w, h, o({ fill, fillStyle: style, hachureAngle: -41 + rnd() * 30, hachureGap: 6 })));
    for (let wy = H - 60 - h + 18; wy < H - 90; wy += 34)      // windows
      for (let wx = x + 10; wx < x + w - 22; wx += 24)
        if (rnd() < 0.55) shapes.push(gen.rectangle(wx, wy, 12, 16, o({ fill: '#fdf6e3', fillStyle: 'solid', roughness: 0.8, strokeWidth: 1 })));
    x += w + 8 + rnd() * 14;
  }
  shapes.push(gen.line(10, H - 60, W - 10, H - 60, o({ strokeWidth: 3 })));
  shapes.push(gen.curve([[20, H - 30], [250, H - 44], [520, H - 22], [760, H - 40], [980, H - 28]], o({ strokeWidth: 2 })));
  const paths = shapes.flatMap((d) => gen.toPaths(d));
  return { shapes, paths };
}

function toSVG({ paths }) {
  const r2 = (d) => d.replace(/-?\d+\.\d+/g, (m) => String(Math.round(+m * 100) / 100));
  const body = paths.map((p) => `<path d="${r2(p.d)}" stroke="${p.stroke}" stroke-width="${p.strokeWidth}" fill="${p.fill || 'none'}"/>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">` +
    `<rect width="${W}" height="${H}" fill="#f6f3ec"/>${body.join('')}</svg>`;
}

const a = sketch(7), b = sketch(7), c = sketch(8);
const svgA = toSVG(a);
const same = svgA === toSVG(b);
const differs = svgA !== toSVG(c);
const outIdx = process.argv.indexOf('--out');
const out = outIdx > 0 ? process.argv[outIdx + 1] : 'rough.svg';
fs.writeFileSync(out, svgA);
const filled = a.paths.filter((p) => p.fill && p.fill !== 'none').length;
console.log(`rough skyline: ${a.shapes.length} shapes -> ${a.paths.length} paths (${filled} with solid fill), ${svgA.length} bytes`);
console.log(`  same seed byte-identical: ${same}; other seed differs: ${differs}; wrote ${out}`);
process.exit(same && differs && a.paths.length >= a.shapes.length ? 0 : 1);
