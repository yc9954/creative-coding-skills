# Sources (opened while writing this skill)
- https://edelkas.github.io/n/files/bib/jakobsen.pdf — Thomas Jakobsen, "Advanced Character Physics": Verlet with implicit velocity, iterative constraint relaxation, stick constraints, sqrt approximation, collision by projection, cloth, rigid bodies from particles.
- https://research.autodesk.com/app/uploads/2023/03/realtime-fluid-dynamics-for.pdf_recpiqfORriEwf7FN.pdf — Jos Stam, "Real-Time Fluid Dynamics for Games" (GDC 2003): dens_step / vel_step, implicit diffuse, semi-Lagrangian advect, project, set_bnd.
- https://www.research.autodesk.com/publications/real-time-fluid-dynamics-for-games/ — publication page for the paper above (abstract, PDF link).
- https://phys-sim-book.github.io/lec32.4-position_based_fluids.html — position-based fluids: density constraint, lambda, Spiky gradient, CFM relaxation, artificial pressure s_corr.
- https://theorangeduck.com/page/spring-roll-call — "Spring-Roll-Call" on theorangeduck.com: damping ratio, critical damping, half-life parameterization, exact spring-damper code, why not Euler.
- https://theorangeduck.com/page/fitting-code-driven-displacement — same author: critically damped spring formulas (x, v, a) and Python `critical_spring_damper`.
- https://gafferongames.com/post/fix_your_timestep/ — Glenn Fiedler: accumulator loop, interpolation alpha, spiral of death, clamping frame time.
- https://brm.io/matter-js/docs/classes/Engine.html — matter-js Engine.create options and defaults (iterations, sleeping, gravity scale 0.001) and Engine.update(engine, delta = 16.666).
- https://github.com/liabru/matter-js — matter-js feature list, npm install, runs in Node and browsers.
- https://rapier.rs/docs/user_guides/rust/getting_started_js/ — Rapier JS packages (rapier2d/3d, -compat with embedded WASM), async init, world/body/collider/step code.
- https://pmndrs.github.io/cannon-es/docs — cannon-es: SI units, World, fixedStep / step, supported shapes and collision matrix.
- https://github.com/lo-th/Oimo.js — Oimo.js: OimoPhysics port, shapes, joints, docs in progress, newer worker version.
- https://github.com/kripken/ammo.js — ammo.js: Bullet via Emscripten, API conventions, ammo.idl, soft-body demos.
- https://box2d.org/documentation — Box2D v3 units (MKS, 0.1–10 m moving objects, no pixels), continuous collision.
- https://docs.rs/crate/box2d_sys/0.2.1/source/box2d/docs/simulation.md — Box2D simulation doc (mirror of the official docs/simulation.md): 60 Hz step, no larger than 1/30 s, 4 sub-steps recommended, fixed time step.
- https://www.npmjs.com/package/box2d-wasm — box2d-wasm wraps Box2D v2.4.1 as WebAssembly.
- https://github.com/terkelg/awesome-creative-coding — list that names Oimo.js and Ammo.js among creative-coding physics libraries.
- Local: npm package matter-js@0.20.0 run headless in Node 22 (examples/matter_stack.mjs).
- Local: npm package phaser@4.3.0 (MIT): README.md, LICENSE.md, src/core/CreateRenderer.js (HEADLESS returns before any renderer), src/core/Game.js (`step`, `headlessStep`), src/physics/arcade/World.js (`update`, fixed `fps` accumulator), src/device/Features.js (`Features.canvas` test), and its bundled skills/physics-arcade/SKILL.md (Phaser 4 Arcade API: groups, colliders, `setCircle`, static bodies).
- Local: phaser@4.3.0 src/device/Features.js (`testWebGL` needs `window.WebGLRenderingContext` and a context),
  src/renderer/webgl/WebGLRenderer.js (`getContext('webgl', contextCreation)`, `setExtensions`: VAO and
  instancing extensions mapped only when `gl instanceof WebGLRenderingContext`), src/gameobjects/components/FilterList.js
  and src/filters/Pixelate.js (`addPixelate(amount)`, cell size 2 + amount); npm package gl@8.1.6 (headless-gl,
  supported extensions listed from a live context).
