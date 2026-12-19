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

## Langton's ant, multi-colour ants and turmites
- **Langton's ant (RL)**: on white turn right, on black turn left; flip the colour; step forward. From a
  blank grid: a few hundred steps of simple shapes, a pseudo-random blob until step 9977, then a highway
  that repeats every 104 steps (2 cells diagonally per period, our measurement) for ever.
- **Rule strings (Turk and Propp)**: one letter per colour; on colour c turn by letter c, then write
  c + 1 mod k. So every cell's colour is its visit count mod k. RLR grows chaotically; LLRR and RLLR
  (pairs of equal letters, read cyclically) turn symmetric again and again; LRRRRRLLR fills a square;
  RRLLLRLLLRRR builds a filled triangle that starts moving after about 15,900 steps; LLRRRLRLRLLR makes a
  convoluted highway.
- **Turmites**: add an internal state; a table (state, colour) -> (write, turn, next state) with relative
  turns N, R, U, L. Relative turmites are isotropic (start facing right and the drawing turns 90
  degrees). Langton's ant is the one-state case.
- The ant is reversible: step back, restore colour c - 1, undo the turn for that colour. Handy for
  animations that rewind, and a good test of the stepping code.
- Speed: a plain Python loop over a flat bytearray ran 1M steps in about 0.2 s here; no numpy needed for
  the stepping. Draw the cropped coloured region with nearest-neighbour upscaling.
- Example: `examples/langtons_ant.py` (`--rule LLRR --steps 20000` for one big panel, `--selftest`).

## Mirror curves: kolam, sona and Celtic knots
- **Model**: an a x b grid of cells, a dot in each. A ray runs at 45 degrees from one edge midpoint to the
  next, round the dots. The border reflects it. An inner edge is crossed straight unless a two-sided
  mirror sits on its midpoint, placed along the edge (like the border) or across it. Each of the 4ab
  diagonal steps is used exactly once, so the closed curves together are a complete line drawing.
- **gcd rule (Gerdes)**: with no inner mirrors you get gcd(a, b) curves; 6 x 4 gives 2, 5 x 7 gives 1.
- **Joining**: a mirror where two different curves cross joins them into one; at a curve's crossing with
  itself it keeps the count or splits it. So gcd(a, b) - 1 well-placed mirrors give one line, and there
  are 2ab - a - b inner edges to choose from.
- **Styles**: round the path (Chaikin corner cutting) and draw white around the dots for a sikku kolam;
  trace it plain for a Chokwe sona; give it width and alternate over/under for a Celtic knot. A rule
  that works: on horizontal edges the strand going up-right is over, on vertical edges it is under; it
  alternates along every curve, mirrors or not (our rule, checked on 437 curves).
- **Symmetric kolams**: kolams are drawn with rotational symmetry. Put mirrors in orbits of the 4
  quarter turns and search (change an orbit, keep it if the curve count does not rise): odd n x n grids
  reached one line every time (n = 5, 7, 9, 4 seeds each), even grids stopped at 2, and orbits of all 8
  symmetries never went below n (our measurement).
- Example: `examples/mirror_curves.py` (`--size 9 --svg kolam.svg` writes a one-line kolam as a single
  closed SVG path plus the dots, `--selftest`).

## Lenia (continuous cellular automata, Bert Chan)
- State in [0, 1]; each step `U = K * A`, `A = clip(A + G(U) / T, 0, 1)`. Convolve with an FFT
  (precompute `fft2(ifftshift(K))`), so a big kernel costs the same as a small one.
- Kernel: rings of radius R. Core `K_C(r) = exp(4 - 1/(r(1-r)))` on r in (0, 1); with peaks beta
  (B rings) `K_S(r) = beta[floor(B r)] * K_C(B r mod 1)`; normalise to sum 1.
- Growth: `G(u) = 2 exp(-(u - mu)^2 / (2 sigma^2)) - 1`, so G(mu) = 1 and far from mu it is -1.
- Measured here at R 13, T 10, mu 0.15, sigma 0.015: a glider of mass ~71 moving 0.615 px/step
  (0.047 R per step). It lives for mu ~0.13-0.16 and sigma ~0.014-0.02, dies above, fills the world below
  (see the niche panel of `gallery/generative-algorithms/lenia.png`). Scaling a creature by f together
  with R keeps it alive with mass x f^2 and the same speed in units of R; changing T is not free (T 40
  kills it).
