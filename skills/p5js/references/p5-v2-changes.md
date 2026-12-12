# p5.js 1.x → 2.x changes an agent must get right

p5.js 2.x is the current major version (this repo pins 2.4.0). Most code you have seen online is 1.x.
Write 2.x code unless the user's project is pinned to 1.x. Source: processing/p5.js-compatibility README
and p5js.org "Teachers' Guide to p5.js v2" (see sources.md).

| Topic | 1.x | 2.x |
|---|---|---|
| Asset loading | `function preload(){ img = loadImage('a.jpg') }` | `async function setup(){ img = await loadImage('a.jpg') }` (preload removed) |
| Fonts | `loadFont` in preload | `font = await loadFont('x.otf')` |
| Sound | `loadSound` in preload | `sound = await loadSound('x.mp3')` (p5.sound 2.x add-on) |
| Cubic Bézier in shapes | `bezierVertex(c1x,c1y,c2x,c2y,x,y)` | `bezierOrder(3)` then one point per call: `bezierVertex(c1x,c1y); bezierVertex(c2x,c2y); bezierVertex(x,y);` |
| Quadratic | `quadraticVertex(cx,cy,x,y)` | `bezierOrder(2)` + single-point `bezierVertex` calls |
| Catmull-Rom | `curveVertex`, `curve()`, `curvePoint()`, `curveTangent()`, `curveTightness(t)` | `splineVertex`, `spline()`, `splinePoint()`, `splineTangent()`, `splineProperty('tightness', t)` |
| Geometry | `beginGeometry()/endGeometry()` | `buildGeometry(fn)` |
| `textToPoints` | `font.textToPoints(str, x, y, size, opts)` | `textSize(size); font.textToPoints(str, x, y, opts)` |
| Text width incl. spaces | `textWidth()` | `fontWidth()`; `textWidth()` is now a tight box |
| Mouse button | `mouseButton === LEFT` | `mouseButton.left` (object of booleans) |
| Arrow keys | `keyCode === UP_ARROW` | `keyIsDown(UP_ARROW)` (works in both) or `code === 'ArrowUp'` |
| Touch | `touchStarted()` etc. | pointer events; read the `touches` array |
| Empty vector | `createVector()` | `createVector(0, 0)` / `createVector(0, 0, 0)` |
| Dict & array helpers | `createStringDict`, `append`, `shorten`, `subset`, `arrayCopy`… | removed — use plain JS objects/arrays |
| `loadBytes` | `{ data: Uint8Array }` | `Uint8Array` directly |
| Shaders (WEBGL) | lighting could silently disable a fill shader | `shader(s)` always applies to fills; wrap in `push()/pop()` or `resetShader()`; also `strokeShader`, `imageShader` |

Compatibility add-ons (data, preload, shapes) restore 1.x behaviour; use them only to run old code.

## Patterns that did not change (safe in both)
`createCanvas`, `background`, `fill/stroke/noFill`, `beginShape/vertex/endShape(CLOSE)`, `noise`,
`noiseSeed`, `randomSeed`, `random`, `map`, `lerp`, `lerpColor`, `push/pop`, `translate/rotate/scale`,
`colorMode(HSB)`, `loadPixels/updatePixels` with `pixelDensity(1)`, `createGraphics`, `saveCanvas`,
`frameCount`, `noLoop/loop/redraw`, `blendMode`, `drawingContext` (raw Canvas2D, e.g. shadows, gradients).
