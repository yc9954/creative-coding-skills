// "Unknown Pleasures"-style noise ridgelines with occlusion (p5.js 2.x).
// Each row is filled with the background so nearer rows hide farther ones.
const SEED = window.CC_SEED ?? Number(new URLSearchParams(location.search).get('seed') ?? Math.floor(Math.random() * 1e6));

function setup() {
  createCanvas(800, 1000);
  randomSeed(SEED); noiseSeed(SEED);
  background(12);
  const rows = 60, top = 170, bottom = height - 120, left = 120, right = width - 120;
  for (let r = 0; r < rows; r++) {
    const y0 = map(r, 0, rows - 1, top, bottom);
    fill(12); stroke(235); strokeWeight(1.4);
    beginShape();
    vertex(left, y0);
    for (let x = left; x <= right; x += 4) {
      const d = abs(x - width / 2) / ((right - left) / 2);          // 0 at centre, 1 at edges
      const envelope = pow(max(0, 1 - d), 2.2);                      // peaks only in the middle
      const n = noise(x * 0.018, r * 0.35);
      vertex(x, y0 - envelope * pow(n, 2.5) * 140 - random(0.6));
    }
    vertex(right, y0);
    endShape(CLOSE);
  }
  noLoop();
}
