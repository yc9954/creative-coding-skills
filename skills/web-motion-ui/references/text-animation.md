# Text animation recipes

All of these keep the real text available to assistive tech: put the full string in `aria-label`
on the container and mark generated pieces `aria-hidden="true"` (that is what GSAP SplitText's default
`aria: "auto"` does too). Never animate a heading into existence that a screen reader cannot read.

## Splitting
| Need | Do |
|---|---|
| Per-character / per-word, React-owned markup | Map `Array.from(text)` to `<span class="ch" style="display:inline-block">` (examples/react/split-reveal.tsx). `Array.from` keeps emoji/surrogate pairs whole. Wrap each word in a `white-space:nowrap` inline-block so words never break mid-word. |
| Lines, masks, responsive re-split | GSAP SplitText: `SplitText.create(el, { type: "lines, words", mask: "lines", autoSplit: true, onSplit: (s) => gsap.from(s.lines, { yPercent: 100, stagger: .08 }) })`. With `autoSplit`, create the tween inside `onSplit` and return it, so a re-split on resize/font load carries progress over. Call `revert()` when done to drop the extra DOM. |
| Fonts not loaded yet | Split after `document.fonts.ready` (or use `autoSplit`), otherwise line breaks are measured with the fallback font. |

Inline-block spans are required for transforms; `display:inline` elements ignore `transform`.

## Entrances
- **Rise/fade by char (GSAP)**: `gsap.from('.ch', { yPercent: 110, opacity: 0, ease: 'power3.out', stagger: 0.03 })`
  inside `useGSAP(..., { scope })`; parent `overflow:hidden` turns it into a mask reveal.
- **Blur-in by word (Motion)**: variants `hidden: { opacity: 0, filter: 'blur(10px)', y: 12 }` →
  `show: {...0}`; parent `transition: { delayChildren: stagger(0.08) }`; trigger with
  `whileInView="show" viewport={{ once: true, amount: .6 }}` (examples/react/blur-words.tsx).
  `filter: blur()` is GPU-composited in most engines but costs more than opacity: keep blur radius ≤ 12 px
  and the element count small (words, not characters, for long paragraphs).
- **Stagger origin**: `stagger: { each: .03, from: 'center' }` (GSAP) or `stagger(.03, { from: 'center' })`
  (Motion). `staggerDelays()` in lib/motion-math.js shows the arithmetic.

## Frame-driven text (pure functions, easy to test)
- **Scramble / decrypt**: reveal front advances `1 char / framesPerChar`; unrevealed chars show seeded
  random glyphs that change every `churn` frames; spaces stay spaces so line wrapping does not jump.
  `scrambleAt(text, frame, { seed })`. Use a monospace font or `font-variant-numeric: tabular-nums`
  to stop width jitter.
- **Typewriter**: `typewriterAt(phrases, frame, typeF, holdF, delF)` cycles type → hold → delete. Add a
  blinking caret with CSS `steps(1)` animation, `aria-hidden`.
- **Count-up**: `countUpAt(t, from, to, decimals, ease.outExpo)`; start on viewport entry
  (`useInView` / IntersectionObserver), format with `toLocaleString`, and set `tabular-nums`.
  For screen readers, render the final value in `aria-label` or use `aria-live="off"` on the ticking node.
- **Rotating words**: `AnimatePresence mode="wait"` with `key={word}`; container `overflow:hidden`,
  `aria-live="polite"` so the change is announced once per word (examples/react/word-cycle.tsx).

## Pure CSS text effects (examples/vanilla/motion.css)
- **Shiny**: `background: linear-gradient(110deg, base 35%, highlight 50%, base 65%) 0 0/250% 100%;
  background-clip: text; color: transparent;` animate `background-position`.
- **Gradient**: same clip trick with a looping gradient, `alternate` direction.
- **Glitch**: `::before/::after { content: attr(data-text) }`, each clipped with `clip-path: inset()` and
  jittered with `steps(1)` keyframes; keep the glitch bursts short (≤ 10 % of the cycle).

## Variable-font proximity
Each character gets `font-variation-settings: 'wght' W` where `W = proximityWeight(distance)`
(300–900, linear falloff over a radius). Requirements: a variable font with a `wght` axis; compute
distances from cached character centres (measure once, re-measure on resize), update in one rAF per
pointer move, and write `style.fontVariationSettings` directly rather than through React state.
Changing weight changes glyph widths → reflow of the line; keep it to short headings.

## Circular text
`n` chars, each `position:absolute; transform: translateX(-50%) rotate(i·360/n deg)` with
`transform-origin` at the circle centre (examples/react/circular-label.tsx). Spin the whole ring with one
CSS animation. For exact arc typography use SVG `<textPath>` on a circle path instead.

## Scroll-linked text
- **Scroll reveal (scrub)**: words from opacity .15 → 1 on a ScrollTrigger timeline with `scrub: true`
  (examples/react/scroll-words.tsx). CSS-only alternative: `animation-timeline: view()` per word.
- **Scroll velocity marquee**: a row translated by `x = wrap(-50%, 0, base + velocity·k)`. With GSAP:
  `ScrollTrigger.create({ onUpdate: s => vel = s.getVelocity() })` and a `gsap.ticker` loop; with Motion:
  `useScroll` → `useVelocity(scrollY)` → `useSpring` → `useTransform`. Duplicate the content once so the
  wrap point is seamless, and mark the duplicate `aria-hidden`.

## Falling / physics text
Map each word to a matter-js body (rectangle sized from `getBoundingClientRect`), run the engine, and
copy `body.position`/`body.angle` into `transform` each frame. See examples/vanilla/ballpit.js for the
fixed-step engine loop pattern.
