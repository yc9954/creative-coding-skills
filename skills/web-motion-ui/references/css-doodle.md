# css-doodle

`<css-doodle>` (Yuan Chuan, MIT, version 0.74.0 used here) is a web component that applies one block of
CSS to every cell of a grid, with functions evaluated per cell. Use it for pattern backgrounds,
section dividers, icons, posters and quick generative studies that should stay HTML/CSS.

## Load
```html
<script src="https://cdn.jsdelivr.net/npm/css-doodle@0.74.0/css-doodle.min.js"></script>
```
or `npm install css-doodle` and `import 'css-doodle'` once (registers the element).
Before the script runs the element shows its code as text, so reserve the space:
`css-doodle:not(:defined) { display:block; width:360px; height:360px; visibility:hidden }`.

## Element attributes and JS
| | |
|---|---|
| `seed="..."` | same seed, same picks (checked: the generator output is identical for equal seeds) |
| `grid="8"` | grid size as an attribute instead of `@grid` |
| `use="var(--rules)"` | load rules from a CSS custom property |
| `click:update` | click redraws with new picks |
| `el.update(code?)` | re-render, optionally with new code |
| `el.export()` | save the doodle as SVG or PNG (browser only, untested here) |

## In the code
- `@grid: 8 / 360px / #1d1f2b;` columns(x rows) / size / background. `@size`, `@place` for cells.
- Selectors (checked with the generator; cell ids are `c-<col>-<row>`):
  `@nth(3n)` by index, `@even` / `@odd` checkerboard, `@at(2, 3)` column 2 row 3, `@row(1)` / `@col(...)`,
  `@random(.2)` by probability, `@match(@x > 2)` by expression; `:doodle` the element, `:container` the grid.
- Index values: `@i @x @y` (from 1) and `@I @X @Y` (totals); `@t` time in ms.
- Random and picks: `@p(a, b, c)` random pick, `@P` never repeats the last pick, `@pn` in order,
  `@pd` shuffled each round, `@lp` last pick, `@r(min, max)` / `@ri` random number / integer.
- Math and repeats: `@calc(@i * 10)` (e.g. `rotate(@calc(@i * 10)deg)` gave 10deg, 20deg, ...),
  `@m(n, value)` repeats a value with `@n` inside, `@hex`, `@var(...)` passes `var()` through.
- Drawing: `@shape: hexagon` (presets in 0.74: square, pentagon, circle, hexagon, octagon, triangle,
  fish, drop, vase, windmill, heart) or shape commands; `background: @svg(...)`, `@doodle(...)` nested
  doodle, `@pattern(...)` (compiled to a shader), `@paint`, `@scene` (GPU 3D).

## @svg syntax (also `svg()` in Node)
Tags are selectors, attributes are properties, children nest:
```css
svg {
  viewBox: -60 -60 120 120;
  path*12 {                                   /* repeat; @n = 1..12, @N = 12 */
    d: M 0 0 C 14 -26 40 -16 48 0 C 40 16 14 26 0 0 Z;
    fill: hsl(@calc(180 + @n * 12) 65% 62%);
    transform: rotate(@calc(@n * 30));
  }
  g*12x12 { transform: translate(@calc(@nx * 10 - 5) @calc(@ny * 10 - 5)); rect { ... } }  /* 2D repeat */
}
```
`cx, cy: 50;` sets both; `text { content: hi; }`; `fill: defs linearGradient { ... }` makes a def
with an automatic id.

## Node / build time
```js
import { svg, image, prerender } from 'css-doodle/generator';   // ESM only
svg(code, { seed: 7 })          // -> plain SVG string; rasterize with @resvg/resvg-js or inline it
await image(code, { seed })     // -> { svg, needs, warnings }; the CSS lives in a <foreignObject>,
                                //    so only browsers paint it (resvg/Pillow do not)
await prerender(code, { seed }) // -> { html }: declarative shadow DOM that paints before the script
```
`needs` lists what only the runtime can draw (shader, mouse, size, clock, ...).
CLI for video/image export: `@css-doodle/cli` (`cssd render code.css`), not tried here.

## Recipes (examples/vanilla/css-doodle)
| Look | Code idea |
|---|---|
| leaves / petals | `border-radius: @pn(100% 0, 0 100%, 50%)` + palette `@p` + random scale/rotate |
| Truchet arcs | two quarter-ring `radial-gradient`s at opposite corners + `rotate(@p(0, 90)deg)` |
| accents | `@random(.2) { @shape: @p(hexagon, heart); background: ... }` over a hue field |
| rosette (`@svg`) | `path*12` rotated by `@n * 30`, hue by `@n` |
| tile field (`@svg`) | `g*12x12`, scale by `hypot(@nx - 6.5, @ny - 6.5)` |

## Gotchas
- In `@svg` output resvg ignored the `transform-origin` attribute; use `rotate(a cx cy)` or a
  translated `<g>` so rotations stay put in every renderer.
- `@n`, `@i`, `@x`, `@y` start at 1.
- Every cell is a real element in a shadow root; keep grids to a few thousand cells.
- Pin the CDN version; unpinned `css-doodle` follows the latest release.
