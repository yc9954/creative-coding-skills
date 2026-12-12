# Post-processing: EffectComposer, bloom, custom passes

Addons under `three/addons/postprocessing/` (checked present in 0.187.0 and 0.162.0 unless noted).

## Bloom chain (verified: examples/particles-bloom.html)

```js
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const composer = new EffectComposer(renderer);            // HalfFloat targets, sized to drawing buffer
composer.addPass(new RenderPass(scene, camera));
composer.addPass(new UnrealBloomPass(new THREE.Vector2(w, h), 0.9, 0.6, 0.1)); // strength, radius, threshold
composer.addPass(new OutputPass());                      // tone mapping + sRGB, exactly once, last
// loop: composer.render();   (instead of renderer.render)
// resize: composer.setSize(w, h);   (after renderer.setSize)
```

- Order matters: `RenderPass` first, effects, `OutputPass` last. Without `OutputPass` the image is
  linear (too dark) and not tone mapped; with it plus `#include <colorspace_fragment>` in your own final
  shader you encode twice (washed out).
- Bloom is driven by values above `threshold`. Make glowing things bright (emissive, `MeshBasicMaterial`
  with colour > 1, additive particles) rather than raising `strength`. The docs ask for tone mapping when
  using UnrealBloomPass; `renderer.toneMapping` + `OutputPass` provides it.
- Bloom blurs in buffer pixels, so its glow covers relatively more of the frame at low resolution (seen
  when rendering particles-bloom at 400x300 vs 800x600 at 2x). Tune strength/radius at the size you export.
- The composer reads `renderer.getPixelRatio()` when constructed. If you change the pixel ratio later,
  call `composer.setPixelRatio(pr)` too.
- MSAA: `antialias: true` on the renderer does not apply inside composer targets. Options: pass
  `new THREE.WebGLRenderTarget(w*pr, h*pr, { type: THREE.HalfFloatType, samples: 4 })` as the composer's
  second argument (WebGL2), add `SMAAPass`, or `FXAAPass` (0.187.0 only; not in 0.162.0, where you use
  `ShaderPass(FXAAShader)`). None of these are exercised by verify.sh.

## Custom full-screen effect: ShaderPass

```js
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
const Vignette = {
  uniforms: { tDiffuse: { value: null }, uAmount: { value: 0.35 } },   // tDiffuse = previous pass output
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uAmount; varying vec2 vUv;
    void main(){ vec4 c = texture2D(tDiffuse, vUv);
      float v = smoothstep(0.85, 0.2, length(vUv - 0.5));
      gl_FragColor = vec4(c.rgb * mix(1.0, v, uAmount), c.a); }`,
};
const pass = new ShaderPass(Vignette);
composer.insertPass(pass, composer.passes.length - 1);   // before OutputPass: operate on linear HDR
// pass.uniforms.uAmount.value = 0.5;   (ShaderPass clones the uniforms; use pass.uniforms)
```

Ready-made shaders in `three/addons/shaders/`: `RGBShiftShader`, `VignetteShader`, `FilmShader`,
`FXAAShader`, `CopyShader`. Ready-made passes: `AfterimagePass(damp)` (simple feedback trails),
`FilmPass`, `GlitchPass`, `HalftonePass`, `DotScreenPass`, `RenderPixelatedPass`, `OutlinePass`,
`BokehPass` (depth of field), `SSAOPass`/`GTAOPass`, `LUTPass`. Only RenderPass, UnrealBloomPass and
OutputPass are rendered by verify.sh.

## Selective bloom

Standard approach (from the official selective-bloom example idea): render a bloom composer with
non-glowing objects temporarily set to a black material, then mix its texture over a normal render in a
final ShaderPass. Cheaper alternative: one composer, high threshold (~0.8-1.0), and make only glowing
objects exceed it. Not exercised here.

## Performance

Every pass is one or more full-screen draws at drawing-buffer resolution; bloom does a mip chain of
blurs (5 levels). On 4K/HiDPI screens cap the pixel ratio at 1.5-2 or render the composer at a lower
resolution.
