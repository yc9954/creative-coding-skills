// p5.js 2.x global-mode starter. Works in the browser (templates/index.html) and headless
// (node ../scripts/render.mjs sketch.js --out out.png --seed 1).
// Seed priority: headless renderer (window.CC_SEED) > ?seed= in URL > random.
const SEED = window.CC_SEED ?? Number(new URLSearchParams(location.search).get('seed') ?? Math.floor(Math.random() * 1e6));

const P = {               // every tunable lives here, so variations are one edit away
  size: 800,
  count: 300,
  palette: ['#0b132b', '#1c2541', '#3a506b', '#5bc0be', '#f4f1de'],
};

async function setup() {  // async: assets load with `await loadImage(...)` / `await loadFont(...)` (no preload() in 2.x)
  createCanvas(P.size, P.size);
  randomSeed(SEED); noiseSeed(SEED);
  background(P.palette[0]);
  noStroke();
  for (let i = 0; i < P.count; i++) {
    fill(random(P.palette.slice(1)));
    const r = pow(random(), 3) * 120 + 4;
    circle(random(width), random(height), r);
  }
  noLoop();               // remove for animation; then write draw() using frameCount
}
