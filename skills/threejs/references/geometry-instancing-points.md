# Geometry, instancing, points

## BufferGeometry from arrays

```js
const geo = new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));     // read with vertexColors: true
geo.setIndex(indices);                                               // optional, Uint16/Uint32 array or number[]
geo.computeVertexNormals();                                          // for lit meshes without normals
geo.computeBoundingSphere();                                         // after moving vertices, or culling is wrong
```

- Animate vertices in place: write into `geo.attributes.position.array`, then set
  `geo.attributes.position.needsUpdate = true`. Mark it `.setUsage(THREE.DynamicDrawUsage)` once.
- Show only part of a buffer without reallocating: `geo.setDrawRange(start, count)`.
- Custom attribute names (`aSize`, `aSeed`) are readable in a `ShaderMaterial` vertex shader as
  `attribute float aSize;`.
- If vertices move outside the original bounds (GPU displacement, texture-driven positions), set
  `mesh.frustumCulled = false` or the object vanishes when its stale bounding sphere leaves the view.

## InstancedMesh: thousands of copies in one draw call

```js
const mesh = new THREE.InstancedMesh(geometry, material, count);
mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);               // if you update every frame
const dummy = new THREE.Object3D(), col = new THREE.Color();
for (let i = 0; i < count; i++) {
  dummy.position.set(x, y, z); dummy.scale.set(1, h, 1); dummy.updateMatrix();
  mesh.setMatrixAt(i, dummy.matrix);
  mesh.setColorAt(i, col.setHSL(i / count, 0.7, 0.5));              // creates instanceColor on first call
}
mesh.instanceMatrix.needsUpdate = true;
if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
mesh.computeBoundingSphere();                                       // bounds of all instances, for culling
```

- `mesh.count` can be lowered at runtime to draw fewer instances.
- Per-instance data beyond matrix/colour: `geometry.setAttribute('aPhase', new THREE.InstancedBufferAttribute(arr, 1))`
  and read it in a custom shader (or via `onBeforeCompile`).
- Raycasting works on InstancedMesh and returns `instanceId`.
- Verified: `examples/instanced-grid.html` (3,600 boxes, one draw call, 43,200 triangles).

## Points / particles

```js
const mat = new THREE.ShaderMaterial({
  uniforms: { uHalfH: { value: renderer.getDrawingBufferSize(new THREE.Vector2()).y * 0.5 } }, // update on resize
  vertexShader: `uniform float uHalfH; attribute float aSize; varying vec3 vColor;
    void main(){ vColor = color;                       // 'color' is declared when vertexColors: true
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      gl_Position = projectionMatrix * mv;
      gl_PointSize = aSize * 0.06 * uHalfH / -mv.z; }`,   // depth attenuation, same rule as PointsMaterial
  fragmentShader: `varying vec3 vColor;
    void main(){ float d = length(gl_PointCoord - 0.5);
      gl_FragColor = vec4(vColor * smoothstep(0.5, 0.0, d), 1.0); }`,
  vertexColors: true, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true,
});
scene.add(new THREE.Points(geo, mat));
```

- `gl_PointSize` is in drawing-buffer pixels. Scale it by half the drawing-buffer height (what
  `PointsMaterial` does internally: `scale = height * 0.5`), not by the pixel ratio alone, or the look changes
  with canvas size: tested by rendering both point examples at 400x300 and 1600x1200 buffers.
  Maximum point size is GPU-dependent (`gl.ALIASED_POINT_SIZE_RANGE`); for very large sprites use
  instanced quads instead.
- Additive blending + `depthWrite: false` gives glow without sorting. For opaque-looking particles use
  normal blending, `depthWrite: true`, and discard outside the disc.
- `PointsMaterial({ size, sizeAttenuation, map, vertexColors })` is the no-shader option.
- Verified: `examples/particles-bloom.html` (60,000 points), `examples/gpgpu-flow.html` (65,536 points
  whose positions come from a float texture).

## Lines

`LineBasicMaterial.linewidth` is ignored by WebGL and WebGPU (lines are always 1 px; r187 source docs). For thick lines use
`Line2` / `LineMaterial` / `LineGeometry` from `three/addons/lines/`, or tubes (`TubeGeometry` along a
`CatmullRomCurve3`). Not covered by the verified examples.

## Isosurfaces: MarchingCubes (metaballs)
`import { MarchingCubes } from 'three/addons/objects/MarchingCubes.js'`; `new MarchingCubes(resolution, material,
enableUvs, enableColors, maxPolyCount)` is a Mesh whose geometry is rebuilt on the CPU by `update()`. Each frame:
`reset()`, then `addBall(x, y, z, strength, subtract, color)` with x, y, z in 0..1 of the grid (each adds
strength / d^2 - subtract where positive), optional `addPlaneX/Y/Z(strength, subtract)`, then `update()`. The
surface is where the field equals `isolation` (80). One ball's radius in object space (-1..1) is
`2 sqrt(strength / (subtract + isolation))`; two equal balls touch when `2 (s / (D/2)^2 - subtract) = isolation`.
Size `maxPolyCount` for the busiest frame (overflow is dropped with only a warning) and scale the object. Cost
grows with resolution^3: about 15 ms at 64 with 8 balls in Node. For a static mesh with sharp edges, build it
offline (generative-algorithms: `isosurface_mesh.py`, `dual_contouring.py`, OBJ) and load it.
Example: `examples/marching-metaballs.html`; checks: `scripts/check_marching.mjs`.

## Useful built-in geometries

`TorusKnotGeometry`, `IcosahedronGeometry(r, detail)` (high detail = smooth sphere with even vertices, good
for displacement), `PlaneGeometry(w, h, segX, segY)` (terrain), `TubeGeometry`, `LatheGeometry`,
`ExtrudeGeometry(shape)`. `mergeGeometries` lives in `three/addons/utils/BufferGeometryUtils.js`.
