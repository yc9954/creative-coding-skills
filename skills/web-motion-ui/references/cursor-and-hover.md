# Cursor and hover effects

Rules for every pointer effect:
- Listen to `pointermove` (passive), store the latest position, and do the DOM/canvas write in **one
  requestAnimationFrame per frame** (examples/react/tilt-glare-card.tsx coalesces moves this way).
- Write `transform`, `opacity` or CSS custom properties; never `top/left/width` per frame.
- Skip on touch: `if (e.pointerType === 'touch') return` or `matchMedia('(pointer: coarse)')`. Custom
  cursors must never hide the native cursor on touch devices or for keyboard users.
- `prefers-reduced-motion: reduce` → no followers, trails, tilts or magnets; keep plain hover colors.
- Use `damp(current, target, lambda, dt)` (frame-rate independent) instead of `x += (t - x) * 0.1`,
  which runs twice as fast on a 120 Hz screen.

| Effect | Technique | Example / library |
|---|---|---|
| Cursor follower / blob | 1–4 elements with springs or `damp` toward the pointer, each with a different lambda; for a "gooey" merge put them in a container with an SVG filter `feGaussianBlur` + `feColorMatrix` alpha threshold | Motion `useSpring`, or gsap.quickTo |
| Trail | Ring buffer of recent follower positions drawn as a tapered polyline on a fixed canvas overlay (`pointer-events:none`) | examples/vanilla/cursor-trail.js |
| Click spark | Emit N particles on `pointerdown` with seeded angles, integrate with gravity, fade by life | `burst()` in cursor-trail.js |
| Magnet | Offset = (pointer − centre) · strength · (1 − d/radius) inside the radius, sprung back on leave; enlarge the hit area with padding | examples/react/magnet.tsx, `magnetOffset()` |
| Tilt | rotateX = (0.5 − v)·2·max, rotateY = (u − 0.5)·2·max from pointer u,v in [0,1]; parent `perspective` | examples/react/tilt-glare-card.tsx |
| Glare / spotlight | Radial gradient at `var(--gx) var(--gy)` on an overlay, `mix-blend-mode: overlay`, opacity on hover | same file; spotlight cards: same gradient behind content |
| Crosshair / target cursor | Two 1-px lines (fixed) translated to the pointer; snap to targets by reading `getBoundingClientRect` of the hovered `[data-cursor-target]` | — |
| Image trail | Pool of N `<img>`; on every k px of pointer travel, place the next one at the pointer and animate scale/opacity out | GSAP timeline per image |
| Pixel transition (hover) | Grid of cells flipped in a seeded order; progress t flips exactly ⌊t·cells⌋ cells, so it scrubs | examples/vanilla/pixel-dissolve.js |
| Fade / animated content | IntersectionObserver toggles a data attribute; CSS transition does the rest; hidden state only applied after JS runs | examples/react/fade-in-view.tsx |
| Noise overlay | Fixed pseudo-element with an SVG `feTurbulence` data-URI tile, opacity .05–.1, stepped translate keyframes | `.m-noise` in examples/vanilla/motion.css |

## Spring vs tween for pointer effects
Springs (Motion `useSpring`, `type: "spring"`) carry velocity, so a target that changes every frame
never "restarts" the motion. Tweens restart on every new target; with GSAP use `gsap.quickTo(el, 'x',
{ duration: .4, ease: 'power3' })`, which reuses one tween and just updates its end value.
Typical spring for UI: stiffness 200–400, damping 18–30, mass 1 (critically damped ≈ damping = 2√k).
`springStep()` in lib/motion-math.js integrates the same ODE; the verify script checks it against
Motion's own spring generator.

## Hover vs focus
Every hover effect that conveys something (lift, reveal, label) needs the same on `:focus-visible`.
Wrap hover-only niceties in `@media (hover: hover)` so tapping on phones does not leave sticky states.
