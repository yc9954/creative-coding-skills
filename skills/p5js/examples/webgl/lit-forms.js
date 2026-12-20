// Lit 3D forms in p5.js 2.x WEBGL mode: seeded palette, three lights, Phong materials and a vertex hook
// written with baseMaterialShader().modify() that ripples the shapes over a 120-frame loop.
// Headless: node ../../scripts/render-webgl.mjs lit-forms.js --out lit-forms.png --seed 7   (WebGL 1 under xvfb)
const SEED = window.CC_SEED ?? Number(new URLSearchParams(location.search).get('seed') ?? Math.floor(Math.random() * 1e6));
const LOOP = 120;
let forms, ripple, pal;

function setup() {
  createCanvas(720, 720, WEBGL);
  randomSeed(SEED);
  colorMode(HSB, 360, 100, 100, 1);
  const h = random(360);
  pal = [color(h, 70, 95), color((h + 35) % 360, 55, 90), color((h + 180) % 360, 60, 80), color((h + 210) % 360, 25, 98)];
  forms = Array.from({ length: 26 }, () => ({
    kind: random(['sphere', 'torus', 'box', 'cone']),
    x: random(-260, 260), y: random(-260, 260), z: random(-220, 160),
    s: random(28, 70), rx: random(TWO_PI), ry: random(TWO_PI), spin: floor(random(1, 3)) * random([-1, 1]),
    c: random(pal), shine: random([8, 30, 90]),
  }));
  // p5.strands-style hook: displace vertices along the normal; uTime comes from frameCount so frames are reproducible
  ripple = baseMaterialShader().modify({
    uniforms: { 'float uTime': () => ((frameCount - 1) % LOOP) / LOOP },
    'Vertex getWorldInputs': `(Vertex inputs) {
      float w = sin(inputs.position.y * 0.035 + uTime * 6.2831853) * sin(inputs.position.x * 0.03);
      inputs.position += inputs.normal * 6.0 * w;
      return inputs;
    }`,
  });
}

function draw() {
  const t = ((frameCount - 1) % LOOP) / LOOP;
  background(230, 30, 7);
  rotateY(0.35 * sin(TWO_PI * t));
  rotateX(-0.25);
  ambientLight(230, 20, 22);
  directionalLight(40, 10, 100, -0.4, 0.6, -1);
  pointLight(hue(pal[2]), 50, 90, 300 * cos(TWO_PI * t), -200, 300 * sin(TWO_PI * t) + 200);
  noStroke();
  shader(ripple);
  for (const f of forms) {
    push();
    translate(f.x, f.y, f.z);
    rotateX(f.rx + f.spin * TWO_PI * t);
    rotateY(f.ry);
    fill(f.c);
    specularMaterial(0, 0, 100);
    shininess(f.shine);
    if (f.kind === 'sphere') sphere(f.s * 0.6, 32, 24);
    else if (f.kind === 'torus') torus(f.s * 0.6, f.s * 0.2, 48, 16);
    else if (f.kind === 'box') box(f.s);
    else cone(f.s * 0.5, f.s, 32, 4);
    pop();
  }
}
