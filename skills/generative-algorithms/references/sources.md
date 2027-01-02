# Sources (pages actually opened while writing this skill)

- https://karlsims.com/rd.html -- Gray-Scott in Sims' form: dA = 1.0, dB = 0.5, dt = 1, Laplacian weights
  (-1 / 0.2 / 0.05), f = 0.055 k = 0.062 default, coral (0.0545, 0.062), mitosis (0.0367, 0.0649).
- https://mrob.com/pub/comp/xmorphia/index.html -- Gray-Scott equation terms (replenishment F(1-u),
  diminishment (F+k)v), notes on parameter regions.
- https://mrob.com/pub/comp/xmorphia/pearson-classes.html -- Pearson pattern classes with representative
  (F, k) values (delta, theta, kappa, lambda, mu, xi, rho ...).
- https://iquilezles.org/articles/palettes -- cosine palette formula and the 7 example (a, b, c, d) sets.
- https://iquilezles.org/articles/warp -- domain warping construction (q, r, offsets 5.2/1.3, 1.7/9.2,
  8.3/2.8, factor 4.0) and colouring with q and r.
- https://www.redblobgames.com/maps/terrain-from-noise/ -- frequency/octaves, amplitude normalisation,
  redistribution with pow, terraces, pitfalls (noise ranges, correlated octaves).
- https://www.cs.ubc.ca/~rbridson/docs/bridson-siggraph07-poissondisk.pdf -- Poisson-disc algorithm:
  r/sqrt(n) grid, active list, k = 30 tries in the [r, 2r] annulus, O(N).
- https://tylerxhobbs.com/words/flow-fields -- flow-field practice: grid resolution ~0.5 % of width,
  extend 50 % beyond canvas, step 0.1-0.5 %, seeding strategies, collision checks, distortions.
- https://natureofcode.com/autonomous-agents/ -- steering = desired - velocity limited by maxforce,
  flow-field following, intro to flocking rules.
- https://codingtrain.github.io/website-archive/more/archive/nature-of-code/6-Autonomous-Agents --
  index of the steering / flocking lessons (seek, arrive, path following, flocking).
- https://github.com/jasonwebb/morphogenesis-resources -- differential growth rules (attraction,
  repulsion, alignment, adaptive subdivision), space colonization (attraction / kill distance), DLA,
  reaction-diffusion overview.
- https://medium.com/@jason.webb/2d-differential-growth-in-js-1843fd51b0ce -- differential growth
  implementation notes, spatial index (R-tree) for repulsion.
- https://jasonwebb.github.io/2d-space-colonization-experiments -- space colonization overview,
  attribution to Runions et al. (Algorithmic Botany, University of Calgary).
- https://robertheaton.com/2018/12/17/wavefunction-collapse-algorithm/ -- WFC loop: entropy with weights,
  lowest-entropy pick, weighted collapse, propagation, contradiction -> restart/backtrack.
- https://paulbourke.net/fractals/clifford/ -- Clifford attractor equations and parameter sets.
- https://paulbourke.net/fractals/peterdejong/ -- De Jong attractor equations and parameter sets.
- https://en.wikipedia.org/wiki/Oklab_color_space -- OKLab structure (linear map, cube root, linear map);
  points to Ottosson's article for the matrices.
- https://docs.rs/crate/oklab/latest/source/src/lib.rs -- the numeric OKLab <-> linear sRGB
  coefficients used in the examples and JS snippets (an implementation of Ottosson's reference code).

## EisenScript / Structure Synth (2026-12-14)
- https://github.com/terkelg/awesome-creative-coding -- lists Structure Synth under generative tools.
- https://structuresynth.sourceforge.net/ -- what Structure Synth is, GPL/LGPL licence, inspired by
  Context Free (CFDG); exports to raytracers.
- https://structuresynth.sourceforge.net/reference.php -- `set` actions (maxdepth, maxobjects,
  minsize/maxsize as unit-cube diagonal length, seed, background, colorpool kinds), rule modifiers
  (w, md, `> substitute`), transformations (x y z rx ry rz s m fx fy fz, hue sat b a color blend),
  primitives, `#define`.
- https://structuresynth.sourceforge.net/learn.php -- loop semantics (`3 * { x 2 } box`), transform
  order, rule choice by weight, the chained-loop colour-cube example.
The interpreter in `examples/eisenscript.py` is our own code written from these pages; no Structure
Synth source code was read or copied.

## Konstrukt-style pattern tiles (2026-12-14)
- https://raw.githubusercontent.com/terkelg/awesome-creative-coding/master/readme.md -- lists Konstrukt as a
  command-line tool that generates scalable patterns as SVGs.
- https://github.com/MarcelMue/konstrukt (README and LICENSE) -- `konstrukt gen <pattern>`, flags
  `--filename`, `--width/--height` (default 500), `--color1..N`, `--randomize`, `--seed`; pattern list;
  MIT licence. Our generator is original code; no Konstrukt code or pattern designs were copied.

## Lenia (2026-12-16)
- https://export.arxiv.org/pdf/1812.05433 -- Bert Wang-Chak Chan, "Lenia: Biology of Artificial Life"
  (Complex Systems, 2019): kernel core and shell formulas, growth maps, update with dt = 1/T and clip,
  normalisation, Game of Life as R = T = 1 with mu 0.35 / sigma 0.07, Orbium settings (mu 0.15,
  sigma 0.016 at R 185), continuum limits in R and T reported as empirical.
- https://ar5iv.labs.arxiv.org/html/2005.03742 -- Chan, "Lenia and Expanded Universe" (2020): the update
  equation and the Game of Life mapping (survival 0, birth +1, death -1). No code or creature data copied.

## Physarum transport networks (2026-12-16)
- https://arxiv.org/pdf/0901.4556 -- Jeff Jones et al., "Programmable reconfiguration of Physarum
  machines": the multi-agent model (three forward sensors, sensor angle 30 deg, offset 9 px, rotation 45 deg,
  step 1 px, deposit 5 on a successful move, random heading when blocked, 3x3 mean diffusion, decay,
  2000 agents on 200 x 200, food projected onto the map and cut to 1% when covered, 0.05 random-turn
  inertia). Our code is written from that description.
- https://uwe-repository.worktribe.com/output/837922 -- Jones, "Mechanisms inducing parallel computation
  in a model of physarum polycephalum transport networks" (Parallel Processing Letters, 2015): abstract
  only, naming sensor angle, rotation angle and scale as the model's intrinsic parameters.
- https://cs418.cs.illinois.edu/website/text/erosion.html -- UIUC CS 418 notes on erosion: the particle
  loop (accelerate along the surface normal, friction, capacity from speed and water, deposit or erode,
  evaporate, stop off the map). Read for the loop; our code is written from it.
- https://github.com/henrikglass/erodr -- erodr (MIT), a C implementation of Beyer's droplet erosion:
  README read for the method and its default parameters only; no code copied.
- https://ventrella.com/Clusters/intro.html -- Jeffrey Ventrella, Clusters introduction: species, a
  species-by-species force matrix that may be asymmetric (breaking Newton's third law), piecewise-linear
  force profiles (r1, r2, f1 <= 0, f2), view horizons, response delays of 0-5 steps, friction. No numbers given.
- https://zong4.github.io/2026/01/26/VisualEffects/ParticleLife -- a particle-life write-up: the tent
  kernel with beta 0.3, matrix lookup, friction half-life, torus wrap with shortest-distance deltas. Read for
  the formulas; our code is written independently.
- https://paulbourke.net/geometry/chladni/ -- Paul Bourke, Chladni plate interference surfaces: the
  centre-constrained square plate formula cos(n pi x/L) cos(m pi y/L) - cos(m pi x/L) cos(n pi y/L) = 0,
  n = m is uninteresting, and the circular plate J_n(K r)(C1 cos n theta + C2 sin n theta) with K = Z_nm / R.
- https://resources.wolframcloud.com/FunctionRepository/resources/ChladniFigure -- Wolfram Function
  Repository, ChladniFigure: the same square formula with integer m, n; n = m uninteresting.
- https://en.wikipedia.org/wiki/Chladni -- Ernst Chladni: a bow drawn over a sand-covered metal plate;
  at resonance the sand gathers on the nodal lines.
- https://ar5iv.labs.arxiv.org/html/2309.10844 -- hypertiling paper (arXiv 2309.10844): Poincaré disc
  metric 4|dz|^2/(1-|z|^2)^2, the {p,q} hyperbolic condition (p-2)(q-2) > 4, PSU(1,1) Mobius maps
  e^{i phi}(z - a)/(1 - conj(a) z), and how tile counts grow per layer. Read for the maths; no code copied.
- https://gitpages.physik.uni-wuerzburg.de/hypertiling/hyperweb/doc/examples/edge-reflections.html --
  hypertiling docs, edge reflections: edge constant arccosh(cos(pi/q)/sin(pi/p)) and reflecting a tile
  across an edge by translate, rotate, conjugate. Read only; our fold is written independently.
- https://www.cs.princeton.edu/techreports/1998/574.pdf -- Finkelstein & Range, "Image Mosaics" (Princeton
  TR-574-98): tiles on a grid matched by colour or by image signatures, one optional no-repeat mosaic, and
  the shift-and-scale colour correction that moves a tile's mean to the target without clipping. Ideas only.
- https://blog.wolfram.com/2008/05/02/making-photo-mosaics/ -- Wolfram blog, Making Photo Mosaics: nearest
  mean RGB matching, removing used tiles from the pool, fill order by distance from mid-brightness, pair
  swaps, and the optimum of the full assignment problem. Read only; no code copied.
- https://thecodingtrain.com/challenges/130-drawing-with-fourier-transform-and-epicycles -- The Coding Train
  challenge #130 page: DFT in JavaScript, amplitude/frequency/phase per circle, epicycles drawn in order of
  amplitude, a user-drawn path, x/y and complex versions. Outline only; our code is written independently.
- https://3blue1brown.com/lessons/fourier-series -- 3Blue1Brown, "But what is a Fourier series?": arms
  e^{n 2 pi i t} for n over negative and positive integers, c_n as the average of f(t) e^{-n 2 pi i t},
  c_0 as the drawing's centre of mass, 101 arms (n = -50..50) in the example.
- https://en.wikipedia.org/wiki/Gibbs_phenomenon -- Gibbs phenomenon: overshoot about 9% of the jump that
  does not shrink as terms are added; Fejér and sigma approximation reduce it. Peak value computed here.
- https://en.wikipedia.org/wiki/Hypotrochoid -- Hypotrochoid: circle r rolling inside R, pen at d; d = r is
  a hypocycloid, R = 2r an ellipse; the Spirograph draws these. The formula used is the standard one,
  checked numerically in the self-test.
- https://paulbourke.net/geometry/supershape/ -- Paul Bourke, Supershapes (Superformula): the formula (from
  his Eval code), the 3D spherical product, parameter families (pinched, bloated, starfish, polygons), and
  rational m closing (m = 7/6 needs 0..12pi). No licence stated for the code; ours is written independently.
- https://en.wikipedia.org/wiki/Superformula -- Superformula: Gielis 2003 (Am. J. Botany 90(3)), a
  generalisation of the superellipse, and the 3D spherical product with latitude/longitude ranges.
- https://en.wikipedia.org/wiki/Superellipse -- Superellipse: |x/a|^n + |y/b|^n = 1, n = 1 rhombus, n = 2/3
  astroid, n = 4 squircle, Piet Hein's n = 2.5 with a/b = 6/5. The gamma-function area is checked here by
  integration.
- https://en.wikipedia.org/wiki/Harmonograph -- Harmonograph: lateral (two pendulums), three or more
  pendulums, rotary on gimbals, pintograph; Blackburn pendulum 1844; the damped-sine model.
- https://www.bit-101.com/2017/2022/11/coding-curves-05-harmonographs/ -- Keith Peters, Coding Curves 05:
  x = A sin(a t + p1) exp(-d1 t), the two-pendulum sum, near-integer frequencies with small detuning
  (2 vs 2.01), 5.7/3.2 looking chaotic, t step 0.01. No code licence stated; ideas only, code ours.
- https://www.cg.tuwien.ac.at/research/publications/2018/Birsak2018-SA/Birsak2018-SA-preprint.pdf -- Birsak
  et al., String Art: Towards Computational Fabrication of String Images (2018): binary chords, clamp
  min(1, u), super-sampling with box filter, greedy add/remove, importance map, Euler path with wrap
  sides, 256 pins, robot winding times.
- https://archive.bridgesmathart.org/2022/bridges2022-63.pdf -- Demoussel, Larboulette and Dattatreya,
  A Greedy Algorithm for Generative String Art (Bridges 2022): candidate pools, error vs darkest-line
  scoring, 30% opacity, 1/4-pixel threads, stopping rules, timings and RMS tables. No code taken.
- https://cs.uwaterloo.ca/~csk/publications/Papers/kaplan_2005.pdf -- Craig S. Kaplan, Islamic star
  patterns from polygons in contact (Graphics Interface 2005): Hankin's contact angle and delta, greedy ray
  pairing by AP + PD, example tilings and angles, parquet deformations, the rosette transform formula.
- https://cs.uwaterloo.ca/~csk/other/starpatterns/ -- Kaplan's Islamic star patterns page: template tiling ->
  motifs -> erase the tiling; Taprats no longer developed. No code licence stated; nothing copied.
- https://arxiv.org/pdf/cond-mat/0301481 -- Meester, Redig and Znamenski, The Abelian sandpile; a
  mathematical introduction: toppling matrix, abelian property, recurrent configurations, the group
  Z^V / Delta Z^V of order det(Delta), Dhar's burning test. No code taken.
- https://www.math.ucdavis.edu/~anne/SQ2014/thematic_tutorials/sandpile.html -- Sage sandpile tutorial:
  stabilisation, recurrent = stab(c_max + a), burning configuration, sandpile group order = spanning
  trees, identity is usually not zero. No licence stated on the part read; nothing copied.
- https://www.ams.org/featurecolumn/archive/ribbons.html -- David Austin, Penrose Tilings Tied up in
  Ribbons (AMS Feature Column, 2005): pentagrid line families, offsets, crossing -> rhomb via sum n_j e_j,
  72/36-degree crossings -> thick/thin, ratio -> golden ratio. Nothing copied.
- https://en.wikipedia.org/wiki/Penrose_tile -- Penrose tiling: P3 rhomb angles, area ratio phi, only
  seven vertex neighbourhoods, Robinson triangles, cut and project. Nothing copied.
- https://arxiv.org/pdf/2310.18950 -- Francesco D'Andrea, A Guide to Penrose Tilings (preface and
  contents only): projection Z^n -> C by sum k_j zeta^j, rhombus vs kite-and-dart tilings. Nothing copied.
- https://en.wikipedia.org/wiki/Dragon_curve -- Dragon curve: folding construction and turn strings,
  area 1/2, tiling, twindragon and terdragon L-systems, Levy C curve. Nothing copied.
- https://en.wikipedia.org/wiki/Regular_paperfolding_sequence -- regular paperfolding sequence: odd part
  mod 4 rule, fold-and-reverse construction, substitution 11->1101 etc., at most three equal symbols in a
  row. Nothing copied.
- https://en.wikipedia.org/wiki/Hilbert_curve -- Hilbert curve: limit of piecewise linear curves,
  dimension 2, Riemersma dithering, spatial indexing over Z-order, 3D-printer infill. Nothing copied.
- https://en.wikipedia.org/wiki/Moore_curve -- Moore curve: loop version of Hilbert, four Hilbert
  copies, L-system axiom and rules. Nothing copied.
- https://en.wikipedia.org/wiki/Z-order_curve -- Z-order curve: bit interleaving, quadtree order,
  textures and databases, Hilbert has better order-preserving behaviour. Nothing copied.
- https://en.wikipedia.org/wiki/Gosper_curve -- Gosper curve: 60-degree L-system symbols, Gosper
  island, seven copies scaled by sqrt(7), plane tiling. Nothing copied.
- https://iscimath-583-fractals.readthedocs.io/en/latest/FractalsChaosPowerLaws/Lsystems.html --
  Michael McNeil Forbes, L-systems course notes: Gosper curve axiom, productions and angle (no licence
  shown; only the two production strings used, checked by the self-test). Nothing else copied.
- https://en.wikipedia.org/wiki/Marching_squares -- the 4-bit cell index, linear interpolation of
  edge crossings, the two saddle cases and the centre-average rule (CC BY-SA text; code written here,
  nothing copied).
- https://paulbourke.net/geometry/polygonise/ (2026-12-21) -- Paul Bourke, Polygonising a scalar field: cube
  index from the 8 corner signs, interpolation P = P1 + (iso - V1)(P2 - P1)/(V2 - V1), marching tetrahedra with
  6 tetrahedra per cell (the 5-tet split does not line up with neighbours), no marching-cubes ambiguities. No
  licence stated for the page's code; nothing copied, the tables are not used.
- https://www.cs.wustl.edu/~taoju/research/dualContour.pdf (2026-12-21) -- Ju, Losasso, Schaefer, Warren, Dual
  Contouring of Hermite Data (SIGGRAPH 2002): QEF E[x] = sum (n_i . (x - p_i))^2 from edge crossings and normals,
  QR for float stability, SVD pseudo-inverse truncating singular values below 0.1, solution nearest the mass point,
  SurfaceNets-style quads with no feature detection. Nothing copied.
- https://www.boristhebrave.com/2018/04/15/dual-contouring-tutorial/ (2026-12-21) -- Boris the Brave, Dual Contouring
  Tutorial: the minimiser can leave the cell (constrain it, or bias towards the centre), quads per crossed edge,
  corners kept where marching cubes cuts them. No licence stated for the linked code; nothing copied.
- https://0fps.net/2012/07/12/smooth-voxel-terrain-part-2/ (2026-12-21) -- Mikola Lysenko, naive surface nets:
  vertex at the centre of mass of a cube's edge crossings, a quad per crossed edge, fewer vertices and faces than
  marching cubes, possible non-manifold vertices. Nothing copied.
- https://jamie-wong.com/2014/08/19/metaballs-and-marching-squares -- Jamie Wong, Metaballs and
  Marching Squares: the r^2 / d^2 field summed over balls, threshold 1, interpolated cell edges (no code
  licence stated; nothing copied).
- https://en.wikipedia.org/wiki/Langton%27s_ant -- the RL rule, the 9,977-step blob and the 104-step
  highway, Turk-Propp rule strings (RLR, LLRR, RLLR, LRRRRRLLR, RRLLLRLLLRRR, LLRRRLRLRLLR) and what
  each draws, the paired-letter symmetry condition, the Cohen-Kong theorem (CC BY-SA text; nothing copied).
- https://en.wikipedia.org/wiki/Turmite -- turmites as 2D Turing machines, the (state, colour) table,
  relative turns N / R / U / L and isotropy of relative turmites (nothing copied).
- https://en.wikipedia.org/wiki/Maurer_rose -- the construction (361 points of r = sin(n theta) at
  multiples of d degrees, joined in order), Maurer's 1987 Monthly paper, the n = 2, d = 29 and n = 5,
  d = 97 examples (CC BY-SA text; its Python sample was not used).
- https://en.wikipedia.org/wiki/Rose_(mathematics) -- petal counts for integer and rational k, closing
  ranges, petal area pi a^2 / 4k, irrational k filling the disc (nothing copied).
- https://en.wikipedia.org/wiki/Cardioid -- Cremona's construction: chords to a point moving at double
  speed envelope a cardioid (nothing copied; the general m - 1 cusp formula is our derivation).
- https://arxiv.org/pdf/1106.3784 -- Jablan, Radovic, Sazdanovic and Zekovic, "Mirror-curves and knot
  mosaics": the grid of dots, two-sided mirrors on edge midpoints, the gcd count with no mirrors, mirror
  curves as Celtic knots, kolams and sona (no licence shown; nothing copied).
- https://www.mi.sanu.ac.rs/vismath/mir/mir.htm -- Visual Mathematics, mirror-curves pages: a mirror at
  a crossing of two curves joins them, at a self-crossing it keeps or splits (nothing copied).
- https://flam3.com/flame_draves.pdf -- Scott Draves and Erik Reckase, "The Fractal Flame Algorithm"
  (2003, revised 2008): flame map structure, variation table, colour index, log-density display, gamma,
  vibrancy, supersampling, density estimation (no licence shown; flam3 itself is GPL; nothing copied).
