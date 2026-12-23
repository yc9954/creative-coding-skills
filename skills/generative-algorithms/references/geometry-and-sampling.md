# Sampling and geometry: Poisson-disc, Voronoi / Delaunay / Lloyd, circle packing, strange attractors

## Poisson-disc sampling (Bridson, SIGGRAPH 2007)
Random points with a guaranteed minimum distance `r` -- even but not gridded ("blue noise").
1. background grid, cell size `r / sqrt(n)` (n = dimensions) so each cell holds at most one sample;
2. first sample uniformly at random, put on the active list;
3. while the active list is not empty: pick a random active sample, try up to `k = 30` candidates
   uniformly in the annulus `[r, 2r]` around it; accept the first that is >= r from every sample in
   nearby cells (check a 5x5 cell neighbourhood in 2D); if all k fail, retire the sample.
- O(N) total; exactly 2N - 1 iterations of step 3.
- Sample the annulus uniformly by area: `d = r * sqrt(1 + 3u)` (not `r * (1 + u)`).
- Variable density: let `r` depend on position (image brightness, noise); the grid cell must then use
  the minimum r and the neighbourhood search the maximum r.
- Uses: seeds for flow fields, stippling/halftone (`examples/poisson_halftone.py`), tree/rock
  placement, Voronoi sites.

## Phyllotaxis: sunflowers, cones and the Fibonacci sphere

- Vogel's model (ABOP ch. 4, MathWorld): floret n at angle n alpha, radius c sqrt(n). The square root
  keeps the density even (nearest-neighbour distance about 1.69 c at every radius, our measurement).
- alpha = golden angle = pi (3 - sqrt 5) = 137.50776 deg = 360 (1 - 1/phi). Nearest neighbours are
  consecutive Fibonacci numbers apart and the pair grows outward: 34/55 around n = 100, 144/233 around
  n = 6000 (our measurement). ABOP: sunflower heads show 34/55 up to 144/233 visible spirals.
- Sensitivity: ABOP's figure compares 137.3, 137.5 and 137.6 deg; we measured the nearest-neighbour
  spread as 0.096 / 0.127 / 0.015 (golden) / 0.186. A rational turn (144 deg = 2/5) gives exactly 5
  spokes and the minimum spacing falls towards 0 as n grows; golden keeps 1.676 c (MathWorld: a Vogel
  spiral is a Delone set when the turn fraction is badly approximable).
- Cylinder (pineapples, cones): angle n alpha, height h n. Encyclic numbers of a Fibonacci pair satisfy
  n Dm - m Dn = +-1. For (m, n) the window of alpha has two hexagonal ends from equations 4.7, 4.10,
  4.12, 4.13: delta_m = pi (m + 2n) / (m^2 + mn + n^2), h = sqrt((delta_m^2 - delta_n^2) / (n^2 - m^2)),
  diameter 2 pi / sqrt(m^2 + mn + n^2). For (5, 8): 135.918 deg ((3, 5, 8) hexagon) to 138.140 deg
  ((5, 8, 13) hexagon, the pineapple), each scale touching six neighbours exactly.
- Fibonacci sphere (Gonzalez 2010): P = 2N + 1 points, latitude asin(2i / P), longitude 2 pi i / phi.
  Each point has its own latitude and equal-area bands hold equal counts. On 1500 random caps it
  estimated areas with 15% lower RMS and 22% lower max error than a cos-weighted lat-long grid with the
  same number of points (our measurement; Gonzalez reports at least 40% on his tests).
- Example: `examples/phyllotaxis.py` (`--angle 137.3 --single spokes.png`, `--selftest`).

## Voronoi, Delaunay, Lloyd relaxation
- **Voronoi** cell of a site = points closer to it than to any other site. **Delaunay** triangulation
  is its dual: connect sites whose cells share an edge; no site lies inside any triangle's circumcircle.
- Getting them: JS `d3-delaunay` / `delaunator`; Python `scipy.spatial.Delaunay` / `Voronoi`
  (scipy is *not* required here); pixel-exact Voronoi by brute-force nearest-site labelling
  (`examples/voronoi_lloyd.py`) or jump flooding on the GPU; small Bowyer-Watson in `js-snippets.md`.
- **Lloyd relaxation**: move each site to its cell's centroid, recompute, repeat (5-20 iterations).
  Random points -> evenly spaced, organic cells. Too many iterations -> hexagonal regularity (boring);
  stop early to keep some irregularity.
- **Weighted** Lloyd (centroids weighted by a density image) = Secord's weighted Voronoi stippling:
  cells shrink where density is high. Without weights, Lloyd erases any density bias you started with.
- Edges: pixels whose neighbour has a different label; shading by distance to the site gives depth.
- Delaunay triangles + per-triangle colour sampled from an image = low-poly art (`examples/low_poly.py`:
  Bowyer-Watson, Garland-Heckbert greedy insertion vs Sobel-edge and random points, flat vs linear colour).

## Circle packing
- **Random-placement / maximal radius** (`examples/circle_packing.py`): sample a centre, radius =
  min(distance to border, distance to every circle minus its radius minus gap), keep if >= rMin.
  Thousands of attempts; test candidates in vectorised batches.
- **Growth** variant: spawn circles at radius 0 and grow all of them each frame until they touch
  (good for animation).
- **Front-chain / Apollonian** packings are exact: see "Apollonian gaskets" below (`examples/apollonian.py`).
- Look: power-law size distribution (few big, many small); put detail (rings, patterns) inside big
  circles only; tiny gaps (2-3 px) read better than touching circles.
- For > ~5k circles use a spatial grid instead of testing all circles.

## Strange attractors (Paul Bourke's pages)
- Clifford: `x' = sin(a y) + c cos(a x)`, `y' = sin(b x) + d cos(b y)`.
  Sets: (-1.4, 1.6, 1.0, 0.7), (1.6, -0.6, -1.2, 1.6), (1.7, 1.7, 0.6, 1.2), (1.5, -1.8, 1.6, 0.9),
  (-1.7, 1.3, -0.1, -1.2), (-1.7, 1.8, -1.9, -0.4), (-1.8, -2.0, -0.5, -0.9).
- De Jong: `x' = sin(a y) - cos(b x)`, `y' = sin(c x) - cos(d y)`.
  Sets: (1.641, 1.902, 0.316, 1.525), (0.970, -1.899, 1.381, -1.506), (1.4, -2.3, 2.4, -2.1),
  (2.01, -2.53, 1.61, -0.33), (-2.7, -0.09, -0.86, -2.2), (-0.827, -1.637, 1.659, -0.943),
  (-2.24, 0.43, -0.65, -2.43), (-2, -2, -1.2, 2), (-0.709, 1.638, 0.452, 1.740).
- Render as a **density histogram** of 10^6-10^8 iterates with log tone mapping
  `log(1 + h) / log(1 + max)`; drawing points directly just saturates. Discard the first ~20-100
  iterates (transient). Colour by mean orbit speed or by iteration parity for extra structure.
- Not every random (a, b, c, d) is chaotic: reject parameter sets whose histogram covers too few pixels
  (fixed point / cycle) and retry. Example: `examples/strange_attractor.py --kind clifford|dejong`.

## Henon attractor and Chirikov's standard map (2D chaotic maps)
- Henon: x' = 1 - a x^2 + y, y' = b x; classical a = 1.4, b = 0.3. det J = -b everywhere, so areas shrink by
  0.3 per step; it is invertible (x = y'/b, y = x' - 1 + a x^2). Fixed points solve a x^2 + (1 - b) x - 1 = 0
  with y = b x (0.6314, 0.1894 and -1.1314, -0.3394). Wikipedia gives box-counting dimension 1.261 +- 0.003
  and correlation dimension 1.21 +- 0.01; we measured 1.240 (10^7 points, boxes 1/16..1/512) and 1.202. The
  exponents 0.421 and -1.625 sum to ln 0.3 exactly (our measurement). Small a settles on a fixed point.
