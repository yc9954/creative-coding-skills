# Particles, boids, DLA, differential growth, space colonization, L-systems

## Particle systems and forces (The Nature of Code)
- State per particle: position, velocity, acceleration (+ age/lifespan, mass). Each frame:
  `vel += acc; vel = limit(vel, maxSpeed); pos += vel; acc = 0`.
- Forces add into `acc` (divide by mass): gravity, drag `-c * |v| * v`, springs `-k * (len - rest)`,
  attraction `G m1 m2 / d^2` (clamp d to avoid explosions), noise/flow-field forces.
- **Reynolds steering**: `steer = desired - velocity`, `limit(steer, maxForce)`; `desired` points at the
  goal with magnitude `maxSpeed`. Arrive = scale desired speed down inside a slowing radius.
- Pitfall: explicit Euler with big forces explodes -- clamp forces/speeds or substep.

## Boids / flocking (Reynolds 1987)
Three steering behaviours on neighbours within a radius:
- **separation** (steer away, weighted by 1/d), **alignment** (match mean velocity),
  **cohesion** (seek centre of mass). Weights ~1.5 / 1.0 / 1.0 are a common start; separation radius
  smaller than neighbour radius (e.g. 18 vs 55 px).
- Add a boundary behaviour (wrap, soft walls, or a weak "leash" toward the centre: walls alone make
  flocks pile into edges -- seen while building `examples/boids.py`).
- O(n^2) neighbour search is fine below ~1-2k boids; above that use a uniform grid / bin lattice.
- Render trails coloured by heading; add a little wander noise so the flock does not lock rigidly.

## Physarum transport networks (Jeff Jones's multi-agent model)
Agents walk on a trail map that diffuses and decays; each one follows the trail it and the others laid.
- Per agent: three sensors at -SA, 0, +SA, SO pixels ahead. If F is strongest go straight; if FL or FR is
  strongest turn that way by RA; if F is weakest (or tied) turn by +-RA at random.
- Move SS (1 px) forward only if the target cell is empty, then deposit (5 in the paper). If the cell is
  taken, stay, deposit nothing and pick a random heading. Then diffuse the map with a 3x3 mean and decay.
- Values in arXiv:0901.4556: 2000 agents on 200 x 200, SA 30 deg, RA 45 deg, SO 9 px, SS 1 px, deposit 5.
  The paper adds a 0.05 chance per step of a random new heading to damp surging (`p_cd` in the example).
- RA/SA sets the mesh: measured here, holes after 800 steps fall 18 -> 16 -> 13 as RA/SA goes 0.5 -> 1 -> 2.
- Food: add stimulus to the map each step at the source; Jones drops it to 1% while agents cover it, which
  stops a source from swallowing the whole population. The network then routes through the sources.
- Agent density matters as much as the angles: a few hundred agents on 200 x 200 leave broken strands, a
  few thousand give a closed mesh. On a GPU each agent is one thread and the map is a ping-pong texture.

## Random walks, Lévy flights and Wilson's maze

- The Nature of Code, ch. 0: a random walk is a path of random steps; bias the choices, draw Gaussian
  step sizes, or use accept-reject (draw x and r, keep x when r < f(x) / max f) so longer steps are rarer.
  Accept-reject for f(x) = x^2 kept 1/3 of the tries and matched the density 3x^2 (our measurement).
- Brownian: mean square distance = n (lattice) or 2 sigma^2 n (Gaussian); median distance grew as
  n^0.492 (our measurement).