- Random soups: mu 0.10 -> a field of small spots, 0.15 -> worms and labyrinths, 0.20 -> empty.
- Game of Life is Lenia with R = T = 1: 3x3 kernel with centre 1/2 and ring 1 (sum 8.5), rectangular
  growth +1 for u in [0.28, 0.42] else -1. Example: `examples/lenia.py` (`--selftest`, `--search N`).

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
  substitution rules), Wang tiles (edge colours must match -> this is WFC with one constraint pass; see below).

## Wang tiles and autotiling

- Wang tiles (Cohen, Shade, Hiller and Deussen, SIGGRAPH 2003): squares with a colour per edge, never
  rotated; neighbours must match. With hc colours for north/south edges and vc for west/east, give every
  (north, west) pair two tiles: 2 hc vc tiles (8, 12, 18). Fill in scanline order and pick one of the two
  matching tiles at random: every step has a choice, so the fill never gets stuck and nothing repeats
  (best match with any shifted copy 0.141 of tiles against 0.125 by chance; all 8 tiles used 12.4-12.6%;
  our measurement). Hao Wang's 1961 conjecture that every set that tiles the plane can tile it
  periodically was refuted by Berger; Culik found a 13-tile aperiodic set. Random fills need no such set.
- Texture: one square sample per edge colour, centred on the edge; a tile is four triangles, each the
  half-diamond of one edge's sample. Edges are seamless by construction; the seams sit on the diagonals
  (the step there was 6.8x an ordinary step; feathering the triangle weights over 12% of the tile cut it
  to 1.3x; our measurement). Cohen et al. quilt the diamonds and fill tiles with Poisson-disc points by
  Lloyd relaxation inside a 3 x 3 neighbourhood, because dart throwing leaves the borders thin.
- Tileset kinds (Boris the Brave): corner tiles (marching squares, each corner on or off, index = sum of
  2^corner, 16 tiles); edge tiles (each edge one of two values, 16 tiles, the Wang case); blob tiles (edges
  and corners, a corner may be set only when both of its edges are set: 256 patterns reduce to 47,
  closed under turns and mirrors). Artists paint cells; each cell's blob tile comes from its 8 neighbours.
- Corner-tile art that blends the four corner values bilinearly and thresholds them gives coastlines that
  join across every tile edge.
- Example: `examples/wang_tiles.py` (`--hc 3 --vc 3 --single texture.png`, `--selftest`).

## Wallpaper groups (17 plane symmetries)

- A pattern that repeats along a lattice can also have rotations (only 2, 3, 4 or 6-fold: the
  crystallographic restriction), mirrors and glide reflections; there are exactly 17 combinations
  (Wikipedia "Wallpaper group"). IUC name (orbifold): oblique p1 (o), p2 (2222); rectangular pm (**),
  pg (xx), pmm (*2222), pmg (22*), pgg (22x); rhombic / centred cm (*x), cmm (2*22); square p4 (442),
  p4m (*442), p4g (4*2); hexagonal p3 (333), p3m1 (*333), p31m (3*3), p6 (632), p6m (*632).
- Recipe: write each operation in lattice (fractional) coordinates as u -> A u + t with an integer
  matrix A and a fractional t; close the generators under composition with t taken mod 1 (sizes per
  cell: 1, 2, 2, 2, 4, 4, 4, 4, 8, 4, 8, 8, 3, 6, 6, 6, 12). Average any lattice-periodic function over
  the operations: F(u) = mean_g f(A_g u + t_g). With f a random sum of waves exp(2 pi i k . u) (integer
  k), F has the group's symmetry exactly and no more: tested against every operation of its lattice
  family, 170 pairs, 0 mismatches (our measurement). Draw through the basis x = B u; the hexagonal
  basis is a1 = (1, 0), a2 = (1/2, sqrt 3 / 2) and its 60-degree turn is the integer matrix [[0, -1], [1, 1]].
- Why only 2, 3, 4, 6: a rotation that maps the lattice to itself is an integer matrix, so its trace
  2 cos(2 pi / k) must be an integer.
