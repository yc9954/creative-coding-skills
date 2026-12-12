// Flow-field particle trails (p5.js 2.x, global mode). Deterministic per seed.
// Headless: node ../scripts/render.mjs flow-field.js --out flow.png --seed 7
const SEED = window.CC_SEED ?? Number(new URLSearchParams(location.search).get('seed') ?? Math.floor(Math.random() * 1e6));
const PALETTE = ['#264653', '#2a9d8f', '#e9c46a', '#f4a261', '#e76f51'];

function setup() {
  createCanvas(900, 900);
  randomSeed(SEED); noiseSeed(SEED);
  background('#f4efe6');
  noFill();
  const scale = 0.0022, steps = 260, stepLen = 2;
  for (let i = 0; i < 1400; i++) {
    let x = random(-50, width + 50), y = random(-50, height + 50);
    const c = color(random(PALETTE)); c.setAlpha(110);
    stroke(c); strokeWeight(random(0.6, 2.2));
    beginShape();
    for (let s = 0; s < steps; s++) {
      vertex(x, y);
      // angle from noise, doubled range so curls form; slight drift by y for composition
      const a = noise(x * scale, y * scale) * TWO_PI * 2 + y * 0.0008;
      x += cos(a) * stepLen; y += sin(a) * stepLen;
      if (x < -60 || x > width + 60 || y < -60 || y > height + 60) break;
    }
    endShape();
  }
  noLoop();
}
