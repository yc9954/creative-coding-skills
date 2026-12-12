// Seamless looping animation driven by frameCount (p5.js 2.x). LOOP frames = one perfect loop.
// Frames: node ../scripts/render.mjs orbit-loop.js --frames 120 --out frames/f_%04d.png
const SEED = window.CC_SEED ?? Number(new URLSearchParams(location.search).get('seed') ?? Math.floor(Math.random() * 1e6));
const LOOP = 120;
let petals;

function setup() {
  createCanvas(720, 720);
  randomSeed(SEED);
  colorMode(HSB, 360, 100, 100, 1);
  const baseHue = random(360);
  petals = Array.from({ length: 14 }, (_, i) => ({
    r: 60 + i * 20, n: floor(random(3, 9)), phase: random(TWO_PI),
    hue: (baseHue + i * 9) % 360, w: random(1, 3),
  }));
}

function draw() {
  const t = ((frameCount - 1) % LOOP) / LOOP;                // 0..1, wraps exactly
  background(230, 30, 8);
  translate(width / 2, height / 2);
  noFill();
  for (const p of petals) {
    stroke(p.hue, 70, 95, 0.85); strokeWeight(p.w);
    beginShape();
    for (let a = 0; a <= TWO_PI + 0.001; a += TWO_PI / 360) {
      // integer multiples of TWO_PI*t keep the loop seamless
      const rr = p.r + 18 * sin(p.n * a + p.phase + TWO_PI * t * (p.n % 3 + 1));
      vertex(rr * cos(a), rr * sin(a));
    }
    endShape();
  }
}
