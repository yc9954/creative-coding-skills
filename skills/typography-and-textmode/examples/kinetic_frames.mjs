// Kinetic typography as frames: sample a word's outline into points (like textToPoints), then move
// every point with a travelling wave whose phase is frame/FRAMES·2π, so frame FRAMES == frame 0 and
// the loop is seamless. Writes each frame as SVG (frames/ next to --out) plus a contact sheet of 6.
// Encode frames to video with the export-and-delivery skill (ffmpeg).
// Usage: node kinetic_frames.mjs --out kinetic.svg [--frames 48]
import path from "node:path";
import { loadFont, layoutGlyphs, flatten, resample, svgDoc, outArg, report } from "../scripts/deps.mjs";

const FRAMES = Number(process.argv[process.argv.indexOf("--frames") + 1]) || 48;
const W = 1200, H = 420, SIZE = 300;
const font = loadFont("SpaceGrotesk[wght].ttf"); font.variation.set({ wght: 700 });
const gl = layoutGlyphs(font, "WAVE", 0, 0, SIZE);
const width = gl.at(-1).x + gl.at(-1).advance, ox = (W - width) / 2, oy = H / 2 + SIZE * 0.35;
const contours = layoutGlyphs(font, "WAVE", ox, oy, SIZE).flatMap(g => flatten(g.path.commands)).map(c => resample(c, 6));

function frame(f) {                                         // returns displaced contours for frame f
  const ph = (2 * Math.PI * f) / FRAMES;
  return contours.map(c => c.map(([x, y]) => {
    const u = (x - ox) / width;                             // 0..1 across the word
    const dy = 26 * Math.sin(2 * Math.PI * u * 1.5 - ph);   // travelling wave, 1.5 periods across
    const dx = 8 * Math.sin(2 * Math.PI * (y - oy) / 120 + ph);
    return [x + dx, y + dy];
  }));
}
const d = cs => cs.map(c => "M" + c.map(p => p[0].toFixed(2) + "," + p[1].toFixed(2)).join("L") + "Z").join("");

const out = outArg("kinetic_frames.svg"), dir = path.join(path.dirname(out), "seq", "kinetic");
for (let f = 0; f < FRAMES; f++)
  svgDoc(W, H, "#0e0e12").add(`<path d="${d(frame(f))}" fill="#f2f0e8" fill-rule="nonzero"/>`).save(path.join(dir, `frame_${String(f).padStart(4, "0")}.svg`));

// contact sheet: 6 frames evenly spread over the loop, stacked, with an outline "onion skin"
const sheet = svgDoc(W, (H * 3) / 2, "#0e0e12");
[0, 1, 2, 3, 4, 5].forEach(k => {
  const f = Math.round((k * FRAMES) / 6), col = k % 2, row = Math.floor(k / 2);
  sheet.add(`<g transform="translate(${col * W / 2},${row * H / 2}) scale(0.5)">`
    + `<path d="${d(frame((f + FRAMES - 2) % FRAMES))}" fill="none" stroke="#ff5d73" stroke-width="2" opacity="0.5"/>`
    + `<path d="${d(frame(f))}" fill="#f2f0e8"/>`
    + `<text x="40" y="${H - 40}" font-family="DejaVu Sans Mono, monospace" font-size="34" fill="#888">f${f}</text></g>`);
});
sheet.save(out);

const maxDiff = (a, b) => Math.max(...a.flatMap((c, i) => c.map((p, j) => Math.hypot(p[0] - b[i][j][0], p[1] - b[i][j][1]))));
const loopErr = maxDiff(frame(0), frame(FRAMES)), step = maxDiff(frame(0), frame(1)), half = maxDiff(frame(0), frame(FRAMES / 2));
report("kinetic_frames", { frames: FRAMES, contours: contours.length, points: contours.reduce((s, c) => s + c.length, 0),
  loop_error_px: +loopErr.toExponential(2), max_step_px: +step.toFixed(2), half_loop_px: +half.toFixed(1) },
  { seamless_loop: loopErr < 1e-9, smooth: step < 6, actually_moves: half > 20 });
