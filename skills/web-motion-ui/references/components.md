# Animated components

Build the accessible, static component first; motion is a layer on top. Every component here must work
with keyboard only and with `prefers-reduced-motion: reduce`.

## Dock (magnifying icon bar)
One motion value holds the pointer x for the whole bar (`Infinity` when outside). Each item maps its
distance to a size with a bounded bump, then springs it:
`size = base · dockScale(mx − itemCentre, max, range)`, `dockScale = 1 + (max−1)·½(1+cos(πd/range))`
inside the range, 1 outside (examples/react/dock-bar.tsx; verified widths 86.4/71.5/49.9/48/48 px for items
0/60/120/180/240 px from the pointer). Items are `<button aria-label>`; the bar is a `<nav>`.
Animating `width/height` relayouts the bar each frame — acceptable for ≤ 10 items; for more, animate
`scale` and reserve space with fixed slots.

## Carousels
1. Start with CSS: `overflow-x: auto; scroll-snap-type: x mandatory;` and `scroll-snap-align: center`
   on slides. Native momentum, keyboard and screen-reader support come free.
2. Add buttons that call `scroller.scrollBy({ left: slideWidth, behavior: 'smooth' })`.
3. Only for effects scroll-snap cannot do (3D ring, infinite loop, drag with spring), use Motion
   `drag="x"` with `dragConstraints` and snap on `onDragEnd` using `info.offset` / `info.velocity`
   (project: `target = offset + velocity * 0.2`, round to the nearest slide).
- 3D / circular gallery: place slides with `rotateY(i·360/n) translateZ(r)` inside a `preserve-3d`
  parent and rotate the parent; `r = (w/2) / tan(π/n)`.
- Infinite marquee: duplicate the track once, animate `translateX(0 → -50%)` linearly, pause on hover
  and for reduced motion, `aria-hidden` the duplicate.

## Stacks
Swipe stack (examples/react/swipe-stack.tsx): render cards by depth; top card `drag="x"` with
`dragSnapToOrigin`; past a distance or velocity threshold rotate the order array. Depth sets
`scale: 1 − 0.05·depth`, `y: 14·depth`. Provide a keyboard path (Enter/Space cycles) and a visible button.
Card swap (auto-rotating): same order array on a `setInterval`, cleared on unmount and paused on hover.

## Masonry
Compute positions in JS (shortest-column placement, `masonryLayout()`), absolutely position tiles, and
let Motion `layout` animate moves when columns change; measure width with ResizeObserver. CSS
`grid-template-rows: masonry` is not broadly available yet; CSS columns order top-to-bottom, which breaks
reading order for feeds. Reserve tile heights (known aspect ratios) to avoid jumps when images load.

## Cards
- **Tilted**: see cursor-and-hover.md (CSS variables, rAF-coalesced).
- **Spotlight**: `background: radial-gradient(600px circle at var(--mx) var(--my), rgba(255,255,255,.08), transparent 40%)`
  set from pointer position relative to the card; on a grid, set the variables on the grid so the light
  crosses card borders.
- **Glow border**: a pseudo-element with a conic/radial gradient behind a 1px-inset content box.

## Animated list
Items enter with a stagger (`staggerDelays`) and leave via `AnimatePresence`; reorders use `layout`.
For long lists animate only newly added items (key-based) and cap the stagger total (≤ 0.4 s), otherwise
the last item arrives after the user has scrolled away. Keyboard navigation: roving tabindex or native
`<ul>` with focusable rows.

## Menus
- **Staggered menu**: panel slides/clips in (`clip-path: inset(0 0 0 100%) → inset(0)`), links rise with a
  stagger. Trap focus while open, close on Escape, return focus to the toggle, set `aria-expanded`.
- **Flowing / marquee-on-hover menu**: on hover reveal a marquee strip from the edge the pointer entered
  (compare pointer y with the item's mid-line to pick top/bottom).
- **Gooey nav**: SVG goo filter on a pill that moves between items with a spring.

## Galleries
Lightbox / shared-element zoom: Motion `layoutId` on thumbnail and enlarged image, or a same-document
View Transition with a unique `view-transition-name`. Load the full image before starting the transition.
