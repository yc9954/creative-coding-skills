---
name: web-motion-ui
description: Builds animated web UI for sites in React or plain JS/CSS - text animations (split text, blur-in, scramble, typewriter, rotating words, count-up, shiny/glitch text, scroll reveal), cursor/hover effects (trail, spark, magnet, tilt, glare, pixel transition), animated components (dock, carousels, card stacks, masonry, spotlight cards, menus), WebGL/canvas section backgrounds (aurora, silk, plasma, dot grid, particles, lightning, iridescence, hyperspeed, letter glitch, ballpit) and micro interactions (switches, buttons, loaders), using GSAP, ScrollTrigger, SplitText, Motion, OGL, matter-js, CSS scroll-driven animations, view transitions, css-doodle (generative CSS grid patterns, @svg) and Theatre.js keyframe sequences, accessible and reduced-motion safe. Use when the user asks for React Bits style effects, GSAP or framer motion animations, a hero background, scroll animations, hover effects, css-doodle, Theatre.js, Lottie or Bodymovin JSON animations, or says 웹 인터랙션, 애니메이션 UI, 텍스트 애니메이션, 마이크로 인터랙션, 랜딩페이지 배경, 스크롤 애니메이션, 커서 효과.
---

# Web motion UI

## When to use
- Motion for real product pages: hero headings, section reveals, interactive cards, docks, toggles,
  shader/canvas backgrounds behind content, scroll-linked storytelling.
- Not for standalone generative art (p5js skill), heavy 3D scenes (threejs skill) or shader art for its
  own sake (glsl-shaders skill); reuse their ideas, then bring them back here for the web-page wrapper.

## Quick start
```bash
cd scripts && npm ci                 # once: react 19, gsap, @gsap/react, motion, ogl, matter-js, jsdom, esbuild, gl, @napi-rs/canvas
bash scripts/verify.sh               # compile, SSR, jsdom interaction tests, shader + canvas renders -> gallery/web-motion-ui/
python3 -m http.server -d examples   # then open http://localhost:8000/demo.html (vanilla demo, CDN imports)
```
In a user's React app: `npm i gsap @gsap/react motion ogl` (only what you use), copy the example
component plus `examples/lib/motion-math.js` (and `lib/shader-wrap.js` for shaders).

## Workflow
1. **Name the effect and its job** (draw attention, show state, give feedback, set mood). Motion without a
   job gets cut. Pick the category below.
2. **Pick the lightest tool**: CSS (keyframes, transitions, scroll-driven, view transitions) → Motion for
   React state/gesture/layout animation → GSAP for timelines, sequencing, ScrollTrigger scrubbing/pinning,
   SplitText → OGL/raw WebGL for shader backgrounds → three/R3F only when real 3D is needed.
3. **Start from the closest example** in `examples/`; keep math in pure functions (frame/progress in,
   value out) so it can be tested headless.
4. **Make it accessible**: real text in `aria-label`, semantic controls, keyboard paths, focus states,
   `prefers-reduced-motion` branch (see Core patterns).
5. **Make it cheap**: transform/opacity only, one rAF write per frame, pause off-screen, cap DPR, clean up.
6. **Verify**: add the component to `scripts/test-ssr.mjs` / `test-dom.mjs` (or a new shader to
   `examples/shaders/`), run `bash scripts/verify.sh`, look at the PNGs. Then test in a real browser
   (not available here) before calling it done.

