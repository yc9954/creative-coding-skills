# Noise, fBm, domain warping, flow fields

## Value vs gradient (Perlin) vs simplex noise
- **Value noise**: random value per lattice point, smoothly interpolated. Cheapest, blobby, visibly
  grid-aligned. Fine for textures that get heavily warped anyway.
- **Gradient (Perlin) noise**: random *gradient* per lattice point; value = interpolated dot products.
  Zero at every lattice point, smoother features. Use the quintic fade `6t^5 - 15t^4 + 10t^3`
  (C2-continuous; the old cubic `3t^2 - 2t^3` shows creases in derivatives / normal maps).
- **Simplex noise**: simplex (triangle) lattice; fewer directional artefacts, O(n^2) instead of O(2^n)
  in n dimensions. Prefer for 3D/4D (e.g. 2D + time, or looping via a circle in noise space).
- p5.js `noise()` is value-ish Perlin with octaves built in, output in [0, 1] -- *not* [-1, 1]. Libraries
  differ: always check the output range before mapping it to angles or colours (Red Blob Games warns
  about this too).

## fBm (fractal Brownian motion)
`sum_i gain^i * noise(p * lacunarity^i)` normalised by the sum of amplitudes.
- `octaves` 4-8 (each octave below ~1 px is wasted work), `lacunarity` ~2, `gain` ~0.5 (H = 1).
  Lower gain -> smoother; higher -> rougher. Red Blob Games uses amplitudes 1, 1/2, 1/3 ... for more detail.
- **Pitfall**: octaves sampled from the same origin correlate; offset or rotate each octave
  (`fbm2` in the snippets rotates ~37 deg and offsets).
- **Redistribution**: `pow(e, k)` with k > 1 flattens valleys/keeps peaks; `round(e*n)/n` terraces.
- **Ridged**: `1 - |noise|` per octave -> mountain ridges / lightning; **billow**: `|noise|`.

## Domain warping (Inigo Quilez)
Replace `f(p)` by `f(p + h(p))` where `h` is itself fBm:
```
q = (fbm(p), fbm(p + (5.2, 1.3)))
r = (fbm(p + 4q + (1.7, 9.2)), fbm(p + 4q + (8.3, 2.8)))
f = fbm(p + 4r)
```
- The constant offsets only decorrelate the components; the `4.0` is the warp strength (1-6 useful).
- Colour with the *intermediate* values: base ramp from `f`, blend toward a second colour by `|q|`,
  a third by `r.x` -- this is what makes IQ's images look like marble/smoke rather than mud.
- Example: `examples/noise_domain_warp.py`.
- **Pitfall**: frequency too high + strong warp = noisy confetti. Start with ~1.5-3 noise periods
  across the canvas.

## Flow fields (Tyler Hobbs' essay)
Grid of angles (usually from noise), particles step along the local angle.
- Resolution: angle grid spacing ~0.5 % of width; step length 0.1-0.5 % of width (small enough that
  curves have no corners).
- Extend the field ~50 % beyond the canvas so curves can leave and re-enter.
- **Seeds**: regular grid looks stiff; uniform random clumps; Poisson-disc / jittered grid / circle
  packing look even but relaxed.
- **Collision**: stop a curve when it gets within `d_sep` of any earlier curve (occupancy grid with
  cell = d_sep). Commit a curve's cells only after it is finished or it blocks itself.
  Trace both directions from the seed so curves are centred on their seed.
- Short curves = furry texture and distinct colour regions; long curves = fluid leading lines.
- Distortions beyond Perlin: quantise angles to multiples of pi/4 (rocky), add point attractors or
  vortices `angle += atan2(dy, dx) + pi/2` near centres, blend two fields with a mask.
- Map noise to angle with a range > 2*pi only if you want loops; `noise * pi` gives gentle waves.
- Example: `examples/flow_field.py` (Python), `traceFlowField` in `js-snippets.md`.

## Particle tracing / advection tricks
- Draw thousands of very low-alpha particles moving through the field and *accumulate* (do not clear
  the canvas) -> silky density images. In numpy, accumulate a histogram instead of drawing points.
- Curl noise (`(dN/dy, -dN/dx)`) gives a divergence-free field: particles never bunch into sinks.
- Animate a field by sampling 3D noise `(x, y, t)` -- with frame-count time, never wall-clock time.

## Hydraulic erosion of a heightmap (droplet model)
Noise terrain looks like crumpled paper until water has run over it. The droplet ("particle") method from
Hans Theobald Beyer's thesis, as summarised by the erodr README and the UIUC CS 418 notes:
- A droplet has position, direction, speed, water and sediment. Each step: bilinear gradient g at the
  position; `dir = dir*inertia - g*(1-inertia)`, normalised; move one cell; `dh = h_new - h_old`.
- Capacity `c = max(-dh, min_slope) * speed * water * capacity`. Going uphill (dh > 0) it drops
  `min(dh, sediment)` to fill the hole behind it; over capacity it drops `(sediment - c) * deposition`;
  otherwise it erodes `min((c - sediment) * erosion, -dh)` (never deeper than the drop, so no new pits).
- Deposit bilinearly at the old position (the four corner cells); erode with a round brush of radius
  r (weights `r - d`, normalised), which keeps single-cell holes from forming.
- `speed = sqrt(speed^2 - dh*gravity)`, `water *= 1 - evaporation`; stop after `ttl` steps, off the map
  or when water is gone. Sediment still carried is lost unless you drop it.
- erodr defaults: inertia 0.3, capacity 8, min slope 0.0001, deposition 0.3, erosion 0.7, evaporation
  0.02, gravity 1, max path 32, radius 2, 70 000 droplets (about one per cell of a 256 map). Our example
  uses gravity 4 so droplets keep speed on a 0..1 height scale.