- Local: phaser@4.3.0 src/physics/matter-js/World.js (`update` runs the Runner loop, `step(delta)`,
  `autoUpdate`, `runner.fps`), lib/core/Runner.js (buffer margin 1.5, smoothing bounds 0.1-0.9, snapping,
  `maxFrameTime` 1000/30), lib/core/Matter.js (version 0.20.0); matter-js@0.20.0 package for the reference runs.
- Local: npm package jsdom@31.3.0 README, "Canvas support" (uses `@napi-rs/canvas` 1.x as its canvas and image backend).

## Oimo.js and Ammo.js run (2026-12-15)
- https://github.com/lo-th/Oimo.js — README: `new OIMO.World({timestep, iterations, broadphase, worldscale, random, info, gravity})`, `world.add({type, size, pos, rot (degrees), move, density, friction, restitution})`, `world.step()`, `getPosition`/`getQuaternion`, SI units 0.1–10 m, MIT.
- https://gitee.com/mirrors_kripken/ammo.js — a mirror of the ammo.js README: zlib licence, `new Ammo.btVector3(...)`, `get_m_*`/`set_m_*`, only classes in ammo.idl are bound, 16 MB default heap, examples/hello_world.js.
- Local: npm packages oimo@1.0.9 (MIT, build/oimo.js) and ammojs-typed@1.1.0 (MIT wrapper; its Readme.md: the default export is an init function, `await Ammo()` returns the API) run in Node 22. Integrator, restitution rule, stack drift and penetration were measured with examples/rigid3d_oimo_ammo.mjs, not taken from a page.

## Magnetic pendulum (2026-12-19)
- https://arxiv.org/pdf/2504.01580 — Wagemakers et al., "Basins of Attraction: A Dynamical Zoo", Sec. III.G: the
  equation x'' = -w^2 x - a x' - sum (x - x_i)/D_i^3 with D_i = sqrt(|x - x_i|^2 + d^2), Fig. 7 parameters a = 0.2,
  w = 0.5, d = 0.3, magnets at (1, 0) and (-1/2, +-sqrt(3)/2), "doubly transient chaos", a slim fractal boundary
  that is not self-similar at all scales, and the uncertainty-exponent method (first 100000 characters read; the
  MIT companion code was not opened; nothing copied).
- https://math.hmc.edu/~dyong/math164/2006/win/finalreport.pdf — HMC Math 164 report: the same model with spring
  and friction coefficients C and R, d = 0.2, magnets on a circle of radius 2, release from rest, integrate to
  t = 100 and colour by the nearest magnet.
- https://gauss.math.yale.edu/public_html/People/frame/Fractals/Labs/MagPendulumLab/MagPendBackground.html — Yale
  fractal geometry lab: three magnets on an equilateral triangle, basins with fractal boundaries and the Wada
  property.

## Double pendulum (2026-12-19)
- https://en.wikipedia.org/wiki/Double_pendulum — two identical compound pendulums (uniform rods, I = m l^2/12),
  angles from the vertical, only numerical solutions (Runge-Kutta), chaos and Lyapunov exponents, the time-to-flip
  map over -3.14 .. 3.14 from rest with an energetically forbidden white region. The page's equations did not
  render; the Lagrangian, equations of motion, normal modes and the no-flip bound in examples/double_pendulum.py
  are our derivation, checked by energy conservation.

## Rapier and cannon-es run (2026-12-16)
- https://rapier.rs/docs/user_guides/javascript/colliders — restitution and friction combine rules (default Average; `setRestitutionCombineRule`), default density 1, friction 0.5 in the example.
- https://rapier.rs/javascript2d/enums/CoefficientCombineRule.html — enum members Average, Min, Multiply, Max.
- https://pmndrs.github.io/cannon-es/docs — `world.fixedStep()` vs `world.step(dt, timeSinceLast)`.
- Local: npm packages @dimforge/rapier3d-compat@0.21.0 (Apache-2.0; README: -compat embeds the WASM, main build is locally but not cross-platform deterministic, a -deterministic build exists) and cannon-es@0.20.0 (MIT; dist/cannon-es.cjs.js read for `World.step` without timeSinceLastCalled = one internal step, damping `pow(1 - linearDamping, dt)` before integration, solver iterations 10, material restitution and friction multiplied) run in Node 22.

