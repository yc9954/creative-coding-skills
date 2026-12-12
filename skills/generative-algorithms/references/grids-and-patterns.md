# Grid algorithms: reaction-diffusion, cellular automata, Truchet & tilings, WFC

## Gray-Scott reaction-diffusion (Karl Sims' tutorial)
```
A' = A + (dA * lap(A) - A*B^2 + f*(1 - A)) * dt
B' = B + (dB * lap(B) + A*B^2 - (k + f)*B) * dt
```
- Sims: `dA = 1.0`, `dB = 0.5`, `dt = 1.0`, 3x3 Laplacian: centre -1, edge neighbours 0.2, diagonals 0.05.
- Start A = 1 everywhere, B = 0, seed B in small regions. **Pitfall** (found here): seeding B = 1 on top
  of extra noise overshoots with dt = 1 and blows up to NaN; a softer seed such as (A, B) = (0.5, 0.25) was stable in every preset tried here.
- Presets (f, k), from Karl Sims and Robert Munafo's Pearson classification (that page uses its own
  diffusion constants, so treat Pearson values as starting points):

| name | f | k | look |
|---|---|---|---|
| default (Sims) | 0.055 | 0.062 | coral-like stripes |
| coral (Sims) | 0.0545 | 0.062 | growing coral |
| mitosis (Sims) | 0.0367 | 0.0649 | dividing spots |
| Pearson delta | 0.030 | 0.055 | hexagonal negative spots |
| Pearson theta | 0.030 | 0.057 | branching stripes -> loops |
| Pearson kappa | 0.050 | 0.063 | meandering maze ("hedgerow") |
| Pearson lambda | 0.026 | 0.061 | self-replicating solitons |
| Pearson mu | 0.046 | 0.065 | worms -> parallel stripes |
| Pearson xi | 0.010 | 0.041 | large spirals (BZ-like) |
| Pearson rho | 0.090 | 0.059 | soap bubbles |

- Patterns need thousands of steps; run on a small grid (256-400) and upscale bicubically, or run on
  the GPU (ping-pong framebuffers; see the glsl-shaders skill). Vary f/k across space for gradients.
- Colour B (or A - B) through a gradient; OKLab interpolation avoids muddy mid-tones.
- Example: `examples/reaction_diffusion.py --preset coral|mitosis|maze|worms|spots|holes`.

## Cellular automata
- **Elementary (Wolfram)**: 1D, 3-cell neighbourhood, rule number's bits = next state for the 8
  patterns. Rule 30 (chaos), 90 (Sierpinski), 110 (complex). Unroll rows top-to-bottom.
- **Life (B3/S23)**: born with exactly 3 neighbours, survives with 2-3. Raw frames are noisy; render
  *time since alive* (heat map) or accumulate history for nicer images. Other rules: HighLife B36/S23,
  Day & Night B3678/S34678, "maze" B3/S12345.
- **Cyclic CA (Griffeath)**: N states; a cell advances to `(s+1) % N` if >= threshold neighbours already
  hold `s+1`. 14 states, threshold 1, von Neumann neighbourhood -> spiral "demons" after ~1000 steps
  (Moore neighbourhood with threshold 1 stays in the turbulent "debris" phase much longer).
  A cosine palette with c = 1 wraps seamlessly over the cyclic states.
- Render cells with nearest-neighbour upscaling (crisp) or blur + threshold for organic blobs.
- Use toroidal wrap (`np.roll`) to avoid edge artefacts. Example: `examples/cellular_automata.py`.

## Truchet tiles and other tilings
- **Smith tiles**: two quarter-circle arcs per tile joining edge midpoints; random orientation per tile
  still yields continuous curves because every tile connects all four midpoints.
- Mix in tiles that also connect midpoints (crossing bars, straight-through) for variety; outline-first
  drawing (dark wide stroke, then colour narrower) reads as woven tubes.
- **Colour per strand**: union-find over edge-midpoint "ports" so each continuous curve gets one colour
  (`examples/truchet.py`). Colour per tile looks like confetti.
- Multi-scale Truchet (Carlson): subdivide tiles in a quadtree; tiles at each level must use inverted
  colours/winged versions to stay continuous -- plain arcs at mixed scales break at the seams.
- Other tilings: diagonal-line tiles (10 PRINT), hex Truchet (3 arcs), Penrose / aperiodic (via
  substitution rules), Wang tiles (edge colours must match -> this is WFC with one constraint pass).

## Wave function collapse (simple tiled model)
Loop (Robert Heaton's explanation of Maxim Gumin's algorithm):
1. every cell starts as the set of all tiles;
2. pick the uncollapsed cell with the lowest **Shannon entropy** `log(sum w) - sum(w log w)/sum(w)`
   (add tiny noise to break ties);
3. collapse it to one tile, chosen by weight;
4. **propagate**: remove neighbour options that no longer have a compatible partner, repeat outward;
5. contradiction (empty set) -> restart (simplest) or backtrack.
- Edge "sockets" are the easiest way to author adjacency: two tiles fit if the shared edge sockets
  match. Asymmetric sockets need a direction-aware match (e.g. socket "ab" matches "ba").
- Weights shape the look more than anything else (empty vs straight vs junctions).
- Restricting the tile set (e.g. no dead ends) or fixing border cells creates contradictions;
  measure the restart count. The overlapping model (NxN patterns learned from a sample image) is the
  other WFC flavour.
- Example: `examples/wfc.py` (pipes, closed border, no dead ends, components coloured).
