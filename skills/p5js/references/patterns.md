# p5.js craft patterns

## Determinism & variations
- Seed everything: `randomSeed(SEED); noiseSeed(SEED);` before any `random()`/`noise()` call.
- `Math.random()` is NOT seeded by p5 — never use it inside a sketch.
- Animate from `frameCount`, not `millis()`, so frame N is the same image on every machine and in headless capture.
- Seamless loop: `t = ((frameCount-1) % LOOP) / LOOP`, then only use `sin/cos(TWO_PI * k * t)` with integer `k`,
  or sample noise on a circle: `noise(cx + R*cos(TWO_PI*t), cy + R*sin(TWO_PI*t))`.

## Layers & offscreen buffers
```js
let trails;                                   // persistent layer for accumulation
function setup(){ createCanvas(800,800); trails = createGraphics(width, height); }
function draw(){
  trails.noStroke(); trails.fill(0, 12); trails.rect(0, 0, width, height); // fade = motion trail
  trails.fill(255); trails.circle(mouseX, mouseY, 20);
  image(trails, 0, 0);
}
```

## Canvas2D power-ups via drawingContext
```js
drawingContext.shadowBlur = 30; drawingContext.shadowColor = 'rgba(255,200,120,0.8)';  // glow
const g = drawingContext.createLinearGradient(0, 0, 0, height);                           // gradient fill
g.addColorStop(0, '#0f2027'); g.addColorStop(1, '#2c5364'); drawingContext.fillStyle = g; rect(0, 0, width, height);
drawingContext.setLineDash([6, 4]);                                                       // dashed strokes
```

## Pixels
`pixelDensity(1)` first if you index `pixels[]` by `4*(x + y*width)`. Otherwise the array is `(w*d)*(h*d)*4`.

## Performance
- Thousands of shapes per frame: batch into one `beginShape(POINTS)` / `beginShape(LINES)`; avoid per-shape `fill()` changes.
- Heavy static art: draw once in `setup()` + `noLoop()`.
- Per-pixel effects at 60 fps: move to a shader (`createFilterShader`, WEBGL) — see the glsl-shaders skill.
- `createGraphics` per frame leaks memory; create once.

## Composition heuristics (what makes it look designed)
- 3–5 colour palette with one accent; dark or paper-tone background, not pure #000/#fff.
- Margins (8–12% of the short side) and an intentional focal area (density, scale or contrast gradient).
- Vary stroke weight and alpha; many low-alpha marks read richer than few opaque ones.
- Add texture last (grain, paper noise) at low amplitude.
- Render at the final output size (or 2×) — never upscale a small canvas for print.

## Instance mode (multiple sketches per page, bundlers, React)
```js
new p5((p) => {
  p.setup = () => { p.createCanvas(400, 400); };
  p.draw = () => { p.background(220); p.circle(p.mouseX, p.mouseY, 40); };
}, document.getElementById('holder'));
```
The headless renderer in scripts/ supports GLOBAL mode only.
