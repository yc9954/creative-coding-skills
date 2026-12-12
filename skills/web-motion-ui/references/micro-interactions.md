# Micro interactions

Small, fast, and tied to an action the user just did. Timing guide: press feedback 50–100 ms, state
changes 150–300 ms, small entrances 200–400 ms. Springs: stiffness 400–700, damping 25–35 for controls
(snappy, little overshoot).

## Switch / toggle
examples/react/spring-switch.tsx: a real `<button role="switch" aria-checked>`; the knob is a Motion
`layout` element whose position comes from `justify-content`, so the spring animates the layout change;
`whileTap={{ scaleX: 1.25, scaleY: .85 }}` squashes it while pressed. The test clicks it 3× and checks
`aria-checked` and the `onChange` sequence. Native alternative: style `<input type="checkbox" role="switch">`.

## Buttons
- Press: `:active { transform: scale(.96) }` with a 50 ms transition, release with an overshooting
  `cubic-bezier(.34,1.56,.64,1)` (`.m-press` in motion.css).
- Hold to confirm: a progress ring (`stroke-dashoffset` from circumference → 0) driven by a timeline that
  plays on `pointerdown`, reverses on `pointerup`/`pointerleave`, and fires the action `onComplete`.
  Keyboard: same on `keydown`/`keyup` of Space/Enter. Announce completion via `aria-live`.
- Success morph: label crossfades to a check icon drawn with `stroke-dashoffset`; restore after 1.5 s.

## Sliders
Use `<input type="range">` underneath (or `role="slider"` with `aria-valuenow/min/max` and arrow keys).
Elastic overscroll at the ends: map overflow `o` (px past the bound) to a resisted offset
`o' = (1 − 1/(o·c/d + 1))·d` with `c ≈ 0.55` and `d` = max stretch, then spring back on release.

## Checkboxes, ratings, toggles with icons
Draw the check path with `stroke-dasharray: L; stroke-dashoffset: L → 0` (L = `path.getTotalLength()`).
Rating stars: scale-pop the chosen star with a spring and stagger the fill to it.

## Loaders and status
- Spinner / dots: CSS only (`.m-spinner`, `.m-dots`), `role="status"` + `aria-label`.
- Reduced motion: slow the spinner rather than removing it — it still communicates "busy".
- Skeletons: shimmer = animated `background-position` on a gradient; stop it for reduced motion.
- Prefer progress over spinners when you know the fraction.

## Toasts and swipe rows
Enter from the edge with a spring, auto-dismiss after 4–6 s (pause on hover/focus), swipe to dismiss with
Motion `drag="x"` and a velocity threshold; always keep a close button.

## Feedback principles
- Motion confirms, it never blocks: inputs stay usable during an animation; interrupting re-targets
  (springs) rather than queuing.
- One focal motion at a time per region.
- Do not animate layout-heavy properties for frequent interactions; transform/opacity only.