- https://en.wikipedia.org/wiki/Barnsley_fern -- the four affine maps and probabilities, what each map
  draws (coefficients used; the page's pseudocode was not used).
- https://en.wikipedia.org/wiki/Chaos_game -- polygon chaos game, jump ratio, restricted vertex choices
  on a square, discarding the first points (nothing copied).
- https://en.wikipedia.org/wiki/Fractal_flame -- colour by structure, log-density display, supersampling,
  density estimation, software list (nothing copied).
- https://mathworld.wolfram.com/HalvorsenSystem.html -- Halvorsen equations, cyclic symmetry, invariant line
  x = y = z with u' = -(a + 8) u - u^2, divergence -3a, a = 1.3 from (-6.4, 0, 0), Sprott's "Elegant Chaos" (nothing copied).
- https://mathworld.wolfram.com/LangfordSystem.html -- Langford / Aizawa equations, b .7 c .6 d 3.5 e .25 f .1,
  torus at a = 0.8, chaos at 0.95, start (0.1, 0, 0), r' = (z - b) r and theta' = d, invariant z axis (nothing copied).
- https://arxiv.org/pdf/2603.15155 -- F. Martinuzzi and H. Kantz, reservoir computers storing several attractors:
  Aizawa parameters (a = 0.95 ...), Halvorsen a = 1.4, b = 4, lambda_max about 0.696 as a rough proxy.
- https://sprott.physics.wisc.edu/pubs/paper542.pdf -- K. Rajagopal, F. Nazarimehr, S. Jafari, J. C. Sprott,
  "Multistability in a 3D circulant chaotic flow", IJBC 35(14) 2540004 (2025): equations, a = -1/18, b = c = -1,
  Table 1 equilibria and eigenvalues (nothing copied).
- https://en.wikipedia.org/wiki/Ikeda_map -- Kensuke Ikeda 1979, light in a nonlinear optical resonator; real form
  from the page's MATLAB code (t = 0.4 - 6/(1 + x^2 + y^2), u = 0.9); equations did not render (nothing copied).
- https://arxiv.org/html/2408.11254v1 -- D. F. M. Oliveira, "Mapping Chaos: Bifurcation Patterns and Shrimp
  Structures in the Ikeda Map" (CC BY 4.0): u_x, u_y form, det J = u_x u_y, Table 1 of bifurcation points and
  delta estimates at u_y = 0.6, Lyapunov-coloured parameter planes (first 100000 characters read; nothing copied).
- https://en.wikipedia.org/wiki/H%C3%A9non_map -- classical a = 1.4, b = 0.3, determinant -0.3 (constant area
  contraction), fixed-point equations, box-counting dimension 1.261 +- 0.003, correlation dimension
  1.21 +- 0.01, small a converging to a fixed point (formulas partly did not render).
- https://en.wikipedia.org/wiki/Standard_map -- area-preserving map of the kicked rotator, islands never
  visited, Chirikov 1969 (equations did not render).
- https://www.quantware.ups-tlse.fr/dima/myrefs/myp08v2025update4.pdf -- B. Chirikov and D. Shepelyansky,
  "Chirikov standard map", Scholarpedia 3(3):3550: p' = p + K sin x, x' = x + p', area preservation, time
  reversibility, golden curve breaking at K_g = 0.971635 with rotation number (sqrt5 - 1)/2, diffusion about
  K^2/2 and entropy about ln(K/2) for K > 4 (first 100000 characters read; nothing copied).
- https://www.cfm.brown.edu/people/dobrush/am34/Mathematica/ch3/rossler.html -- Brown APMA 34 notes: the Roessler
  equations, parameters 0.2 / 0.2 / 5.7 and 0.1 / 0.1 / 14, the equilibrium formulas, period one at c = 4 and
  period six at c = 12.8 (Mathematica code not used).
- https://en.wikipedia.org/wiki/R%C3%B6ssler_attractor -- Roessler's values a = b = 0.2, c = 5.7, the Poincare
  map with one point at c = 4 and six at c = 12.8, the unimodal map of successive maxima (equations did not
  render).
- https://en.wikipedia.org/wiki/Thomas%27_cyclically_symmetric_attractor -- cyclic symmetry, pitchfork, Hopf,
  period doubling to chaos as dissipation falls, ergodic wandering without dissipation (equations did not
  render).
- https://arxiv.org/html/2408.09525v1 -- "Thomas Attractor" (arXiv 2408.09525): x' = sin y - b x and cyclic,
  equilibria from b x = sin x, new equilibria at b = 1, Hopf at b = 0.329 and 0.1198 with b = -cos(x*)/2,
  Lyapunov exponents and Kaplan-Yorke dimensions for b = 0.09 .. 0.3, b = 0 mean speed sqrt(3/2).
- https://en.wikipedia.org/wiki/Schottky_group -- 2g disjoint Jordan curves, maps taking the outside of one onto
  the inside of its partner, free groups, limit set perfect, nowhere dense, measure zero, Hausdorff dimension
  below 2 for classical groups (nothing copied).
- https://en.wikipedia.org/wiki/Indra%27s_Pearls_(book) -- Mumford, Series and Wright (2002): Schottky groups,
  limit sets drawn by depth-first search (ch. 5), Indra's necklace from touching circles (ch. 6), the
  Apollonian gasket as a limit set (ch. 7).
- https://math.uni.lu/eml/assets/reports/2020/MoesMuharemovic-schottky.pdf -- University of Luxembourg student
  report on Schottky groups: the Indra's necklace generators [[sqrt2, 1], [1, sqrt2]] and [[sqrt2, i],
  [-i, sqrt2]] quoted from the book, circles may touch (its code was not used).
- https://pub.math.leidenuniv.nl/~smitbde/papers/bridges-2005-desmit.pdf -- B. de Smit, "Escher and the Droste
  effect" (Bridges 2005): scaling factor 256 from Escher's four straight sketches, the pull-back over exp to a
  doubly periodic picture with horizontal period ln(scaling factor) and vertical period 2 pi, choosing a new
  period and rolling up, the twisted cruise ship at about 154 degrees and about 22 (nothing copied).
- https://pub.math.leidenuniv.nl/~smitbde/escherdroste/page_menu=symmetry.html -- the project's symmetry page:
  the exponential map relating the tiled pictures, a rotation of about 41 degrees with a scaling of about
  75% between them.
- https://oeis.org/A005132 -- Recaman's sequence: the definition, the first terms, the first repeat 42 = a(20)
  = a(24), Sloane's conjecture and its 2017 doubt, 852655 the smallest missing number (still after 10^612
  terms), the "listen" feature and sonifications (nothing copied).
- https://en.wikipedia.org/wiki/Thue%E2%80%93Morse_sequence -- the definitions (bit parity, complement
  doubling, the 0 -> 01, 1 -> 10 morphism), cube-free and overlap-free, the square 010010 at bit 16,
  Prouhet-Tarry-Escott, the turtle rules giving the Koch curve (recurrence formulas did not render).
- https://en.wikipedia.org/wiki/Collatz_conjecture -- the map, 27 taking 111 steps (41 odd) and peaking at
  9232, the table of longest stopping times below 10^k, the trivial cycle, the inverse tree and the
  directed-graph figure of the first 1000 orbits.
- https://en.wikipedia.org/wiki/Inversive_geometry -- circle inversion as an involution, lines and circles
  through or missing the centre, orthogonal circles fixed, angles kept with orientation reversed, the
  complex form 1/conj(z), cross ratio invariance, two concentric inversions give a dilation (formulas did
  not render; nothing copied).
- https://en.wikipedia.org/wiki/Steiner_chain -- definition, Steiner's porism, the annular case R = r + 2 rho
  with theta = 180/n degrees, multi-turn chains, inversion to concentric circles, centres on an ellipse
  with distance sum r_alpha + r_beta, touching points on one circle (closure formula did not render).
- https://en.wikipedia.org/wiki/Pappus_chain -- the chain in the arbelos, the theorem h_n = n d_n and its
  proof by inversion at A into parallel lines (formulas for centres and radii did not render).
- https://paulbourke.net/fractals/lorenz -- Lorenz equations, parameter sets (10, 28, 8/3) and (28, 46.92, 4),
  sample code with forward Euler h = 0.01 skipping 100 steps, sensitivity to initial conditions (no licence
  stated; nothing copied).
- https://en.wikipedia.org/wiki/Lorenz_system -- Lorenz's parameters, pitchfork at rho = 1, subcritical Hopf,
  Lyapunov dimension 2.06 +- 0.01 and correlation dimension 2.05 +- 0.01, Lorenz's plot of successive z maxima
  resembling the tent map and the lobe-switching cut-off (its formulas did not render; nothing copied).
- https://abel.math.harvard.edu/archive/118r_spring_05/handouts/lorentz.pdf -- Hopf at
  r* = sigma (sigma + b + 3)/(sigma - b - 1) = 470/19, div F = -1 - sigma - b, the symmetry (-x, -y, z).
- https://cmp.phys.ufl.edu/PHZ4710/files/unit5/Lorenz-system.html -- equilibria
  (+-sqrt(beta (rho - 1)), +-sqrt(beta (rho - 1)), rho - 1), rho_H = 24.737 (nothing copied).
- https://ar5iv.labs.arxiv.org/html/2201.03461 -- Colin Defant and Noah Kravitz, "Loops and Regions in Hitomezashi
  Patterns": the stitch rule from two binary sequences, odd width and height (Pete), length 4 mod 8, area 1 mod 4,
  the rug-shaped loops, expected regions (pi^2 - 9)/12 m n (first 100000 characters read; nothing copied).
- https://en.wikipedia.org/wiki/Percolation_threshold -- site and bond thresholds for the square, triangular and
  honeycomb lattices, crossing probability and its value 1/2 at p_c for a square system (first 100000 characters
  read; nothing copied).
- https://en.wikipedia.org/wiki/Percolation_critical_exponents -- 2D values d_f = 91/48, beta 5/36, gamma 43/18,
  nu 4/3, tau 187/91, sigma 36/91 (table headers did not render; columns matched by comparison; nothing copied).
- https://en.wikipedia.org/wiki/Minkowski%E2%80%93Bouligand_dimension -- box counting, upper and lower box
  dimension, equality with Hausdorff dimension under the open set condition, countable-set pitfalls (the
  formulas did not render; nothing copied).
- https://en.wikipedia.org/wiki/List_of_fractals_by_Hausdorff_dimension -- approximate dimensions of the Cantor
  set, Koch curve, Sierpinski triangle and carpet, Vicsek fractal, Menger sponge, quadratic Koch curves, Pascal's
  triangle mod 2 note (nothing copied).
- https://en.wikipedia.org/wiki/Point_groups_in_two_dimensions -- rosette groups C_n (order n) and D_n (order
  2n), mirrors at k pi / n, orbifold n. and *n., D_1 vs C_2, the crystallographic restriction (matrices did not
  render; nothing copied).
- https://en.wikipedia.org/wiki/Kaleidoscope -- Brewster's mirror angles (45, 36, 30; 18, 20, 22.5 degrees),
  three-mirror 60-60-60, 90-45-45 and 90-60-30 patterns, the 1817 patent, the telescopic kaleidoscope
  (nothing copied).
- https://en.wikipedia.org/wiki/Isometric_projection -- 45 deg and arcsin(tan 30 deg) rotations, axes 120 deg
  apart, depth ambiguity and the Penrose stairs, 2:1 dimetric as the pixel-art choice (matrices did not
  render; nothing copied).
- https://en.wikipedia.org/wiki/Isometric_video_game_graphics -- 2:1 ratio and arctan(1/2) = 26.565 deg, axis
  angles 116.565 / 116.565 / 126.870, why 30-degree lines look bad in pixels, screen-to-tile picking (its
  code was not used), history from Zaxxon to Diablo (nothing copied).
- https://en.wikipedia.org/wiki/Weaving -- warp and weft, ends and picks, plain, twill and satin as the basic
  weaves, harnesses lifted by cams, dobbies or Jacquard heads (nothing copied).
- https://en.wikipedia.org/wiki/Twill -- a/b notation (up/down), minimum harnesses a + b, stepping one thread
  per pick, S and Z, warp- and weft-faced, the wale reversing on the back (nothing copied).
- https://en.wikipedia.org/wiki/Satin_weave -- 4-harness (crowfoot), 5-harness and 8-harness satins and their
  floats, satin vs sateen (nothing copied).
- https://en.wikipedia.org/wiki/Houndstooth -- 2:2 twill with four dark and four light threads in warp and weft,
  solid checks alternating with striped ones (nothing copied).
- https://handwovenmagazine.com/learn-to-read-a-simple-multi-shaft-draft/ -- the four parts of a draft and
  their reading directions (nothing copied).
- https://www2.cs.arizona.edu/patterns/weaving/webdocs/mo/D/FabricAnalysis.pdf -- University of Arizona notes:
  black = warp up, rising shed, recovering threading, treadling and tie-up from distinct columns and rows
  (nothing copied).
- https://en.wikipedia.org/wiki/Ulam_spiral -- construction from any start, 40 consecutive primes from 41
  (1523 to 1601), rays as quadratics with b even or odd, alternate diagonals, Hardy-Littlewood conjecture F
  and A about 6.6 for 4x^2 - 2x + 41, Sacks spiral, Klauber triangle (most formulas did not render; nothing
  copied).
- https://en.wikipedia.org/wiki/Lissajous_knot -- pairwise coprime frequencies, one phase can be 0, odd and
  even symmetry cases, Alexander polynomial square / square mod 2, Arf invariant 0 (so no trefoil,
  figure-eight or torus knot), knots on the list including the granny knot, billiard knots in a cube
  (formulas did not render; nothing copied).
- https://en.wikipedia.org/wiki/Self-avoiding_walk -- no closed formula for the counts, c_4 = 100, the
  honeycomb connective constant, 3/4 and 4/3 exponents, the pivot algorithm, growing SAWs (trapped after
  about 71 steps, the shortest trap, the straight-walk probability) (most formulas did not render; nothing
  copied).
- https://en.wikipedia.org/wiki/Frieze_group -- the 7 groups with IUC, orbifold and Conway's footprint
  names, the table of horizontal mirror, vertical mirrors, glide and half-turn (nothing copied).
- https://www.karlsims.com/papers/SimsSiggraph91.pdf -- Karl Sims, "Artificial Evolution for Computer
  Graphics" (SIGGRAPH 1991): Lisp expression genotypes, function and terminal sets, the mutation kinds, the
  bias toward simplification, rate scaled by expression length, structural and subtree mating, interactive
  selection with 20-40 images (nothing copied).
- https://natureofcode.com/genetic-algorithms/ -- Daniel Shiffman, The Nature of Code ch. 9: population,
  fitness, mating pool / accept-reject / relay-race selection, midpoint crossover, 1% mutation, the
  "to be or not to be" demo numbers, exponential fitness, interactive selection (no code copied).
- https://en.wikipedia.org/wiki/Torus_knot -- (p, q) definition, knot vs link of gcd(p, q) loops, symmetries,
  unknot cases, crossing number min((p - 1) q, (q - 1) p), trefoil and cinquefoil (the parametrisation did
  not render; the standard one was used).