- Mirror or glide: a reflection u -> A u + s is a mirror when its slide along the mirror, (s + A s) / 2, is
  0 for some lattice shift, and an essential glide when that slide is not a lattice step. p3m1 has mirrors
  through every 3-fold centre, p31m through one kind only.
- Each orbifold signature costs 2 when o = 2, * or x = 1, a digit n before the * = (n - 1)/n and after
  it half that (Conway's rule, checked here for all 17).
- Example: `examples/wallpaper.py` (`--group p6m --single p6m.png`, `--selftest`).

## Frieze groups (7 border symmetries)

- A border or ribbon repeats along one direction; it may also have a horizontal mirror (along the strip),
  vertical mirrors (across it), glide reflections and half-turns. There are exactly 7 combinations
  (Wikipedia "Frieze group"), named by Conway after footprints. IUC (orbifold, nickname): p1 (oo oo, hop),
  p11g (oo x, step), p1m1 (*oo oo, sidle), p2 (22oo, spinning hop), p2mg (2*oo, spinning sidle),
  p11m (oo*, jump), p2mm (*22oo, spinning jump).
- Recipe: the wallpaper recipe in one dimension. Operations (x, y) -> A (x, y) + (t, 0) with A one of
  identity, flip y, flip x or the half-turn, and t a fraction of the period; close the generators with t mod
  1 (sizes 1, 2, 2, 2, 4, 2, 4 per period). Generators: step = flip y + half period, sidle = flip x,
  spinning hop = half-turn, spinning sidle = flip x and step, jump = flip y, spinning jump = flip y and flip x.
- Two ways to draw one: place an asymmetric motif (a footprint) at every image of one copy, so each period
  shows as many footprints as the group has operations; or average a random function that is periodic in x
  and decays in y over the operations, which gives the group's symmetry and no more (tested against every
  operation that occurs in any frieze group, 0 mismatches; our measurement).
- Glides: jump and spinning jump also count as having a glide (mirror plus a whole period) in Wikipedia's
  table; step is the one with a half-period glide and no mirror.
- Spinning sidle's half-turn centres sit halfway between its vertical mirrors, so with the origin fixed it
  does not contain the spinning hop operation set; it does once shifted a quarter period.
- Example: `examples/frieze.py` (`--group p2mg --single sidle.png`, `--selftest`).

## Hitomezashi (sashiko stitch patterns)

- Give every vertical line x = i a bit e_i and every horizontal line y = j a bit h_j. Line x = i draws its
  unit stitch on [j, j + 1] when j + e_i is even, line y = j on [i, i + 1] when i + h_j is even, so stitches
  alternate along every line. Each interior grid point touches exactly two stitches: the drawing is closed
  loops plus paths that end on the border, and the regions colour with two colours (Colin Defant and Noah
  Kravitz, "Loops and Regions in Hitomezashi Patterns", arXiv 2201.03461).
- The paper's theorems, all held on 6773 loops from 60 random 40 x 40 patterns: every loop has odd width and
  odd height (Theorem 1.1, first proved by Pete via corner percolation), length 4 mod 8 (Theorem 1.2) and
  area 1 mod 4 (Theorem 1.3). With random bits the expected number of regions is about (pi^2 - 9)/12 m n
  (Theorem 1.6): 0.0738 +- 0.0011 per cell at 400 x 400 vs 0.0725 (our measurement; smaller patterns run
  high because the border splits regions).
- Colour by parity: walk across the grid and flip the colour each time a stitch is crossed (0 conflicts on
  40 patterns). All-zero bits give a field of unit squares; bits taken from text (8 per byte) give a
  pattern that spells a word.
- Example: `examples/hitomezashi.py` (`--text "creative coding" --single stitch.png`, `--selftest`).

## Percolation (random clusters and their threshold)

- Switch each cell on with probability p and group neighbouring cells into clusters. Below a threshold
  p_c clusters stay small; above it one spans the grid (Wikipedia "Percolation threshold"): site percolation
  on the square lattice 0.59274605079210, triangular 1/2, honeycomb 0.697040230; bond percolation on the
  square lattice exactly 1/2, where a square system crosses with probability 1/2 by symmetry. In 2D the
  critical cluster has fractal dimension 91/48 and cluster sizes follow n(s) ~ s^-tau with tau = 187/91
  (Wikipedia "Percolation critical exponents", 2D column read by comparison with the other columns).
