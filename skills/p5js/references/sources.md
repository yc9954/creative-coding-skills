# Sources (opened while writing this skill)
- https://github.com/processing/p5.js-compatibility — the 1.x→2.x technical transition guide: preload→async, bezierVertex/bezierOrder, curve*→spline*, textToPoints, mouseButton object, removed data utilities, shader scope.
- https://p5js.org/tutorials/v2_transition/ — official v2 transition tutorial (async setup, mouseButton.left, keyIsDown).
- https://www.mintlify.com/anthropics/skills/reference/algorithmic-art — Anthropic's algorithmic-art skill: philosophy-first p5.js workflow, seeded randomness, viewer with seed navigation. This skill's seed-in-URL viewer follows the same idea.
- https://hermes-agent.nousresearch.com/docs/user-guide/skills/bundled/creative/creative-p5js — NousResearch Hermes agent's p5js skill (prior art for agent p5.js skills).
- npm package p5@2.4.0 (lib/p5.min.js, package.json exports) — verified locally; the headless renderer loads lib/p5.min.js because the package's `exports` hides package.json.
- Local check: grep of node_modules/p5/lib/p5.js (2.4.0) finds splineVertex, splineProperty, bezierOrder, buildGeometry, fontWidth, strokeShader, imageShader, createFilterShader, baseMaterialShader and keyIsDown; createStringDict is absent (removed).
- npm package p5@2.4.0, lib/p5.js read locally for WEBGL (2026-12-20): `_initContext` (webgl2 unless
  `setAttributes({version: 1})`, then webgl / experimental-webgl), the default camera (`defaultEyeZ = 800`,
  `defaultCameraFOV = 2 * atan(height / 2 / defaultEyeZ)`), the `lighting.glsl` constants (`diffuseFactor = 0.73`,
  `specularFactor = 2.0`), the phong and normal shader hooks and the `modify()` / `baseMaterialShader()` reference
  comments (uniforms map, `'Vertex getWorldInputs'`).
- npm package gl@8.1.6 (headless-gl, stackgl) - WebGL 1 context and the `STACKGL_resize_drawingbuffer` extension.
- npm package p5@2.4.0, lib/p5.js read locally for framebuffers and filters (2026-12-20): `createFramebuffer`
  options, the `filter(...args)` implementation (tex0 = the canvas, filter layer framebuffer), the
  `createFilterShader` reference comment (tex0, texelSize, canvasSize, vTexCoord), the base filter shader
  (`OUT_COLOR.rgb *= outColor.a`) and `webgl2Compatibility` (outColor declared only under WEBGL2).
