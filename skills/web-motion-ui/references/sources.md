# Sources actually opened for this skill

## Docs (web)
- GSAP, useGSAP hook: https://gsap.com/docs/v3/React/tools/useGSAP — cleanup via gsap.context, `scope`,
  `dependencies`, `revertOnUpdate`, `contextSafe` for handlers, isomorphic layout effect (SSR).
- GSAP, React resources: https://gsap.com/resources/React/ — `gsap.registerPlugin(useGSAP)`, ScrollTriggers
  created in the hook reverted on unmount, `"use client"` for the App Router.
- GSAP, SplitText: https://gsap.com/docs/v3/Plugins/SplitText/ — `type`, `mask`, `autoSplit` + `onSplit`,
  `aria: "auto"` (aria-label on parent, aria-hidden children), `revert()`.
- GSAP, gsap.matchMedia(): https://gsap.com/docs/v3/GSAP/gsap.matchMedia() — conditions object incl.
  `(prefers-reduced-motion: reduce)`, auto-revert, `mm.revert()`.
- Motion, accessibility: https://motion.dev/docs/react-accessibility — `MotionConfig reducedMotion="user"`
  disables transform/layout animations, `useReducedMotion` patterns (swap transforms for opacity, no parallax).
- Motion, stagger: https://motion.dev/docs/stagger — `stagger(duration, { startDelay, from, ease })`,
  `delayChildren: stagger()` in variants.
- MDN, view() CSS function: https://developer.mozilla.org/en-US/docs/Web/CSS/animation-timeline/view — axis
  and inset syntax, `@supports` fallback.
- MDN, scroll-driven animation timelines: https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_scroll-driven_animations/Timelines
  — `scroll()` / `view()`, named timelines, Firefox needs a non-zero `animation-duration` (1ms convention).
- MDN, Using the View Transition API: https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API/Using
  — `document.startViewTransition`, `view-transition-name` uniqueness, old/new pseudo-elements,
  `@view-transition { navigation: auto }`, feature-detection fallback.
- OGL README: https://raw.githubusercontent.com/oframe/ogl/master/README.md — Renderer/Program/Mesh
  fullscreen shader pattern, `uTime` update in rAF, `Triangle` helper.
- Lenis README: https://raw.githubusercontent.com/darkroomengineering/lenis/main/README.md — `autoRaf`,
  GSAP ScrollTrigger integration (`lenis.on('scroll', ScrollTrigger.update)`, ticker, `lagSmoothing(0)`),
  `lenis/react` package name.

## React Bits (read-only local clone of https://github.com/DavidHDev/react-bits)
Read only to learn the category list, dependency list, license and install commands. No component source
was copied, ported or paraphrased.
- `LICENSE.md` — MIT + Commons Clause (no redistribution of the components alone, in a bundle, or ported).
- `README.md` — categories and counts (Text Animations 33, Animations 38, Components 48, Micro 34,
  Backgrounds 63), shadcn / jsrepo install commands, shadcn MCP registry setup.
- `src/docs/Installation.jsx` — the install command templates (`npx shadcn@latest add @react-bits/<Name>-<variant>`,
  `npx jsrepo@latest add https://reactbits.dev/r/<Name>-<variant>`).
- `package.json` dependencies — confirms the libraries used (gsap, @gsap/react, motion, ogl, three,
  @react-three/fiber, @react-three/drei, matter-js, …).
- Directory names under `src/content/*` — the per-category effect list used for the category table.

Every number in SKILL.md's Verification status is printed by `scripts/verify.sh`, not quoted from a source.

## css-doodle (2026-12-14)
- https://css-doodle.com/ -- what it is, MIT licence, CLI (`@css-doodle/cli`), example syntax.
- https://css-doodle.com/getting-started -- CDN/npm/ES module loading, `@grid: 7 / 60vmin / #333`,
  `seed` attribute, `click:update`, the `:not(:defined)` flash fix.
- https://css-doodle.com/reference -- element attributes, selectors, functions, `update()`, `export()`.
- https://yuanchuan.dev/experimenting-a-new-syntax-to-write-svg -- the `@svg` syntax (tags as selectors,
  `*` repeat, `@n`, destructured attributes, inline defs).
- npm package css-doodle 0.74.0: README, LICENSE (MIT) and `src/exports/generator/index.d.ts`
  (`svg`, `image`, `prerender`), `src/generator/shapes.js` (preset shape names).

## Theatre.js (2026-12-15)
- https://theatrejs.com/docs/0.5/api/core -- `getProject(id, { state })`, `project.ready`, `sheet.object`,
  `types.*`, `sequence.position` / `play({ rate, range, iterationCount, direction, rafDriver })`,
  `onValuesChange`, `createRafDriver`, `val` / `onChange`.
- https://www.theatrejs.com/docs/0.5/manual/projects -- exported state JSON passed to `getProject` in
  production without the studio.
- npm package @theatre/core 0.7.2 (`npm view`: licence Apache-2.0) and its `dist/index.js`: the saved-state
  layout (`sheetsById`, `tracksByObject`, `trackIdByPropPath` with JSON-encoded paths, `BasicKeyframedTrack`
  keyframes, `connectedRight`, bezier handle order), sequence length default 10, definitionVersion 0.4.0.
  @theatre/dataverse `Ticker.time` (play start uses `performance.now()`).

## Lottie (2026-12-21)
- https://lottie.github.io/lottie-spec/1.0/specs/properties -- Lottie 1.0 spec, properties: `a`/`k`, keyframe
  `t`, `s`, `h`, easing handles `o` (first control point) and `i` (second) on a bezier from [0,0] to [1,1], x is
  time (clamped), y is value progress (not clamped), last key held, position `ti`/`to`.
- https://lottie.github.io/lottie-spec/1.0/single-page -- the same spec on one page: `fr`, `ip`, `op` ("frame the
  animation stops/loops at"), layer `ty` 4, parenting `CTM(child) = CTM(parent) x Transform(child)`, ellipse
  drawn from the top going clockwise, rectangle `p` is its centre, transform `r` in degrees clockwise, scale
  [100, 100] = none, group items render in reverse order with the `tr` item last.
- https://lottiefiles.github.io/lottie-docs/concepts -- colours as 0-1 arrays, first item in a list renders on top.
- PyPI rlottie-python 1.3.8 (`pip show`: LGPL-2.1), used as a player only; its frame count, opacity and
  spatial behaviour above were measured, not read.
