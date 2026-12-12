// Soft gradient blobs + film grain via pixels[] (p5.js 2.x). Shows loadPixels/updatePixels.
const SEED = window.CC_SEED ?? Number(new URLSearchParams(location.search).get('seed') ?? Math.floor(Math.random() * 1e6));

function setup() {
  createCanvas(700, 700);
  pixelDensity(1);                       // pixels[] length = width*height*4 only at density 1
  randomSeed(SEED); noiseSeed(SEED);
  background('#1b1b2f');
  noStroke();
  const cols = ['#e43f5a', '#f9a26c', '#5c7aea', '#ffe3a3'];
  for (let i = 0; i < 6; i++) {          // blurred blobs: many low-alpha circles
    const c = color(random(cols)), x = random(width), y = random(height), r = random(150, 330);
    for (let k = 30; k > 0; k--) { c.setAlpha(6); fill(c); circle(x, y, r * (k / 30) * 2); }
  }
  loadPixels();
  for (let i = 0; i < pixels.length; i += 4) {
    const g = (random() - 0.5) * 38;     // monochrome grain
    pixels[i] += g; pixels[i + 1] += g; pixels[i + 2] += g;
  }
  updatePixels();
  noLoop();
}