- Heights scale matters: the same parameters erode a 0..1 map and a 0..100 map very differently,
  because capacity grows with the drop per step. Normalise first, then tune capacity.
- Check that it carved rather than smoothed: flow accumulation (D8) should concentrate into fewer, longer
  channels than a blur gives. Example: `examples/hydraulic_erosion.py` (`--selftest`, `--heightmap`).
- Other families not implemented here: grid "virtual pipe" erosion (Mei et al.; water and sediment as
  fields, GPU friendly) and thermal erosion (talus angle slumping).

## Chladni figures (standing waves, cymatics)
Sand on a bowed or speaker-driven plate jumps off the parts that move and comes to rest on the nodal
lines, where the plate stays still.
- Square plate, side L (Paul Bourke; Wolfram's ChladniFigure):
  `u = cos(n pi x/L) cos(m pi y/L) - cos(m pi x/L) cos(n pi y/L)`, nodal lines where u = 0. The "+" mix
  gives the other family. n = m is blank, (n, m) and (m, n) give the same figure.
- Why it works: each product is a mode of a square membrane with free edges and frequency ~ n^2 + m^2,
  so the pair (n, m), (m, n) rings at one frequency and any mix of them is also a mode. A real metal plate
  follows the biharmonic equation and its free-plate modes have no closed form; the cosine mix is the
  standard visual stand-in.
- Disc fixed at the rim (drum): `J_n(z_nk r / R) (c1 cos n theta + c2 sin n theta)`, z_nk the k-th zero of
  J_n: n nodal diameters and k - 1 nodal circles. Without scipy, `J_n(x) = (1/pi) int_0^pi cos(n t - x sin t) dt`
  by the midpoint rule with 400 points gave J0(1) to 1e-12 and the first zeros to 1e-9 here.
- Drawing: scatter grains and move each by a Gaussian step scaled by the local |u| (normalised); they
  stop where |u| is small. Sample |u| once on a grid and look it up bilinearly; it makes the walk cheap
  for any field. For animation, blend two modes or step (n, m) and keep walking the same grains (not tried here).
- Example: `examples/chladni.py` (`--selftest`, `--n 3 --m 7 --sign +` for one large plate).

## Marching squares (contour lines of any field)

- Sample the field on a grid. Each 2x2 cell gets a 4-bit index from the corners above the level
  (top-left 8, top-right 4, bottom-right 2, bottom-left 1). 0 and 15 draw nothing, 5 and 10 are saddles
  with two segments, the other 12 draw one segment.
- You don't need the lookup table: an edge is crossed when its two corners lie on different sides, so a
  cell crosses 2 edges (one segment) or 4 (a saddle). Put the end at t = (level - a) / (b - a) along
  the edge. Midpoints give the blocky look and up to half a cell of error.
- Saddles: average the four corners to guess the centre. Index 5 (top-right and bottom-left above)
  with the centre above cuts off the two below-level corners, so it joins left-top and right-bottom
  ends; with the centre below it cuts off the above-level corners and joins top-right and bottom-left.
  Index 10 mirrors this. On terrain the guess matched the true centre in 84 of 129 saddle cells, more
  than either fixed choice (our measurement).
- Join segments into polylines by the grid edge each end lies on (an id like ('h', i, j)), not by
  comparing float coordinates: neighbouring cells compute the same point, and each crossed edge is used
  by exactly two segments. Pad the field with a border below the level so every contour closes.
- Uses: topographic maps (hypsometric fill between levels, a bold index line every 5th level),
  metaball outlines (sum of r^2 / d^2, level 1; two equal balls of radius r join when their centres
  are closer than 2 sqrt(2) r), vector outlines of a threshold mask, plotter-ready contour hatching.
- Example: `examples/marching_squares.py` (`--selftest`). The shader version of metaballs is in
  `glsl-shaders` (`examples/metaballs.frag`).

## Isosurfaces in 3D (meshes)
- Marching tetrahedra: cut each cube into 6 tetrahedra sharing its main diagonal (all 6 orders of the
  x, y, z steps), so the cut faces line up with the neighbours. 1 corner across the level gives a
  triangle, 2 a quad; there are no ambiguous cases (Bourke). Key each crossing by its grid edge and the
  mesh is welded; orient each triangle from the inside corners towards the outside ones.
- Naive surface nets: one vertex per crossed cube at the mean of its edge crossings, one quad per
  crossed grid edge joining the 4 cubes around it. About 3x fewer triangles than marching tetrahedra
  here; vertices are off the surface (area and volume errors about 2.3x larger), and thin walls make
  non-manifold edges (white noise: 2176 edges with 4 faces).
- Checks that need no reference: a closed mesh has every directed edge's reverse exactly once, and
  V - E + F = 2 - 2g (sphere 2, torus 0, two fused tori -2); area and volume of a sphere converge at
  second order and always come out low.
- Sharp creases from max()/min() of fields (clipping, CSG) stair-step: vertices stay on grid edges.
  Dual contouring places them on the crease: per crossed cube, minimise sum (n_i . (x - p_i))^2 over the
  edge crossings p_i and normals n_i, from the mass point with singular values below 0.1 dropped (else
  flat patches send vertices thousands of cells away), clamped to the cube. Bisect for the true
  crossings: an SDF is not linear along an edge near a corner. A corner whose cell has no sign change
  is lost, and the faces (hence non-manifold spots) are surface nets'. `examples/dual_contouring.py`.
- Example: `examples/isosurface_mesh.py` (`--selftest`, `--obj`). For three.js, load the OBJ or fill a
  BufferGeometry from the same vertex and face arrays.
