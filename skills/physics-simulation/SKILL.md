---
name: physics-simulation
description: Physics for art and interaction, deterministic and numerically checked. Verlet ropes and cloth with position-based constraints, mass-spring jelly and pressure soft bodies, exact critically damped springs for UI motion, particle systems with forces, n-body orbits with leapfrog, elastic collisions with a grid broadphase, Stable Fluids (Jos Stam) grid fluid, a chaotic double pendulum (two uniform rods, RK4, Lyapunov exponent, time-to-flip map), a magnetic pendulum over three magnets (fractal basins of attraction, Wada test, uncertainty exponent), Position Based Fluids, fixed-timestep loops, matter-js rigid bodies headless in Node, 3D rigid bodies in Oimo.js, Ammo.js, Rapier and cannon-es, 2D in Box2D (WASM) and Planck.js, and Phaser 4 Arcade Physics drawn by Phaser's own Canvas renderer on jsdom; plus a guide to choosing an engine. Use for physics simulation, 물리 시뮬레이션, cloth simulation, 천 시뮬레이션, rope, soft body, 젤리, spring animation, 스프링 애니메이션, particles, 파티클, fluid, 유체, smoke, ink, liquid, gravity, orbit, 궤도, n-body, collisions, 충돌, rigid body, 강체, ragdoll, dominoes, matter.js, Phaser, Arcade Physics, 페이저, Rapier, cannon-es, Box2D, Ammo.js, Oimo.js, fixed timestep, energy drift, integrator choice, excitable media, spiral waves, Barkley model, 나선파, phase separation, spinodal decomposition, Cahn-Hilliard, 상분리, coarsening labyrinths and droplets, Swift-Hohenberg pattern formation, convection rolls, stripes vs hexagons, 줄무늬 육각형 패턴, ripple tank, 2D wave equation, 물결 수조, 파동 방정식, double-slit interference, 이중 슬릿 간섭, refraction lens, sponge absorbing boundary, CFL limit, shallow water equations, Saint-Venant, dam break, 댐 붕괴, 얕은 물, flooding over terrain, wet/dry fronts, well-balanced lake at rest, swarmalators (particles that swarm and sync, phase waves, 스웜얼레이터), Voronoi fracture (pre-fractured shards, shatter, destruction, impact-biased seeds, 보로노이 파괴, 파편), 3D Voronoi fracture (convex polyhedral shards, plane cuts like Voro++, power/Laguerre cells, inertia tensors, 3D 파괴), Manning bed friction (rough channels, normal depth, floods slowed by roughness, 매닝 마찰), pendulum waves (15 pendulums tuned to 51-65 swings a minute: travelling and standing waves that realign every cycle, large-amplitude period correction, 진자 파동), fireworks with real air drag (shell ascent, spherical bursts that slow logarithmically, droop into willows and fall at terminal speed, long-exposure light trails, 불꽃놀이), electric and magnetic field lines (point-charge and line-charge lines traced with RK4, equal-flux seeding, separatrices, null points, closed loops around wires, 전기력선 자기력선), water caustics (the bright net of light on a pool floor, refraction through a wavy surface, light-mesh area ratio as in WebGL Water, photon splatting, focal depth of a crest, 수중 코스틱, 빛 무늬).
---

# Physics simulation for creative coding

Small numpy / Node programs you can copy into p5, three.js, canvas or a render pipeline. Every
example prints a physical check (energy, constraint error, divergence, rest) and renders a PNG.

## When to use
- Motion that should feel physical: ropes, cloth, jelly, bouncing, orbits, sprays, smoke, liquid.
- UI / animation easing that must be smooth at any frame rate (springs).
- Rigid stacks, dominoes, ragdoll-ish toys → an engine (matter-js here; see references/engines.md).
- A 2D browser game or toy with sprites, colliders and tweens → Phaser 4 with Arcade Physics (`examples/phaser_galton.mjs`).
- Flocking/boids → the generative-algorithms skill. GPU fluids/shaders → glsl-shaders skill.

## Quick start
```bash
python3 examples/verlet_cloth.py --out cloth.png        # any example: --out <png>, prints its checks
(cd scripts && npm install)                              # once: matter-js, @napi-rs/canvas, phaser, jsdom
node examples/matter_stack.mjs --out stack.png
node examples/phaser_galton.mjs --out galton.png         # Phaser 4 Arcade Physics, Phaser's Canvas renderer on jsdom
node examples/phaser_webgl.mjs --out phaser_webgl.png     # Phaser's WebGLRenderer on headless-gl (xvfb) vs Canvas, Pixelate filter
node examples/phaser_matter.mjs --out phaser_matter.png   # Matter inside Phaser vs standalone matter-js, steps per frame rate
bash scripts/verify.sh                                   # everything -> <repo>/gallery/physics-simulation
```
Open the PNG and look at it before telling the user it is done.