## Box2D and Planck.js run (2026-12-16)
- https://lusito.github.io/box2d.ts/core/hello.html — Box2D v2.4 hello world (TypeScript port docs): 1/60 s step, 8 velocity / 3 position iterations suggested, metres-kilograms-seconds.
- https://unpkg.com/planck@1.5.1/docs/pages/world/simulation.md — Planck `world.step(timeStep, velocityIterations, positionIterations)`, fixed 1/60 s, 8 and 3 suggested.
- https://app.unpkg.com/planck@1.4.2/files/docs/pages/fixture.md — friction mixed by geometric mean, restitution by max, inelastic below `Settings.velocityThreshold`.
- Local: npm box2d-wasm@7.0.0 (Zlib, links MIT Box2D; README: Box2D v2.4.1, Box2D.d.ts read for `restitutionThreshold`) and planck@1.5.1 (MIT; dist/planck.js read for mixFriction, mixRestitution, `velocityThreshold` 1, `maxTranslation` 2) run in Node 22.
- Gomila, Colet, San Miguel, Oppo, "Inhomogeneous frozen states in the Swift-Hohenberg equation: hexagonal
  patterns vs. localized structures" (https://arxiv.org/pdf/cond-mat/0306535), read through a summarising fetch: the
  equation psi_t = eps psi - (xi0^2/4k0^2)(lap + k0^2)^2 psi + g2 psi^2 - psi^3, hexagon amplitude
  (g2 + sqrt(g2^2 + 15 eps))/15 existing from eps = -g2^2/15, hexagons stable up to 16 g2^2/3 and stripes from
  4 g2^2/3 (leading order), a pseudospectral method. Our runs use k0 = 1, xi0 = 2; code is our own.
- M. C. Cross's pattern demos (https://www.its.caltech.edu/~mcc/Patterns/Demo4_1.html, Demo4_2.html and
  https://www.its.caltech.edu/~mcc/BNU/HTML/Demo8_4.html): g1 = 0 gives stripes, g1 != 0 hexagons and breaks
  psi -> -psi; square of side 32 on a 32x32 mesh, noise of +-0.00005. No code used.
