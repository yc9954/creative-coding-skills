# OPENRNDR

OPENRNDR is a Kotlin creative-coding framework on the JVM (OpenGL 3.3+ through LWJGL/GLFW), with a
large extension set, orx (Maven group `org.openrndr.extra`, separate artifacts, same version line).
Since 0.5 the core is Kotlin Multiplatform: the JVM jars are `openrndr-<module>-jvm`, and Gradle picks
them from `openrndr-<module>` through module metadata.

Read here: Maven Central metadata and POMs for `org.openrndr` 0.5.0 and the sources jars of
`openrndr-application`, `openrndr-application-glfw` and `openrndr-draw-jvm`; the example below was
built and run against them. orx was not used or tested.

## Project
- Gradle with the Kotlin JVM plugin. `openrndr-application-glfw` 0.5.0 depends on `kotlin-stdlib`
  2.4.20, so use the Kotlin plugin 2.4.x (2.4.21 here); an older compiler can't read that stdlib.
- Dependencies: `openrndr-application` (the `application { }` DSL; not exposed by the GLFW module
  alone), `openrndr-application-glfw` (window, GL3 driver), `openrndr-draw`, `openrndr-math`,
  `openrndr-shape`.
- Natives: one `org.lwjgl:<module>:3.4.3:natives-<os>` jar per LWJGL module on the runtime classpath.
  For 0.5.0 that is lwjgl, lwjgl-glfw, lwjgl-jemalloc, lwjgl-opengl, lwjgl-opengles, lwjgl-stb and
  lwjgl-tinyexr (`gradle dependencies --configuration runtimeClasspath` lists them). The 0.4-era
  `openrndr-gl3-natives-*` artifacts stop at 0.4.5.
- Logging: kotlin-logging over SLF4J; add `slf4j-simple` (or another binding) to see OPENRNDR's log.

## Program structure
`application { configure { width; height; title; hideWindowDecorations; multisample; vsync } program { ... } }`.
Code in `program { }` runs once after the window and GL context exist; `extend { }` blocks run every
frame. `application.exit()` ends the program. `seconds` and `frameCount` are the clocks to animate from.

## Drawing
- `drawer` state: `fill`, `stroke` (null = none), `strokeWeight`, `shadeStyle`, `drawStyle`; isolate
  changes with `drawer.isolated { }`.
- Batched shapes: `circles(positions, radius)`, `rectangles(...)`, `lineSegments(...)`,
  `contours(listOfShapeContours)`. Build contours with `contour { moveTo(p); continueTo(q) }` or from
  shapes (`Circle(...).contour`).
- Offscreen: `renderTarget(w, h) { colorBuffer(); depthBuffer() }`, then
  `drawer.isolatedWithTarget(rt) { ... }` and `rt.colorBuffer(0).saveToFile(File, async = false)`.
  `saveToFile` defaults to `async = true`; the example passes `false` so the save finishes before
  `application.exit()`.

## Shade styles
A shade style is GLSL spliced into OPENRNDR's own shaders. In `fragmentTransform` the current colours
are `x_fill` and `x_stroke` (vec4), `v_viewPosition` is the fragment's view-space position, and a
value set with `parameter("size", v)` is read as `p_size`. Example (from `Orbits.kt`):
`x_stroke.rgb = mix(a, b, v_viewPosition.x / p_size.x);`.

## Headless
GLFW needs a display: under `xvfb-run -a` Mesa llvmpipe gave an OpenGL 4.5 core context and the render
matched across runs. OPENRNDR also has a GLES/EGL driver path (`DriverTypeGL.GLES` in the GLFW
application), not tried here.