- https://www.microsoft.com/en-us/research/?p=344486 -- abstract of Wang, Juttler, Zheng and Liu,
  "Computation of Rotation Minimizing Frames": double reflection, fourth-order global error against
  second-order projection and rotation methods (the paper PDF did not load; the steps used are the
  method's standard form).
- https://legacy.cs.indiana.edu/ftp/techreports/TR407.pdf -- Andrew J. Hanson, "Quaternion Frenet Frames":
  Frenet frames undefined where curvature vanishes, Bishop's parallel transport frame, spreading the
  closing rotation of a closed curve evenly (nothing copied).
- https://en.wikipedia.org/wiki/Domain_coloring -- hue from the argument, lightness from the modulus, the
  HSL scheme and the sixth-roots-of-unity colours, lightness conditions, discontinuous bands, HSL streaks and
  Lab / CIECAM02 alternatives, history (Farris) (formulas did not render).
- https://en.wikipedia.org/wiki/Argument_principle -- zeros minus poles equals the winding number of f(C)
  round 0 (formulas did not render; the standard statement was used).
- https://en.wikipedia.org/wiki/Wallpaper_group -- the 17 groups with IUC and orbifold names, lattice
  types, rotation orders, mirrors and glides, the crystallographic restriction (nothing copied; the orbifold
  cost rule was not read there).
- https://en.wikipedia.org/wiki/Loop-erased_random_walk -- loop erasure in chronological order, Wilson's
  algorithm and its uniform output whatever the root, 2D paths of Hausdorff dimension 5/4.
- https://en.wikipedia.org/wiki/L%C3%A9vy_flight -- heavy-tailed (stable / Pareto) step lengths, isotropic
  directions, infinite variance unless alpha = 2, generalized central limit theorem, foraging studies (the
  tail formula did not render).
- https://natureofcode.com/random/ -- Daniel Shiffman, The Nature of Code ch. 0: random walkers, nonuniform
  choices, accept-reject, Lévy-flight exercise, Gaussian steps, Perlin walker (no code copied).
- https://en.wikipedia.org/wiki/Moir%C3%A9_pattern -- additive averaging of two layers, beat as half the
  difference of the frequencies, rotated gratings: rhombus side p / sin a, pale lines at a/2 to the
  normals (most formulas did not render; the fringe spacing was derived from the stated geometry).
- https://en.wikipedia.org/wiki/Line_moir%C3%A9 -- moiré period from base and revealing layer periods,
  magnification grows as the periods approach, fringes move faster than the revealing layer and reverse
  when p_r > p_b (formulas did not render; derived from the text).
- https://en.wikipedia.org/wiki/OpArt -- Vasarely's Zebras, Riley's Current, black-and-white figure-ground
  effects, shimmer and warp, afterimages (no images or code used).
- https://data.cgmi.workers.dev/production/Cohen2003WangTilesImage/Cohen2003WangTilesImage.pdf (reached from
  graphics.uni-konstanz.de's publication link) -- Cohen, Shade, Hiller and Deussen, "Wang Tiles for Image and
  Texture Generation" (SIGGRAPH 2003): 8/12/18-tile sets with two tiles per north-west pair, random scanline
  tiling, diamond samples per edge colour, seams on the diagonals, Poisson-disc tiles by Lloyd relaxation,
  Berger/Culik aperiodic sets (nothing copied).
- https://www.boristhebrave.com/2021/11/14/classification-of-tilesets/ -- corner (marching squares), edge
  (Wang) and blob tilesets, the corner-needs-both-edges rule giving 47 blob tiles, index by summing
  powers of two (no licence stated; nothing copied).
- https://www.algorithmicbotany.org/papers/abop/abop-ch4.pdf -- Prusinkiewicz and Lindenmayer, The
  Algorithmic Beauty of Plants, ch. 4: Vogel's formula, the 137.3 / 137.5 / 137.6 comparison, Fibonacci
  parastichies on sunflowers, the cylindrical model with equations 4.3-4.13, the (5, 8) window and the
  pineapple at 138.139542 deg (no code copied; L-system listings not used).
- https://mathworld.wolfram.com/VogelSpiral.html -- r_n = c sqrt(n), theta_n = n alpha, golden angle
  pi (3 - sqrt 5), Delone set iff the turn fraction is badly approximable (Akiyama).
- https://ar5iv.arxiv.org/html/0912.4540 -- Alvaro Gonzalez, "Measurement of areas on a sphere using
  Fibonacci and latitude-longitude lattices": P = 2N + 1, latitude asin(2i / P), longitude 2 pi i / phi,
  equal weights, at least 40% lower RMS area error (nothing copied).
- https://en.wikipedia.org/wiki/Guilloch%C3%A9 -- what guilloché is, rose engine and straight-line engine,
  uses on watches, Fabergé eggs and security printing, the security pattern as a hypotrochoid (no
  equations on the page; nothing copied).
- https://mathworld.wolfram.com/GuillochePattern.html -- definition: spirograph-like curves framed by an
  inner and outer envelope, nested sums and products of sinusoids, anti-counterfeiting use.
- https://www.mathpuzzle.com/MAA/13-Guilloche%20Patterns/mathgames_02_09_04.html -- Ed Pegg Jr, "Math Games:
  Guilloché Patterns" (MAA, 2004): banknote geometric lathes with many wheels, a family of curves blended
  between two sine boundaries with an index-shifted weight (its Mathematica code not used).
- https://bit-101.com/2017/2023/01/coding-curves-12-guilloche-patterns/ -- Keith Peters, Coding Curves 12:
  a sine wave wrapped between inner and outer radii, wavy radii, rings that share edges (no licence
  stated; ideas only, no code copied).
- https://en.wikipedia.org/wiki/Apollonian_gasket -- construction from three tangent circles, lines as
  circles, integral gaskets (-1, 2, 2, 3), (-6, 10, 15, 19), (-6, 11, 14, 15) and their symmetries, the
  2 sqrt 3 - 3 ratio for D3, dimension about 1.3057, the mod 24 local-global question (page formulas did
  not render; Python on the page not used; nothing copied).
- https://en.wikipedia.org/wiki/Soddy_circles (Descartes' theorem) -- curvature sign convention, two
  solutions for the fourth circle, the complex version for centres and that its sign need not match the
  curvature sign, lines as zero curvature (formulas did not render; standard forms used; nothing copied).
- https://arxiv.org/pdf/math/0010298v1 -- Graham, Lagarias, Mallows, Wilks and Yan, "Apollonian circle
  packings: geometry and group theory I": complex Descartes theorem, swap a4' = 2a1 + 2a2 + 2a3 - a4 and
  the same for curvature times centre, swap as inversion in the dual circle (nothing copied).
- https://en.wikipedia.org/wiki/Plotting_algorithms_for_the_Mandelbrot_set -- escape-time loop, smooth
  (continuous) colouring with a large bailout, histogram colouring, distance estimation and the Koebe 1/4
  bound, cardioid and period-2 bulb tests, periodicity checking, border tracing, perturbation for deep
  zooms (the page's formulas did not render; the example uses the standard forms it describes; nothing copied).
- https://en.wikipedia.org/wiki/Julia_set -- connected iff c is in the Mandelbrot set, Cantor dust otherwise,
  inverse iteration with a random square-root sign and its weak spots, distance estimation for Julia sets,
  c = -2 segment and c = i dendrite (pseudocode on the page not used).
- https://www.wikiwand.com/en/Burning_Ship_fractal -- the abs() update, y axis flipped when plotting,
  Michelitsch and Rössler 1992, the usual view (-2.5, 1) x (-1, 1).
- https://www.wikiwand.com/en/Newton_fractal -- Newton update with damping a, colour by root and by steps,
  z^3 - 2z + 2 with its attracting cycle 0, 1.
- https://en.wikipedia.org/wiki/Kolam -- sikku (line) kolams around a grid of dots, one closed loop,
  symmetric designs drawn on the ground in rice flour (nothing copied). The 4-fold-turn and odd-size
  result for one-line kolams is our measurement.

## Paper marbling (2026-12-21)
- https://people.csail.mit.edu/jaffer/Marbling/Dropping-Paint -- Aubrey Jaffer: the ink-drop map, its inverse for
  raster rendering, why it keeps area (annuli keep their area as they move out). Formulas used, no code copied.
- https://people.csail.mit.edu/jaffer/Marbling/Mathematics -- straight tines (z u^d along the line), circular tines,
  vortex as a circular tine with r = 0, z and u as displacement and viscosity, composition of homeomorphisms,
  rendering by mapping paint boundaries forward. Formulas used, no code copied.

## Image quilting (2026-12-21)
- https://people.csail.mit.edu/billf/papers/efrosFreeman.pdf -- Efros and Freeman, "Image Quilting for Texture
  Synthesis and Transfer" (SIGGRAPH 2001): square blocks, overlap 1/6 of the block, L2 overlap error, random pick
  within 0.1 x the best error, minimum error boundary cut E(i, j) = e(i, j) + min of the three above, the two cuts
  meeting for corner blocks; transfer with a correspondence map, alpha-weighted error, 3-5 passes with the block
  reduced by a third and matching against the previous pass. Formulas used, no code copied.

## Buddhabrot (2026-12-21)
- https://superliminal.com/fractals/bbrot/ -- Melinda Green, "The Buddhabrot Technique": random starting points,
  discard those that don't escape, re-iterate escaping ones and count hits per pixel, the limit changes the picture
  far more than for the Mandelbrot set, false colour from three limits (500 blue, 5000 green, 50000 red).
- https://mrob.com/pub/muency/buddhabrot.html -- Robert Munafo's Mu-Ency entry: named by Lori Gardi, record every z of
  an escaping orbit, random sampling gives snow while grid or staggered grids are smoother, shown sideways.

## Lyapunov fractals (2026-12-21)
- https://en.wikipedia.org/wiki/Lyapunov_fractal -- a periodic A/B sequence picks the logistic rate per step, start at
  the critical point x0 = 0.5, drop the first summand, colour stable vs chaotic; the diagonal a = b is the ordinary
  logistic map; shifting the sequence can change the picture; Mario Markus (late 1980s), Dewdney's 1991 column.
  (The page's formulas did not come through; the exponent formula used is the standard derivative r(1 - 2x).)
- https://core.ac.uk/download/62442612.pdf -- Tiago de Oliveira 2009, "Modulated Chaos as a Source of Images for Numbers":
  Markus's images as A/B sequences coded in binary; superstability, multistability and basins as the source of the
  apparent depth.

## Cornoid (2027-01-03)

- MathWorld, Cornoid: https://mathworld.wolfram.com/Cornoid.html (the parametrization, the Cartesian sextic, Shikin's construction from a horizontal chord and the tangent at one end, the length 4a[E(k) - 3K(k) + 3 Pi(1/4, k)] with k = sqrt(2) i, about 10.6017029 a, the areas (3 pi - 8) a^2/8 per loop, (3 pi + 8) a^2/4 for the envelope and 4a^2 outside the loops, and the orthoptic link to the Maltese cross curve, not built here).
- MathWorld, Double Egg Curve: https://mathworld.wolfram.com/DoubleEggCurve.html (opened while looking for the next gap; nothing built from it this run). No code copied.

## Atriphtaloid (2027-01-02)

- MathWorld, Atriphtaloid: https://mathworld.wolfram.com/Atriphtaloid.html (the sextic x^4 (x^2 + y^2) - (a x^2 - b)^2 = 0 with a, b > 0, the name atriphtothlassic curve, Haughton and Townsend's idealized sea surface via Ferreol).
- 2dcurves, Atriphtaloid: https://2dcurves.com/sextic/sextica.html (the name from atriptos, without friction, and thalassa, sea; Haughton and Longchamps; a circular algebraic curve; its formulas and shapes are images). The branches, extent, oval condition, isolated point and circularity check are our derivation. No code copied.

## Huzita-Hatori origami axioms (2027-01-02)

- Wikipedia, Huzita-Hatori axioms: https://en.wikipedia.org/wiki/Huzita%E2%80%93Hatori_axioms (the seven axioms, 0-2 solutions for axiom 5 via a circle and a line, 0-3 for axiom 6 via a common tangent of two parabolas, the Beloch fold, Pythagorean, Euclidean and cubic constructibility levels, angle trisection and doubling the cube, axiom 7 adding no new numbers, the history through Justin, Huzita, Hatori and Lang). The formulas on the page did not come through, so the solvers are ours; the heptagon example and the random solution counts are ours. No code copied.

## Lill's method (2027-01-02)

- Wikipedia, Lill's method: https://en.wikipedia.org/wiki/Lill%27s_method (Eduard Lill, 1867: segments for the coefficients turning 90 degrees counterclockwise, negative lengths backwards, zero lengths still turning; a right-angle-bouncing path at angle theta that ends at the terminus gives the root -tan(theta); Horner evaluation; the Thales circle for quadratics with 3x^2 + 5x - 2; the cubic example 3x^3 + 2x^2 - 7x + 2; clockwise turns negate roots and walking backwards gives negative reciprocals; the path resembles the deflated construction; Beloch's 1936 folding). The exact miss = p(x), the bounce positions and the Ruffini path lengths are our measurements. No code copied.

## Beloch's fold and curve (2027-01-02)

- Manami Niijima, On Beloch's curve that appears when solving real cubics with origami (arXiv 2312.10780): https://arxiv.org/pdf/2312.10780 (Beloch's 1936 fold via Huzita-Justin-Hatori axiom 6 for x^3 - ax^2 - bx + c = 0, the curve F(x, y) = 2(q - y)^2 - (q + y)(q - y)(p - x) - (p - x)^2 (p + x) with (p, q) = (b, a + c), its parametrization, P as the only singular point classified by 4p + q^2, the Hessian -4(4p + q^2), the rotation number of the loop about A, and the ophiuride and cissoid as members of the general family). The delian and trisection examples, the loop parameters r^2 - q r - p = 0 and all numeric checks are ours. No code copied.

## Ophiuride (2027-01-02)

- MathWorld, Ophiuride: https://mathworld.wolfram.com/Ophiuride.html (the cubic x(x^2 + y^2) + (ax - by)y = 0, the polar form r = (b sin theta - a cos theta) tan theta, the cissoid at a = 0, the pedal of a parabola from a point on its vertex tangent (credited to Ferreol), the curvature formula with an undefined t, the brittle-star name). Measured: t is the polar angle. Which parabola (y + a)^2 = -4bx, the asymptote x = b and the node's tangents are our derivation.
- 2dcurves, Ophiuride: https://2dcurves.com/cubic/cubicop.html (the form x^3 + xy^2 - y^2 + axy = 0 and the cissoid as the case a = 0). No code copied.

## Besace (2027-01-02)

- 2dcurves, Besace: https://2dcurves.com/quartic/quarticbs.html (named by Cramer in 1750, studied by Gerono, a Lissajous curve, the lemniscate of Gerono at parameter zero, near a parabola for a large parameter, a circle-and-projection construction; its formulas are images we could not read, so the construction is not built here).
- John D. Cook, fitting the Meta logo with a besace (republished on Pipedot): https://pipedot.org/75XB0 (the parametrization x = a cos t + b sin t, y = -sin t (a cos t + b sin t) and the fit a = 97.98, b = 20, which the author calls not a great match). Its Mathematica line carries no licence, so nothing was copied; the quartic, the Gerono-plus-shear form, the fixed 2:1 aspect and the loop area are our derivation, measured in the example.

## Talbot's curve (2027-01-02)

- MathWorld, Talbot's Curve: https://mathworld.wolfram.com/TalbotsCurve.html (the negative pedal of an ellipse about its centre, four cusps and two double points for e^2 > 1/2, the parametric forms, area (10a^2 b^2 - a^4 - b^4) pi/(8ab), length 4bK(e), curvature, tangential angle, the equidistance reading of the half curve). Measured: the length holds only without cusps, the curvature's sign flips between cusps, and the tangential angle is the normal's.
- MacTutor, Talbot's Curve: https://mathshistory.st-andrews.ac.uk/Curves/Talbots/ (the same parametrization with f for the focal distance, and the e^2 > 1/2 condition for cusps and nodes). No code copied.

## Cayley's sextic (2027-01-02)

- Wikipedia, Cayley's sextic: https://en.wikipedia.org/wiki/Cayley%27s_sextic (the Cartesian equation 4(x^2 + y^2 - (a/4)x)^3 = 27(a/4)^2(x^2 + y^2)^2, intercepts, the node at (-a/8, 0), the parametrization with period pi, the cardioid-pedal relation, membership in the sinusoidal spirals, and the history: Maclaurin 1718, Cayley, named by Archibald). The stored copy's polar form reads r = 4a cos3(theta/3), which contradicts its own Cartesian form and intercepts; our check uses r = a cos^3(theta/3). The length and the n -> n/(n + 1) pedal rule are general knowledge, measured in the example. No code copied.

## Scarabaeus (2027-01-02)

- MathWorld, Scarabaeus Curve: https://mathworld.wolfram.com/ScarabaeusCurve.html (the sextic (x^2 + y^2)(x^2 + y^2 + ax)^2 - b^2 (x^2 - y^2)^2 = 0, r = b cos 2 theta - a cos theta, the quadrifolium at a = 0, the pedal of an astroid of scale 2b turned by -pi/4 and centred at (-a, 0), the signed area (pi/2)(a^2 + b^2) and its difference from the union's area, the beetle-curve name after Ferreol). The origin-pass count is our measurement. I also opened MathWorld's Trident of Descartes page, but it only gives one special trident equation, so nothing was built from it. No code copied.

## Conchoid of Durer (2027-01-02)

- Wikipedia, Conchoid of Durer: https://en.wikipedia.org/wiki/Conchoid_of_D%C3%BCrer (the construction with q + r = b and points at distance a from Q; two rational components with asymptotes; a loop for a > b and a cusp at (0, a) for a = b; the special cases a = 0 and b = 0; the parabola envelope and the glissette; Durer's muschellini, one branch drawn).
- MathWorld, Durer's Conchoid: https://mathworld.wolfram.com/DuerersConchoid.html (the Cartesian quartic, a parametrization after Ferreol, asymptotes y = +-a/sqrt2, the two finite singular points and their types after Fettis 1983, the b = 0 and a = 0 factorizations, Durer's a = 16, b = 13 in 1525). No code copied.

## Trident of Newton (2027-01-02)

- MathWorld, Trident of Newton: https://mathworld.wolfram.com/TridentofNewton.html (ax^3 + bx^2 + cx + d = xy; cuts the axis in one or three points; the y-axis an asymptote to two branches tending to contrary parts; four infinite legs; Newton's 66th cubic).
- MacTutor, Trident: https://mathshistory.st-andrews.ac.uk/Curves/Trident/ (xy = cx^3 + dx^2 + ex + f; Newton and Descartes; Newton's 72 species with six missed, Plucker's 219; not a parabola despite the name parabola of Descartes).
- Wikipedia, Trident curve: https://en.wikipedia.org/wiki/Trident_curve (cubic; ordinary double point in the projective plane; a double point at the origin for special parameters; genus zero). The stored copy had no formulas. Descartes' use of the curve to construct sixth-degree equations was not tested. No code copied.

## Serpentine curve (2027-01-02)

- Wikipedia, Serpentine curve: https://en.wikipedia.org/wiki/Serpentine_curve (the cubic x^2 y + a^2 y - abx = 0, y = abx/(x^2 + a^2), the cot and tan parametrizations, the derivative and second derivative, two curvature formulas, the flipped curve y^2 (x^2 + 1)^2 = x^2). Measured: the stored derivative's (a - x)(a - x) factor is wrong and (a^2 - x^2) matches; the parametric curvature formula's csc^4 4 was read as csc^4 t. The collinear inflections are the general cubic fact, measured. No code copied.

## Bicorn (2027-01-01)

- MathWorld, Bicorn: https://mathworld.wolfram.com/Bicorn.html (cocked hat curve; parametric and Cartesian forms; cusps at (+-a, 0); area (16 sqrt3 - 27) pi a^2/3; curvature and tangential angle; arc length about 5.0565300a; Sylvester 1864, Cayley 1867). Measured: the curvature formula is right in size but its sign is flipped for |t| > pi/2, and the stored tangential-angle expression equals the true angle divided by 6t. The Wikipedia page was skipped earlier because its stored copy had no equations. No code copied.

## Devil's curve (2027-01-01)

- MathWorld, Devil's Curve: https://mathworld.wolfram.com/DevilsCurve.html (Cartesian, polar and parametric equations; vertical or horizontal hourglass by |a| vs |b|; the a = b factorization into a circle and y = +-x; the electric motor curve y^2 (y^2 - 96) = x^2 (x^2 - 100) from Cundy and Rollett; the crunode at the origin; the closed-form area of the two bounded lobes and its limit; Cramer 1750, Lacroix 1810). The Lauricella-function perimeter and the double devil's curve were not tested. The Wikipedia page was skipped earlier because its stored copy had no equations. No code copied.

## Bifolium (2027-01-01)

- Wikipedia, Bifolium: https://en.wikipedia.org/wiki/Bifolium (a quartic plane curve; the construction from a circle through O and its tangent at O with PQ parallel to the tangent and PQ = OQ; total area about 0.10 for a = 1). The stored copy had no formulas; (x^2 + y^2)^2 = a x^2 y and r = a sin(theta) cos^2(theta) are general knowledge, and the construction's scale a = 4d and the Kepler-folium link are our measurements. No code copied.

## Quadrifolium (2027-01-01)

- Wikipedia, Quadrifolium: https://en.wikipedia.org/wiki/Quadrifolium (a rose curve with angular frequency 2, a second algebraic form after a 45 deg turn, genus zero, a dual curve, area exactly half the circumcircle, perimeter through the complete elliptic integral of the second kind and the AGM). The stored copy had no formulas; the polar and Cartesian equations, 8aE(3/4), the rational parametrization and the hypotrochoid are general knowledge or our derivation. The dual curve was not tested. No code copied.

## Bullet-nose curve (2027-01-01)

- Wikipedia, Bullet-nose curve: https://en.wikipedia.org/wiki/Bullet-nose_curve (the quartic a^2 y^2 - b^2 x^2 = x^2 y^2, a rational quartic with three inflection points and three projective double points, the series f(z) = sum C(2n, n) z^(2n+1), the branches at the origin). Measured: the branches are +-2b f(x/(2a)), not the stored copy's f(x/(2a)) +- 2b; only two real inflections were found (both at the node), so the page's three is not reproduced over the reals. The parametric form, asymptotes, hyperbola link and area are general knowledge or our derivation. No code copied.

## Named quartic plane curves (2027-01-01)

- Wikipedia, Cruciform curve (served as the Quartic plane curve article): https://en.wikipedia.org/wiki/Cruciform_curve (14 constants and Cramer's theorem that 14 points in general position fix one quartic; the ampersand with three ordinary double points and genus 0; the bean with an ordinary triple point at the origin; the bicuspid with two cusps and genus 1; the bow with a single triple point; the cruciform with three projective double points, its correspondence with the ellipse under x -> 1/x, y -> 1/y, and the inverse Pythagorean theorem). The stored copy had no equations; the five curve equations used are general knowledge, and each property tested is one the page states. The cruciform's rational parametrization for a = 1, b = 2 was missing and not tested. No code copied.

## Kappa curve (2027-01-01)

- Wikipedia, Kappa curve: https://en.wikipedia.org/wiki/Kappa_curve (the quartic x^2 (x^2 + y^2) = a^2 y^2, x = a sin t, y = a sin t tan t, r = a tan(theta), the asymptotes x = +-a, a curvature formula, a tangential angle, the slope by infinitesimals and by implicit differentiation). Measured: the curvature formula as printed in the stored copy fits only with theta replaced by 90 deg - theta, and the tangential angle equals minus the radius-to-tangent angle, not the tangent's direction. The tacnode and the area pi a^2/4 are our derivation. No code copied.

## Piriform quartic (2027-01-01)

- MathWorld, Piriform Curve: https://mathworld.wolfram.com/PiriformCurve.html (the quartic a^4 y^2 = b^2 x^3 (2a - x), the parametric form with the cusp at t = 3 pi/2, the teardrop map, area pi ab, the centroid, the longest vertical chord, the signed curvature, Ferreol's construction, the cylindrical-sinusoid projection; Wallis 1685, Bonnet 1844, de Longchamps 1886 via MacTutor). The inflection location is our derivation. The cylindrical-sinusoid projection was not tested. Wikipedia had no page under Piriform curve. No code copied.

## Trifolium (2027-01-01)

- Wikipedia, Trifolium curve: https://en.wikipedia.org/wiki/Trifolium_curve (names: three-leaved clover, three-petaled rose, torpille of de Longchamps; a quartic with a triple point at the origin; any line through the origin meets it again; links to Kepler's folium (Lawrence 1972) and to the folium of Descartes). The stored copy had no equations and calls the curve both quartic and sextic; r = a cos(3 theta), the Cartesian quartic, Kepler's folium family, the length 6aE(8/9), the hypotrochoid and the deltoid pedal are general knowledge or our derivation, measured. The page's "triple point made of 4 arcs" (Dana-Picard) was not tested. No code copied.

## Tschirnhausen cubic (2027-01-01)

- Wikipedia, Tschirnhausen cubic: https://en.wikipedia.org/wiki/Tschirnhausen_cubic (names, a nodal cubic with 60 degrees inside the loop, no finite inflection, equilateral tangent triangles on lines through the focus, the caustic of a parabolic mirror, the negative pedal of a parabola about its focus and its pedal back, Catalan's trisection, the double-speed radiodrome, the vertex as the curvature maximum, the only cubic Pythagorean hodograph curve). The page's equations were missing from the stored copy; r = a sec^3(theta/3), the parametric form and the pursuit formula are general knowledge or our derivation, measured. The parabola caustic was not tested. No code copied.

## Quadratrix of Hippias and the cochleoid (2027-01-01)

- Wikipedia, Quadratrix of Hippias: https://en.wikipedia.org/wiki/Quadratrix_of_Hippias (the square with a rotating and a sliding line arriving together, a transcendental curve, the removable singularity at the endpoint, angle division through the proportional height, Dinostratus' squaring of the circle with Euclid's geometric mean theorem, Sporus' objection that the endpoint has no unique crossing, inversion into the cochleoid and back).
- Wikipedia, Cochleoid: https://en.wikipedia.org/wiki/Cochleoid (snail-shaped, the inverse of Hippias' quadratrix). The equations, the 2a/pi endpoint, the area and the cochleoid's polar form were missing from the stored copies: general knowledge or our derivation, measured. No code copied.

## Kampyle of Eudoxus (2026-12-31)

- Wikipedia, Kampyle of Eudoxus: https://en.wikipedia.org/wiki/Kampyle_of_Eudoxus (x^4 = a^2 (x^2 + y^2) without the origin, r = a sec^2 theta, x = a sec t, y = a tan t sec t, symmetry about both axes, x-intercepts (+-a, 0), four inflections at (+-a sqrt6/2, +-a sqrt3/2), and the explicit top half with its Catalan-number series). The page's sentence on the asymptote was cut off; the parabola y = x^2/a - a/2 and the a^3/(8x^2) gap are our reading, measured. The Devil's curve and bicorn pages were also opened but their equations were missing, so they were not used. No code copied.

