// Gray-Scott reaction-diffusion on the GPU with two p5.Framebuffers (ping-pong) in p5.js 2.x WEBGL mode.
// The state (u, v) lives in FLOAT framebuffers: 8-bit ones round every step away (see scripts/check_webgl.py).
// Headless: node ../../scripts/render-webgl.mjs reaction-diffusion.js --out rd.png --seed 7
const SEED = window.CC_SEED ?? Number(new URLSearchParams(location.search).get('seed') ?? Math.floor(Math.random() * 1e6));
const SIM = 240;            // simulation cells per side
const STEPS = 2000;         // simulation steps per drawn frame (draw also runs once after setup)
let A, B, sim, show, pal;

const VERT = `precision highp float;
attribute vec3 aPosition; attribute vec2 aTexCoord;
uniform mat4 uProjectionMatrix; uniform mat4 uModelViewMatrix;
varying vec2 vUv;
void main() { vUv = aTexCoord; gl_Position = uProjectionMatrix * uModelViewMatrix * vec4(aPosition, 1.0); }`;

// one explicit Euler step, 5-point Laplacian, edges clamp (non-power-of-two textures cannot repeat in WebGL 1)
const STEP = `precision highp float;
uniform sampler2D uState; uniform vec2 uRes; uniform float uF; uniform float uK;
vec2 S(vec2 o) { return texture2D(uState, (gl_FragCoord.xy + o) / uRes).rg; }
void main() {
  vec2 c = S(vec2(0.0));
  vec2 lap = S(vec2(1.0, 0.0)) + S(vec2(-1.0, 0.0)) + S(vec2(0.0, 1.0)) + S(vec2(0.0, -1.0)) - 4.0 * c;
  float uvv = c.r * c.g * c.g;
  gl_FragColor = vec4(c.r + 0.2097 * lap.r - uvv + uF * (1.0 - c.r),
                      c.g + 0.105 * lap.g + uvv - (uF + uK) * c.g, 0.0, 1.0);
}`;

const SHOW = `precision highp float;
varying vec2 vUv; uniform sampler2D uState; uniform vec3 uA; uniform vec3 uB; uniform vec3 uC;
void main() {
  float v = clamp(texture2D(uState, vUv).g * 2.6, 0.0, 1.0);
  vec3 col = v < 0.5 ? mix(uA, uB, v * 2.0) : mix(uB, uC, v * 2.0 - 1.0);
  gl_FragColor = vec4(col, 1.0);
}`;

function setup() {
  createCanvas(720, 720, WEBGL);
  pixelDensity(1);
  randomSeed(SEED);
  const opts = { width: SIM, height: SIM, density: 1, format: FLOAT, textureFiltering: NEAREST, depth: false, antialias: false };
  A = createFramebuffer(opts);
  B = createFramebuffer(opts);
  sim = createShader(VERT, STEP);
  show = createShader(VERT, SHOW);
  // seed: u = 1 everywhere, a few seeded blobs of v (colour channels carry u in red and v in green)
  A.begin();
  background(255, 0, 0);
  noStroke();
  for (let i = 0; i < 14; i++) {
    fill(128, 128, 0);
    const r = random(4, 12);
    if (random() < 0.5) circle(random(-SIM / 2.6, SIM / 2.6), random(-SIM / 2.6, SIM / 2.6), r * 2);
    else rect(random(-SIM / 2.6, SIM / 2.6), random(-SIM / 2.6, SIM / 2.6), r * 1.6, r * 1.6);
  }
  A.end();
  colorMode(HSB, 1);
  const h = random();
  pal = [[0.03, 0.03, 0.05], hsbArr((h + 0.55) % 1, 0.7, 0.55), hsbArr(h, 0.35, 1.0)];
  colorMode(RGB, 255);
  // a few classic (F, k) pairs: spots, worms, mazes
  window.FK = random([[0.037, 0.06], [0.03, 0.062], [0.029, 0.057], [0.025, 0.06]]);
}

function hsbArr(h, s, b) { const c = color(h, s, b); return [red(c) / 255, green(c) / 255, blue(c) / 255]; }

function draw() {
  noStroke();
  for (let i = 0; i < STEPS; i++) {
    B.begin();
    shader(sim);
    sim.setUniform('uState', A);
    sim.setUniform('uRes', [SIM, SIM]);
    sim.setUniform('uF', window.FK[0]);
    sim.setUniform('uK', window.FK[1]);
    plane(SIM, SIM);
    B.end();
    [A, B] = [B, A];
  }
  background(0);
  shader(show);
  show.setUniform('uState', A);
  show.setUniform('uA', pal[0]);
  show.setUniform('uB', pal[1]);
  show.setUniform('uC', pal[2]);
  plane(width, height);
}
