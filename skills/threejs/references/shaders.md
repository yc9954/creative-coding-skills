# Custom shaders in three.js (WebGLRenderer)

What three 0.187.0 does to your code (read from `src/renderers/webgl/WebGLProgram.js`):

| | ShaderMaterial | RawShaderMaterial |
|---|---|---|
| `#version` | always `#version 300 es` | only if `glslVersion: THREE.GLSL3` is set |
| precision lines | added (`precision highp float;` etc. per `renderer.capabilities`) | none: write them |
| matrices / camera | `modelMatrix, modelViewMatrix, projectionMatrix, viewMatrix, normalMatrix, cameraPosition, isOrthographic` | none: declare what you use |
| attributes | `position, normal, uv` (+ `color` with `vertexColors: true`) | none: declare them |
| GLSL 1 spelling | `attribute`/`varying`/`gl_FragColor`/`texture2D` mapped by `#define` to ES 3.00 | n/a |
| `#include <chunk>` | resolved | resolved |

So in a `ShaderMaterial` you can write old-style GLSL (`varying`, `texture2D`, `gl_FragColor`) and it runs
on WebGL2. With `glslVersion: THREE.GLSL3` the `gl_FragColor` define is dropped: declare
`out vec4 fragColor;` yourself and use `in`/`out`/`texture`.

## Minimal ShaderMaterial

```js
const mat = new THREE.ShaderMaterial({
  uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color(0xff6a3d) } },
  vertexShader: /* glsl */`
    varying vec2 vUv; varying vec3 vNormal;
    void main(){
      vUv = uv;
      vNormal = normalize(normalMatrix * normal);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }`,
  fragmentShader: /* glsl */`
    uniform float uTime; uniform vec3 uColor; varying vec2 vUv; varying vec3 vNormal;
    void main(){
      float l = 0.3 + 0.7 * max(dot(vNormal, normalize(vec3(1.0, 1.0, 0.5))), 0.0);
      gl_FragColor = vec4(uColor * l, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
});
// per frame: mat.uniforms.uTime.value = t;
```

- `/* glsl */` before a template string enables editor highlighting; no runtime effect.
- Uniform values: numbers, `Vector2/3/4`, `Color` (arrives as `vec3`, already linear), `Matrix3/4`,
  `Texture`, arrays. Update `.value`; never replace the `uniforms` object after compile.
- Uniform colours: `new THREE.Color(hex)` converts sRGB hex to linear. Raw floats are used as is.
- The two `#include`s at the end apply `renderer.toneMapping` and the sRGB output encode, so your
  shader matches built-in materials. Omit them when writing into a render target that a later pass
  reads (keep it linear), and in the final pass of a composer chain ending with `OutputPass`.
- `defines: { STEPS: 64 }` turns into `#define STEPS 64` (good for loop bounds).
- `transparent: true`, `blending`, `depthWrite`, `depthTest`, `side: THREE.DoubleSide` are material
  properties, not GLSL.
- Compile errors appear in the console with the full shader listing (three prefixes many lines, so line
  numbers do not match yours). `renderer.debug.onShaderError = (gl, program, vs, fs) => {}` lets you catch them
  (used by `scripts/render.mjs`). `renderer.debug.checkShaderErrors` is on by default.

## Vertex displacement with correct normals

Displace along the normal with a noise function, then rebuild the normal by finite differences: displace two
neighbour points on the tangent plane and take the cross product. See `examples/shader-blob.html`
(icosahedron detail 64, fBm displacement, fresnel/iridescent colour).

## Full-screen fragment shader (ShaderToy-style)

```js
const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const mat = new THREE.ShaderMaterial({
  uniforms: { iTime: { value: 0 }, iResolution: { value: new THREE.Vector3() }, iMouse: { value: new THREE.Vector4() } },
  vertexShader: `void main(){ gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `uniform float iTime; uniform vec3 iResolution; uniform vec4 iMouse;
    void mainImage(out vec4 c, in vec2 f){ /* paste ShaderToy code */ }
    void main(){ mainImage(gl_FragColor, gl_FragCoord.xy); }`,
  depthTest: false, depthWrite: false,
});
scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
// on resize: renderer.getDrawingBufferSize(v2); mat.uniforms.iResolution.value.set(v2.x, v2.y, 1);
```

`gl_FragCoord` is in drawing-buffer pixels with origin bottom-left, so `iResolution` must be the
drawing-buffer size (CSS size x pixel ratio), and `iMouse` must be converted:
`x = e.clientX * dpr`, `y = (innerHeight - e.clientY) * dpr`. Verified: `examples/fullscreen-shader.html`.
For a pure 2D shader without 3D you do not need three at all (see the glsl-shaders skill's porting notes).

## Changing a built-in material: onBeforeCompile

```js
const mat = new THREE.MeshStandardMaterial({ color: 0x88aaff });
mat.onBeforeCompile = (shader) => {
  shader.uniforms.uTime = { value: 0 };
  mat.userData.shader = shader;                                 // keep a handle to update uTime
  shader.vertexShader = 'uniform float uTime;\n' + shader.vertexShader.replace(
    '#include <begin_vertex>',
    '#include <begin_vertex>\n transformed += normal * 0.1 * sin(uTime + position.y * 4.0);');
};
// per frame: if (mat.userData.shader) mat.userData.shader.uniforms.uTime.value = t;
```

Keeps PBR lighting, shadows and fog while injecting code at a named chunk (`begin_vertex`,
`color_fragment`, `emissivemap_fragment`, ...). Chunk names change between releases; check
`src/renderers/shaders/ShaderLib/meshphysical.glsl.js` for the version you pin (`begin_vertex` is
there in 0.187.0). This snippet was rendered once headlessly with r162 (sphere visibly displaced) but is
not part of `scripts/verify.sh`.

## Gotchas

- `vertexColors: true` is needed for the `color` attribute to be declared in a ShaderMaterial.
- Integer/float mixing (`1 * 0.5`) is a compile error in GLSL ES; write `1.0`.
- `gl_PointSize` only applies to `THREE.Points`.
- Precision: three requests `highp` where the GPU supports it (`renderer.capabilities.precision`);
  `new WebGLRenderer({ precision: 'mediump' })` lowers it for every material.