## Semicubical parabola (2026-12-31)

- Wikipedia, Semicubical parabola: https://en.wikipedia.org/wiki/Semicubical_parabola (cuspidal cubic, real points only for x >= 0, similarity to the unit curve, the regular parametrisation except at the cusp, the tangent on the upper branch meeting the lower branch at one further point, the length 9.073 to (4, 8), the evolute of a parabola as a semicubical parabola shifted by 1/2, the isochrone property, Neile 1657 and van Heuraet 1659). The equation, the -t/2 parameter, the length formula, the (27/16) coefficient and the isochrone's shape were not in the stored copy: general knowledge or our derivation, measured. No code copied.

## Hippopede (2026-12-31)

- Wikipedia, Hippopede: https://en.wikipedia.org/wiki/Hippopede (c > 0 and c > d, a bicircular rational quartic symmetric about both axes, Booth's oval for d > 0 and Booth's lemniscate for d < 0, the lemniscate of Bernoulli at d = -c, Proclus and Eudoxus, the spiric section of a torus cut parallel to its axis and tangent to its interior circle, the torus from a circle of radius a turned about an axis at distance b). The equation and polar form were missing from the stored copy; c = 4ab, d = 4b(a - b) were fitted by us, and the 1/2 convexity threshold is general knowledge, measured. No code copied.

## Fermat's spiral and the lituus (2026-12-31)

- Wikipedia, Fermat's spiral: https://en.wikipedia.org/wiki/Fermat%27s_spiral (r = a sqrt(phi), two branches meeting smoothly with no double points, turn spacing inversely proportional to distance, curvature 0 at the origin with the x axis as tangent, the monotone polar slope angle, the a^2 pi^2 first turn and 2 a^2 pi^2 stripes, inversion to the lituus meeting on the unit circle at phi = 1/a^2 with the tangent at the origin as the lituus's asymptote, Vogel's 1979 golden-angle model).
- Wikipedia, Lituus (mathematics): https://en.wikipedia.org/wiki/Lituus_(mathematics) (r = a/sqrt(theta), Cotes' name in Harmonia Mensurarum). Vogel's r = c sqrt(n) form and the Fibonacci neighbour steps are general knowledge, measured. No code copied.

## Hyperbolic spiral (2026-12-31)

- Wikipedia, Hyperbolic spiral: https://en.wikipedia.org/wiki/Hyperbolic_spiral (reciprocal relation of r and phi, pitch angle growing with distance against the logarithmic and Archimedean spirals, the asymptotic line and asymptotic point, the inverse of an Archimedean spiral, the central projection of a helix, equal-length arcs and staggered race starts, sector area proportional to the difference of radii, Varignon 1704, Maxwell's rolling spiral tracing a tractrix, Cotes spirals and the inverse-cube law). The equations were lost from the stored copy: r = a/phi, the asymptote y = a, the area constant a/2 and the orbit energy are general knowledge or our derivation, measured. No code copied.

## Watt's curve (2026-12-31)

- Wikipedia, Watt's curve: https://en.wikipedia.org/wiki/Watt%27s_curve (two circles of radius b centred 2a apart, a rod of length 2c, its midpoint's tricircular sextic, d^2 = a^2 + b^2 - c^2, the existence condition a < b + c and c < b + a, the origin condition b < a + c and the b = a + c case, the lemniscate at a = c, b = sqrt2 c, the circle-plus-Booth split at d = b, the d = 0 figure eight, the shape classes by d and by a against c, and fifth-order contact with the tangent when a, b, c form a right triangle). The polar equation was missing from the stored copy. The b = a + c quadruple point was not reproduced: I measured two branches touching, multiplicity 2. No code copied.

## Cartesian oval (2026-12-31)

- Wikipedia, Cartesian oval: https://en.wikipedia.org/wiki/Cartesian_oval (the locus d(P, S) + m d(Q, S) = a, the four sign equations forming one quartic, the ellipse and circle cases, two generally disjoint nested ovals with at least one focus inside both, Chasles' third focus on the same line, Descartes' aplanatic lens from matching the distance ratio to Snell's sine ratio, the wavefront and caustic remarks, Newton's and Maxwell's work). The quartic, the limacon condition and the third-focus position were missing or not given; the closed form for R was fitted by us to the measurement, the limacon focus is our derivation, and the spherical-wavefront and evolute remarks are untested. No code copied.

## Limacon (2026-12-31)

- Wikipedia, Limacon: https://en.wikipedia.org/wiki/Lima%C3%A7on (a circle rolling outside an equal circle, or around a circle of half its radius; epitrochoid and quartic; the cardioid as the cusp case; inner loop, dimple with two inflection points and convex shapes; the limacon trisectrix as a member of the rose family; pedal of a circle, conchoid of a circle from a point on it, inverses of conics from a focus with ellipse, parabola and hyperbola cases, and an envelope of circles through a fixed point). The equations, thresholds and area formulas were lost from the stored copy, so those are general knowledge, measured. The stored copy says the circles' centres lie on a line; with a line every circle also passes through P's mirror image and there is no envelope (measured), so I used centres on a circle. No code copied.

## Kaleidocycle (2026-12-31)

- Wikipedia, Kaleidocycle: https://en.wikipedia.org/wiki/Kaleidocycle (six tetrahedra or disphenoids joined on opposite edges into a cycle, the name flexahedron, continuous twisting about the ring axis showing four sets of six triangular faces, even counts 8, 10, 12 chaining into cycles with a central gap that depends on the proportions, Wallace Walker's name and the 1977 book with Doris Schattschneider). The page gives no proportions, no degrees of freedom and no hinge-angle formula; the joint model, the twist-sign classes, the family curve, the rank, the 2a/sqrt3 limit and the a - L/2 gap are ours, measured. No code copied.

## Strophoid (2026-12-31)

- Wikipedia, Strophoid: https://en.wikipedia.org/wiki/Strophoid (the construction with curve C, pole O and fixed point A, KP1 = KP2 = AK, AP1 perpendicular to AP2, oblique and right strophoids, the right strophoid with C the y axis, A the origin and O = (a, 0), the asymptote x = -a, the crunode and asymptote y = b of the oblique case, and the strophoid of a circle through O and A as two circles). The equations were lost from the stored copy and the page gives no areas; the cubic was picked by measurement and the two areas are general knowledge, measured. No code copied.

## Nephroid and caustics (2026-12-31)

- Wikipedia, Nephroid: https://en.wikipedia.org/wiki/Nephroid (epicycloid with two cusps from a circle half the fixed one's radius, degree-6 algebraic curve, envelope of circles, envelope of chords from each point to the point three times further along, caustic of parallel light reflected in half a circle, the evolute as a nephroid half as large turned 90 deg). The stored copy lost the formulas; the length 24a, area 12 pi a^2, the cardioid caustic of a rim source with a = R/3 and the caustic scale a = R/4 are general knowledge, measured by the example. The page does not mention coffee cups. No code copied.

## Folium of Descartes (2026-12-30)

- Wikipedia, Folium of Descartes: https://en.wikipedia.org/wiki/Folium_of_Descartes (Descartes 1638 and the tangent challenge Fermat solved, a rational parametrisation whose parameter ranges give the loop and two wings, symmetry in y = x, a double point at the origin, a slanted asymptote, stated loop and wing areas, and the trisectrix of Maclaurin by a 45 deg rotation and a stretch). The stored copy lost every formula; x^3 + y^3 = 3axy, the parametrisation, the asymptote, the areas 3a^2/2 and the trisectrix equation are general knowledge, and the stretch sqrt 3 and the trisection point A = (b, 0) were found by fitting. No code copied.

## Witch of Agnesi (2026-12-30)

- Wikipedia, Witch of Agnesi: https://en.wikipedia.org/wiki/Witch_of_Agnesi (construction from a circle on diameter OM and the tangent at M, the graph of the derivative of arctan, area 4x the circle, solid about the asymptote 2x the torus, the circle as osculating circle at the vertex, two finite inflection points, largest rectangle with height the radius and width twice the diameter, the Cauchy density and its missing mean, Runge's phenomenon on [-5, 5], history from Fermat and Grandi to Agnesi and Colson). The equations were stripped from the stored copy; the closed form and the inflection positions are general knowledge, measured. The page's line that the vertex is the only point of extreme curvature is not reproduced: signed curvature peaks again at +-2.233a. No code copied.

## Deltoid (2026-12-30)

- Wikipedia, Deltoid curve: https://en.wikipedia.org/wiki/Deltoid_curve (hypocycloid of three cusps with the fixed circle three times the rolling one, quartic rational curve, area twice the rolling circle, perimeter 16a, a segment sliding with its ends on the curve while tangent to it, the tangency point going round twice per round of the ends, Kakeya needle, Steiner's deltoid as the envelope of Simson lines, area bisectors of a triangle). The formulas were stripped from the stored copy, and its incircle line (R/2, 3a/2) does not match the measured nearest distance a. The constant length 4a and the nine-point circle as the envelope's incircle are general knowledge, measured. No code copied.

## Reuleaux triangle (2026-12-30)

- Wikipedia, Reuleaux triangle: https://en.wikipedia.org/wiki/Reuleaux_triangle (compass construction and the three-disk intersection, constant width with inradius + circumradius = width, Blaschke-Lebesgue minimal area, Barbier's perimeter, 120 deg corners, rotation in a square covering about 98.8% with the centre on four ellipse arcs, Watts square drill, Wankel rotor not of constant width, level rollers and axles bouncing three times per turn, Reuleaux polygons). The formulas were missing from the stored copy; the area (pi - sqrt 3) s^2 / 2, the exact sweep 2 sqrt 3 + pi/6 - 3 and support-function bodies are general knowledge, measured by the example. No code copied.

## Lemniscate of Bernoulli (2026-12-30)

- Wikipedia, Lemniscate of Bernoulli: https://en.wikipedia.org/wiki/Lemniscate_of_Bernoulli (Cassini oval through the midpoint, a^2 = 2c^2 for the area, rational quartic with a rational parametrisation, arc length through the lemniscate constant and the AGM, inverse of a hyperbola about the midpoint of its foci, Watt's linkage as a crossed parallelogram, torus section tangent to the inner equator, perpendicular tangents at 45 deg, the sinusoidal-spiral table n = -2, -1, -1/2, 1/2, 1, 2). The formulas were lost in the stored copy; the equations, the parametrisation and the value of varpi are general knowledge. The page does not give the Watt bar ratio or the torus proportions; the example found cranks = ground/sqrt 2 and centre radius = 2 x tube radius by fitting. No code copied.

## Conchoid and cissoid (2026-12-30)

- Wikipedia, Conchoid of Nicomedes: https://en.wikipedia.org/wiki/Conchoid_of_Nicomedes (the copy served covers conchoids in general: pole, curve and length d, the two points at distance d along each ray, the line case as Nicomedes' conchoid, the circle case as a limacon, three cases by d against the pole's distance). The stored copy lost its formulas and says nothing on trisection or area; r = a sec(theta) +- d and the trisection with d = 2 OP are general knowledge, measured by the example.
- Wikipedia, Cissoid of Diocles: https://en.wikipedia.org/wiki/Cissoid_of_Diocles (circle radius a at (a, 0), tangent x = 2a, the projection locus P -> Q -> R, Newton's sliding right angle, the Delian problem through two mean proportionals, pedal of a parabola from its vertex, rolling congruent parabolas, inverse of x = y^2 from the vertex, the tangent line as asymptote). The equations did not survive the extract; y^2 (2a - x) = x^3 and the area 3 pi a^2 are general knowledge, measured. No code copied.

## Involute gear (2026-12-30)

- Wikipedia, Involute gear: https://en.wikipedia.org/wiki/Involute_gear (involute as the unwound taut string from the base circle, single contact point on a line of action tangent to both base circles, constant angular velocity ratio, mounting distance not changing the tooth action, pitch point, 20 deg stock pressure angle with 14.5 and 25 less common, same-direction gears). The fetch returned a stored copy with no formulas; module, addendum 1 m, dedendum 1.25 m, the involute function tan a - a and the tooth half-angle formula are general knowledge, and the mesh test checks them blind. No code copied.

## Brachistochrone (2026-12-30)

- Wikipedia, Brachistochrone curve: https://en.wikipedia.org/wiki/Brachistochrone_curve (the inverted cycloid from a cusp, speed set by the fall height only, top speed where the path is horizontal after a fall of D, Bernoulli's refraction argument with a constant v_m, Galileo's quarter-circle conjecture, the tautochrone using the lower half). The fetch returned a stored copy with the equations stripped; the descent time phi_end sqrt(r/g), the period pi sqrt(r/g) and the cycloid's bottom radius 4r are general knowledge that the example measures. No code copied.

## Catenary (2026-12-30)

- Wikipedia, Catenary: https://en.wikipedia.org/wiki/Catenary (y = a cosh(x/a), constant horizontal tension T0 = w a and T = w y, radius of curvature equal to the normal length, the tractrix as the involute from the vertex, the rolling parabola's focus, Hooke's hanging chain and inverted arch, the catenoid, square wheels on inverted catenaries, catenary vs parabola). The fetch returned a stored copy without the sag formulas. The discrete chain model, the 1/N^2 rate, the square-wheel bump width and the flat-road rise are ours, measured by the example. No code copied.

## Euler spiral (2026-12-30)

- Wikipedia, Euler spiral: https://en.wikipedia.org/wiki/Euler_spiral (curvature linear in arc length, Fresnel integrals with a normalisation factor, two limit points found by Euler, the normalised relation 2 Rc Ls = 1, railway and highway transition curves, Cornu's method for knife-edge diffraction, photonics bends, Raph Levien's Spiro). The extract dropped the formulas; the limit value sqrt(pi/8) and the diffraction peak near 1.37 at v near 1.22 are standard values from general knowledge that the example measures. No code copied.
- Wikipedia, Temari (toy): https://en.wikipedia.org/wiki/Temari_(toy) (opened while choosing a topic; it names simple, 8-combination and 10-combination divisions but gives no geometry, so temari stays on the gap list).

## Spidron (2026-12-30)

- Wikipedia, Spidron: https://en.wikipedia.org/wiki/Spidron (a figure of triangles sharing legs, alternating equilateral and 30-30-120 isosceles triangles shrinking toward a centre, a spidron as two semi-spidrons on a shared long side turned 180 degrees and a hornflake when mirrored, Erdely's start from a hexagon joining each corner to the one after next, hexagon spidrons tiling the plane, folded spidrohedra, Erdely 1970s). The page gives no area or scale formulas; the example measures them. Folding into 3D is untested. No code copied.

## Polyhexes (2026-12-30)

- Wikipedia, Polyhex (mathematics): https://en.wikipedia.org/wiki/Polyhex_(mathematics) (definition, Klarner, the names up to hexahex and the seven tetrahex names, the table of free, holed, one-sided and fixed counts for n = 1..10, the first hole at n = 6, a symmetry breakdown of the 116 polyhexes up to hexahexes, tiling facts, the link to polycyclic aromatic hydrocarbons). Every count in the table up to n = 8 was reproduced. The symmetry breakdown (2, 3, 9, 8, 16, 78) was not: my stabiliser count gives 2, 3, 9, 9, 23, 69 and one hexahex with 3-fold rotation and no mirror, consistent with the fixed and one-sided totals. No code copied.

## Ammann-Beenker tiling (2026-12-30)

- Wikipedia, Ammann-Beenker tiling: https://en.wikipedia.org/wiki/Ammann%E2%80%93Beenker_tiling (nonperiodic tiling from Ammann's prototiles or Beenker's cut and project, a slab of the tesseractic honeycomb with an octagonal acceptance domain, eightfold symmetry, the octagon split into regions A to F for the vertex configurations, silver ratio and Pell numbers in the substitution, Beenker's overlay of two square lattices). The page gives no tile-count ratio; the example compares with sqrt(2), the usual figure, and only reports the measured value. No code copied.

## Rep-tiles and the chair tiling (2026-12-30)

- Wikipedia, Chair tiling: https://en.wikipedia.org/wiki/Chair_tiling (a nonperiodic substitution tiling from L-tromino prototiles, which are rep-tiles; the chair tile alone is not aperiodic; trilobite and cross tiles enforce its structure; cut-and-project view). The page shows the substitution only as a figure; the example finds it by exact search.
- Wikipedia, Rep-tile: https://en.wikipedia.org/wiki/Rep-tile (definition of rep-n and irrep-n, Golomb and Gardner, the 1:2 right triangle as rep-5, L-tetromino rep-9 with at least fourteen self-tilings, L-tromino, L-tetromino, P-pentomino and sphinx being rep-n^2 for every n, fractal rep-tiles). No code copied.

## Sierpinski arrowhead curve and Sierpinski curve (2026-12-30)

- Wikipedia, Sierpinski curve: https://en.wikipedia.org/wiki/Sierpi%C5%84ski_curve (the closed Sierpinski curves filling the unit square, unbounded length, enclosed area tending to 5/12, its L-system with F and G at 45 degrees; the arrowhead curve, its A/B substitution and XF L-system at 60 degrees, identical to the Sierpinski triangle in the limit, the even/odd endpoint behaviour, a ternary construction). The page did not give the arrowhead's dimension or length growth; the example measures them. No code copied.

## Pinwheel tiling (2026-12-29)

- Wikipedia, Pinwheel tiling: https://en.wikipedia.org/wiki/Pinwheel_tiling (Radin's tilings from Conway's construction, a right triangle splitting into five isometric copies, four copies meeting at the midpoint of the middle side, a central copy turned by an angle that is not a rational multiple of pi, infinitely many orientations spread uniformly, rational vertices, matching rules, quaquaversal tiling, Federation Square). The extract dropped the side lengths and the scale factor; the example uses the 1-2-sqrt(5) triangle and finds the split by exact search. The page's remark that the central copy has no side parallel to the original's did not hold in my measurement (every child keeps one side direction of the parent, via the hypotenuse), so the example checks the turn angle instead. No code copied.

## Rauzy fractal (2026-12-29)

- Wikipedia, Rauzy fractal: https://en.wikipedia.org/wiki/Rauzy_fractal (tribonacci word read as unit steps, the coloured staircase projected onto the contracting plane and staying bounded, three self-similar pieces, periodic tiling by translation, boundary dimension about 1.0934, connected and simply connected, the Pisot eigenvalue structure, other unimodular Pisot substitutions). The extract dropped the substitution rules and formulas; the example uses the usual 1->12, 2->13, 3->1 and checks the stated properties numerically. The boundary dimension is not checked. No code copied.

## Zeckendorf representation (2026-12-29)

- Wikipedia, Zeckendorf's theorem: https://en.wikipedia.org/wiki/Zeckendorf%27s_theorem (statement and proof outline, the greedy algorithm with the 11, 13, 31 and 64 examples, Knuth's Fibonacci multiplication being commutative and associative, Fibonacci coding, negafibonacci representation of all integers with the -11, 12, 24, -43 examples, the 100101001 code for 24 and odd length for positive integers). The extract dropped the product's formula; the example uses the usual definition a o b = sum F(c_i + d_j) over the two representations. No code copied.

## Kolakoski sequence (2026-12-29)

- Wikipedia, Kolakoski sequence: https://en.wikipedia.org/wiki/Kolakoski_sequence (definition as its own run-length encoding, the generation rule with odd runs of 1s and even runs of 2s, linear-time generation, the open question of a 1/2 density with Chvatal's 0.50084 and Nilsson's 0.500080 upper-density bounds and computations to 10^13 terms, not eventually periodic, cube-free, the reversal question, the cyclic tag system view, stage lengths). No code copied.

## Calkin-Wilf tree (2026-12-29)

- Wikipedia, Calkin-Wilf tree: https://en.wikipedia.org/wiki/Calkin%E2%80%93Wilf_tree (children a/(a+b) and (a+b)/b, every positive rational once, parents, breadth-first sequence and the denominator-numerator chain, fusc(n)/fusc(n+1), bit-reversal relation to the Stern-Brocot tree, hyperbinary representations, run lengths and continued fractions with the 1081 and 3/4 examples). The extract left out Newman's formula; the example uses the commonly quoted form x -> 1/(2 floor(x) - x + 1) and checks it against the tree. No code copied.

## Fibonacci word fractal (2026-12-29)

- Wikipedia, Fibonacci word fractal: https://en.wikipedia.org/wiki/Fibonacci_word_fractal (curve drawn from the Fibonacci word by the odd-even drawing rule, three shapes by n mod 3, no self-intersection, self-similar with a link to the silver ratio, Hausdorff dimension in terms of the golden ratio, Fibonacci tile and snowflake tiling the plane, Monnerot-Dumaine). The extract dropped the turn directions and formulas; the example uses the standard rule (turn on 0, left on even k) and checks the stated properties. The dimension value 3 ln(phi)/ln(1+sqrt(2)) is taken from general knowledge and only compared against our box count. No code copied.