- Standard map (Chirikov and Shepelyansky, Scholarpedia): p' = p + K sin x, x' = x + p' (mod 2 pi). Area-
  preserving and time-reversible. K = 0 is integrable; invariant (KAM) curves fence momentum until the
  golden-mean curve (rotation number (sqrt5 - 1)/2) breaks at K_g = 0.971635; beyond that orbits wander
  (momentum range 4.6 at K = 0.9 vs 30.7 at K = 1.2 over 20000 steps, our measurement). For K > 4 the
  diffusion rate is about K^2/2 (64.2 vs 67.5 at K = 11.62; it oscillates, 0.65x at K = 10, 1.37x at
  K = 20) and the entropy about ln(K/2) (1.620 vs 1.609 at K = 10).
- Drawing: Henon as a density of 10^6-10^7 iterates from many parallel starts; the standard map as a phase
  portrait, one colour per orbit, x and p both wrapped to [0, 2 pi): islands show as nested closed curves,
  chaos as speckle.
- Example: `examples/chaotic_maps.py` (`--single standard.png --kind standard --param 0.97`).

## Ikeda map (optical ring cavity)
- Ikeda (1979) modelled light circulating in a nonlinear optical resonator: z' = 1 + u z exp(i t) with
  t = 0.4 - 6 / (1 + |z|^2) (Wikipedia's code), i.e. x' = 1 + u_x (x cos t - y sin t), y' = u_y (x sin t + y cos t).
  Each turn rotates the field by an intensity-dependent angle, loses a fraction (u) and adds the laser input (1).
- det J = u_x u_y (Oliveira, arXiv 2408.11254), so u_x = u_y = 1 is area-preserving. At u = 0.9 the spiral
  attractor has exponents 0.5087 and -0.7194, summing to 2 ln 0.9; Kaplan-Yorke dimension 1.707 (our measurement).
  |z' - 1| = u |z| traps everything in |z - 1| <= u / (1 - u) (our derivation).
- Cascade at u_y = 0.6 from (0.2, 0.3): flip points (Newton on f^p, multiplier -1) at u_x = 0.32219133,
  0.58704814, 0.65450919, 0.66935672, 0.67251447, 0.67319265; ratios 3.93, 4.54, 4.70, 4.66 toward 4.669. The
  paper's Table 1 lists all but 0.654509 and prints phi = 0.6, which gives period 1 throughout; phi = 6 fits.
- Drawing: densities of ~10^6 iterates from random starts (log tone map); a bifurcation diagram by sweeping u_x
  in parallel; a (u_x, u_y) plane coloured by the largest exponent shows shrimp-shaped periodic windows.
- Example: `examples/ikeda.py` (`--single ikeda.png --u 0.9`).

## Halvorsen and Aizawa (Langford) flows
- Halvorsen (MathWorld, Sprott's "Elegant Chaos"): x' = -a x - 4 y - 4 z - y^2 and its two cyclic shifts.
  Cyclic symmetry makes a three-armed attractor; the line x = y = z is invariant with u' = -(a + 8) u - u^2
  (equilibria 0 and -(a + 8)); divergence -3a. At a = 1.4 we measured exponents 0.685, -0.008, -4.877
  (arXiv 2603.15155 gives about 0.696 as a rough proxy), Kaplan-Yorke 2.139; a = 1.3 from (-6.4, 0, 0) works too.
- Aizawa / Langford (MathWorld "Langford System"; Langford 1984, torus bifurcations): x' = (z - b) x - d y,
  y' = d x + (z - b) y, z' = c + a z - z^3/3 - (x^2 + y^2)(1 + e z) + f z x^3 with b .7 c .6 d 3.5 e .25 f .1.
  In polar form r' = (z - b) r, theta' = d; the z axis is invariant (z settles at 1.943 there). a = 0.8 is a
  torus (two zero exponents), a = 0.95 chaotic (0.091, 0.005, -0.332, our measurement). The f term breaks
  rotation symmetry; with f = 0 a rotated start gives a rotated orbit.
- Circulant flows (Rajagopal, Nazarimehr, Jafari, Sprott 2025): x' = a x + b (y + z) y z + c y z cycled, a = -1/18,
  b = c = -1; the origin is stable (-1/18 x3), equilibrium (0.21307, 0.21307, -1.16540) has eigenvalues -0.3594
  and 0.0964 +- 0.3785 i, and its cyclic images are equilibria too.
- Example: `examples/aizawa_halvorsen.py` (`--single aizawa.png --kind aizawa`).

## Roessler and Thomas flows (chaos beyond Lorenz)
- Roessler: x' = -y - z, y' = x + a y, z' = b + z (x - c); Roessler's values a = b = 0.2, c = 5.7, also
  a = b = 0.1, c = 14 (Brown AM34 notes). Equilibria x = (c +- sqrt(c^2 - 4ab))/2, y = -x/a, z = x/a. One
  band folds over itself; successive x maxima make a one-humped map (slopes 1.37 / -2.73 here). With
  a = b = 0.1 the c sweep shows period doubling: one point at c = 4 and a period-six window at c = 12.8
  (Wikipedia), two points at c = 6 (our run). Spectrum at 0.2 / 0.2 / 5.7: 0.072, 0.000, -5.38 per s (our
  measurement); their sum equals the mean divergence a + <x> - c.
- Thomas: x' = sin y - b x, y' = sin z - b y, z' = sin x - b z. Cyclic in x -> y -> z, so equilibria lie on
  x = y = z with b x = sin x; the origin turns unstable at b = 1 (largest eigenvalue 1 - b), Hopf
  bifurcations sit at b = 0.329 and 0.1198 (arXiv 2408.09525), where b = -cos(x)/2 meets b x = sin x
  (0.32899, 0.11991, 0.06937 solved here). The divergence is -3 b, so the exponents sum to -3 b exactly;
  the paper lists 0.0763 at b = 0.1 (we measured 0.059 over 3000 s). At b = 0 there is no dissipation and
  the orbit wanders like Brownian motion through the lattice of equilibria (x, y, z in pi Z) with rms
  speed sqrt(3/2) = 1.2247 (1.216 over 5000 s here): "labyrinth chaos".
- Drawing: splat thousands of parallel trajectories (after ~30-100 s of transient) into a 2D histogram
  with a percentile tone map; a period-doubling diagram runs one trajectory per column and plots its
  coordinate maxima.
- Example: `examples/chaotic_flows.py` (`--single thomas.png --kind thomas --param 0.19`).

## Schottky groups and Indra's pearls
- Moebius maps z -> (alpha z + beta)/(gamma z + delta) send circles to circles. A Schottky group pairs 2g
  disjoint circles with g maps, each taking the outside of one circle onto the inside of its partner
  (Wikipedia); the group is free and its limit set is perfect, nowhere dense and of measure zero.
- A pairing map from circle (P, r) to circle (Q, s): z -> Q + s r e^{it}/(z - P) (our derivation; t twists).
  For a matrix [[a, b], [c, d]] with det 1, the "isometric circles" |c z + d| = 1 and |c z - a| = 1 are
  such a pair.
- Drawing (Indra's Pearls, ch. 5): depth-first search over reduced words (never a next to A); the word
  x1..xn owns the disc x1..x(n-1)(D[xn]), nested in its parent's; stop and draw when the radius is under
  eps. There are 4 * 3^(n-1) words of length n, so eps, not a fixed depth, keeps the count sane.
- Indra's necklace: when neighbouring circles touch and the commutator a b A B has trace -2 (parabolic),
  the dust closes up into a curve. The pair a = [[sqrt2, 1], [1, sqrt2]], b = [[sqrt2, i], [-i, sqrt2]]
  (quoted from the book in the Luxembourg report) has kissing isometric circles at +-sqrt2, +-i sqrt2 and
  keeps the unit disc, so its necklace is the unit circle (our measurement: 2012 discs all on it).
- Measured here: four circles of radius 0.68 at +-1, +-i give a limit set of box dimension about 0.64
  (our measurement, crude); disc area falls 1.15 -> 0.02 -> 3e-4 from word length 2 to 6.
- Example: `examples/schottky.py` (`--single pearls.png --kind kissing`, `--selftest`).

## Droste effect (straight and twisted, Escher's Print Gallery)
- A Droste picture contains itself at a scaling factor s: picture(s z) = picture(z). Pulled back over the
  complex exponential (look at picture(exp(w))) it becomes doubly periodic: ln s across (one zoom) and 2 pi
  up (one turn); the Leiden project says the horizontal period is exactly the natural log of the scaling
  factor, and that Escher's four straight sketches for Print Gallery give s = 256.
- Twist: make the diagonal period ln s + 2 pi i the new "one turn" and roll the strip back up. Per output
  pixel: w = log z_out, w_in = w (ln s + 2 pi i)/(2 pi i), colour = picture(exp(w_in)) (our derivation). The
  map is conformal, has no seam on the branch cut, and turns source rays into log spirals at
  atan(ln s / 2 pi) to the radius (41.4 degrees for s = 256).
- The twisted picture repeats under a zoom exp(4 pi^2 L/(L^2 + 4 pi^2)) combined with a turn
  2 pi L^2/(L^2 + 4 pi^2), L = ln s (our derivation): s = 256 gives 22.58 and 157.6 degrees; s = 227 gives 22.4
  and 153.8 degrees, against the paper's "rotation of 154 degrees and a scaling of about 22" for its
  twisted cruise ship.
- Source: either a procedural picture built from frac(log_s max(|x|, |y|)) and the angle (exactly
  self-containing, as here), or a photo with a frame: reduce Re(w_in) into [ln r0, ln r0 + ln s) and sample
  the photo's ring between radii r0 and s r0. Escher left the centre blank; the mathematics fills it.
- Example: `examples/droste.py` (`--single spiral.png --s 256`, `--selftest`).

## Integer sequences as pictures (Recaman, Thue-Morse, Collatz)
- Recaman (OEIS A005132): a(0) = 0; a(n) = a(n-1) - n if that is non-negative and not yet used, else
  a(n-1) + n: 0, 1, 3, 6, 2, 7, 13, 20, 12, 21, 11, ... It is not a permutation (42 = a(20) = a(24)), and
  OEIS reports 852655 still missing after 10^612 terms (after 10^6 terms the smallest missing number is
  1355, our measurement). Draw jump n as a semicircle over the number line, alternating above and below;
  Sloane calls it his favourite sequence to listen to, so it also makes a melody (one note per term).
- Thue-Morse: t(n) = parity of the 1 bits of n; also "append the complement" and the morphism 0 -> 01,
  1 -> 10; t(2n) = t(n), t(2n+1) = 1 - t(n). It has no cube www and no overlap x w x w x; the square
  010 010 first starts at bit 16. Split 0..2^(k+1)-1 by t and the two halves have equal sums of j-th
  powers for every j <= k (Prouhet-Tarry-Escott: 0 + 3 + 5 + 6 = 1 + 2 + 4 + 7). As turtle commands
  (0 step, 1 turn 60 degrees) it draws a curve converging to the Koch curve: after 4^j symbols the end
  point is (3^(j-1) - 3)/2 steps away, so 4x the symbols reach 3x as far (our measurement).
- Collatz (3n + 1): n -> n/2 if even, 3n + 1 if odd. 27 takes 111 steps (41 odd) and peaks at 9232; the
  record stopping times below 10^1..10^6 sit at 9, 97, 871, 6171, 77031, 837799 (19, 118, 178, 261, 350,
  524 steps). Memoise on values below the start to get all of 1..10^6 in about 10 s of Python.
- The "coral" or seaweed: walk each orbit from 1 out to n and bend by a small angle that depends on the
  parity of each value (+0.13 rad even, -0.26 rad odd here, our choice); orbits share their tails, so
  log-accumulating the drawn pixels makes thick trunks and thin fronds.
- Example: `examples/integer_sequences.py` (`--single recaman.png --kind recaman --terms 120`, `--kind coral`).

## Circle inversion, Steiner chains and the Pappus chain
- Inversion in the circle (c, k): p -> c + k^2 (p - c)/|p - c|^2. It is its own inverse, swaps inside and
  outside, keeps angle sizes but flips their sign (the complex form is z -> 1/conj(z) for the unit circle,
  which sends the cross ratio to its conjugate), and two inversions in concentric circles r1, r2 make a
  dilation by (r2/r1)^2.
- Lines and circles: a circle through c goes to a line parallel to its tangent at c (at distance k^2/(2 rho)
  along its axis); a circle missing c goes to a circle with centre c + s (o - c) and radius |s| rho,
  s = k^2/(|o - c|^2 - rho^2) (our derivation; the page's formula did not render). A circle crossing the
  inversion circle at right angles maps onto itself.
- Steiner chain: n equal circles between radii a and R close up in m turns when
  R/a = (1 + sin(pi m/n))/(1 - sin(pi m/n)) (our derivation from the page's R = r + 2 rho and the sine of
  theta = 180/n degrees; 9 circles need R/a = 2.0396). Invert the ring in a circle centred inside the inner
  circle to get a chain between two non-concentric circles. Steiner's porism: it then closes from any start.
  The centres lie on an ellipse with foci at the two given centres and distance sum r_alpha + r_beta, and the
  touching points of neighbours lie on one circle (all to 1e-15 here).
- Pappus chain: arbelos A = (0, 0), B = (1, 0), C = (r, 0). Inversion at A turns the AB and AC circles into
  the lines x = k^2 and x = k^2/r; the chain is equal circles of diameter k^2 (1/r - 1) stacked on the
  midline, the CB circle being the one on the axis. Invert back: the n-th centre is n diameters above AB.
- Raster art: for each pixel q look up the picture at invert(q) (pull back, never push forward, or the
  image tears); tiles shrink toward c and straight grid lines become circles through c.
- Example: `examples/circle_inversion.py` (`--single steiner.png --n 7 --turns 2`, `--selftest`).

## Lorenz attractor (a chaotic flow, not a map)
- `dx/dt = sigma (y - x)`, `dy/dt = x (rho - z) - y`, `dz/dt = x y - beta z`; Lorenz's sigma 10, rho 28,
  beta 8/3 (Bourke also lists 28, 46.92, 4). Bourke's sample code steps with forward Euler at h = 0.01 and
  skips the first 100 steps; RK4 at dt 0.005-0.01 costs four field calls and is far more accurate
  (measured order 4.03 from a point on the attractor; Euler is order 1).
- Equilibria: the origin, and for rho > 1 C+- = (+-sqrt(beta (rho - 1)), +-sqrt(beta (rho - 1)), rho - 1).
  C+- lose stability in a subcritical Hopf bifurcation at rho_H = sigma (sigma + beta + 3)/(sigma - beta - 1)
  = 470/19 = 24.74 (Harvard and UFL notes; an eigenvalue bisection gives the same to 1e-9). Below rho = 1
  everything falls to the origin; at rho = 15 starts settle on C+ or C-.
- The divergence is -(sigma + 1 + beta) = -41/3 everywhere, so volumes shrink as exp(-41 t / 3): the
  determinant of the 1 s tangent map matches to 1e-7. (x, y, z) -> (-x, -y, z) maps solutions to solutions,
  bit for bit in floating point.
- Lyapunov spectrum by Benettin's method (three tangent vectors, QR every step, 300 s): 0.910, -0.001,
  -14.58 per second, summing to -41/3 (our measurement). Kaplan-Yorke dimension 2 + l1/|l3| = 2.062,
  matching Wikipedia's 2.06 +- 0.01. Starts 1e-8 apart separate by 1 after about 17 s (ln(1e8)/l1 = 20 s).
- Lorenz map: plot each maximum of z against the previous one; the points lie on a thin tent-like curve
  with a cusp at z = 38.55 and slopes 1.38 and -1.40 (our measurement), so it stretches like the tent map.
  A maximum above the cusp predicts a switch to the other lobe next time in 99.9% of 1320 cases (our
  measurement of Lorenz's cut-off remark).
- Drawing: integrate thousands of starts in parallel (vectorised RK4), discard 3 s, splat the x-z
  projection into a histogram and scale by the 99.5th percentile; a rho sweep of z maxima / rho from 20 to
  240 shows chaotic bands broken by periodic windows and period-doubling branches (seen in the render,
  window positions not measured).
- Example: `examples/lorenz.py` (`--single butterfly.png --rho 28`, `--selftest`).

## Iterated function systems, the chaos game and fractal flames
- **IFS**: a few contracting maps; the attractor is the shape equal to the union of its images. Chaos
  game: start anywhere, apply map i with probability p_i, plot, repeat; drop the first ~20 points.
  Run thousands of walkers in parallel with numpy (1M points in well under a second here).
- **Polygon chaos game**: jump a ratio r towards a random vertex. Triangle, r = 1/2: Sierpinski
  triangle (box dimension log 3 / log 2 = 1.585, measured 1.585). Square, r = 1/2: fills the square;
  forbid choosing the same vertex twice and it becomes a fractal of dimension 1.585 too (three choices,
  half size; our derivation, measured 1.585).
- **Barnsley fern** (Wikipedia's table, x' = a x + b y + e, y' = c x + d y + f):
  (0, 0, 0, 0.16, 0, 0; p 0.01) stem, (0.85, 0.04, -0.04, 0.85, 0, 1.6; 0.85) the fern shrunk and
  turned, (0.2, -0.26, 0.23, 0.22, 0, 1.6; 0.07) left leaflet, (-0.15, 0.28, 0.26, 0.24, 0, 0.44; 0.07)
  right leaflet. Attractor about x -2.18..2.66, y 0..10 (our measurement).
- **Probabilities**: p_i in proportion to abs(det) of map i's linear part (floor 0.01) gives 0.01 / 0.76 /
  0.11 / 0.11 for the fern, close to Barnsley's; equal p_i covered only 47% of the fern's cells after 1M
  points (our measurement).
- **Fractal flames** (Draves and Reckase): map i = post-affine( sum_j v_ij V_j( a x + b y + c, d x + e y + f ) );
  variations V_j from the paper's table (linear, sinusoidal, spherical, swirl, horseshoe, polar,
  handkerchief, heart, disc, spiral, hyperbolic, diamond, julia, fisheye, ...), with theta = atan2(x, y).
  Colour index c = (c + c_i) / 2 per step. Histogram of colour sums and hits alpha; display each pixel
  scaled by log(alpha) / alpha, then gamma ~2.2; vibrancy 1 applies gamma through alpha and keeps
  saturation (0.91 vs 0.70 mean saturation at vibrancy 0, our measurement). Supersample 2-3x and
  shrink. flam3 adds density estimation (blur wider where hits are sparse) and a final transform.
- Random flames: 3 maps with 2 variations each and colour indices 0, 0.5, 1; most draws collapse, so
  search seeds and keep those that light 12-55% of the frame.
- Example: `examples/ifs_flames.py` (`--flame-seed 7 --flame flame.png --size 1200`, `--selftest`).

## Domain colouring (complex functions)

- Wikipedia "Domain coloring" (term coined by Frank Farris): colour each z by w = f(z), hue from arg w and
  lightness from |w|. The page's HSL scheme at full saturation: 0 black, infinity white, 1 green,
  -1 magenta, sixth roots of unity green, cyan, blue, magenta, red, yellow (hue = arg + 120 deg). The
  lightness should be continuous and increasing with 1/f as light as f is dark; (2/pi) atan |w| does it
  (L(1/w) = 1 - L(w)), which is reading the height on the Riemann sphere.
- Bands: lightness repeating every doubling of |w| (log2 |w| mod 1) and every 1/n turn of the phase. For
  analytic f the two families of level lines cross at right angles with equal spacing (Cauchy-Riemann;
  checked to 1e-9).
- Argument principle (Wikipedia): the winding of f round a closed curve is zeros minus poles inside, so the
  hue runs k times round a zero of order k and backwards round a pole (read back from pixels: +1, +2, +3,
  -1, -2). Near a zero of order k the modulus bands come k times as often.
- Essential singularities such as exp(1/z) take every hue and lightness in any small disc (our measurement).
- HSL is not perceptually even; the page suggests Lab-type spaces. An OKLab circle at fixed lightness and
  chroma keeps luminance within 0.137-0.166 against 0.072-0.928 for HSL (our measurement).
- Example: `examples/domain_coloring.py` (`--f "(z**3 - 1) / (z**2 + 1j)" --single f.png --scheme oklab`).

## Escape-time fractals: Mandelbrot, Julia, Burning Ship, Newton

- Escape time: per pixel iterate z -> z^2 + c (Mandelbrot: z0 = 0, c = pixel; Julia: z0 = pixel, c fixed)
  until abs(z) > R or max_iter. Points that never escape are inside; the rest are coloured by the count.
- Smooth count: nu = n + 1 - log2(log abs(z)) removes the bands, but only with a large bailout (R = 2^16);
  with R = 2 the bands stay. Neighbouring pixels then differ by 0.004 instead of 1, and moving the bailout
  from 2^16 to 2^20 shifts nu by under 1e-4 (our measurement).
- Histogram colouring: hue = fraction of escaped pixels with a lower count, so the palette spreads evenly
  and does not shift when max_iter grows (hue change 0.0014 from 300 to 600 iterations, our measurement).
- Distance estimate: carry dz along (Mandelbrot dz -> 2 z dz + 1, Julia dz -> 2 z dz with dz0 = 1); the
  standard estimate b = 2 abs(z) log abs(z) / abs(dz) satisfies b/4 <= distance <= b (Koebe 1/4 theorem).
  Checked exactly on Julia c = 0 (the unit disc, ratio 0.45-0.50) and c = -2 (the segment [-2, 2], ratio
  0.25-0.50 near the set, our measurement). Shade by b / pixel size so filaments thinner than a pixel stay
  visible.
- Interior shortcuts: the main cardioid (q = (x - 1/4)^2 + y^2, q (q + x - 1/4) <= y^2 / 4) and the period-2
  bulb ((x + 1)^2 + y^2 <= 1/16) catch about 91% of inside points in the full view; a periodicity check
  (save z every 20 steps, stop when it comes back within 1e-13) catches cycles elsewhere. Together the full
  view costs about 5% of plain iteration (our measurement).
- Julia sets: connected when c is in the Mandelbrot set, dust otherwise (outside c leave no pixels). Inverse
  iteration (z -> +/- sqrt(z - c), random sign) draws the boundary fast but misses the deep cusps.
- Burning Ship: z -> (abs(x) + i abs(y))^2 + c; not mirror symmetric (20% of pixels differ from the mirror
  image), but on the real axis it equals the Mandelbrot slice [-2, 1/4]. Plot with y flipped.
- Newton fractals: z -> z - a p(z) / p'(z); colour by the root reached and shade by steps. For z^3 - 1 each
  basin is a third of a centred disc and almost every boundary pixel touches all three basins (Wada
  property). z^3 - 2z + 2 has an attracting cycle 0 -> 1 -> 0, so a quarter of the view never converges.
- Double precision runs out around a view width of 1e-13; deeper zooms need perturbation theory with one
  high-precision reference orbit. For the 3D cousin see the Mandelbulb in the glsl-shaders skill.
- Example: `examples/escape_time.py` (`--kind julia --c -0.8+0.156j --single out.png --size 1200`, `--selftest`).

## Apollonian gaskets

- Curvature k = 1/r, negative for the circle that encloses the other three; w = k z for centre z.
  Descartes: (k1 + k2 + k3 + k4)^2 = 2 (k1^2 + k2^2 + k3^2 + k4^2); the same holds for the w's (complex
  Descartes theorem, Lagarias, Mallows and Wilks).
- First four circles: place three tangent circles by the triangle of radius sums, then
  k4 = k1 + k2 + k3 +/- 2 sqrt(k1 k2 + k2 k3 + k3 k1) (minus: the enclosing circle) and
  w4 = w1 + w2 + w3 +/- 2 sqrt(w1 w2 + w2 w3 + w3 w1), choosing the w sign that makes circle 4 tangent.
- Everything after that: swap one circle of a quadruple, k' = 2 (k1 + k2 + k3) - k and
  w' = 2 (w1 + w2 + w3) - w (Graham et al., eq. 3.11). Recurse from the newest circle only; each circle
  appears once and curvatures grow, so stop at k > kmax. 8259 circles up to k = 2000 for (-1, 2, 2, 3).
- Integral gaskets: (-1, 2, 2, 3) with the outer circle at 0 gives integer k and Gaussian-integer w for
  every circle; curvatures fall in 8 classes mod 24 (2, 3, 6, 11, 14, 15, 18, 23; our measurement on
  166k circles). Other roots from the page: (-6, 10, 15, 19), (-6, 11, 14, 15).
- Size law: the number of circles with k <= x grows like x^1.3057 (the Hausdorff dimension; fitted
  1.3061 with N ~ 0.40 x^1.3057 for (-1, 2, 2, 3), and the uncovered area shrinks like x^-0.70; our
  measurements). Draw with a small gap so tangencies read, and colour by log k.
- Three equal circles: inner radius = (2 sqrt 3 - 3) of the outer; the gasket is 3-fold symmetric.
- Group view: the swap of circle i is the inversion in the dual circle through the three tangency
  points of the other circles (tangency of a and b at (w_a + w_b) / (k_a + k_b)). Random inversions in the
  four dual circles (never the same one twice) draw the gasket as points; if three tangency points are
  collinear the dual "circle" is a line (reflection), so use another quadruple.
- Example: `examples/apollonian.py` (`--curvatures -6 10 15 19 --svg gasket.svg`, `--triple 2 3 5 --single g.png`, `--selftest`).

## Hyperbolic tilings in the Poincaré disc
- Model: the open unit disc with metric ds^2 = 4|dz|^2 / (1 - |z|^2)^2. Geodesics are diameters and
  circle arcs that meet the unit circle at right angles. Isometries are Mobius maps
  e^{i phi}(z - a) / (1 - conj(a) z); use z -> (z + a)/(1 + conj(a) z) to pan without distortion.
- A regular tiling {p,q} (p-gons, q meeting at each vertex) is hyperbolic only when (p-2)(q-2) > 4.
- Fundamental triangle: angles pi/p at the centre, pi/q at the vertex, pi/2 at the edge midpoint.
  Distance from the centre to an edge midpoint: om = arccosh(cos(pi/q) / sin(pi/p)). The edge's mirror is
  the circle centred on the real axis at c = (1 + t^2)/(2t), radius R = c - t, with t = tanh(om/2);
  it is orthogonal to the unit circle because c^2 - 1 = R^2.
- Per-pixel fold (shader-friendly): repeat { if Im z < 0: conjugate; if arg z > pi/p: reflect in the
  line at angle pi/p; if |z - c| < R: invert, z = c + R^2 / conj(z - c) } until nothing changes. Count the
  inversions and reflections for colour; the folded point's distance to each mirror gives edge lines.
- Growth: tiles per layer rise by a fixed ratio (about 2.618 for {7,3}), so polygon-by-polygon drawing
  explodes; folding costs one short loop per pixel and needs no tile list.
- Example: `examples/hyperbolic_tiling.py` (`--selftest`, `--p 5 --q 4 --size 800` for one disc).

## Photomosaics (image mosaics)
- Reduce every tile and every target cell to a signature: the mean colour (k = 1), or a k x k grid of
  mean colours (k = 3 keeps where the tile is dark or bright). Cost = squared distance between signatures;
  for N cells and M tiles build it in one matrix product: |a|^2 + |b|^2 - 2 a.b.
- Matching: nearest per cell is fast but reuses a few tiles everywhere (flat bands of one tile). For each
  tile at most once, the best total is the assignment problem (Hungarian method, O(N^2 M)); a greedy fill
  is a fallback, and filling cells far from mid-grey first helps it (Wolfram blog). Need M >= N; a few
  times more tiles than cells gives the solver room.
- Colour fix (Finkelstein & Range): shift each tile so its mean equals the cell mean; where the shift would
  clip, shift as far as it fits and then scale toward the clipping end. Blend the fixed tile with the raw
  one (0.3-0.7) so tiles still read as themselves.
- Use your own photos by centre-cropping to squares and resizing to the tile size; a pool with few colours
  near the target needs more correction.
- Example: `examples/photomosaic.py` (`--selftest`, `--target pic.jpg --tiles-dir folder/ --cols 40`).

## Fourier epicycles (drawing with circles) and spirographs
- A closed path sampled at N points is a list of complex numbers z_n = x_n + i y_n. The DFT
  c_k = (1/N) sum_n z_n e^{-2 pi i k n / N} gives one arm per k: radius |c_k|, start angle arg c_k, and
  f_k turns per loop, z(t) = sum_k c_k e^{i f_k t}. Chain the arms tip to tail; the last tip is the pen.
- Use the signed frequency f_k = k for k <= N/2 and k - N above. Unsigned k still hits every sample but
  whirls between them (3Blue1Brown indexes the arms ..., -2, -1, 0, 1, 2, ...).
- c_0 does not turn: it is the drawing's centre of mass. Moving the drawing changes only c_0, turning it
  multiplies every c_k by e^{i theta}, starting elsewhere multiplies c_k by e^{2 pi i k m / N} (radii
  stay), and drawing it backwards swaps c_k with c_{-k}.
- Draw largest arm first (Coding Train #130 sorts by amplitude). Keeping the K largest arms is also the
  best K-arm fit at the samples: the mean squared error equals the dropped sum of |c_k|^2 (Parseval).
- Resample a mouse drawing by arc length before the DFT. Each sample counts as equal time, so where the
  hand slowed the pen would crawl and elsewhere race, and a few arms cut the fast stretches.
- Corners ring: a jump in the path overshoots by about 9% of the jump whatever K is (Gibbs; the peak of
  a square wave's partial sums tends to (2/pi) Si(pi) = 1.1790). Multiply arm k by
  sinc(f_k / (K_max + 1)) (Lanczos sigma) to damp it to ~2%.
- Separate DFTs of x and y (real signals; the challenge's first version) work too, but their
  coefficients come in conjugate pairs, so they take 2N arms for what N complex arms draw.
- Animation: advance t by 2 pi / N per frame and the path is redrawn once every N frames.
- Spirograph (hypotrochoid: wheel r inside ring R, pen at d from the wheel's centre):
  z = (R - r) e^{i theta} + d e^{-i (R - r) theta / r}, i.e. exactly two arms. With R/r = p/q in lowest
  terms it closes after q turns; sampled over that, its DFT has arms only at +q and -(p - q). R = 2r gives
  an ellipse with semi-axes r + d and r - d; d = r gives a hypocycloid with cusps.
- Example: `examples/fourier_epicycles.py` (`--selftest`, `--seed` picks the spirograph wheels).

## Guilloché (engine-turned security patterns)

- What it is: fine machine-engraved line patterns on watch dials, certificates and banknotes, cut by
  rose engines, straight-line engines and geometric lathes; MathWorld calls them spirograph-like curves
  framed between an inner and an outer envelope, built from nested sums and products of sinusoids.
- Band rosette (Pegg's construction, Peters' rings): envelopes r_in(t) = R_in + a_in sin(f_in t) and
  r_out(t) = R_out + a_out sin(f_out t + p); curve i of N is
  r_i(t) = r_in + (r_out - r_in)(1 + sin(m t + 2 pi i / N)) / 2. Every curve touches both edges; any two
  cross exactly 2m times per turn; the N curves average to the middle of the band (the phase-shifted sines
  sum to 0). Stack bands whose edges are shared for a full rosette.
- Geometric lathe: z(t) = sum_k a_k exp(i (n_k t + p_k)), one term per wheel. Integer n_k close after one
  turn; rotational symmetry = gcd(n_k - n_1); a wheel at 7/3 closes after 3 turns. Copies with the small
  wheels advanced in phase give the dense engraved look.
- Rose engine: radius R - j step + A cam(k t + j dphase) for passes j; a k-lobe cam gives k lobes per pass.
  Neighbouring passes come closest at step - 2A |sin(dphase / 2)|; below zero they cross into a basket weave.
- Straight-line engine: y_j(x) = j d + A sin(2 pi x / L + j dphi); closest approach d - 2A |sin(dphi / 2)|,
  the spacing to keep for a pen plotter.
- Moiré is the anti-copy idea: lines of period p sampled on a grid of pitch s show a beat at
  |1/p - 1/s| folded into the sampling band (checked by FFT on four settings, our measurement).
- Example: `examples/guilloche.py` (`--svg rosette.svg`, `--selftest`).

## Torus knots and tubes along curves

- Wikipedia "Torus knot": the (p, q) knot winds p times round the torus axis and q times round the tube;
  coprime p, q give a knot, otherwise a link of gcd(p, q) loops; (p, q) = (q, p); p or q = +-1 is the
  unknot; (2, 3) trefoil, (2, 5) cinquefoil; crossing number min((p - 1) q, (q - 1) p).
- Curve: x, y = (R + r cos(q phi)) (cos, sin)(p phi), z = r sin(q phi). Down the z axis it shows (p - 1) q
  crossings (checked for six knots), the minimum when p < q; (3, 2) drawn the same way shows 4 for the
  trefoil. It turns onto itself by 360/q degrees about the axis. The (2, q) drawings alternate over and
  under, (3, 4) and (3, 5) do not (our measurements).
- Links: the formula with gcd g > 1 retraces one loop g times. On the torus the link is q a - p b = 0
  mod 2 pi, so draw g copies of the (p/g, q/g) loop with the tube angle shifted by -2 pi k / (g p/g).
- Tube frames: the Frenet frame is undefined where curvature vanishes and can jump there (Hanson TR407);
  a rotation-minimising (parallel transport) frame does not twist. Double reflection (Wang et al. 2008)
  steps it with two reflections and is fourth-order accurate (order 4.07 on a helix with a known exact
  frame, our measurement). On a closed curve the frame returns turned by a closing angle (64 deg on a
  (3, 7) knot); spread it evenly along the loop (Hanson) and the tube closes without a seam.
- Example: `examples/torus_knots.py` (`--p 3 --q 7 --single knot.png`, `--obj knot.obj`, `--selftest`).

## Fractal dimension by box counting

- Box counting (Wikipedia "Minkowski-Bouligand dimension"): cover the set with a grid of boxes of side e,
  count the boxes N(e) it touches; the dimension is the limit of log N / log(1/e). Smooth curves give 1,
  regions 2 (measured: circle 0.991, disc 1.981). For sets satisfying the open set condition it equals the
  Hausdorff dimension; adding countably many points can change it.
- Self-similar sets made of N copies scaled by 1/s have dimension log N / log s; this reproduces the page's
  list (Wikipedia "List of fractals by Hausdorff dimension"): Cantor 0.6309, Koch 1.2619, Sierpinski triangle
  1.5850 (also Pascal's triangle mod 2), carpet 1.8928, Vicsek 1.4649 (log 5/log 3 = 1.46497, truncated),
  Menger sponge 2.7268, quadratic Koch type 2 (Minkowski sausage) 1.5000.
- Practice (the page gives only the limit; the fit is our step): fit the slope of log N against log(1/e).
  With boxes aligned to the construction the counts are exact powers (carpet 8^k, Vicsek 5^k, Menger 20^k
  in 3D). A drawn Koch curve measured 1.2737 with boxes 3 to 81 px on 6561 px, but 1.083 at 1 to 3 px (the
  pixels look like a plain curve). Powers of 2 on a base-3 carpet gave 1.8646. The Minkowski sausage needs
  its own grid origin and boxes a few times its finest segment: 1.5019 aligned vs 1.4714 fitted to the
  bounding box (our measurements).
- Koch snowflake: each step multiplies the length by 4/3 while the area approaches 8/5 of the starting
  triangle (1.59959 after 9 steps; our derivation, the snowflake page was not opened).
- Example: `examples/fractal_dimension.py` (`--koch 6 --single koch.png`, `--selftest`).

## Isometric projection, 2:1 pixel art and voxel scenes

- True isometric (Wikipedia "Isometric projection"): turn 45 degrees about the vertical, then tilt by
  arcsin(tan 30 deg) = arctan(1/sqrt 2) = 35.264 deg; the axes are equally foreshortened (by sqrt(2/3) =
  0.8165, our derivation) and 120 degrees apart. The page's matrices did not render; ours reproduce both
  properties to 1e-12.
- Games and pixel art use 2:1 dimetric (Wikipedia "Isometric video game graphics"): ground axes at
  arctan(1/2) = 26.565 deg, axis angles 116.565 / 116.565 / 126.870, because a 30-degree line has no neat
  pixel pattern. Rasterised, a 2:1 line steps exactly 2 pixels per row; a 30-degree line mixes 1 and 2
  (mean 1.737, our measurement).
- Screen u = (x - y) TW/2, v = (x + y) TW/4 - z TW/2 (TW = tile width). On the ground (z = 0) this inverts
  to x = (a + b)/2, y = (b - a)/2 with a = u / (TW/2), b = v / (TW/4); floor gives the tile under the mouse.
  Tiles of TW x TW/2 then cover the screen exactly once (area TW^2/4 each). The page also shows a
  "virtual grid" version of the same idea (not used here).
- Depth: both views send (1, 1, 1) to a point, so (x, y, z) and (x + 1, y + 1, z + 1) overlap exactly
  (the page: depth "cannot be determined locally", the Penrose stairs). Painter's algorithm: draw cubes in
  order of x + y + z, each with its top, +x and +y faces, skipping faces against a neighbour; against a
  per-pixel ray cast all differences were edge pixels.
- Example: `examples/isometric.py` (`--single voxels.png --seed 4`, `--selftest`).

## Prime spirals (Ulam, Sacks, Klauber)

- Ulam spiral: write 1, 2, 3 ... in a square spiral and mark the primes; they gather on diagonal,
  horizontal and vertical lines (Ulam 1963, Gardner 1964; Wikipedia "Ulam spiral"). Any start works:
  from 41 one diagonal holds 40 consecutive primes, 1523 south-west through 41 to 1601 north-east (our
  layout: right, then turning left), the values of Euler's x^2 - x + 41 for x = 1..40.
- Every ray from the centre holds a quadratic 4x^2 + bx + c (second difference 8): b even on 45-degree
  rays, odd on horizontal and vertical ones. Primes other than 2 sit on one colour of the checkerboard
  (x + y even when 1 is at the centre), so only alternate diagonals can light up.
- How rich a line is: count primes among f(1..X) and divide by sum 1 / ln f(x). For 4x^2 - 2x + 41 this
  gave 6.66 at X = 60000, the page's Hardy-Littlewood A "approximately 6.6" (the page's product formula did
  not render); 4x^2 + 1 gave 2.75. Against random odd dots of the same density, the per-diagonal excess
  (obs - exp)^2 / exp averaged 7.0 for primes and 0.79 for random dots (our measurement), which is the
  visible difference.
- Sacks spiral (1994): n at radius sqrt n and angle 2 pi sqrt n, one perfect square per turn, all on the
  positive x-axis. Euler's polynomial becomes one curve that flattens to the line y = -pi x 40.75 = -128.02
  on the left (our derivation from (x - 1/2)^2 + 40.75; the page only says it approaches a horizontal line).
- Klauber's triangle (1932): row n holds (n - 1)^2 + 1 .. n^2 centred under the row above; vertical lines are
  k^2 - k + M, so column M = 41 is Euler's.
- Example: `examples/prime_spirals.py` (`--single ulam.png --start 41`, `--selftest`).

## Lissajous knots and knot polynomials

- x = cos(nx t + px), y = cos(ny t + py), z = cos(nz t + pz). With nx, ny, nz pairwise coprime and generic
  phases the curve never meets itself and is a knot; one phase can be set to 0 (Wikipedia "Lissajous
  knot"; the formulas did not render, this is the usual form). Frequencies sharing a factor make it cross
  itself ((2, 4, 3): closest approach 0).
- Symmetry: all frequencies odd gives r(t + pi) = -r(t) (point reflection); one even frequency gives a
  180-degree turn about that axis. The top view is a Lissajous figure with 2 nx ny - nx - ny crossings
  (our count for 5 triples).
- Which knot: the phases matter, not only the frequencies ((3, 5, 7) with phases 0.7, 0.2, 0.1 is the
  unknot, with 0.3, 0.9, 0.1 its Alexander polynomial is (2 - 3t + 2t^2)^2). The page's tests: all odd ->
  Alexander polynomial a perfect square (18 of 18 here); one even -> a square mod 2 (5 of 5); Arf invariant
  0, i.e. |Delta(-1)| = +-1 mod 8 (23 of 23), which is why the trefoil (det 3) and figure-eight (det 5) are
  never Lissajous. The page also lists the granny knot among Lissajous knots; the polynomial (1 - t + t^2)^2
  turned up here.
- Billiard knots: swap cos for a triangle wave with the same peaks and the curve bounces in a cube; same
  Alexander polynomial for (3, 2, 5) and (3, 2, 7) here, as the page says (isotopic).
- Alexander polynomial from any sampled closed curve: find the top-view crossings (over = higher z, sign
  from the 2D cross product of the two directions), cut the curve into arcs at each under-pass, and for a
  crossing with over arc k, incoming under arc i, outgoing under arc j put 1 - t at k and t at i, -1 at j
  (or -1 at i, t at j for the other sign). Delete one row and column, take the determinant exactly at
  several integer t and interpolate; divide out +-t^k. This reproduced 1, the trefoil, the figure-eight,
  the (2, 5) and (3, 4) torus knots (standard values) before use.
- Example: `examples/lissajous_knots.py` (`--freq 3 2 7 --single k.png`, `--alexander`, `--selftest`).

## Superformula (Gielis supershapes)
- r(phi) = (|cos(m phi / 4) / a|^n2 + |sin(m phi / 4) / b|^n3)^(-1 / n1), x = r cos phi, y = r sin phi
  (Gielis, American Journal of Botany 2003, a generalisation of Lamé's superellipse).
- m = 0 is a circle; m = 4 with n1 = n2 = n3 = n is the superellipse |x/a|^n + |y/b|^n = 1 (n = 1
  diamond, 2/3 astroid, 2 ellipse, 2.5 Piet Hein's Sergels Torg, 4 squircle, large n a rectangle).
  Its area is 4ab Gamma(1 + 1/n)^2 / Gamma(1 + 2/n).
- Families from Paul Bourke's page: n1 = n2 = n3 = 1 basic m-fold forms; 0.3 pinched; n1 = 40, n2 = n3 =
  10 bloated; m = 5, n2 = n3 = 1.7 with n1 from 0.5 down to 0.02 starfish; n in the hundreds polygons.
- Symmetry: r repeats every 2pi/m only when n2 = n3 and a = b, otherwise every 4pi/m. Run phi over
  enough turns for the curve to close (odd m with n2 != n3: two turns; rational m = p/q: up to 2q
  turns, Bourke's 7/6 example needs 12pi).
- Keep the abs(); a negative base to a fractional power is NaN. For n in the thousands compute
  exp(-logsumexp(n2 log|cos|, n3 log|sin|) / n1) instead, or the corners overflow to infinity.
- 3D: x = r1(theta) cos theta r2(phi) cos phi, y = r1(theta) sin theta r2(phi) cos phi,
  z = r2(phi) sin phi, theta in [-pi, pi] (longitude), phi in [-pi/2, pi/2] (latitude). Two circles
  give the sphere, two near-squares a cube.
- Example: `examples/superformula.py` (`--selftest`; `--seed` varies three of the nine 2D shapes).

## Harmonographs (damped pendulums)
- A lateral harmonograph moves the pen with one pendulum per axis (or two: pen and paper); each is a
  damped sine, x = sum A_i sin(f_i t + p_i) exp(-d_i t), y likewise. A rotary pendulum on gimbals moves
  the table in a circle: (x, y) += R exp(-d t) (cos(f t + p), +-sin(f t + p)). Three or more pendulums
  and the pintograph (pen on linked arms) are variants (Wikipedia).
- Undamped, these are Lissajous figures: 1:1 is an ellipse of area pi A B |sin(phase difference)|,
  p:q closes after 2pi / gcd. Damping turns the closed figure into an inward spiral.
- Pick frequencies near small whole-number ratios and detune slightly (2 vs 2.01): the figure then
  turns as it shrinks, a 1:1 figure going line -> ellipse -> line every pi / delta. Far-from-integer
  ratios such as 5.7:3.2 look scribbled (Keith Peters, Coding Curves 05).
- Stop at t = ln(2A)/d, where the swing is under half a pixel; past that, points pile on one pixel.
- A lateral swing is two counter-rotating circles of half the amplitude, so a harmonograph is a set of
  damped epicycles (see Fourier epicycles above).
- Building one: angular frequency sqrt(g/L), so 3:2 needs lengths 4:9; big swings run slow (30 degrees:
  1.7%), which shifts the ratio as the swing dies down.
- Example: `examples/harmonograph.py` (`--selftest`; `--seed` varies the fourth design).

## Computational string art (thread portraits)
- Pins sit evenly on a ring; each chord between two pins is a candidate thread. Birsak et al. (2018) use
  256 pins on a 630 mm bicycle rim with 0.15 mm thread; Demoussel et al. (Bridges 2022) use up to 1000.
- Make one thread one sub-pixel wide on a canvas several times the target size, then box-filter down:
  a k x k block shows k^2 + 1 greys although each thread is all-or-nothing.
- Overlap saturates: c <- min(1, c + alpha). That makes the fit non-linear (binary least squares is
  NP-hard); the unclamped least-squares answer has weights below 0 and above 1, so it can't be built.
- Greedy: add the chord that lowers the squared error most, stop when nothing helps. Birsak alternates
  adding and removing chords over all pin pairs and joins them into one thread with an Euler path
  (each pin wrapped clockwise or anticlockwise, 4 edges per pin pair). Picking only chords from the
  current pin gives one thread directly. Bridges 2022 scores a random pool of 5000 chords and keeps 30.
- Partly transparent thread (30%) needs about 2.5x more chords and fits better (Bridges 2022: RMS
  0.218 -> 0.158 on one image); an importance map weights eyes and mouth.
- The popular 'darkest line' rule (pick the chord over the darkest residual, then lighten it there)
  matches the error-driven rule early on but has no stopping point.
- Example: `examples/string_art.py` (`--selftest`; `--seed` picks the start pin). Synthetic target only.

## Islamic star patterns (Hankin's polygons in contact)
- Start from an edge-to-edge tiling. At each edge midpoint (contact point) draw two lines crossing the
  edge as an X, each at the contact angle theta to the edge. Inside each tile, pair the rays: Kaplan
  (Graphics Interface 2005) scores every pair by AP + PD (rays AB, CD meeting at P; collinear facing
  pair: AD), accepts cheapest first, each ray once, and cuts rays at the meeting point. Erase the tiling.
- Regular n-gon, inradius a, phi = pi/n: neighbouring rays meet on the vertex line at
  d = (a - s sin theta)/cos phi with s = a sin phi / cos(theta - phi). theta -> 0 puts the tips on the
  vertices; theta -> 90 degrees pulls them into the centre.
- Kaplan's example angles: 4.8.8 at 22.5/45/67.5, 4.6.12 at 45/60/75, 3.12.12 and 3.4.3.12 at
  35/60/75. The delta option (two rays starting apart) gives 'two-point' patterns, usually at 45.
- Strands: continue straight through contact points, take the other segment at a star tip. Interlace by
  giving each strand a start parity so crossings alternate; solve the parities by graph search.
- Parquet deformation: make theta a function of the contact point's position (Kaplan ramps 22.5 -> 67.5
  or 36 -> 72). Both tiles at an edge see the same theta, so the X stays straight.
- Large tiles (dodecagons) can be refined with Kaplan's rosette transform,
  r' = r (cos(pi/n) - sin(pi/n) tan(pi (n - 2)/(4n))), or a second inference pass (untested here).
- Example: `examples/islamic_star.py` (`--selftest`; `--seed` shifts the gold hue).

## Abelian sandpiles (chip-firing)

- Rule: a cell with h >= 4 grains topples, h -= 4 and each of the 4 neighbours gets 1; grains pushed off
  the grid go to a sink. Repeat until every cell is 0..3. Colour by height (4 colours) for the classic look.
- Abelian property: the final grid and the odometer (topplings per cell) don't depend on order, so in
  numpy do `t = h >> 2; h -= 4*t; h[1:] += t[:-1]; ...` until t is all zero. final = start - L @ odometer.
- One-cell pile: N grains on the centre. The diameter grows like sqrt(N) (2^16 grains: about 190 cells),
  the result has the grid's fourfold mirror symmetry, and doubling N keeps nested patches.
- Recurrent configurations are the ones a randomly fed pile keeps visiting; they form the sandpile
  group, of order det(reduced Laplacian) = number of spanning trees. Burning test: add the number of
  sink edges per cell (2 at corners, 1 on sides) and stabilise; recurrent iff it comes back, each cell
  firing once.
- Identity of an n x m grid: e = stab(6 - stab(6 everywhere)). Inverse of recurrent c: stab(e + Z - c)
  with Z = 6 - stab(6). The identity images of rectangles are the famous fractal squares.
- Feeding grains at random gives avalanches of every size (self-organised criticality); on a 48x48 grid
  56% of grains topple nothing and the largest avalanche ran over 5000 topplings.
- Example: `examples/sandpile.py` (`--selftest`; `--seed` changes the driven panel).

## Penrose tilings and quasicrystals (de Bruijn pentagrid)

- Five unit vectors e_j at 72-degree steps. Family j: lines z . e_j + gamma_j = k, k any integer. Every
  point gets K_j(z) = ceil(z . e_j + gamma_j). A crossing of families r and s has four cells around it;
  their K vectors mapped by sum K_j e_j are the four corners of a unit rhomb.
- Families 72 degrees apart give a thick rhomb (72/108), 144 apart a thin one (36/144). Area ratio and,
  in a big patch, count ratio are the golden ratio (1.614 in a radius-14 patch).
- Keep sum(gamma) = 0 and no three lines through one point (random offsets do this). Then the tiling
  is a true Penrose P3: only seven kinds of vertex. Equal offsets (0.2 each) give fivefold symmetry.
- Cut and project: the same integer K vectors sent through e'_j = angle 4 pi j / 5 land in a bounded
  window. That bounded window is why the tiling is ordered but never periodic.
- Soft quasicrystal look: sum_j cos(2 pi f z . e_j) over 5 directions is 10-fold symmetric; animate a
  phase on each wave for the familiar quasicrystal loop. Four waves only give a periodic square grid.
- Example: `examples/penrose_pentagrid.py` (`--selftest`; `--seed` picks the random offsets).

## Dragon curves (paper folding)

- Turn k of the Heighway dragon (k = 1 .. 2^n - 1): k = m 2^j with m odd; one way if m = 1 (mod 4),
  the other if m = 3. In numpy: `m = k // (k & -k); t = np.where(m % 4 == 1, -1, 1)`, then
  `dirs = cumsum(t) % 4` and the points are the cumulative sum of the unit steps.
- Same sequence by folding (s -> s + [R] + reversed(s) with turns swapped) or by the substitution
  11->1101, 01->1001, 10->1100, 00->1000. The order-n curve has 2^n steps, ends sqrt(2)^n from the
  start, and turns 45 degrees per order.
- It never reuses a lattice edge and never crosses itself; points can be visited twice (corners touch).
  Four copies turned 90 degrees about the shared start fit together with no shared edge.
- The limit encloses half the square on its start-to-end segment. Boundary edges grow about 1.70x
  per order in our count (dimension about 1.53), so the boundary is fractal while the area is not.
- Relatives: twindragon (90 degrees, axiom FX+FX+, X -> X+YF, Y -> FX-Y) is a closed loop; terdragon
  (120 degrees, F -> F+F-F) has 3^n steps.
- Example: `examples/dragon_curve.py` (`--selftest`; `--seed` shifts the colour ramp).

## Space-filling curves (Hilbert, Moore, Peano, Z-order, Gosper)

- Hilbert by array copying, no recursion on points: start from [(0, 0)]; for each order with half-side
  s, stack four copies: (y, x), (x, y + s), (x + s, y + s), (2s - 1 - y, s - 1 - x). Order n runs from
  (0, 0) to (2^n - 1, 0) with 4^n unit steps. Invert with `grid[y, x] = arange(len(P))`.
- Moore curve: the loop version of Hilbert (four Hilbert pieces joined end to end). L-system axiom
  LFL+F+LFL, L -> -RF+LFL+FR-, R -> +LF-RFR-FL+, 90 degrees; k rewrites fill a 2^(k+1) grid and the
  last point is one step from the first, so it suits closed plotter paths and seamless loops.
- Peano: nine copies of the previous order in a 3x3 serpentine (columns up, down, up); in block (i, j)
  mirror x when j is odd and y when i is odd. It runs corner to corner of a 3^n grid.
- Z-order (Morton code): interleave the bits of x and y. Same quadtree blocks as Hilbert, but about
  half the steps jump (mean step 1.66, longest 127 on a 128 grid). Good for texture tiling and
  database keys; Hilbert is better at keeping nearby indices nearby (window boxes 1.46x vs 2.79x the
  window size, our measurement).
- Gosper flowsnake on the hexagonal lattice: axiom A, A -> A-B--B+A++AA+B-, B -> +A-BB--B-A++A+B,
  60 degrees, A and B both draw. 7^n steps, never revisits a point; seven copies make a copy sqrt(7)
  larger, so the end point is sqrt(7)^n away and the whole figure turns atan(sqrt(3)/5) = 19.1 degrees
  per order (our measurement).
- Creative uses: one-stroke plotter infill, pixel orders for error-diffusion dithering (the idea behind
  Riemersma dithering: carrying the error along the curve gives no row streaks), glitch pixel sorting
  along the curve, sweeping reveals, colour ramps along the path.
- Example: `examples/space_filling_curves.py` (`--selftest`; `--seed` shifts the colours and the dithered
  test image). A JavaScript turtle Hilbert curve is in `web-2d-and-cad`.

## Rose curves, Maurer roses and times-table circles
- Rose (rhodonea): r = a cos(k theta). Integer k: k petals for odd k, 2k for even k; each petal has area
  pi a^2 / (4k), so the whole rose is pi a^2 / 4 (odd k) or pi a^2 / 2 (even k). k = n/d in lowest
  terms: n petals if n and d are both odd, else 2n; run theta over d pi (nd odd) or 2 d pi, or the
  curve is cut short. Irrational k never closes and fills the disc.
- Maurer rose (Maurer 1987): take r = sin(n theta) at theta = 0, d, 2d, ..., 360 d degrees and join the
  361 points in order. It starts and ends at the origin. Only 360 / gcd(d, 360) different angles occur,
  so d coprime to 360 gives the densest figures; for odd n the angles a and a + 180 give the same point.
  d = 1 is just the rose; (n, 360 - d) is the mirror image of (n, d) (our derivation, checked).
- Times table on a circle: N points, join j to m j mod N. The chords from angle phi to m phi touch the
  curve E = (m P + Q) / (m + 1), P = e^{i phi}, Q = e^{i m phi}: an epicycloid with m - 1 cusps at
  radius (m-1)/(m+1) that touches the circle. m = 2 is the cardioid (Cremona's construction), m = 3 has
  two cusps. Draw the chords thin and translucent; the envelope appears where they crowd.
- All three are single strokes or plain line lists: good plotter jobs. A Maurer rose is one closed path.
- Example: `examples/maurer_rose.py` (`--n 6 --d 71 --svg rose.svg`, `--selftest`).