- Zhu, Chen, Shen and Tikare 1999, "Coarsening kinetics from a variable-mobility Cahn-Hilliard equation: application
  of a semi-implicit Fourier spectral method", Phys. Rev. E 60, 3564 (PDF at
  https://personal.ems.psu.edu/~chen/publications/JZZhu1999PRE_variablemobility.pdf): scaled equation
  c_t = lap(-2c + c^3 - kappa lap c), first-order semi-implicit update (1 + dt kappa k^4) c_new = c - dt k^2 [f'(c)],
  dt = 1 on 1024^2 with noise in [-0.1, 0.1], R^3 - R0^3 = K t with exponent 0.333 (bulk) and 0.247 (interface
  mobility). Read through a summarising fetch; the variable-mobility scheme came out garbled, so it is not used.
- Li, Qiao and Tang, "Characterizing the stabilization size for semi-implicit Fourier-spectral method to phase field
  equations" (https://arxiv.org/pdf/1410.7541): the stabiliser A lap(u_new - u) and energy decay for large enough A
  independent of the time step; earlier analyses tied A to a Lipschitz bound on the nonlinearity. Code is our own.
- Barkley 1991, "A model for fast computer simulation of waves in excitable media", Physica D 49, 61-70 (course PDF at
  https://moodle.uni-saarland.de/pluginfile.php/784115/mod_page/content/37/BAR91.pdf): equations with v not diffusing,
  u_th = (v + b)/a; plates Ia/Ic parameters (a 0.3, b 0.01, 1/eps 200, L 40, N 81/241); dt = h^2/5; five-point
  Laplacian; the delta boundary layer where u is set to 0 and v decays; over 70% of Plate Ic skipped; dt/eps about 1
  as the accuracy limit; coarse grids slow waves along diagonals. Formulas used, our own semi-implicit step.

## Ripple tank (2026-12-22)
- G. Strang, "5.3 The Wave Equation and Staggered Leapfrog", MIT 18.086 notes
  (https://math.mit.edu/classes/18.086/2006/am53.pdf): leapfrog for u_tt = c^2 u_xx, CFL condition r <= 1, growth
  equation G^2 - 2aG + 1 = 0 with |G| = 1 when stable, r = 1 exact in 1D, 2D condition (dt/dx)^2 + (dt/dy)^2 <= 1/c^2,
  conserved discrete energy. The dispersion relation sin(w dt/2) = r sqrt(sin^2(kx h/2) + sin^2(ky h/2)) used in our
  checks is derived from that growth equation, not quoted. Code is our own.

## Shallow water (2026-12-22)
- Delestre et al., "SWASHES: a compilation of Shallow Water Analytic Solutions for Hydraulic and Environmental
  Studies" (https://arxiv.org/pdf/1110.0288), read through a summarising fetch: the 1D equations with the -g h z_x
  source, Ritter's dry-bed solution (x_A = x0 - t sqrt(g h_l), x_B = x0 + 2 t sqrt(g h_l), parabolic depth),
  Stoker's wet-bed wave positions and depths (its c_m equation came out garbled; we solve the jump conditions for
  h_m ourselves), lake at rest h + z = const, hydrostatic reconstruction for well-balancing and positivity, MUSCL
  with HLL. The HLL and hydrostatic-reconstruction formulas in the code are written from the standard forms, not
  copied from a source opened here. Code is our own.

## Swarmalators (2026-12-23)
- K. O'Keeffe, H. Hong and S. Strogatz, "Oscillators that sync and swarm", Nature Communications 8 (2017),
  https://arxiv.org/pdf/1701.05670 (read through a summarising fetch): the model with A = B = 1, the five states
  with example (J, K) values, S+- order parameters, the linear-kernel radii (1 + J)^(-1/2) and 1, the phase-wave
  annulus with R2 = Delta_J/(2 sqrt 3) and small-J estimates R1 ~ J/3, R2 ~ 1 + J/6, K_c ~ -1.2 J with -0.53 seen at
  J = 0.5, simulation settings (N 1000, dt 0.1, Heun). The R1 formula came out garbled and is not used. Code is our
  own.

## Voronoi fracture (2026-12-23)
- SideFX, Houdini documentation, "Voronoi fracture" (dynamics), https://www.sidefx.com/docs/houdini/dyno/voronoifracture.html
  (read through a summarising fetch): each point is the centre of one convex piece, point placement sets the piece
  shapes (dense points give small pieces), density painted for Scatter, cluster attribute fusing pieces, flat
  interior faces unless interior detail is turned on, noise ramp keeping edges matched.
- RWTH Aachen animation group, adaptive brittle fracture paper (SCA 2014; authors and title not checked here),
  https://animation.rwth-aachen.de/media/papers/2014-SCA-AdaptiveBrittleFracture.pdf (summarising fetch): critique
  of purely geometric fracture that the impact's magnitude does not affect shard geometry; Voronoi-based models
  guided by deformation cited as prior work. Used only for that point; their stress-based method is not implemented.
- Wikipedia, "Sutherland-Hodgman algorithm", https://en.wikipedia.org/wiki/Sutherland%E2%80%93Hodgman_algorithm
  (summarising fetch): clipping one infinite edge at a time, the four inside/outside cases, clip region must be
  convex, a concave subject can come back with coincident overlapping edges. Code is our own.

## 3D Voronoi fracture (2026-12-23)
- Lawrence Berkeley Lab, "Voro++: a general overview", https://math.lbl.gov/voro++/about.html (summarising fetch):
  each cell computed independently, starting from a box and repeatedly cut by the perpendicular bisector planes to
  neighbouring particles; cells give volume, centroid and face counts; tolerance for degenerate vertices; walls
  approximated by planes; the radical tessellation weighting boundaries by particle radii. The page does not say how
  Voro++ picks which neighbours to test; the twice-the-farthest-corner stop used here is our own reasoning. No Voro++
  code used. Seeding by impact follows the Houdini page listed under Voronoi fracture above.

## Manning friction (2026-12-23)
- O. Delestre et al., SWASHES (arXiv 1110.0288), https://arxiv.org/pdf/1110.0288 (summarising fetch, re-read for
  friction): Manning-Strickler S_f = n^2 Q|Q| / h^(10/3) and Darcy-Weisbach / Chezy forms, the MacDonald-type steady
  solutions built by choosing h(x) and discharge and deriving the ground from z_x = (q^2/(g h^3) - 1) h_x - S_f,
  their channel parameters (q = 2, n = 0.033 etc.), the advice to compute the ground on a finer step than the code's.
  The normal-depth and Manning-velocity formulas follow from S_f = S0 (our algebra); the semi-implicit friction
  update is our own choice (SWASHES does not prescribe one). Our MacDonald case uses our own depth profile.

## Water caustics (2026-12-23)
- Evan Wallace, "Rendering Realtime Caustics in WebGL" (Medium),
  https://medium.com/@evanwallace/rendering-realtime-caustics-in-webgl-2a99a29a0b2c (summarising fetch): the light
  mesh as an approximate wavefront, one ray per vertex refracted through the water and intersected with the ground,
  brightness proportional to original area / final area, areas from fragment-shader screen-space derivatives because
  WebGL has no geometry shader, limited to roughly planar water. No code copied.
- Kragen Javier Sitaker, "Caustic simulation" (2018 note), https://dercuano.github.io/notes/caustic-simulation.html
  (summarising fetch): landing point as a continuous function of the surface point, brightness from the product of its
  derivatives (spot size), infinite brightness where the beam converges to a line or point, a grid of traced rays
  whose cell areas give brightness and which can fold over itself. No licence shown; no code copied.
  The focal depth n / ((n - 1) a k^2) and the small-slope refraction are our own algebra.

## Field lines (2026-12-24)
- Wikipedia, "Field line", https://en.wikipedia.org/wiki/Field_line (summarising fetch; CC BY-SA text, no code):
  a field line as an integral curve stepped along F/|F|, line density proportional to field strength only when each
  line carries the same flux, lines starting on positive and ending on negative charges with their number
  proportional to the charge, lines ending at null points, closed loops for divergence-free fields, the warning that a
  planar drawing of a 3D field gets the density wrong, and that a finite set of lines is a drafter's choice.
  The cos-theta seeding, the separatrix angle 1 - cos theta = 2 q2 / q1 and its 2D analogue are our own algebra.

## Fireworks (2026-12-24)
- T. I. Zohdi, "On firework blasts and qualitative parameter dependency", Proc. R. Soc. A 472 (2016) 20150720,
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4786048 (summarising fetch): quadratic drag F = 1/2 rho_a C_D A |v| v with
  a piecewise C_D in the Reynolds number, terminal velocity with buoyancy, the drag-only radial solution
  v0 exp(-K (r - r0)) and r0 + ln(K t v0 + 1) / K with K = 3 C_D rho_a / (8 rho R), a 0.5 kg / 1e5 J / 1000-fragment
  example with a blast radius of about 110 m. No code copied; the ascent closed form and the rendering are our own.

## Pendulum wave (2026-12-24)
- Harvard Natural Sciences Lecture Demonstrations, "Pendulum Waves",
  https://sciencedemonstrations.fas.harvard.edu/presentations/pendulum-waves (summarising fetch): 15 uncoupled
  pendulums, a 60 s cycle, 51 to 65 swings per cycle, travelling and standing waves, beating, the two rows at 30 s,
  spatial aliasing (Flaten and Parendo), Ernst Mach's design.
- Wikipedia, "Pendulum (mechanics)", https://en.wikipedia.org/wiki/Pendulum_(mechanics) (summarising fetch): the
  large-amplitude period through the complete elliptic integral K and the faster arithmetic-geometric-mean form;
  the rendered formulas did not come through, so we checked T = 2 pi sqrt(L/g) / AGM(1, cos(theta0/2)) against our
  own RK4 integration (agreement to 1e-6). No code copied.