## Ford circles (2026-12-29)

- Wikipedia, Ford circle: https://en.wikipedia.org/wiki/Ford_circle (a circle tangent to the x-axis at each reduced fraction; tangent when the fractions are Farey neighbours, otherwise disjoint; no two interiors meet; Farey and Stern-Brocot links; total area in the unit square below 1, tied to the totient, zeta and Apery's constant; part of an Apollonian gasket; horocycles; Lester Ford 1938). The extract dropped the formulas; the standard centre and radius are used and checked, and the area's closed form is our derivation. No code copied.

## Bertrand paradox (2026-12-29)

- Wikipedia, Bertrand paradox (probability): https://en.wikipedia.org/wiki/Bertrand_paradox_(probability) (Bertrand 1889; random endpoints 1/3, random radial point 1/2, random midpoint 1/4; Jaynes 1973 invariance under translation and scale picks 1/2, his thrown straws; method 2 invariant to both, method 3 only to scale, method 1 to neither; Drory 2015; spinner, straw and fly experiments). Samplers, the straw throw and the translated-circle test are ours; mean chord lengths are our derivations. No code copied.

## Buffon's needle (2026-12-29)

- Wikipedia, Buffon's needle problem: https://en.wikipedia.org/wiki/Buffon%27s_needle_problem (crossing probability 2l/(t pi) for l <= t and the pi estimate; Lazzarini 1901, l = 5/6 t, 3,408 tosses, 355/113, criticised as confirmation bias; Barbier's 1860 noodle argument; Laplace's grid with P(A) = 1/pi, P(A, not B) = 3/(4 pi), 100 grid drops ~ 222 parallel; Buffon 1733 and 1777). Simulations, seeds and noodle shapes are ours. No code copied.

## Spherical harmonics (2026-12-29)

- Wikipedia, Spherical harmonics: https://en.wikipedia.org/wiki/Spherical_harmonics (eigenfunctions of the Laplace-Beltrami operator, 2l+1 per degree, orthonormal, Condon-Shortley phase, real tesseral forms, nodal lines |m| meridians and l - |m| latitudes, Unsold's theorem, graphics uses, Laplace 1782, Thomson and Tait 1867). The normalisation, eigenvalue sign and Unsold sum did not come through in the extract, so the standard forms are used and each is checked numerically. No code copied.

## Polyiamonds (2026-12-29)

- Wikipedia, Polyiamond: https://en.wikipedia.org/wiki/Polyiamond (polyforms of equilateral triangles; free and one-sided forms; free counts 1, 1, 1, 3, 4, 12 for orders 1 to 6; 22 Blokus Trigon pieces; possible symmetries and minimum sizes, asymmetric at 5, 3-fold without mirror at 7; VERHEXT). Lattice code, enumeration, symmetry groups and rhombus tilings are ours; counts beyond order 6 and the tiling count are measured, not from the source. No code copied.

## Soma cube (2026-12-28)

- Wikipedia, Soma cube: https://en.wikipedia.org/wiki/Soma_cube (Piet Hein, 1933; six tetracubes and one tricube, 27 cubes; one mirror pair; 240 distinct solutions not counting rotations and reflections, found by Conway and Guy in 1961; Parker Brothers' 1,105,920; the T piece always fills two corners; Gardner, September 1958). Piece derivation, solver and symmetry reduction are ours. No code copied.

## Ames room (2026-12-28)

- Wikipedia, Ames room: https://en.wikipedia.org/wiki/Ames_room (one-eyed peephole view looks rectangular; the real shape is an irregular hexahedron with one corner farther away; perspective makes the retinal image match a normal room; giant and dwarf effect; Gregory's uphill ball groove; patent filed 1940, granted 1944; forced perspective in films). No dimensions given; the collineation construction, room size and K are ours. No code copied.

## Hinged dissection (2026-12-28)

- Wikipedia, Haberdasher's problem: https://en.wikipedia.org/wiki/Haberdasher%27s_problem (Dudeney, 1907: equilateral triangle to square in four pieces; a December 2024 preprint by Demaine, Kamata and Uehara claims three or fewer polygonal pieces are impossible; Ostomachion, tangram and earlier dissections). The page gives no construction; the classic ruler-and-compass steps were written from memory of the published description and every result is measured in the example. No code copied.

## Pentomino tiling (2026-12-28)

- Wikipedia, Pentomino: https://en.wikipedia.org/wiki/Pentomino (12 free, 18 one-sided, 63 fixed pentominoes; letter names; rectangle tilings with all twelve, rotations and reflections of the whole rectangle not counted: 6 x 10 2,339, 5 x 12 1,010, 4 x 15 368, 3 x 20 2; 8 x 8 with a 2 x 2 central hole 65, Dana Scott 1958; Haselgroves 1960; Knuth). The polyomino growth, exact-cover solver and symmetry handling are ours. No code copied.

## Peyote stitch (2026-12-28)

- Wikipedia, Peyote stitch: https://en.wikipedia.org/wiki/Peyote_stitch (off-loom bead weaving, also gourd stitch; even or odd beads per row; flat strips, flat rounds and tubes; fast peyote even count only; Peyote With A Twist; Cellini spiral; Tutankhamun's broad collars; brick and square stitch as related techniques). The source gives no geometry; the half-bead offset grid, charting test and pass counting are ours. No code copied.

## Hexaflexagon (2026-12-28)

- Wikipedia, Flexagon: https://en.wikipedia.org/wiki/Flexagon (trihexaflexagon from nine equilateral triangles, or ten with two glued, folded every third triangle into a Mobius strip; hexahexaflexagon from nineteen triangles, faces 1 to 3 easier to reach than 4 to 6; Tuckerman traverse 1-3-6-1-3-2-4-3-2-1-5-2; Arthur Stone at Princeton, 1939; Martin Gardner, December 1956). The fold search and footprint test are ours; the traverse is drawn from the source, not simulated. No code copied.

## Magic lantern (2026-12-28)

- Wikipedia, Magic lantern: https://en.wikipedia.org/wiki/Magic_lantern (light source with a concave mirror behind it, slide inserted upside down because a single lens inverts the picture, objective focused on the screen; candle, oil, Argand lamp 1790s, limelight 1820s at about 6,000 to 8,000 lumens, arc lamp 1860s; 4 inch circular copper-plate sliders; slip, lever, pulley and rack slides; chromatrope of two counter-rotating painted discs, around 1844; dissolving views and biunial lanterns; phantasmagoria with lanterns on rails or wheels behind the screen). No focal lengths or distances given; the lens, distances and disc patterns in the example are ours. No code copied.

## Shadow play (2026-12-28)

- Wikipedia, Shadow play: https://en.wikipedia.org/wiki/Shadow_play (flat jointed cut-outs between a light and a translucent screen, translucent coloured hide thinned and oiled, oil lamps, candles and halogen lamps, wayang kulit, piyingxi, Karagoz with waxed-thread joints, a cotton screen about three feet by four and figures about 15 inches high, nang yai). The source gives no projection geometry; magnification, penumbra, perforation and lamp numbers are ours. No code copied.

## Pietra dura (2026-12-28)

- Wikipedia, Pietra dura: https://en.wikipedia.org/wiki/Pietra_dura (cut, fitted and polished coloured stones as stone marquetry, joints nearly invisible, grooved undersides interlocking and a frame holding them taut, no grout, glued to a marble base, Rome and Florence, the Galleria di Lavori of 1588 now the Opificio delle Pietre Dure, parchin kari at the Taj Mahal, 19,444 stones in one Agra piece). The source does not cover choosing where on a stone to cut; the slab textures, patch search, overlap rule and joint numbers are ours. No code copied.

## Needlepoint (2026-12-28)

- Wikipedia, Needlepoint: https://en.wikipedia.org/wiki/Needlepoint (canvas from 5 to 24 threads per inch, popular 10, 12, 14, 18, 24, silk gauze 32 to 48, Penelope 10/20, tent stitch as continental, half cross and basketweave with basketweave using most wool but not distorting the mesh, upright cross, Gobelin, Bargello and Florentine, charts with a symbol per intersection, Berlin wool work). Stitch paths, yarn and coverage numbers, the lattice skew model, Bargello generator and charting are ours. No code copied.

## Macrame (2026-12-28)

- Wikipedia, Macrame: https://en.wikipedia.org/wiki/Macram%C3%A9 (square or reef knot and half hitches as the main knots, double half hitch as the main knot of Cavandoli macrame, reverse half hitches for balance, granny knots in 1970s jewellery, dowels holding dozens of cords, materials, history from Arab weavers' miqrama to sailors' square knotting). Knot geometry, cord-use numbers, net connectivity and Cavandoli chart reading are ours. No code copied.

## Smocking (2026-12-28)

- Wikipedia, Smocking: https://en.wikipedia.org/wiki/Smocking (gathering fabric so it can stretch, used before elastic, supple cotton or silk, reduces fabric to about a third of its width, dot grids and iron-on transfer dots by 1880, gathering with running stitches, cable stitching to stabilise top and bottom, cable, stem and honeycomb stitches, pleating machines in 16, 24 and 32 rows, testing tension on a sampler). Cloth relaxation, stitch constraints and the stretch-limit path model are ours. No code copied.

## Intarsia knitting (2026-12-28)

- Wikipedia, Intarsia (knitting): https://en.wikipedia.org/wiki/Intarsia_(knitting) (one active colour per stitch, no yarn carried across the back, a bobbin per colour area, a blue circle on white as one blue and two white columns, new colour brought up under the old to prevent holes, usually worked flat, argyle with diagonals added by Swiss darning, charts read from the lower right, boundaries drifting a few stitches per row). Strand linking, carry, planner, gauge and yarn numbers are ours. No code copied.

## Terrazzo (2026-12-28)

- Wikipedia, Terrazzo: https://en.wikipedia.org/wiki/Terrazzo (marble, quartz, granite or glass chips in cementitious or epoxy binder, epoxy thin-set 1/4 to 3/8 inch, metal divider strips for expansion and shrinkage introduced 1924, grinding with a heavy terrazzo grinder, grout-filling pits, polishing and sealing, Venetian pavement and seminato, bracketing for repairs). Chip shapes and grades, stereology, packing, crack, grit and recovery models are ours. No code copied.

## Zentangle-style tiles (2026-12-28)

- Zentangle, Inc. blog, Back to basics, the eight steps of the Zentangle Method: https://zentangle.com/blogs/blog/back-to-basics-the-eight-steps-of-the-zentangle-method (gratitude, corner dots, border, string dividing the tile into sections, tangles in pen one stroke at a time, shading with pencil and tortillon, initial and sign, appreciate and turn the tile).
- TanglePatterns.com, What is a Zentangle: https://tanglepatterns.com/zentangles/what-is-a-zentangle (3.5 inch square tile in black ink with pencil shading, no mistakes, no up or down, tangles as non-objective patterns of simple strokes, grid and ribbon categories, founders Maria Thomas and Rick Roberts). Zentangle is a registered trademark of Zentangle, Inc. String, colouring, offset, packing, wobble and shading algorithms and the five pattern names are ours. No code copied.

## Repousse and chasing (2026-12-28)

- Wikipedia, Repousse and chasing: https://en.wikipedia.org/wiki/Repouss%C3%A9_and_chasing (repousse from the back raises, chasing from the front sinks, alternated with turning and re-seating; chaser's pitch grips yet gives, released by heat and cleaned with solvent; work hardening and repeated annealing; no metal removed; liner, planisher, doming, matting and hollow-faced punches; gold and silver for fine work, copper and bronze for large). Plate-on-foundation, hardening law, forming limit, thinning, planner and tool rules are our models and numbers. No code copied.

## Gold leaf (2026-12-28)

- Wikipedia, Gold leaf: https://en.wikipedia.org/wiki/Gold_leaf (leaf usually around 0.1 um, 25 um rolled bar, cutch of about 150 skins, quartered into a shoder of about 1,500 skins beaten to a 13 cm square, mould beaten to a roughly 15 cm circle, 8.6 cm squares in books of 25, 23 karat most common, 0.5 um leaf at Kinkaku-ji, water gilding, tezhip shell gold). The gold refractive index table, thin-film optics, laying jitter, highlight roughness and flake model are ours. No code copied.

## Cloisonne (2026-12-28)

- Wikipedia, Cloisonne: https://en.wikipedia.org/wiki/Cloisonn%C3%A9 (fine silver or gold wire about 0.25 x 1 mm on edge, glued with gum tragacanth and fused rather than soldered, enamel ground and packed wet, sinking each firing so fill and fire repeat to the wire top, concave, convex and flat finishes, lapping and polished wire, gold plating, plique-a-jour, champleve). Packing fraction, meniscus, diffusion, absorption and champleve wall width are our models and numbers. No code copied.

## Marquetry (2026-12-28)

- Wikipedia, Marquetry: https://en.wikipedia.org/wiki/Marquetry (two glued sheets cut together give partie and contre-partie, knife and fret or scroll saw cutting, laser offset setting the gap, sand shading for a few seconds, matched quarter-sawn veneers, balancing veneers, boxwood, ebony and dyed sycamore, Boulle work, history). Bevel geometry, heat and scorch, grain texture and lamination models are ours. No code copied.

## Seal carving (2026-12-28)

- Wikipedia, Seal (East Asia): https://en.wikipedia.org/wiki/Seal_(East_Asia) (zhuwen / shubun red characters and baiwen / hakubun white characters, mixed seals, mirror writing on the face, materials, silk- and plant-based seal paste, firm pressure over a soft surface, felt or paper under the sheet, jitsuin border that must surround the name, sizes and dates). Face warp, underlay allowances, paste film and glyphs are ours. No code copied.

## Ink wash brushwork (2026-12-27)

- Wikipedia, Ink wash painting: https://en.wikipedia.org/wiki/Ink_wash_painting (ink ground on an inkstone, tone from density and brush load, one stroke from deep black to silvery grey, absorbent unsized Xuan paper and washi, wet-on-wet washes, no corrections, wolf-hair and wool brushes, names and dates).
- Asian Art Museum education, Inking Techniques (PDF): https://education.asianart.org/wp-content/uploads/sites/6/2019/09/Inking-Techniques.pdf (dip the tip of a moist brush so ink lightens away from the tip, flying white from fast strokes with little moisture, side-ink loading on an oblique brush).
- Bristle, paper-fibre, skim and spreading models are ours. No code copied.

## Copperplate (2026-12-27)

- Maria Montes, Calligraphy Guidelines and Materials 2026 (PDF): https://irp.cdn-website.com/ddf1f51d/files/uploaded/Calligraphy-Guidelines-Materials-Maria-Montes-2026.pdf (Copperplate: slant 55 deg, ratio 2 : 1 : 2, x-height 6 to 8 mm, G nibs and Hunt 101).
- Lettering Daily, Copperplate calligraphy: https://www.lettering-daily.com/copperplate-calligraphy/ (inclination 52 to 60 deg, 1.5 : 1 : 1.5, upstrokes thin without pressing, downstrokes thick, oblique holder, nib at the same angle as the letter, seven basic strokes).
- Wikipedia, Copperplate script: https://en.wikipedia.org/wiki/Copperplate_script (flexible fine-point metal nibs, Bickham's The Universal Penman 1733 to 1741).
- Tine, pressure, ink-feed models and letter skeletons are ours. No code copied.

## Broad-nib calligraphy (2026-12-27)

- Maria Montes, Calligraphy Guidelines and Materials 2026 (PDF): https://irp.cdn-website.com/ddf1f51d/files/uploaded/Calligraphy-Guidelines-Materials-Maria-Montes-2026.pdf (Foundational hand 30 deg, upright, 2.5 : 4 : 2.5 nib widths; Italic 45 deg, 5 deg slant, 5 : 5 : 5; Textura 2 : 5 : 2; Neuland at 0 and 90 deg).
- Scribblers, What is broad edge nib calligraphy: https://scribblers.co.uk/blogs/news/what-is-broad-edge-nib-calligraphy (line variation from the nib's shape, not pressure; verticals thick, horizontals and diagonals thinner).
- Speedball, calligraphy nib leaflet (PDF): https://www.speedballart.com/wp-content/uploads/2024/01/SpeedballCalligraphyIllustration2024.pdf (C-series flat nibs at a consistent angle that depends on the alphabet; smaller number, wider nib).
- Letter skeletons, spacing and the sweep renderer are ours. No code copied.

## Sgraffito (2026-12-27)

- Wikipedia, Sgraffito: https://en.wikipedia.org/wiki/Sgraffito (coloured plaster coats on a moistened wall with the top scratched away, two contrasting slips on unfired pottery, painting variants, Italian facades of the 15th and 16th centuries mostly weathered away, Bavaria, Engadin, Transylvania, the 1890 to 1915 revival, xysta in Pyrgi). Coat thicknesses, tool geometry, weathering rate and the chipping percolation are ours. No code copied.

## Pyrography (2026-12-27)

- Wikipedia, Pyrography: https://en.wikipedia.org/wiki/Pyrography (solid-point burners at a fixed temperature, wire-nib burners with variable temperature, tone from tip, temperature and application, grain pushing the pen and slower burning along it, softwood burning faster and needing less heat, light fine-grained hardwoods such as basswood, avoiding over-charring, leather and gourds, safety). Heat, grain and char models are ours. No code copied. Fractal (high-voltage) burning is left out on purpose.

## Anthotype (2026-12-27)

- Wikipedia, Anthotype: https://en.wikipedia.org/wiki/Anthotype (emulsion from crushed petals or plants, colour depends on pH, contact printing under leaves or a positive in direct sun for days, shielded parts keep colour, cannot be fixed, Herschel's 1839 to 1842 work and his summary of which rays destroy which colours, Vogel's 1816 glass experiment, Somerville's 1845 letter). Dye spectra, kinetics, sensitivities and display light are ours. No code copied.
- Also opened Wikipedia, Suminagashi, and left it out: the repo's marbling example already has concentric drops.

## Moku hanga (2026-12-27)

- Wikipedia, Woodblock printing in Japan: https://en.wikipedia.org/wiki/Woodblock_printing_in_Japan (design pasted face down on cherry, one block per colour in nishiki-e, two kento carved in the blocks, water-based inks with transparency, baren, Harunobu, print sizes).
- MAU Art & Design Glossary, Kagi Kento and Hikitsuke Kento: https://art-design-glossary.musabi.ac.jp/kagi-kento-and-hikitsuke-kento/ (L mark at the bottom right corner, straight mark along the bottom edge about two thirds across and on the line of the L's bottom arm, how the sheet is held and lowered).
- Wikipedia, Bokashi (printing): https://en.wikipedia.org/wiki/Bokashi_(printing) (ichimonji with ink on one end of the brush on a block wetted with a cloth, gradation about as wide as the brush, o-bokashi with narrower brushes, futa-iro, itabokashi from abraded edges, Hokusai and Hiroshige).
- Edge roughness, carving error, thumb gaps, diffusion and ink strengths are ours. No code copied.

## Drypoint (2026-12-27)

- Wikipedia, Drypoint: https://en.wikipedia.org/wiki/Drypoint (needle on copper, burr left beside the line, soft dense line, burr size set mainly by needle angle not pressure, wear after as few as ten or twenty impressions with burr, steel-facing, lighter press pressure, tarlatan wiping, dampened paper, combination with etching by Rembrandt, Housebook Master, Durer, Cassatt). Groove, burr, wiping, paper and wear models are ours. No code copied.

## Monotype (2026-12-27)

- Wikipedia, Monotyping: https://en.wikipedia.org/wiki/Monotyping (painting on a smooth non-absorbent surface, one unique print as most ink leaves in the first pressing, weaker ghost prints, subtractive wiping with brushes or rags, Castiglione's black-field monotypes, trace monotypes, monotype vs monoprint, press, brayer, baren or spoon rubbing with selective pressure, Castiglione and Sallaert in the 1640s, Degas). Transfer share, ink law and stroke models are ours. No code copied.

## Gyotaku (2026-12-27)

- Wikipedia, Gyotaku: https://en.wikipedia.org/wiki/Gyotaku (Japanese fish printing from the mid-1800s, fishermen recording catches, sumi ink and washi, direct method by rubbing or pressing damp washi on the inked fish and its reversed image, indirect method with washi or silk pasted on the fish and ink applied with tampos, relief detail through the silk, eyes painted in afterwards). The fish height map, paper bending model and ink film are our own. No code copied.

## Lithography (2026-12-27)

- Wikipedia, Lithography: https://en.wikipedia.org/wiki/Lithography (immiscibility of oil and water, drawing in oil, fat or wax, wax crayon, weak acid and gum arabic, wet stone and oil-based ink, mirror image when printed directly, Alois Senefelder 1796, Engelmann's chromolithography with one stone per colour and alignment, offset through a rubber blanket, roughened modern plates). Grain model, ink absorbances and registration shifts are our own. No code copied.