- Labelling: give every cell its index, repeatedly take the minimum over open neighbour pairs, and jump
  pointers (label = label[label]) a few times per pass; this matched a flood fill on 12 random grids over
  all three lattices. Triangular = square plus one diagonal; honeycomb = a brick wall (vertical links on
  alternate cells).
- Measured here: median spanning p over 200 grids of 64 x 64 was 0.5935 (square), 0.5002 (triangular),
  0.7127 (honeycomb); bond crossing at p = 1/2 0.535 over 600 grids; largest cluster at p_c ~ L^1.853
  (91/48 = 1.896); tau 1.896 on 256 x 256 (below 2.055: edges and small-size corrections).
- For art, keep one random field u and threshold it at different p: the clusters grow smoothly and one
  sweep shows the whole transition.
- Example: `examples/percolation.py` (`--single clusters.png --p 0.5927 --size 512`, `--selftest`).

## Rosette groups and kaleidoscopes (mandala symmetry)

- Symmetry about a fixed centre is one of two kinds (Wikipedia "Point groups in two dimensions", "rosette
  groups"): C_n, n rotations (orbifold n.), or D_n, n rotations plus n mirrors at angles k pi / n (orbifold
  *n.). D_1 (one mirror) and C_2 (a half-turn) both have 2 elements but look different. Only n = 1, 2, 3,
  4, 6 fit a lattice (the wallpaper groups).
- Recipe: average any polar field over the group's elements (12 groups tested: change under the group
  6e-15, and no unexpected mirror or 2n-fold turn in 20 tests).
- Two-mirror kaleidoscope: fold the angle into the wedge [0, pi/n] (mod 2 pi/n, then reflect the upper
  half); the result has D_n symmetry and 2n images. Brewster's treatise used 45, 36 and 30 degrees (8, 10,
  12 images) and his patent called 18, 20 and 22.5 degrees the most pleasing (16 to 20 images; Wikipedia
  "Kaleidoscope", image counts our derivation). A 50-degree pair gives 36 overlapping images.
- Three-mirror kaleidoscopes 60-60-60, 90-45-45 and 90-60-30 (Brewster, via the page) fill the plane:
  reflecting a point back into the triangle gives the same answer whatever order the edges are used in
  (to 6e-15); a 70-60-50 triangle does not (0.87 apart). Every angle must be 180/k.
- Example: `examples/rosettes.py` (`--group D --n 8 --single mandala.png`, `--selftest`).

## Weaving drafts (threading, tie-up, treadling, drawdown)

- Warp = lengthwise threads (ends), weft = crosswise (picks) (Wikipedia "Weaving"). A draft has four
  parts (Handwoven, "Learn to read a simple multi-shaft draft"): threading (which shaft each end is on,
  read right to left, shaft 1 at the bottom), tie-up (which shafts each treadle lifts), treadling (which
  treadles each pick uses, read top to bottom) and the drawdown, the picture of the cloth.
- Drawdown rule (rising shed, University of Arizona "Fabric Analysis"): a cell is black (warp on top) when
  that end's shaft is tied to a treadle used on that pick. Backwards: each distinct column pattern is a
  shaft, each distinct row a treadle, and the tie-up is read off the row patterns; the recovered draft
  weaves the same cloth (checked on a random 8-shaft draft).