## Category → technique → library
| Category | Effect | Technique | Library / example |
|---|---|---|---|
| Text | Split reveal | per-char inline-block spans, stagger y+opacity, parent aria-label | GSAP + useGSAP · react/split-reveal.tsx |
| Text | Line masks, responsive | `SplitText.create({ type:'lines', mask:'lines', autoSplit, onSplit })` | GSAP SplitText (reference) |
| Text | Blur-in | variants opacity/blur/y + `delayChildren: stagger()` | Motion · react/blur-words.tsx |
| Text | Scramble / decrypt, typewriter | seeded frame functions `scrambleAt`, `typewriterAt` | rAF · react/scramble-text.tsx, demo.html |
| Text | Rotating words | `AnimatePresence mode="wait"` keyed by word | Motion · react/word-cycle.tsx |
| Text | Count-up | `useInView` + eased value, tabular-nums | Motion · react/count-up.tsx |
| Text | Shiny / gradient / glitch | background-clip text, `attr(data-text)` clip-path jitter | CSS · vanilla/motion.css |
| Text | Variable proximity, circular, scroll velocity | wght by distance; rotated chars; velocity marquee | references/text-animation.md · react/circular-label.tsx |
| Text | Scroll reveal | scrubbed opacity per word | ScrollTrigger · react/scroll-words.tsx; CSS `view()` |
| Animations | Magnet | falloff offset + springs | Motion · react/magnet.tsx |
| Animations | Tilt + glare | pointer → CSS vars, rAF-coalesced | react/tilt-glare-card.tsx |
| Animations | Trail, click spark, blob | damped follower + particle step on canvas overlay | vanilla/cursor-trail.js |
| Animations | Pixel transition | seeded cell flip order, scrubbable | vanilla/pixel-dissolve.js |
| Animations | Fade / animated content | IntersectionObserver + CSS transition | react/fade-in-view.tsx |
| Animations | Noise overlay | SVG feTurbulence tile, stepped jitter | `.m-noise` in motion.css |
| Components | Dock | shared pointer motion value → cosine bump → spring | Motion · react/dock-bar.tsx |
| Components | Card stack | drag + threshold, keyboard cycle | Motion · react/swipe-stack.tsx |
| Components | Masonry | shortest-column layout + `layout` animation | Motion · react/masonry.tsx |
| Components | Carousel, spotlight card, list, menu, gallery | scroll-snap first; drag/layoutId/view transitions | references/components.md |
| Backgrounds | Aurora, silk, plasma, dot grid, threads, lightning, iridescence, hyperspeed, grid distortion, particles | fullscreen-triangle fragment shaders | OGL · react/shader-backdrop.tsx + shaders/*.frag |
| Backgrounds | Letter glitch | glyph grid, seeded re-rolls | Canvas 2D · vanilla/letter-glitch.js |
| Backgrounds | Ballpit | rigid circles, fixed step, pointer force | matter-js · vanilla/ballpit.js |
| Micro | Switch | `role="switch"`, layout spring, tap squash | Motion · react/spring-switch.tsx |
| Micro | Buttons, loaders, progress | `:active` scale, CSS spinners, scroll-driven progress bar | CSS · motion.css; references/micro-interactions.md |
| Scroll | Smooth scroll | target + exponential damp per frame | vanilla/smooth-scroll.js; Lenis for production |
| Patterns | Generative CSS grid backgrounds (leaves, Truchet, shape fields) | CSS rules per cell + seeded `@p`/`@r`, `@random`/`@even` selectors, `@shape` | css-doodle · vanilla/css-doodle/index.html |
| Patterns | Generated SVG (rosettes, tile grids, rings) for backgrounds/icons | `@svg` syntax: tags as selectors, `path*12`, `g*12x12`, `@n`/`@nx`/`@ny` | css-doodle generator · vanilla/css-doodle/svg/*.cssd |

## Core patterns
**Timelines and sequencing (GSAP).** One timeline per component; position parameter for overlaps
(`tl.to(a, {...}).to(b, {...}, '<0.1')`). Expose it (as `onTimeline` does) to scrub, replay or test.
```tsx
gsap.registerPlugin(useGSAP);
useGSAP(() => {                         // runs in a gsap.context(): everything reverts on unmount
  gsap.from('.ch', { yPercent: 110, opacity: 0, stagger: 0.03, ease: 'power3.out' });
}, { scope: root, dependencies: [text] });  // scope: selectors match only inside root
const { contextSafe } = useGSAP({ scope: root });
const onClick = contextSafe(() => gsap.to('.dot', { scale: 1.2 }));   // handlers created later must be contextSafe
```
**Staggering.** 20–60 ms per char, 60–120 ms per word/item; cap total stagger at ~0.5 s. Use
`from: 'center'`/`'edges'` for symmetric layouts.

**Easing choice.** Entrances: ease-out (`power3.out`, `[0.22, 1, 0.36, 1]`, `outExpo`). Exits: ease-in,
shorter (≈ 70 % of the entrance). Moves between states: ease-in-out or a spring. Scroll-scrubbed: `none`.
Anything the pointer drives: a spring (keeps velocity when the target changes).

**prefers-reduced-motion.** Remove movement (translate, scale, parallax, auto-play loops); keep opacity/
color changes and state feedback.
```tsx
<MotionConfig reducedMotion="user">…</MotionConfig>                  // Motion: drops transform/layout anims
gsap.matchMedia().add({ reduce: '(prefers-reduced-motion: reduce)' }, (c) => { /* c.conditions.reduce */ });
@media (prefers-reduced-motion: reduce) { .m-shiny { animation: none } }   /* CSS */
```
SSR-safe hook: initialise `false`, read `matchMedia` in `useEffect`, subscribe to `change` (Motion's
`useReducedMotion` already does this).

**Performance.** Animate `transform` and `opacity` (and CSS variables feeding them); avoid
`width/top/left/box-shadow` per frame. `will-change: transform` only on elements about to animate (each
one is a layer, i.e. memory). Batch pointer input into one `requestAnimationFrame` write. Start work on
entry with IntersectionObserver and stop it off-screen. Make time frame-rate independent (`dt`, `damp`).
Cap canvas/WebGL DPR at 1.5–2.

**Cleanup in React.** Every `requestAnimationFrame`, `setInterval`, observer, listener and WebGL context
created in `useEffect` is undone in its return function; GSAP work goes in `useGSAP`; Motion components
clean up themselves. React 19 dev mode mounts effects twice — leaks show up immediately.

**SSR safety.** No `window`/`document` during render; server HTML must be the readable final or initial
state (verified: all 15 components render with `renderToString` without DOM globals). Canvas/WebGL is
created in effects only. With the Next.js App Router, add `"use client"` to files that use hooks/GSAP.
Content hidden "until it animates in" must still be visible without JS (`fade-in-view.tsx` arms the hidden
state only after hydration).

## Gotchas
- `display: inline` spans ignore transforms: split pieces need `inline-block`.
- Splitting text before web fonts load mis-measures lines: wait for `document.fonts.ready` or `autoSplit`.
- `onPointerLeave` in React comes from native `pointerout`; synthetic tests must dispatch `pointerout`.
- ScrollTrigger positions go stale when images/fonts change layout: `ScrollTrigger.refresh()`.
- `position: sticky` breaks under any ancestor with `overflow: hidden` (use `overflow: clip`).
- CSS scroll-driven animations need a non-zero duration in Firefox (`1ms`) and an `@supports` guard.
- Two elements with the same `view-transition-name` at once → the transition is skipped.
- WebGL contexts are capped per page (commonly 16): lose and remove them on unmount.
- `motion` (formerly framer-motion) imports from `motion/react`; old code imports `framer-motion`.
- Smooth-scroll libraries change native scrolling: keep them off for reduced motion and test keyboard,
  anchors and sticky elements.
- Math.random in effects makes screenshots and tests flaky: use the seeded `rng()`.

## React Bits (the real components)
React Bits (https://github.com/DavidHDev/react-bits) is the reference catalogue for these categories
(Text Animations, Animations, Components, Micro, Backgrounds). Its license is **MIT + Commons Clause**:
you may use the components in your own app, but not redistribute them alone, in a bundle or as a port.
**This repo does not copy, port or redistribute any React Bits code**; the examples here are original
implementations of the general techniques. To use a real React Bits component in your project, install it
with their official CLI (from their README / installation docs; suffix = `JS`|`TS` + `CSS`|`TW`):
```bash
npx shadcn@latest add @react-bits/SplitText-TS-TW
npx jsrepo@latest add https://reactbits.dev/r/SplitText-TS-TW     # alternative
```
Their README also documents adding the `@react-bits` registry to `components.json` for the shadcn MCP server.

## css-doodle (generative CSS patterns)
A `<css-doodle>` web component: CSS written once is applied to every cell of a grid, with random and
index functions evaluated per cell. Good for pattern backgrounds, dividers, icons and posters that stay
CSS (no canvas). Details and recipes: `references/css-doodle.md`.
```html
<script src="https://cdn.jsdelivr.net/npm/css-doodle@0.74.0/css-doodle.min.js"></script>  <!-- pin it -->
<css-doodle seed="2026">            <!-- seed: same picks every load; drop it for new ones -->
  @grid: 8 / 360px / #1d1f2b;       /* 8x8 cells, 360px square, grid background */
  background: @p(#e07a5f, #f2cc8f, #81b29a);   /* @p: random pick per cell */
  border-radius: @pn(100% 0, 0 100%, 50%);     /* @pn: pick in order */
  transform: scale(@r(.45, .95)) rotate(@p(0, 90, 180, 270)deg);
</css-doodle>
```
- `@random(.2) { ... }`, `@even`, `@nth(3n)`, `@at(2, 3)`, `@row(1)`, `@match(...)` select cells;
  `@i @x @y` (and `@I @X @Y` totals) index them; `@m(n, value)` repeats a value (`@n` inside).
- `@shape: hexagon | heart | circle | triangle | ...` clips a cell; `background: @svg(...)` / `@doodle(...)`
  nest drawings. In JS: `el.update()` re-renders (new picks without `seed`), `el.export()` saves SVG/PNG.
- Server/Node: `import { svg, image, prerender } from 'css-doodle/generator'` (ESM). `svg(code, {seed})`
  returns plain SVG (rasterize with resvg, or inline it); `image()` returns one SVG whose CSS sits in a
  `<foreignObject>` (browsers paint it, resvg/Pillow do not); `prerender()` returns HTML with a
  declarative shadow root that paints before the script loads.
- Gotchas: style `css-doodle:not(:defined)` with a fixed size and `visibility:hidden` to avoid a flash of
  raw code; in `@svg`, use `rotate(a cx cy)` or a `translate`ed `<g>`, not the `transform-origin`
  attribute (resvg ignored it here); `@n` starts at 1; large grids are real DOM nodes, keep under ~2k cells.

## Theatre.js (keyframed sequences from code)
`@theatre/core` (Apache-2.0) plays keyframed sequences; `@theatre/studio` is the visual editor that
exports them. Without the studio, write the exported state yourself and keep it in the repo.
`examples/vanilla/theatre-sequence.js` builds that state from a short keyframe list and plays it:
```js
import * as core from '@theatre/core';
import { buildState, createScene, drawScene } from './theatre-sequence.js';
const { project, sheet, obj } = createScene(core, buildState());   // getProject(name, { state })
obj.onValuesChange((v) => drawScene(ctx, v, canvas.width, canvas.height));
project.ready.then(() => sheet.sequence.play({ iterationCount: Infinity }));
// scrubbing instead: sheet.sequence.position = scrollProgress * 4;
```
- State layout (definitionVersion `0.4.0`): `sheetsById[sheet].sequence.tracksByObject[object]` holds
  `trackIdByPropPath` (keys are JSON-encoded paths: `'["x"]'`, not `'x'`) and `trackData[id]` =
  `{ type: 'BasicKeyframedTrack', keyframes: [{ id, position, value, connectedRight, handles }] }`.
- A segment is `cubic-bezier(left.handles[2], left.handles[3], right.handles[0], right.handles[1])`:
  each key stores its incoming handle first and its outgoing handle second. `connectedRight: false` holds
  the left value until the next key (step animation).
- `play()` before `project.ready` resolves logs a warning and does nothing; await it.
- Own frame clock (tests, offline render, a game loop): `const d = core.createRafDriver({ name })`,
  `play({ rafDriver: d })`, then `d.tick(performance.now())` each frame. `play()` stamps its start with
  `performance.now()`, so ticks on any other timeline (a counter from 0) jump or stall.
- Do not copy or bundle `@theatre/studio` code into a product without checking its licence (it is not the
  Apache-2.0 core). Use it as an editor in development and ship only the exported JSON plus core.

## Lottie (JSON vector animation, played by lottie-web, dotLottie, rlottie, Skia Skottie)
`examples/lottie/lottie_check.py` writes a six-layer Lottie by hand (`cc-lottie.json`, 512x512, 60 frames at
30 fps), plays it with rlottie (`pip install rlottie-python`, LGPL-2.1, used only as a player) and checks every
frame against its own reading of the Lottie 1.0 spec. In a page: `lottie.loadAnimation({ container,
renderer: 'svg', loop: true, autoplay: true, path: 'cc-lottie.json' })` with lottie-web (not run here).
- Structure: top level `fr`, `ip`, `op`, `w`, `h`, `layers`; a shape layer is `ty: 4` with a transform `ks`
  (`a` anchor, `p` position, `s` scale in percent, `r` degrees clockwise, `o` opacity 0-100) and `shapes`
  (groups `gr` whose `it` ends with a `tr` transform; `el`, `rc`, `fl`, `st`, `tm` trim). Colours are 0-1.
- Animated property: `{ a: 1, k: [{ t, s, o, i, h }] }`. `o` (out of this key) and `i` (into the next) are
  cubic-bezier handles from (0,0) to (1,1), x = time, y = value progress (y may overshoot); `o` is the first
  control point, so CSS `cubic-bezier(x1, y1, x2, y2)` is `o: {x:[x1], y:[y1]}, i: {x:[x2], y:[y2]}`.
  `h: 1` holds until the next key; the last key needs no handles and holds to the end.
- Measured with rlottie 1.3.8 (`python3 lottie_check.py`, 9 checks): eased position within 0.019 px of our
  bezier solver (linear would be 42.7 px off); hold keys jump exactly at their frames; rotation within
  0.002 deg of 6 deg/frame clockwise about the anchor; trim end draws ink linearly (slope within 0.44% of the
  ring area, butt caps); eased scale gives the disc area within 0.43%; position `to`/`ti` tangents bend the path
  150 px and the dot moves at nearly constant speed along that curve (1.9 px from an arc-length model, 21 px
  from the raw bezier parameter).
- Gotchas: rlottie reports `op - ip + 1` frames (61 for ip 0, op 60), so a loop whose last key repeats the first
  pose shows that pose twice unless you play `ip` to `op - 1`. Its opacity comes out about 2.5/255 below the
  keyed value (never above). Spatial tangents are relative to their key's value (`s + to`, next `s + ti`).
- Not tested: lottie-web, dotLottie and Skottie players, expressions, masks and mattes, precomps, text layers,
  After Effects export (Bodymovin).

## Where to look next
- references/text-animation.md · cursor-and-hover.md · scroll.md · backgrounds.md (GLSL for each
  background) · components.md · micro-interactions.md · sources.md
- examples/react/*.tsx (15 components), examples/vanilla/*.js + motion.css, examples/shaders/*.frag (10),
  examples/lib/motion-math.js (pure math), examples/demo.html (vanilla page combining many effects)
- examples/vanilla/css-doodle/index.html (3 seeded grid doodles) and svg/*.cssd (3 `@svg` drawings);
  references/css-doodle.md
- examples/vanilla/theatre-sequence.js (Theatre.js state builder, reference curves, draw function)
- Other skills: glsl-shaders (more shader technique), threejs (3D), p5js (canvas sketches).

## Verification status
Run here on 2026-12-12 (Linux, Node 22.23, React 19.3.1, GSAP 3.15.1, @gsap/react 2.1.2, Motion 15.0.2,
OGL 1.0.11, matter-js 0.20.0, jsdom 31.2, esbuild 0.28.2, headless-gl 8.1.6 under xvfb). `bash scripts/verify.sh` → `verify: ALL PASSED`:
- **Build**: 23 example modules (15 TSX, 6 vanilla JS, 2 lib) compile with esbuild; `motion.css` parses;
  the demo page's module script bundles with its importmap specifiers aliased to the installed packages
  (every imported name exists).
- **Math** (46 checks): e.g. count-up 0→12840 at t=.1/.25/.5 = 6420/10570/12439; dock scale 1.8/1.683/1.4/1.0
  at 0/35/70/140 px; `springStep` vs Motion's `spring()` max |diff| 3.1e-3 over 1 s; `damp` identical at
  60 and 144 fps (99.3262); smooth scroll settles 1000 px in 46 frames; masonry has no overlaps.
- **SSR**: 15/15 components `renderToString` with no DOM globals; markup assertions (one span per char +
  aria-label, `role="switch" aria-checked`, no canvas on the server, masonry column width 228 px, …).
- **jsdom, manual 60 fps clock** (13 components mounted): SplitReveal timeline opacities 0→1 with ordered
  stagger and inline styles reverted on unmount; ScrollWords scrub timeline exists, none under reduced
  motion; ScrambleText frame 10 equals the pure function exactly; CountUp monotone to "12,840"; Magnet
  spring reaches 10.50 px (target 10.5) and returns to 0; tilt writes -6.00deg/-6.00deg/25%/75% once per
  frame; dock widths 86.4/71.5/49.9/48/48 px; stack/switch/fade/masonry/blur/word-cycle state changes.
- **WebGL**: 10 shaders compile and render (all change over time, 7–98 % of pixels); the React
  ShaderBackdrop renders through OGL into a real headless-gl context with max channel diff **0** vs a direct
  GL render, pauses off-screen, renders a still under reduced motion and removes its canvas on unmount.
- **Canvas 2D**: cursor trail deterministic across two runs; ballpit 70/70 balls inside, mean speed 0.014;
  pixel dissolve flips exactly 0/90/180/360 of 360 cells; letter glitch 634/800 glyphs changed (≈ 644 expected).
- 22 PNGs (15 stills, the contact sheet and a 6-frame trail sequence) pass `scripts/check_image.py` (none blank).

- **css-doodle** (added 2026-12-14, css-doodle 0.74.0, @resvg/resvg-js 2.6.2): `render-css-doodle.mjs`
  turns the three `@svg` files into SVG with css-doodle's own generator and rasterizes them with resvg
  (same seed identical, another seed differs, not blank, viewed); the three `<css-doodle>` grids in
  `index.html` go through the generator's `image()`: 64/144/100 cells as the grids say, same seed
  identical, next seed differs, no runtime-only features, no warnings, leaf colours only from the
  palette. The page itself was not painted: no browser here, so `index.html`, `update()`/`export()`,
  animation and `click:update` are untested; the script screenshots the page when `CHROME_PATH` points
  at a Chromium.

- **Theatre.js** (added 2026-12-15, @theatre/core 0.7.2, no studio): `test-theatre.mjs` loads the
  hand-written state through `getProject(name, { state })` after a JSON round trip and scrubs 121 positions:
  x (linear), y (ease-in-out bezier) and size (hold keys) match our own cubic-bezier evaluation within
  2.1e-4; a hold key switches exactly at 1.5 s. `play({ rate: 2 })` on a manual rafDriver reaches position
  2.000 after 1 s of ticks, ends at 4 and resolves `true`. Negative controls: path `'x'` instead of
  `'["x"]'` leaves x at its default 240; handles in CSS order give a 39.37 px y error. An 8-frame strip
  renders identically twice. The studio editor and playback in a real browser rAF are untested.

- **Lottie** (added 2026-12-21, rlottie-python 1.3.8): `examples/lottie/lottie_check.py` passes its 9 checks
  (numbers in the Lottie section), `cc-lottie.json` matches the generator byte for byte, and the 4-frame strip
  `lottie_check.png` was viewed. Without rlottie-python the step prints SKIPPED.

**Not tested here**: anything in a real browser (none available; Playwright/Chromium download is
blocked): real layout, real scrolling and ScrollTrigger start/end positions, CSS scroll-driven animations
and view transitions (only parsed), pointer feel, Motion drag gestures and layout animations (jsdom has no
layout), GPU/driver differences (headless-gl is Mesa software WebGL1; WebGL2 path untested), mobile
performance, `demo.html` as a page (its CDN URLs on esm.sh were not reachable from this environment),
GSAP SplitText and Lenis (documented only), React Three Fiber/three.js backgrounds (reference only),
TypeScript type-checking (esbuild strips types; `tsc` not run).