## Tatting (2026-12-27)

- Wikipedia, Tatting: https://en.wikipedia.org/wiki/Tatting (lace of knots and loops, rings and chains, double stitches of cow-hitch or half-hitch knots, picots from gaps, shuttle and needle tatting, early 19th century origin, the pattern written as "R 5ds, 3 p sep by 5ds, 5ds, cl, turn, sp" and "R 5-5-5-5 cl rw sp"). Stitch width, picot length, chain bend, the '+' join notation and thread use are our own model. No code copied.

## Chainmail (2026-12-27)

- Wikipedia, Mail (armour): https://en.wikipedia.org/wiki/Mail_(armour) (European 4-in-1 dominant, Japanese so gusari square 4-in-1, hana gusari hexagonal 6-in-1 and nanban gusari, riveted vs butted rings, 1.0 to 1.6 mm wire, up to 4 kg worn by butchers, 'chainmail' as a colloquial name). The 4-in-1 geometry, aspect ratio and weight figures in the example are our own search and arithmetic. No code copied.

## Friendship bracelets (2026-12-27)

- Wikipedia, Friendship bracelet: https://en.wikipedia.org/wiki/Friendship_bracelet (embroidery floss, half-hitch knots, candy stripe, chevron and diamond families, normal diagonal vs alpha horizontal bracelets, 1212 pattern with only forward-backward and backward-forward knots for letters, history).
- BraceletBook, Bracelet knots: https://www.braceletbook.com/tutorials/8_bracelet-knots/ (what forward, backward, forward-backward and backward-forward knots do and which colour shows).
- BraceletBook, How to read normal patterns: https://www.braceletbook.com/tutorials/114_how-to-read-normal-patterns/ (two halves per knot, arrows and colours, where the working string starts and ends for each knot).
- The alternating pair grid is our reading of a normal pattern; the tutorial page did not state it. No code or patterns copied.

## Aquatint (2026-12-27)

- Wikipedia, Aquatint: https://en.wikipedia.org/wiki/Aquatint (tone rather than lines, powdered rosin in an aquatint box fixed by heating, first bite of 30 s to 1 min at about a 50% halftone, over thirty minutes very dark, progressive stop-out, stopping out whites before biting, up to 24 hours as dark as one hour but with raised ink, sugar lift with asphaltum, Le Prince, Sandby, Goya, shallow bites limit plate life). Grain shapes, bite and creep rates and the ink law are our own model. No code copied.

## Mezzotint (2026-12-27)

- Wikipedia, Mezzotint: https://en.wikipedia.org/wiki/Mezzotint (intaglio, half-tones without line or dot techniques, rocker about five inches wide with 45 to 120 teeth per inch, rocked and turned until it prints solid black, dark-to-light subtractive method with scraper and burnisher, pits hold ink and smoothed areas print white, one or two hundred good impressions and refreshing by rocking, Ludwig von Siegen and his additive method, la manière anglaise, combination with etching and engraving). The ink saturation law, the wear rate and the step-wedge calibration are our own model. No code copied.

## Faraday waves (2026-12-27)

- Wikipedia, Faraday wave: https://en.wikipedia.org/wiki/Faraday_wave (standing waves on a liquid in a vibrating container, Faraday 1831, half the driving frequency, parametric resonance, stripes, hexagons, squares and quasiperiodic patterns).
- Wikipedia, Mathieu function: https://en.wikipedia.org/wiki/Mathieu_function (Mathieu's equation with parameters a and q, Floquet theory, parametric resonance, period pi and 2 pi solutions).
- Wikipedia, Capillary wave: https://en.wikipedia.org/wiki/Capillary_wave (gravity-capillary waves; air-water minimum phase speed 0.23 m/s at 1.7 cm).
- The formulas did not come through in the copies we read; the dispersion law, the mode equation and the a, q mapping in the example are ours and are checked against the numbers the pages give. No code copied.

## Pythagoras tree (2026-12-27)

- Wikipedia, Pythagoras tree (fractal): https://en.wikipedia.org/wiki/Pythagoras_tree_(fractal) (Albert E. Bosman 1942, construction, 2^n squares of total area 1 per iteration, 6L x 4L box, area about 14.6133694787 between 5 and 18, overlap from the order 5 iteration, isosceles variants at half-angles 30 and 90 degrees, resemblance to the Levy C curve). The scale factor did not come through in the text we read; we derived it from the right-triangle construction. No code copied.

## Brian's Brain (2026-12-27)

- Wikipedia, Brian's Brain: https://en.wikipedia.org/wiki/Brian%27s_Brain (on/dying/off states, birth on exactly two on neighbours, Moore neighbourhood, Brian Silverman, close to Seeds, almost every pattern a spaceship, rakes, 2 x 2 block diamond at the speed of light, a period-3 oscillator of 4 on and 4 dying cells). The page gives no invention date, still-life data or soup densities; those numbers in the example are our own measurements. No code copied.

## Wireworld (2026-12-27)

- Wikipedia, Wireworld: https://en.wikipedia.org/wiki/Wireworld (states, transition rule, Moore neighbourhood, Brian Silverman 1987, Phantom Fish Tank, logic gates and the Wireworld computer mentioned). The page as read names no specific gate, so every device in the example is our own and checked by running it. No code copied.

## Ferrofluid spikes (2026-12-27)

- Wikipedia, Ferrofluid: https://en.wikipedia.org/wiki/Ferrofluid (normal-field instability: peaks and valleys above a critical field).
- Gollwitzer, Matthies, Richter, Rehberg, Tobiska, The Surface Topography of a Magnetic Fluid (arXiv nlin/0604009): https://ar5iv.labs.arxiv.org/html/nlin/0604009 (k_c = sqrt(rho g / sigma), 0.629 per mm and 9.98 mm for APG512a with its sigma, rho and susceptibility; M_c formula; B_c 17.22 mT; hysteretic transition to hexagons). Read the first 100000 characters only.
- The Swift-Hohenberg model and all code are our own; it is a pattern model, not the paper's ferrohydrodynamics.

## Tensegrity (2026-12-27)

- Wikipedia, Tensegrity: https://en.wikipedia.org/wiki/Tensegrity (compression members in a continuous tension net, struts not touching; Snelson 1948, Fuller; T3 prism with 3 rods and 6 tendons, triangles turned 5 pi/6, a self-equilibrium twisted pi/6; unique self-stress with opposite signs; linear maps of tensegrities are tensegrities). The article gives no formula for n-strut prisms; the 90 - 180/n fit is what our runs produced.

## Stencil bridges (2026-12-27)

- Wikipedia, Stencil: https://en.wikipedia.org/wiki/Stencil (reusable stencils must stay intact, so islands are tied by bridges of uncut material; multi-layer stencils use a grey per layer; screen-printing stencils sit on a mesh and need not be one piece). The article does not describe how to place bridges; the shortest-bridge procedure is our own.

## Analemma (2026-12-27)

- Wikipedia, Analemma: https://en.wikipedia.org/wiki/Analemma (figure-eight with unequal lobes; tilt gives the north-south spread and eccentricity the east-west spread; tilt alone equal lobes, eccentricity alone a straight line; perihelion about two weeks after the solstice; declination vs equation of time; tilt 23.439, about 47 by 7.7 degrees; Mars teardrop, Jupiter roughly an ellipse). The article gives no eccentricity or perihelion date; the orbital values in the example, and all values for Mars and Jupiter, are ours.

## Sundial (2026-12-27)

- Wikipedia, Sundial: https://en.wikipedia.org/wiki/Sundial (style angle equals latitude and parallel to Earth's axis; 3 pm lines at arctan(sin L) horizontal and arctan(cos L) vertical south; equatorial lines 15 degrees apart; polar dials; nodus paths are conics; equation of time up to about 16 min 33 s; 4 minutes per degree of longitude). Read the first 100000 characters only. The sun-vector model and the shadow casting are our own; the equation-of-time approximation in the example is a common one that we did not take from this page.

## Barrier-grid animation and parallax barrier (2026-12-27)

- Wikipedia, Barrier-grid animation and stereography: https://en.wikipedia.org/wiki/Barrier-grid_animation_and_stereography (strips interleaved and revealed by a moving barrier grid; Spiegel 1906, Ombro-Cinema 1921, Seder's Scanimation 2007, Sarcone's kinegrams; Ives' parallax stereogram). The article gives no width or spacing formulas; the bookkeeping, moire period and barrier geometry in our example are our own.

## Pop-up V-fold (2026-12-27)

- Xian-Ying Li, Tao Ju, Yan Gu, Shi-Min Hu, A Geometric Study of V-style Pop-ups: Theories and Algorithms: https://www.cs.wustl.edu/~taoju/research/vpopup_small.pdf (angle condition for v-style scaffolds, flattening as the fold angle goes to 0, earlier work on simple v-folds).
- Richard Hammack's review of Pop-Up Geometry (listed below) for the single cut and the two fold lines to one spine point.
- Read only; the vertex solve, the closed form and all code are our own.

## Pop-up card parallel folds (2026-12-27)

- Joseph O'Rourke, Pop-Up Geometry (Cambridge University Press), chapter 1 "Parallel folds" excerpt: https://assets.cambridge.org/97810090/98403/excerpt/9781009098403_excerpt.pdf (creases parallel to the centerline, rhombus and w x h parallelogram, card angle 0 to 180, mountain point on a circle x = w + w cos(theta), z = w sin(theta)). The excerpt does not give the answer to its exercise on protrusion; ours is derived from our model.
- Richard Hammack, review of Pop-Up Geometry in Math Horizons: https://richardhammack.github.io/reprints/Pop-UpGeometryHorizons.pdf (V-fold and box fold described qualitatively, valley-mountain-valley).
- Read only; the vector model, nesting and all code are our own. V-folds are not modelled.

## Ambigram (2026-12-27)

- Wikipedia, Ambigram: https://en.wikipedia.org/wiki/Ambigram (definition; rotational, mirror, figure-ground, chain, totem and perceptual-shift types; natural examples swims, sos, pod, suns, yeah, passed, dollop, bud, bid, mom; Hofstadter, Kim, Langdon; calculator spelling 07734; strobogrammatic 69, 96, 1001). Read the first 100000 characters only. The glyph scoring, OR design and segment model are our own.

## Bobbin lace (2026-12-27)

- Jo Edkins, half stitch: https://www.theedkins.co.uk/jo/lace/sthalf.htm (swap the middle two bobbins left over right, then both outer pairs right over left; half of a cloth stitch and twist; solid half stitch mixes pairs, torchon ground keeps them together).
- Jo Edkins, torchon ground: https://theedkins.co.uk/jo/lace/grtorchon.htm (half stitch, pin, half stitch; threads in straight diagonal lines; pairs stay grouped).
- Wikipedia, Bobbin lace: https://en.wikipedia.org/wiki/Bobbin_lace (bobbins used in pairs, pricking and pins).
- Wikipedia, Bobbin lace ground: https://en.wikipedia.org/wiki/Bobbin_lace_ground (45 degree grid, torchon and rose grounds).
- Read only; the slot model, cloth stitch as CTC and all code are our own.

## Kilim slit weave (2026-12-27)

- Wikipedia, Kilim: https://en.wikipedia.org/wiki/Kilim (weft-faced plain weave, the weft wound back at a colour boundary, vertical slits, sharp designs vs the more blurred image of interlocking, hook and elibelinde motifs). The article does not discuss slit length limits; the step and interlock rules in our example are our own model.

## Hyperbolic crochet (2026-12-26)

- Wikipedia, Daina Taimiņa: https://en.wikipedia.org/wiki/Daina_Taimi%C5%86a (1997 start after David Henderson's paper model, increasing at a fixed ratio such as one extra stitch per five, the 2009 book, the Crochet Coral Reef). Read only; the curvature model, the angle-deficit measurement and the relaxation are our own. The Wikipedia page "Hyperbolic crochet" did not exist when we tried it.

## Tablet weaving (2026-12-26)
- https://en.wikipedia.org/wiki/Tablet_weaving -- tablets with a hole near each corner, warp through the holes,
  turning the pack or single cards or forward then back, colour chosen by the hole brought to the top, S and Z
  threading, twist and curl from one-way turning, stripes, diamonds and checks, narrow bands. The quarter-turn
  model, slant drawing and the A A B B rule are our own.

## Thaumatrope (2026-12-26)
- https://en.wikipedia.org/wiki/Thaumatrope -- two-sided disc twirled on strings, bird and cage, impressions
  lingering about one-eighth of a second (disputed for motion), Paris 1827 and the 1825 set, axis-shifting and
  other variants. The projection model, back-face orientation rule and ripple results are our own.

## Letterpress printing (2026-12-26)
- https://en.wikipedia.org/wiki/Letterpress_printing -- relief printing, Gutenberg's movable type, locking up a
  forme in a chase with furniture and quoins, type-high 0.918 inch, leads and slugs below type-high, kiss versus
  deep impression and damage from too much impression, makeready, rollers filling fine white areas, platen and
  cylinder presses. Mirror-reversed sorts, the height model and the ink-squash model are our own.

## Screen printing (2026-12-26)
- https://en.wikipedia.org/wiki/Screen_printing -- ink pushed through open mesh with a blocking stencil, one
  colour per screen and registration, finer mesh for detail, wet deposit proportional to mesh or stencil
  thickness, photo-emulsion stencils exposed through film, CMYK halftones with translucent inks, plastisol and
  water-based inks. Trapping and the moire measure are our own modelling; the page does not cover them.

## Zoetrope (2026-12-26)
- https://en.wikipedia.org/wiki/Zoetrope -- slitted cylinder with a picture band inside, slits that scan the
  pictures so they do not blur, faster spin looks smoother, Reynaud's praxinoscope with mirrors (1877), strobe
  3D zoetropes, linear zoetropes. The ray model, the slit-width blur and the R/2 mirror result are our own.

## Calligram (2026-12-26)
- https://en.wikipedia.org/wiki/Calligram -- words arranged into a thematically related image, by typeface or
  handwriting along curved or non-parallel lines or in shaped paragraphs; Apollinaire's Calligrammes. Layout
  code and the sample text are our own.

## Quipu (2026-12-26)
- https://en.wikipedia.org/wiki/Quipu -- base-10 positional knot clusters, simple knots above the units, long
  knots with 2..9 turns and the figure-eight for 1 in the units, zero as no knot, unit knots marking where a
  number ends, cords holding the sum of the next n cords and sums of sums, Locke's reading. Encoder, reader,
  synthetic quipu and drawing are our own.

## Barker code (2026-12-26)
- https://en.wikipedia.org/wiki/Barker_code -- definition, the known codes of length 2, 3, 4, 5, 7, 11, 13 with
  representatives, the status of the conjecture (odd lengths settled, even lengths open), pulse compression
  with sidelobes about 1/N, and the 11-chip code in IEEE 802.11b. Search, radar and spreading demos and code
  are our own.

## Hadamard matrix (2026-12-26)
- https://en.wikipedia.org/wiki/Hadamard_matrix -- definition and the half-agreement property, order 1, 2 or a
  multiple of 4, Sylvester (Walsh) and Kronecker products, Paley I and II orders, maximal determinant, 92 as
  the smallest order beyond Sylvester and Paley, equivalence counts. Field tables, Jacobsthal matrices, searches
  and code are our own; Williamson's order 92 is not built here.

## Golomb ruler (2026-12-26)
- https://en.wikipedia.org/wiki/Golomb_ruler -- definition, order and length, no perfect ruler with five or more
  marks, table of optimal rulers (orders 1..14 used here), the Erdos-Turan construction named for odd primes,
  uses in frequency selection and synthesis arrays. The 2pk + (k^2 mod p) formula is the standard one and is not
  printed on that page. Search, beam patterns and code are our own.

## Costas array (2026-12-26)
- https://en.wikipedia.org/wiki/Costas_array -- definition (distinct displacement vectors, thumbtack ambiguity
  for sonar and radar), Welch construction with the 3 mod 5 example, Lempel-Golomb construction and its
  a + b = 1 variant, counts for orders 1..10. Constructions, counts and code are our own.

## Mutually orthogonal Latin squares (2026-12-26)
- https://en.wikipedia.org/wiki/Mutually_orthogonal_Latin_squares -- definition of Graeco-Latin squares,
  Euler's 36 officers and Tarry's order-6 result, pairs for every order except 2 and 6 (Bose, Shrikhande,
  Parker), n - 1 as the maximum with complete sets for prime powers, L_r(i, j) = i + r j mod p, known maxima
  for n = 2..9. Field tables, counts, transversal search and code are our own; the order-6 and order-10 cases
  are not re-checked.

## Knight's tour (2026-12-26)
- https://en.wikipedia.org/wiki/Knight%27s_tour -- open and closed (re-entrant) tours, Warnsdorff's rule and
  its tie-breaks, Schwenk's theorem for closed tours, tour counts (1728 directed on 5 x 5, none on 2 x 2 to
  4 x 4). Searches and code are our own; the 8 x 8 and 6 x 6 totals are not re-counted.

## Magic square (2026-12-26)
- https://en.wikipedia.org/wiki/Magic_square -- magic constants 15, 34, 65, 111, 175, 260 for n = 3..8, de la
  Loubere's method for odd orders, doubly even orders easy to generate, Conway's LUX and Strachey methods for
  singly even orders, one order-3 square up to symmetry (Lo Shu), 880 of order 4 (Frenicle). Constructions,
  magic lines and code are our own; the 880 count is not re-checked.

## Spirolateral (2026-12-26)
- https://en.wikipedia.org/wiki/Spirolateral -- Odds 1962/1973, n_theta with theta the internal angle, edge
  lengths 1..n repeating until closed, reversed turns by index, closure from p/q = 360 / (180 - theta) and
  (p - 2q)(n - 2k) / 2p reduced to a/b (b cycles, never if b = 1), 4_90 open and 2_90 closing in 2, regular
  polygons and stars as special cases. Our turtle and the turn rule are our own; the printed formula, as we
  read it, disagreed with the turtle in 96 of 330 tested cases.

## Linocut (2026-12-26)
- https://en.wikipedia.org/wiki/Linocut -- relief print in linoleum, raised uncut areas print so the design is
  carved mirror-reversed, brayer inking, hand or press printing, colour by separate blocks or the reduction
  method (one block cut away further for each colour, Picasso). The article gives no colour order; light to
  dark is our choice. The model and code are our own.

## Cyanotype (2026-12-26)
- https://en.wikipedia.org/wiki/Cyanotype -- ferric ammonium citrate and potassium ferricyanide, UV forming
  insoluble Prussian blue, exposures from seconds in strong sun to 10-20 minutes on a dull day, water rinse,
  tone reversal needing a negative, photograms (Anna Atkins), bleaching and tannin toning, Herschel 1842.
  The exposure curve, colours and code are our own.

## Penrose triangle (2026-12-26)
- https://en.wikipedia.org/wiki/Penrose_triangle -- three straight beams of square section meeting pairwise
  at right angles, impossible as a solid in ordinary space, partial views consistent but the whole impossible,
  Reutersvard 1934, the Penroses 1958, real solids that look the same from one angle (East Perth sculpture).
  The open-chain construction, ray caster and code are our own.

