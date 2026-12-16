# Physics engines for creative coding: which one when

Write your own integrator (examples/) when you need a few hundred particles, ropes, cloth, springs or
a stylised fluid: it is short, deterministic and you control every knob. Reach for an engine when you
need **rigid bodies with friction, stacking, joints and many shapes**; that is where hand-written code
gets hard (contact manifolds, warm starting, sleeping, CCD).

| Engine | Dim | Runtime | Pick it when | Notes |
|---|---|---|---|---|
| **matter-js** | 2D | plain JS (npm `matter-js`) | Browser toys, p5/canvas pieces, posters with stacks and dominoes; runs headless in Node | `Engine.update(engine, delta)`, default delta 16.666 ms; `positionIterations` 6, `velocityIterations` 4, `constraintIterations` 2 by default; gravity `scale` 0.001 (pixels, not metres). Tested here (examples/matter_stack.mjs). |
| **Phaser 4** (Arcade Physics) | 2D | plain JS (npm `phaser`, MIT) | Game-like toys: sprites, groups, colliders and overlaps, tweens, cameras, all in one framework | Arcade is AABB + circles only, no rotation of bodies, no friction; fixed `fps` 60 by default; Phaser can also host Matter (`physics.default: 'matter'`). Tested here in Node (examples/phaser_galton.mjs). |
| **Rapier** | 2D + 3D | Rust → WASM (npm `@dimforge/rapier2d`, `@dimforge/rapier3d`, `-compat` variants embed the WASM as base64) | Serious 2D/3D rigid bodies on the web, many bodies, joints, character controllers | Async init: `import('@dimforge/rapier2d')` or `await RAPIER.init()` for compat builds; SI units (`{x:0, y:-9.81}`); you call `world.step()` in your own loop. Run here (3d-compat 0.21.0): each step is 4 substeps of semi-implicit Euler (`numSolverIterations`), restitution and friction combine by Average unless you set a rule; 12/12 dominoes; see `examples/rigid3d_rapier_cannon.mjs`. |
| **cannon-es** | 3D | plain JS (npm `cannon-es`, pmndrs fork of cannon.js) | three.js scenes with boxes, spheres, a few constraints; simple API | SI units; `world.fixedStep()` once per frame (1/60 default) or `world.step(dt, timeSinceLast)`; shapes: Sphere, Box, Plane, Cylinder, ConvexPolyhedron, Particle, Heightfield, Trimesh (some Trimesh pairs not implemented). Run here (0.20.0): one-step semi-implicit Euler, material restitution and friction multiplied, default damping 0.01, soft contacts: bounces overshoot e^2 by about 0.045, stacks creep, a domino row stalls; see `examples/rigid3d_rapier_cannon.mjs`. |
| **Oimo.js** | 3D | plain JS (npm `oimo`) | Very light 3D (sphere/box/cylinder) when bundle size matters | Port of OimoPhysics (AS3); joints: distance, hinge, prismatic, slide, wheel; docs marked "in progress"; author points to a newer worker version. Run here (1.0.9): semi-implicit Euler, restitution sqrt(a*b); see `examples/rigid3d_oimo_ammo.mjs`. |
| **Ammo.js** | 3D | Bullet compiled with Emscripten (asm.js/WASM) | You need Bullet features: soft bodies (rope, cloth, volume), vehicles, heightfields | Everything is `new Ammo.btVector3(...)`, getters `get_m_*`; only classes in `ammo.idl` are wrapped; you manage memory manually. Run here (asm.js build from npm `ammojs-typed`): semi-implicit Euler, restitution a*b, `stepSimulation(dt, 1, dt)`; soft bodies and vehicles not run. |
| **Box2D** | 2D | C (v3) / WASM ports (npm `box2d-wasm` wraps v2.4.1) | Robust 2D stacking, joints, game feel; the reference 2D engine | Tuned for metres-kilograms-seconds; moving objects 0.1–10 m; **never use pixels as units**; v3 recommends a fixed step (60 Hz usually high quality, no larger than 1/30 s) and 4 sub-steps. Run here (box2d-wasm 7.0.0 = 2.4.1, plus Planck.js 1.5.1, a JS rewrite): restitution max(a, b), friction sqrt(a b), no bounce below 1 m/s, at most 2 m per step, polygon skin 0.01 m; see `examples/rigid2d_box2d_planck.mjs`. |

## Rules of thumb
- **Units.** Box2D/Rapier/cannon-es want metres. Keep a `PX_PER_M` (e.g. 50) and scale only when
  drawing. matter-js works in pixels; its default gravity is already scaled for that.
- **Fixed delta always.** Call the engine with a constant step and run several steps per frame with an
  accumulator (see `examples/fixed_timestep.py`). Variable delta changes the results with the frame
  rate (measured in that example: three render clocks give three different trajectories).
- **Determinism** across runs on the same machine and build: same initial state, same insertion
  order, same fixed delta, seeded randomness (`examples/matter_stack.mjs` checks bit-identical
  positions). Across browsers/CPUs, float differences can still diverge chaotic scenes: record the
  simulation (positions per frame) if a render must be reproduced exactly.
- **Sleeping** (`enableSleeping` in matter-js) makes resting stacks stable and cheap but freezes
  bodies until something wakes them; leave it off for art where a late impulse must propagate.
