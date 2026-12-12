# Frame export and performance

## Still images in the browser

The WebGL drawing buffer is cleared after it is shown (`preserveDrawingBuffer` defaults to `false`), so
`canvas.toBlob()` called at a random time can return a blank image. Two fixes:

1. Capture in the same task, right after rendering (what `templates/index.html` does on the "s" key):
   ```js
   app.render(t); renderer.domElement.toBlob((b) => { const a = document.createElement('a');
     a.href = URL.createObjectURL(b); a.download = 'frame.png'; a.click(); });
   ```
2. Or create the renderer with `{ preserveDrawingBuffer: true }` (may cost some performance).

High-resolution still: temporarily `renderer.setPixelRatio(4)` (or `setSize` larger), call
`composer.setPixelRatio` / resize render targets to match, render once, `toBlob`, restore. Check
`renderer.capabilities.maxTextureSize` (GPU-dependent) before going huge.

## Image sequences and video

- Deterministic sequence: drive the sketch with `t = frame / fps`, never with wall-clock time, and step
  simulations with a fixed `dt`. Then each frame can be rendered at any speed.
- Headless (this skill): `node scripts/render.mjs sketch.html --out frames/f_%04d.png --size 1920x1080
  --time 0 --frames 300 --fps 30 --ss 2`, then
  `ffmpeg -framerate 30 -i frames/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 out.mp4`.
  Uses three r162 / WebGL1 (see SKILL.md verification status for what differs from r187).
- In the browser, live: `const rec = new MediaRecorder(renderer.domElement.captureStream(60), { mimeType: 'video/webm' })`,
  `rec.start()`, `rec.stop()`, collect `ondataavailable` chunks into a Blob. Frame timing follows the
  real frame rate, so drops show up in the video. Not tested here (no browser available).
- In the browser, frame-exact: loop over frames, render, `await new Promise(r => canvas.toBlob(r))`, and
  zip or download the PNGs. Slow but exact. Not tested here.

## Performance checklist

Measure first: `renderer.info.render.calls`, `.triangles`, `.points` (per frame; reset each render, and for
a composer only the last pass is visible) and `renderer.info.memory`.

- Draw calls dominate before triangles do. Thousands of meshes: `InstancedMesh` (one call), merge static
  geometry (`mergeGeometries`), or `BatchedMesh` for differing geometries.
- Fill rate: cap `setPixelRatio(Math.min(devicePixelRatio, 2))`; avoid many overlapping transparent
  layers; full-screen passes cost per pixel, bloom adds a 5-level blur chain.
- Shaders: move work from fragment to vertex shader where possible; keep raymarch loops bounded
  (`defines` for step counts); avoid branching on per-pixel data in tight loops.
- Uploads: update only what changed (`needsUpdate` on one attribute; `setUsage(DynamicDrawUsage)`); use
  `attribute.addUpdateRange(start, count)` for partial updates; never rebuild geometries per frame.
- Objects: do not create `new Vector3()` / `new Color()` inside the loop; reuse scratch objects.
- Shadows: they are an extra render per light. Use one `DirectionalLight` with a tight shadow camera, or
  bake/fake (a dark blurred plane under the object).
- GPU memory: `dispose()` replaced geometries, materials, textures, render targets.
- Pause when hidden: `renderer.setAnimationLoop(null)` on `visibilitychange`, or let rAF throttle.
- Shader compile hitches on first use: `renderer.compile(scene, camera)` (or `compileAsync`) before the
  first frame.