## Mirror anamorphosis (2026-12-26)
- https://en.wikipedia.org/wiki/Anamorphosis -- catoptric anamorphosis with a conical or cylindrical mirror
  placed on the distorted drawing, viewable from many angles unlike perspective anamorphosis (Holbein's skull),
  Ming China origins, a European manual about 1630. The ray tracer and code are our own.

## Pinscreen animation (2026-12-26)
- https://en.wikipedia.org/wiki/Pinscreen_animation -- white screen with thousands of pins lit from the side,
  darker the farther the pins are pushed out, white again when pushed in, single pins barely visible so tone
  comes from groups, frames made one at a time as small changes; over a million pins on the original screens,
  240,000 on the NFB one. The shadow model and code are our own.

## Light painting (2026-12-26)
- https://en.wikipedia.org/wiki/Light_painting -- slow shutter (usually at least a second), tripod, dark room
  or night, colour gels, light drawing vs kinetic light painting (camera drag), strobe during the exposure to
  freeze the subject, light sources, artists moving through the scene unseen. The exposure model and code are
  our own; the article gives no relation between speed and brightness, so ours is derived.

## Pepper's ghost (2026-12-26)
- https://en.wikipedia.org/wiki/Pepper%27s_ghost -- glass or film at 45 degrees reflecting a hidden lit area,
  fade in and out by its lighting, translucent figures seen among the actors, mirror-image hidden set, matte
  black hidden area, modern variants (metalised film, pyramids, concert 'holograms').
- https://en.wikipedia.org/wiki/Fresnel_equations -- about 4% at normal incidence, 8% for a pane, Brewster's
  angle about 56 degrees for glass, unpolarised reflectivity the average of s and p (the page text did not show
  the formulas; ours are the standard ones). The composite and code are our own.

## Pinhole camera (2026-12-25)
- https://en.wikipedia.org/wiki/Pinhole_camera -- inverted image, smaller hole sharper but dimmer until
  diffraction blurs, f-number = distance / diameter, depth of field basically infinite, natural focal length
  f = s^2 / lambda giving d = 2 sqrt(f lambda), Young's examples 0.185 mm at 25.4 mm and 0.259 mm at 50 mm,
  Rayleigh's optimum about 41% larger than Petzval's (the page text did not show their formulas). The Fresnel
  simulation and code are our own.

## Lenticular printing (2026-12-25)
- https://en.wikipedia.org/wiki/Lenticular_printing -- images sliced into strips and interlaced, lenses aligned
  with the interlaces; flip needs a large angle change, animation medium, 3D small; ghosting, double images,
  misregistration, phasing errors from cutting, banding from calibration. The paraxial lens model and code are
  our own; the article gives no LPI or dpi formula, so none is claimed.

## Phenakistiscope (2026-12-25)
- https://en.wikipedia.org/wiki/Phenakistoscope -- disc with a ring of pictures and evenly spaced slits, spun
  before a mirror; equal counts animate in place, unequal counts drift with or against the spin; thinner slits
  sharper but darker; figures look slimmer and curved. The disc model and code are our own.

## Shadow art (2026-12-25)
- https://graphics.stanford.edu/~niloy/research/shadowArt/shadowArt_sigA_09.html -- Mitra and Pauly, Shadow Art,
  SIGGRAPH Asia 2009: target shadows as binary images with projections, a 3D shadow volume whose shadows best
  approximate them, inputs warped towards consistency because shadows often contradict, hull editing that keeps
  the shadows, LEGO and 3D-printed builds. Our hull, shift search and carving are our own, much simpler.

## Boro (2026-12-25)
- https://en.wikipedia.org/wiki/Boro_(textile) -- Japanese mended and patched textiles, mostly indigo-dyed cotton,
  linen or hemp, salvaged cloth stitched or rewoven, many-layered patchwork over decades, lasting several
  generations, made by farming families, Edo period onwards. The wear model and code are our own.

## Ikat (2026-12-25)
- https://en.wikipedia.org/wiki/Ikat -- resist dyeing on the yarns before weaving, bundles bound and possibly
  rebound and redyed, warp, weft and double ikat, blur from the difficulty of lining up the dyed yarns, weft ikat
  drifting because the weft is one strand, double ikat as the hardest, patola. The model and code are our own.

## Kente (2026-12-25)
- https://en.wikipedia.org/wiki/Kente_cloth -- woven on a loom; an 18th-century account of bands three fingers wide
  where twelve long strips sewn together made a sash; ahwepan as warp stripes in plain weave on a single pair of
  heddles; adweneasa with weft patterns in every block, needing three heddles; Asante and Ewe (double-woven bands).
  Layout, colours and code are our own.

## Mola (2026-12-25)
- https://en.wikipedia.org/wiki/Mola_(art_form) -- Guna women's reverse appliqué: usually two to seven layers of
  coloured cotton, the largest pattern cut from the top layer and smaller ones below, edges turned under and sewn
  with matching thread, cutting several layers at once changes the colour order, lattice-work and even cutouts as
  marks of quality. The offset model and code are our own.

## Paper cutting (2026-12-25)
- https://en.wikipedia.org/wiki/Chinese_paper_cutting -- jianzhi; paper usually folded an even number of times,
  such as twice or four times, for symmetric designs; scissors (up to eight sheets) or a knife on a soft base;
  common motifs; UNESCO listing 2009. The fold map, layout rules and hole count are our own.

## Decorative mosaics (2026-12-25)
- https://isgwww.cs.uni-magdeburg.de/~stefans/npr/entry-Hausner-2001-SDM.html -- abstract of Hausner, Simulating
  Decorative Mosaics (SIGGRAPH 2001): square tiles packed along chosen edges, centroidal Voronoi diagrams with a
  distance whose main axis follows a direction field, computed with the z-buffer.
- https://cgl.uwaterloo.ca/jiexu/courses/cs798_project.html -- a student implementation: square pyramids per site
  aligned to the gradient of the edge distance, Lloyd's algorithm, tiles kept off edges, mean colour per tile.
  Our code is our own; we did not read the paper's PDF.

## Quilling (2026-12-25)
- https://en.wikipedia.org/wiki/Quilling -- narrow paper strips rolled, shaped and glued; widths 1/8 inch (3 mm),
  1/4 inch, 3/8 inch, 5 mm most used; slotted tool; history with quills and filigree.
- https://makezine.com/article/craft/quilling-101/ -- loose coil: roll, let relax, slide off, glue the end;
  teardrop: pinch sharply at one point; a heart from two teardrops. The coil model and code are our own.

## Kumiko (2026-12-24)
- https://en.wikipedia.org/wiki/Kumiko_(woodworking) -- wooden pieces joined without nails and held by pressure,
  mainly in shoji doors and screens, about 200 patterns, many from the Edo era.
- https://www.bigsandwoodworking.com/kuruma-kikko/ -- a triangular grid (jigumi) of about 4 mm strips cut at 60
  degrees with half laps, about 2.5 mm pattern pieces, jaguchi ends notched to 60 degrees on a jig with a 30
  degree edge. The asanoha layout and all code are our own.

## Tartan (2026-12-24)
- https://en.wikipedia.org/wiki/Tartan -- the sett is a square, 2/2 twill over two and under two shifting one
  thread per pass, solids where colours match and blends where they differ, two colours give three and six give
  twenty-one, threadcount notation "/K4 R24 K24 Y4/", half count "K/2 R24 K24 Y/2", old style, asymmetric
  "...K4 R24 K24 Y4...", the Scottish Register of Tartans. Parser and weave are our own; colours are our own picks.

## Kintsugi (2026-12-24)
- https://en.wikipedia.org/wiki/Kintsugi -- urushi lacquer with powdered gold, silver or platinum; crack (hibi),
  piece method (kake no kintsugi, missing area built up in gold) and joint call (yobitsugi, a similar non-matching
  fragment); wabi-sabi.
- https://en.wikipedia.org/wiki/Forensic_Glass_Analysis -- an impact gives radial and concentric fractures;
  "radial fractures end when they cross paths with another existing fracture line", which orders impacts.
  The crack tracer and the mend are our own.

## Batik (2026-12-24)
- https://en.wikipedia.org/wiki/Batik -- wax resist, several wax and dye cycles, canting (pen with a copper
  reservoir) for batik tulis, copper stamp for batik cap (faster, less detail), UNESCO listing 2 October 2009.
- https://www.dharmatrading.com/info/batik.html -- blends of paraffin and beeswax set the crackle ("the more
  Paraffin, the more the wax will crackle", beeswax alone does not), dye lightest to darkest, turquoise over
  yellow gives green, wax between baths, removing wax by boiling.
  The model and code are our own.

## Sudoku (2026-12-24)
- https://en.wikipedia.org/wiki/Mathematics_of_Sudoku -- 6,670,903,752,021,072,936,960 grids, 5,472,730,538
  essentially different, 17 clues proven least (McGuire, Tugemann and Civario), 40 the largest minimal puzzle
  found, rearrangement group of order 3,359,232 times 9! relabellings, definitions of proper and minimal puzzles,
  18 believed least with half-turn symmetry.
- https://oeis.org/A107739 -- complete n^2 x n^2 sudokus: 1, 1, 288, 6670903752021072936960.
  The solver, generator and grader are our own.

## Pointillism (2026-12-24)
- https://en.wikipedia.org/wiki/Pointillism -- Seurat and Signac (1886), small distinct dots blended by the viewer's
  eye, related to divisionism, compared with CMYK printing and RGB screens, colours that often seem brighter than
  mixed paint (unmixed pigments, white canvas between dots). The algorithm here is our own.

## Shibori (2026-12-24)
- https://en.wikipedia.org/wiki/Shibori -- resist dyeing by binding, stitching, folding, twisting or clamping;
  kanoko, miura, kumo, nui, arashi, itajime (folded cloth between boards or cut acrylic shapes with clamps),
  folding giving repeats; beni itajime folded 8 times. The diffusion model here is our own.

## Fair Isle knitting (2026-12-24)
- https://en.wikipedia.org/wiki/Fair_Isle_(technique) -- about five colours in all and only two per row, the unused
  yarn carried behind as a float, catch floats longer than about 3-5 stitches, traditionally no more than three
  stitches of one colour, peeries and OXO motifs, knitting in the round with steeks.
- https://en.wikipedia.org/wiki/Gauge_(knitting) -- gauge as stitches and rows per unit length from a swatch.
- https://knotions.com/learn-charts-and-proportions/ -- square charts don't match real stitches; a stockinette chart
  comes out about a fourth too tall (squash rows by about 25%). No code anywhere; the example is our own.

## Lichtenberg figures (2026-12-24)
- https://en.wikipedia.org/wiki/Dielectric_breakdown_model -- the DBM (Niemeyer, Pietronero, Wiesmann, PRL 52, 1033,
  1984) combines DLA with an electric field to explain Lichtenberg figures.
- https://arxiv.org/pdf/cond-mat/0103312 -- Hastings 2001: D = 2 (eta 0), about 1.7 (eta 1), 1.433 (2), 1.263 (3),
  1.128 (4), and one-dimensional clusters from eta_c = 4, by iterated conformal maps.
- https://en.wikipedia.org/wiki/Lichtenberg_figure -- Lichtenberg 1777, surface figures, electrical trees, lightning,
  electron-beam figures in acrylic. No code anywhere; the example is our own.

## Rain shadows (2026-12-24)
- https://en.wikipedia.org/wiki/Rain_shadow -- orographic lift, cooling to the dew point, windward rain, dry warm
  descent; South Island (6300-8900 mm west vs under 760 mm east), Olympic Mountains, Arakan Mountains figures.
- https://en.wikipedia.org/wiki/Foehn_wind -- latent heat released on the windward side makes the lee warmer at
  the same height; foehn can raise temperatures by up to about 14 C within hours.
- https://en.wikipedia.org/wiki/Lapse_rate -- dry rate about 9.8 K/km (g / c_p), saturated rate typically 3.6-9.2
  K/km (about 5), ICAO 6.5 K/km, and the constants g, L, R_d, R_v, eps, c_pd of the saturated-rate formula.
- https://en.wikipedia.org/wiki/Clausius%E2%80%93Clapeyron_relation -- about 7% more water-holding capacity per
  kelvin. The e0 = 6.11 hPa reference and the Espy 125 m-per-K rule are not from these pages.

## Noisy edges (2026-12-24)
- https://www.redblobgames.com/maps/noisy-edges/ -- Red Blob Games (2017): the quad formed by a border's two corners
  and the two cell centres, recursive midpoint displacement with the division point on the centre-to-centre line,
  amplitude (0.5 in the demo, 0.25 in mapgen), levels until segments are a few pixels, the 0-to-1 level oddity.
  The page shows no licence, so no code was read or copied; the example is our own.

## Tectonic plates (2026-12-24)
- https://en.wikipedia.org/wiki/Plate_tectonics -- boundary types and their landforms (ridges and rifts, trenches,
  island arcs, Andes-type and collision ranges, transform faults), plate speeds up to about 10 cm/yr (Nazca about
  16), seven or eight major plates, plate motion as rotations on a sphere (McKenzie and Parker 1967).
- https://en.wikipedia.org/wiki/Seafloor_depth_versus_age -- depth grows with sqrt(age) for young floor, ridge crest
  about 2500 m, flattening for old floor (Parsons and Sclater 1977 plate model).
- https://topex.ucsd.edu/geodynamics/parsons_sclater77.pdf -- Parsons and Sclater 1977: d = 2500 + 350 sqrt(t) m for
  0 < t < 70 Myr and d = 6400 - 3200 exp(-t / 62.8) m for t > 20 Myr.
- https://diglib.eg.org/items/d7b74043-dcb2-4b18-b128-5ec43b73548d/full -- Cortial, Peytavie, Galin, Guerin,
  "Procedural Tectonic Planets" (CGF 2019), abstract only: plate motion, subduction, collision, rifting, amplification.
  Our example is a static version; no code from anywhere.

## Nonograms (2026-12-24)
- https://liacs.leidenuniv.nl/home/kosters/nvti2012.pdf -- Batenburg and Kosters, "Nonograms": Settle by dynamic
  programming, FullSettle sweeps, simple puzzles, difficulty in sweeps at most mn + 1, 70.76% of all 6 x 6 images
  simple, and the Init / Adapt / Generate loop that adds black pixels to a picture until it is uniquely solvable.
- https://liacs.leidenuniv.nl/home/kosters/bnaic08JoostWalter.pdf -- Batenburg and Kosters, "Automatic Generation of
  Japanese Puzzles": generating puzzles from a grey image with a fast solver inside the search. No code read; the
  recursions and the cost used here are our own.

## Tangram (2026-12-24)
- Wikipedia, "Tangram", https://en.wikipedia.org/wiki/Tangram (summarising fetch): the seven pieces with their
  lengths and areas in sixteenths of the square, Wang and Hsiung's 1942 result that there are exactly thirteen
  convex tangrams, over 6500 problems from 19th-century texts, paradox figures (Dudeney's two monks, Loyd's cups and
  clipped square). The lattice, enumeration and exact-cover solver are our own; the count of 13 is reproduced by it.

## Room-graph dungeons (2026-12-24)
- A. Adonaac, "Procedural Dungeon Generation Algorithm" (Game Developer blog, 2015, after TinyKeepDev),
  https://gamedeveloper.com/programming/procedural-dungeon-generation-algorithm (summarising fetch): rooms in a
  circle with normal sizes snapped to a grid, separation (steering or physics bodies), main rooms above 1.25 x mean,
  Delaunay of their midpoints, a minimum spanning tree, 15% (TinyKeep) or 8-10% of edges added back, straight or L
  hallways 3 tiles wide, non-main rooms crossing hallways added. No code copied; our separation and brute-force
  Delaunay are our own.

## Stained glass (2026-12-24)
- D. Mould, "A Stained Glass Image Filter", Eurographics Symposium on Rendering 2003,
  https://gigl.scs.carleton.ca/papers/glass.pdf (summarising fetch): EDISON mean-shift segmentation, simultaneous
  morphological opening of all regions with a circular element (radii 4-12 tried), splitting narrow necks by
  erosion, removing lakes, tile sizes 500-10000 px, the seven heraldic tinctures with sable shown near white and a
  small random colour shift, lead rendered by displacement at boundaries, one close light. No code copied; our
  segmentation, chamfer distance and lightness weighting are our own substitutes.

## Cross-stitch charts (2026-12-24)
- D. Setiabudi, S. M. Isa, B. H. Iswanto, "Digital Color Classification for Colorful Cross Stitch Threads Using
  RGB+Euclidean Distance and LAB+CIE94" (ICTS 2016), https://core.ac.uk/download/227486345.pdf (summarising fetch):
  nearest-thread matching to 360 thread colours with RGB Euclidean or LAB CIE94 (textile kL = 2), a pre-quantised
  codebook, lone stray stitches left as future work. No code; we do not ship any thread table.
- "How to design cross stitch patterns", Cross Stitched blog,
  https://cross-stitched.com/blogs/what-is-cross-stitch/how-to-design-cross-stitch-patterns (summarising fetch):
  finished size = stitches / fabric count with the 100 x 150 example, removing confetti, backstitch for outlines,
  grid lines every 10 with bold centre lines, a floss key with stitch counts, dithering for gradients.

## Ant foraging (2026-12-24)
- A. Perna, B. Granovskiy, S. Garnier et al., "Individual rules for trail pattern formation in Argentine ants
  (Linepithema humile)", arXiv 1201.5827, https://ar5iv.arxiv.org/html/1201.5827 (summarising fetch): the
  Deneubourg choice function with exponent ~2 and a threshold, a detection threshold below which ants stop
  responding, left/right sector sensing, 30 min to 4 h pheromone persistence, trails more winding in simulation.
- M. Dorigo, G. Di Caro, L. M. Gambardella, "Ant Algorithms for Discrete Optimization", Artificial Life 5(2), 1999,
  https://faculty.washington.edu/paymana/swarm/dorigo99-al.pdf (summarising fetch): the double bridge with equal
  branches (k ~ 20, exponent ~ 2), the shorter branch reinforced first on the return trip, and the Ant System update
  tau <- (1 - rho) tau + sum 1/L_k. No code copied; the 2D two-field colony and its parameters are our own.

## Painterly rendering (2026-12-24)
- A. Hertzmann, "Painterly Rendering with Curved Brush Strokes of Multiple Sizes", SIGGRAPH 1998,
  https://www.cs.princeton.edu/courses/archive/fall00/cs597b/papers/hertzmann98.pdf (summarising fetch): layers from the
  largest radius, Gaussian reference of sigma f_sigma R, grid f_g R with area error against T and the stroke at the
  cell's worst point, random paint order, spline strokes normal to the Sobel gradient with the filter
  D' = f_c D + (1 - f_c) D'_prev, the three stop rules, and the style table (impressionist, expressionist, colorist
  wash, pointillist with T, R, f_c, f_sigma, alpha, f_g, lengths and jitter). No code copied.

## Density-wave galaxies (2026-12-24)
- Ingo Berg, "Rendering a Galaxy with the Density Wave Theory", https://beltoforion.de/en/spiral_galaxy_renderer
  (summarising fetch): stars on ellipses centred on the core, eccentricity rising then falling to circles at twice
  the disc radius, each ellipse turned a little more with radius, a pattern speed that keeps arms from winding, extra
  arms from an artificial counter-rotating perturbation, de Vaucouleurs bulge I_e exp(-7.669 ((R/R_e)^(1/4) - 1)),
  Freeman disc I_0 exp(-R/R_D), nebulae and H II regions. No numeric parameters given; ours are our own. No code read.
- M. Harsoula et al., "Precessing ellipses as the building blocks of spiral arms" (2021), https://arxiv.org/pdf/2109.01506
  (summarising fetch): families of near-elliptical stable periodic orbits whose orientation changes with radius
  form spiral density waves (Lindblad's dispersion orbits, Kalnajs 1973), m = 2 logarithmic spirals, the inner
  Lindblad resonance where the pattern speed equals Omega - kappa / 2.

## Tensor-field street networks (2026-12-23)
- G. Chen, G. Esch, P. Wonka, P. Mueller, E. Zhang, "Interactive Procedural Street Modeling", SIGGRAPH 2008,
  https://web.engr.oregonstate.edu/~zhange/images/street_sig08.pdf (summarising fetch): the traceless symmetric tensor
  R [[cos 2t, sin 2t], [sin 2t, -cos 2t]], grid and radial (centre) basis fields, boundary and height-field fields,
  blending with exp(-d abs(p - p_i)^2), degenerate points, interleaved major/minor hyperstreamline tracing with seeds
  every d_sep, stopping rules (boundary, degenerate point, loop, length, d_sep), adaptive Cash-Karp integration,
  seed priorities, a density map for d_sep, rotation and noise fields, minor roads. No code copied; we use fixed RK4.

## Polygonal island maps (2026-12-23)
- Amit Patel, "Polygon map generation" (mapgen2 draft, Red Blob Games),
  https://www.redblobgames.com/maps/polygon-map-generation/ (summarising fetch): evenly spread points (Poisson disc
  now, Lloyd before), Delaunay and centroid dual mesh, land/water from noise against distance to the edge, ocean as
  water connected to the border and lakes as the rest, corner elevation from BFS distance to the coast, drainage to
  the lowest neighbour (streams join, never fork, no cycles), river sources as a subset, moisture from distance to
  lakes and rivers. No licence shown beyond copyright; no code read or copied.
- Amit Patel, "Polygon map generation, part 2" (2010), https://simblob.blogspot.com/2010/09/polygon-map-generation-part-2.html
  (summarising fetch): water polygons not counted in the coast distance so lakes sit in valleys, redistribution toward
  more low land, rivers from random mountain corners, moisture redistributed evenly by rank, the Whittaker-style biome
  table (snow, tundra, bare, scorched; taiga, shrubland, temperate desert; temperate rain forest, deciduous forest,
  grassland; tropical rain forest, seasonal forest, subtropical desert). Thresholds and the 1 - (1 - y)^2 target are ours.

## Low-poly image triangulation (2026-12-23)
- M. Garland and P. Heckbert, "Fast Polygonal Approximation of Terrains and Height Fields" (CMU tech report 1995),
  https://www.mgarland.org/files/papers/scape.pdf (summarising fetch): start from the two corner triangles, insert the
  point with the largest vertical error, incremental Delaunay with edge flips, L2 / L-inf errors, one candidate per
  triangle kept in a heap, expected O((m + n) log m), the data-dependent swap variant, greedy beating uniform
  subsampling. We apply it to colour images (squared RGB error). No code copied.