## Pick the job
| Want | Start from | Core idea |
|---|---|---|
| Which integrator? | `examples/integrators.py` | Euler gains energy; symplectic Euler/Verlet keep it bounded; RK4 accurate but drifts slowly |
| Frame-rate independent sim | `examples/fixed_timestep.py` | accumulator + fixed dt + interpolation; count steps as integers |
| UI/motion springs | `examples/springs.py` | exact critically damped spring with a half-life knob |
| Rope / chain / hair strand | `examples/verlet_rope.py` | Verlet + stick projection + obstacle projection, substeps |
| Cloth / flag / curtain | `examples/verlet_cloth.py` | 3D Verlet, structural + shear sticks, graph-coloured Gauss-Seidel |
| Jelly / blobs | `examples/soft_body.py` | mass-spring lattice + pressure ring (P·A = const) |
| Sprays, sparks, trails | `examples/particles.py` | forces: drag, softened attractors, curl swirl; additive long exposure |
| Orbits / galaxies | `examples/nbody.py` | leapfrog KDK + softening |
| Chaos, pendulum art, time-to-flip maps | `examples/double_pendulum.py` | Lagrangian equations of two uniform rods, RK4 at 1-2 ms, twin runs for sensitivity |
| Spiral waves, target waves, excitable media (heart tissue, BZ reaction look) | `examples/barkley.py` | Barkley: u_t = (1/eps) u(1-u)(u - (v+b)/a) + lap u, v_t = u - v; a 0.3, b 0.01, 1/eps 200, L 40, N 241, dt = h^2/5; semi-implicit reaction, delta trick skips quiet points; start a spiral from a broken wave (excited quarter next to a refractory half) |
| Phase separation: labyrinths that coarsen, droplets, oil-and-water or alloy looks | `examples/cahn_hilliard.py` | Cahn-Hilliard c_t = lap(-2c + c^3 - kappa lap c), kappa 2, grid 1, periodic; semi-implicit Fourier step (1 + dt A k^2 + dt kappa k^4) c_new = (1 + dt A k^2) c - dt k^2 [f'(c)]; stabiliser A = 2 (max f''/2) lets dt = 1..5; mean 0 gives labyrinths, mean 0.6 droplets, beyond 0.816 nothing happens |
| Glass or stone that shatters where it is hit: pre-fractured shards, exploding debris, breakable walls | `examples/voronoi_fracture.py` | Voronoi fracture: shard i = shape clipped by the half-planes x.(s_j - s_i) <= (|s_j|^2 - |s_i|^2)/2 for every other seed j (Sutherland-Hodgman, one line at a time); seeds at radius R u^p (p ~ 2) around the impact give small shards near the hit, seed count ~ impact energy; mass properties from the polygon (area, centroid, polar moment), then rigid bodies (here closed-form ballistic flight, speed ~ exp(-d/ell)) |
| Shatter a 3D block, wall or statue into chunks (game destruction, slow-motion explosions) | `examples/voronoi_fracture_3d.py` | each cell on its own (as Voro++ does): start from the block and cut it with the bisector plane n.x <= (|s_j|^2 - |s_i|^2)/2 of each neighbour, nearest first; a cut clips every face and caps the hole with the new points sorted round their centre; stop once a neighbour is farther than twice the cell's farthest corner; power cells: subtract (r_j^2 - r_i^2)/2; volume, centroid and inertia tensor from tetrahedra; then rigid bodies |
| Particles that flock and pulse together: glowing swarms, rotating colour rings, clustering crowds | `examples/swarmalators.py` | swarmalators (O'Keeffe, Hong, Strogatz 2017): dx_i/dt = mean_j[(x_j - x_i)/r (1 + J cos dtheta) - (x_j - x_i)/r^2], dtheta_i/dt = K mean_j[sin dtheta / r]; J > 0 like attracts like, K > 0 pulls phases together; (J, K) = (0.1, 1) sync disc, (0.1, -1) async disc, (1, 0) phase-wave ring, (1, -0.1) splintered clusters, (1, -0.75) active phase wave; Heun dt 0.1, all pairs O(N^2) |
| Dam breaks, floods running over terrain, water sloshing in a basin, wet/dry shorelines | `examples/shallow_water.py` | shallow water (Saint-Venant) h_t + (hu)_x = 0, (hu)_t + (hu^2 + g h^2/2)_x = -g h z_x; finite volumes with the HLL flux; hydrostatic reconstruction at faces (ground = max of the two sides, depths cut to keep the surface level, plus a g/2 (h^2 - h*^2) pressure term) keeps lakes still and depths >= 0; MUSCL minmod + RK2 for sharper fronts; 2D as Strang-split x/y sweeps; CFL 0.4-0.45 on |u| + sqrt(g h) |
| Pendulum wave: a row of pendulums that drift through waves and line up again, kinetic sculpture timing | `examples/pendulum_wave.py` | length for n swings in T seconds L = g (T / 2 pi n)^2; full equation theta'' = -(g/L) sin theta with RK4; for real swing widths take the period 2 pi sqrt(L/g) / AGM(1, cos(theta0/2)) and solve for L |
| Fireworks: peony, willow and ring bursts, rising shells, glowing long-exposure trails | `examples/fireworks.py` | quadratic drag a = -K |v| v + g (1 - rho_a / rho) with K = 3 C_D rho_a / (8 rho R); stars on a Fibonacci sphere at burst speed, RK4; dense or large stars fall slowly into willows; render by adding light per pixel per time step, ignite over ~0.25 s, fade, then blur for glow and tone-map 1 - exp(-k L) |
| Field-line drawings: charges, dipoles, magnets, wire loops, flowing line art from a few sources and sinks | `examples/field_lines.py` | trace dx/ds = F/|F| with RK4 at fixed arc length from small circles around the positive charges; stop on a negative charge, at a null (|F| ~ 0), outside the box, or when a loop closes. Seed so each line carries the same flux: equal steps in cos(theta) for 3D point charges drawn in a plane through their axis, equal angles only for 2D line charges; number of lines per charge proportional to the charge |
| Pool-floor light patterns: the bright net under waves, sunlit shallows, underwater scenes | `examples/water_caustics.py` | refract each surface sample's ray (Snell, n = 1.333) down to the floor; brightness = surface area / landed area. Move the surface grid's vertices to their landing points and spread each triangle's flux over its landed shape (Evan Wallace's light mesh); folds (negative signed area) mark where light has crossed. A crest of curvature a k^2 focuses at depth n / ((n - 1) a k^2) |
| Rough ground for floods and rivers: grass vs concrete, a river settling to its depth on a slope, a flood that stops spreading | `examples/manning_friction.py` | Manning friction S_f = n^2 q|q| / h^(10/3) added after each flux step semi-implicitly: q <- q / (1 + dt g n^2 abs(q) / h^(7/3)); uniform flow settles at h_n = (n q / sqrt(S0))^(3/5), u = h^(2/3) sqrt(S0) / n; test a whole profile by choosing h(x) and deriving the ground (MacDonald, SWASHES) |
| Ripple tank: water-like waves, double-slit interference, refraction through a slow lens, absorbing edges | `examples/ripple_tank.py` | 2D wave equation u_tt = c^2 lap u, staggered leapfrog u_next = 2u - u_prev + (c dt/h)^2 lap u; stable for r = c dt/h <= 1/sqrt(2) in 2D (use 0.5..0.7), r = 1 exact in 1D; slow regions (c < 1) shorten the wavelength and bend waves; sponge edge (u_next = (2u - (1 - s)u_prev + r^2 lap u)/(1 + s), s ramped quadratically over 40..80 cells) stops reflections; walls = u held at 0 |
| Stripes, fingerprint labyrinths, hexagonal spots, convection-roll looks | `examples/swift_hohenberg.py` | Swift-Hohenberg psi_t = eps psi - (lap + 1)^2 psi + g2 psi^2 - psi^3; pseudospectral, linear part exact (e^{L dt}) and ETD1 for the rest, dt 0.5, 8 points per wavelength 2 pi; g2 0, eps 0.3 labyrinth; g2 0.3, eps 0.05 spots; a box of 4 pi m x (4 pi / sqrt 3) rows fits a perfect hexagon lattice; vary g2 over space to blend stripes into spots |
| Fractal basin maps, 'which magnet' pictures | `examples/magnetic_pendulum.py` | x'' = -w^2 x - a x' - sum (x - x_i)/D_i^3; a 0.2, w 0.5, d 0.3, magnets on the unit circle; RK4 dt 0.03 per start, drop a start once it rests within 0.05 of a magnet's rest point |
| Balls / billiards / gas | `examples/collisions.py` | uniform grid broadphase, impulses, de-overlap |
| Smoke / ink / marbling | `examples/stable_fluids.py` | Stam's step order, semi-Lagrangian advection, FFT projection |
| Splashy liquid | `examples/pbf.py` | Position Based Fluids: density constraint + s_corr + XSPH |
| Boxes, stacks, dominoes | `examples/matter_stack.mjs` | matter-js headless, fixed delta, seeded |
| 3D rigid bodies | `examples/rigid3d_oimo_ammo.mjs` | the same scenes in Oimo.js and Ammo.js, measured |
| 3D rigid bodies on the web (WASM / three.js) | `examples/rigid3d_rapier_cannon.mjs` | the same scenes in Rapier and cannon-es, measured |
| 2D rigid bodies, Box2D-style | `examples/rigid2d_box2d_planck.mjs` | Box2D 2.4.1 (WASM) and Planck.js, same scenes, measured |
| Game-style toy, pachinko, Galton board | `examples/phaser_galton.mjs` | Phaser 4 Arcade Physics (AABB + circles), game `seed`, stepped by hand |

## Workflow
1. **Pick units and dt first.** Pixels + px/s² for 2D toys, metres for engines (Box2D/Rapier/cannon).
   Fixed dt (1/60 or 1/120) plus substeps; never wall-clock dt inside the integrator.
2. **Choose the integrator** by the table in references/integrators-and-constraints.md
   (default: semi-implicit Euler for particles, Verlet for constraints, leapfrog for orbits).
3. **Constraints as projections** (PBD) when things must not stretch; springs when they should wobble.
4. **Seed everything** (`np.random.default_rng(seed)`, own LCG in JS, `Common._seed` for matter-js).
5. **Print a physical check** while developing: energy drift, constraint strain, max speed at rest,
   divergence. A sim that "looks fine" for 2 s can explode at second 30.
6. **Render separately from simulating**: store states, draw with PIL/canvas/p5/three. For video,
   frames → the export-and-delivery skill.

## Core patterns
```python
# Verlet + constraint relaxation (rope/cloth)
new = p + (p - prev) * 0.999 + g * h * h; prev, p = p, new
for _ in range(iters):                       # stick: move both ends by inverse mass
    d = p[b] - p[a]; L = norm(d); c = (L - rest) / (L * (wa + wb)); p[a] += wa*c*d; p[b] -= wb*c*d
# leapfrog (orbits)
v += 0.5*dt*acc(x); x += dt*v; v += 0.5*dt*acc(x)
# accumulator
acc += min(frame_dt, 0.25)
while acc >= DT: prev, cur = cur, step(cur, DT); acc -= DT
draw(lerp(prev, cur, acc / DT))
```

## Gotchas
- Explicit Euler on any oscillator or orbit blows up; springs with large `k` need substeps or the
  exact spring solution.
- Long chains stretch: more substeps beat more iterations (rope: 8x10 → 0.2 % vs 1x30 → ~4 %).
- Pinning cloth at two corners concentrates load there (max strain 12 % even when mean is 0.5 %).
- Magnetic pendulum: the bob comes to rest a little inside each magnet (radius 0.978, not 1) because the
  spring pulls it in, so test "settled" against the solved rest points, not the magnets. Stop integrating
  starts once they settle or a 230 x 230 map takes minutes. The uncertainty exponent wanders 0.72-0.87
  between random samples of 1500-4000 starts; quote it with its sample.
- Double pendulum: check a derived equation of motion by energy, not by looks (a sign error still swings
  plausibly); a step-halving test on a chaotic start says nothing about the integrator's order, fit
  several steps on a gentle swing instead.
- Stam's Gauss-Seidel projection on a collocated grid does not drive central-difference divergence
  to zero (checkerboard modes); it only looks incompressible. FFT projection is exact on periodic grids.
- PBF without the CFM epsilon explodes at the free surface; without s_corr particles clump.
- Grid broadphase cell must be >= the largest diameter or contacts are missed.
- matter-js is in pixels with gravity scale 0.001; Box2D/Rapier/cannon-es want metres.
- Determinism needs fixed dt, same insertion order and seeded RNG; across machines record positions.
- Restitution combines differently per engine (measured): Ammo.js/Bullet multiplies the two bodies'
  values, Oimo.js takes the square root of the product. With 0.9 and 0.5 a ball bounces to 0.21 of the drop
  in Ammo and 0.46 in Oimo, so tune per engine. Ammo: call `stepSimulation(dt, 1, dt)` for exactly one
  fixed substep; `await Ammo()` from `ammojs-typed` returns the API (it is not attached to `Ammo`).
- Oimo.js `world.add` takes full box sizes and `rot` in degrees; set `random: false` for repeatable runs.
  Even a perfectly centred 5-box stack slides sideways a few mm in both engines (Oimo 10.8, Ammo 4.8 in 3 s),
  and Oimo boxes sink about 2 cm into each other.
- Rapier averages restitution by default (0.9 and 0.5 act as 0.7: bounce to 0.48 of the drop); set
  `setRestitutionCombineRule(CoefficientCombineRule.Multiply)` to match Bullet. Each `world.step()` is
  `integrationParameters.numSolverIterations` (default 4) substeps of semi-implicit Euler, so free fall is
  not the one-step formula. `-compat` builds need `await RAPIER.init()`.
- cannon-es multiplies material friction and restitution; a `ContactMaterial` for the pair overrides them
  only when the materials leave them unset (-1). Bodies have `linearDamping`/`angularDamping` 0.01 by
  default; set 0 for exact ballistics. Soft (SPOOK) contacts add about 0.045 of the drop to every bounce,
  a centred 5-box stack creeps sideways (72 mm in 3 s at 10 iterations, 20 mm at 30), and a domino row
  stalls: only the first falls (4 of 12 with `contactEquationRelaxation` 1 and 20 iterations). Use Rapier
  or Ammo for chains.
- Box2D 2.4 and Planck.js take the larger restitution of the two (a bouncy ball on a dead floor still
  bounces) and the geometric mean of friction. Impacts slower than 1 m/s never bounce (per-fixture
  `restitutionThreshold` in box2d-wasm, global `Settings.velocityThreshold` in Planck). A body moves at most
  2 m per step (120 m/s at 60 Hz), so pixel units make everything crawl. Polygons carry a 0.01 m skin:
  a box rests 15 mm above the ground and a circle 5 mm, so draw with that gap in mind.
- box2d-wasm in Node 22: its loader `fetch()`es the .wasm by path and fails; pass
  `{ wasmBinary: readFileSync(...) }` to the factory (the SIMD build when WebAssembly SIMD validates).
- **Phaser in Node** (`scripts/phaser-node.mjs`): jsdom draws `<canvas>` and decodes images only with
  `@napi-rs/canvas` installed, and Phaser's default textures are data-URI PNGs, so create the JSDOM with
  `resources: 'usable'` or the game never reaches `ready`. Phaser's `Features.canvas` only tests that
  `window.CanvasRenderingContext2D` exists, which jsdom lacks: define it. Make `requestAnimationFrame` a
  no-op and call `game.step(t, dt)` (CANVAS) or `game.headlessStep(t, dt)` (HEADLESS) yourself.
- Arcade Physics integrates with semi-implicit Euler at its own fixed `fps` (60): after n steps
  vy = g·n·dt and y = y0 + g·dt²·n(n+1)/2 exactly. Circles need `body.setCircle(r)`, also on static bodies.
- Arcade has no friction or rolling: a ball can sit on a flat 4 px wall top (cap walls with a small static
  circle), heavy piles push balls through thin static floors (use the world bounds as the floor), and at
  600 px/s² a ball has fallen only ~5 px after 8 frames, so dropping 12 px balls that often stalls them
  at the spawn point (every 20 frames works). Some balls needed more than 12 s of steps to clear 10 peg rows here.
- **Phaser WebGL in Node:** `setupPhaser({ createGL })` with headless-gl under xvfb. Set
  `window.WebGLRenderingContext` to headless-gl's class, not a stub, or Phaser never maps the VAO extension
  and crashes on `gl.bindVertexArray`. `setTint` and Filters are WebGL-only: the Canvas renderer draws tinted
  images white. Details in references/engines.md.
- **Matter inside Phaser** is matter-js 0.20.0 (bit-identical to the npm package), but Phaser steps it
  through Matter's Runner: 0 steps on the first frame, steps lost while the 30 Hz smoothing settles, and
  (per its source) fewer steps when a frame runs past 33 ms of wall clock. For replays use `matter: { autoUpdate: false }`
  and `this.matter.world.step(1000 / 60)`.

- Barkley spiral waves: at the paper's resolution (N = 241, dt/eps = 1.11) explicit Euler on the reaction blows
  up within 400 steps; a semi-implicit reaction step (u taken implicitly below the threshold, 1 - u above) stays in
  [0, 1]. A kick just above b/a still dies because v rises with u (1.5x peaks at 0.149); 0.25 fires. Plane fronts run
  about 3% under the Nagumo formula sqrt(2/eps)(1/2 - b/a) (9.06 vs 9.33), and spiral wavelength is only 0.87 x
  period x plane speed. At h = 0.5 the diagonal front ran ahead (axis/diagonal 0.90); at h = 0.125 it was 0.99.

- Cahn-Hilliard: the semi-implicit Fourier step alone (A = 0) is fine at dt = 1 with kappa = 2 (its worst linear
  amplification is exactly 1) but blows up at dt = 5; with A = max f''/2 = 2 it stays bounded and the energy never
  rises. A big stabilised step still slows the physics: at t = 1000 a dt = 4 run lags dt = 1 by 7% in domain size.
  A plain log-log fit of L(t) over t = 300..3000 gives 0.27 (three seeds 0.26-0.29), not 1/3, while L^3 is linear in
  t to R^2 0.9994: fit L^3 - L0^3 = K t (as Zhu et al. do), not L ~ t^n. The mean is conserved, so a mixture outside
  the spinodal (|c| > sqrt(2/3)) just stays mixed: noise alone never nucleates droplets here.

- Swift-Hohenberg: transform psi afresh each step. Carrying the rfft2 half-spectrum from step to step lets the
  kx = 0 column drift off Hermitian symmetry; irfft2 hides that part, nothing damps it, and in the growing modes
  (e^{L dt} > 1) it overflowed within 3000 steps on a hexagon run that is perfectly steady when re-transformed. The
  amplitude-equation thresholds are leading order only: at g2 0.3 stripes already beat hexagons from eps 0.075, not
  4 g2^2/3 = 0.12 (ratio 0.62, 0.86, 0.96 at g2 0.3, 0.15, 0.075), and a perturbed hexagon seed at g2 0.3 stayed
  hexagonal even at eps 1.3, far past 16 g2^2/3 = 0.48 (one run; at g2 0.15 the seed turned to stripes at eps 0.4).

- Ripple tank: in 2D the leapfrog limit is r = c dt/h <= 1/sqrt(2), and r exactly 1/sqrt(2) is only marginal (the
  checkerboard mode grows linearly), so keep r <= 0.7: at 0.70 the field stayed at 4.7e-3, at 0.72 it reached 1e94
  within 600 steps. The grid is dispersive: short waves run slower and slower diagonally than along an axis (group
  speed 0.846 vs 0.948 at 5 cells per wavelength, r = 0.5), so use 10+ cells per wavelength for round ripples. A
  bare grid edge is a hard wall (reflects 85%); a 40-cell sponge still reflects 4.3% (-26 dB), 80 cells 0.5% (-45 dB).

- Manning friction: apply it semi-implicitly. On a 1 mm film the explicit update q - dt g n^2 q|q| / h^(7/3)
  reverses the flow 122-fold in one 0.5 s step; the implicit divide only slows it. On a slope the hydrostatic-
  reconstruction solver settles about 0.18 x (bed drop per cell / depth) too deep (3.2% at 100 cells, 0.4% at 800),
  so keep the drop per cell well under the depth. Forcing q in the first cell does not inject that discharge (2.0
  set, 1.98 carried); set the inflow as a ghost state or a flux. At coarse cells the first-order scheme's own damping
  can outweigh the bed's: in a 0.5 m-cell tank it took 1.95 of the 2.29 energy lost even with n = 0.1.
- Pendulum wave: the small-angle lengths only work for small swings. At 20 deg the period is 0.76% longer, and
  after a minute the fastest pendulum was a full half swing behind (off by 200% of its amplitude); lengths from
  the exact AGM period (all 1.52% shorter) realign to 0.00%. Even at 2 deg, small-angle lengths broke the
  mirror symmetry (theta at 12 s vs 48 s) by 2.9% of the amplitude. Sampled every 0.05 s the motion aliases into noise; strobe once per swing of the middle
  pendulum to see the slow wave, mirrored about the half cycle.
- Fireworks: air drag on a star is quadratic, not a per-frame damping factor. With quadratic drag a burst grows as
  ln(K v0 t + 1) / K, so stars lose 92% of their speed in 4 s and the cloud stops growing, then droops: after 3 s
  the top star was 20.6 m above the burst and the lowest 62.3 m below. Without drag a burst stays an exact sphere
  falling at -g t^2 / 2, which reads as fake. Rings come free: a sphere projected flat puts 43.6% of its stars
  outside 0.9 R. In a long exposure all stars overlap at the burst point, so ramp brightness up over the first
  fraction of a second or the centre burns out.
- Field lines: evenly spaced launch angles are wrong for 3D point charges. With +4q and -q the line separating
  the lines caught by -q leaves +4q at 60 deg (1 - cos theta = 2 x 1/4), not 45; even angles send 35% of the lines
  to -q instead of 25%. Use cos spacing (only exact on the axis plane of a two-charge system), or 2D line charges
  where even angles are right. A line aimed at a null point stops there (within a step); lines near a charge
  curve hard, so RK4 shows its fourth order only away from them (3.3 at r = 0.1, 3.9 at r = 0.3). Line density
  in a planar drawing of a 3D field falls as 1/r, not 1/r^2: the picture shows direction, not strength.
- Water caustics: shoot photons and you need millions; at 4096 rays the floor is 0.59 mean error against a
  4.2M-photon reference, while a 4096-vertex light mesh is 0.03 (17x better). Depth decides the look: contrast
  (std/mean) climbs 0.04 -> 1.7 from depth 0.1 to 6 for our sea, then falls to 0.44 at 40 as folds overlap, so set
  depth from n / ((n - 1) a k^2) of the waves you have. Past the focus the landed mesh folds over; take the absolute
  area or the brightness goes negative, and cap it, since a fold is infinitely bright on paper. A grid too coarse for
  the waves misses folds entirely: 8 vertices per wavelength showed none at 1.1 x the focal depth, 32 did. A slanted
  sun shifts the pattern by depth x tan(refracted angle) (1.188 measured, 1.192 predicted at 35 deg).
- 3D Voronoi fracture: a cap polygon must be ordered round its centre and face +n (outward), or volumes come out
  wrong in sign; dedupe the cut points first. The security-radius stop halves the cuts for small shards near the hit
  (34 vs 69) but barely helps big far ones (3244 vs 4830 cuts in total). Power (radical) cells can vanish: with 10 of
  70 seeds at radius 0.45, 39 of the small seeds lost their cell entirely, so check for empty cells before making
  rigid bodies. Impact-biased seeding spreads volumes enormously (median x2600 from near to far here).
- Voronoi fracture: half-plane clipping is only right when the shape is convex. A concave shape (an L, a wall with a
  window) clipped by a cell that crosses the notch comes back as one ring joined by a zero-width bridge, area still
  correct, so one rigid body is made from two separate parts (4 of 360 cells here). Split the shape into convex parts
  first and clip each part. Pure geometric fracture ignores how hard the hit was, so tie the seed count (and spread)
  to the impact energy yourself; the Houdini docs likewise leave it to painted scatter density.
- Swarmalators: the paper's radius formulas ((1+J)^(-1/2) sync disc, radius 1 async, R2 = Delta_J/(2 sqrt 3) ring)
  hold for the solvable linear-attraction variant (matched to 0.3-2% here); the paper's own unit-vector model gives
  an async disc of equal-spread radius 1.10, not 1. Compare radii as sqrt(2 mean r^2), since the outermost particle
  of a finite swarm sits about 5% inside the continuum edge. The active phase wave moves about 11x faster than the
  splintered one and needs ~200 time units to settle; at N 150 a 230-unit run costs about 15 s in numpy.
- Shallow water: discretising the ground slope as a plain centred source (-g h dz/dx) makes a lake at rest over a
  bump start flowing (0.04 m/s after 1 s here); hydrostatic reconstruction keeps it at 1e-15, dry island included.
  On a dry bed the computed wet edge trails the exact front by 11-13% of the run-out even at 800 cells, so a flood
  edge looks slow; the bulk is accurate (L1 0.2%). x-then-y sweeps leave a 0.75% diagonal asymmetry on a round drop
  while mirror symmetry stays exact; alternate the sweep order if a round splash must stay round.

## Where to look next
- references/integrators-and-constraints.md: integrators, PBD, springs, fixed step, determinism.
- references/fluids.md: Stable Fluids details and limits, PBF equations, SPH-lite, rendering.
- references/engines.md: matter-js vs Rapier vs cannon-es vs Oimo.js vs Ammo.js vs Box2D, with loops.
- references/sources.md: what each claim rests on.

## Verification status
`bash scripts/verify.sh` (run here, all passed; numbers from that run):
- Pendulum wave (2026-12-24): 10 checks in about 3 s: lengths 34.39 to 21.17 cm for 51 to 65 swings a minute,
  realignment at 60 s, alternating rows at 30 s, three groups by n mod 3 at 20 s, theta(12 s) = theta(48 s), AGM
  period equal to the RK4 period at 10 / 60 / 120 deg to 1e-6, 20 deg drift and its fix, energy drift 2.6e-9, the row
  matching cos(2 pi n t / T) at 4 s; picture viewed. Untested: damping, a real rig's string stretch, sound.
- Fireworks (2026-12-24): 10 checks in about 5 s: K equal to force over mass, burst radius and speed matching
  ln(K v0 t + 1) / K and v0 exp(-K r) to 1e-6, terminal speed 16.0016 m/s matching sqrt(g (1 - rho_a / rho) / K),
  shell apex 167.711 m equal to the drag closed form (vacuum 510 m), drag-free bursts spherical to 1e-12 m, drag
  making them droop (20.6 m up, 62.3 m down), Zohdi's 0.5 kg / 1e5 J blast reaching 138 m sideways where the paper
  reports about 110 m, energy falling every step, 0.436 of projected stars beyond 0.9 R, exposure adding up to
  stars x burn time; picture viewed. Untested: smoke, crossettes and comets, star burn-rate chemistry, real-time GPU.
- Field lines (2026-12-24): 10 checks in about 14 s: E = -grad V to 4e-9 (3D) and 1e-9 (2D), RK4 order 3.94,
  22/24 dipole lines end on -q (two wide loops leave a box of 6), separatrix 60.00 deg (3D) and 44.90 (2D) against 60
  and 45, a quarter of +4q's lines caught by -q with equal-flux seeding (even angles on a 3D field: 0.35), null
  points at 1/2 and 1/3, potential falling along all 24 lines, 6/6 magnetic loops closing (gap 0.0024), 0 crossings in
  276 pairs of lines; picture viewed. Untested: full 3D tracing and 3D seeding of non-axisymmetric charge sets,
  magnet and current-loop fields, adaptive step sizes, Jobard-Lefer even-spacing of lines.
- Water caustics (2026-12-23): 10 checks in about 9 s: Snell refraction to 4e-16 on 500 random rays, flat water
  uniform to 2e-16 and its 30 deg landing shift exact, floor flux conserved to 1e-15 (mesh and photons), focal depth
  of a crest 2.100 vs n / ((n - 1) a k^2) = 2.112, inverted triangles 0 before the focus and 16384 / 32768 at 1.1 /
  1.5 x, peak brightness 1.50 / 2.33 / 4.67 at 0.3 / 0.6 / 0.9 x, mesh 17x closer than photons, contrast rising
  then falling with depth, slanted-sun shift 1.188 vs 1.192; picture viewed. Untested: a WebGL / GLSL version with
  screen-space derivatives, chromatic dispersion, light absorption with depth, animated waves, shadows of objects.
- Manning friction (2026-12-23): 10 checks in about 27 s: supercritical normal depth 0.5771 m reached to 3.19 / 1.58
  / 0.79 / 0.39% at 100-800 cells (first order), Manning velocity 3.4521 vs 3.4657 m/s, MacDonald-type steady flow
  recovered to 0.24 / 0.12 / 0.06% L1, friction decay ODE matched to 0.00%, thin-film explicit reversal vs implicit
  slow-down, closed tank mass to 1e-14 with energy falling every step, lake at rest 2e-15 m/s with n 0.05, dam-break
  run-out 31.1 / 23.9 / 17.9 / 13.6 m for n 0 / 0.01 / 0.03 / 0.06, friction slope 0.00987 vs bed 0.01, the q-forced
  inflow carrying 1.98; picture viewed. Untested: 2D friction, rain and infiltration, Darcy-Weisbach/Chezy laws,
  hydraulic jumps with friction, well-balanced friction near dry fronts.
- 3D Voronoi fracture (2026-12-23): 10 checks in about 6 s: 70 shards whose volumes sum to the block's exactly, V - E
  + F = 2 and flat faces (4e-14) for all, 20000/20000 random points in exactly one shard, their nearest seed's, median
  volume 0.00032 near the hit vs 0.83 far, security radius 3244 vs 4830 cuts with identical volumes, shard inertia
  tensors summing to the box's by the parallel-axis rule (5e-16), power cells partitioning by power distance, rigid
  flight keeping volumes (7e-16) and reassembling exactly; picture viewed. Untested: shard collisions, glue and
  clusters, concave meshes (needs convex decomposition or clipping against a mesh), interior noise, curved walls.
- Voronoi fracture (2026-12-23): 10 checks in about 1.5 s: 52 shards whose areas sum to the slab's exactly, all
  convex, 20000/20000 random points in exactly one shard and it is their nearest seed's, median shard area 0.0044
  within 0.3 of the hit vs 0.5485 beyond 0.9, E 0.25/1/2.5 give 22/52/112 shards, parallel-axis sum of shard moments
  equals bh(b^2+h^2)/12 to 1e-15, rigid flight keeps areas and edges to 2e-16 and reassembles exactly, nearer shards
  fly faster (rank corr 0.99), the concave-L bridge found in 4 of 60 shatterings and fixed by a convex split; picture
  viewed. Untested: shard-vs-shard collisions (3D shards: see voronoi_fracture_3d.py), glue/clusters, interior noise.
- Swarmalators (2026-12-23): 10 checks in about 75 s (N 150): linear-kernel sync disc 0.9503 vs (1+J)^(-1/2) 0.9535 with
  phase coherence 1.0000, async disc 0.9967 vs 1 with S 0.007, phase-wave ring outer radius 1.0813 vs R2 1.1011 at J
  0.5 with S 0.994, paper's model async radius 1.0986, splintered S 0.991 vs active 0.778 with 11x the speed, centroid
  and mean phase drift 1e-17, Heun order 2.0, J 0.5 order switching on between K -0.9 (S 0.005) and -0.3 (0.880),
  same seed same swarm; picture viewed. Untested: 3D swarmalators, natural-frequency spread, noise, GPU.
- Shallow water (2026-12-22): 10 checks in about 9 s: Ritter dry-bed dam break L1 0.59% / 0.38% / 0.23% at
  200/400/800 cells with no negative depth, wet edge behind the exact 0.1% point by 13.4 / 12.9 / 11.3% of the
  run-out, Stoker wet-bed middle depth 2.5394 mm matched and MUSCL L1 0.06% vs 0.21% first order, lake at rest
  1e-15 m/s (naive source 0.04 m/s), dry island kept still, mass to 2e-16 and energy never rising, small waves at
  2.2075 vs sqrt(g h) 2.2147 m/s, our Stoker root meets both jump conditions, 2D drop mass 1e-16 and mirror-exact;
  picture viewed. Untested: (friction: see manning_friction.py) rain, HLLC, 2D unsplit schemes, GPU.
- Ripple tank (2026-12-22): 10 checks in about 20 s: standing modes in a box oscillate at the discrete dispersion
  frequency to 3e-14 (continuum value is 6% off for the (16,16) mode), r = 0.70 stable and 0.72 explodes, r = 1 in
  1D transports a pulse exactly (3e-16), staggered energy constant to 9e-16 over 2000 steps, double-slit maxima at
  sin(theta) -0.395, -0.204, 0, 0.207, 0.395 vs m lambda/d = 0, +-0.2, +-0.4, sponge reflection -26 dB (40 cells) and
  -45 dB (80), wavelength ratio 1.523 in a c = 1/1.5 medium, measured packet speed 0.8463 vs group velocity
  0.8464, point-source amplitude falls as r^-0.500; picture viewed. Untested: perfectly matched layer, variable
  depth (shallow-water) dispersion, nonlinear waves, GPU.
- Swift-Hohenberg (2026-12-22): 10 checks in about 60 s: growth rate eps - (1 - k^2)^2 to 1e-6 for 5 modes, Lyapunov
  functional never rises over 600 steps, labyrinth <|k|> 0.992 with skew 0.004, stripe amplitude 2 sqrt(eps/3)
  (0.1633, 0.2582, 0.3651 at eps 0.02, 0.05, 0.1), hexagon amplitude (g2 + sqrt(g2^2 + 15 eps))/15 within 1.1%
  (0.0623 vs 0.0616, 0.0815 vs 0.0811), spots from noise with skew 0.77, bistable stripes and hexagons at eps 0.25,
  carried half-spectrum overflows, stripe threshold tending to 4 g2^2/3, hexagons kept at eps -0.004 below onset and
  lost at -0.01; picture viewed. Untested: Eckhaus and zigzag limits, localised patches, 3D, GPU.
- Cahn-Hilliard (2026-12-22): 10 checks in about 80 s: linear growth rate k^2(2 - kappa k^2) within 0.7% for 5 modes
  (signs right on both sides of sqrt(2/kappa)), early structure-factor peak at k = 0.688 vs 1/sqrt(kappa) = 0.707,
  1D interface = sqrt(2) tanh(x/sqrt(kappa)) to 3.9e-6, mean drift 4e-17, energy never rises over 216 samples,
  domains at +-sqrt(2) (median 1.403), coarsening exponent 0.27 with L^3 linear in t, dt = 5 needs the stabiliser,
  mean 0.6 separates while 0.9 decays to variance 1e-8; picture viewed. Untested: variable (interface) mobility and
  its t^(1/4) law, 3D, thermal noise (Cahn-Hook-Cook), GPU.
- Barkley spiral waves (2026-12-21): 10 checks in about 20 s: threshold behaviour, front speed converging 8.99 /
  9.04 / 9.06 at h = 0.04 / 0.02 / 0.01, explicit vs semi-implicit stability and the h^2/4 diffusion limit, one
  phase singularity at t = 30, rotation period 2.344 (spread 0.44% over 8 turns), wavelength 18.5, delta trick skips
  74% of points (paper: over 70%) with 0.009 max change, grid anisotropy shrinking with h, fields in range; the
  three-frame picture viewed. Untested: meandering tips, 3D scroll waves, the paper's exact rational step, GPU.
- Magnetic pendulum (2026-12-19): rest points |force| 1.4e-15 and stable (largest real part -0.100), energy
  drift 1.6e-9 without friction, energy falls by a |v|^2 dt to 3.6e-7 with it, RK4 order 4.02, all 14400
  starts settle (slowest 40.7 s), basin shares 0.343 / 0.329 / 0.329, 120-degree and mirror symmetry on
  3000/3000 starts, the stopping rule matches running to 120 s on 400/400, uncertainty exponent 0.870
  (boundary dimension 1.13, our measurement), third basin found on 79/80 boundary segments within 8 zooms.
- Double pendulum (2026-12-19): rod kinetic energy formula vs integrating the rods 4.5e-8, energy drift
  4.5e-8 over 20 s, RK4 order 4.00, time reversal 6e-9, exact mirror symmetry, normal modes 2.680 and
  7.189 rad/s found in the spectrum, 1e-9 twins grow 1.8e10 vs 8.3, Lyapunov 1.36 vs 0.076 per s, no flips
  in the 3179 starts with 3 cos t1 + cos t2 > 2, 99% flip where it is below 0, flip map point-symmetric.
- Integrators: pendulum dt 0.05, 200 s: |dE|/E0 Euler 3.2e1, symplectic Euler 6.7e-2, Verlet 4.7e-3,
  RK4 4.3e-4; Kepler e = 0.6, 20 orbits: Euler 0.85, Verlet 7.4e-4, RK4 4.9e-7.
- Fixed step: 60 Hz, 144 Hz and jittery render clocks give bit-identical final state; dt = frame
  time gives three different results.
- Springs: critical spring within 1e-3 of target after 1.0 s (half-life 0.15 s), zero overshoot,
  60 fps vs 8 fps agree to 4e-16; naive Euler at 8 fps diverges.
- Rope: stick error 0.17 % mean, 1.1 % worst frame, no obstacle penetration.
- Cloth: mean strain 3.25 / 1.90 / 0.84 / 0.51 % for 1 / 2 / 4 / 8 iterations (4 substeps).
- Soft bodies: at rest (max speed 4.2 px/s), pressure blob area 0.94 of rest, jelly mean strain 0.85 %.
- Particles: terminal velocity g/k matched to 7e-10. n-body: leapfrog |dE/E| 5e-7, |dL/L| 2e-15
  (Euler 9e-2, 1e-2). Elastic disks: |dKE|/KE 1.5e-16, KS distance to Boltzmann 0.025.
- Stable fluids: divergence after FFT projection 2e-14 of before; Stam-style iteration on the same
  field: 0.92 (20 iters), 0.65 (200 iters).
- PBF: compression error 3.9 % → 2.1 % → 1.1 % (0 / 4 / 16 iterations), all particles in the box.
- matter-js 0.20.0: 43 bodies at rest (max speed 1e-5 px/step), two runs bit-identical.
- Phaser 4.3.0 + jsdom 31.3 (2026-12-15): Arcade free fall matches the closed form to 1e-9 after 45 steps;
  `CanvasRenderer` in use, corner pixel = background, the pixel at a settled ball's body centre = its fill;
  100 of 100 balls in the bins after 4200 steps, spread over 9 bins, mean bin 6.43 (drop point 6);
  a HEADLESS rerun with the same seed gives identical positions for every ball; negative control without
  the peg collider: the first 20 balls all enter bin 6 (on the board: 8 different bins). Frame inspected visually.
- Phaser 4.3.0 WebGLRenderer on headless-gl 8.1.6 under xvfb (2026-12-16, `phaser_webgl.mjs`): 60 Arcade
  balls after 240 steps bit-identical under WEBGL and CANVAS; 98.48 % of pixels within 8 levels (mean diff
  1.68), background and all 60 ball centres equal; tint 0xff4060 reads 255,64,96 in WebGL and white in Canvas;
  second WebGL run byte-identical; Pixelate(6) camera filter turns 555/555 edge cells into single colours with
  the mean colour within 0.3 levels. Frame inspected visually.
- Matter inside Phaser 4.3.0 (2026-12-16, `phaser_matter.mjs`): 120 steps bit-identical to matter-js
  0.20.0; steps per frame 0 then 1 at 60 Hz, 120 in 2 s at 144 Hz (never 2 per frame), 115 in 2 s at 30 Hz
  (2 per frame from frame 8); `autoUpdate: false` + `world.step` gives exactly one step per call; wrecking
  ball knocks 13/15 boxes > 20 px, 12 rotate > 0.3 rad, rope error 1.7e-14; game objects track bodies
  exactly; CANVAS and HEADLESS bodies identical. Frame inspected visually.
- Oimo.js 1.0.9 and Ammo.js (ammojs-typed 1.1.0), added 2026-12-15 (`rigid3d_oimo_ammo.mjs`): free fall
  in both is semi-implicit Euler (y = y0 - g·dt²·n(n+1)/2 to 1e-14 in Oimo, 7e-6 in Ammo's floats; explicit
  Euler off by 0.08 m); bounce peaks fit sqrt(product) restitution (Oimo) and product (Ammo); 5-box stacks
  stay up; 12 dominoes 0.6 m apart all fall in both, spaced 1.3 m only the first falls; second runs identical.
- Rapier 0.21.0 (`@dimforge/rapier3d-compat`) and cannon-es 0.20.0, added 2026-12-16
  (`rigid3d_rapier_cannon.mjs`): Rapier free fall fits 4-substep semi-implicit Euler to 2e-5 m (1 substep
  when numSolverIterations = 1), cannon-es fits 1-step semi-implicit Euler to 1e-14; bounce peaks for pairs
  with equal product or equal mean show Average (Rapier) and product (cannon-es); Rapier with Multiply
  bounces to 0.195 (e^2 0.203); cannon's default damping matches v <- 0.99^dt v then gravity; Rapier 12/12
  dominoes, cannon-es 1/12; 1.3 m control: only the first falls in both; second runs identical.
- box2d-wasm 7.0.0 (Box2D 2.4.1) and Planck.js 1.5.1, added 2026-12-16 (`rigid2d_box2d_planck.mjs`):
  both follow semi-implicit Euler (Planck to 1e-14, Box2D's floats to 7e-6; the two differ by 6.5e-6 m);
  bounce peaks for four pairs fit only the max rule, height max(e)^2 within 0.004; with e 0.9 a 0.82 m/s
  impact leaves at 0, a 1.96 m/s one at 0.900, and the slow one at 0.900 once the threshold is 0.5 m/s;
  300 m/s becomes exactly 2 m per step and 120 m/s (60 m/s untouched); skin 15 mm box, 5 mm circle;
  12/12 dominoes in both, 1.3 m control only the first; second runs identical.
- Every PNG passes `scripts/check_image.py`; springs and matter_stack re-render pixel-identical.

**Not tested:** Box2D v3 (only 2.4.1 runs here), joints in any engine, Rapier and cannon-es character controllers and the Rapier deterministic build, Ammo.js soft bodies, vehicles and the WASM build (reference notes and snippets only;
not installed here); real-time browser playback of any example; performance beyond the sizes shown;
Phaser's WebGL renderer in a real browser (only headless-gl WebGL 1 here), Matter inside Phaser under real browser frame timing, input, audio and asset loading from files.
