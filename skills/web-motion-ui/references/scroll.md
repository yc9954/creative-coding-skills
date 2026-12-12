# Scroll-linked motion

Pick the lightest tool that does the job:

| Need | Use |
|---|---|
| Reveal once when an element enters | IntersectionObserver (or Motion `whileInView` / `useInView`, GSAP `ScrollTrigger.create({ once: true })`) |
| Progress tied to scroll, no JS | CSS scroll-driven animations: `animation-timeline: scroll()` / `view()` |
| Scrubbed timelines, pinning, snapping, sequencing many elements | GSAP ScrollTrigger |
| React values derived from scroll (parallax, progress) | Motion `useScroll` + `useTransform` (+ `useSpring` to smooth) |
| Smoothed wheel scrolling | Lenis (`lenis` package); a minimal original version is examples/vanilla/smooth-scroll.js |
| Animated state change between two DOM states / pages | View Transitions API |

## CSS scroll-driven animations
```css
.progress { transform-origin: 0 50%; animation: grow 1ms linear both; animation-timeline: scroll(root block); }
.reveal   { animation: enter 1ms linear both; animation-timeline: view(); animation-range: entry 0% cover 30%; }
@keyframes grow  { from { transform: scaleX(0) } to { transform: scaleX(1) } }
@keyframes enter { from { opacity: 0; transform: translateY(40px) } to { opacity: 1; transform: none } }
```
- `scroll(<scroller> <axis>)`: scroller `nearest | root | self`, axis `block | inline | x | y`.
- `view(<axis> <inset>)`: progress 0 % when the subject enters the scrollport's end edge, 100 % when it
  leaves the start edge, so finish the visible part early (≈ 30–50 %) or use `animation-range`.
- Set a duration like `1ms`: MDN notes Firefox needs a non-zero `animation-duration` for the animation
  to apply; the duration does not affect timing.
- Named timelines: `scroll-timeline-name: --x` on the scroller / `view-timeline-name: --y` on the subject,
  then `animation-timeline: --x`.
- Wrap in `@supports (animation-timeline: scroll())` so unsupported browsers keep content visible.

## GSAP ScrollTrigger (React)
```tsx
gsap.registerPlugin(ScrollTrigger, useGSAP);
useGSAP(() => {
  const mm = gsap.matchMedia();
  mm.add({ ok: '(prefers-reduced-motion: no-preference)' }, () => {
    gsap.timeline({ scrollTrigger: { trigger: root.current, start: 'top 80%', end: 'bottom 40%', scrub: true } })
      .fromTo('.w', { opacity: .15 }, { opacity: 1, stagger: .1, ease: 'none' });
  });
  return () => mm.revert();
}, { scope: root });
```
- `scrub: true` = progress follows scroll exactly; `scrub: 0.5` = 0.5 s catch-up smoothing.
- `pin: true` pins the trigger while the timeline plays (adds a pin-spacer; avoid pinning flex children
  whose size depends on siblings).
- Create triggers in DOM order or call `ScrollTrigger.refresh()` after layout changes (images, fonts).
- Everything created inside `useGSAP` is reverted on unmount (no stale triggers after route changes).
- Use `ease: 'none'` for scrubbed tweens; easing is supplied by the scroll itself.

## Motion (React)
```tsx
const { scrollYProgress } = useScroll({ target: ref, offset: ['start end', 'end start'] });
const y = useTransform(scrollYProgress, [0, 1], [80, -80]);    // parallax
const smooth = useSpring(scrollYProgress, { stiffness: 120, damping: 30 });
```
Disable parallax for reduced motion (`style={{ y: reduce ? 0 : y }}`), as Motion's accessibility guide shows.

## Smooth scroll (Lenis-style)
Wheel deltas move a *target*; each frame `current = damp(current, target, λ, dt)` and `scrollTo(0, current)`.
λ = 10 settles a 1000 px jump in ≈ 46 frames (0.77 s) — measured by `scripts/test-math.mjs`.
With GSAP, drive Lenis from the GSAP ticker and keep ScrollTrigger in sync:
```js
lenis.on('scroll', ScrollTrigger.update);
gsap.ticker.add((t) => lenis.raf(t * 1000));
gsap.ticker.lagSmoothing(0);
```
Smooth scroll hijacks a core browser behaviour: keep it off for reduced motion, keep keyboard, anchor
links and `position: sticky` working, and never use it on long reading pages without a reason.

## Scroll stack / sticky cards
Cards with `position: sticky; top: calc(10vh + i * 24px)` stack without JS; add a scale-down of earlier
cards with `animation-timeline: view()` or a scrubbed ScrollTrigger. Sticky fails inside any ancestor with
`overflow: hidden` (use `overflow: clip`).

## View transitions
```js
if (!document.startViewTransition) update(); else document.startViewTransition(() => update());
```
Give persistent elements a unique `view-transition-name`; style `::view-transition-old(name)` /
`::view-transition-new(name)`; cross-document transitions need `@view-transition { navigation: auto; }`
in both same-origin pages. Duplicate names at the same time make the transition skip. Respect reduced
motion by disabling the pseudo-element animations in a `prefers-reduced-motion` query
(examples/vanilla/motion.css).
