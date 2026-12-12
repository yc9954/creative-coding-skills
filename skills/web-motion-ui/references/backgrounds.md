# Animated section backgrounds

## Host: one fullscreen triangle (OGL)
examples/react/shader-backdrop.tsx is the production pattern; lib/shader-wrap.js turns a ShaderToy-style
`mainImage(out vec4, in vec2)` into a WebGL1 shader with `iTime`, `iResolution`, `iMouse` (pixels, y up).
Checklist the component already follows:
- **DPR cap** (`Math.min(devicePixelRatio, 1.5)`): fill cost scales with pixel count; 2× DPR = 4× pixels.
- **Pause off-screen** with IntersectionObserver; stop the rAF loop instead of drawing nothing.
- **Reduced motion**: render one still at resize, no loop.
- **Cleanup**: cancel rAF, disconnect observers, `WEBGL_lose_context`, remove the canvas. Browsers cap
  live WebGL contexts (commonly 16); route changes that leak contexts eventually blank the oldest ones.
- **SSR**: render only the container on the server; create the canvas in `useEffect`.
- **Readability**: put text over a scrim (`linear-gradient(transparent, rgba(0,0,0,.6))`) and check
  contrast on the brightest frame; keep backgrounds low-contrast behind body copy.
- **Fallback**: give the container a CSS gradient background so it looks intentional if WebGL fails.

Raw WebGL, three.js (`ShaderMaterial` on a `PlaneGeometry(2,2)` with an orthographic camera) or
@react-three/fiber (`<mesh><planeGeometry args={[2,2]} /><shaderMaterial ... /></mesh>` inside
`<Canvas frameloop="demand">` and `useFrame` to bump `iTime`) host the same fragment code. The R3F
variant is reference-only here (not rendered by verify.sh).

## The shaders (examples/shaders/*.frag, all rendered by verify.sh)
Each block below is the core idea; the file has the full, commented shader.

**Aurora** — curtains with a sharp lower edge, fading upward; rays = 1D noise along x.
```glsl
float above = uv.y - (0.55 + 0.12 * sin(uv.x * (2.0 + fi) + iTime * 0.3 + fi * 1.7));
float band  = smoothstep(-0.03, 0.0, above) * exp(-max(above, 0.0) * (5.0 + 2.0 * fi));
float rays  = pow(noise(vec2(uv.x * 45.0 + fi * 10.0, iTime * 0.4)), 2.0) * 0.8 + 0.2;
col += tint * band * rays * 0.6;      // 3 layers, green -> violet
```
**Silk** — domain-warped sine height field, shaded with a normal from finite differences.
```glsl
float h(vec2 p, float t){ p += 0.4 * vec2(sin(p.y*1.7 + t), cos(p.x*1.3 - t));
  return sin(p.x*2.0 + sin(p.y*1.5 + t*0.7)*1.5)*0.5 + 0.5; }
vec3 n = normalize(vec3(h(p+vec2(e,0),t)-v, h(p+vec2(0,e),t)-v, e*3.0));
```
**Plasma** — sum of sines through a cosine palette `a + b·cos(2π(c·t + d))`.
```glsl
float v = sin(p.x+t) + sin(p.y*1.3-t) + sin((p.x+p.y)*0.7+t*1.3) + sin(length(p+vec2(sin(t),cos(t)))*1.5);
col = 0.5 + 0.5*cos(6.28318*(v*0.25 + 0.2 + vec3(0.0, 0.33, 0.67)));
```
**Dot grid** — one disc per cell, radius grows with a gaussian of the distance to `iMouse`.
```glsl
vec2 id = floor(fragCoord/cell), local = fract(fragCoord/cell) - 0.5;
float near = exp(-d*d / (2.0*140.0*140.0));
float dotMask = smoothstep(r, r - 0.04, length(local));
```
**Threads** — 24 thin sine lines, anti-aliased by distance in pixels (`smoothstep(1.8px, 0, |uv.y - y|)`).
**Lightning** — bolt x = fbm(y); glow `0.004 / max(d, 0.0015)`; new seed 4× per second (`floor(iTime*4.)`).
**Iridescence** — iterated sine warp of p, then palette of `length(q)` (thin-film look).
```glsl
for (int i = 1; i < 6; i++) { float fi = float(i);
  q += vec2(0.6/fi*sin(fi*q.y*3.0 + t + 0.3*fi), 0.6/fi*cos(fi*q.x*3.0 + t + 0.5*fi)); }
```
**Hyperspeed** — polar lanes; depth = log(radius); dashes move outward at per-lane speed.
```glsl
float lane = floor((atan(p.y,p.x)/6.28318 + 0.5) * 90.0);
float z = fract(log(r + 0.001)*1.5 - iTime*(0.6 + 1.4*hash(lane)) + hash(lane)*10.0);
```
**Grid distortion** — offset lookup coordinates away from the pointer (lens pinch), then draw grid lines
by distance to the nearest line in pixels: `g = abs(fract(p/40. - .5) - .5)*40.; line = smoothstep(1.5, 0., min(g.x,g.y))`.
For an image grid-distortion, use the same displacement on texture UVs (texture input not covered here).
**Particles** — one hashed particle per cell, 3 parallax layers, twinkle by hashed phase; no buffers needed.

### Shader rules that keep these portable
- GLSL ES 1.00 (WebGL1) works everywhere: constant loop bounds, `float()` casts, no `texture()` (use
  `texture2D`), declare `precision highp float;` (lib/shader-wrap.js does).
- Animate only through uniforms (`iTime`, `iMouse`); never `Date` inside shaders (there is none) and never
  per-frame program recompiles.
- Normalise by `iResolution.y` so circles stay round at any aspect.
- Keep per-pixel loops small (< 30 iterations) for phones; drop DPR before dropping quality.

## Canvas-2D and physics backgrounds
- **Letter glitch** (examples/vanilla/letter-glitch.js): monospace grid, a seeded 4 % of cells re-roll per
  tick, colors eased, radial vignette. Cheap at ≤ 2 000 cells; render at DPR 1.
- **Ballpit** (examples/vanilla/ballpit.js): matter-js circles in a walled box, fixed 1/60 s step, pointer
  pushes balls with `Body.applyForce`. The 3D glossy version is three.js `InstancedMesh` + a physics step;
  keep the same fixed-step loop.
- **Particles / constellations**: canvas points with seeded velocities; connect pairs closer than r with
  alpha = 1 − d/r. Use a uniform grid for neighbour search above ~300 points.
- **Waves / lines**: stacked polylines of `sin` + noise offsets; draw with one `beginPath` per line.

## Choosing
| Look | Cheapest good option |
|---|---|
| Soft gradient blobs | CSS: 2–3 blurred radial gradients with transform keyframes |
| Grain | `.m-noise` overlay (CSS + SVG turbulence) |
| Aurora / silk / plasma / iridescence | Fragment shader (this folder) |
| Interactive dots / grid | Fragment shader with `iMouse`, or canvas if you need hit-testing |
| Physics | matter-js 2D; three.js + physics engine only when 3D is the point |