- Lévy flight (Wikipedia): isotropic directions, heavy-tailed (Pareto) step lengths; variance infinite
  for alpha < 2. With P(U > u) = u^-alpha the median distance grew as n^0.661 for alpha = 1.5 (1/alpha =
  0.667), and for the same path length it visited 1.3x as many distinct cells as a Brownian walk (our
  measurements; the page's foraging studies describe predators switching to Lévy-like moves).
- Loop-erased random walk (Wikipedia): erase loops in the order they were made; the result is
  self-avoiding, and in 2D its length grows like distance^(5/4) (measured exponent 1.261 over radii 8-64).
- Wilson's algorithm: start a tree with one cell; from each cell not yet in the tree, run a loop-erased
  walk until it hits the tree and add that path. The tree is uniform over all spanning trees, whatever the
  root and the order: on a 3 x 3 grid all 192 trees (Kirchhoff's count) came up equally often in 48000
  draws (chi-square 191 for 191 degrees of freedom). As a maze it has 28% dead-end cells against 10% for
  a recursive-backtracker maze (our measurement).
- Example: `examples/random_walks.py` (`--maze maze.png --size 60`, `--selftest`).

## Self-avoiding walks (pivot algorithm, growing walks)

- A self-avoiding walk (SAW) on a lattice never visits a site twice. There is no formula for the number
  c_n of n-step SAWs (Wikipedia "Self-avoiding walk"); counting them all by depth-first search gives
  1, 4, 12, 36, 100, 284, 780, 2172, 5916, 16268, 44100 for n = 0..10 on the square lattice (c_4 = 100 is on
  the page; the rest are our count). Each step multiplies the count by about 2.7 (sqrt(c_10 / c_8) = 2.730,
  our measurement), the connective constant; on the honeycomb lattice it is exactly sqrt(2 + sqrt 2).
- Growing walk: step to a random free neighbour until none is free. On the square lattice it is trapped
  after about 71 steps (page; we measured 69.6 +- 0.8 over 4000 walks). The shortest trap is the page's move
  list up, right, right, down, down, left, up: seven moves, though the page calls it six steps. It is not a
  uniform sample of SAWs: a straight 4-step growing walk has probability 1/27 (measured 0.036; the page
  writes 1/81), against 4 of 100 = 0.04 for uniform SAWs.
- Pivot algorithm: pick a site, apply one of the 7 non-identity lattice symmetries (rotations and
  reflections) to the part after it, keep the new walk only if it still avoids itself. The proposal is
  symmetric, so the chain samples n-step SAWs uniformly (chi-square 81.5 on 99 degrees of freedom over
  the 100 four-step walks, every 5th state; our measurement). Start from a straight line and run 2n to 20n
  attempts.
- Size: SAWs spread like n^(3/4) in 2D (the page gives the 3/4 power for the radius of gyration; fractal
  dimension 4/3); fitted 0.758 from pivot samples at n = 50..400, against 1/2 for a random walk. A 400-step
  SAW has a mean squared radius of gyration about 9x a random walk's.
- Example: `examples/self_avoiding.py` (`--single saw.png --steps 4000`, `--selftest`).

## Evolutionary art (genetic algorithms, Sims expressions)

- Genetic algorithm (The Nature of Code ch. 9): population with DNA, fitness, parents picked in
  proportion to fitness (mating pool, accept-reject or a "relay race" walk over normalised fitness),
  crossover at a random midpoint, mutation per gene. The chapter's phrase demo ("to be or not to be",
  150 members, 1% mutation) took about 1089 generations in one run and 71 with 1000 members; our runs took
  66-1088 (median 158) and 36-41. 0% and 10% mutation failed in 1500 generations on all 6 seeds; scoring
  with 2^correct halved the median to 78 (our measurements).
- Evolved images (Karl Sims, SIGGRAPH 1991): genotype = Lisp expression of X and Y with functions like
  + - * / mod min max abs sin cos atan, noise, hsv-to-rgb; scalars and colour vectors as leaves. Mutations:
  replace a node with a random expression, nudge a constant, change a function, wrap a node in a new
  function, lift an argument over its parent, copy a sub-expression from elsewhere; simplify a little more
  often; scale the per-node rate by 1 / size (mutated nodes 2.10 for size 4-10, 1.83 for size 30+, our
  measurement). Mating swaps a random subtree. Population 20-40, a person picks one or two parents.
- Headless stand-in for the person: reward colour spread and a moderate edge density, penalise clipped
  flat areas; keeping the two best each round makes the best score rise monotonically.
- Example: `examples/evolution.py` (`--evolve 15 --single best.png`, `--favourite "(sin (+ X (* Y Y)))"
  --single kids.png`, `--phrase "to be or not to be"`, `--selftest`).

## Diffusion-limited aggregation (DLA)
Random walkers stick when they touch the cluster -> Brownian trees (fractal dimension ~1.7 in 2D).
- Spawn walkers on a circle just outside the current cluster radius; respawn walkers that wander
  past `rmax + margin` (otherwise most time is spent far away).
- **Keep walker density low** (roughly proportional to the cluster radius). Many simultaneous
  walkers fill the core solid -- the result is no longer diffusion-limited.
- `stickiness < 1` gives denser, furrier branches; seeding a line instead of a point gives coral/frost.
- Colour by attachment order; draw bonds to the cell it stuck to for a connected look.
- Example: `examples/dla.py`.

## Differential growth (Jason Webb's morphogenesis notes)
Closed or open chain of nodes; per step:
1. **attraction/alignment**: move toward the midpoint of the two neighbours;
2. **repulsion**: push away from all nodes within radius `R` (spatial hash!);
3. **adaptive subdivision**: split edges longer than `maxEdge`;
4. **growth**: also split random edges (or where curvature/"food" is high).
- `R` must exceed `maxEdge` (e.g. 4.0 vs 1.6) or neighbours never feel each other.
- Clamp per-step displacement (~0.4 units) or the system explodes (it did, during development).
- Rendering: draw snapshots over time as filled rings (newest first) -> topographic growth lines.
- Example: `examples/differential_growth.py` (numpy uniform-grid hash, 6000 nodes in ~12 s).

## Space colonization (Runions et al. 2005, Algorithmic Botany)
Attractors ("auxin sources") fill a crown volume; the tree grows toward them.
1. each attractor finds its nearest node within `attractDist`;
2. each node with attractors grows one segment of length `seg` toward the normalised mean direction;
3. attractors within `killDist` of any node are removed.
- Ratios matter: `killDist` ~1.5-2 x `seg`, `attractDist` ~8-12 x `seg`. Larger attraction -> fewer,
  straighter branches; more attractors -> denser crown.
- If no node is in range at the start, grow a trunk straight toward the crown.
- Incremental nearest-node update (test only nodes added since last step) keeps it O(A x new).
- Thickness: pipe model `r ~ sqrt(#tips supported)` (or `r^n = sum r_child^n`, n = 2..3).
- Closed venation (leaf veins) lets an attractor influence *all* nodes in its relative neighbourhood.
- Example: `examples/space_colonization.py`.

## L-systems (Lindenmayer, "The Algorithmic Beauty of Plants")
- String rewriting: axiom + rules applied in parallel n times; interpret with a turtle:
  `F` forward+draw, `f` forward, `+`/`-` turn by delta, `[`/`]` push/pop state.
- Classic plant: axiom `X`, `X -> F+[[X]-X]-F[-FX]+X`, `F -> FF`, delta 22.5-25 deg, 5-6 iterations.
- String length grows exponentially (F -> FF doubles): 6-7 iterations is usually the ceiling.
- **Stochastic** rules (several right-hand sides with probabilities) + small angle/length jitter stop
  plants looking cloned. Parametric L-systems add numeric parameters (`F(l) -> F(l*0.7)`).
- Width from the pipe model (count of descendant segments), not from bracket depth: depth-based
  widths make trunks too thin (seen while building `examples/lsystem_plants.py`).
- Other classics: Koch curve `F -> F+F--F+F` (60 deg), dragon `X -> X+YF+`, `Y -> -FX-Y` (90 deg),
  Hilbert curve (90 deg) -- great as plotter paths.

## Particle life (Ventrella's Clusters)
Typed particles, each species with its own response to every species (k x k numbers). Jeffrey Ventrella's
Clusters lets those responses be asymmetric, so Newton's third law is broken: a red that chases a blue
that flees keeps both moving forever, and random matrices grow cells, orbiting rings and chasing worms.
- Common modern kernel (r = d / rmax): `r < beta: r/beta - 1` (everyone repels at close range),
  `beta <= r < 1: M[a][b] * (1 - |2r - 1 - beta| / (1 - beta))`, else 0. beta about 0.3.
- Ventrella's own profiles are piecewise linear with two distances (r1, r2) and two forces (f1 <= 0, f2 any
  sign), optionally flat between them, plus response delays of 0-5 steps; different view horizons per
  species pair are another asymmetry. The example implements the tent kernel, not delays.
- Update: `v *= 0.5^(dt / half_life); v += F dt; x += v dt` on a torus with shortest-wrap distances.
  Friction is what turns endless acceleration into steady swimming: a chasing pair settles at speed
  `F dt / (1 - 0.5^(dt/half_life))`.
- Density matters as much as the matrix: keep the mean spacing near rmax / 2 or more, or even pure repulsion
  packs particles into clumps.
- Show the matrix next to the render (rows pushed by columns). Seeding the matrix apart from the positions
  lets a good world be rerun with new particles (the example uses one seed for both; pass `M=` to keep a
  matrix). Example: `examples/particle_life.py`.
