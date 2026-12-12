# Integrators, constraints, springs and time steps

## Integrators (one particle, force f(x, v), mass m)
| Scheme | Update | Use |
|---|---|---|
| Explicit Euler | `x += v dt; v += a(x) dt` (both from old state) | Never for oscillators/orbits: gains energy every step (pendulum drift 3e1 in `examples/integrators.py`). |
| Semi-implicit (symplectic) Euler | `v += a(x) dt; x += v dt` | Default for particles and games: one force eval, bounded energy error. |
| Velocity Verlet / leapfrog (KDK) | `v += a dt/2; x += v dt; a = a(x); v += a dt/2` | Orbits, n-body, anything long-running: 2nd order + symplectic (orbit energy error 7e-4 over 20 orbits, angular momentum to 1e-15 in `examples/nbody.py`). |
| Position (Störmer) Verlet | `x' = x + (x - x_prev) * damp + a dt²` | Ropes/cloth: velocity is implicit, so constraint projection automatically changes velocity (Jakobsen). Damping factor slightly below 1. |
| RK4 | four force evals | Smooth non-stiff systems where accuracy per step matters; not symplectic, so very long runs slowly drift. |

Symplectic schemes do not conserve energy exactly; they keep the error **bounded** (it oscillates),
which is what you want for art that runs for hours.

## Position-based constraints (Jakobsen / PBD)
1. Predict positions with Verlet (or `p = x + v dt` and later `v = (p - x)/dt`).
2. Repeat K times: for every constraint move the particles the minimum amount to satisfy it,
   weighted by inverse mass (pins have inverse mass 0).
   Stick: `d = pb - pa; L = |d|; corr = (L - rest)/(L * (wa + wb)) * d; pa += wa corr; pb -= wb corr`.
3. Collisions are constraints too: project points out of obstacles (circle: push to radius).
Stopping early only makes things stretchier; errors do not accumulate between frames.

Measured here:
- `verlet_rope.py`: a 36-point rope with **8 substeps x 10 iterations** keeps sticks within 0.2 %
  (worst frame ~1 %); with 1 step x 30 iterations a 46-point rope sat at ~4 % stretch.
  Long chains: prefer more substeps over more iterations.
- `verlet_cloth.py`: graph-coloured Gauss-Seidel (8 edge sets with no shared vertex, each updated
  in one vectorized numpy call). Mean strain 3.3 % → 0.5 % from 1 to 8 iterations; max strain stays at
  the two corner pins (all the weight hangs there) — pin more points for a calmer drape.
- Jacobi (all constraints at once, averaged) parallelizes but converges slower; use over-relaxation
  (~1.5) if you must.

## Mass-spring
`F = k (L - rest) n + c ((vb - va)·n) n` on each spring. Explicit springs are stiff: use substeps
(16/frame in `soft_body.py`) or switch to PBD. Shear springs (diagonals) stop a lattice from
collapsing. Pressure soft body: a closed ring plus `P = nRT / area` pushing each edge outward;
pre-shorten the ring springs by `P r / k` so the blob starts in equilibrium. Without extra damping a
gas blob bounces like a ball (that is physics, not a bug).

## Springs for UI and motion (damped harmonic oscillator)
`x'' = -s (x - goal) - d x'`, damping ratio `zeta = d / (2 sqrt(s))`; critical at `s = d²/4`.
Use the **exact** solution ("Spring-Roll-Call" on theorangeduck.com): stable and frame-rate independent.
```python
def critical_spring(x, v, goal, halflife, dt):
    y = 4 * math.log(2) / halflife / 2
    j0 = x - goal; j1 = v + j0 * y; e = math.exp(-y * dt)
    return e * (j0 + j1 * dt) + goal, e * (v - j1 * y * dt)
```
`springs.py` shows: 60 fps and 8 fps exact springs agree to 4e-16 at shared times; a naive
semi-implicit Euler spring with the same stiffness explodes at 8 fps. Half-life is approximate
(the factor 4 is a fudge factor); frequency ↔ stiffness is `s = (2 pi f)²`.

## Fixed time step (Glenn Fiedler, "Fix Your Timestep")
```
acc += min(frame_time, MAX_FRAME)        # clamp to avoid the spiral of death
while acc >= DT: prev = cur; cur = integrate(cur, DT); acc -= DT
alpha = acc / DT; render(lerp(prev, cur, alpha))
```
Count steps with integers (summing float time makes runs differ by one step). `fixed_timestep.py`
drives one sim from 60 Hz, 144 Hz and jittery clocks: fixed step → bit-identical final state;
dt = frame time → three different trajectories.

## Determinism checklist
- Seed every RNG (`np.random.default_rng(seed)`; your own LCG in JS; matter-js `Common._seed`).
- Same insertion order of bodies, same iteration counts, same fixed dt; animate from the step index.
- Avoid wall-clock, `Math.random`, unordered containers and parallel reductions in the sim loop.
- Bitwise reproducibility holds for the same code + machine; across CPUs/browsers record positions.

## Other systems
- Particles: semi-implicit Euler with forces (gravity, drag `-k v`, softened attractors
  `m r / (|r|² + eps²)^1.5`, curl of a stream function for swirls that never converge/diverge).
  Terminal velocity with linear drag is `g/k` (checked to 1e-9 in `particles.py`).
- n-body: O(N²) direct sum is fine up to a few thousand bodies in numpy; soften with eps to avoid
  singular close passes; leapfrog conserves angular momentum to round-off.
- Boids/flocking: see the generative-algorithms skill (it has a boids example).
- Collisions: uniform grid broadphase (cell >= largest diameter), then impulse
  `J = -(1+e) vrel·n / (1/ma + 1/mb)`, then positional de-overlap by inverse mass.
  `collisions.py` conserves kinetic energy to 1e-16 with e = 1 and relaxes equal-energy disks to
  the Boltzmann (exponential) energy distribution, KS distance 0.025.
