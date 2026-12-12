// Recursive rectangle subdivision with a restrained palette (p5.js 2.x).
const SEED = window.CC_SEED ?? Number(new URLSearchParams(location.search).get('seed') ?? Math.floor(Math.random() * 1e6));
const PALETTE = ['#f2e8cf', '#f2e8cf', '#f2e8cf', '#bc4749', '#386641', '#1d3557', '#e9c46a'];

function split(x, y, w, h, depth) {
  const canSplit = depth < 3 || (depth < 7 && w * h > 2500 && random() < 0.9 - depth * 0.08);
  if (!canSplit) {
    fill(random(PALETTE)); stroke(20); strokeWeight(5);
    rect(x, y, w, h);
    if (random() < 0.12) { noStroke(); fill(20); circle(x + w / 2, y + h / 2, min(w, h) * 0.5); }
    return;
  }
  const t = random(0.3, 0.7);
  if (w > h * random(0.7, 1.3)) { split(x, y, w * t, h, depth + 1); split(x + w * t, y, w * (1 - t), h, depth + 1); }
  else { split(x, y, w, h * t, depth + 1); split(x, y + h * t, w, h * (1 - t), depth + 1); }
}

function setup() {
  createCanvas(800, 800);
  randomSeed(SEED);
  background(20);
  split(30, 30, width - 60, height - 60, 0);
  noLoop();
}