- O. X. Laske and L. Ziegelmeier, "Image Triangulation Using the Sobel Operator for Vertex Selection" (2024),
  https://arxiv.org/html/2408.16112v1 (summarising fetch): greyscale, Laplacian sharpen, Sobel magnitude, threshold
  t = 50, uniform subsampling by d = 60, Delaunay, colour from the centroid pixel, qualitative comparison with random
  points. We use a percentile threshold and mean colours. No code copied.

## Origami flat folding (2026-12-23)
- T. Hull, "The Combinatorics of Flat Folds: a Survey" (Origami 3, 2002), https://arxiv.org/pdf/1307.1065
  (summarising fetch): Maekawa M - V = +-2 (credited to Justin, proof to Siwanowicz), Kawasaki's alternating sum
  alpha1 - alpha2 + ... - alpha2n = 0 (the 180-degree form only on a flat sheet), the bounds
  2^n <= C <= 2 C(2n, n-1) with C = 2 C(2n, n-1) for equal angles and C(90,90,90,90) = 8, the smallest-angle argument
  behind the lower bound. The survey leaves out tessellations; the Miura-ori assignment and its folded shape here come
  from our own checks. No code copied.

## Dungeon and cave generation (2026-12-23)
- RogueBasin, "Cellular Automata Method for Generating Random Cave-Like Levels",
  https://roguebasin.com/index.php/Cellular_Automata_Method_for_Generating_Random_Cave-Like_Levels
  (summarising fetch): 45% (later 40%) random walls, the 3x3 rule counting the cell itself with at least 5 walls,
  the variant R1 >= 5 or R2 <= 2 for 4 rounds then R1 >= 5 for 3, the stated problems (big open areas,
  disconnected caves) and fixes (discard, connect, fill all but the biggest, flood fill with a ~45% open threshold,
  a blank horizontal strip). No licence shown; no code copied.
- RogueBasin, "Basic BSP Dungeon generation" (mirror), https://chizaruu.github.io/roguebasin/basic_bsp_dungeon_generation
  (summarising fetch): random split direction and position, ranges 0.45-0.55 for even and 0.1-0.9 for mixed
  sub-dungeons, one room per leaf, siblings joined bottom-up with straight or Z corridors, no overlapping rooms.
  No licence shown; no code copied.

## Pigment colour mixing (2026-12-23)
- S. Sochorova and O. Jamriska, "Practical Pigment Mixing for Digital Painting", ACM TOG 2021,
  https://dcgi.fel.cvut.cz/wp-content/wpallimport-dist/publications/pdf/publications-2021-sochorova-tog-pigments-paper.pdf
  (summarising fetch): why RGB averaging greys out blue + yellow, Kubelka-Munk with concentration-weighted K and S and
  the opaque-layer reflectance, Saunderson correction, CIE/D65 integration over 380-750 nm, four primaries (phthalo
  blue, quinacridone magenta, hansa yellow, titanium white), the latent [c, residual] with exact RGB round trip,
  kmerp = decode(lerp(encode a, encode b)), surrogate pigments and 256^3 lookup tables. No Mixbox code was read or
  used. Our primaries are illustrative per-channel values, not measured data.
- "Hyperspectral Pigment Analysis of Cultural Heritage Artifacts Using the Opaque Form of Kubelka-Munk Theory",
  https://arxiv.org/pdf/2104.04884 (summarising fetch): R = 1 + K/S - sqrt((K/S)^2 + 2 K/S) and K/S = (1 - R)^2/(2R)
  for an opaque layer, single- vs two-constant mixing, the model's assumptions.

## Hexagonal grids (2026-12-23)
- A. Patel, Red Blob Games, "Hexagonal Grids", https://redblobgames.com/grids/hexagons (summarising fetch; several
  formula blocks did not come through): cube coordinates with q + r + s = 0, axial, offset and doubled systems,
  distance forms, rounding by resetting the component with the largest change, movement range bounds and BFS, rings
  of 6k and spirals of 1 + 3N(N+1), 60-degree rotation and reflections, pixel <-> hex via fractional cube + rounding,
  line drawing by interpolation and rounding, field of view by lines, wraparound with six mirror centres such as
  (2N+1, -N, -N-1). The page states no licence for its code, so none was taken; the pixel matrices and neighbour
  tables here were derived by us. The hex Truchet tile is our own addition.

## Generative watercolour (2026-12-23)
- T. Hobbs, "A Guide to Simulating Watercolor Paint with Generative Art",
  https://www.tylerxhobbs.com/words/a-guide-to-simulating-watercolor-paint-with-generative-art (summarising fetch):
  recursive midpoint deformation with Gaussian steps, a base polygon from about 7 rounds, 30-100 layers of 4-5 extra
  rounds at about 4% opacity, per-edge variance inherited and reduced for crisp vs soft edges, a texture mask of about
  1000 circles (diameter Gaussian around 0.03 W, spread 0.02 W) intersected with each layer, interleaving colours.
  The shrink factor 0.75-0.9 and all numbers in the checks are our own choices. No code copied.

## Straight skeleton roofs (2026-12-23)
- O. Aichholzer et al., "A novel type of skeleton for polygons", J. UCS 1995,
  https://www.sthu.org/misc/SKRW14/papers/Aichholzer_1995_ANovelTypeOfSkeletonsForPolygons.pdf (summarising fetch;
  minus signs garbled): shrinking with vertices on angle bisectors, edge and split events, a tree with n faces,
  n - 2 nodes and 2n - 3 arcs, the roof model with equal-slope facets, monotone faces, identical to the medial axis
  for convex polygons, naive O(n^3) and priority-queue algorithms. Weighted speeds, the convex lower-envelope check
  and the gable-as-fixed-edge trick are our own additions. Code is our own.

## Butterfly subdivision (2026-12-23)
- D. Zorin, P. Schroeder, W. Sweldens, "Interpolating Subdivision for Meshes with Arbitrary Topology", SIGGRAPH
  1996, https://mrl.cs.nyu.edu/~dzorin/papers/zorin1996ism.pdf (summarising fetch; minus signs and pi symbols were
  lost in the extracted text): the 10-point extension a = 1/2 - w, b = 1/8 + 2w, c, d = w with w = 0 used, the
  valence-K weights s_j for K >= 5 and the K = 3, 4 special cases, averaging when both ends are extraordinary, the
  four-point boundary rule, the regular scheme reproducing cubics, C1 only in the regular setting for the original
  Butterfly. Signs here are fixed by requiring every stencil to sum to 1. Code is our own.
- D. Zorin (ed.), SIGGRAPH 2000 course notes "Subdivision for Modeling and Animation",
  https://cs.nyu.edu/~dzorin/sig00course/coursenotes00.pdf (first 100k characters fetched): only a passing mention
  of the Butterfly scheme there; its Section 4.3 body was not in the part read.

## Shape grammars (2026-12-23)
- Mueller, Wonka, Haegler, Ulmer and Van Gool, "Procedural Modeling of Buildings", SIGGRAPH 2006,
  course copy https://course.ccs.neu.edu/cs5150f13/readings/muller_buildings.pdf (summarising fetch): shape =
  symbol + scope (P, X, Y, Z, S), rule format with condition and probability, Subdiv with absolute and relative (r)
  sizes, Repeat with the count rounded up, Comp component splits, scope commands and push/pop, priority-driven
  breadth-first derivation keeping inactive shapes, occlusion queries (noparent, labels), snap lines, roofs.
- "Instant Architecture" (TU Wien copy; SIGGRAPH 2003, authors not checked here),
  https://www.cg.tuwien.ac.at/research/vr/instantarchitecture/instant_architecture.pdf (summarising fetch): split
  and conversion rules, successors contained in the predecessor's volume, the control grammar spreading attribute
  choices so a floor's windows match, two-stage rule selection. Code is our own; no CityEngine/CGA code used.

## sqrt(3) subdivision (2026-12-23)
- L. Kobbelt, "sqrt(3)-Subdivision", SIGGRAPH 2000, copy at
  https://git.wmi.amu.edu.pl/fraktal/modelowanie_geometryczne_23_24/raw/commit/31e7c6e66c4c022441497c7742938f88ed63ec6c/pdf/Kobbelt.pdf
  (read through a summarising fetch; some equations came out garbled): centre point (a+b+c)/3, relaxation with
  alpha_n = (4 - 2 cos(2 pi/n))/9, flip of every old edge, two steps = tri-adic 1-to-9 split, x3 growth, new vertices
  valence 6, C2 in regular regions and C1 at extraordinary vertices, boundary edges not flipped and trisected every
  other step with a cubic spline mask, generation-indexed adaptive refinement. The eigenvalue formula was garbled and
  is not used. Code is our own.
- U. Labsik and G. Greiner, interpolatory sqrt(3) subdivision (Eurographics 2000), Berkeley CS284 copy at
  https://people.eecs.berkeley.edu/%7Esequin/CS284/PAPERS/root3subdiv.pdf (summarising fetch): the interpolating
  variant's 12-point face stencil (32/81, -1/81, -2/81) and boundary rules. Read for contrast only; not implemented.

## Chimera states (2026-12-23)
- D. Abrams and S. Strogatz, "Chimera states for coupled oscillators", PRL 93 (2004), read as
  https://ar5iv.labs.arxiv.org/html/nlin/0407045 through a summarising fetch: the ring model with phase lag alpha,
  G(x) = (1 + A cos x)/(2 pi), beta = pi/2 - alpha, Fig. 1 settings A 0.995, beta 0.18, N 256, RK4 dt 0.025, the
  order parameter R e^{i Theta}, the rotating-frame equation, locked where R >= Delta, R(x) = |c + a cos x|,
  Kuramoto-Battogtokh's exp(-kappa|x|) kernel. The fetched start was 6 r exp(-30 x^2); we use 0.76 in the exponent
  (see the gotcha). The drift-rate formula and all code are our own.

## Eden growth (2026-12-23)
- K. Takeuchi, "Statistics of circular interface fluctuations in an off-lattice Eden model" (2012),
  https://arxiv.org/pdf/1203.2483 (read through a summarising fetch): the off-lattice rule (random active particle,
  uniform random angle, accept if no overlap, time 1/N_a per attempt), lattice anisotropy of the original Eden
  model, KPZ exponents alpha 1/2, beta 1/3, z 3/2, h = v t + (Gamma t)^{1/3} chi with v = 0.5139(2) and
  Gamma = 1.01(2), ensemble (not spatial) width, GUE Tracy-Widom fluctuations, t^(-2/3) corrections, runs to
  t = 1999. Our inactivity test (48 trial angles), the strip version and all code are our own.

## Pulse-coupled oscillators (2026-12-23)
- R. Mirollo and S. Strogatz, "Synchronization of pulse-coupled biological oscillators", SIAM J. Appl. Math. 50
  (1990), copy at https://www.iasi.cnr.it/~vbonifaci/semcn/Mirollo1990.pdf (read through a summarising fetch):
  x = f(phi) with f(0) = 0, f(1) = 1, f' > 0, f'' < 0; fire at 1, reset, others x -> min(1, x + eps); absorption;
  firing map h(phi) = g(eps + f(1 - phi)) and return map R = h(h(phi)) with one repelling fixed point; the example
  f(phi) = ln(1 + (e^b - 1) phi)/b with affine maps and eigenvalue e^(b eps); almost all starts synchronise; a linear
  time course never does and concave up fails too; firefly motivation. The eps/(N-1) scaling, the event-driven
  simulation and all code are our own.

## Kuramoto synchronisation (2026-12-22)
- S. Strogatz, "From Kuramoto to Crawford: exploring the onset of synchronization in populations of coupled
  oscillators", Physica D 143 (2000), course copy at
  https://courses.physics.ucsd.edu/2019/Spring/physics235/Strogatz.%20From%20kuramoto%20to%20crawford%20-%20exploring%20the%20onset%20of%20synchronization%20in%20populations%20of%20coupled%20oscillators..pdf
  (read through a summarising fetch): the model, the order parameter r e^{i psi}, the mean-field form, K_c = 2/(pi
  g(0)), K_c = 2 gamma and r = sqrt(1 - K_c/K) for a Lorentzian, locked |omega| <= K r with sin theta = omega/(K r),
  drifting oscillators, O(N^-1/2) finite-N fluctuations, fireflies among the motivations. The drift-speed formula,
  quantile sampling, the lattice and all code are our own.

## Doo-Sabin subdivision (2026-12-22)
- https://people.eecs.berkeley.edu/~sequin/CS284/LECT09/L12.html -- C. Sequin, CS284 notes on Doo-Sabin: weights
  w_ij = (3 + 2 cos(2 pi (i - j)/n))/(4n) at extraordinary faces, quadratic B-spline surfaces, tangent-plane
  continuity, eigenvalues 1, 0.5 and 0.25 of the local map. The diagonal weight (n + 5)/(4n) is our own, chosen so
  each row sums to 1 (checked).
- https://www.cl.cam.ac.uk/teaching/0001/AGraphHCI/SMEG/node6.html -- N. Dodgson's Cambridge notes: Chaikin's 3/4,
  1/4 curve rules, Doo-Sabin's 9:3:3:1 blend on quads as their tensor product, four new vertices per quad, works
  with extraordinary vertices and non-quad faces. The F/E/V face construction and all code are our own.

## Loop subdivision (2026-12-22)
- https://uio.no/studier/emner/matnat/math/MAT-INF4160/h13/undervisningsmateriale/surf-sub.pdf -- M. Floater, "Surface
  subdivision" lecture notes (2011), section 5: Loop's 1-4 split based on C2 quartic box splines, edge point
  (3v + 3e_i + e_{i-1} + e_{i+1})/8, vertex point alpha_N v + (1 - alpha_N) mean of neighbours with
  alpha_N = (3/8 + cos(2pi/N)/4)^2 + 3/8, alpha_6 = 5/8 gives box-spline subdivision (C2), C1 at extraordinary points.
- https://www.cs.princeton.edu/courses/archive/fall06/cos526/lectures/subdivision.pdf -- T. Funkhouser, COS 526
  slides: Loop's beta = (1/n)(5/8 - (3/8 + cos(2pi/n)/4)^2) and Warren's 3/(8n) (3/16 at n = 3), eigenvalue
  conditions for smooth limits. Formulas partly garbled in the extracted text.
- https://rogrosso.github.io/lectures/gm/subdivision-surfaces/loop.html -- the same beta, but Warren's n = 3 value
  printed as 5/16; our eigenvalue check shows that value loses C1, so 3/16 is used.
- https://en.wikipedia.org/wiki/Loop_subdivision_surface and
  https://people.engr.tamu.edu/schaefer/research/tutorial.pdf -- C2 except C1 at extraordinary vertices, quartic box
  spline basis, Loop as linear subdivision plus averaging. The limit-point formula and the eigenvalue derivation in
  our code are our own. All code is our own.

## Falling sand (2026-12-22)
- https://pvigier.github.io/2020/12/12/procedural-death-animation-with-falling-sand-automata.html -- P. Vigier,
  "Procedural death animation with falling sand automata": a grain falls down into an empty cell, else down-left or
  down-right at random, else stays; 2D piles look too high and fall at one speed; random 1..n row skips for speed.
- https://80.lv/articles/noita-a-game-based-on-falling-sand-simulation/ -- 80 Level on Noita's tech (Petri Purho's
  GDC talk): liquids check down, then left and right; density comparison then swap; gas is inverted water; update
  "from the bottom up"; 64x64 chunks with dirty rects; four checkerboard rounds of chunks for threads; rigid bodies.
  The Margolus block rule, the scan-order measurements and all code are our own.

## Diamond-square and midpoint displacement (2026-12-22)
- https://ohiostate.pressbooks.pub/app/uploads/sites/45/2017/09/stochastic-fournier.pdf -- Fournier, Fussell and
  Carpenter, "Computer rendering of stochastic models", CACM 25 (1982): fBm with 0 < H < 1 (H = 0.5 Brownian), 1D
  recursive subdivision midpoint = mean of ends + Gaussian x std, std x 2^-H per level, no variance correction; the
  result is "neither stationary, isotropic, nor self-similar"; polygon subdivision shows derivative discontinuities.
  The sqrt(1 - 2^(2H-2)) first-offset factor in our code is our own derivation, not the paper's.
- https://metalbyexample.com/wp-content/uploads/miller-terrain.pdf -- G. Miller, "The definition and rendering of
  terrain maps", SIGGRAPH 1986: diamond-square (square makes a centre, the diamonds then make theirs) gives creases
  and "tell-tale" streaks from its two-tier scheme; square-square weighs points 9:3:3:1, converges to a biquadratic
  surface without creases but no longer passes through the control points. Both read through a summarising fetch;
  code is our own.

## Catmull-Clark subdivision (2026-12-22)
- https://cs.princeton.edu/courses/archive/fall01/cs426/assignments/assn3/papers/Catmull-Clark.pdf -- K. Joy,
  "On-Line Geometric Modeling Notes: Catmull-Clark surfaces" (UC Davis, 1997), citing Catmull and Clark, Computer-Aided
  Design 10 (1978): face, edge and vertex points from Q, R and S, connectivity (every new face a quad), locally
  bicubic uniform B-spline except at finitely many points. The vertex formula is garbled in the extracted text.
- https://en.wikipedia.org/wiki/Catmull-Clark_subdivision -- the vertex point as the barycentre of P, R and F with
  weights n - 3, 2 and 1, i.e. (F + 2R + (n - 3)P)/n; tangent-plane continuity at extraordinary vertices; their
  number stays constant after one step; Stam's exact evaluation (1998). CC BY-SA text, formulas only; code our own.

## Seashell pigment patterns (2026-12-22)
- https://www.bio.mpg.de/268545/pigmentation-patterns -- Max Planck page on Meinhardt's shell work: the shell as a
  space-time plot of its growing edge; lines along growth = stationary sites, across = synchronous oscillation
  (antagonist too slow, refractory phase, fast diffusion synchronises), oblique = travelling waves (small activator
  diffusion, nearly non-diffusing antagonist); crossing lines and branching need extra reactions (second antagonist,
  a hormone measuring wave number). No equations or parameters given.
- https://www-archiv.fdm.uni-hamburg.de/b-online/e28_1/pattern5.htm -- Meinhardt's essay on Botany online: the same
  three line directions and staggered dots from two inhibitors; points to the book's programs (not available here).
- https://www.maths.tcd.ie/EMIS/journals/HOA/DDNS/Volume1_1/76.pdf -- Plath, Plath, Schwietering, "Collision
  patterns on mollusc shells", Discrete Dynamics in Nature and Society 1 (1997): colliding chemical waves annihilate;
  their own cellular-automaton rules (not used here).
- The activator-substrate equations are Gierer and Meinhardt 1972 eq. 11 (listed below) with our own parameters.

## Gierer-Meinhardt activator-inhibitor (2026-12-22)
- https://jeti.uni-freiburg.de/studenten_seminar/term_paper_SS_22/gierer_meinhardt.pdf -- Gierer and Meinhardt, "A
  Theory of Biological Pattern Formation", Kybernetik 12 (1972), scanned (read through a summarising fetch; the OCR
  is rough): activator-inhibitor eq. 15 (a^2/h production, removal, diffusion, basal source), saturation a^2/(1 +
  kappa a^2) in eq. 16, depletion model eq. 11, inhibitor diffusing much faster, 1D runs on 40 cells, parameter tables.
- https://pmc.ncbi.nlm.nih.gov/articles/PMC3363033 -- Meinhardt, "Turing's theory of morphogenesis of 1952 and the
  subsequent discovery of the crucial role of local self-enhancement and long-range inhibition", Interface Focus 2012:
  local self-enhancement plus long-range inhibition is necessary and sufficient; source density usually equal to the
  removal rate so values sit near 1; saturation a^2/(1 + kappa a^2) turns activated regions into stripes.
- The Turing condition and fastest wavenumber are worked out here from the Jacobian; no code from either source.

## Multi-scale Turing patterns (2026-12-21)
- https://static1.bridgesmathart.org/2010/cdrom/proceedings/93/paper_93.pdf -- Jonathan McCabe, "Cyclic Symmetric
  Multi-Scale Turing Patterns" (Bridges 2010): one substance, activator = small-area average, inhibitor = larger-area
  average, step up or down by a small amount, renormalise to [-1, 1], periodic boundaries, random start; the scale
  with the least variation wins per pixel; cyclic symmetry by averaging with points at k/n turns. No radii or step
  sizes given.
- https://rreusser.github.io/notebooks/multiscale-turing-patterns -- Ricky Reusser's notebook: per-scale activator
  radius, inhibitor/activator ratio (example 2), amount 0.01-0.1, variation |activator - inhibitor|, FFT convolution,
  colour drifting toward the winning scale. Prose only read; no code copied.