- Structures: plain weave 1/1 (2 shafts). Twill a/b lifts a of every a + b ends and steps one end per pick,
  so it needs a + b shafts (Wikipedia "Twill"); 3/1 is warp-faced (75% warp on the face), 1/3 weft-faced,
  2/2 even-sided. Z rises to the right, S to the left; the back of the cloth (mirrored, warp and weft
  swapped) shows the other direction. Satin (Wikipedia "Satin weave"): 5-harness over 4 under 1,
  8-harness over 7 under 1, one interlacing per row and column with none touching. That needs a move
  coprime to n other than +-1 (every move woven out for n = 4..10: 5 -> 2, 3; 8 -> 3, 5; none for 4 or 6, so
  the page's 4-harness "crowfoot" satin is irregular; our finding).
- Colour-and-weave: colour each cell by the thread on top. A 2/2 twill with four dark and four light threads
  in both warp and weft (Wikipedia "Houndstooth") gives solid 4 x 4 checks where both colours agree and
  diagonally striped ones where they differ (32 + 32 of 64 blocks), repeating every 8 threads.
- Point threading and treadling (0 1 .. n-1 .. 1 0) mirror the twill into herringbones and diamonds.
- Example: `examples/weaving.py` (`--structure satin --n 8 --single satin8.png`, `--selftest`).

## Op art and moiré

- Op art (Wikipedia): black-and-white contrast arranged so figure and ground keep swapping: Vasarely's
  curved stripes with no outlines (Zebras, 1938), Riley's close wavy lines (Current, 1964), shimmer, swell
  and warp. All three constructions here are coordinate warps of a plain pattern, so black and white stay
  at 50% each (measured 0.500 on every panel):
  - compressed checkerboard: column widths shrink smoothly towards a fold (here 54.9 px down to 8.6 px);
  - radial lens: sample the flat board at r (1 - s (1 - (r/R)^2)) inside R, identity outside; it is
    one-to-one for any s < 1 (slope 1 - s + 3 s r^2 / R^2 > 0), magnifies the centre 1/(1 - s) and
    meets the flat board at R with no gap (the slope jumps to 1 + 2s there, a visible crease; our derivation);
  - wavy lines y_k = k d + A_k sin(2 pi x / L + phi_k): neighbours come closest at
    d - |A_{k+1} e^(i phi_{k+1}) - A_k e^(i phi_k)|, so keep that above 0 and the lines never cross.
- Moiré (Wikipedia "Moiré pattern", "Line moiré"): overlay two fine patterns (multiply transmittances) and
  blur. Parallel gratings p1, p2 beat every p1 p2 / |p1 - p2|. Equal gratings at angle a: the page's rhombus
  side d = p / sin a and long diagonal 2D = 2 d cos(a / 2) give fringes every p / (2 sin(a/2)), at a/2 to each
  grating's normal (measured within 1.2% at 4, 7 and 12 deg). Shifting the top layer by s moves the fringes
  by s p_m / p_r (15x for 8 vs 8.53 px). Two ring sets d apart give hyperbolic fringes where r1 - r2 is
  constant; the blurred overlay matched cos(2 pi (r1 - r2) / p) with correlation 0.999 (our measurement).
- The page averages the layers (additive); a linear blur of an average has no beat (8e-6 against 51 for
  the product, our measurement), so for a visible moiré multiply, or threshold/print the sum.
- Example: `examples/op_art.py` (`--svg waves.svg` for a plotter, `--selftest`). Shader one-liners for
  rings and lines are in `glsl-shaders/references/patterns.md`.

## Seamless pattern tiles as SVG (Konstrukt-style)
[Konstrukt](https://github.com/MarcelMue/konstrukt) (MIT, Go) is a command-line tool that writes
"configurable reusable design, concrete art" patterns as scalable SVGs: `konstrukt gen <pattern>`
with `--width/--height` (default 500), `--filename`, `--color1..N`, `--randomize` and `--seed`, and
dozens of named patterns (e.g. `shining`, Hicks' Hexagon after ajstarks' svgo workshop). Its README
was read here; the binary itself was not installed or run in this environment (untested).
`examples/concrete_patterns.py` is our own generator with the same CLI shape (3 patterns:
`quarters`, `hexweave`, `zigzag`), so the approach is runnable and checked:
- Design **one motif tile** of period (pw, ph) and fill any canvas with an SVG
  `<pattern patternUnits="userSpaceOnUse">`; output size is independent of the motif.
- Shapes that cross the tile edge must be **emitted at all 9 offsets** (dx, dy in -P, 0, P) and
  clipped by the pattern box, or they get cut at the seam (`--naive` shows the cut).
- Hex grids: pick a rectangular period of w x ~sqrt(3)w containing 2 hex centres (corners + middle).
- Seeded palettes: `random.Random(seed)` -> HLS hues spaced ~120 deg, light/mid/dark lightness;
  `--randomize` ignores explicit colours, as Konstrukt documents.
- Check: rasterise 2x2 periods with cairosvg; the colour jump across the tile edge column/row must be no
  larger than ordinary in-tile edges, and tile (0,0) must equal tile (1,1) (`--selftest`).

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
