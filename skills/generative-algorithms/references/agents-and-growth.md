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