- **Tunnelling.** Fast small bodies pass through thin walls. Make walls thick, cap speeds, or use an
  engine with continuous collision (Box2D documents time-of-impact and speculative contacts).
- **Rendering is yours.** None of these draw for production: read positions/angles each frame and draw
  with canvas, p5 (see the p5js skill), three.js (see the threejs skill) or PIL.

## Minimal headless matter-js loop (Node)
```js
const { Engine, Bodies, Composite } = require('matter-js');
const engine = Engine.create();
Composite.add(engine.world, [Bodies.rectangle(400, 590, 820, 40, { isStatic: true }),
                             Bodies.rectangle(400, 100, 60, 60)]);
for (let i = 0; i < 600; i++) Engine.update(engine, 1000 / 60);   // never pass wall-clock time
console.log(engine.world.bodies[1].position);
```

## Minimal Rapier 2D loop (browser or Node ESM; the 2D package is untested here, the 3D one runs in examples/rigid3d_rapier_cannon.mjs)
```js
import RAPIER from '@dimforge/rapier2d-compat';
await RAPIER.init();
const world = new RAPIER.World({ x: 0, y: -9.81 });
world.createCollider(RAPIER.ColliderDesc.cuboid(10, 0.1));
const body = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0, 1));
world.createCollider(RAPIER.ColliderDesc.cuboid(0.5, 0.5), body);
for (let i = 0; i < 120; i++) world.step();
console.log(body.translation());
```

## Phaser 4 in Node (examples/phaser_galton.mjs, scripts/phaser-node.mjs)
- Set up a jsdom window first, then `import('phaser')`. jsdom draws `<canvas>` and decodes `<img>` only when
  `@napi-rs/canvas` is installed; pass `resources: 'usable'` so the data-URI default textures load.
- Define `window.CanvasRenderingContext2D` (Phaser's canvas feature test) and make `requestAnimationFrame`
  a no-op; wait for `game.events.once('ready')`, then step: `game.step(t, 1000/60)` for `Phaser.CANVAS`,
  `game.headlessStep(t, 1000/60)` for `Phaser.HEADLESS` (no renderer; scenes, physics and tweens still run).
- Read pixels with `game.canvas.getContext('2d').getImageData(...)`; save with `game.canvas.toDataURL()`.
- `seed: ['...']` in the game config seeds `Phaser.Math.RND`; with a fixed step the physics is repeatable,
  and the CANVAS and HEADLESS runs give the same positions.

## Phaser 4 WebGLRenderer in Node (examples/phaser_webgl.mjs)
- `setupPhaser({ createGL })` with headless-gl (`gl` 8.1.6, WebGL 1) patches jsdom's
  `HTMLCanvasElement.prototype.getContext('webgl')` to return a headless-gl context of the canvas's size,
  before Phaser is imported: `Features.webGL` is tested once at import time.
- `window.WebGLRenderingContext` must be headless-gl's own class (take `createGL(1,1).constructor`). With a
  dummy function `Features.webGL` passes, but `setExtensions` skips its `gl instanceof WebGLRenderingContext`
  branch that copies `OES_vertex_array_object` and `ANGLE_instanced_arrays` onto the context, and the first
  frame dies with `gl.bindVertexArray is not a function`.
- headless-gl needs an X display: run under `xvfb-run -a` (the example re-runs itself). Pass
  `preserveDrawingBuffer: true`, step, then `game.renderer.gl.readPixels` (rows bottom-up). Give the game its
  final size: headless-gl's buffer does not follow later `canvas.width` changes.
- Measured: same Arcade scene under both renderers, bit-identical physics state; 98.5 % of pixels within 8
  levels (edges antialias differently), mean diff 1.7 levels; ball centres and background identical.
  `setTint` works in WebGL (white x 0xff4060 = 255,64,96) but the CanvasRenderer draws images untinted.
  Filters are WebGL-only: `camera.filters.internal.addPixelate(6)` gives 8 px cells aligned to the top-left.

## Matter inside Phaser 4 (examples/phaser_matter.mjs)
- Phaser 4.3.0 bundles matter-js 0.20.0 unchanged in effect: a box stepped 120 times in Phaser and in the
  standalone `matter-js` 0.20.0 package ends bit-identical (position and velocity).
- `World.update` runs on every scene update but steps Matter through its Runner: fixed 1000/60 ms steps,
  a 1.5-step buffer margin and frame-delta smoothing. Measured: the first frame runs 0 steps; 60 Hz frames
  then run 1 each; 144 Hz frames run 0 or 1 (120 steps in 2 s); 30 Hz frames run 2 once the smoothing
  settles, but the start-up frames lose time (115 steps in 2 s, not 120).
- The Runner also stops early when a frame's steps take longer than `maxFrameTime` (1000/30 ms) of wall
  clock (read in World.update, not measured here), so under load the step count depends on the machine. For exact replays set
  `matter: { autoUpdate: false }` and call `this.matter.world.step(1000 / 60)` yourself: one step per call.
- `this.matter.add.gameObject(rect, options)` keeps the object's x, y and rotation equal to the body's
  position and angle (checked for 16 bodies). A `worldConstraint` with stiffness 1 held a 330 px rope to
  1.7e-14 relative error. CANVAS and HEADLESS runs give identical bodies.
