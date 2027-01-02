---
name: generative-algorithms
description: Algorithm toolbox for generative art in any medium (Python/numpy, p5.js, three.js, canvas, shaders, plotters). Use when asked to make generative or procedural visuals, "generative art", "creative coding", 제너러티브 아트, 알고리즘 아트, or when a request names noise, Perlin/simplex noise, fBm, domain warping, flow fields, particles, boids/flocking, Physarum slime-mould transport networks, L-systems, reaction diffusion (Gray-Scott), Gierer-Meinhardt activator-inhibitor patterns (Turing spots, saturation stripes, animal coat and seashell-style patterning), Catmull-Clark subdivision surfaces (smooth any polygon mesh, cube to blob, SubD modelling, bicubic B-spline limit), Loop subdivision of triangle meshes (smooth any triangulated mesh, quartic box spline, valence and beta, 루프 세분화), sqrt(3) subdivision (Kobbelt, x3 faces per step, edge flip, triadic 1-to-9, 루트3 세분화), Butterfly subdivision (interpolating, passes through the cage vertices, modified butterfly, 버터플라이 세분화), shape grammars and split grammars (CGA shape, procedural buildings and facades, Subdiv / Repeat / Comp, occlusion queries, snap lines, 형태 문법, 절차적 건물), straight skeleton roofs (hipped, gable, weighted pitches, wavefront edge events, 스트레이트 스켈레톤, 지붕 생성), generative watercolour (Tyler Hobbs style layered deformed polygons, glazes, bleeding edges, 수채화), pigment colour mixing (Kubelka-Munk, blue + yellow = green, Mixbox-style latent mixing, 물감 섞기), the cornoid x = a cos t (1 - 2 sin^2 t), y = a sin t (1 + 2 cos^2 t) (its sextic, Shikin's chord-and-tangent construction, the two self-crossings at (0, +-sqrt(2) a), loop, envelope and outside-the-loops areas tied to the shoelace by winding numbers, and the elliptic-integral length about 10.6017 a), the atriphtaloid x^4 (x^2 + y^2) = (a x^2 - b)^2 (its explicit branches, the circular points, the asymptote x = 0 and horizontal extent, ovals beside the branches when 4a^3 > 27b, the isolated point at 4a^3 = 27b, and a grid count of pieces), the seven Huzita-Hatori origami axioms as fold-line solvers (axioms 1-4 and 7 by construction, axiom 5 as a circle-line intersection with 0, 1 or 2 folds, axiom 6 as a root scan with up to 3 folds each tangent to two parabolas, the regular heptagon from one axiom-6 fold, and solution counts over random setups), Lill's method for real roots from a right-angled coefficient path (the miss at the terminus equals p(x), bounces at the Horner partial values, roots by scanning the launch angle with zero and negative coefficients, the Thales circle for quadratics, clockwise and backward readings -r and -1/r, and the solution path as the deflated polynomial), Beloch's fold for solving a real cubic with one origami fold and Beloch's curve traced by the folded point (the fold through (0, r) that puts A(-1, 0) on x = 1 and P(b, a + c) on y = a - c, doubling the cube and trisecting 60 degrees, the paper's cubic and parametrization, roots as crossings, the isolated, cusp or crossing singular point by the sign of 4p + q^2, and the loop's winding around A), the ophiuride x(x^2 + y^2) + (a x - b y) y = 0 (its polar form, the cissoid of Diocles at a = 0 with the circle construction, the pedal of the parabola (y + a)^2 = -4bx from a point on its vertex tangent, the asymptote x = b, the node with tangents y = 0 and y = (a/b)x, and MathWorld's curvature in the polar angle), the besace x = a cos t + b sin t, y = -sin t (a cos t + b sin t) (its quartic (x^2 + b y)^2 = a^2 (x^2 - y^2), Gerono's lemniscate at b = 0, the decomposition into a squashed Gerono plus a parabolic shear, the fixed 2:1 aspect of this 1:2 Lissajous form, the node, loop areas (2/3) a sqrt(a^2 + b^2), and the parabola limit), Talbot's curve, the negative pedal of an ellipse about its centre (the envelope of lines through each ellipse point perpendicular to its radius, cusps and nodes that appear together once e^2 > 1/2, area, the length 4bK(e) that only holds without cusps, curvature and tangential-angle conventions, and the half curve as the points equidistant from the centre and the ellipse), Cayley's sextic r = a cos^3(theta/3) (its Cartesian sextic, intercepts and node at (-a/8, 0), the pedal of a cardioid about its cusp, the sinusoidal-spiral chain n = 1/2 -> 1/3 -> 1/4 under pedals, and its length 3 pi a/2), the scarabaeus r = b cos(2 theta) - a cos(theta) (its sextic, the quadrifolium at a = 0, the signed area (pi/2)(a^2 + b^2) against a winding-number grid that shows the union of the loops is smaller where they overlap, the astroid-pedal construction built from actual astroid tangents, and its passes through the origin), the conchoid of Durer (the sliding-segment construction checked against MathWorld's quartic and parametrization, the asymptotes y = +-a/sqrt2, the two finite singular points with the second a crunode, cusp or acnode as a > b, a = b or a < b, the b = 0 and a = 0 degenerations, and the parabola the construction lines envelop), the trident of Newton xy = ax^3 + bx^2 + cx + d (four infinite legs with the y-axis as asymptote to two of them, one or three x-axis crossings, the asymptotic parabola it never equals, the ordinary double point at infinity, and the d = 0 split into a line and a parabola), the serpentine curve y = abx/(x^2 + a^2) (both parametrizations, the asymptote, extrema +-b/2 at x = +-a for every a, the three collinear inflections, both curvature formulas, and the flipped curve as a serpentine plus its mirror), the bicorn (cocked hat) y^2 (a^2 - x^2) = (x^2 + 2ay - a^2)^2 (its parametric form, the cusps at (+-a, 0), the area (16 sqrt3 - 27) pi a^2/3, the arc length 5.0565300a, MathWorld's curvature formula with its sign flipped on the upper arc, and a tangential-angle expression that is the true angle divided by 6t), the devil's curve y^2 (y^2 - a^2) = x^2 (x^2 - b^2) (MathWorld's polar and parametric forms, the crunode at the origin, the vertical or horizontal hourglass by the sign of |a| - |b|, the circle-plus-diagonals degenerate case, the closed-form area of the two bounded lobes, and the electric motor curve), the bifolium (x^2 + y^2)^2 = a x^2 y (its polar form r = a sin(theta) cos^2(theta), the triple point at the origin with a doubled tangent, area pi a^2/32, the circle-and-tangent construction with a = 4 times the circle's diameter, and its place as Kepler's folium with b = 0), the quadrifolium r = a cos(2 theta) (its sextic and its 45-degree-turned form, the fourfold point at the origin, area exactly half the circumcircle, perimeter 8aE(3/4) by the AGM, a rational parametrization showing genus zero, and the hypotrochoid that draws it), the bullet-nose curve a^2 y^2 - b^2 x^2 = x^2 y^2 (its parametric form x = a cos t, y = b cot t, the asymptotes x = +-a, the node and the two other projective double points, the branches as 2b times the central-binomial series z/sqrt(1 - 4z^2), its inflections, the hyperbola it is the reciprocal of, and the area ab under an unbounded branch), a zoo of named quartics (14 points fixing one quartic, the ampersand's three ordinary double points, the bean's and the bow's triple points, the bicuspid's two cusps, and the cruciform as the reciprocal of an ellipse with its three projective double points and the inverse Pythagorean theorem), the kappa curve x^2 (x^2 + y^2) = a^2 y^2 (its parametric and polar r = a tan(theta) forms, the asymptotes x = +-a, the tacnode at the origin, the page's slope formula, a curvature formula that only fits with theta replaced by 90 degrees - theta, a tangential angle that is really the radius-to-tangent angle, and the finite area pi a^2/4 under an unbounded branch), the piriform quartic a^4 y^2 = b^2 x^3 (2a - x) (its parametric form and cusp, area pi ab and centroid 5a/4 like an ellipse's area, the teardrop it maps to, the longest vertical chord at x = 3a/2, MathWorld's curvature formula and the two inflections at sin t = (1 - sqrt 3)/2, and Ferreol's circle construction), the regular trifolium r = a cos(3 theta) (its quartic (x^2 + y^2)^2 = a(x^3 - 3xy^2) with three-fold and mirror symmetry, the triple point with tangents at 30, 90 and 150 degrees, area pi a^2/4 and length 6aE(8/9), its place in Kepler's folium family beside the bifolium and simple folium, the hypotrochoid that draws it and the deltoid pedal), the Tschirnhausen cubic r = a sec^3(theta/3) (the parametric form with polynomial speed 3a(1 + t^2), the one node with 60 degrees inside the loop, no finite inflection and peak curvature at the vertex, equilateral tangent triangles on every line through the origin, the negative pedal of a parabola about its focus and back, and the double-speed pursuit curve), the quadratrix of Hippias from its two steady motions (endpoint 2a/pi where the lines coincide, angles divided into thirds and fifths by cutting the height, Dinostratus' squaring of the circle through the endpoint and Euclid's geometric mean, area (2 ln 2)/pi, and inversion into the cochleoid r = c sin phi / phi and back), the kampyle of Eudoxus x^4 = a^2 (x^2 + y^2) (Cartesian, polar r = a sec^2 theta and parametric forms agreeing, an isolated origin and no points for |x| < a, four inflections at (+-a sqrt6/2, +-a sqrt3/2), the page's Catalan-number series for the top half, and the parabola y = x^2/a - a/2 it approaches with a gap ~ a^3/(8 x^2)), the semicubical (Neile's) parabola y^2 = a^2 x^3 (one cubic with its only singular point at the cusp, similarity by scaling, the tangent meeting the lower branch again at -t/2, Neile's length 9.073 to (4, 8), the evolute of y = x^2 with its cusp at (0, 1/2), and Leibniz's isochrone where a sliding bead drops equal heights in equal times), the hippopede (x^2+y^2)^2 = c x^2 + d y^2 as the spiric section of a torus cut tangent to its inner equator, with c = 4ab and d = 4b(a - b) fitted, a bicircular symmetric quartic, Booth's ovals with an isolated origin and convex from d/c = 1/2, and Booth's lemniscates crossing along tan^2 = -c/d with Bernoulli at b = 2a), Fermat's spiral r = a sqrt(phi) and its inverse the lituus (two branches joined smoothly with no self-crossing, turn spacing times r -> pi a^2, inflection at the origin with curvature ~ r, equal stripes of 2 pi^2 a^2, the lituus r^2 phi = 1/a^2 with the x axis as asymptote, and Vogel's golden-angle sunflower with the most even spacing and Fibonacci neighbour steps), the hyperbolic spiral r = a/phi (asymptote y = a and the asymptotic pole, pitch angle rising with r, the circle inverse of an Archimedean spiral and the central projection of a helix, a Cotes orbit under an inverse-cube force staying on it, sector area (a/2)(r1 - r2), and Maxwell's rolling spiral whose pole draws a tractrix), Watt's curve in general (the rod-midpoint locus on two circles fitted as one sextic, existence and origin conditions, the a = c split into a circle and a Booth curve with the lemniscate at b = sqrt2 c, the page's shape classes by d^2 = a^2 + b^2 - c^2 with double points and acnodes at +-d, and the x^5 straight-line contact when a^2 = b^2 + c^2), Cartesian ovals d(P, S) + m d(Q, S) = a (all four sign equations on one quartic, ellipse and circle cases, two nested ovals, Chasles' third focus on the axis, the limacon as an oval with a focus at its pole, and Descartes' aplanatic refracting surface against a sphere's spherical aberration), the limacon of Pascal r = b + a cos theta from every construction on its page, each fitted (rolling equal circles with b = 2R and a = 2d, a circle rolling round one of half its radius with the roles swapped, inner loop, cusp, dimple and oval by b/a, the trisectrix as the rose r = cos(theta/3), area pi (b^2 + a^2/2), perimeter 4 (a + b) E(k), pedal and conchoid of a circle, inverse conics with b/a = 1/e, and the envelope of circles through a point), the kaleidocycle as a closed chain of perpendicular hinges (only the alternating twist-sign class closes open six-rings, the symmetric family cos p + cos q + cos p cos q = 1 + 2 cos(4 pi/N), a closure Jacobian of rank 5 so six tetrahedra keep one degree of freedom, the four sets of six faces, a full turn only for hinge length L <= 2a/sqrt3, and an eight-ring of regular tetrahedra with central gap a - L/2), strophoids from the page's rotating-line construction (the right strophoid's cubic, right angle at A and asymptote x = -a, loop area 2a^2 - pi a^2/2 and asymptote area 2a^2 + pi a^2/2, an oblique strophoid's perpendicular crunode, and the strophoid of a circle as two circles through O and A), the nephroid and the coffee-cup caustic (envelopes of traced reflected rays matching the rolled nephroid for parallel light and the rolled cardioid for a source on the rim, the brightest pixel at the cusp R/2, chords k -> 3k and the half-size evolute), the folium of Descartes and trisectrix of Maclaurin (loop and wings from the rational parametrisation, Fermat's implicit tangent, loop and wing areas 3a^2/2, the 45-degree rotation and fitted sqrt 3 stretch to the trisectrix, and its exact angle tripling), the witch of Agnesi (the page's construction, curvature 1/a at the vertex, inflections at +-2a/sqrt 3, area 4x the circle, solid 2x the torus, the 4a x a rectangle, the Cauchy density from random rays and Runge's phenomenon), the deltoid / Steiner's hypocycloid (rolled without slipping: three cusps, area 2 pi a^2, length 16a, the sliding tangent segment of length 4a, the Kakeya needle in half a disk, and the envelope of Simson lines around the nine-point centre), Reuleaux triangles and curves of constant width (caliper width over 3600 directions, 120-degree corners, Barbier's perimeter pi s for Reuleaux polygons and support-function bodies, Blaschke-Lebesgue minimal area against 200 random bodies, the square rotor sweeping 98.7%, level rollers and a bouncing axle), the lemniscate of Bernoulli (the Cassini oval through the centre with area a^2, the inverted equilateral hyperbola, the sinusoidal-spiral family, an antiparallelogram Watt linkage with cranks ground/sqrt 2 and the (2r, r) torus slice found by search, and the length 2 varpi a), the conchoid of Nicomedes and cissoid of Diocles (the cissoid three ways, as the parabola's pedal and rolling trace, doubling the cube to 12 digits, conchoid angle trisection on 33 angles, loop/cusp/no-loop shapes, cissoid area 3 pi a^2), involute spur gears (tooth outlines from the involute of the base circle, then a blind polygon mesh test: constant 18:30 ratio, contact points on a 20-degree line tangent to both base circles, the ratio kept when the centres move apart, a straight-flank rack meshing, and straight-flanked teeth failing), the brachistochrone and tautochrone (the cycloid beating the line, a parabola and Galileo's quarter circle, a blind polyline search settling onto it, equal descent time to the bottom from any height, Bernoulli's sin(theta)/v invariant), the catenary (a chain of rigid links converging to y = a cosh(x/a) at rate 1/N^2, tension w y, the inverted arch, the tractrix as its involute, the rolling parabola's focus, and a square wheel rolling level on inverted catenary bumps), the Euler spiral / clothoid / Cornu spiral (Fresnel integrals with curvature exactly 2s, winding into its limit point sqrt(pi/8), a straight-clothoid-arc road transition with no curvature jump, and Cornu's chart for knife-edge diffraction peaking at 1.37), spidrons (Erdely's hexagon star: each level a central hexagon turned 30 degrees and scaled 1/sqrt(3), six equilateral and six 30-30-120 triangles, six spiral arms of alternating triangles; semi-spidrons joined by a half turn or a mirror into spidrons and hornflakes), polyhexes (hexagon polyforms grown cell by cell in axial coordinates and reduced by the grid's 12 symmetries: fixed, one-sided and free counts to n = 8, the first holes at 6, symmetry classes checked by stabiliser size and orbit sums), the Ammann-Beenker tiling (cut and project from the 4D integer lattice through a regular octagon window: unit squares and 45-degree rhombi, exact 8-fold symmetry, rhombi per square tending to sqrt(2), six vertex stars), rep-tiles and the chair tiling (polyominoes that split into k^2 copies of themselves, counted by exact cover: the L-tromino splits into 4 in exactly one way, which drives the chair substitution; the L-tetromino has exactly 14 rep-9 splits), the Sierpinski arrowhead curve and the closed Sierpinski curve (L-systems with 60 and 45 degree turns: the arrowhead meets exactly 3^k of the 4^k level-k triangles, the closed curve encloses 5/12 of its square in the limit), the pinwheel tiling (Conway's split of a 1-2-sqrt(5) right triangle into five copies, found here by exact search; children turned by arctan(1/2), so tile directions multiply every generation), the Rauzy fractal (the tribonacci word 1->12, 2->13, 3->1 as a staircase projected onto the contracting plane: three pieces with areas in the ratio of the letter frequencies, tiling the plane periodically), Zeckendorf representation (every positive integer as a unique sum of non-consecutive Fibonacci numbers, drawn as stacked blocks, with Fibonacci coding, negafibonacci for all integers and Knuth's associative Fibonacci product), the Kolakoski sequence (1,2,2,1,1,2,... is its own run-length encoding; cube-free, closed under reversal, density of 1s near 1/2 as an open problem), the Calkin-Wilf tree (root 1/1, children a/(a+b) and (a+b)/b, every positive rational exactly once, breadth-first order = Stern's diatomic sequence fusc(n)/fusc(n+1), a bit-reversed Stern-Brocot tree), the Fibonacci word fractal (the word 0100101001... drawn with the odd-even turning rule: a self-avoiding lattice curve whose end-to-end length grows by 1+sqrt(2) every three orders, box-counting dimension near 3 ln(phi)/ln(1+sqrt(2))), Ford circles (a circle of radius 1/(2q^2) on every fraction p/q, tangent exactly to its Farey neighbours by exact rational arithmetic, Descartes' theorem with the mediant, and a total area of (pi/4) zeta(3)/zeta(4)), Bertrand's paradox (three ways to draw a random chord giving 1/3, 1/2 and 1/4, Jaynes's thrown straws landing on 1/2, and a translated-circle test that only the radial method passes), Buffon's needle (needles and noodles dropped on ruled floors to estimate pi: crossing probability 2l/(t pi), any curve averaging 2L/(pi t) crossings, how unlikely Lazzarini's 355/113 is, and why Laplace's grid is worth 2.22 parallel drops), spherical harmonics (real basis from the associated Legendre recurrence, checked as orthonormal, as eigenfunctions of the sphere's Laplacian, for their nodal circles and Unsold's sum, then used to compress a light probe and to sculpt a shape), polyiamonds (shapes of equilateral triangles grown on the triangular lattice and reduced by its 12 symmetries: 1, 1, 1, 3, 4, 12 free forms, the smallest asymmetric at 5 and 3-fold-without-mirror at 7, and every tiling of a 6 x 6 rhombus by the 12 hexiamonds), Soma cube (the seven non-box polycubes of size 3 and 4 derived from scratch, every 3 x 3 x 3 filling found by exact cover and reduced by the cube's 48 symmetries to Conway and Guy's 240, the T piece always on two corners), Ames room (a perspective collineation centred on the peephole turns a rectangular room into a lopsided one with flat walls and an identical peephole image; equal people in the two back corners differ in angular height by the depth ratio, and the floor really drops toward the far corner), hinged dissection (Dudeney's haberdasher's puzzle: the ruler-and-compass side EH, four pieces on three hinges, half turns at every hinge closing them into a square, and only one choice of turning directions that swings them without collision), pentomino tiling (pieces grown cell by cell, then Algorithm X exact cover with the X piece confined to a quarter of the board, counting every rectangle tiling: 3 x 20, 4 x 15, 5 x 12, 6 x 10 and Scott's 8 x 8 with a hole all match the published totals), peyote stitch (beads in columns with alternate columns shifted half a bead: chart by sampling at the shifted centres, even counts add equal passes while odd counts alternate, and a tube spirals only when its bead count is odd), hexaflexagon (an exhaustive search over flat folds of a straight triangle strip: the 10-triangle strip closes into a hexagon only by folding every third hinge, stacks 1 and 2 deep in alternate sectors and glues into a Mobius band; the 19-triangle strip can stack 3 deep everywhere), magic lantern (a painted slide inverted through one lens at magnification d_i / d_o, a lantern rolled back on rails growing and dimming as 1 / M^2, chromatrope discs whose counter-rotating spirals stream rings outward at K / Q per radian, and dissolving views that stay steady only when the irises trade light by area), shadow play (a perforated, jointed cut-out between a disc lamp and a screen: magnification L / (L - d), penumbra D d / (L - d), perforations lost once the penumbra outgrows them, and at a given magnification the blur is D (M - 1) however far the lamp), pietra dura (procedural agate, malachite and marble slabs; a masked template search over each slab and eight rotations for where to cut every piece so the stone's banding does the shading; pieces from one slab kept from overlapping; joint gap vs fitting tolerance), needlepoint (tent stitch as half cross, continental and basketweave paths front and back, yarn per stitch, back coverage, canvas skew from a spring lattice loaded by stitch tension, Bargello flame rows, charting a picture at different mesh counts, Penelope split for detail), macrame (alternating square-knot nets tie all cords into one piece, cord use per cord for cutting lengths, Cavandoli two-colour double half hitches from a chart with the holder turning at row ends), smocking (fabric gathered to a third on a dot grid, cable and honeycomb stitches as distance constraints, how far a panel stretches as the shortest edge-to-edge path through the fabric, position-based relaxation of the smocked panel), intarsia knitting (colour runs linked into strands, one bobbin per column, carries flat vs in the round, a planner that cuts in bobbins to cap carries, argyle diagonals darned on, stranded floats for comparison, yarn per bobbin), terrazzo (ellipsoid chips cast without overlap and cut by the grinding plane, Delesse and Rosiwal stereology, binder skin at the mould face, random sequential packing with two grades, divider strips against shrinkage cracks, grit sequence, recovering the grade mix from sections), Zentangle-style pattern tiles (corner dots and a hand-wobbled border, a string that splits the tile into sections, greedy graph colouring so neighbours get different patterns, echo lines as true offsets, Poisson-disk orbs, graphite shading along the string), repousse and chasing (a blow on pitch as a plate on a Winkler foundation by FFT, work hardening and annealing, thinning at constant volume, blow-density planning from back and front by projected gradient, liner step ripple, planishing), gold leaf and gilding (volume conservation through beating, thin-film colour of a gold layer by the characteristic matrix, overlap vs hand jitter, burnished vs matte highlight, shell-gold flake coverage), cloisonne enamel (wire cells checked sealed, fill-and-fire as a geometric series, concave meniscus as a cosh curve, overfill before lapping, wire as a no-flux wall, plique-a-jour by Beer-Lambert, champleve walls), marquetry (veneer pictures: grain per piece read back with a structure tensor, partie and contre-partie, kerf and bevel angle atan(k/t), laser offset, sand shading, bookmatching, balancing veneers by lamination), seal carving (zhuanke / tenkoku: mirrored face as a height field, zhuwen vs baiwen vs mixed, carve depth vs felt underlay, warped face on a hard table, paste depletion, closed jitsuin border), ink wash brushwork (shuimohua / sumukhwa: bristle brush with tip- or side-loaded ink, draining from black to grey, flying white from fast dry strokes over paper fibres, bleeding on unsized paper vs silk, wet-on-wet joins, pressure splay), copperplate (pointed flexible nib: tine spread from downward pressure, width h0 + s |cos(phi - axis)|, 55 deg slant and 2 : 1 : 2, oblique vs straight holder, swelling shades, railroading), broad-nib calligraphy (a flat nib at a fixed angle swept along letter skeletons: width w |sin(phi - alpha)|, stress of the o, x-height in nib widths, foundational 30 deg vs italic 45 deg, pen at 0 and 90 deg, twisting the nib), sgraffito (scratching through coloured coats: V-tool sections revealing coats by depth, outline bands t tan(theta), facade friezes, weathering of the top coat, edge chipping as percolation, slipware under glaze), pyrography (wood burning: anisotropic heat diffusion from a moving hot tip, Arrhenius charring, speed, temperature, pressure, grain bands, softwood vs hardwood), anthotype (sun-bleached plant-dye prints: spectral bleaching by absorbed light, Herschel's colour rules and Vogel's glass, positive from a positive, mixed emulsions, pH, unfixed fading), mokuhanga (Japanese multi-block woodblock: transparent water-based glazes, kagi and hikitsuke kento registration solved as sheet-edge contact, ichimonji, o-, futa-iro and ita bokashi), drypoint (needle scratch with a burr: grey-closing wiping and paper contact across the line, needle angle vs line weight, burr wear over impressions, steel-facing, mixed with etched lines), monotype (ink film on a smooth plate: one good print and ghosts, dark-field wiping, trace monotype, monoprint vs monotype), gyotaku (fish printing by paraboloid grey closing: direct mirrored vs indirect tampo prints, scales, fin rays, blank eye), lithography (crayon on grained stone, oil/water inking, mirror vs offset, chromolithograph registration), tatting lace (pattern notation parser, rings, chains and picot joins, medallion layout), chainmail weaves (3D ring link test, searched European 4-in-1, Japanese square 4-in-1 and hexagonal 6-in-1, tear robustness), friendship bracelets (four knots on a diagonal grid: candy stripe, chevron, diamonds, FB/BF lettering), aquatint (rosin ground, acid bite curve fitted at 45 s, staged stop-out, sugar lift), mezzotint (rocker ground to solid black, scraped dark-to-light with a step-wedge tone curve, plate wear), Faraday waves (Mathieu stability chart, half-frequency response, wavelength selection, stripe/square/hexagon/quasiperiodic patterns), Pythagoras tree (Bosman's squares-on-triangles fractal: 6 x 4 box, overlap onset, isosceles and asymmetric variants), Brian's Brain (three-state firing/refractory automaton: ship census, period-3 oscillator search, diamond waves), Wireworld (electron cellular automaton: clocks, fan-out, OR, searched diodes), ferrofluid spikes (Rosensweig instability as a Swift-Hohenberg pattern with a quadratic term: hexagonal spikes at the capillary wavelength, stripes without it, hysteresis), tensegrity prisms (dynamic relaxation with tension-only cables, twist, self-stress from the equilibrium matrix, linear maps), stencil bridges (find islands that would fall out, tie each to the sheet with the shortest straight bridge, nested islands, multi-layer stencils), analemma from Kepler's equation and the axial tilt (figure-eight, unequal lobes, tilt-only and eccentricity-only cases, other planets), sundial dial faces by shadow casting (horizontal, vertical, equatorial and polar dials, nodus date lines, equation of time), barrier-grid animation and parallax barriers (interleaved strips under a slit mask, offsets, wide slits, pitch-error moire, two-view barrier ray trace), pop-up card V-folds (rigid degree-4 vertex solved as a line meeting the unit sphere, Kawasaki check, flat at both ends, asymmetric fold collides), pop-up card parallel folds (box pop-ups as rigid parallelograms, flat when shut and open, protrusion rule, nested box, cut-and-crease sheet), ambigrams (half-turn and mirror letter pairs scored on real glyphs, OR-designed ambigrams, seven-segment calculator words and strobogrammatic numbers), bobbin lace as a braid (cross and twist moves, cloth stitch, half stitch, torchon ground), kilim slit weave (vertical colour boundaries become slits, stepped diagonals, interlocks), hyperbolic crochet (Taimiņa: increase at a fixed ratio each row, angle-deficit curvature, mass-spring ruffle), tablet (card) weaving (four-hole cards turned forward or back, threaded-in diagonals, forward-then-back chevrons, S and Z slant, twist, A A B B double-face lettering, stripes and checks, 카드 직조), thaumatrope (a spinning two-sided disc: which way up to draw the back for each string axis, foreshortened views low-passed with a 1/8 s lingering time, ripple against spin rate, the bird in the cage, 소마트로프), letterpress (a height map of mirror-reversed sorts at type-high with lower leads and furniture, justified lines, kiss and deep impression, a worn sort fixed by makeready, over-inked counters, 활판 인쇄), screen printing (k-means spot separation, photo stencils from film positives, misregistration gaps and trapping, mesh pitch against fine lines, CMYK halftones with translucent overprint and mesh moire, 실크스크린), zoetrope optics (a top-view ray model of what the eye sees through the slits of a spinning drum, slit width against blur and light, praxinoscope mirrors at half the radius, strobe and linear zoetropes, 조에트로프), calligrams (justified text filling a heart or circle band by band, font size by binary search, text along an Archimedean spiral, slanted rain lines, 캘리그램), quipu knot records (base-10 knot clusters with simple, long and figure-eight knots, reading several numbers off one cord, sum cords and a sum of sums, drawn cords, 키푸), Barker codes (sign sequences with off-peak autocorrelation at most 1: exhaustive search to length 24, radar pulse compression resolving two close targets, 11-chip spreading gain, 바커 코드), Hadamard matrices as pixel art (Sylvester and Walsh sequency order, Paley I and II from the quadratic character of GF(q) including GF(27), orders that cannot exist, the 4 x 4 determinant maximum, 아다마르 행렬), Golomb rulers (marks with every distance different: branch-and-bound for optimal rulers, perfect rulers, Erdos-Turan, distance arcs, antenna beams without grating lobes, 골롬 자), Costas arrays (dot patterns with all displacement vectors distinct: Welch from primitive roots, Lempel-Golomb from GF(q), brute-force counts for n <= 10, thumbtack overlap map, 코스타스 배열), Graeco-Latin squares as colour tilings (orthogonal Latin squares, complete sets from i + r j mod p and from GF(4), GF(8), GF(9), brute-force Latin square counts, transversals of cyclic squares, Euler's 36 officers, 그레코라틴 방진), knight's tours as line art (Warnsdorff's rule with a look-ahead tie-break, closed tours by pruned backtracking, Schwenk's theorem checked by search, 나이트 투어), magic squares of any order (de la Loubere for odd n, diagonal complement for n = 4k, Conway's LUX for n = 4k + 2, Lo Shu by brute force, associative squares, magic line pictures joining 1..n^2, 마방진), spirolaterals (Odds' turtle figures: edges 1, 2, ..., n repeated at a fixed angle, reversed turns, cycles to close from the turns, open drifting cases like 4_90, regular polygons and stars as n = 1, 스피로래터럴), reduction linocut (one relief block carved further before each colour, mirror-reversed carving, light-to-dark opaque inks, gouge ridges along outlines, brayer speckle, misregistration halos, 리노컷, 소거 판화), cyanotype sun prints (Prussian blue from UV on brushed sensitised paper: photograms of leaves and lace, prints through a digital negative, saturating exposure, washing, bleaching and tea toning, 시아노타입, 청사진), Penrose triangle / impossible tribar (three perpendicular beams that close only in an isometric view along (1, 1, 1), built as a real open chain like the East Perth sculpture, ray-cast boxes, 펜로즈 삼각형, 불가능한 도형), cylindrical mirror anamorphosis (catoptric anamorphosis: a warped drawing on the table that a mirror cylinder shows undistorted, ray traced with the law of reflection, 거울 아나모포시스), pinscreen animation (Alexeieff-Parker board of pins lit from the side: shadow length sets grey, pin heights inverted from a picture, groups of pins give tone, frame-by-frame changes, 핀스크린 애니메이션), light painting (long-exposure light drawing and camera drag: exposure P/v so slow strokes are bright, the moving painter stays unseen, a strobe freezes a pose, still lights dragged into identical trails, colour clipping to white, 라이트 페인팅, 장노출), Pepper's ghost (stage illusion with glass at 45 degrees reflecting a hidden lit room: Fresnel reflectance for s and p light, Brewster's angle, a two-surface pane, virtual image by mirroring, fade by lighting, mirror-image props, also 'hologram' concert stages, 페퍼스 고스트), pinhole camera / camera obscura optics (inverted image, Fresnel diffraction through a round hole, blur against hole size, sharpest pinhole near sqrt(f lambda), f-number and exposure, near-infinite depth of field, 핀홀 카메라, 카메라 옵스큐라), lenticular printing (pictures interlaced into strips under a cylindrical lens sheet so each angle shows one: flip, animation and stereo 3D, viewing zones, ghosting from the lens spot, phasing and banding from misregistration, 렌티큘러 인쇄), phenakistiscope animation discs (a ring of pictures and slits spun before a mirror: as many slits as pictures stands in place, more pictures drift with the spin, fewer against it, slit width trades brightness for blur, 페나키스티스코프), shadow art (one voxel sculpture whose three shadows are different letters or pictures: visual hull of extruded silhouettes, conflicting targets shifted towards consistency, carving that keeps every shadow pixel, after Mitra and Pauly 2009, 그림자 아트), boro (decades of wear and patching: stress map, holes covered by scrap patches with margins, running stitches, fading indigo, 보로), ikat (yarns resist-dyed in bundles before weaving: warp, weft and double ikat, blur from misaligned bundles and weft drift, 이카트), kente-style strip cloth (narrow plain-weave strips with warp stripes and weft blocks sewn edge to edge, shafts counted from the lift plan, 켄테), mola / reverse appliqué (stacked cloth cut layer by layer with nested outlines, turned hems, lattice and deep slits, 몰라), folded paper cutting / jianzhi (fold n times, cut the wedge, unfold to 2^(n-1) mirror lines, one-piece check, hole count from where cuts sit, 전지 / 젠즈), decorative tile mosaics after Hausner (tesserae in rows along feature edges: CVT with a square metric turned by the distance-field gradient, tiles kept off edges, grout, opus vermiculatum, 장식 모자이크), paper quilling (tight and loose coils from a fixed strip length, pinched teardrops and eyes, a heart, 페이퍼 퀼링), kumiko / Japanese wooden lattice (triangular jigumi grid, asanoha infill, cut list, light through the panel, 쿠미코), tartan / plaid from a threadcount (symmetric setts with pivots, half-count and asymmetric notation, 2/2 twill, solids and blends, n colours giving n(n+1)/2, 타탄 체크), kintsugi / golden repair of a broken plate (impact cracks radial and concentric that stop on older cracks, shards, gold seams, gold fill, patch of another glaze, 킨츠기), batik / wax-resist dyeing (wax layers, dye baths light to dark mixed subtractively, crackle veins from paraffin wax, stamped cap vs hand-drawn tulis, 바틱), sudoku generation (random full grids, proper and minimal puzzles, half-turn symmetric clue patterns, grading by naked and hidden singles, 스도쿠), divisionist pointillism (Seurat-style dots of a few pure colours mixed by the eye: Poisson-disc dots, error diffusion over the dots in linear light, 점묘법), itajime shibori / fold-and-clamp tie-dye (accordion folds, board resists, dye soaking by layer depth and creeping under the boards, unfolded into mirrored repeats, 시보리, 홀치기염색), Fair Isle / stranded colourwork knitting charts from a picture (two colours per row, floats of at most 3-5 stitches by run-limited dynamic programming or by catching, gauge-correct stitch shape, peerie and OXO bands, 페어아일 뜨개 도안), Lichtenberg figures with the dielectric breakdown model (discharge trees grown in a Laplace field, growth probability phi^eta, eta from compact Eden blob through DLA to straight lightning-like lines, 리히텐베르크 도형), rain shadows and foehn winds on a heightmap (air parcels lifted over terrain: dry and moist adiabatic cooling, Clausius-Clapeyron saturation, rain on the windward side, warm dry lee, 비그늘, 푄), noisy edges for polygon maps (wiggly borders and coastlines by recursive midpoint displacement inside each border's quad, never crossing, the same on both sides), tectonic-plate planets (plates on a sphere turning about Euler poles, divergent / convergent / transform boundaries, seafloor depth from age by Parsons and Sclater, mountains, trenches and island arcs, 판 구조론 행성 지형), nonograms / picross / griddlers (clues from a picture, a line solver that settles each row and column by dynamic programming, simple = solvable by line logic and so unique, a grey picture turned into a fair puzzle by adding a few dark pixels, 노노그램, 네모로직), tangram puzzles (seven pieces on a quarter-triangle lattice, exact-cover solver, all 13 convex tangrams found and the rest proved impossible, 칠교놀이), room-graph dungeons (TinyKeep method: scattered rooms pushed apart, Delaunay of main rooms, minimum spanning tree plus loop edges, L-shaped corridors collecting small rooms, 방 그래프 던전), stained glass from a picture (SLIC-style segmentation, morphological opening of all pieces at once, neck splitting, size limits, seven heraldic tinctures, lead cames and backlight, 스테인드글라스), cross-stitch charts from a picture (k-means palette in CIELAB, CIE94 textile matching, confetti cleanup, backstitch outlines, symbol chart and floss key, finished size by fabric count, 십자수 도안), ant colony foraging with pheromone trails (binary bridge choice rule, two pheromone fields, trails between a nest and food, Ant System evaporation and 1/length deposits, 개미 군집 페로몬 길), painterly stroke-based rendering (Hertzmann 1998 curved brush strokes of several sizes: impressionist, expressionist, colorist wash, pointillist styles, turn a photo into a painting, 붓질 회화 렌더링), spiral galaxies from tilted elliptical orbits (density-wave arms that never wind, Ingo Berg's galaxy renderer, Kalnajs precessing ellipses, de Vaucouleurs bulge, exponential disc, 나선은하), procedural street networks from tensor fields (Chen et al. 2008: grid and radial basis fields, hyperstreamlines, d_sep seeding, degenerate points, city road maps, 도로망 생성), polygonal island and fantasy maps (Voronoi / dual-mesh regions, ocean vs lakes, elevation from distance to the coast, drainage and rivers, moisture, Whittaker-style biomes, Red Blob mapgen2 style, 섬 지도 생성), low-poly image art (Delaunay triangulation of a photo, Bowyer-Watson, Garland-Heckbert greedy insertion, Sobel-edge vertices, flat or linear triangle colours, 로우 폴리), origami crease patterns (flat-foldable vertices, Kawasaki and Maekawa theorems, mountain/valley assignment, layer order, Miura-ori, fold maps, 종이접기, 미우라 접기), dungeon and cave generation (roguelike maps, BSP rooms and corridors, cellular-automaton caves with the 4-5 rule, flood-fill cleanup, 던전 생성, 동굴 생성), hexagonal grids (cube/axial coordinates, hex distance, rings, hex line drawing, 60-degree rotation, pixel to hex, offset rows, wraparound maps, hex Truchet, 육각 격자), Doo-Sabin subdivision of any polygon mesh (biquadratic B-spline, corner cutting, F/E/V faces), Kuramoto synchronisation (fireflies flashing in step, coupled oscillators, order parameter, phase-wave lattices, 동기화, 반딧불이), pulse-coupled oscillators (Mirollo-Strogatz fireflies, integrate-and-fire flashes, absorption), Eden growth (tumour, colony and lichen blobs, off-lattice discs, KPZ rough edges, 에덴 성장), chimera states (identical oscillators on a ring split into synced and disordered halves, Abrams-Strogatz, 키메라 상태), seashell pigment patterns as space-time plots (Meinhardt's mollusc shells: lines along, across and oblique to growth, pacemaker tents, wave collisions), McCabe multi-scale Turing patterns (several activator/inhibitor disc scales competing per pixel, cyclic n-fold symmetry), DLA, Voronoi/Delaunay, Lloyd relaxation, Poisson-disc sampling, circle packing, Truchet tiles, seamless SVG concrete-art pattern tiles (Konstrukt-style CLI), cellular automata (Game of Life, cyclic, elementary), hydraulic erosion of terrain heightmaps, falling sand / powder-game pixel physics (sand, water, oil, density swaps, Noita-style, 모래 시뮬레이션, Margolus block CA), fractal terrain by subdivision (diamond-square, midpoint displacement, Miller's square-square, Hurst exponent H, 지형 생성, 다이아몬드 스퀘어), particle life (Clusters, attraction matrix), Chladni figures (sand on vibrating plates, cymatics), Fourier epicycles (drawing any closed path with rotating circles, DFT of a drawing, Coding Train / 3Blue1Brown style), spirographs (hypotrochoids), Gielis superformula / supershapes (2D and 3D, superellipses, squircles), harmonographs (damped pendulum drawings, lateral and rotary, Lissajous figures), computational string art (thread portraits on a ring of pins, greedy chord selection), Islamic star patterns / girih-style geometric ornament (Hankin's polygons-in-contact method, contact angle, interlaced strapwork, parquet deformations), Abelian sandpiles (chip-firing, toppling, the fractal one-cell pile, sandpile group identity, avalanches / self-organised criticality), Penrose tilings / quasicrystals (P3 thick and thin rhombs from de Bruijn's pentagrid, cut and project, five-wave quasicrystal interference), dragon curves (Heighway dragon from paper folding, regular paperfolding sequence, twindragon, terdragon), space-filling curves (Hilbert, Moore, Peano, Z-order / Morton code, Gosper flowsnake, pixel orders for dithering and plotter infill), marching squares (contour lines / isolines of any 2D field, topographic maps, metaball outlines, saddle cases, edge interpolation), paper marbling (ink drops, tines and vortices as area-preserving maps), Maurer roses, rose curves (rhodonea, k = n/d) and times-table circles (cardioid as an envelope of chords), Langton's ant (highway, multi-colour Turk-Propp ants like LLRR, turmites / 2D Turing machines), mirror curves (one-line drawings around a grid of dots: Tamil sikku kolam / rangoli, Chokwe sona / lusona sand drawings, Celtic knot weaves, gcd rule, mirrors that join curves), hyperbolic tilings (Poincaré disc, {p,q}, Escher Circle Limit style), photomosaics (image mosaics from a tile pool, no-repeat optimal assignment), Lenia continuous cellular automata (smooth Life, gliders/solitons), differential growth, wave function collapse (WFC), space colonization trees, strange attractors (Clifford, De Jong), iterated function systems and the chaos game (Barnsley fern, Sierpinski triangle, restricted chaos games), fractal flames (Draves' algorithm: variations, colour index, log-density display, Electric Sheep / Apophysis / flam3 style), escape-time fractals (Mandelbrot set, Julia sets, Burning Ship, Newton basins, smooth colouring, distance estimation, histogram colouring), Markus-Lyapunov fractals (logistic map forced by a sequence of rates like AB or AABAB, coloured by the Lyapunov exponent), Buddhabrot and Nebulabrot (orbit-density pictures of escaping Mandelbrot orbits, false colour from three iteration limits), Apollonian gaskets (Descartes circle theorem, Soddy circles, integral circle packings, tangent circle fractals), guilloché (banknote and certificate security rosettes, watch-dial engine turning, rose engine, geometric lathe, straight-line engine, moiré), phyllotaxis (sunflower heads, golden angle, Vogel spiral, Fibonacci parastichies, pine cones and pineapples, Fibonacci sphere / Fibonacci lattice points), Wang tiles and autotiling (edge-matched tiles, non-repeating seamless textures, corner / marching-squares tilesets, the 47-tile blob tileset for game maps), op art and moiré (black-and-white optical illusions, bulging or compressed checkerboards, wavy line fields, moiré fringes from overlaid gratings or rings, moiré magnification and speed), random walks (Brownian motion, Lévy flights, accept-reject step sizes, loop-erased random walks, Wilson's algorithm for uniform spanning tree mazes), self-avoiding walks (lattice paths that never cross, SAW counts, growing walks that trap themselves, the pivot algorithm for long uniform SAWs, polymer-like lines, n^(3/4) growth), wallpaper groups (the 17 plane symmetry groups, p4m, p6m, orbifold notation, symmetric repeating patterns and fabric or tile designs), Henon attractor and Chirikov standard map (dissipative vs area-preserving maps, KAM curves, islands), the Ikeda map (optical ring cavity spiral attractor, period doubling, Lyapunov shrimp planes), the Halvorsen and Aizawa (Langford) flows (three-fold cyclic symmetry, a torus that turns chaotic), Roessler and Thomas chaotic flows (period-doubling sweep, cyclic symmetry, labyrinth chaos), Schottky groups and Indra's pearls (Moebius maps pairing circles, limit sets by depth-first search, Indra's necklace), the Droste effect (picture-in-picture, Escher Print Gallery spiral twist), integer sequences as pictures (Recaman arcs, Thue-Morse turtle / Koch curve, Collatz coral and stopping times), circle inversion (Steiner chains, Pappus chain, inverted pictures), Lorenz attractor (continuous chaotic flow, butterfly, Lorenz map, RK4 vs Euler), hitomezashi (Japanese sashiko stitch patterns from two bit sequences, loops with odd width and height, length 4 mod 8, two-colourable regions, patterns from the bits of a word), percolation (random clusters, site and bond percolation thresholds, spanning clusters, cluster labelling, critical fractal clusters), rosette groups and kaleidoscopes (mandala symmetry, cyclic C_n and dihedral D_n point groups, two-mirror kaleidoscope folding, three-mirror 60-60-60 / 90-45-45 / 90-60-30 triangle kaleidoscopes), weaving drafts (threading, tie-up, treadling and drawdown, plain weave, twills, satins, houndstooth, diamond and herringbone twills, colour-and-weave, fabric analysis of a drawdown back into a draft, loom shafts and treadles), frieze groups (the 7 border pattern symmetries, Conway's hop, step, sidle, jump names, footprint friezes, ribbons and borders), domain colouring (complex function plots, phase portraits, zeros and poles, Riemann sphere colouring), fractal dimension by box counting (Koch snowflake, Sierpinski triangle and carpet, Vicsek fractal, Menger sponge, Cantor set, Minkowski sausage, Pascal's triangle mod 2, measuring any drawing's dimension from a log-log fit), isometric graphics (true isometric projection, 2:1 dimetric pixel art, isometric tile maps and screen-to-tile picking, voxel scenes drawn back to front with the painter's algorithm), prime spirals (Ulam spiral, Sacks spiral, Klauber triangle, Euler's prime-generating polynomial x^2 - x + 41, prime-rich diagonals, number spirals), Lissajous knots (three cosines with pairwise coprime frequencies, billiard knots in a cube, knot diagrams and the Alexander polynomial from any 3D curve), torus knots and tubes (trefoil, (p, q) knots and links, crossing numbers, sweeping a tube along a curve with a rotation-minimising / parallel-transport frame, double reflection), evolutionary art (genetic algorithms, fitness, selection, crossover, mutation, Karl Sims evolved expression images, interactive evolution), Structure Synth / EisenScript 3D rule grammars, image quilting (texture synthesis from a sample, Efros-Freeman minimum error boundary cut, texture transfer onto a target image), cosine palettes, OKLab colour, or "make it look good" composition. Gives concise explanations, parameter presets, pitfalls, 261 runnable headless Python examples (numpy + Pillow -> PNG) and tested vanilla JavaScript versions of the core algorithms.
---

# Generative algorithms

## When to use
- The user wants generative/procedural imagery and you need *the algorithm*: what it is, which
  parameters matter, what goes wrong, and a working reference implementation.
- Pair with a medium skill when one exists (e.g. p5js for sketches, glsl-shaders for GPU versions,
  plotter-svg for pen-plotter output); this skill stays renderer-agnostic.

## Quick start
```bash
cd skills/generative-algorithms
python3 examples/flow_field.py --seed 7 --out /tmp/flow.png          # every example: --seed, --out, --size
python3 examples/reaction_diffusion.py --preset mitosis --out /tmp/rd.png
scripts/verify.sh /tmp/gallery                                         # renders all + blank check + JS tests
```
Requirements: python3, numpy, Pillow (no scipy). Node (optional) for `scripts/test_js_snippets.mjs`.

## Workflow
1. Pick the algorithm from the table below by the *look* wanted (lines, cells, branches, blobs, tiles).
2. Copy the matching example (Python) or snippet (`references/js-snippets.md`, for p5/three/canvas).
3. Change the 2-3 parameters listed; keep everything seeded (`np.random.default_rng(seed)`,
   `mulberry32(seed)`), animate from frame count, never wall-clock time.
4. Apply colour + composition rules (`references/color-and-composition.md`): curated palette,
   colour by region or by connected structure, margins, one focal area, scale variety.
5. Render several seeds, LOOK at the images, iterate. "Not blank" is not "good".

## Algorithm map
| Look / goal | Algorithm | Parameters that matter | Example |
|---|---|---|---|
| marble, smoke, terrain | Perlin/simplex + fBm + domain warp | frequency (1.5-3 periods), octaves 4-8, gain 0.5, warp 1-6 | `noise_domain_warp.py` |
| hair, wind, Fidenza-like lines | flow field + particle tracing | angle grid 0.5 % W, step 0.1-0.5 % W, separation, seeding | `flow_field.py` |
| coral, spots, mazes | Gray-Scott reaction-diffusion | f, k (presets), dA=1 dB=.5, steps 4k-10k | `reaction_diffusion.py` |
| plants, fractal curves | (stochastic) L-system + turtle | angle 20-28 deg, iterations 5-6, rule probabilities | `lsystem_plants.py` |
| frost, lightning, coral | DLA | walker count ~ radius, stickiness, spawn/kill radius | `dla.py` |
| lines that never cross themselves, polymer-like doodles, long non-overlapping paths | self-avoiding walk: pivot algorithm (rotate or reflect the tail about a random site, keep it if it still avoids itself); growing walk for a path that ends when trapped | 2n to 20n pivot attempts per sample; acceptance about 0.3 at 500 steps | `self_avoiding.py` |
| wandering paths, foraging trails, mazes | random walks: Gaussian steps (Brownian), Pareto step lengths (Levy flight), loop-erased walks; Wilson's algorithm (loop-erased walks into a growing tree) for a uniform maze | Levy alpha 1.2-1.8; Brownian sigma 1; draw the walk with colour by time | `random_walks.py` |
| evolve images or parameters (interactive evolution, Picbreeder-like breeding), genetic algorithms | GA: fitness-proportional parents, midpoint crossover, 1% mutation; Sims: random expression trees of X, Y, six mutation kinds, subtree crossover, keep 1-2 parents per round | population 20-40 for images, 150+ for strings; mutation rate ~ 2 / expression size | `evolution.py` |
| cells, mosaics, stippling | Voronoi + (weighted) Lloyd | site count, iterations 5-20, density map | `voronoi_lloyd.py` |
| even scatter, halftone | Poisson-disc (Bridson) | r, k=30 | `poisson_halftone.py` |
| sunflower head, even points in a disc or on a sphere, pine cone / pineapple scales | phyllotaxis: point n at angle n * 137.5078 deg, radius c sqrt(n); cylinder: angle n alpha, height h n; sphere: latitude asin(2i / P), longitude 2 pi i / phi | golden angle exactly pi (3 - sqrt 5); colour k mod a Fibonacci number to show the spiral arms | `phyllotaxis.py` |
| bubbles, dots | circle packing | rMin/rMax, gap, attempts | `circle_packing.py` |
| exact tangent-circle fractal (Apollonian gasket) | Descartes: start with 4 mutually tangent circles, then swap one circle of a quadruple: k' = 2(k1 + k2 + k3) - k, w' = 2(w1 + w2 + w3) - w with w = k z; recurse from the newest circle only | root (-1, 2, 2, 3) for integer curvatures, kmax 1000-5000; any three tangent circles work | `apollonian.py` |
| woven tubes, mazes | Truchet tiles | tile count, tile mix, colour per strand | `truchet.py` |
| wallpaper / concrete-art pattern SVGs | one motif tile wrapped into an SVG `<pattern>` | period, 3 colours, seed / --randomize, any width x height | `concrete_patterns.py` |
| constrained tilings, pipes, levels | wave function collapse | tile weights, sockets, border rules | `wfc.py` |
| non-repeating texture from a few tiles; game-map autotiles (coasts, caves) | Wang tiles: 2 tiles per (north, west) edge pair, fill in scanline order picking at random; texture: one diamond sample per edge colour; corner tiles: index = sum of 2^corner (16); blob: 8 neighbours, corner counts only if both its edges are set (47) | 8, 12 or 18 tiles; feather the diagonal seams | `wang_tiles.py` |
| symmetric repeat patterns (textiles, tiles), any of the 17 wallpaper groups | average a random lattice-periodic wave sum over the group operations u -> A u + t (fractional coordinates); colour the result | rotations only 2, 3, 4, 6-fold; hexagonal groups need the 60-degree lattice; contour bands make the symmetry readable | `wallpaper.py` |
| stitch patterns, sashiko / hitomezashi, ornaments from a word or a bit string | line x = i draws unit stitches where (j + e_i) is even, line y = j where (i + h_j) is even; colour cells by the parity of stitches crossed | bits from text (8 per byte) or random; all zeros gives unit squares, random bits give loops of all odd sizes | `hitomezashi.py` |
| random cluster maps, porous textures, a pattern that changes character at one setting (percolation) | switch cells on with probability p, label clusters (min-label propagation with pointer jumping), colour by cluster | square site p_c = 0.5927, triangular 1/2, honeycomb 0.697; one random field per image and vary p to animate the transition | `percolation.py` |
| mandalas, kaleidoscopes, radial ornaments (rosette symmetry) | average any polar field over C_n (rotations) or D_n (plus mirrors at k pi/n); kaleidoscope = fold the angle into the wedge [0, pi/n]; three mirrors = fold into a triangle | n mirrors need a 180/n degree wedge; a triangle needs every angle 180/k (60-60-60, 90-45-45, 90-60-30) | `rosettes.py` |
| woven cloth, textile patterns, houndstooth, loom-ready drafts | drawdown[pick, end] = the end's shaft is tied to a treadle used on that pick (rising shed, warp on top); colour each cell by the thread on top | twill a/b needs a + b shafts; satin move coprime to n and not +-1; colour order 4 dark 4 light on a 2/2 twill = houndstooth | `weaving.py` |
| borders, ribbons, friezes along a strip (any of the 7 frieze groups) | same recipe as wallpaper groups with translation along x only: operations (x, y) -> A (x, y) + t, A from {I, flip y, flip x, half-turn}; place a footprint at each image or average a strip-periodic function | a glide needs t = half a period; spinning sidle (p2mg) has half-turns a quarter period from its mirrors | `frieze.py` |
| op art (bulging grids, wavy line fields), moiré fringes | warp a stripe or checker pattern (compressed columns, radial lens, drifting sine lines); moiré = product of two fine gratings, then blur | moiré period p1 p2 / abs(p1 - p2), or p / (2 sin(a/2)) for a rotation; keep black and white at 50% | `op_art.py` |
| watercolour washes, soft paint blobs, glazed colour fields | recursive midpoint deformation (each edge's midpoint moved by a Gaussian step, per-edge spread inherited and shrunk); base = 7 rounds, each of 30-100 layers = 4-5 more rounds drawn at ~4% opacity, intersected with a mask of ~1000 small circles; interleave colours in small batches (Hobbs) | `examples/watercolor.py` |
| paint-like colour mixing for brushes and gradients (blue + yellow = green, tints that go a long way) | Kubelka-Munk: K/S = (1 - R)^2 / (2R), mix K/S linearly by concentration, R = 1 + K/S - sqrt((K/S)^2 + 2 K/S); Mixbox-style: encode RGB as primary concentrations + residual, mix the latents, decode mix(c) + r (exact round trip) | `examples/pigment_mixing.py` |
| cornoid, chord tangent construction, winding number areas, elliptic length | `examples/cornoid.py` |
| atriphtaloid, frictionless sea curve, sextic, circular curve, ovals | `examples/atriphtaloid.py` |
| Huzita-Hatori axioms, origami fold solver, Beloch fold, parabola tangent, heptagon | `examples/origami_axioms.py` |
| Lill's method, graphical root finding, Horner, Thales circle, deflation | `examples/lill_method.py` |
| Beloch fold, origami cubic, Huzita axiom 6, doubling the cube, angle trisection, Beloch's curve | `examples/beloch_fold.py` |
| ophiuride, brittle star curve, cissoid, parabola pedal, cubic | `examples/ophiuride.py` |
| besace, Gerono lemniscate, Lissajous 1:2, parabolic shear, logo curve | `examples/besace.py` |
| Talbot's curve, negative pedal, ellipse, equidistance curve, cusps | `examples/talbot_curve.py` |
| Cayley's sextic, cardioid pedal, sinusoidal spiral, node | `examples/cayley_sextic.py` |
| scarabaeus, beetle curve, sextic, astroid pedal, winding number area | `examples/scarabaeus.py` |
| conchoid of Durer, muschellini, shell curve, glissette, sliding segment | `examples/durer_conchoid.py` |
| trident of Newton, parabola of Descartes, Newton's cubics, asymptotic parabola | `examples/trident.py` |
| serpentine curve, anguinea, cubic with collinear inflections, derivative formula check | `examples/serpentine.py` |
| bicorn, cocked hat curve, cusps, curvature and tangential-angle formula checks | `examples/bicorn.py` |
| devil's curve, electric motor curve, crunode, lobe area, Cramer 1750 | `examples/devils_curve.py` |
| bifolium, double folium, circle-and-tangent construction, Kepler's folium b = 0 | `examples/bifolium.py` |
| quadrifolium, four-leaved clover, rose k = 2, sextic, rational parametrization | `examples/quadrifolium.py` |
| bullet-nose curve, central binomial series, reciprocal of a hyperbola, node | `examples/bullet_nose.py` |
| quartic plane curves, ampersand, bean, bicuspid, bow, cruciform, inverse Pythagorean theorem, 14-point quartic, singular points | `examples/quartic_zoo.py` |
| kappa curve, r = a tan(theta), tacnode, asymptotes, curvature formula check | `examples/kappa_curve.py` |
| piriform quartic, peg-top curve, pear curve, teardrop curve, Ferreol construction | `examples/piriform.py` |
| trifolium, three-leaved rose, torpille, Kepler's folium, bifolium, simple folium, deltoid pedal | `examples/trifolium.py` |
| Tschirnhausen cubic, L'Hopital's cubic, trisectrix of Catalan, negative pedal, radiodrome, pursuit curve, PH curve | `examples/tschirnhausen_cubic.py` |
| quadratrix of Hippias, Dinostratus, angle trisection, squaring the circle, cochleoid | `examples/quadratrix.py` |
| kampyle of Eudoxus, kampyle, Catalan series, quartic with isolated point | `examples/kampyle.py` |
| semicubical parabola, Neile's parabola, cuspidal cubic, isochrone, evolute of a parabola | `examples/semicubical_parabola.py` |
| hippopede, horse fetter, Booth oval, Booth lemniscate, spiric section, toric section | `examples/hippopede.py` |
| Fermat's spiral, parabolic spiral, lituus, Vogel model, golden angle sunflower | `examples/fermat_spiral.py` |
| hyperbolic spiral, reciprocal spiral, Cotes spiral, inverse-cube orbit, rolling curve, tractrix | `examples/hyperbolic_spiral.py` |
| Watt's curve, Watt's linkage curve, Booth lemniscate, sextic, straight-line linkage | `examples/watt_curve.py` |
| Cartesian oval, Descartes oval, aplanatic lens, third focus, Chasles | `examples/cartesian_oval.py` |
| limacon, limacon of Pascal, cardioid, limacon trisectrix, epitrochoid, pedal of a circle | `examples/limacon.py` |
| kaleidocycle, flextangle, ring of tetrahedra, rotating ring, flexahedron | `examples/kaleidocycle.py` |
| strophoid, right strophoid, oblique strophoid, logocyclic curve, foliate | `examples/strophoid.py` |
| nephroid, cardioid caustic, coffee-cup caustic, catacaustic, reflection caustic, chord envelope, evolute | `examples/nephroid_caustic.py` |
| folium of Descartes, trisectrix of Maclaurin, implicit differentiation, angle trisection curve | `examples/folium.py` |
| witch of Agnesi, versiera, Cauchy distribution, Lorentzian peak, Runge phenomenon, Chebyshev nodes | `examples/witch_of_agnesi.py` |
| deltoid, Steiner hypocycloid, three-cusped hypocycloid, Kakeya needle, Simson line envelope | `examples/deltoid.py` |
| Reuleaux triangle, curve of constant width, Reuleaux polygon, Barbier, Blaschke-Lebesgue, square drill rotor, roller | `examples/reuleaux.py` |
| lemniscate of Bernoulli, figure eight, Cassini oval, sinusoidal spiral, Watt linkage, spiric section, lemniscate constant | `examples/lemniscate.py` |
| conchoid of Nicomedes, cissoid of Diocles, angle trisection, doubling the cube, neusis curves, pedal curve | `examples/conchoid_cissoid.py` |
| involute gear, spur gear, rack and pinion, pressure angle, line of action, transmission error, gear outline for laser cutting | `examples/involute_gears.py` |
| brachistochrone, tautochrone, cycloid, fastest descent, isochronous pendulum | `examples/brachistochrone.py` |
| catenary, hanging chain, catenary arch, tractrix, catenoid profile, square wheel road | `examples/catenary.py` |
| Euler spiral, clothoid, Cornu spiral, Fresnel integrals, transition curve, knife-edge diffraction, Spiro curves | `examples/euler_spiral.py` |
| spidron, hornflake, semi-spidron, Erdely hexagon spiral | `examples/spidron.py` |
| polyhexes, hexagon polyforms, benzenoids, tetrahexes, hexahexes | `examples/polyhexes.py` |
| Ammann-Beenker tiling, octagonal quasicrystal, cut and project, square and rhombus tiling | `examples/ammann_beenker.py` |
| rep-tiles, chair tiling, L-tromino substitution, self-tiling polyominoes, exact cover | `examples/rep_tiles.py` |
| Sierpinski arrowhead curve, Sierpinski curve, L-system space-filling curve, 60 and 45 degree turtle | `examples/sierpinski_curves.py` |
| Pinwheel tiling, Conway-Radin, aperiodic tiling with infinitely many orientations, triangle substitution | `examples/pinwheel_tiling.py` |
| Rauzy fractal, tribonacci word, Pisot substitution tiling, contracting plane projection | `examples/rauzy_fractal.py` |
| Zeckendorf representation, Fibonacci base, Fibonacci coding, negafibonacci, Knuth circle product | `examples/zeckendorf.py` |
| Kolakoski sequence, self-describing sequence, run-length encoding, cube-free words, Keane's density question | `examples/kolakoski_sequence.py` |
| Calkin-Wilf tree, Stern's diatomic sequence, fusc, enumerating the rationals, Stern-Brocot, hyperbinary | `examples/calkin_wilf_tree.py` |
| Fibonacci word fractal, Fibonacci word, Sturmian word, odd-even drawing rule, silver ratio | `examples/fibonacci_word_fractal.py` |
| Ford circles, Farey sequence, Stern-Brocot, mediant, rational circle packing, Apollonian gasket | `examples/ford_circles.py` |
| Bertrand paradox, random chords, random lines, principle of indifference, Jaynes invariance, line fields | `examples/bertrand_paradox.py` |
| Buffon's needle, Monte Carlo pi, Buffon's noodle, Lazzarini, geometric probability | `examples/buffon_needle.py` |
| spherical harmonics, SH lighting, irradiance probe, Legendre polynomials, harmonic shapes, blob shapes | `examples/spherical_harmonics.py` |
| polyiamond, hexiamond, triangle grid polyform, Blokus Trigon pieces, triangular tiling puzzle | `examples/polyiamonds.py` |
| Soma cube, polycube, 3D packing puzzle, Piet Hein, burr-style exact cover | `examples/soma_cube.py` |
| Ames room, forced perspective, perspective illusion, peephole illusion, anamorphic room | `examples/ames_room.py` |
| hinged dissection, haberdasher's problem, Dudeney, triangle to square, dissection puzzle | `examples/hinged_dissection.py` |
| pentomino, polyomino, tiling puzzle, exact cover, Algorithm X, dancing links, packing puzzle | `examples/pentomino_tiling.py` |
| peyote stitch, gourd stitch, bead weaving, off-loom beadwork, bead chart, tubular peyote | `examples/peyote_stitch.py` |
| hexaflexagon, flexagon, trihexaflexagon, hexahexaflexagon, folding strip, Mobius band | `examples/hexaflexagon.py` |
| magic lantern, slide projection, phantasmagoria, chromatrope, dissolving views, biunial lantern | `examples/magic_lantern.py` |
| shadow play, shadow puppets, wayang kulit, Karagoz, penumbra, silhouette theatre | `examples/shadow_play.py` |
| pietra dura, commesso, parchin kari, stone inlay, choosing where to cut a texture patch | `examples/pietra_dura.py` |
| needlepoint, canvaswork, tent stitch, basketweave, continental, Bargello, Berlin wool work chart | `examples/needlepoint.py` |
| macrame, square knot, alternating square knots, Cavandoli, double half hitch, cord lengths | `examples/macrame.py` |
| smocking, honeycomb stitch, cable stitch, pleating, gathered fabric | `examples/smocking.py` |
| intarsia knitting, bobbins, colour blocks, argyle, knitting chart to strands | `examples/intarsia.py` |
| terrazzo, chips in binder, stereology, section of a slab, divider strips, random packing | `examples/terrazzo.py` |
| zentangle, tangle patterns, string and sections, pattern tile, doodle patterns | `examples/zentangle.py` |
| repousse, chasing, metal relief, chaser's pitch, annealing, liner, planisher | `examples/repousse.py` |
| gold leaf, gilding, water gilding, burnishing, shell gold, metal leaf | `examples/gold_leaf.py` |
| cloisonne, enamel, plique-a-jour, champleve, cloison wire, fill and fire | `examples/cloisonne.py` |
| marquetry, veneer inlay, Boulle work, partie and contre-partie, sand shading, bookmatch | `examples/marquetry.py` |
| seal carving, chop, hanko, tenkoku, zhuwen, baiwen, red seal impression | `examples/seal_carving.py` |
| ink wash, sumi-e, sumukhwa, Chinese brush, flying white, fei bai, wet-on-wet ink | `examples/ink_wash.py` |
| copperplate, pointed pen, flexible nib, shades and hairlines, oblique holder, railroading | `examples/copperplate.py` |
| broad-nib calligraphy, broad-edge pen, italic hand, foundational hand, pen angle, thick and thin strokes | `examples/broad_nib.py` |
| sgraffito, scratched plaster facade, slipware scratch, scratch-through layers, xysta | `examples/sgraffito.py` |
| pyrography, wood burning, pokerwork, burnt line tone, wood grain bands | `examples/pyrography.py` |
| anthotype, plant-dye sun print, flower emulsion, light-bleaching photo process | `examples/anthotype.py` |
| moku hanga, ukiyo-e style colour woodblock, kento registration, bokashi gradation, multi-block print | `examples/mokuhanga.py` |
| drypoint, burr, needle on copper, intaglio line wear, steel-facing, soft velvety print line | `examples/drypoint.py` |
| monotype, monoprint, ghost print, trace monotype, dark-field wiping, painterly print look | `examples/monotype.py` |
| gyotaku, fish print, nature printing, relief rubbing, paper contact on a height map | `examples/gyotaku.py` |
| lithography, stone litho, chromolithography, offset print look, crayon grain texture | `examples/lithography.py` |
| tatting, shuttle lace, rings and chains, picots, tatting pattern notation, lace medallion | `examples/tatting.py` |
| chainmail, mail armour weaves, European 4-in-1, Japanese 4-in-1 and 6-in-1, linked rings | `examples/chainmail.py` |
| friendship bracelet, macrame knots, forward/backward knot patterns, chevron, candy stripe, 1212 lettering | `examples/friendship_bracelet.py` |
| aquatint, rosin ground, stop-out, staged biting, sugar lift, etched tone | `examples/aquatint.py` |
| mezzotint, manière anglaise, rocker ground, scraping and burnishing, intaglio tone print | `examples/mezzotint.py` |
| Faraday waves, parametric resonance, Mathieu equation, vibrated liquid patterns, quasiperiodic wave art | `examples/faraday_waves.py` |
| Pythagoras tree, Bosman tree, squares on right triangles, fractal tree of squares | `examples/pythagoras_tree.py` |
| Brian's Brain, three-state automaton, refractory state, spaceships, Seeds | `examples/brians_brain.py` |
| Wireworld, electron cellular automaton, digital logic on a grid, diodes, clocks | `examples/wireworld.py` |
| ferrofluid spikes, Rosensweig instability, hexagonal pattern formation | `examples/ferrofluid_spikes.py` |
| tensegrity, tensegrity prism, struts and cables form-finding | `examples/tensegrity.py` |
| stencil bridges, stencil lettering, cut-out islands, multi-layer spray stencil | `examples/stencil_bridges.py` |
| analemma, figure-eight of the sun, equation of time curve | `examples/analemma.py` |
| sundial, dial face, hour lines, gnomon, nodus date lines | `examples/sundial.py` |
| barrier-grid animation, scanimation, kinegram, parallax barrier | `examples/barrier_grid.py` |
| pop-up V-fold, single-cut V pop-up, angle fold | `examples/popup_vfold.py` |
| pop-up card, parallel fold, box pop-up, paper engineering | `examples/popup_card.py` |
| ambigram, upside-down word, rotational/mirror lettering, calculator words | `examples/ambigram.py` |
| bobbin lace, torchon ground, cloth stitch, half stitch, lace braid diagram | `examples/bobbin_lace.py` |
| kilim, slit tapestry, weft-faced tapestry design | `examples/kilim_slit_weave.py` |
| hyperbolic crochet, crocheted hyperbolic plane, negative curvature fabric | `examples/hyperbolic_crochet.py` |
| tablet weaving, card weaving band patterns | per pick each card's top hole moves +1 (forward) or -1 (back) mod 4 and its thread shows; S floats slant one way, Z the other, and turning back reverses the slant; twist = net quarter turns; A A B B cards pick either colour each pick | `examples/tablet_weaving.py` |
| thaumatrope, two-sided spinning card | view = front face at (u, v / cos) when cos > 0, else back face at (-u, v / cos) in page-turn coordinates; low-pass the views with time constant 1/8 s; draw the back upside down (as seen when turned like a page) when the strings are on the left and right | `examples/thaumatrope.py` |
| letterpress look, deboss, movable type | height map: sorts at 0.918 in, spacing lower; contact where forme >= platen gap minus packing; deboss depth = forme minus that surface; flip the contact left-right for the sheet; makeready = raise a low sort by the missing height | `examples/letterpress.py` |
| screen print / serigraph look | k-means with farthest-point starts for spot colours; stencil open where the film is opaque; print opaque inks light to dark with per-screen offsets; trap by dilating each lighter screen only where a darker one prints later; mesh = open cells times stencil | `examples/screen_print.py` |
| zoetrope, praxinoscope, linear zoetrope | trace eye -> slit -> far wall for each instant; the strip value there is what the eye sees in that direction; keep only the frame opposite the slit; praxinoscope: reflect the picture across a mirror plane at R/2 | `examples/zoetrope.py` |
| calligram, text filling a shape, spiral text | for each line band take the columns inside the mask for the whole line height, place words greedily and justify; binary search the font size; spiral: step theta by advance / sqrt(r^2 + b^2) and rotate each glyph to the tangent | `examples/calligram.py` |
| quipu / khipu knot data art | each digit a cluster at its place height: d simple knots above the units, a long knot with d turns (2..9) or a figure-eight (1) in the units, nothing for 0; split a cord at the unit knots; lead each group with a sum cord | `examples/quipu.py` |
| Barker code, pulse compression, spread spectrum | test every sign pattern with the first sign fixed, vectorised over chunks, dropping patterns as soon as one lag exceeds 1; matched filter = correlate the echo with the code; despread by summing each 11-chip block against the code | `examples/barker_code.py` |
| Hadamard matrix, Walsh function pixel art | Sylvester: H -> [[H, H], [H, -H]]; Paley I (q = 3 mod 4): I + [[0, 1], [-1, Q]] with Q[i, j] = chi(j - i); Paley II (q = 1 mod 4): kron(C, [[1, 1], [1, -1]]) + kron(I, [[1, -1], [-1, -1]]); sort Sylvester rows by sign changes for Walsh order | `examples/hadamard_matrix.py` |
| Golomb ruler, distance-arc art, sparse antenna array | branch and bound on marks with a bitmask of used distances, reserving the distance to the end mark as each mark is placed; Erdos-Turan marks 2pk + (k^2 mod p); beam = abs(sum exp(i pi u x)) over mark positions | `examples/golomb_ruler.py` |
| Costas array, thumbtack dot pattern | Welch: column i holds g^i mod p, i = 1..p-1, for a primitive root g; Lempel-Golomb: dot (i, j) where a^i + b^j = 1 in GF(q); check that all pairwise displacement vectors differ; overlap map = dot count of the pattern against each shift | `examples/costas_array.py` |
| Graeco-Latin square, orthogonal Latin square colour tiling | prime p: L_r = i + r j mod p for r = 1..p-1; prime powers: L_r = i + r*j in GF(q) from an irreducible polynomial; product of two pairs gives a pair of the product order; colour the cell by one square and an inner disc by the other | `examples/graeco_latin.py` |
| knight's tour, closed knight's tour line art | Warnsdorff: move to the free square with fewest onward moves, break ties by look-ahead; closed tours: backtrack from one square in Warnsdorff order, prune when no free neighbour of the start is left or a free square has no free neighbour | `examples/knight_tour.py` |
| magic square, magic line art | odd n: start top middle, step up-right with wrap, drop down when blocked; n = 4k: complement the cells on each 4x4 tile's diagonals; n = 4k+2: LUX blocks over an odd square of order 2m+1; join 1..n^2 in order for the line | `examples/magic_square.py` |
| spirolateral, turtle figure with growing edges | walk edges 1..n turning 180 - theta (internal angle theta), reversed indices turn the other way; one cycle turns (n - 2k)(180 - theta), so the heading returns after b = denominator of (n - 2k) q / p cycles; b = 1 means it drifts forever | `examples/spirolateral.py` |
| linocut / woodcut look, reduction print | stage k keeps raised what is darker than t_k (falling thresholds, so the block only shrinks); carve mirrored; print opaque inks light to dark so each spot takes the last stage that printed it; leave ridges on iso-distance lines in cleared areas | `examples/linocut.py` |
| cyanotype, sun print, photogram, blueprint look | dose E = I t * transmission; density Dmax (1 - exp(-E/E0)) where coated; mix paper white towards Prussian blue by D; invert a picture for the negative; bleach scales D, tannin shifts the ink towards brown | `examples/cyanotype.py` |
| Penrose triangle, impossible tribar, impossible objects | beams of length L along +x, +y, +z; the far end sits on the start in the view along (1, 1, 1) because the axes project 120 degrees apart; ray-cast the boxes so the last cube hides the first | `examples/penrose_triangle.py` |
| cylindrical mirror anamorphosis (catoptric) | lay the picture on the front of the cylinder as seen; for each pixel trace eye -> cylinder, reflect r = d - 2 (d.n) n with a horizontal normal, follow r to the table and paint the colour there; view by tracing the same rays back | `examples/mirror_anamorphosis.py` |
| pinscreen animation, pin art shading | light from the left at elevation e: shadow s = h / tan(e), d wide; over equal pins the dark share is (d/c) * min(1, s/c); invert it to set heights from target greys, keeping s <= c so shadows stay in their cell | `examples/pinscreen.py` |
| light painting, long exposure, camera drag | add each light's power * dt along its path, blur by the lens spot, clip each channel at 1; a body lit by dim ambient while walking adds ambient * time / pixels crossed; a strobe adds one sharp pose; shift every still light by the same camera path | `examples/light_painting.py` |
| Pepper's ghost, stage 'hologram', glass reflection | Fresnel Rs, Rp for n = 1.5, pane R + (1-R)^2 R / (1 - R^2); ghost at the actor mirrored across the glass; audience sees (1 - R) * stage + R * light * hidden flipped left to right; build hidden props mirrored | `examples/peppers_ghost.py` |
| pinhole camera, camera obscura, sharpest pinhole | spot of a distant point = Fresnel diffraction of a round hole (FFT with the transfer function exp(-i pi lambda z (fx^2+fy^2))); half-light radius against hole size; large holes follow the shadow 0.354 d, small ones about 0.51 lambda f / d | `examples/pinhole_camera.py` |
| lenticular print (flip, animation, 3D) | print column j*p + q holds frame N-1-floor(qN/p) of picture column j; lenticule j seen from angle a shows the print at its centre - f*tan(a); average over the lens spot for ghosting; shift the print or change the lens pitch to see phasing and banding | `examples/lenticular.py` |
| phenakistiscope / stroboscopic animation disc | put frame k at 90 - 360k/P degrees so the next frame follows behind; each slit is a view after a turn of 360/S; the frame nearest the viewing spot is what the eye sees; drift per view is 360/S - 360/P; blur is the turn while a slit is open | `examples/phenakistiscope.py` |
| shadow art, sculpture that casts several different shadows | intersect the extruded target silhouettes (visual hull: largest volume with no unwanted shadow); measure lost target pixels where targets contradict; search small shifts and scales of the targets; carve voxels whose three rays still hit another voxel | `examples/shadow_art.py` |
| boro, patched and mended indigo cloth, wear simulation | stress map with hot spots; each year subtract smooth noisy wear from the top layer; group nearby holes, cover each group with a scrap rectangle past a margin (odd extra sizes), reset strength, stitch its edge with a running stitch; fade pieces by age | `examples/boro.py` |
| ikat, yarn resist-dyeing before weaving, feathered edges | dye each warp end along its length and each pick across, in bundles (edges on bundle boundaries, two baths give three colours); weave with each bundle shifted along the warp and the weft strand drifting as a random walk pulled back every few picks; plain weave picks warp or weft per crossing | `examples/ikat.py` |
| kente-style strip weaving, narrow-strip cloth | per strip a lift plan (picks x ends), plain weave where (end + pick) is even; warp-faced stretches show the warp, weft-faced blocks the weft; a pattern weft adds a shaft; shafts needed = distinct end columns; sew strips with every other one shifted by a block | `examples/kente.py` |
| mola, reverse appliqué, layered cut-cloth outlines | signed distance d of a motif (negative inside); layer k is cut where d < out - k w; hem = erode each cut by the turned-under width; visible layer = first layer not cut; slits through one or two layers in the field | `examples/mola.py` |
| folded paper cutting, jianzhi, paper snowflake or doily | map each opened point into the wedge: angle mod twice the wedge, reflected in the second half; cut if inside a shape; reject layouts that split the paper or leave bridges under 3 px; holes = 2^n per cut inside the wedge, 2^(n-1) per cut across a fold, 1 at the centre | `examples/papercut.py` |
| decorative mosaic of square tesserae following edges (Hausner 2001) | edges = region borders; direction = gradient of the blurred distance to the edges; Lloyd on a CVT where each site uses a Chebyshev (L-infinity) distance turned to that direction, limited to its own region (z-buffer per site in a window); tile colour = mean under the tile; 1 px grout | `examples/decorative_mosaic.py` |
| paper quilling, rolled paper filigree, coil shapes | tight coil = Archimedean spiral with pitch = paper thickness, outer radius sqrt(r0^2 + L t / pi); loose coil keeps L: theta_max = 2 L / (rc + R); pinch by scaling radius with 1 + (f(phi) - 1)(r / R)^q where f has a corner at the pinch, then scale to keep the outer turn's length | `examples/quilling.py` |
| kumiko lattice, shoji screen pattern, asanoha (hemp leaf) | triangular lattice points i a1 + j a2 in a hexagon (|i|, |j|, |i + j| <= n), keep triangles whose three corners are inside (enumerate one ring past the hexagon), grid strips in 3 directions; asanoha = corner-to-centre pieces of length s / sqrt(3) at 30 degrees; cut list and open area from the segment list | `examples/kumiko.py` |
| tartan or plaid cloth from a threadcount, 2/2 twill | parse bands ("/K4 R24 K24 Y4/", "K/2 ... Y/2", "...K4 ..."), reverse at the pivots without repeating them; warp = weft = the sett; warp on top where (x + y) mod 4 < 2; same-colour crossings are solid, others 50/50; view from afar by averaging each 4 x 4 twill repeat in linear light | `examples/tartan.py` |
| kintsugi, golden joinery, impact crack patterns on a plate or pane | trace radial cracks from the impact and concentric arcs between neighbouring radials on a raster; stop each at the rim or on touching another crack and record which; a later impact's cracks end on the earlier ones; shards = 4-connected pieces; gold = dilated cracks of varying width plus one lost shard; a different glaze in another shard (for 3D or physics breakage see physics-simulation's Voronoi fracture) | `examples/kintsugi.py` |
| batik, wax-resist dyeing, layered dye baths, crackle | absorbance per bath summed over the baths a pixel was open to, colour = cloth * exp(-A); wax masks grow after each bath; dye light to dark; crackle = borders of warped Voronoi plates (seed count grows with paraffin) inside the wax, taking part of the last bath | `examples/batik.py` |
| sudoku puzzles with one solution, minimal or symmetric clues, graded difficulty | bitmask search that branches on the fewest-candidate cell and stops at 2 solutions; shuffle candidates for a full grid; drop clues in random order while the puzzle stays proper (one pass gives a minimal puzzle), or in 180 degree pairs; grade by how far naked and hidden singles get | `examples/sudoku.py` |
| pointillism with a limited pure palette (Seurat, Signac), optical colour mixing | Poisson-disc dots; visit them in random order; give each the palette colour nearest to (target + carried error) in linear RGB; split the leftover error among unvisited neighbours within 2.5 r by 1/d^2; judge the result blurred (seen from afar) | `examples/divisionism.py` |
| tie-dye and shibori patterns, folded resist dyeing | triangle-wave fold map per axis (odd strips mirrored); stack layer = ky * nx + (kx or nx - 1 - kx for odd ky); per layer c_t = D lap c + s0 exp(-depth / lambda) (1 - c) outside the boards; unfold by looking each cloth pixel up in its layer; indigo colour exp(-k c) | `examples/shibori.py` |
| knitting charts (Fair Isle, stranded colourwork) from an image | sample at the gauge (columns = width x sts/10 cm, rows = height x rows/10 cm); k-means++ palette in Lab; per row pick the best pair of palette colours; DP over (colour, run length) for the cheapest row with no run over F, or keep the row and count catches (run - 1) // F; draw stitches sts/rows wide | `examples/fair_isle.py` |
| Lichtenberg figures, lightning, electrical trees, tunable branching | grid; pattern at potential 0, outer circle at 1; Laplace by red-black SOR warm-started after every new site (about 12 sweeps); add an empty 4-neighbour of the pattern with probability phi^eta; eta 0 compact, 1 DLA-like, 2-3 sparse lightning | `examples/lichtenberg.py` |
| rainfall and temperature for a generated map, wet windward slopes, dry lee | march a parcel per row downwind; over sea relax it to sea temperature and 80% humidity; over land follow the ground: cool at g / c_pd going up, condense any vapour above saturation (Newton saturation adjustment, latent heat warms it), drop it as rain on that cell, warm at g / c_pd going down; carry pressure hydrostatically with the parcel | `examples/rain_shadow.py` |
| wiggly borders and coastlines on a polygon (Voronoi-style) map | corners at triangle centroids so the pieces A-p-q tile the plane; for each border A-B with seeds p, q pick M on p-q at 0.5 + amp (u - 0.5), recurse on (A, M) with mid(A,p), mid(A,q) and on (M, B); seed the random stream with the sorted pair (p, q) | `examples/noisy_edges.py` |
| planet maps with plates, ridges, trenches and mountain ranges | Fibonacci points on a sphere, k-nearest graph; grow plates from seeds with noisy priorities; each plate gets an Euler vector omega, v = omega x r; at a boundary use both plates' velocities at the edge midpoint and a normal averaged over nearby boundary edges, then |v_n| < 0.5 |v_t| is transform, else the sign of v_n says convergent or divergent; ocean depth from seafloor age (distance to ridge / half rate); bumps for collisions, trenches and arcs | `examples/tectonic_plates.py` |
| nonogram / picross puzzles from a picture, checking a puzzle is fair | clues are the run lengths of each row and column; Settle one line with a forward table (prefix can hold the first j runs) and a backward table (suffix can hold the rest), a cell is fixed if every fitting placement agrees; loop over rows and columns until nothing changes; if cells stay unknown, add the dark pixel that leaves fewest unknowns and repeat | `examples/nonogram.py` |
| tangram figures, dissection puzzles, solving a silhouette with fixed pieces | scale so the small triangle has legs 1; split each unit cell into 4 quarter triangles by its diagonals; a piece or a figure is a set of quarters; solve with exact cover (Algorithm X), one row per piece orientation and position | `examples/tangram.py` |
| dungeon of rooms joined by corridors with a few loops, level layouts from a room graph | scatter rooms (normal sizes) in a disc, push overlapping pairs apart on the axis of least overlap, main rooms > 1.25 x mean, Delaunay of their centres, Kruskal MST, add back 8-15% of the other edges, straight or L corridors 3 tiles wide, keep the small rooms they cross | `examples/dungeon_graph.py` |
| stained-glass window from a photo or render, leaded-glass or mosaic look | segment (k-means on Lab + x, y), open every region at once (erode by r, give the pixels to the nearest survivor), split pieces at narrow necks, merge small and split large pieces, nearest tincture per piece, lead on the joints, ripple and backlight | `examples/stained_glass.py` |
| cross-stitch or needlepoint pattern from a photo or render, bead / pixel-craft charts | shrink to the stitch grid in linear light, k-means palette in Lab, assign with CIE94 (kL = 2), recolour lone stitches to their nearest neighbouring colour, backstitch where neighbours differ by more than a dE, chart with symbols and a 10-grid, size = stitches / fabric count | `examples/cross_stitch.py` |
| ant trails between a nest and food, self-organising paths, pheromone networks, ant colony optimisation | binary bridge: P = (k + A)^2 / ((k + A)^2 + (k + B)^2), k ~ 20, each ant lays on its branch; 2D: searchers follow food pheromone and lay home pheromone, carriers the reverse, three sensors, deposits fading with time since the last nest or pile, fields diffuse and evaporate, ignore pheromone below a detection threshold | `examples/ant_foraging.py` |
| turn a photo or render into a painting with visible brush strokes (impressionist, expressionist, wash, pointillist) | Hertzmann: radii large to small, reference = source blurred by f_sigma R, grid of f_g R, where the cell's mean RGB error > T start a stroke at its worst pixel; grow it in steps of R normal to the luminance gradient, filtered by f_c, stop at maxLength, zero gradient, or when the canvas already matches; plan a layer, paint it in random order | `examples/painterly.py` |
| spiral galaxies, swirling star fields, barred discs | every star on an ellipse centred on the core, eccentricity 0 in the core rising to a plateau and back to 0 at the rim, each ellipse turned by k a; stars bunch where ellipses crowd, giving two arms that stay put while the stars circulate; bulge radii from de Vaucouleurs, disc radii Gamma(2, R_D); k = 0 makes a bar | `examples/galaxy_density_wave.py` |
| city street maps: grids that bend into each other, ring roads round a centre, denser downtown | tensor field T = R [[cos 2t, sin 2t], [sin 2t, -cos 2t]]; grid and radial basis fields blended by exp(-d abs(p - p_i)^2); trace major and minor eigenvector streamlines (flip the sign to agree with the last step), seed the other family every d_sep along each street, stop at the border, at T = 0, on closing, on spiralling into itself or within d_sep / 2 of a same-family street; d_sep from a density map | `examples/street_tensor.py` |
| fantasy island and world maps with coasts, rivers and biomes | Poisson-disc points, Delaunay, one corner per triangle (centroid), regions = corner polygons; land from noise vs distance to centre, flood-fill ocean from the border (other water = lakes); corner elevation = BFS steps from the coast (free across lakes), ranked to P(e < y) = 1 - (1 - y)^2; each corner drains to its lowest neighbour; rivers from random high corners; moisture = steps from rivers and lakes, ranked to uniform; biome = elevation zone x moisture column (Patel) | `examples/island_map.py` |
| low-poly versions of a photo or render, triangulated posters | Delaunay by Bowyer-Watson (delete triangles whose circumcircle holds the new point, re-fan the hole); place points by greedy insertion: keep each triangle's worst-fit pixel in a heap and insert the worst of all (Garland-Heckbert), or Sobel-edge pixels thinned evenly (Laske-Ziegelmeier); paint flat (mean colour) or linear (corner colours) | `examples/low_poly.py` |
| origami crease patterns that really fold flat: single twist vertices, Miura-ori, tessellation drafts | Kawasaki: alternating sum of the angles round each vertex = 0 (alternate angles sum to 180); fold map = reflect across creases from a root face, consistent on every loop iff Kawasaki; Maekawa: M - V = +-2; the smallest strict-local-minimum sector takes one M and one V, then crimp it away (Hull) | `examples/origami_flat_fold.py` |
| roguelike dungeon and cave maps (rooms joined by corridors, organic caves) | BSP: split the map at 0.35-0.65 across its long side until pieces are room-sized, one random room per leaf, join sibling sub-trees bottom-up with an L corridor (n - 1 corridors, all connected, no overlaps); caves: 40-45% random walls, then 'wall if >= 5 walls in the 3x3 block (itself included)' 4-7 times, or 'R1 >= 5 or R2 <= 2' for 4 rounds then 3 plain ones to break up halls; flood-fill and keep the biggest cave | `examples/dungeon_generation.py` |
| hex boards and hex patterns: hex Truchet curves, board games, hex maps, honeycomb layouts | cube coordinates q + r + s = 0; neighbours = the six unit moves; distance = max(abs(dq), abs(dr), abs(ds)); ring k has 6k hexes; line = lerp + round with a tiny nudge; round = round all three, recompute the worst; rotate 60 deg: (q, r, s) -> (-r, -s, -q); pointy-top pixel: x = size (sqrt3 q + sqrt3/2 r), y = size 1.5 r | `examples/hex_grid.py` |
| spirals, pixel patterns | cellular automata (cyclic / Life / elementary) | states 14, threshold 1, neighbourhood; rule number | `cellular_automata.py` |
| soft organic "creatures", gliders, smooth-life blobs | Lenia: ring kernel K by FFT, A += G(K*A)/T clipped to [0,1] | R 13, T 10, mu 0.15, sigma 0.015 (glider lives mu ~0.13-0.16, sigma ~0.014-0.02), beta rings | `lenia.py` |
| blobs that grow at the edge: colonies, lichen, tumour-like clusters, rough coastlines from a flat line | Eden: add a cell at a random free spot on the edge; on a lattice pick a random perimeter site, off-lattice pick a random active disc and try a touching disc at a random angle (time += 1/N_active per try); the edge roughens like t^(1/3) (KPZ) | lattice for speed, off-lattice when it must look round; colour by birth time for growth rings | `eden_growth.py` |
| half order, half chaos from identical parts: a ring of lights where one arc pulses together and the rest flickers | chimera state (Abrams-Strogatz 2004): d phi/dt = -integral G(x - x') sin(phi - phi' + alpha) dx', G = (1 + A cos x)/(2 pi); local field W(x) from three sums (O(N)); start 6 r exp(-0.76 x^2), r in [-1/2, 1/2] | A 0.995, beta = pi/2 - alpha 0.18, N 256, RK4 dt 0.025; settles within ~400 time units | `chimera.py` |
| flashes that kick each other into step: fireflies, blinking LED swarms, synchronised clapping, neuron-like spikes | Mirollo-Strogatz: phase grows at rate 1, state x = f(phase) concave down (f = ln(1 + (e^b - 1) p)/b); at x = 1 flash and reset, everyone else x += eps/(N-1), anyone pushed to 1 flashes too and stays merged; event-driven: next flash in 1 - max(phase) | b 1-6, eps 0.02-0.1 (sync in roughly 10-60 cycles at N 60-100); linear f never syncs, concave-up f repels | `pulse_coupled.py` |
| things that fall into step: firefly flashes, clapping crowds, pulsing LEDs, metronomes, phase-wave textures | Kuramoto: d theta_i/dt = omega_i + K r sin(psi - theta_i) with r e^{i psi} = mean of e^{i theta_j} (O(N)); sync starts at K_c = 2/(pi g(0)) (Lorentzian width gamma: 2 gamma, then r = sqrt(1 - K_c/K)); flash when a phase wraps; neighbour-only coupling on a grid gives waves and defects | K/K_c 1.2-3 for loose to tight sync; RK4 dt 0.05; lattice Euler dt 0.1 | `kuramoto.py` |
| falling sand, powder toy, pixel water and oil, Noita-like materials | sequential CA: scan rows bottom-up (alternate left/right each step), sand tries down then down-left/right, liquids also sideways, swap into any lighter fluid, mark moved cells; or a Margolus 2x2 block lookup table with alternating offset, fully vectorised | random side choice, alternate row direction, keep a moved flag; stop by 'no change' for sand only | `falling_sand.py` |
| fractal heightmap in a few lines, seamless terrain tile, 1D mountain skyline | diamond-square (square step: centre = mean of 4 corners + noise; diamond step: edge point = mean of 4 diamond neighbours + noise; halve the spacing, noise x 2^-H); 1D midpoint displacement with first offset sqrt(1 - 2^(2H-2)); Miller's square-square (9:3:3:1 weights) for no creases; FFT spectral synthesis (amplitude k^-(H+1)) for exact statistics | H 0.7-0.9 for mountains, 0.3-0.5 rough; size 2^n on a torus tiles seamlessly | `diamond_square.py` |
| eroded mountains, gullies, alluvial fans on a heightmap | droplet hydraulic erosion (Beyer): bilinear gradient, inertia, capacity = max(-dh, min slope) x speed x water x 8, erode with a radius brush, deposit bilinearly | inertia 0.3, capacity 8, erosion 0.7, deposition 0.3, evaporation 0.02, radius 2-3, ttl 32, ~1 droplet per cell | `hydraulic_erosion.py` |
| cell-like clusters that chase, orbit, divide ("particle life", Ventrella's Clusters) | typed particles, species x species matrix M (not symmetric), force r/beta - 1 below beta then a tent of height M[a][b] out to rmax, velocity half-life | 4-8 species, M uniform in [-1, 1], beta 0.3, rmax ~0.1 of world, half-life 0.04, dt 0.01, 500-2000 particles | `particle_life.py` |
| Chladni / cymatics figures, sand on a vibrating plate | nodal lines of a mode: square `cos(n pi x)cos(m pi y) -/+ cos(m pi x)cos(n pi y)`, disc `J_n(z_nk r) cos(n theta)`; grains random-walk with step ~ local amplitude | n != m (n = m is blank), n, m 1-9, sign, 20k-60k grains, 150-300 steps | `chladni.py` |
| draw any closed shape or signature with rotating circles (epicycles), spirographs | resample the path evenly by arc length, DFT of z = x + iy, arm k: radius \|c_k\|, start angle arg c_k, k turns per loop with signed k (k - N above N/2); chain largest first; a spirograph is two arms (R - r, 1) and (d, -(R - r)/r) | N 128-512 samples, keep 20-100 arms, dt = 2pi/N per frame; spirograph R/r = p/q closes after q turns | `fourier_epicycles.py` |
| one formula for stars, petals, polygons, starfish, squircles, 3D supershapes | Gielis superformula r = (\|cos(m phi/4)/a\|^n2 + \|sin(m phi/4)/b\|^n3)^(-1/n1); 3D = spherical product of two (longitude, latitude) | m 3-8, n1 0.2-1 for stars (lower = thinner arms), n1 = n2 = n3 = 1 basic, 40/10/10 bloated, m = 4 n = 2.5-4 squircle | `superformula.py` |
| classic self-similar fractals, measuring how rough or space-filling a drawing is | build by replacement (Kronecker products for carpets and sponges, segment rules for Koch curves); count occupied boxes N at box sizes e and fit the slope of log N vs log(1/e) | boxes aligned with the construction's grid, sizes from about 3 to 30 times the finest feature; self-similar sets have dimension log N / log s | `fractal_dimension.py` |
| isometric scenes, voxel art, isometric tile maps and pixel art | 2:1 view u = (x - y) TW/2, v = (x + y) TW/4 - z TW/2; tile picking by inverting it on z = 0; draw cubes back to front by x + y + z, skipping faces against a neighbour | TW 32 (tiles 32 x 16); true isometric needs a 45 deg turn and a 35.264 deg tilt but its 30-degree lines have no clean pixel steps | `isometric.py` |
| number art: primes on a spiral (Ulam, Sacks), prime-rich lines | square spiral of the integers (or radius sqrt n, angle 2 pi sqrt n for Sacks), mark primes with a sieve; quadratics 4x^2 + bx + c along rays | start number (41 puts Euler's 40 primes on one diagonal); draw cells 2+ pixels wide or the lines vanish; compare with random odd dots of the same density | `prime_spirals.py` |
| knots from three oscillators (Lissajous knots, billiard knots), naming or comparing knots from a 3D curve | x, y, z = cos(n t + phase) with pairwise coprime n; top view gives the diagram, z decides over/under; Alexander matrix of the diagram, determinant interpolated exactly | the phases change the knot ((3, 5, 7) is unknotted with one phase set and knotted with another); sample 2400+ points so no crossing is missed | `lissajous_knots.py` |
| knotted tubes (trefoil, torus knots and links), any tube or ribbon along a 3D curve | (p, q) torus knot: x, y = (R + r cos q phi)(cos, sin) p phi, z = r sin q phi; sweep a ring with a double-reflection frame and spread the closing angle | p, q coprime for a knot, gcd(p, q) loops otherwise; 200-400 points per loop, 12-16 sides | `torus_knots.py` |
| pendulum drawings that spiral inward: lateral, two pendulums per axis, rotary table | harmonograph: x = sum A sin(f t + p) exp(-d t), same for y; rotary adds R exp(-d t)(cos, +-sin) | frequencies near 1:1, 2:1, 3:2 detuned by 0.001-0.01; d 0.001-0.01; step 0.01; stop once A exp(-d t) < half a pixel | `harmonograph.py` |
| banknote / certificate rosettes, watch-dial engine turning (guilloché) | band rosette: N curves r_i = r_in + (r_out - r_in)(1 + sin(m t + 2 pi i / N)) / 2 between two wavy envelopes; geometric lathe: sum of a_k exp(i n_k t); rose engine: R - j step + A cam(k t + j dphase) | integer frequencies; symmetry = gcd of frequencies; thin lines (0.3 px), 8-16 curves per band | `guilloche.py` |
| Maurer rose, rose curve / rhodonea, times-table circle (cardioid of chords), one-line polar figures for a plotter | Maurer: points of r = sin(n theta) at theta = k d degrees, k = 0..360, joined in order; rose r = cos(k theta), k = n/d closes after d pi or 2 d pi; times table: join point j to m j mod N | n 2-8, d coprime to 360 (e.g. 29, 71, 97); N 200-400 points, m 2-10 | `maurer_rose.py` |
| an image made of straight threads wound between pins on a ring (thread portrait) | greedy: from the current pin add the chord that lowers squared error most on a super-sampled canvas with clamped overlap; stop when none helps | 200-300 pins, thread = 1 sub-pixel, 4-8x super-sampling, opaque or 30% thread, importance map for eyes | `string_art.py` |
| Islamic star patterns, interlaced strapwork, geometric ornament that morphs across the page | Hankin: rays from every edge midpoint at contact angle theta into each tile, pair greedily by AP + PD, erase the tiling, interlace strands over/under | tilings 4.8.8 (22.5/45/67.5), 3.12.12 (35/60/75), 6.6.6 (60); theta near 0 stars reach the vertices, near 90 they shrink to the centre | `islamic_star.py` |
| Abelian sandpile pictures: the fractal pile from one cell, the identity of a rectangle, avalanches | cells with 4+ grains give 1 to each neighbour, edges drain into a sink; topple floor(h/4) at once with numpy (order does not matter); identity = stab(6 - stab(6)) | 4 colours for heights 0..3; 2^16 grains need a 209-cell grid and ~13k rounds (2 s); a 100x100 identity under 1 s | `sandpile.py` |
| Penrose rhombus tiling, quasicrystal patterns that never repeat | de Bruijn pentagrid: 5 line families at 72 degrees, offsets gamma_j with sum 0; each crossing of families r, s becomes a rhomb with corners sum K_j e_j | 72-degree crossings -> thick rhomb, 144 -> thin; all gamma = 0.2 for a fivefold star centre; sum of 5 cosine waves for the soft quasicrystal look | `penrose_pentagrid.py` |
| Dragon curve, paper-folding fractal, curves that tile the plane | turn k: odd part m of k, left if m = 3 (mod 4) else right; cumulative sum of turns -> direction -> cumsum of unit steps | order 12-16 (4k-65k steps); four copies turned 90 degrees about the start tile around it; twindragon FX+FX+ with X -> X+YF, Y -> FX-Y; terdragon F -> F+F-F at 120 | `dragon_curve.py` |
| Kolam / sona / Celtic knot: one line looping around a grid of dots, over-under weave | mirror curves: a 45-degree ray between edge midpoints, bounced by the border and by two-sided mirrors on inner edges (along or across the edge); round with Chaikin | a x b grid gives gcd(a, b) lines with no mirrors; add mirrors only where two different curves cross to join them; kolam: odd n x n, mirrors in orbits of the quarter turns | `mirror_curves.py` |
| Langton's ant, multi-colour ant (LLRR, LRRRRRLLR), turmite, one agent painting a grid | per step: read colour, turn (rule letter or turmite table), write the next colour, step forward; a plain Python loop over a flat bytearray is fast enough | RL highway after 9977 steps; LRRRRRLLR 100k-200k steps; RRLLLRLLLRRR 30k-60k steps | `langtons_ant.py` |
| Contour lines / isolines of a field, topographic map, metaball outline, threshold a scalar field into vector shapes | marching squares: 4-bit corner index per cell, ends on cell edges by linear interpolation, saddles (5, 10) decided by the corner average; key ends by grid edge so cells join without float matching; pad the field to close every loop | 100-600 grid cells a side, 5-15 levels; index line every 5th level | `marching_squares.py` |
| 3D isosurface to a mesh: metaballs, SDF solids, gyroid / TPMS sheets, voxel terrain, a field to 3D print or load in three.js | marching tetrahedra (6 tets per cube along the main diagonal, crossings keyed by grid edge so the mesh is welded, no ambiguous cases) or naive surface nets (one vertex per crossed cube at the mean of its crossings, one quad per crossed grid edge: about 3x fewer triangles, smoother facets, but can be non-manifold where walls are thin) | 50-100 samples a side; pad the field so the surface closes; check V - E + F = 2 - 2g; `examples/isosurface_mesh.py` (OBJ export) |
| Turing spots and stripes with a biological story: leopard-like spots, zebra-like stripes, hydra heads | Gierer-Meinhardt (1972): a_t = Da lap a + a^2/(h(1 + kappa a^2)) - a + rho_a, h_t = Dh lap h + a^2 - nu h; Da 1, Dh 30, nu 2, rho_a 0.01, grid 0.5, dt 0.05 (diffusion implicit in Fourier space); kappa 0 spots, 0.05 stripes, above about 0.07 nothing | patterns need Dh fa + Da gh > 2 sqrt(Da Dh det J) at the uniform state, wavelength from the fastest mode of J - k^2 D; `examples/gierer_meinhardt.py` |
| Soft blocky forms from any polygon cage (mixed triangles, quads, n-gons), cushion and pillow shapes | Doo-Sabin: each face makes a new point per corner, p_i = sum a_ij v_j with a_ii = (n+5)/(4n), a_ij = (3 + 2 cos(2pi(i-j)/n))/(4n) (quads: 9:3:3:1); connect F-faces, E-faces (a quad per edge) and V-faces (a k-gon per vertex) | 3-4 steps; quads become the biquadratic B-spline; shrinks less than Catmull-Clark or Loop | `doo_sabin.py` |
| Smooth a triangle mesh (scan, STL, icosphere, low-poly cage) into a soft surface | Loop: split each triangle in 4; edge point = 3/8 (a + b) + 1/8 (c + d); vertex point = (1 - n beta) v + beta * sum of n neighbours, beta = (5/8 - (3/8 + cos(2pi/n)/4)^2)/n; limit point = (1 - n chi) v + chi * sum, chi = 1/(3/(8 beta) + n) | 3-4 steps (faces x4 each); keep valences near 6 for even shading | `loop_subdivision.py` |
| Smooth a triangle mesh more gently, one third more triangles per level instead of 4x (finer level-of-detail steps, adaptive refinement) | sqrt(3) (Kobbelt 2000): centre point (a + b + c)/3 in every triangle; old vertex (1 - alpha_n) p + alpha_n mean(neighbours), alpha_n = (4 - 2 cos(2 pi/n))/9; join centres to corners, then flip every old edge; two steps = 1-to-9 split, lattice turns 30 deg per step | `examples/sqrt3_subdivision.py` |
| Smooth a triangle mesh but keep every original vertex where it is (scanned points, hand-placed control points, no shrinking) | Butterfly (interpolating, 1-to-4): old vertices stay; edge point = 1/2 (a + b) + 1/8 (c + d) - 1/16 (four wing vertices); modified rule (Zorin et al. 1996) at a valence-K end v: 3/4 v + sum s_j p_j, s_j = (1/4 + cos(2 pi j/K) + 1/2 cos(4 pi j/K))/K, K = 3: 5/12, -1/12, -1/12, K = 4: 3/8, 0, -1/8, 0 | `examples/butterfly_subdivision.py` |
| Procedural buildings and facades: floors, window bays, shopfronts, a whole street from one rule set | split grammar after CGA shape (Mueller et al. 2006): shapes are a symbol plus a scope box; Subdiv(axis, 2, 1r, 2r){A\|B\|C} cuts absolute sizes first and shares the rest; Repeat(axis, size){A} makes ceil(extent/size) equal tiles; rules have priority levels, expanded coarse to fine; occlusion query before placing a window, snap lines so neighbours' floors line up, style chosen once per floor and inherited | `examples/shape_grammar.py` |
| Roofs on building footprints: hipped, gabled, mixed pitches; also inset/offset outlines and bevels | straight skeleton (Aichholzer et al. 1995): move every edge inward at speed w (pitch atan(1/w)); each edge event (an edge shrinks to 0) is where three moving lines meet, solve n_k.p = c_k + w_k t for (p, t); n - 2 nodes, 2n - 3 arcs; roof height = sweep time; convex footprint: roof = min_i (n_i.p - c_i)/w_i, faces by half-plane clipping; gable end = an edge left out | `examples/straight_skeleton_roofs.py` |
| Smooth organic shapes from a few boxes (SubD), blobby rings, rounded product forms | Catmull-Clark: face point = face average; edge point = average of the 2 ends and 2 face points; vertex point = (F + 2R + (n - 3)P)/n; every n-gon becomes n quads; 3-4 steps look smooth | closed meshes only here; valence-4 regions are bicubic B-splines, extraordinary vertices stay put in number after step 1; `examples/catmull_clark.py` |
| Seashell / cone shell pigment lines: stripes along or across the growth, oblique lines, tents, colliding waves | 1D activator-substrate (Gierer-Meinhardt depletion) drawn as space (edge) x time (rows): a_t = s(a^2 + b) - mu a + Da a_xx, s_t = sigma - s(a^2 + b) + Ds s_xx; mu 1, b 0.01. sigma 0.2 relaxation spikes (Hopf at sigma 0.985), Da 0.5 keeps them in step (lines across); a patch with sigma 0.24 is a pacemaker whose waves entrain the rest (tent of oblique lines); random phases with Da 0.05 give wave trains that annihilate; sigma 1.2 with Da 1, Ds 20 stands still (lines along) | explicit Euler, dt 0.02, periodic edge; `examples/seashell_patterns.py` |
| Multi-scale Turing patterns: organic, coral and fingerprint textures with detail at every scale; n-fold mandala versions | McCabe: one field in [-1, 1]; per scale, activator = small-disc average, inhibitor = larger-disc average; per pixel the scale with the least |act - inh| wins and moves the field by its amount toward the sign of act - inh; rescale to [-1, 1] each step; symmetry: average act and inh over k/n turns | inhibitor 2x activator; amounts 0.01-0.05, larger for coarse scales; disc averages by FFT on a torus; `examples/multiscale_turing.py` |
| Markus-Lyapunov fractals: gold 'solid' shapes on blue chaos, swallow and ridge forms | x -> r x (1 - x) with r taken from a repeating A/B sequence (a on x, b on y); colour by lambda = mean ln|r (1 - 2x)| after a transient; lambda < 0 stable (gold, darker for more negative, superstable ridges darkest), lambda > 0 chaos (blue to black) | a, b in [2, 4]; 150 warm-up + 500 summed steps; `examples/lyapunov_fractal.py` |
| Buddhabrot / Nebulabrot: glowing orbit-density images of the Mandelbrot set | Green: random c, keep only escaping orbits, add a hit at every z the orbit visits before it escapes; R, G, B from three iteration limits (Green: 50000 / 5000 / 500); show it turned 90 degrees | reject the main cardioid and period-2 bulb first (13.5% of the box, never escape); limits 20 / 200 / 2000 at 1.5M samples take about 30 s in numpy; `examples/buddhabrot.py` |
| Texture synthesis: a large seamless texture from a small photo or swatch; texture transfer (a picture rendered out of a texture) | Efros-Freeman image quilting: B x B blocks in raster order with B/6 overlap, block picked at random within 1.1 x the best overlap L2 error, minimum error boundary cut by DP; transfer adds (1 - alpha) x correspondence error over 3-5 passes, block shrinking by a third, alpha 0.1 -> 0.9 | block 2-3x the texture's feature size; FFT for the window errors; `examples/image_quilting.py` |
| Paper marbling: stone patterns, combed nonpareil, swirls; vector marbling for plotters and cutters | Jaffer's closed-form maps: a drop of radius r at C moves P to C + (P - C) sqrt(1 + r^2/|P - C|^2); a tine moves P by z u^d along its line (d = distance to it); circular tines and vortices rotate by z u^d / |P - C|. All keep area and invert exactly | raster: pull each pixel back through the operations, the first drop it lands in owns it; vector: push each drop's circle forward, subdividing long edges; `examples/marbling.py` |
| Sharp-edged isosurface: boxes, CSG cuts (min/max of SDFs), machined or architectural solids | dual contouring: surface-nets faces, but each vertex at the least-squares meeting point of the tangent planes at the cube's edge crossings (QEF), solved from the mass point with singular values below 0.1 dropped, clamped to the cube; find the true crossings (bisection on the SDF), not interpolated ones | needs the field as a function (for crossings and normals); `examples/dual_contouring.py` |
| Space-filling curve, Hilbert/Peano path, one-stroke plotter infill, pixel order for dithering or sorting | Hilbert order n+1 = four copies of order n (lower-left transposed, lower-right anti-transposed); Peano = nine mirrored copies in a 3x3 serpentine; Z-order = interleave the bits of x and y | Hilbert order 6-8 (64-256 cells a side); Peano order 3-5; Gosper flowsnake A -> A-B--B+A++AA+B-, B -> +A-BB--B-A++A+B at 60 degrees, order 4 (2401 steps); error diffusion along the Hilbert order for a dither with no row streaks | `space_filling_curves.py` |
| hyperbolic tiling, Escher Circle Limit look, {p,q} in a disc | fold each pixel into one triangle by reflections: two straight mirrors (angles 0 and pi/p) and one geodesic circle orthogonal to the unit circle; count the reflections for colour | p, q with (p-2)(q-2) > 4, Mobius pan | `hyperbolic_tiling.py` |
| photomosaic, picture made of pictures | signature per tile and per cell (k x k mean colours), cost = squared distance, then nearest (repeats), greedy or optimal no-repeat assignment, then shift-and-scale colour fix | k (1 = mean colour, 3 keeps shape), pool size vs cell count, correction 0.3-0.7 | `photomosaic.py` |
| brain coral, folded lines | differential growth | R > maxEdge, growth rate, speed clamp | `differential_growth.py` |
| trees, veins, roots | space colonization | attract ~9x seg, kill ~1.8x seg, attractor shape | `space_colonization.py` |
| fern, Sierpinski, self-similar shapes; fractal flames (Electric Sheep / Apophysis look) | IFS chaos game: pick map i with probability p_i, apply, plot, drop the first 20 points; flame = affine, then weighted variations, colour c = (c + c_i) / 2, histogram with log display | p_i from abs(det); 1-3M points per 300 px; flames: 3 maps, 2 variations each, search seeds and keep 12-55% coverage | `ifs_flames.py` |
| colourful pictures of complex functions (zeros, poles, phase portraits) | domain colouring: hue = arg f(z), lightness = (2/pi) atan abs(f(z)); add bands every doubling of abs(f) and every 1/n turn of arg | HSL from the page, or an OKLab hue circle to avoid bright streaks; view width 3-6 | `domain_coloring.py` |
| Mandelbrot / Julia / Burning Ship / Newton fractal images | escape-time: iterate z -> z^2 + c per pixel until abs(z) > bailout; colour by the smooth count n + 1 - log2(log abs(z)), darken by the distance estimate 2 abs(z) log abs(z) / abs(dz); Newton: colour by the root reached | bailout 2^16 for smooth colour, max_iter 200-1000, 2x supersampling; skip the main cardioid and period-2 bulb | `escape_time.py` |
| silky abstract forms | Clifford / De Jong attractors | (a,b,c,d) sets, 10^7 points, log tone map | `strange_attractor.py` |
| Henon banana, standard-map phase portraits (KAM curves, islands, chaotic sea) | iterate x' = 1 - a x^2 + y, y' = b x over thousands of parallel starts and splat; for the standard map p' = p + K sin x, x' = x + p' (mod 2 pi) give each of ~160 random orbits its own colour | Henon a 1.4, b 0.3, drop 200 steps, low-percentile tone map; standard map K = 0.9716 (last golden curve), K = 2 for a chaotic sea with islands | `chaotic_maps.py` |
| Ikeda spiral attractor, its period-doubling diagram, Lyapunov (shrimp) planes | iterate z' = 1 + u z exp(i (0.4 - 6/(1 + abs(z)^2))) from thousands of starts and splat; for the cascade fix u_y = 0.6 and sweep u_x; colour a (u_x, u_y) grid by the largest exponent | `ikeda.py` |
| Halvorsen's three-armed knot, the Aizawa (Langford) apple-core | RK4 on x' = -a x - 4y - 4z - y^2 (cycled) with a = 1.4, viewed down (1, 1, 1); Aizawa with a .95 b .7 c .6 d 3.5 e .25 f .1 from (0.1, 0, 0), side and top views; a = 0.8 gives a torus | `aizawa_halvorsen.py` |
| other chaotic flows: Roessler band, Thomas' symmetric knot, period-doubling diagrams | integrate x' = -y - z, y' = x + a y, z' = b + z (x - c) or x' = sin y - b x (and cyclic) with RK4 over thousands of starts, splat a projection; sweep c with one trajectory per column and plot the x maxima | Roessler a = b = 0.2, c = 5.7, dt 0.02; sweep a = b = 0.1, c 2-18; Thomas b 0.18-0.21 (dt 0.05), b = 0 for an endless walk | `chaotic_flows.py` |
| Indra's pearls, Kleinian / Schottky limit sets, nested circle fractals | pair 2g disjoint circles with Moebius maps (outside of one onto inside of its partner) and depth-first search the reduced words, drawing each disc once it is smaller than eps | four circles of radius 0.68-0.705 at +-1, +-i; kissing pair a = [[sqrt2, 1], [1, sqrt2]], b = [[sqrt2, i], [-i, sqrt2]] (trace of abAB = -2); eps 0.002-0.006 | `schottky.py` |
| Droste effect, picture-in-picture zoom, Escher 'Print Gallery' spiral | make a picture with picture(s z) = picture(z), then pull each output pixel back: w = log z, w_in = w (ln s + 2 pi i)/(2 pi i), colour = picture(exp(w_in)) | s = 4 for visible nesting (repeats every zoom 3.75, turn 16.7 deg), s = 256 like Escher (22.58, 157.6 deg); supersample 2x | `droste.py` |
| pictures from number sequences (Recaman arcs, Thue-Morse, Collatz / 3n + 1 'seaweed') | compute the sequence exactly (ints, bytearray membership, memoised stopping times), then map it: jumps to semicircles alternating above and below, bits to turtle moves, orbits traced back from 1 with a bend per parity | Thue-Morse 0 = step, 1 = turn 60 degrees gives the Koch curve; coral bends +0.13 even / -0.26 odd rad; log-accumulate overlapping orbits | `integer_sequences.py` |
| rings of touching circles, Steiner chains, arbelos chains, 'inverted' tilings | circle inversion p -> c + k^2 (p - c)/|p - c|^2: build the easy symmetric picture (equal circles in a ring, circles stacked between parallel lines) and invert every circle with the closed-form image | ring ratio (1 + sin(pi m/n))/(1 - sin(pi m/n)), inversion centre inside the inner circle, pull pixels back through the map for raster art | `circle_inversion.py` |
| Lorenz butterfly, chaotic flows, 'butterfly effect' visuals | integrate dx = sigma (y - x), dy = x (rho - z) - y, dz = x y - beta z with RK4, drop ~3 s of transient, splat many parallel trajectories into an x-z histogram | sigma 10, rho 28, beta 8/3, dt 0.005-0.01, 3000 starts x 1500 steps, percentile tone map; rho 20..240 for a sweep | `lorenz.py` |
| flocks, swarms, trails | particles + Reynolds steering / boids | weights sep 1.6 / ali 1 / coh 0.9, radii | `boids.py` |
| veins, slime-mould meshes, networks between points | Physarum agents on a diffusing trail map (Jones) | SA 30, RA 45, SO 9, deposit 5, decay 0.1, agent density, food weight | `physarum.py` |
| 3D branching, towers, recursive structures | EisenScript-style rule grammar (Structure Synth) | rule weights, per-step scale 0.98-0.995, maxdepth, minsize | `eisenscript.py` + `examples/eisenscript/*.es` |

## Core patterns
- **Seeded everything**; expose `--seed`; render a seed sweep before tuning by hand.
- **Vectorise in numpy** (all agents/cells at once); use a uniform-grid spatial hash for neighbour
  queries (see `differential_growth.py`, `poisson_halftone.py`) instead of O(n^2) above ~2k items.
- **Supersample** 2x and downscale with `Image.LANCZOS` for anti-aliased Pillow drawing.
- **Histogram + log tone-map** for anything with millions of points (attractors, particle density).
- **Incremental updates** (space colonization nearest nodes, occupancy grids for flow lines).
- **Pipe model** (`width ~ sqrt(#descendants)`) for any branching structure.
- **Union-find colouring**: one colour per continuous strand/component (Truchet, WFC).

## Gotchas (all hit while building the examples)
- Marbling: render rasters by pulling pixels back (exact, every inverse is closed form); for vectors push the drops'
  circles forward and subdivide in the circle's own angle wherever an image edge grows long: combing stretches
  outlines (2.2x after 12 tines) and 64 fixed points leave 38 px chords across the zigzags. Every map keeps area,
  so a pattern never loses paint, only moves it off the canvas.
- Gray-Scott with dt = 1 blew up to NaN when B was seeded at 1.0 on top of noise; seed (A,B)=(0.5,0.25).
- DLA with thousands of simultaneous walkers fills the core solid; scale walker count with radius.
- Differential growth explodes without a per-step move clamp; repulsion radius must exceed max edge.
- Boids with only soft walls pile into an edge; a weak leash toward the centre keeps them framed.
- Cyclic CA with a Moore neighbourhood stays turbulent; von Neumann + ~1000 steps gives spirals.
- Lloyd relaxation erases density bias unless the centroids are density-weighted.
- Plain Lloyd/Voronoi/WFC colour per cell or tile looks like confetti; colour by region or component.
- Physarum agents that skip a blocked move still deposit in naive code; the model deposits only on a
  successful move, and one agent per cell. Measure the network against the same agents with their sensors
  ignored: a walk alone already concentrates the trail (19% of it in the top 10% of cells here).
- Lenia creatures live in a narrow (mu, sigma, T) band: the glider here dies at mu 0.17 or sigma 0.013,
  fills the world at mu 0.11 or sigma 0.025, and dies at T 40 although it lives from T 5 to 35. Isolated
  noisy squares die too; smooth blobs found by a seed search (`lenia.py --search`) grow into the glider.
- Droplet erosion on raw fBm mostly smooths (any blur also fills pits); the sign that it carves is flow
  gathering into channels: Gini of D8 flow accumulation 0.615 -> 0.825 here, above blurs (0.73-0.76) that
  fill as many pits. With ttl 32 most eroded sediment is still carried when a droplet dies (1306 of 1426
  moved here), so keep a ledger if you need mass to balance. Batch droplets in numpy (`np.add.at`);
  1000 at once moves 437 vs 440 one at a time, same pattern (rank correlation 0.85).
- Particle life with pure repulsion (M = -1) only spreads evenly when sparse (Clark-Evans 1.48 at 100
  particles, rmax 0.1); at 500 it collapses into tight clumps (0.42), because the force is zero at beta.
  An asymmetric M gives the world net momentum (1.24 after 200 steps vs 1e-17 when symmetric), so the
  whole thing drifts; that is the point of the model, not a bug. O(n^2) forces are fine to ~2000.
- Chladni: don't threshold |u| to draw the lines (uneven width, blobs where the amplitude is low
  everywhere); let grains walk with step ~ |u| and they find the lines: mean |u| at the grains 0.298 ->
  0.025 in 150 steps. Low-amplitude areas that are not lines (disc centre for n >= 1, near the rim) also
  collect grains slowly, as in real plates. (n, m) = (m, n) up to sign, and n = m is blank.
- Fourier epicycles: use the signed frequency (k - N for k > N/2). With k = 0..N-1 the arms still hit
  every sample but whirl in between (0.297 vs 0.006 off a unit star at the midpoints). Resample the
  mouse path by arc length first: with 16 arms the bunched raw samples miss the drawn line by 0.048 vs
  0.026, and the pen's speed varies 3.4x vs 1.2x. Corners ring at 8.9% of the jump however many arms you
  keep (Gibbs); Lanczos sigma factors bring it to ~2%. Separate x and y DFTs need twice the arms.
- Superformula: keep the abs() (60% of samples NaN without it at n2 = 0.5). r repeats every 2pi/m
  only when n2 = n3 and a = b; with n2 != n3 the period is 4pi/m, so m = 6 looks 3-fold and m = 5
  doesn't close until phi = 4pi (m = 7/6: 12pi vs 24pi). For sharp polygons (n in the thousands)
  compute in log space: at n = 4000 the direct form gave 988 infinite samples at the corners.
- Harmonograph: stop drawing once the largest A exp(-d t) is under half a pixel (t = ln(2A)/d);
  with A = 390 px and d = 0.001 that is t = 6659, so running to t = 100000 wastes 93% of the points.
  Detuning by delta turns a 1:1 figure from line to ellipse and back every pi/delta. A real pendulum
  swinging 30 degrees runs 1.7% slow, so built machines drift off exact ratios as the swing dies.
- String art: model overlap as min(1, c + alpha) on a canvas where one thread is one sub-pixel; a
  plain least-squares fit asks for 48% of threads outside [0, 1]. Score chords by error, not by
  darkness: the 'darkest line' shortcut has no stopping rule and on a pale image runs from RMS 0.115
  at 12 chords to 0.682 at 400, while the error-driven greedy stops by itself.
- Islamic star patterns (Hankin): pair rays inside each tile, and join strands only straight through
  contact points; a patch-edge midpoint has no tile across, so stop there or every strand U-turns into
  one (600 segments became 1 strand before the fix, 58 after). With greedy pairing on regular tiles no
  lines cross inside a tile, so interlacing only alternates at the edge X's. A theta ramp works on 4.8.8
  but leaves 10 rays unpaired on plain squares.
- Abelian sandpiles: don't topple one cell at a time in Python (2^16 grains is ~10^7 topplings); topple
  every cell floor(h/4) times per numpy round, which the abelian property makes exact. The identity is
  not the all-zero grid: zero is not even recurrent. Size the grid so nothing reaches the edge, or the
  one-cell pile loses grains and stops being symmetric; a one-cell pile packs about 2.2 grains per cell
  (2.12 at 2^12, 2.24 at 2^16, our measurement) while a randomly driven pile settles near 2.1.
- Penrose pentagrid: keep sum(gamma_j) = 0. Any other sum still gives a gap-free rhomb tiling, so it
  looks right, but it breaks the matching rules: we counted 11 to 13 kinds of vertex instead of the
  seven a Penrose tiling has, and the vertex index sum K_j takes 5 values instead of 4. Compare vertex
  sets with a distance tolerance, not rounded tuples, or rotation checks fail on float noise.
- Dragon curve: build it from the paperfolding rule with numpy, not an L-system string (order 16 is
  65535 turns in one line). It touches itself at corners, so draw with square caps or a gap of under
  half a step, or it looks like it crosses. The area inside the order-n curve approaches half the
  square on its end-to-end line only slowly (0.436 at n = 16); inside + boundary/4 is 0.4997.
- Space-filling curves: Z-order is easy (bit interleaving) but half its steps are jumps, up to the full
  grid width; use it for tiles and lookups, not for a pen path. Sliding windows of 64 Hilbert cells
  cover a box 1.46x their size against 2.79x for Z-order. Both orders keep every aligned 2^k block as one
  run, which is why error diffusion along the Hilbert path keeps each 8x8 block within one grey pixel
  (row-major order: 3.2). The Gosper curve turns 19.1 degrees per order, so rotate it back before framing.
- Marching squares: put the ends where the field crosses the level (linear interpolation), not at edge
  midpoints; on a radius-13 circle that is 0.008 cells off against 0.5, and the length error drops from
  5% to 0.03% (our measurement). Pad the field with a below-level border or loops at the frame stay
  open. The corner-average rule for saddle cells guessed the true centre in 65% of terrain saddles,
  better than always taking the centre as above (48%) or below (52%); refine the grid if saddles matter.
- Langton's ant: frame the drawing by its coloured cells, not the grid; the RL highway leaves the blob
  at 2 cells diagonally per 104 steps, so a long run needs a grid about 2 x steps / 104 wide or it stops
  at the edge (the example raises rather than wrapping). Random turmite tables mostly draw nothing, a
  dot or a straight line (41 of 46 here), so search many tables and keep those with a 2D footprint.
- Maurer roses take d in degrees: reduce k d mod 360 in integers before converting, or equal angles
  give slightly different points. A d that shares a factor with 360 visits only 360 / gcd(d, 360)
  angles (d = 36 with n = 5 collapses to the origin), so pick d coprime to 360 for dense figures.
  (n, 360 - d) is the mirror image of (n, d). Times tables: chords j -> m j mod N envelope a curve with
  m - 1 cusps; drop the chords with m j = j mod N, they have zero length.
- Mirror curves: a mirror only joins when the two strands at that crossing belong to different curves;
  at a self-crossing it keeps the count or splits the curve, so place mirrors one at a time and re-trace.
  For a symmetric one-line kolam use an odd n x n grid and mirrors in orbits of the 4 quarter turns;
  even grids stopped at 2 lines and full 8-fold (mirror) symmetry never went below n lines (our
  measurement). For the knot look, over/under is fixed by edge type (horizontal edge: the strand going
  up-right is over), which alternates along every curve.
- IFS: choose map probabilities from abs(det) of each linear part (with a small floor for flattening maps);
  equal probabilities on the Barnsley fern stayed inside the fern but covered only 47% of its cells after
  1M points (our measurement). Fractal flames: most random flames collapse to dots or smears, so search
  seeds and keep those with moderate coverage; restart walkers that hit inf or nan. Use the paper's
  theta = atan2(x, y) (from the y axis) or the variations come out rotated.
- Escape-time fractals: the smooth count needs a large bailout (2^16); with 2 the bands still show. Thin
  filaments vanish at pixel size, so shade the outside by the distance estimate and not by the count alone.
  The cardioid and bulb tests plus a periodicity check cut the work for a full view to about 5% of plain
  iteration (our measurement). Double precision runs out near a view width of 1e-13. Draw the Burning
  Ship with y flipped, or the ship is upside down.
- Apollonian gaskets: solve Descartes' theorem with square roots only for the first four circles, then use
  the swap k' = 2(k1 + k2 + k3) - k (same for w = k z): no sign choices and no drift, and integer roots stay
  exact. The complex root's sign need not match the curvature root's sign, so pick it by testing
  tangency. Recurse only from the newest circle of each quadruple, or circles repeat. A dual circle can be
  a line (three collinear tangency points), so inversion code needs a reflection case or another quadruple.
- Guilloché: use integer frequencies so every line closes after one turn (a wheel at p/q closes after q
  turns); the rotational symmetry is the gcd of all frequencies (lathe: gcd of n_k - n_1). Too many curves
  per band fill it solid at screen size: 8-16 curves per band at 230 px. Stepped passes keep
  step - 2A|sin(dphase/2)| apart, so they cross (basket weave) once that goes negative.
- Phyllotaxis: use the exact golden angle pi (3 - sqrt 5), not 137.5: 137.5 already shows faint spokes
  (nearest-neighbour spread 0.127 vs 0.015) and 137.3 / 137.6 make clear spokes (our measurement). Any
  rational turn (144 deg = 2/5) collapses into spokes whose points crowd together. The visible spiral
  counts depend on radius, so colour by k mod one Fibonacci number to show one family.
- Wang tiles: give every (north, west) pair two tiles or the scanline fill has no choice and repeats.
  Diamond textures are seamless across tile edges but show seams on the diagonals (6.8x the usual step,
  our measurement); feather those or quilt them. For blob autotiles, clear a corner bit unless both of
  its edge bits are set, or you get 256 cases instead of 47.
- Moiré: multiply transmittances (a black line on either layer stays black); an average of two sinusoids
  is linear and shows no beat after blurring. Fringes from a small pitch difference move p_m / p_r times
  faster than the top layer (15x for 8 vs 8.53 px), so animate the top layer slowly. Two ring sets give
  hyperbolic fringes (r1 - r2 constant), not circles.
- Random walks: draw Levy step lengths by inverting the tail, u_min (1 - U)^(-1/alpha); a few jumps
  dominate, so fit the view to the whole path, not to its first part. For Wilson mazes keep only the last
  exit from each cell while walking (that is the loop erasure) instead of storing the walk.
- Self-avoiding walks: a walk that steps to a random free neighbour is not a uniform SAW (it favours
  bends and is trapped after about 70 steps); for long uniform walks use the pivot algorithm, let the pivot
  be any site including the first (otherwise the first step never changes), and thin the chain before
  counting, since neighbouring states are correlated (chi-square 248 unthinned vs 82 every 5th state).
- Wallpaper groups: write the operations in lattice coordinates (integer matrices, fractional shifts)
  and reduce shifts mod 1 when closing the group, or the group never closes. cm and cmm are easiest as a
  rectangular lattice plus the centring step (1/2, 1/2). p3m1 and p31m differ only in where the mirrors
  lie: test whether every 3-fold centre sits on a mirror rather than trusting a hand-written matrix.
- Domain colouring: replace inf and nan from poles before colouring (they go white), and supersample
  near poles. HSL at full saturation shows yellow, cyan and magenta streaks (luminance 0.07 to 0.93 round
  the wheel); a fixed-lightness OKLab circle stays within 0.14 to 0.17 (our measurement).
- Tubes along curves: Frenet frames flip and twist (16 mrad per step vs 0.6 mrad for a rotation-minimising
  frame on a (3, 7) knot, our measurement); use double reflection and spread the closing angle over a
  closed loop or the tube shows a seam. A non-coprime (p, q) curve retraces one loop; build the gcd loops.
- Box counting: boxes no bigger than the drawing's pixels measure the pixels (slope near 1), and a grid not
  aligned with the fractal's own lattice biases the fit (Minkowski sausage 1.47 vs 1.50 aligned). Fit only
  between a few times the finest feature and a few tens of boxes across.
- Isometric: both the 2:1 and the true isometric view send the direction (1, 1, 1) to a single point, so
  voxel (x, y, z) and (x + 1, y + 1, z + 1) overlap exactly; sort by x + y + z so the nearer one wins. Polygon
  fills and a ray cast differ only on edge pixels (5% of covered pixels in the test scene).
- Prime spirals: an even-sized grid around a centre cell is lopsided by one row; clip x and y separately
  (x in -h .. size - h - 1, y in h - size + 1 .. h). To show that the lines are real, compare each diagonal's
  prime count with its expected sum of 2 / ln n, not raw counts, since density falls with distance.
- Lissajous knots: when painting a depth-sorted line with a dark rim (to show over-passes), repaint each
  segment's neighbours after drawing its rim, or the rims chew the line into dots. Computing the Alexander
  polynomial numerically at one t is not enough: evaluate the matrix determinant exactly at several integers
  (Bareiss) and interpolate, then strip the unit factor +-t^k.
- Evolved expressions: guard every function (divide by abs(b) + 0.1, clip, replace nan) or one bad child
  breaks a whole generation; map values with a soft curve (0.5 + 0.5 tanh 0.7 v) or most images saturate
  to flat primaries. When paths go stale after an earlier mutation in the same pass, skip them.
- Chaotic maps: the Henon attractor is thin strands; a 99.5th-percentile tone map leaves them almost
  invisible, the 80th with gamma 0.4 shows them. Standard-map momentum must stay unwrapped when you
  measure diffusion or invariant curves, and wrapped only for drawing.
- Halvorsen vs Aizawa: Halvorsen's divergence is the constant -3a, so its exponents always sum to -3a; Aizawa's
  divergence changes along the orbit, so compare the sum with the time-averaged trace. View Halvorsen down the
  (1, 1, 1) axis to see the three-fold symmetry. Aizawa turns at a fixed rate d about the z axis (theta' = d),
  but the f z x^3 term breaks rotational symmetry, so don't draw it as a surface of revolution.
- Ikeda map: use phi = 6 (Wikipedia's code). The arXiv shrimp paper prints 0.6, which gives no cascade at all,
  and its Table 1 skips the 4 -> 8 doubling at u_x = 0.654509, so its delta estimates 3.22 and 26.07 are
  artefacts; with the missing point the ratios run 3.93, 4.54, 4.70, 4.66 toward 4.669.
- Chaotic flows: Wikipedia's Roessler c values (one point at c = 4, period six at c = 12.8) hold for
  a = b = 0.1, not for the a = b = 0.2 of the butterfly-like band (c = 4 there is not period one).
  Count Poincare points by clustering maxima (gap > 0.05), not by rounding, which splits clusters.
- Schottky: the image of a disc under a Moebius map is a disc only while the pole -delta/gamma stays
  outside it; with the pairing maps here it always does. Separated circles give a sparse dust (356 discs
  at radius 0.703), so draw the first two levels of circles faintly under it; kissing circles fill a curve.
- Droste: with a photo as the source, reduce Re(w_in) into one zoom band [0, ln s) before sampling,
  or build the source procedurally from frac(log_s r) as here; a twist of the wrong size leaves a seam
  along the negative real axis (jump 1.36 with 0.9 of a turn), the right one leaves none.
- Integer sequences: a turtle that adds its turn angle to a float heading drifts (the Thue-Morse Koch
  curve was off by 1.4e-4 after 4^9 symbols); count turns as an integer and recompute the heading.
- Circle inversion: the image of a circle is a circle, but its centre is NOT the image of the old centre;
  use centre c + s (o - c), radius |s| rho with s = k^2/(|o - c|^2 - rho^2). Inverting the ring with the
  centre inside the inner circle swaps the roles: the inner circle becomes the big outer one.
- Lorenz: a log tone map of the x-z histogram looked flat (the lobes are dense everywhere); scaling by the
  99.5th percentile with gamma 0.45 shows the spiral sheets. RK4 error order measured from (1, 1, 20) came out
  4.6-4.8 because that start is still on the transient; from a point on the attractor it is 4.03.
- Hitomezashi: the region count per cell only approaches (pi^2 - 9)/12 = 0.0725 on big patterns (0.087 at
  60 x 60, 0.0738 at 400 x 400) because the border splits regions; colour regions by stitch parity rather than
  flood-filling, it never conflicts.
- Percolation: measure a threshold per grid (binary search the p at which it first spans) and take the
  median; finite grids give a spread (0.52 to 0.69 at 64 x 64). Fitted exponents come out low on small
  grids (cluster sizes tau 1.90 vs 2.055) because edges cut clusters.
- Rosettes and kaleidoscopes: a mirror angle that does not divide 180 degrees gives overlapping images
  (50 degrees: 36 images, not 7), and a mirror triangle whose angles are not all 180/k folds points
  differently depending on the order of reflections; pick angles from 180/n.
- Weaving: a twill on a cloth whose width is not a multiple of a + b wraps wrongly in a cyclic test; use
  whole repeats. Seen from the back, a cloth is mirrored left-right and warp and weft swap sides (invert
  the drawdown), which turns a Z twill into an S twill. There is no regular satin on 4 or 6 shafts.
- Frieze groups: with the origin fixed, spinning sidle (p2mg) does not contain spinning hop (p2) as an
  operation set: its half-turns sit a quarter period from the mirrors. Compare groups up to a shift, and
  test symmetry on exact pixel-centre rasters, since anti-aliased drawing breaks mirror equality.
- Hyperbolic tilings: {p,q} needs (p-2)(q-2) > 4 ({4,4}, {6,3} are flat, {5,3} is spherical). Build tiles per pixel by folding into the fundamental triangle, not by drawing polygons outward: the tile count grows exponentially (each {7,3} layer is about 2.6x the last). Anti-alias edges by the distance to the mirror times the conformal factor (1-|z|^2)/2, or the rim turns to noise. Colour by the fold's inversion count is decorative, not a proper tile colouring: one tile can show two colours.
- Photomosaics: mean-colour nearest matching collapses onto a few tiles (394 of 432 cells were repeats in the self-test), giving flat bands; forbid repeats and solve the assignment (Hungarian), not greedy, which cost 36% more here. A no-repeat mosaic needs more tiles than cells, and a pool whose colours miss the target's needs colour correction; full correction turns every tile into a tinted copy, so stop around 0.5-0.7.
- Noise ranges differ between libraries ([0,1] in p5 `noise()`, ~[-1,1] here); check before mapping.
- Chimeras depend on the start: the text we fetched gives the start as 6 r exp(-30 x^2), and from that our ring
  locks completely; the usual 6 r exp(-0.76 x^2) gives the chimera (73 of 256 locked). Global coupling (A 0)
  from the same start locks every oscillator. The locked arc turns slower than full sync (|Omega| 0.73 vs
  sin(alpha) 0.98). Use the cosine kernel's three sums, not the N^2 loop (identical to 3e-16).
- Eden roughness needs averaging: one run's width on a strip jumps around (3.1 -> 5.2 -> 3.7 between t 20 and
  100), and narrow strips saturate early (L 256 gives beta 0.19-0.28), so measure beta as the rms over several runs
  on a wide strip (L 1024, 8 runs: 0.317). Small-strip saturation gave alpha 0.37, not 1/2, at L 16-64. On a
  square lattice a 30000-cell cluster shows no clear axis/diagonal bias (mean 1.008, scatter 0.025 between runs).
  For off-lattice edge heights use angular bins about two discs wide, or empty bins read as radius 0.
- Pulse-coupled fireflies: the curvature does all the work. With a linear rise two flies keep their gap forever,
  and a concave-up rise (b -3) drives a near-synchronous pair to the 0.54 antiphase point; only concave down (b > 0)
  synchronises, escaping the repelling fixed point by e^(2 b eps) per round trip. Scale each flash to eps/(N-1):
  with a fixed eps per flash, 100 flies at eps 0.05 all fire in the first avalanche. Simulate by events (the next
  flash is 1 - max phase away), not fixed steps, which make every flash late by up to a step.
- Kuramoto: use the order-parameter form, never the double loop (identical to 9e-16, O(N) instead of O(N^2)).
  Random Lorentzian frequencies give huge outliers (|omega| in the hundreds at N 4000) that force tiny steps; use
  quantile frequencies gamma tan(pi((i - 1/2)/N - 1/2)) or clip them. Below K_c the coherence never reaches 0
  (r 0.05 at N 500, 0.017 at N 8000), so don't read 'r > 0' as sync. Neighbour-only coupling on a lattice gives
  smooth local phase (0.987) with almost no global order (r 0.14): waves and defects, not a single beat.
- Doo-Sabin weights: the often-quoted (3 + 2 cos(2pi(i-j)/n))/(4n) sums to only 3/4 across a face if you also use
  it for the face's own corner; that corner needs (n + 5)/(4n) (= 1/4 + 5/(4n)) or the surface drifts toward the
  origin. Non-quad faces never go away: a pentagonal prism keeps its 12 non-quads at every step, each shrinking
  by exactly 1/2 (the face map's eigenvalues are 1, 1/2, 1/2 and 1/4 for every n). It shrinks less than the other
  schemes: a cube with corners at 1.73 ends at radius 1.00-1.16 after 5 steps.
- Cornoid: the shoelace (3 pi/2 a^2) counts the two loops twice because their winding number is 2; with the region outside the loops at 4a^2, one loop is exactly (shoelace - 4a^2)/4 = (3 pi - 8) a^2/8. An elliptic integral with imaginary modulus k = sqrt(2) i is just k^2 = -2 in the integrand.
- Atriphtaloid: at the boundary 4a^3 = 27b the oval is a single isolated point (at (1, 0) for a = 1.5, b = 0.5), which a sampled explicit branch misses entirely; exclude that case from extent checks and test it with the gradient and a sign ring.
- Origami axiom 6: parametrize by the image Q of p1 on l1 (the fold is the bisector of p1 and Q) and scan one scalar for p2's image landing on l2; vectorize that scan, since a Python loop over 20k samples per setup is far too slow for batches, and skip sign changes at poles (huge values on both sides).
- Lill's method: turn the launch direction the same way the coefficient path turns (counterclockwise for the standard figure); then the miss measured along the last segment is exactly p(-tan theta), so root finding is a 1D sign scan over theta in (-pi/2, pi/2).
- Beloch fold: counting the sign changes of (reflected y - target) on a grid double-counts a root that lands exactly on a sample (an integer root on a 1e-5 grid does); offset the grid by an irrational amount.
- Ophiuride: MathWorld's curvature kappa(t) leaves t undefined; it is the polar angle theta of r = (b sin theta - a cos theta) tan theta, sign included.
- Besace: in the parametrization x = a cos t + b sin t, y = -x sin t the width is always twice the height (2 sqrt(a^2 + b^2) by sqrt(a^2 + b^2)), so to fit a shape of another aspect, such as a logo, scale y separately; a and b only shape the curve.
- Talbot's curve: MathWorld's length 4bK(e) is the signed integral of the speed, so once cusps appear (e^2 > 1/2) it undercounts the real length (4.56 vs 6.23 at b/a = 0.55). Its curvature formula flips sign at the cusps, and its tangential angle is the normal's.
- Cayley's sextic: r^n = c^n cos(n theta) with fractional n depends on which turn theta is on, so when you fit a traced curve to it, try theta + 2 pi k for several k; the pedal about the pole sends n to n/(n + 1).
- Scarabaeus: the shoelace of a polar curve equals (1/2) integral r^2 d theta, winding included, so it cannot show overlaps; compute winding numbers on a grid (sum of wrapped angle steps) to get the union's area. That grid costs about 15 s at 320 x 320 with 1200 vertices per curve.
- Durer's conchoid: the acnode (a < b) is on the quartic but no real t reaches it, so test it through the quartic's Hessian, not by tracing; check asymptotes with a tolerance on | |y| - a/sqrt2 |, since the branches approach from both sides.
- Trident: count x-axis crossings on each side of x = 0 separately, or the pole's sign jump counts as a root. Check y - (ax^2 + bx + c) = d/x at moderate x (up to 1e3); at 1e5 the subtraction loses the digits.
- Serpentine: the stored Wikipedia derivative reads (a - x)(a - x); only (a^2 - x^2) matches the slope. Locate inflections by sign changes on a grid, then evaluate the exact roots x = 0, +-sqrt3 a before testing collinearity.
- Bicorn: compare a printed signed curvature on both arcs; MathWorld's sec t factor flips the sign for |t| > pi/2. Use fourth-order central differences (h = 1e-4 and 1e-3) to check curvature to 1e-7, and subsample a 2-million-point curve before matplotlib's fill.
- Devil's curve: the bounded lobes are the directions with tan^2 t > b^2/a^2 (for |a| < |b|); the other positive-r^2 directions belong to the unbounded branches that run out near 45 deg, so pick the lobe range explicitly before integrating r^2/2.
- Bifolium: in the circle-and-tangent construction each side of Q (PQ = +OQ or -OQ) traces one leaf; a = 4d, where d is the circle's diameter, not its radius.
- Quadrifolium: a tan(theta/2) parametrization on a uniform s grid leaves a gap near theta = pi; sample s = sinh(u) to reach large |s|. The origin is a fourfold point: the leading term a^2 (x^2 - y^2)^2 is order 4, not 2.
- Bullet nose: when counting sign changes of y'' on a grid that contains x = 0 exactly, drop the zero samples first, or one inflection counts twice. The stored Wikipedia copy writes the branches as f(x/(2a)) +- 2b; only the product +-2b f(x/(2a)) fits.
- Quartic zoo: Newton on (F, F_x, F_y) = 0 converges only linearly at a triple point, so deduplicate singular points with a loose radius (1e-2) and accept the location to about 1e-3. To sample an implicit curve for a fit, take every sign change on each vertical line, not only the first.
- Kappa curve: test a printed curvature formula against the curve itself, not just at one angle; Wikipedia's kappa(theta) for r = a tan(theta) only fits with sin and cos swapped (theta -> 90 deg - theta). The upper branch is y = x^2/sqrt(a^2 - x^2), not a x/sqrt(a^2 - x^2).
- Piriform: the cusp sits at t = 3 pi/2 where the speed is zero, so leave a band around it out of any curvature comparison; the shoelace over t in [0, 2 pi) passes through it without trouble.
- Trifolium: with Kepler's folium written as (x^2 + y^2)(y^2 + x(x + b)) = 4axy^2, b = a gives r = -a cos(3 theta), the trifolium mirrored, not r = a cos(3 theta). An AGM loop on E(m) must run a fixed number of steps; waiting for a - b to reach 1e-16 can spin forever.
- Tschirnhausen cubic: the cubic is the negative pedal of the parabola that opens towards it (y^2 = 4a(a - x) for r = a sec^3(theta/3)); with the mirrored parabola the fit fails. Unwrap the polar angle along the envelope before dividing it by 3.
- Quadratrix: intersect the two moving lines step by step instead of starting from the closed form; stop just short of arrival, where both lines are the base and the crossing is undefined, and get the endpoint as a limit. Close the area polygon with O alone; adding (0, a) again folds it over.
- Kampyle: the parametric form (a sec t, a tan t sec t) gives only the right branch; get the left one by mirroring. When testing a converging series against the exact value, stop asking for a smaller error once both are at rounding level (about 1e-15), where the error wobbles.
- Semicubical parabola: for the isochrone, integrate the bead along arc length with d^2 s/dt^2 = g dy/ds rather than using energy conservation, which would make the check circular; with depth y downwards the curve is x = (2/3) sqrt(2g) y^(3/2) / v0 for start speed v0.
- Hippopede: test the origin on the traced torus section, not on a polar plot, which samples too few angles next to the crossing; the quartic vanishes at the origin even when the oval never comes near it (an isolated point).
- Fermat's spiral: the region 'between the branches' over a turn is a figure eight whose two lobes cancel in a signed shoelace; close each turn with its end radius instead. Take tangents from the exact derivative near phi = 0, where np.gradient on a linear grid is off by tenths of a degree.
- Hyperbolic spiral: an inverse-cube orbit falls into the pole and its angular speed grows as 1/r^2, so a fixed RK4 step blows up; scale the step with r^2 and stop at a set radius. For the rolling curve, the pole's height is its distance to the tangent and its offset is minus the radius vector's projection on the tangent.
- Watt's curve: trace both intersection points of the rod circle with the second circle for every crank angle, or half the curve goes missing; a = c always adds the full circle r = b, so remove it before fitting the lemniscate. For a fitted polynomial on tens of thousands of points use svd(..., full_matrices=False).
- Cartesian oval: trace it along rays from P by solving the quadratic (a - s t)^2 = m^2 d2^2 for both signs s, then sort each oval by which equation holds; a free fit of two foci, m and a to an unknown oval slides into the degenerate P = Q, m = -1 solution, so test a known focus pair for an affine relation between the distances instead.
- Limacon: fit every construction with the implicit form (x^2 + y^2 - a x)^2 = b^2 (x^2 + y^2) about a pole on the axis, divided by 1 + rho^4 so the far points don't swamp it; a polar fit needs the pole first. Sample the cusp test on a grid that contains theta = pi exactly, and give the AGM a guard for k = 1 (the cardioid).
- Kaleidocycle: model the ring as revolute joints (link length a, twist 90 deg, offset 0) and check closure with the skew part and the trace of the end rotation; the skew part alone also vanishes for a half turn. Random Newton starts land mostly on folded rings (two hinges at 180 deg); with the same twist sign on every link that is all there is for six, so alternate the sign. Regular tetrahedra jam in the six-ring: test overlaps with separating axes along the whole loop, not at one pose.
- Strophoid: compare points far out on the branches with a relative residual (divide by the size of the terms); the absolute cubic residual reached 1e-5 at |y| = 1e3 although the points were exact. The asymptote area has a 1/sqrt singularity at x = -a: substitute x = -a + a s^2 before the midpoint rule.
- Caustics: get the caustic as the envelope of consecutive reflected rays (line-line intersections) and compare it with a rolled epicycloid; to draw the bright curve as light, splat points at random distances along each ray, because evenly spaced samples make a moire. A source on the rim gives a cardioid whose cusp is R/3 from the centre on the far side, not at the source.
- Folium: as t -> +-inf the parametrisation returns to the origin, and the wings run off to infinity as t -> -1, so test the asymptote at the samples nearest t = -1, not at the ends of the t range. Fit an unknown stretch coarse-to-fine on a few thousand points; a 15001-step search with lstsq on 400k points ran past five minutes.
- Witch of Agnesi: integrate area and volume with x = 2a tan u and a midpoint rule; the tails fall as 1/x^2, so a cut-off range loses area at 8a^3/X. Signed curvature has weak peaks at x = +-2.233a besides the vertex, so testing that the vertex is the curve's only curvature extremum fails; test that it holds the largest |curvature|. A Cauchy sample's running mean never settles (it still wandered 1.5 over the last 500k of 1M draws): use the median.
- Deltoid: simulate the rolling (contact arcs equal on both circles) rather than typing the hypocycloid formula, then measure; the nearest point to the centre comes out at a, not the R/2 = 3a/2 that the page's incircle line reads as. To get the tangent segment, intersect the tangent line with the sampled outline and drop the crossing at the tangency point; skip samples within 1% of a cusp, where the direction is undefined.
- Constant width: build general bodies from a support function s/2 + odd harmonics and reject any with h + h'' <= 0 somewhere; my first body broke that (0.5 - 8(0.05) - 24(0.012) - 48(0.004) < 0), grew swallowtails and measured perimeter 3.38 and width spread 0.036. The square-rotor sweep needs only a third of a turn (threefold symmetry) and a 300x300 grid: 900 angles on a 600 grid took 253 s for the same 98.7%.
- Lemniscate: trace the whole curve with the rational parametrisation at t = tan(u), u in (-pi/2, pi/2); polar r^2 = a^2 cos(2 theta) has a square-root singularity at +-45 deg that spoils both arc length and plotting. The two loops wind in opposite directions, so a shoelace sum over the whole curve gives 0; measure one loop and double it. For a Watt linkage that draws an exact lemniscate use the crossed four-bar with coupler equal to the ground and cranks ground/sqrt 2 (found by fitting; 1.2 and 1.6 leave 0.12 and 0.42 residuals).
- Conchoid and cissoid: when counting how often a branch passes through the pole, count changes of r < 0, not of sign(r); the cusp case d = a touches zero and sign(r) reports two crossings. The pedal of x = y^2/(4c) from its vertex is a cissoid opening away from the parabola with the directrix x = -c as asymptote; integrate the cissoid's area with x = 2a sin^2 w and a midpoint rule so the asymptote itself is never sampled.
- Involute gears: give each tooth a small backlash allowance before testing a mesh by collision; with zero backlash the free window between touching on one side and the other is a single angle and a bisection has nothing to start from. Take the contact point from a parabola fitted to the gap profile, not the closest pair of outline vertices: the error of a vertex pair lies along the tooth surface, which is exactly across the line of action, and gave 0.05 m scatter against 0.008 after the fit. Test only the teeth near the mesh; full outlines make each containment test 100x slower.
- Brachistochrone: time a sampled path with t = 2 L / (v0 + v1) per straight piece (exact for constant acceleration), which stays finite at the release point where v = 0; integrating ds / v directly blows up there. Fit the cycloid by solving (phi - sin phi) / (1 - cos phi) = X / Y for the end angle, then r = Y / (1 - cos phi).
- Catenary: the radius of curvature is the length of the normal from the curve down to the x axis (a cosh^2(x/a)), not the height y; testing rho = y fails by 40% at x = 3 for a = 3.4. For a given length L and span H, solve 2 a sinh(H/(2a)) = L by bisection; for unequal supports use sqrt(L^2 - D^2) in place of L, then find the vertex offset.
- Euler spiral: a raw Fresnel integral at s = 60 is still 0.008 from the limit point; subtract the tail term (sin(s^2)/(2s), -cos(s^2)/(2s)) and it lands within 1e-6. For a road or rail transition, build the path from a curvature profile (0, then 2s, then 1/Rc) and integrate the heading, so curvature stays continuous by construction.
- Spidrons: build each level from line intersections (vertex i to i+2 against vertex i-1 to i+1) and compare points with rounding when testing shared edges; an arm continues into whichever next-level isosceles triangle shares an edge with the current equilateral, which is not always the same index.
- Polyhexes: in axial coordinates a 60-degree turn is (q, r) -> (-r, q + r) and a mirror is (q, r) -> (r, q); normalise each shape by sorting its cells and shifting the first to the origin. Check symmetry classes with the orbit size: 12 / (number of distinct images) is the stabiliser order, and the orbit sizes summed over free shapes must give the fixed count.
- Ammann-Beenker: take the window as the internal shadow of the unit 4-cube centred at the origin; no lattice point lands on its edge, so the patch keeps exact 8-fold symmetry with no tie-breaking. Tile frequencies settle slowly: rhombi per square is 1.35 inside radius 10 and 1.68 inside 11, and only reaches 1.415 near radius 25, so count over a big disc.
- Rep-tiles: count dissections of the scaled shape with an exact-cover search that always fills the smallest uncovered cell; it finds every split of a 36-cell region in well under a second. Store a substitution rule per orientation (keyed by the normalised cell set), then translate it by twice the tile's corner, so every generation is exact integer work.
- Sierpinski curves: walk the arrowhead on integer triangular-lattice coordinates (a, b) for a + b*exp(i pi/3), so self-avoidance and box counts are exact; square boxes on float points undercount the dimension (slope 1.53 instead of 1.585). For the closed Sierpinski curve draw G as sqrt(2) times F, and measure the enclosed share against the convex hull, which is a square turned 45 degrees, not the axis-aligned bounding box.
- Pinwheel tiling: the 1-2-sqrt(5) triangle splits into five copies in exactly two ways on a 1/5 grid; the altitude-plus-midpoints split has only three tiles at the long leg's midpoint and is not the pinwheel. Store tiles as (right-angle corner, long-leg end, short-leg end) and write the split in that frame, so reflected tiles split correctly.
- Rauzy fractal: project with the complex left eigenvector of the substitution matrix (eigenvalue modulus about 0.737); a right eigenvector or the real one sends the staircase off to infinity. Draw it as a raster of millions of points, not a scatter: tiny markers leave a striped, dim image.
- Zeckendorf: index Fibonacci numbers so that F2 = 1 is the smallest part; using both F1 and F2 (two 1s) breaks uniqueness. Fibonacci coding writes the bits low to high and appends a 1, so the code ends in "11", which never occurs inside a Zeckendorf string and needs no separator.
- Kolakoski sequence: store terms as int8 to fit 10^7 in 10 MB, but convert a run length to a Python int before adding it to an index; adding an int8 to the write position overflows at 128 and wrecks the sequence. The last run of a finite prefix may be cut short, so drop it before comparing run lengths with the sequence.
- Calkin-Wilf tree: build levels with integer arrays, not Fractions; 20 levels are a million nodes and take a second this way. Unlike Stern-Brocot it is not a search tree, so to find a fraction use the run lengths of its index in binary, not a left/right comparison.
- Fibonacci word fractal: count k from 1, step before turning, and turn only on a 0 (left on even k, right on odd k); an off-by-one in k mirrors every other turn and the curve folds onto itself. The curve's shape cycles with n mod 3, so compare orders three apart when you look for self-similarity.
- Ford circles: test tangency with Fractions, not floats; two circles touch exactly when |ps - qr| = 1, and floating point turns those touching pairs into tiny overlaps or gaps. Sum phi(q)/q^4 in floating point, not int64, which overflows at q^4 near 1e19.
- Bertrand paradox: "random line" has no single meaning, so state the sampler; for translation- and scale-invariant random lines (Jaynes's straws) sample a uniform angle and offset, or throw over a wide disc, not a square, whose projection is uneven on diagonals and biased our first run to 0.506.
- Buffon's needle: count crossings exactly as floor(y_end / t) - floor(y_start / t) per segment, which also handles curves and long needles; to judge a published pi estimate, compare its error with the run's standard error pi sqrt((1 - p)/(n p)), not with the digits of pi.
- Spherical harmonics: integrate with Gauss-Legendre nodes in cos(theta) and even steps in phi, which makes the Gram matrix exact to round-off; when counting nodal meridians, offset the longitude samples so none lands exactly on a zero of sin(m phi).
- Polyiamonds: remove translation by moving each triangle's cell to the origin in turn and keeping the smallest form; a 60-degree turn swaps up and down triangles, so anchoring on up triangles only fails for shapes with none after the turn.
- Soma cube: when reducing 3D solutions by reflections too, swap the labels of a chiral mirror pair under every reflection, or mirror-image solutions won't match; precompute the 48 symmetries as cell permutations so the reduction is cheap.
- Ames room: build it with the collineation P' = P / (1 + w.P), eye at the origin, not by sliding corners along their rays one by one; the collineation keeps every ray and every wall flat, while sliding corners bends the floor and ceiling. Paint the texture in the original room's coordinates so the peephole view matches.
- Hinged dissection: swing a chain of pieces by composing rotations about each hinge's moved position (rotate the far piece about its own hinge first, then about the nearer hinge); check the result by rasterising the union and its overlap, and check the swing too, because the end shape can be right while the pieces pass through each other on the way.
- Pentomino tiling: count each tiling once by confining a self-symmetric piece (X) to the board's fundamental region, then merge the few found twice because X sits on a centre line by comparing each board with its rotations and reflections; always branch on the exact-cover column with the fewest rows.
- Peyote stitch: sample the source picture at each bead's real, half-bead-shifted centre; a square-grid chart redrawn with the offset smears diagonals. In a tube each new bead goes two columns on, so the pass closes after n / gcd(n, 2) beads: even counts need a step-up every round, odd counts spiral.
- Hexaflexagon: model a fold as reflecting everything past the hinge across it and fold from the far end, so earlier hinge lines stay put; the gluing map's determinant, (-1) to the number of folds between the ends, says whether the closed strip is one-sided. A flat footprint says nothing about layer order or paper passing through paper, so it does not prove a fold is foldable.
- Magic lantern: crossfade a dissolve by light (area of each iris), not by iris diameter, or the screen drops to half brightness mid-change; a chromatrope is the product of two counter-rotating spiral transmissions, so its moving rings come from the radial term and travel at K / Q per radian of turn.
- Shadow play: render the screen as the puppet's transmission scaled by L / (L - d) and blurred by the lamp disc of diameter D d / (L - d); at a fixed shadow size the blur is D (M - 1), so a smaller flame, not a more distant lamp, sharpens a big shadow.
- Pietra dura: keep the 'stone already used' mask in the slab's own frame and rotate it into each search frame; tracked per rotation, two pieces cut at different angles can share the same stone.
- Needlepoint: model each tent variant by its back path, since that sets yarn use, back coverage and skew; keep stitch loads small in a linear spring lattice or the 'skew' comes out at tens of degrees and means nothing.
- Macrame: plan cutting lengths per cord, since a working cord uses several times what a filler does; alternate groups or swap working and filler roles to even them out.
- Smocking: get the stretch limit from a shortest path through the fabric with stitched dots joined, not from a cloth simulation; and average position-based corrections per node (Jacobi), or zero-length stitches blow the cloth up.
- Intarsia: count bobbins as columns (runs linked by overlap row to row), not as connected areas; a background around a motif is one area but two strands.
- Terrazzo: to render a ground floor, slice 3D chips with the grinding plane rather than scattering 2D blobs, so section sizes and the binder skin come out right; and in a periodic cell grid use a whole number of cells, or neighbours across the wrap are never checked and packing overshoots.
- Zentangle-style tiles: start each string past the border, since a hand-bowed border can leave a gap the string never meets and two sections merge; and draw echo lines as distance-transform offsets, not scaled copies, which bunch up in concave sections.
- Repousse: plan blows as non-negative densities (projected gradient) rather than greedy one-at-a-time strikes, which stall or overshoot; and keep the step under 1 / (sum of kernel norms) or it diverges.
- Gold leaf: write the absorbing index as n - ik for the characteristic matrix with exp(+i delta), or the film amplifies light and reflectance goes above 1.
- Cloisonne: merge slivers under about 2 mm^2 into a neighbour before you draw wire, or the dilated wire cuts them into specks that no enamel could fill; and overfill the last firing by the worst cell's deficit, not the mean, or lapping leaves pits.
- Marquetry: give each piece its own grain angle and check it with a structure tensor (grain runs across the dominant gradient); and tilt the bevel the way that shrinks the lower sheet's hole, or the gap grows instead of closing.
- Seal carving: flip the impression, since seal and paper meet face to face; checking the print against the design without the flip passes the wrong way round. Model the paper's backing as how far it bends (window) plus how far it gives (allowance): a rigid table sees one plane for the whole face, felt sees each millimetre on its own.
- Ink wash: splat each bristle bilinearly and give the brush about four bristles per pixel of width; nearest-pixel stamping prints a visible grid wherever the ink isn't blurred afterwards. Let flying white come from paper fibres and a skim threshold that rises with speed and falls with bristle moisture, so it opens up on its own as the brush dries.
- Copperplate: drive the tine spread from how much the pen moves down the page, smoothed over a few samples, and point the tines' axis along the slant; then shades and hairlines fall out of the same skeleton. Find a swelling shade's middle from the centre of its widest band, not argmax, which lands on the first of many equal rows.
- Broad-nib: sweep the nib segment along the skeleton and fill the quad between successive positions; stamping a line at each point leaves gaps on fast curves. Measure a straight stroke's width as swept area / length, which is exact because the segment's end caps have no area.
- Sgraffito: colour comes from the cut depth, so model the coat stack and the tool's section rather than painting lines; a V tool through to the base gives a free outline of every middle coat, t x tan(theta) wide per side.
- Pyrography: char kinetics with a very steep temperature dependence leave every line exactly the width of the tip; lower the activation temperature and the heat loss so the scorch halo around the tip can widen slow strokes, and measure width at a low char threshold (5%), since a half-maximum width stays pinned to the contact disc.
- Anthotype: let each dye bleach only by the light it absorbs, and split the absorbed light among dyes in a mixture by their share of optical density; with that one rule the colour-to-light rules, the glass-filter results and the colour drift of mixtures come out without being set by hand. Compare tone curves by rank, not linear correlation; the curve bends.
- Mokuhanga: register each block to the sheet's own cut edge (L corner plus a straight mark far along the bottom edge), not to the sheet's absolute position; and give the wetted bokashi strip a wetness that tapers at its far side, or the ink piles up against the dry edge and prints a hard line.
- Drypoint: build the burr and groove as one cross-section, wipe it with a grey closing (pad radius) and print it with a second, tighter closing (paper radius); the burr surface must only replace the metal under the ridge, or a max() with a zero ridge array erases the groove, which happened in our first try.
- Monotype: key brush bristles on the distance from the stroke's centre line, not on screen rows, so streaks follow curved strokes; the first version tiled streaks horizontally and wavy strokes came out stair-stepped.
- Gyotaku: a flat-disk morphological closing lets the paper reach the bottom of any hole wider than the disk (the eye socket printed); a paraboloid closing built from flat disks at falling heights bends like paper and bridges deep narrow holes. Ink-film thickness is the tolerance on contact, and a thick film fills the scale gaps.
- Lithography: rank-normalise the stone grain so its heights are uniform; then crayon pressure maps straight onto tone (coverage = pressure). Model each face-to-face transfer as a mirror: direct prints read backwards, offset (two transfers) reads right.
- Tatting: keep stitch counts as the source of truth and derive geometry from them (ring circumference = stitches x stitch width, chain arc length likewise); then a join is a constraint you can solve for, such as the ring size at which neighbouring rings' picots meet (here equal to the centre ring, 36 stitches).
- Chainmail: test links by counting how often one ring crosses the other's disc (odd = linked). When searching a geometry for the largest wire gap, re-check the winner with finer ring sampling and a bigger patch: our first search result shrank from 0.55 to 0.21 under a stricter check.
- Friendship bracelets: track each string by id, not by colour, so you can test that rows only permute strings. To draw a picture, use FB/BF knots with strings alternating two colours: every pair then holds both colours and nothing moves; with F/B knots the swaps bring equal colours together and some cells become impossible.
- Aquatint: measure the bite curve (tone against seconds) on the same ground you will print, then read stage lengths off it; stop out the lightest band first and keep biting the rest, so each band's total time is the cumulative sum. A uniform creep distance under the grains made a step in the curve; giving the grains uneven fusing smoothed it.
- Mezzotint: if ink saturates with pit depth (it should, or a fully rocked plate would not print a flat black), scraping by the target tone directly prints far too dark (mean error 0.43 here). Measure a step wedge of scrape amount against printed tone and invert it, as a printmaker proofs a plate.
- Faraday waves: the subharmonic response shows up as a negative Floquet multiplier (trace of the monodromy matrix below -2), which is a cheap test over a whole (a, q) grid. When checking that a pattern repeats, pick a box where 2 pi is a whole number of pixels, or a periodic pattern looks aperiodic.
- Pythagoras tree: store each square as its base edge and generate a whole level at once (2^n rows); the apex function is the only thing that changes between the standard, isosceles and asymmetric trees. Union area by rasterising is resolution-bound: squares near pixel size are over-counted, so report the depth and resolution with any area figure.
- Brian's Brain: a census on a wrapping or too-small board miscounts, because the speed-of-light ships hit the edge or come back round; we use a zero-padded 120 x 120 board for 50 ticks, so a c ship from the centre stays inside. Patterns that never repeat within 19 ticks (growing rakes and explosions) are reported as such, not forced into a class.
- Wireworld: use a zero-padded neighbour sum, not np.roll; a wrapping board lets an electron run off one edge and come back on a wire that spans the width, which looks like a working diode or a self-sustaining loop. A one-way window must also be checked for leftover heads, because many shapes trap an electron in a little ring that keeps firing.
- Ferrofluid spikes: Swift-Hohenberg only makes hexagonal spikes with the quadratic term (g u^2); without it you get stripes. Work in units of 1/k_c and convert with k_c = sqrt(rho g / sigma). When you test linear growth, compare with the time step's own response, 1/(1 - dt*lambda) per step, not exp(lambda t).
- Tensegrity: the T3 twist is 30 degrees between cable-joined corners and 150 degrees between the two ends of a strut, the same shape in two conventions. Leave all nodes free in the relaxation and check parallel triangles by their normals, not by z, because the settled prism can tilt as a rigid body.
- Stencil bridges: label the uncut sheet with 4-connectivity, take the border component as the main sheet, and use cv2.distanceTransformWithLabels with DIST_LABEL_PIXEL to find each island's nearest sheet pixel. Tie the nearest island first and relabel after every bridge, so nested islands get tied to the ring that now holds them.
- Analemma: the equation of time is mean longitude minus right ascension, both measured from the same equinox; with M = 0 at perihelion, add the perihelion longitude to both. The common three-term equation-of-time approximation is off by about 1.1 min against Kepler's equation, so do not test tighter than that.
- Sundial: get hour lines by projecting the style along real sun directions instead of trusting a formula; compare shadow lines modulo 180 degrees, since the two points that define a shadow line can swap order between dates. On a horizontal dial the hour lines fan out north of the style foot (northern hemisphere) and the nodus date lines lie beyond the style, not behind it.
- Barrier grid: the mask lets through only 1/N of the picture, so more frames means a darker view. A half-strip misplacement shows two frames 50/50 and a slit 1.5 strips wide lets a third of the next frame through. A pitch error of eps turns the image into moire bands that run through all frames every N*s/eps px. A two-view parallax barrier needs gap p*D/e and slit pitch 2p*D/(D+g), slightly under 2p.
- Pop-up V-fold: the centre crease direction c obeys two linear conditions (its paper angles to the two fold lines) plus |c| = 1, so solve it as a line meeting the unit sphere; one root is always the unfolded spine, so take the other. A single-sheet V-fold must be symmetric (Kawasaki); a 40/50 degree one swings its piece 87 degrees through the back half.
- Pop-up card: with the back valley A = w e_back and front valley B = h e_front, the mountain is just A + B, so the box is a parallelogram for every card angle and never needs a solver. When the card shuts the box lies along the back half out to w + h from the spine, so keep w + h within the card width. In matplotlib 3D, set computed_zorder = False and draw the boxes after the card, or the card halves paint over them.
- Ambigrams: rotate each glyph cell about the middle of the x-height band, not the cell centre, or lowercase letters jump off the line after a half turn. OR-ing a letter with its half-turned partner makes a symmetric design, but it only reads where the pair already shares ink (c with e in "code" loses both letters).
- Bobbin lace: model each stitch as moves on four slots (cross: middle two, left over right; twist: each pair, right over left) and track threads, not pairs. A twist on a single edge pair is its own two-slot move; reusing the four-slot twist at the last pair runs off the end. Torchon ground needs both half stitches (CT pin CT) to keep pairs together; a single CT per stitch loses them all.
- Kilim slit weave: a diagonal that moves one warp every k passes gives slits k passes long, but the widest row of a lozenge is 2k-1 passes tall, so its side tips have the longest slits. Straight vertical edges (borders, stripes) make slits as long as the edge; a full-height one splits the cloth, so interlock it every few passes.
- Hyperbolic crochet: a flat circle needs about 2πh extra stitches per round (linear); one increase per n stitches multiplies each row by 1+1/n, which gives curvature near -(ln(1+1/n)/h)^2 (we measured 0.94x and 0.97x of that for n=5 and n=3). In a mass-spring relaxation with only stitch-length springs the fabric crinkles stitch by stitch (38 tiny waves); weak springs between stitches two apart along a row give the large ruffles (17 waves).
- Tablet weaving: with A A B B threading the wanted colour fixes the turn direction at every pick (forward and back always show different colours), so a picture also fixes the twist; 'prefer the unwinding turn' has no freedom to use. Random pictures reached 15 quarter turns of twist.
- Thaumatrope: decide how the back is described before drawing it. Seen after turning the card like a page, the back must be upside down for strings on the left and right, and upright for strings on top and bottom. It is easy to get backwards.
- Letterpress: compare the print against text set with the same justified widths, not ordinary spacing, or the overlap test fails. A sort only 0.003 in low prints nothing at a kiss.
- Screen printing: measure registration gaps only where two inks meet; an edge against paper just shifts and no trap fixes it. The trap must exceed the worst offset between any two screens (4.2 px here), not the largest single offset.
- Zoetrope: put the slits halfway between frames; with a slit in line with a frame boundary the eye sees two half frames and the motion washes out. The view through the drum is mirror-reversed.
- Calligrams: test each band over the full line height (mask[top:top+lh].all(0)), or ascenders poke out of curved edges. In PIL, rotate(-angle) aligns a glyph with a direction in y-down image coordinates.
- Quipu: a units digit of 0 leaves no end marker, so 40 followed by 3 has the same knots as 43; draw and read the place heights (gaps) rather than knot order alone.
- Barker codes: with noise, a peak finder on an uncoded pulse can still report two peaks, so compare the noise-free dip between targets instead (coded 0.00, uncoded 1.02). Counting codes, length 4 has 8 sign and reversal variants, the others 4.
- Hadamard matrices: for Paley I either sign convention for Q works (chi(j - i) and chi(i - j) both gave Hadamard matrices for q = 7, 11, 19); Paley II relies on Q being symmetric, which holds for q = 1 mod 4. GF(9), GF(25), GF(27) need field subtraction, not integers mod q.
- Golomb rulers: the plain branch and bound finds orders 1..10 in about 10 s in Python but order 11 took 239 s, so keep tests at 10 or add symmetry pruning. Erdos-Turan rulers are Golomb but far from optimal (order 7: 85 vs 25).
- Costas arrays: when you trim a corner dot (Welch's g^(p-1) = 1, or Lempel-Golomb with a + b = 1), shift the remaining values down by one before testing, or the permutation check fails.
- Graeco-Latin squares: i + r j mod n only works when n is prime; for 4, 8, 9 use field arithmetic, not integers mod n. Cyclic squares of even order have no transversal, so they never have a mate.
- Knight's tour: Warnsdorff with ties broken by move order failed from 1 of 64 squares on 8x8; a look-ahead tie-break fixed all 64. A closed-tour search needs the two prunes above or it stalls on 6x6 and 8x8.
- Magic squares: in LUX, swap the middle U with the L above it, or the diagonals fail. The odd and 4k constructions are associative (opposite cells sum to n^2 + 1), so their magic lines are point-symmetric; LUX squares are not.
- Spirolateral: theta is the internal angle, so the turtle turns 180 - theta. The closure formula printed on Wikipedia, as we read it, agreed with the turtle in 234 of 330 cases (e.g. it gives 6 cycles for 1_60, a triangle); the rule from the turns agreed in all 330.
- Linocut: fix every random texture (ridges, paper grain) with its own seed, or two prints of the same block differ everywhere and comparisons break. Printing dark ink first turns the tones over (0.19 vs 0.97 correlation).
- Cyanotype: print through an inverted picture, since the process reverses tones; flat objects give hard edges, and the sun's half degree only softens shadows of things standing tens of centimetres off the paper (6 px at 600 mm, 2 px/mm).
- Penrose triangle: centre the camera on the beams, not on the bounding cube, since the cube's centre projects onto the false corner. The illusion holds only exactly along (1, 1, 1); a turn to (1, 1.8, 1) splits the ends by about two beam widths.
- Mirror anamorphosis: the drawing is flipped top to bottom (the picture's top lands nearest the viewer and farthest out, 9.5 radii here) but keeps left on the left, and spreads over far more angle than the picture covers on the mirror (279 vs 140 degrees), so size the table generously.
- Pinscreen: put each pin at the light-side edge of its cell and keep shadows within one pitch, or edges smear away from the light (2 extra pins at s = 3c). Whole-pixel shadows posterise into steps of d/c^2; the darkest grey is 1 - d/c.
- Light painting: exposure per unit length is P/v, so speed sets brightness as much as power; clip per channel to get orange over-exposures turning yellow-white; keeping the shutter open after the drawing only lifts the background.
- Pepper's ghost: plain glass at 45 degrees sends back only about 9% of unpolarised light (Rs 9.2%, Rp 0.85% per surface), so the hidden room must be about 10x brighter than the stage for a solid-looking ghost; s-polarised lights nearly double it. Build hidden text mirrored.
- Pinhole: the best hole depends on the blur measure. Half-light radius is smallest at sqrt(2 f lambda) (0.235 mm at 50 mm, 550 nm), 0.71 x the 2 sqrt(f lambda) that the Wikipedia article gives; both scale as sqrt(f lambda). Use the transfer-function Fresnel method when the grid step is below lambda z / L.
- Lenticular: the lens flips the strips (the leftmost strip is seen from the right), and zones are wider at the centre by the tangent. A spot of 2 px ghosts 1 px strips badly but not 6 px ones, so animations need fewer frames or sharper lenses than flips; a 1% pitch mismatch bands the whole print.
- Phenakistiscope: a symmetric loop (a plain bounce) hides playback order, since frame k and P-k look alike; give the motion a direction to tell forward from backward. More pictures than slits drifts with the spin, fewer against it.
- Shadow art: the hull never casts an unwanted shadow, but contradicting targets lose pixels (A, B, C lost 17.7%); move or scale the targets before blaming the solver. Carving to the minimum keeps the shadows but breaks the piece apart (1 piece to 247), so stop carving where it must stand.
- Boro: wear with smooth noise and group nearby holes before patching. Per-pixel noise made 608 pinhole patches
  stacked like a grid; a blurred yearly noise and a 9 px grouping gave 84 to 293 patches of scrap-like sizes.
- Ikat: judge double ikat by whole weave repeats, not single crossings. Misalignment cut single crossings that
  show the design by 4% but repeats where warp and weft both agree by 8%, which is why double ikat is the hard
  kind. A weft strand left alone drifted 16 ends over 240 picks; pulling it back every 8 picks kept it within 5.
- Kente: a pattern shaft must lift ends that plain weave leaves down on those picks; lifting ends that are already
  up (odd ends on odd picks) changes nothing, and the lift plan then still needs only two shafts. Count shafts
  as the distinct end columns of the lift plan rather than trusting the threading you meant.
- Mola: a deeper layer's seam is not always shorter. An inward offset lengthens the concave parts of an outline
  (here the neck and tail joints made layer 2's seam 11.7 against 11.5 above it), so estimate sewing per layer
  rather than assume it shrinks. Make field slits at least twice the hem plus a gap wide, or the hem closes them.
- Paper cutting: test symmetry on the geometry, not on a rotated raster. Nearest-pixel rotation by 45 degrees
  changed 1.7% of an exactly symmetric design and hid half of its mirror lines; evaluating the cut rule at
  turned or mirrored random points gives exactly zero change on true axes.
- Decorative mosaic: from random sites the turned square metric gives tiles that line up with the edges (2.7 degrees
  against 20 for a Euclidean CVT) but are only partly square (bounding-box fill 0.80 vs 0.76), because rows from
  two edges meet unevenly in between. Limit each site to its own region instead of pushing sites away from the
  edges: no tile can then straddle an edge. Grout on one side (right and lower neighbour) keeps it 1 px wide.
- Quilling: keep the pinch map monotone in r. With r' = r (1 + (f - 1)(r / R)^q) the turns stay in order only while
  1 + (f - 1)(q + 1) > 0, so a side squeeze of 0.45 with q = 1.5 makes turns cross; 0.3 does not. Compare shapes
  by 4 pi A / P^2, not raw area: the open outer turn of a spiral makes raw areas misleading.
- Kumiko: when you enumerate the triangles of a hexagonal panel from its lattice points, start one ring outside
  the hexagon, because a down-pointing triangle's base point can lie outside even when its three corners are
  inside; the first try here found 92 of the 96 triangles and the panel lost its six-fold symmetry.
- Tartan: when a symmetric sett reverses, do not repeat the pivot bands, and double a half-count pivot
  (K/2 means 4 threads of K at the pivot). Any test of the mirror has to try axes between two threads as well
  as through one, because pivot bands of even count put the axis between threads. Average blends in linear
  light: the far view of every band crossing then equals the mean of its two thread colours exactly.
- Kintsugi: count shards with 4-connectivity, because 1 px cracks drawn 8-connected leave diagonal gaps that
  join two shards under 8-connectivity. Where radials meet at the impact they leave slivers of 1 or 2 px; fold
  pieces under 20 px into the gold or they show as specks and skew the shard counts.
- Batik: run the baths from light to dark. Here the dark bath first left the two closest wax zones Delta E 19.3
  apart instead of 40.7, and a yellow bath that moves white cloth by 50.5 moves brown cloth by only 19.0. For
  crackle, give the wax plates a least size (seeds at least 7 px apart): two nearly coincident Voronoi seeds turn
  a whole patch into "crack" and read as a stain.
- Sudoku: a uniqueness test only needs the search to stop at the second solution. Removing clues one pass in
  random order already gives a minimal puzzle, because a clue that had to stay can never become removable.
  Minimal puzzles made this way had 22 to 27 clues (mean 24.3 over 200), far from the proven least of 17, and
  only 36% of them fell to naked plus hidden singles, none to naked singles alone. So grade a puzzle before
  calling it easy; clue count says little.
- Divisionism: mix in linear light, not on sRGB numbers. For a 50/50 red and blue dot field the two averages
  differed by Delta E 17.5 here (the sRGB one too dark). Giving each dot its nearest palette colour turned a whole
  sky into one blue (Delta E 25.7 after a 4 px blur); error diffusion over the dots brought it to 9.7. The canvas
  showing between dots (71% covered) raised mean luminance from 0.300 to 0.444, one reason pointillist colours
  look bright.
- Shibori: keep the creep under the boards slow. With D = 1 the dye reached the centre of the clamped disc at 0.64
  of the edge value and no white was left; D = 0.12 gave a 2-cell creep and 17.3% white against 25.4% board area.
  Get the stack order right: after folding along x and then along y, every odd y strip lies reversed in the
  stack, which decides which repeats come out dark and which pale.
- Fair Isle charts: a picture with big flat areas is a poor fit for the float rule. Speckling (DP) changed 9.5% of
  the 3364 stitches and the squared Lab error rose 448%, with the speckles lining up in columns until a tiny
  random jitter staggered them; catching the floats at the back kept the front exact for 372 catches. Rows with a
  single stray stitch of a second colour are better knitted in one colour. Knitted in the round, 35 of 58 rows
  would have joined a long float across the start of the round, so check wrap-around too. Plain random k-means
  starts left a palette colour empty; k-means++ fixed it.
- Lichtenberg / DBM: eta controls the look more than anything else. Here, on a 181 x 181 grid, the mass-radius
  dimension was 2.01 / 1.68 / 1.33 / 1.29 for eta 0 / 1 / 2 / 3 (Hastings, with conformal maps and larger
  clusters: 2 / about 1.7 / 1.43 / 1.26). The figure reached the same radius with 2198, 816 and 364 sites for
  eta 1, 2, 3, so higher eta is also much faster. Branch ends per site rise with eta (the figure is so thin), so
  count branches at a fixed radius instead. SOR can leave tiny negative potentials near the pattern; clip before
  raising to a fractional power.
- Rain shadows: let the parcel carry its own pressure (dp = -p g dz / (R_d T)). With a fixed pressure profile
  the scheme's moist lapse rate drifted from the textbook formula; with the parcel's own hydrostatic pressure it
  agrees within 2% from -10 to 30 C. With no evaporation over land the lee got no rain at all here, and one
  parcel over a 2.5 km ridge came down 10.3 K warmer (exactly L dw / c_pd for the 4.1 g/kg it rained out), which is
  a strong foehn; add land evaporation or mixing if the lee should not be bone dry.
- Noisy edges: use triangle centroids, not circumcentres, as the polygon corners. Here 365 of 1335 Delaunay
  triangles were obtuse, with the circumcentre outside the triangle, so the quads would overlap and noisy borders
  could cross; with centroids 0 of 63840 segments cross. Even amplitude 0 bends the border once (to the midpoint
  of p-q, 0.25 cell widths off the chord on average, x1.08 length); deeper levels add only collinear points.
  Amplitude 0.5 made borders x1.78 longer and the coastline's box dimension 1.11 (1.19 at amplitude 1.0).
- Tectonic plates: don't classify boundaries from single lattice edges. An edge's direction zigzags along the
  boundary, so the across/along split is noisy, and evaluating each plate's velocity at its own cell (not at the
  shared midpoint) made the same edge read differently from the two sides here. Average the edge directions
  over a few spacings and evaluate both rotations at the midpoint; then the two-plate tests come out 100% as
  predicted. Parsons and Sclater's two depth fits cross at 26.3 Myr (4294 m); switch there, not at 70 Myr.
- Nonograms: a thresholded picture is rarely a fair puzzle. Line logic settles random 25 x 25 grids fully at
  70% black, about 23% of cells at 50% and almost nothing at 30% (measured here), so isolated dots in a light
  area are what break a picture: an earlier moon-and-hills picture with no dots in the sky left 7 cells unknown
  and needed 1 added pixel; the gallery version adds 20 single-pixel dots, leaves 260 unknown and needs 29. Uniqueness alone is not enough: 1128 of the 65536 4 x 4
  pictures have unique clues yet line logic can't solve them.
- Tangram: pick the scale where every corner is a lattice point (small triangle legs 1, area 8 in all); then the
  classic square is a diamond, the large and small triangles have their legs on the axes and the medium one its
  hypotenuse. The parallelogram has 4 lattice orientations, not 8 (a half turn maps it onto itself), and the square
  only 1. Pieces rotated by 45 degrees from these fall off the lattice, so this solver finds only lattice
  arrangements; on it the square has exactly one arrangement up to symmetry (8 placements, 32 labelled).
- Room graphs: you can run the MST on the Delaunay edges only, since the Euclidean MST of all pairs always lies
  inside the Delaunay graph (ours: 205.141 tiles both ways, from 28 instead of 66 edges). Loops matter for play:
  adding back 12% of the spare edges (2 of 17) cut the mean path between main rooms from 62.5 to 58.2 tiles (full
  Delaunay 49.9). With 150 rooms of mean 6 and SD 2.5 only 12 pass the 1.25 x mean test on both sides, so raise the
  SD or lower the factor for more hubs. Pushing pairs apart took 145 rounds for 515 overlaps.
- Stained glass: seven saturated tinctures suit colourful, silhouette-like pictures; our mostly grey room mapped
  96 of 142 pieces to argent and sable (shown pale, as Mould does), and the dark end of the red wall went to sable too.
  Plain Lab distance sent the pale blue sphere to sable; halving the lightness weight keeps hue in charge. Opening
  mainly fixes the worst pieces (solidity 0.54 -> 0.61) while the median barely moves (0.916 -> 0.917). Low
  compactness in the segmentation (6) shattered the picture into 894 fragments; 10 gave 279.
- Cross-stitch: k-means over every stitch weights big areas, so a small bright object loses its colour (our white
  sphere merged into the wall greys at 12 colours); add colours or weight such regions. Dithering hides banding only
  slightly here (2.46 vs 2.48 dE after a 3x3 blur) and makes 565 lone stitches against 42, each a thread start and
  end, so stitchers usually prefer clean blocks. Track the squared error when testing Lloyd convergence: the mean
  unsquared dE can tick up. CIE94 textile matching moved 4.7% of stitches, trading lightness for hue.
- Ants: without a detection threshold and a cut-off on old deposits, our first colony locked every ant onto one
  self-feeding highway from the nest to a wall: 270 deliveries, then none for 1250 steps. Ignoring pheromone below a
  threshold, stopping deposits after 4 tau and letting ants home in on a nest or pile in sight fixed it (11129).
  The exponent decides commitment: a = 2 puts 91% of ants on one branch, a = 1 stays near 59/41. A shortcut opened
  late is never found by plain ants, nor with evaporation alone (4%); it takes evaporation plus deposits scaled
  by 1 / length (86%), which is why Ant System uses both.
- Painterly: brush radii are in pixels, so the look depends on picture size; at 220 px wide the 8 px strokes
  swirled over whole walls, at 320 px they read as strokes. On flat but noisy areas the gradient points anywhere
  and strokes curl in circles; a larger f_sigma or a pre-blur calms them. The grid tests a cell's average error,
  so thin features can stay unpainted (0.5% of a flat picture stayed white). Most strokes run to maxLength (1002 of
  1459): the colour stop rarely fires on smooth regions. Lower f_c straightens strokes (17 -> 7 deg turn per step).
- Galaxies: draw the arms from the orbits, not the stars. Stars painted on a spiral and moved on circles wind up (pitch
  29 -> 10 deg by t = 6), while the tilted-ellipse pattern keeps its phase (slope 1.351 -> 1.335) after the inner stars
  lap it 16 times. The measured arm slope is only near k (+27% at k 0.6, +1% at 2.4, eccentricity 0.35), so tune
  pitch by eye. Eccentricity 0.6 gives razor-thin caustic arms; 0.3-0.4 looks like a galaxy. Sample disc radii from
  Gamma(2, R_D): an exponential surface density means a radius pdf R exp(-R / R_D), not exp(-R / R_D).
- Street tensor fields: a blended radial element does not keep its +1 singular point. Next to two grid fields it
  split into two +1/2 points about 0.03 either side of the element, and two -1/2 trisectors appeared where the grids
  cancel (indices add to the 0 around the map edge). Streets near those points cross at up to 46 deg off square
  (95% within 2 deg elsewhere), and ring streets around a split centre spiral inward forever unless a line stops when
  it nears its own older points (8 of 110 ends here). Sign-align each RK4 stage with the first, not only the step.
- Island maps: break elevation ties with the BFS order, or drainage finds flat spots and loops; with (elevation,
  order) as the key every land corner drains to the coast (1109 of 1109 here). Let distance cross lakes for free
  and they sit in valleys (mean 0.14 vs land 0.30), but rivers then wander through them (longest path 58 steps).
  Keep coast corners out of the elevation ranking, or their zeros pile up at the bottom (KS 0.17 against the target
  instead of 0.0001). Mark every region near the map edge as border, not only the hull corners, or land can touch
  the frame. Moisture by rank is uniform by construction: dry and wet halves are equal whatever the rivers do.
- Low poly: match point placement to the painting. Greedy insertion targets the linear ramp (RMSE 0.023 at 400
  points vs random 0.055; greedy at 200 already beats random at 400). Sobel-edge points sit on the edges, which
  suits flat fills (0.032) but a ramp across an edge smears it (0.068). Start from the image corners at pixel
  centres and never insert on the border, or Bowyer-Watson makes flat triangles on the hull. About 1 in 7 greedy
  triangles is too thin to own a pixel; paint by first owner or fill gaps. numpy's cross refuses 2D vectors now:
  write the scalar cross yourself.
- Origami: Maekawa is necessary, not enough. Of the 30 assignments of a generic degree-6 vertex with M - V = +-2,
  only 8 (2^n) fold with a legal stacking; the smallest sector's two creases must differ. Equal angles allow the most
  (2 C(2n, n-1): 8 for four 90s, 30 for six 60s). Kawasaki holds to rounding only: compare with a tolerance, and nudging
  one Miura vertex by 0.085 breaks it at that vertex and its 4 neighbours, so fold maps disagree by 0.7. In Miura-ori the
  straight lines go M/V by row and the zigzag segments alternate along each zigzag; colouring a zigzag all one way fails
  at every vertex. A flat Miura is not one parallelogram: rows stack exactly, but faces two columns apart slide by
  2a cos(zigzag angle), so steeper zigzags pack tighter. Searching all stacking orders is n!, fine up to degree 6.
- Dungeons and caves: the cave rule is a knife edge. After 5 rounds, 40% starting walls gives 83% open in one
  piece, 45% gives 67% in about 3 pieces, 50% gives 46% in about 21 and 55% gives 26% in about 52, so tune the fill
  in 1% steps and always flood-fill. The plain 4-5 rule at 40% leaves halls about 23 cells across; adding
  'or R2 <= 2' (wall where almost no walls lie within 2 cells) halves that to about 12 but leaves single-cell pillars.
  Count cells outside the map as walls, or caves leak to the border. BSP corridors join one room from each side of
  a split, so they can cut through a third room; corridors form a tree with no loops, so add a few extra links if
  players should not backtrack. Narrow split ranges (0.45-0.55) give rooms of nearly one size (area spread 0.15),
  wide ones (0.1-0.9) a mix of halls and closets (1.25).
- Pigment mixing: K/S explodes as R -> 0, so the RGB -> concentrations fit is badly conditioned for colours with a
  trace of a strong pigment. Plain projected gradient stalled with residuals up to 0.08 on colours the pigments can
  make; damped Gauss-Newton on the simplex from a grid start gets them to 1e-15. The fit can still land in a local
  minimum (a visible streak in the gamut map), so start from the nearest grid point. Strong pigments dominate: 10% blue
  in white drops luminance to 0.40 where averaging says 0.87, so brush opacity needs retuning when you switch. The
  per-channel K/S here is a coarse stand-in; the real method works per wavelength with measured paints.
- Hex grids: keep cube coordinates for the maths and convert offset rows only at the edges; one fixed neighbour table
  for odd-r rows is wrong on every odd row (60 of 127 hexes here). (q, r, s) -> (-r, -s, -q) turns counter-clockwise
  when y points up and clockwise on a y-down screen, so check the axis before naming a direction. Hex lines without the
  epsilon nudge put samples exactly on edges and corners (111006 such samples over all 16002 lines in a radius-6 map);
  they still came out contiguous here, but which hex they pick is a rounding coin-flip. A hex Truchet arc joins two
  neighbouring edge midpoints around their shared corner, radius = half an edge, 120 degrees inside the tile; draw
  the wrong 120 of the circle and the curves break apart.
- Watercolour: the look lives in the per-edge spread. Give some edges almost none and they stay crisp (1 px fade)
  while high-spread edges bleed 30 px; children must shrink their spread (0.75-0.9 here) or detail never gets finer.
  Layers add up as 1 - (1 - a)^N (50 layers at 4% reach 87%), so pick N and a together. Drop negative circle sizes
  and the texture mean moves from 0.03 to 0.033 W. Glazing is order dependent: the last layers dominate, so 30 red
  then yellow glazes look yellower than the same glazes alternated; interleave small batches. Midpoint steps don't
  bias the area (mean change -0.07% over 400 runs).
- Straight skeleton roofs: the lower envelope of edge planes is exact only for convex footprints. On an L the inner
  edges' lines run through the other wing and pull the roof below ground (lowest -5 on an 8 m L, 46% of the inside
  flat or under); non-convex footprints need split events (a reflex corner hitting an edge), which this example does
  not implement. Regular polygons fire several events at once and leave coincident nodes (4 at a hexagon's centre),
  so dedupe nodes before meshing. Faces from clipping can carry repeated corners: take normals by Newell's method,
  not from the first three corners. A gable end is just an edge that does not move.
- Butterfly subdivision passes through the cage but is lumpier than Loop (an icosahedron comes out bumpy, radius
  0.96-1.00, where Loop gives a round 0.71 ball). The plain 8-point rule is fine at valence 4 but keeps a permanent
  109 degree kink at valence 3 (the tetrahedron simply stays a tetrahedron); use the modified rule at every vertex of
  valence other than 6. The wing vertices are the far corners across the four outer edges: taking the near corner
  by mistake still sums to 1 and runs, but cubics stop being reproduced and the surface buckles (dihedrals grow).
  The fetched paper text had lost minus signs; pick the signs that make every stencil sum to 1.
- Shape grammars: when the absolute sizes in a Subdiv add up to more than the scope, the relative parts get 0 and the
  row overruns the parent (3 m split as 2, 1r, 1.5 comes out 3.5 m long); guard it with a condition or a fallback rule.
  Repeat with ceil shrinks tiles by up to one tile's worth spread over the row (12.1 m in 2.4 m tiles: 6 x 2.017).
  Random choices made per window give every floor mixed styles (6 of 6 here); draw the choice where it should be
  shared (the floor) and let children inherit it. Neighbours with 3.0 and 3.2 m storeys miss each other's ledges by
  up to 0.25 m unless their floor splits snap to shared lines. Query occlusion with the parent excluded: a split
  parent always covers its children.
- sqrt(3) subdivision turns the mesh 30 degrees each step, so per-step measures alternate (max dihedral ratio 0.66,
  0.51, 0.66...): compare every two steps, where it is a steady 1/3 (edge length falls 1/sqrt3 per step).
  It shrinks as much as Loop (icosahedron at radius 0.71 after 4 steps vs Loop's 0.70-0.71 after 3). Do not just
  freeze a boundary: unflipped boundary edges are never split, so slivers grow along the edge (min angle 10.9 -> 3.7
  -> 1.2 -> 0.4 deg over steps 2-5) while the inside stays at 60; the paper trisects the boundary every other step.
- Loop subdivision shrinks even more than Catmull-Clark on small cages: an icosahedron with vertices at radius 1
  ends at 0.70-0.71, a tetrahedron at 0.15-0.20, so build the cage big or jump straight to the limit point formula
  for display. Valence decides how fast things settle: a vertex reaches its limit by 5/8 - n beta per step (0.0625
  at n = 3, 0.25 at n = 6) and its ring tightens by 3/8 + cos(2pi/n)/4. Warren's simpler beta is 3/(8n) with 3/16
  at n = 3; one lecture page prints 5/16 there, which gives an eigenvalue -0.3125 larger than the subdominant 1/4 and
  loses C1. A cube split into 12 triangles has corners of different valence, so its limit is lopsided (corner radii
  0.87-0.95); triangulate symmetrically or use Catmull-Clark on quads.
- Falling sand scan order: rows always scanned left to right push a collapsing 10x48 sand block 5.1 cells right
  (alternating rows: -0.08), and liquids that always try the left side first drift 9-16 cells left even with
  alternating rows; pick the side at random. Scan bottom-up, or a top-down scan teleports a grain to the floor in one
  step unless moved cells are flagged. Liquids never settle under the sideways rule (26 cells still moving after
  1500 steps in a flat pool), so don't wait for 'no change' with water, cap the steps or track dirty regions as
  Noita does. In a Margolus block CA a falling clump thins into every other row (a disc of rows 35-40 cells wide
  falls as filled, empty, filled ... rows) and lands as a whole, so it reads as striped while in the air.
- Diamond-square creases: values are set once and never smoothed, so the surface is pointed at every control
  point and kinked along the coarse grid lines (Miller 1986). With no noise on an 8x8 grid the mean |second
  difference| on the 32-cell lines was 9.1x that elsewhere (square-square 1.00), and with full noise the 64-cell lines
  still read 1.18x (spectral 1.00), the 'streaks' under low-angle light. Use square-square or spectral synthesis
  when the light grazes, or erode afterwards. Midpoint displacement is only exactly fBm on endpoint/midpoint pairs:
  at H 0.8 lag-2 pairs that straddle a coarser boundary have 0.87x the variance of those that do not (1.25x at H
  0.3), so it is not stationary unless H = 0.5. The last level's noise is white per pixel, so the top octave of the
  spectrum is far too flat (slope -1.7 instead of -3.6 at H 0.8); render at half size or blur once if that matters.
- Catmull-Clark shrinks hard: a cube with corners at radius 1.73 ends near radius 0.85-0.87 after 3 steps, so
  build the cage larger than the shape you want (or add crease rules, not done here). A regular vertex converges to
  its limit point at exactly x1/4 per step (0.2513, 0.2503, 0.2501, 0.2500), so 4 steps put it within about 0.4% of
  the first step's error; the limit point is the (1, 4, 1)/6 tensor mask. Keep faces consistently oriented or the
  normals (and shading) flip.
- Seashells: random starting phases do not synchronise into lines across, even with Da 0.5 over 700 time units
  (spike-time spread 10.5 -> 9.9); real across-lines need the edge to start in step, and then diffusion keeps a
  +-2% spread of supply locked (spread 1.1 vs 7.5 without diffusion). A pacemaker's entrained zone grows linearly
  (8.6 cells per 100 time units, R^2 0.999), which draws the tent. Parameters here are our own; Meinhardt's book
  programs were not available, so the shell-specific extras (second inhibitor, hormone feedback for branching) are
  not modelled.
- Gierer-Meinhardt: saturation is a narrow knob. With Da 1, Dh 30, nu 2, kappa 0 gives spots (skew 2.0, 28% of the
  area above the mean), kappa 0.05 stripes (skew -0.07, 52%), and the pattern disappears altogether past
  kappa_c = 0.0695, where the Turing condition fails; 0.8 kappa_c grows a pattern, 1.2 kappa_c decays to uniform.
  Spots peak near 8 and stripes near 3, so one colour scale over both hides the stripes; a log scale shows both.
  The original paper is 1D and has no stripes; spots vs stripes from saturation is Meinhardt's later account.
- Multi-scale Turing: the paper gives the method but no radii, amounts or variation formula; those here are our own
  (inhibitor = 2 x activator radius, |act - inh|). A single scale's wavelength is about 3 activator radii (9.1 px at
  r = 3, 18.3 px at r = 6). For n-fold symmetry other than 2 and 4, rotating by resampling is approximate; 4-fold with
  array rotations is exact (correlation with the 90-degree turn 0.9985).
- Lyapunov fractal: x0 = 0.5 is the usual start, but at r = 4 exactly it goes 0.5 -> 1 -> 0 and sits on the repelling
  fixed point, giving ln 4 instead of ln 2 (pixel centres rarely hit 4 exactly). Clamp ln|r (1 - 2x)| at a floor:
  superstable points (x = 1/2 on the cycle) give ln 0. Stable pixels settle almost at once; chaotic ones converge
  slowly (mean error 0.027 / 0.013 / 0.006 at N = 100 / 400 / 1600). Rotating the sequence (AABAB vs ABAAB) flips the
  sign of 1.8% of pixels.
- Buddhabrot: every c that escapes in two steps adds one hit at z1 = c, so the raw counts sit on a flat haze over the
  whole sample box; map the median count to black. The iteration limit reshapes the picture (tone-mapped change 0.18
  from limit 20 to 2000) while it moves only 0.18% of Mandelbrot pixels from 200 to 2000. A grid of c is less noisy
  than random c (L1 0.31 vs 0.37 to a reference at 40k samples); random noise falls as 1/sqrt(N).
- Image quilting: a direct L2 search over every sample window took 2 minutes for a 256 px quilt; the same errors by FFT
  correlation (sum M w^2 - 2 sum M w r + sum M r^2) took about a second with the same picks (relative diff 1e-15).
  For texture transfer, normalise the target's correspondence map to the sample's mean and spread: a target brighter
  than any stone otherwise picks the same few light blocks (correlation 0.69 before, 0.77 after). The paper's alpha
  formula reads as 0.8 (i - 1)/(N - 1) + 0.1 (0.1 to 0.9); a reading with an exponent gives alpha > 1.

## Where to look next
- `references/noise-and-fields.md` -- noise types, fBm, domain warping, flow fields, curl noise, hydraulic erosion of terrain, Chladni figures, marching squares contours.
- `references/agents-and-growth.md` -- particles/forces, particle life (Clusters), boids, Physarum, random walks and Wilson mazes, self-avoiding walks (pivot algorithm), evolutionary art (GA, Sims expressions), DLA, differential growth, space colonization, L-systems.
- `references/grids-and-patterns.md` -- reaction-diffusion presets table, CA rules, Langton's ant and turmites, mirror curves (kolam, sona, Celtic knots), Lenia, Truchet/tilings, Wang tiles and autotiling (corner and blob tilesets), the 17 wallpaper groups, the 7 frieze groups, hitomezashi stitch patterns, percolation clusters, rosette groups and kaleidoscopes, weaving drafts (twill, satin, houndstooth), op art and moiré, seamless pattern tiles (Konstrukt), WFC.
- `references/geometry-and-sampling.md` -- Poisson-disc, Voronoi/Delaunay/Lloyd, circle packing, attractor sets, hyperbolic {p,q} tilings, photomosaics, Fourier epicycles and spirographs, superformula / supershapes, harmonographs, string art, Islamic star patterns, Abelian sandpiles, Henon and standard maps, Roessler and Thomas flows, Schottky groups and Indra's pearls, the Droste effect (straight and twisted), integer sequences (Recaman, Thue-Morse, Collatz), circle inversion (Steiner and Pappus chains), the Lorenz attractor (flow, Lyapunov spectrum, Lorenz map), Penrose pentagrid tilings, dragon curves, space-filling curves, Maurer roses and times-table circles, IFS / chaos game and fractal flames, escape-time fractals (Mandelbrot, Julia, Burning Ship, Newton), Apollonian gaskets, guilloché rosettes, phyllotaxis and the Fibonacci sphere, Lissajous knots and Alexander polynomials, Ulam and Sacks prime spirals, fractal dimension by box counting, isometric projection and voxel scenes.
- `references/color-and-composition.md` -- cosine palettes, OKLab, curated palettes, composition heuristics.
- `references/grammars.md` -- EisenScript / Structure Synth rule grammar: syntax, semantics, recipes, OBJ export.
- `references/js-snippets.md` -- vanilla JS for all core algorithms (p5.js / three.js / canvas / Node).
- `references/sources.md` -- URLs consulted.
- Gallery of the current renders: `../../gallery/generative-algorithms/`.

## Verification status
Run here (Linux, Python 3.13, numpy 2.5, Pillow 13, Node 22) on 2026-12-12:
- `scripts/verify.sh /home/user/creative-coding-skills/gallery/generative-algorithms` -- all 19
  renders (15 example scripts; reaction_diffusion, cellular_automata and strange_attractor run in several
  modes) exited 0 and passed the blank check (grayscale stddev 21-89, threshold 3); slowest examples
  11.5-22.3 s (DLA, differential growth, reaction diffusion coral/mitosis-9000-steps, boids), all < 60 s at
  1000 px; the 19 example timings sum to 98 s on 4 CPUs. The same
  run executes `node scripts/test_js_snippets.mjs`: 20/20 property checks passed (noise range and
  continuity, Poisson min distance, Delaunay empty-circumcircle, Lloyd spacing, circle overlap,
  CA rules, WFC socket consistency, OKLab round trip, ...).
- All six reaction-diffusion presets were rendered (200 grid, 4000 steps) and inspected; all stable.
- Every gallery PNG was opened and visually reviewed; several examples were reworked after review.
- 2026-12-14: `examples/eisenscript.py` (own EisenScript-subset interpreter + numpy z-buffer renderer)
  added; `--selftest` passes 9/9 checks taken from the Structure Synth reference/Learn pages (loop
  counts, transform order, weights 3:1, `md > substitute`, maxdepth, maxobjects, minsize, seeded
  repeatability); the three `.es` scripts render and were viewed; OBJ face/line counts matched the
  object counts (122 boxes -> 732 faces, 240 grids -> 2880 lines). Not checked against the real
  Structure Synth app (not installed); its raytracer, `triangle`, `mesh`, `set colorpool image:` and
  animation are not implemented.
- 2026-12-16: `examples/physarum.py` (Jones's multi-agent Physarum model in numpy) added; `--selftest`
  passes 10 checks: the sensing rule on hand-made readings; 3x3 diffusion keeps the total on a torus;
  every step's total equals (previous + 5 x successful moves) x (1 - decay), so blocked agents deposit
  nothing (27% of moves blocked at 2000 agents on 200 x 200); never two agents in one cell; after 1000
  steps the top 10% of cells hold 51% of the trail against 19% for the same agents with sensors ignored,
  and agents sit on trail above the map's 90th percentile; holes in the network at RA/SA 0.5, 1, 2 are
  18, 16, 13 (larger ratio, coarser mesh); with 5 food sources one connected piece of network runs
  through all 5, while the no-food run passes 1 of those points; same seed gives bit-identical runs.
  The render (`physarum.png`, 6000 agents on 300 x 300, plus 6 food sources) takes about 20 s and is
  identical on two runs. Agents move together with a random priority, not one at a time as in the paper,
  and decay is multiplicative. Untested: a GPU or p5.js version, 3D Physarum, light and repellent stimuli.
- 2026-12-16: `examples/lenia.py` (Lenia continuous CA after Bert Chan, FFT convolution) added;
  `--selftest` passes 10 checks in about 3 s: kernel shell sums to 1, zero at the centre and past R, ring
  peaks at r 6 (R 13) and two rings at r 6 / 19 with height ratio 0.5 for beta (1, 1/2); G(mu) = 1; FFT
  potential equals a direct circular sum (5.6e-16); Game of Life is the R = T = 1 case (100 steps identical
  to B3/S23); rotating or mirroring a soup commutes with 60 steps (error 1.7e-12); a glider grown from seed
  354 keeps its mass (71.1, spread 0.19%) and moves at 0.615 px/step; seeds 149 and 642 at sigma 0.016 /
  0.017 grow the same creature (speed 0.627 / 0.642, mass 73.6 / 75.8); it dies at mu 0.17 or sigma
  0.013 and fills the world at mu 0.11 or sigma 0.025; scaled 1.5x and 2x with R scaled too it keeps
  speed/R 0.0473 and mass x f^2 exactly; it lives at T 5, 20, 35 and dies at T 40. `--search 400`
  finds 2 gliders (seeds 329, 354). The render is identical on two runs. No creature data was copied
  from the Lenia project. Untested: a GPU/shader version, multi-channel and 3D Lenia, other species.
- 2026-12-17: `examples/hydraulic_erosion.py` (droplet erosion after Beyer's thesis as described by the
  erodr README and the UIUC CS 418 notes) added; `--selftest` passes 10 checks in about 10 s: bilinear
  height and gradient exact on a plane (2.5e-16); brush cells match the lattice count (9 / 25 for radius
  2 / 3) and weights sum to 1; a flat map does not change; terrain lost equals sediment carried off or held
  (difference 4.5e-13 of 1426 moved); droplets on a tilted plane only go downhill; eroded cells started at
  height 0.535 on average, filled cells at 0.261; Gini of D8 flow accumulation 0.615 -> 0.825 against
  0.731 / 0.763 for Gaussian blurs (sigma 1 / 1.67); pits 703 -> 135; material moved rises with capacity
  2 / 8 / 32 (472 / 780 / 1149) and radius 3 leaves a smoother change than radius 1; batches of 1000 move
  437 vs 440 one at a time (rank correlation 0.85) and a seed repeats bit for bit. The render (256 x 256,
  60k droplets, 4 panels) takes about 1.5 s and is identical on two runs; `--heightmap` was run on a cone
  PNG. Not compared with erodr's own output (not built); untested: GPU/compute-shader erosion, thermal
  erosion, grid (pipe-model) erosion.
- 2026-12-17: `examples/particle_life.py` (particle life after Ventrella's Clusters, numpy, torus) added;
  `--selftest` passes 10 checks in about 35 s: kernel -1 / 0 / a / 0 at 0, beta, (1+beta)/2, rmax and
  continuous; vectorised forces equal a double loop (2.2e-16); a symmetric matrix keeps total momentum
  at 0 (1.9e-17) and an asymmetric one does not (1.24); a red-chases-blue pair keeps 0.6 rmax apart and
  moves at 0.053873, equal to F dt / (1 - friction); speed halves in one half-life; Clark-Evans ratio
  0.38 for self-attraction, 1.48 for sparse and 0.42 for dense self-repulsion (random 0.97); with like
  attracting like, same-species neighbour share goes 0.34 -> 1.00; shifting the world on the torus
  commutes with 50 steps (1.8e-15); dt 0.01 vs 0.005 differ by 0.001 while particles moved 0.02, and a
  seed repeats bit for bit. The render (3 worlds of 700 particles, 340 steps each) takes about 21 s and is
  identical on two runs. Untested: a GPU/shader or p5.js version, 3D, Ventrella's delays and per-pair
  ranges, spatial-grid neighbour search.
- 2026-12-17: `examples/chladni.py` (Chladni figures: square-plate formula from Paul Bourke / Wolfram's
  ChladniFigure, disc modes with Bessel functions, sand by amplitude-scaled random walk) added;
  `--selftest` passes 10 checks in about 1 s: u(n,m) = -u(m,n) and u(n,n) = 0; the diagonal is nodal for
  "-" and the anti-diagonal for "+" with n + m odd; each figure is a membrane eigenfunction (Rayleigh
  quotient within 2.1e-4 of pi^2 (n^2 + m^2)) with zero slope at the edges; the nodal-domain counter
  gives n x m for sine products and the figures' domains rise 4 / 11 / 17 / 25; Bessel zeros from the
  integral match tables to 1e-9; the J3 disc mode is 0 on the rim with 1 nodal circle and 3 diameters;
  grains reach mean |u| 0.025 of max (uniform 0.298, same walk on a flat plate 0.300) and settle further
  with more steps; seeds repeat. The 12-tile render takes about 9 s and is identical on two runs; `--n 3
  --m 7 --sign +` was run. A real plate obeys the biharmonic equation; this is the membrane model.
  Untested: biharmonic (true plate) modes, free circular plates, audio-driven or GPU versions.
- 2026-12-18: `examples/fourier_epicycles.py` (drawing with circles: DFT of a closed path, arms by signed
  frequency drawn largest first, arc-length resampling, Gibbs ringing with Lanczos sigma, spirographs as
  two arms; written from the Coding Train #130 outline and 3Blue1Brown's Fourier series lesson) added;
  `--selftest` passes 12 checks in about 2 s: the naive DFT equals numpy's FFT / N (2.3e-15); all N arms
  redraw the samples and t = 2pi closes the loop; unsigned frequencies also hit every sample but stray
  0.297 between them vs 0.006 signed; c_0 is the centroid, the truncation error equals the dropped energy
  (Parseval, 2.2e-16) and largest-first beats lowest-frequency-first for every K; moving the drawing
  changes only c_0, turning it rotates every phase, a new start point is a phase ramp and reversing maps
  k to -k; separate x/y DFTs redraw the path with conjugate pairs (254 vs 128 arms); arc-length
  resampling 0.048 -> 0.026 off the drawn line with 16 arms; the square-wave peak stays 1.1790 = (2/pi)
  Si(pi) at 25/100/400 terms, the first peak sits at pi/(M + 1), sigma 1.0237; spirographs 5/3, 7/2, 8/3
  equal two arms and close after q turns, the DFT of a sampled 7/3 one finds exactly +3 and -4, and
  R = 2r is an ellipse r + d by r - d. The 3-panel render is identical on two runs. Untested: a p5.js or
  canvas version, live mouse input, epitrochoids (wheel outside the ring); harmonographs now have their own example.
- 2027-01-03: `examples/cornoid.py` 6/6 (parametrization on MathWorld's sextic to 6e-15; chord-and-tangent construction to 5e-16; two crossings at (0, +-1.4142); winding grid: 2 on 0.3561, 1 on 4.0001, union 4.3562 vs (3 pi + 8)/4; shoelace 3 pi/2 to 1e-9 gives the loop (3 pi - 8)/8 exactly; length 10.601702953 from the polyline and the elliptic form; render 37 s).
- 2027-01-02: `examples/atriphtaloid.py` 6/6 (explicit branches on the sextic to 7e-17 relative; degree-6 part zero at (1, +-i); y(1e-4) about 1e7 and last real x equal to the cubic root to 1e-5; x-axis crossings 3 or 1 as 4a^3 - 27b is positive or negative, isolated point at zero; grid pieces 2 with the oval, 1 without; render 9 s).
- 2027-01-02: `examples/origami_axioms.py` 6/6 (axioms 1-4 and 7 meet their conditions, parallel lines give one midline; axiom 5 gives 2, 1, 0 folds as the line leaves the circle; axiom 6 gives 3 and 1 folds, each putting both points on their lines and tangent to both parabolas; the heptagon cubic's three folds give cos(2 pi k/7) to 1e-12; random setups: axiom 5 at most 2, axiom 6 at most 3, with 0 and 2 seen rarely (2 and 6 of 1413); render 13 s).
- 2027-01-02: `examples/lill_method.py` 6/6 (miss = p(x) to 2e-15 relative and bounces at P_(k+1) - h_k d_k to 6e-14 over 25 random x; angle scan finds every real root of four polynomials to 1e-9, including Wikipedia's 1/3, 1, -2 and x^3 - 2; Thales circle gives 1/3 and -2 to 1e-12; clockwise gives -r, backwards gives -1/r; path lengths / sqrt(1 + r^2) equal the Ruffini quotient; render 29 s).
- 2027-01-02: `examples/beloch_fold.py` 6/6 (for every real root of four cubics, including x^3 = 2 and the cos 20 degree cubic, the fold puts A on (1, 2r) and P on y = a - c to 2e-15; reflections match the paper's parametrization to 9e-16 and F = 0 to 3e-15; crossings of y = a - c equal the real roots to 1e-9 and their count; Hessian at P = -4(4p + q^2) with isolated, cusp and crossing cases; loop returns at r^2 - q r - p = 0 and winds 1 or 0 times around A for p > 1 or p < 1; render 2 s).
- 2027-01-02: `examples/ophiuride.py` 7/7 (polar points on the cubic to 4e-16 for five (a, b), 2dcurves' form is b = 1; a = 0 cissoid and its OP = QB construction to 1e-16; pedal of (y + a)^2 = -4bx from O to 1e-14; x -> b at theta -> pi/2; node at O with slopes 0 and a/b, cusp at a = 0; MathWorld's curvature with t = theta to 2e-10; render 1 s).
- 2027-01-02: `examples/besace.py` 7/7 (points on (x^2 + b y)^2 = a^2 (x^2 - y^2) to 6e-16 relative for five (a, b), b = 0 Gerono to 2e-16; Gerono-plus-shear form to 5e-16; 1:2 Lissajous to 6e-16 and width:height 2:1 for every (a, b); one crossing, at the origin, with distinct tangents; loop areas (2/3) a R to 1e-9; distance to y = -b x^2/R^2 exactly a/2; render 2 s).
- 2027-01-02: `examples/talbot_curve.py` 6/6 (MathWorld's three x- and y-forms agree to 4e-16, envelope of P.X = |P|^2 matches to 7e-16, pedal back to the ellipse to 2e-15; e^2 = 0.70: 4 cusps and 2 nodes, e^2 = 0.36: none; area formula to 3e-10; 4bK(e) equals the polyline at b/a = 0.8 but only the signed speed integral at b/a = 0.55; |kappa| to 1e-7 with the sign flipped between cusps, tangent = atan(b tan t/a) + pi/2; half curve between the nodes equidistant to 4e-8; render 2 s).
- 2027-01-02: `examples/cayley_sextic.py` 6/6 (r = a cos^3(theta/3) and x = cos^3 t cos 3t, y = cos^3 t sin 3t on the Cartesian sextic to 2e-15, the stored r = 4a cos^3(theta/3) off by up to 1.3e4; intercepts (a, 0) and (0, +-3 sqrt3 a/8), node at (-a/8, 0) from t = +-pi/3 with zero gradient and two tangents; cardioid pedal on the sextic with a = 2b to 1.8e-15, a = 2.2b misses by 0.52; best sinusoidal-spiral index 1/2, 1/3, 1/4 to 1e-15; length 3 pi a/2 to 1e-10; render 4 s).
- 2027-01-02: `examples/scarabaeus.py` 5/5 (polar points on the sextic to 9.9e-14 for four (a, b), a = 0 the quadrifolium; (1/2) integral r^2 = (pi/2)(a^2 + b^2) to 1e-9, winding-weighted grid within 2%, union smaller where winding reaches 2 (4.911 vs 5.593 at a = 1.6, b = 1); feet of perpendiculars to a real turned, shifted astroid on the sextic to 3.0e-15; 4 origin passes for |a| < |b|, 2 for |a| > |b|; 17 s).
- 2027-01-02: `examples/durer_conchoid.py` 6/6 (construction and MathWorld parametrization on the quartic to 5.6e-13 for four (a, b) including Durer's (16, 13); branch ends within 1.1e-6 of y = +-a/sqrt2 at t = +-1e6; singular points on x + y = b and x^2 + y^2 - bx = a^2, second one crunode / cusp at (0, 3) / acnode 1.3 from any traced point; b = 0 and a = 0 factorizations; construction lines envelop sqrt x + sqrt y = sqrt b; 1 s).
- 2027-01-02: `examples/trident.py` 6/6 (explicit form on the cubic to 1.0e-15; legs to +-infinity on either side of x = 0 and to +infinity as |x| grows; x^3 + 1 crosses y = 0 once, x^3 - x^2 - 2x + 1 three times at -1.2470, 0.4450, 1.8019; gap to the parabola = d/x at 10, 100, 1000; projective double point at [0:1:0] with tangents X = 0, Z = 0, d = 0 splits into x(y - parabola); 1 s).
- 2027-01-02: `examples/serpentine.py` 6/6 (cot, tan and function forms on the cubic to 2.6e-16, y -> 0 at infinity; ab(a^2 - x^2)/(x^2 + a^2)^2 matches the slope to 4.1e-11 while the stored (a - x)^2 version misses by 0.74, extrema +-b/2 at x = +-a for a = 0.5, 1.3, 4; page y'' to 3.1e-8, inflections at 0, +-sqrt3 a on y = bx/(4a) to 1.1e-16; both curvature formulas to 3.1e-8; flipped curve = serpentine plus mirror; 1 s).
- 2027-01-01: `examples/bicorn.py` 7/7 (parametric points on the quartic to 1.0e-15; cusps at (+-1, 0) with zero speed and gradient; area 0.746455945438 vs (16 sqrt3 - 27) pi/3; length 5.056530032 vs 5.0565300; |page curvature| to 1.8e-8, sign right for |t| < pi/2, flipped beyond; tangential angle t + atan((sqrt7 - 4)tan(t/2)) - atan((sqrt7 + 4)tan(t/2)) to 1.6e-11, the stored expression = that / (6t); 1 s).
- 2027-01-01: `examples/devils_curve.py` 6/6 (polar and parametric forms on the quartic to 4.6e-16; crunode tangents y = +-1.414214 x; a = 1, b = sqrt2 lobes reach |y| = 1 (vertical), a = 1.3, b = 0.7 reach |x| = 0.7 (horizontal); a = b gives circle plus diagonals to 1.4e-14; lobe-area formula vs polar integral equal to 9 digits for 4 parameter pairs, -> pi M^2/2; 1 s).
- 2027-01-01: `examples/bifolium.py` 6/6 (polar points on the quartic to 1.4e-17, mirror symmetry exact, degree 4 along rays; a x^2 y leads at the origin, tangent x = 0 doubled; area 0.0981747704 = pi/32, the page's 0.10; construction points fit A = 1.000000000000 = 4d with residual 1.0e-17; turned 90 deg it is Kepler's folium b = 0, k = a/4, to 1.7e-17; 7 s).
- 2027-01-01: `examples/quadrifolium.py` 7/7 (polar points on the sextic to 6.7e-16 and on the turned form to 7.8e-16, fourfold symmetry exact; (F + a^2(x^2 - y^2)^2)/h^4 -> 0 with tangents 45 and 135 deg, four passes through the origin; area 1.5707963260 = half the circumcircle; length 9.6884482197 vs 8E(3/4) = 9.6884482205; rational points on the sextic to 1.6e-15, x(s)(1 + s^2)^3 a degree-6 polynomial; hypotrochoid 2, 3/2, 1/2 on the rose to 7.8e-16; 8 s).
- 2027-01-01: `examples/bullet_nose.py` 6/6 (parametric and explicit forms on the quartic to 3.7e-16, asymptotes x = +-a, zero projective gradient at the three vertices, node slopes +-b/a; 400-term C(2n, n) series vs z/sqrt(1 - 4z^2) to 8.9e-16, branches = 2b f(x/(2a)) to 2.2e-16 while the added form misses by 2.22; y'' changes sign only at x = 0 on each branch, both points at infinity are double points; hyperbola reciprocals on the curve to 4.3e-16; area 0.8 = ab; 1 s).
- 2027-01-01: `examples/quartic_zoo.py` 7/7 (14 random points: null space 1, 15 points: none; 14 ampersand points give its coefficients to 1.4e-14; ampersand singular at (0, 0), (1, +-1) with Hessian dets -228, -132, -132; bean and bow singular only at the origin with zero Hessian, lowest terms -x(x^2 + y^2) and y(x - y)(x + y); bicuspid cusps at (1, +-1), eta^2/(-xi^3/2a) = 0.9999; cruciform from ellipse reciprocals to 5.1e-16, projective gradient 0 at the three vertices, 1000 right triangles on the a = b = h cruciform to 7.8e-16; 4 s).
- 2027-01-01: `examples/kappa_curve.py` 7/7 (parametric and polar on the quartic to 7.1e-16; x -> a with (a - x)/(a eps^2/2) = 1.000000 as y -> infinity; zero gradient at the origin, branches y = +-x^2/a; slope formula to 1.1e-14; page curvature off by 1.998 at theta, matching to 1.6e-15 at 90 deg - theta, 2/a at the origin; page tangential angle = -psi to 1.7e-16; area 0.785398163397 = pi a^2/4; 1 s).
- 2027-01-01: `examples/piriform.py` 6/6 (parametric points on the quartic to 7.8e-16, zero speed at the cusp, |y| ~ x^1.5 ratio 0.9999997 at x = 1e-6; area 2.1991148574 vs pi ab, centroid 1.25a, teardrop area pi/2 and centroid -1/4; longest chord at x = 1.5000000, 1.818653347947 = 3 sqrt3 b/2; MathWorld curvature vs exact derivatives 1.7e-12, inflections at sin t = -0.36602 vs (1 - sqrt3)/2; Ferreol points on the quartic to 5.6e-16; 4 s).
- 2027-01-01: `examples/trifolium.py` 6/6 (polar points on the quartic to 5.6e-16, 120 deg and mirror invariance; 37 lines through the origin with a triple root there and the fourth at a cos(3 phi) to 6.7e-16, tangents 30/90/150 deg; area 0.7853981625 vs pi/4, leaf pi/12, length 6.6824466093 vs 6E(8/9) = 6.6824466103; Kepler folium b = a, 0, 4a residuals <= 7.0e-14; hypotrochoid 3/2, 1, 1/2 on the rose to 4.4e-16; deltoid pedal r = cos(3t + 180 deg) to 7.1e-12; 1 s).
- 2027-01-01: `examples/tschirnhausen_cubic.py` 6/6 (parametric points at angle 3 atan t to 4.4e-16 and radius sec^3(theta/3) to 1.2e-15, speed 3a(1 + t^2) to 9.6e-9; one node at (-8, 0) with 60.000000000 deg inside, curvature numerator >= 18, peak at the vertex; tangent triangles equilateral to 9.9e-14 on 7 lines; negative pedal r cos^3(theta/3) = 1 with spread 1.2e-14, pedal back on y^2 = 4a(a - x) to 1.8e-15; 1651-point double-speed chase off the cubic by 1.3e-6; 3 s).
- 2027-01-01: `examples/quadratrix.py` 6/6 (crossings on x = (2a/pi) phi cot phi to 3.3e-16, endpoint 0.6366197724 = 2a/pi; thirds and fifths of 20, 45, 72, 89 deg read off the trace within 6.7e-4 deg; rectangle and geometric-mean square 0.7853981634 = pi/4, doubled square 3.1415926536; area 0.44127120 = (2 ln 2)/pi; inverse r phi / sin phi = 1.5707963268, spread 1.6e-15, inverting back to 6.8e-13; 1 s).
- 2026-12-31: `examples/kampyle.py` 5/5 (parametric points on the quartic to 8.6e-16 and on r = a sec^2 to 6.6e-16, both mirrors on the curve, quartic negative on 641601 grid points with 0 < |x| < a; curvature changes sign at (1.592171, +-1.12584) vs a sqrt6/2 = 1.592168, a sqrt3/2 = 1.125833; Catalan series error 4.7e-2 -> 8.9e-16 in 25 terms at x = 2a; gap to x^2/a - a/2 times 8x^2/a^3 = -1.00001 at x = 300a; 1 s).
- 2026-12-31: `examples/semicubical_parabola.py` 6/6 (cubic null space 1.3e-16 then 5.0e-3, tangent zero only at t = 0, scaling by a^2 to 4.4e-16; tangent chords meet again at -0.2, -0.5, -0.85 = -t/2; length to (4, 8) 9.073415 = (8/27)(10^1.5 - 1); evolute of y = x^2 on (Y - 1/2)^3 = (27/16) X^2 to 9.3e-13; bead depth rate 1.500000 per s, off a straight line by 1.2e-10, 45-degree chute 0.676; 1 s).
- 2026-12-31: `examples/hippopede.py` 5/5 (six torus sections fit the hippopede to <= 8.9e-16 relative with c = 4ab, d = 4b(a - b); free quartic null space 2.3e-16 then 6.6e-2, top part 1 : 2 : 1, odd terms <= 2.7e-15; ovals stay 1.000 and 0.490 from O, figure eights cross at 54.73/125.27 and 45.00/135.00 deg as predicted; Booth's oval convex from d/c = 0.5000000; 1 s).
- 2026-12-31: `examples/fermat_spiral.py` 6/6 (no self-crossings in 11999 points of both branches, spacing x r 1.53936 -> pi a^2 1.53938; curvature ~ r^1.000 at the origin, slope angle falling 88.85 -> 0.955 deg; four stripes 9.672212 = 2 pi^2 a^2, first turn 4.836106 = pi^2 a^2; inverse r^2 phi = 1/a^2 to 4.0e-15, lituus |y| <= 1.4e-3 as x reaches 1.4e6; golden angle spacing CV 0.014 against 0.13 to 0.58, neighbour steps 34, 55, 89; 1 s).
- 2026-12-31: `examples/hyperbolic_spiral.py` 6/6 (|y - a| <= 1.7e-5 for phi <= 0.01, 72 turns stay 2.0e-3 from the pole, pitch angle 2.9 -> 78.7 deg as r grows; inverted Archimedean and projected helix r phi spread 8.0e-16 and 5.6e-16; RK4 inverse-cube orbit keeps r phi = 1 to 5.6e-12 over phi 0.84 -> 9.97 with energy h^2/(2a^2); sector area / (r1 - r2) = 0.500000000; rolling pole's tangent segment 1.000000, spread 1.3e-6; 1 s).
- 2026-12-31: `examples/watt_curve.py` 6/6 (sextic null space 1 at <= 4.1e-16 on three sets, no quintic; empty for a > b + c and c > a + b, reaches O for b < a + c, 1.5 away for b > a + c; b = a + c: two branches touching with a vertical common tangent, quadratic part a perfect square, multiplicity 2 rather than the page's quadruple point; lemniscate (x^2+y^2)^2 = 2.000000000 (x^2 - y^2) after removing the circle, Booth fit 5.3e-15, d = 0 tangent slope <= 0.001; double points and acnodes at +-d, two ovals off the axis; gap to tangent x^5.08 and x^5.07 when a^2 = b^2 + c^2, x^3.14 otherwise; 7 s).
- 2026-12-31: `examples/cartesian_oval.py` 5/5 (4000 points of both ovals on one quartic, null space 1 at 2.5e-16 with next 1.3e-2, no cubic; m = 1 conic fit 2.6e-16, P = Q circle a/(1+m); ovals nested and disjoint, a focus inside both; third focus R = -5.400000 and -1.666667 on two sets, matching (a^2 - m^2 c^2)/(c(1 - m^2)), oval fits 8.9e-15; limacon with foci at the pole and (a^2 - b^2)/(2a) to 4.4e-16; 41 refracted rays miss Q by 1.1e-16, sphere of the same vertex radius spreads 0.366; 6 s).
- 2026-12-31: `examples/limacon.py` 5/5 (equal-circle roulette fits to 9.8e-16 with b = 2R, a = 2d; circle round one of half its radius fits to 2.7e-16 with a = 2R, b = d; pole crossings 2 for b < a, cusp speed 1.2e-16, 2 inflections for a < b < 2a and 0 from 2a; rose r = cos(theta/3) is b/a = 0.5; area 2.7017697 = pi(b^2 + a^2/2), loops by shoelace; perimeter vs 4(a+b)E(k) to 3.6e-11; pedal, conchoid, inverse conics b/a = 1/e and the envelope all fit to 1.3e-15 or better; 10 s).
- 2026-12-31: `examples/kaleidocycle.py` 5/5 (same twist sign: 31 closed six-rings, all folded; alternating: 13, all (p, q, p, q, p, q) and on cos p + cos q + cos p cos q = 0 to 2.2e-13; closure along the loops 3.0e-15; rank 5, null space 1 for six, 3 for eight, 5 for ten; top face runs through all 4 faces of every tetrahedron, 0/2/4 always agree; full turn up to L/a = 1.1548 vs 2/sqrt3, regular tetrahedra overlap by 0.222a; eight-ring gap 0.5000, 0.2929, 0.1000 = a - L/2 with no overlap; 38 s).
- 2026-12-31: `examples/strophoid.py` 5/5 (points on y^2 (a + x) = x^2 (a - x) to 4.2e-16 relative, right angle at A to 1.4e-12, branches within 2.0e-6 of x = -a; loop 0.4292037 and asymptote area 3.570796 as predicted; oblique: right angle to 3.2e-11, crunode tangents 30 and 120 deg, far points along 60.0 deg; circle case: two circles fitted to 1.1e-15 through O and A; 12 s).
- 2026-12-31: `examples/nephroid_caustic.py` 5/5 (rolled nephroid: 2 cusps, length 24.00000000, area 37.69911184 = 12 pi; parallel-light envelope within 2.3e-5 of the nephroid with a = R/4, brightest pixel (0.517, -0.003); rim-source envelope within 2.1e-5 of the cardioid with a = R/3, cusp (0.333, 0); chord envelope a = 0.2500 within 1.6e-4; evolute doubled and turned within 1.5e-7; 70 s).
- 2026-12-30: `examples/folium.py` 5/5 (cubic residual 2.7e-15, loop leaving the origin at 0.0004 deg and returning at 89.9995 deg, (1.5, 1.5) at t = 1; implicit vs parametric slope 3.1e-5 rad, highest loop point (1.259921, 1.587401); loop area 1.50000000, wings to the asymptote 1.49962; fitted stretch 1.7321 with b = 1.41421, residual 4.8e-7; trisectrix angle ratio 3.000000000000; 11 s).
- 2026-12-30: `examples/witch_of_agnesi.py` 5/5 (construction on 8a^3/(x^2+4a^2) to 4.4e-16; largest |curvature| 1.000000 at the vertex, tail peaks 0.1848 at +-2.233; inflections +-1.1547 at 0.7500 of the height; area 4.000000x circle, solid 2.000000x torus; rectangle 4.00000 x 1.00000; equal-spacing error 0.62 -> 59.82 from degree 6 to 20, Chebyshev 0.264 -> 0.015; ray hits within 0.0037 of the density, running mean wandering 1.521 vs 0.00186 Gaussian, median -0.0001).
- 2026-12-30: `examples/deltoid.py` 5/5 (3 cusps, area 6.28318531 = 2 pi a^2, length 16.00000000, nearest point 1.000000000 a; 489 tangents of inside length 4.00000 with midpoints on radius a, tangency point turning twice per turn of an end; all 360 half-degree directions inside pi L^2 / 8; Simson feet collinear to 6.7e-16, envelope 0.50000..1.50000 R from the nine-point centre with 3 cusps).
- 2026-12-30: `examples/reuleaux.py` 5/5 (caliper width spread <= 9.7e-9 for Reuleaux 3/5/7-gons and a support-function body, plain triangle 0.866..1; corner 119.985 deg from the sampled outline; inradius + circumradius 1.000000; perimeters 3.1415926..3.1415927; area 0.7047709 = (pi - sqrt 3)/2, smallest against pentagon 0.75850, heptagon 0.77194, disk 0.78540 and 200 random bodies >= 0.77735; rotor sweep 98.73% vs page 98.8%; board spread 3.8e-9, axle bounce 0.1547 three times per turn; 11 s).
- 2026-12-30: `examples/lemniscate.py` 5/5 (focal product c^2 to 2.0e-15, tangent 45.0000 deg, loops enclose 2.00000000 = a^2; inverted hyperbola a^2 = 1 to 1e-12; six sinusoidal spirals each on its own equation to 1e-15; Watt residual 5.8e-15 with foci at the pivots; (2r, r) torus slice a = 2 sqrt 2 r, (3r, r) residual 13.2; length 5.244115108582 vs 2 varpi 5.244115108584).
- 2026-12-30: `examples/conchoid_cissoid.py` 5/5 (projection locus within 1.7e-4 and inverted parabola within 2.0e-4 of the difference curve, y^2 (2a - x) = x^3 to 1.3e-15; pedal residual 6.7e-15 with asymptote x = -c, rolling trace 5.4e-14; cube root of 2 to 12 digits with equal mean proportionals 0.793700526; trisection max error 1.1e-16 rad; inner-branch crossings 2/0/0 for d = 1.6/1/0.6 a; area 9.42477796 = 3 pi).
- 2026-12-30: `examples/involute_gears.py` 5/5 (string length vs arc 3.6e-15, normal line at rb; 18:30 ratio 0.60000 with transmission error 7.1e-6 m over a pitch, contact points within 8.4e-3 m of a line at 19.98 deg, 8.458 and 14.097 from the centres; centres 2% apart: error 4.5e-6 m, line at 22.87 vs 22.89 deg; straight upper flanks 2.4e-2 m; rack 9.00000 per radian; 87 s).
- 2026-12-30: `examples/brachistochrone.py` 5/5 (to (1, 1): cycloid 0.58290 s = phi_end sqrt(r/g), quarter circle 0.59196, parabola 0.59492, line 0.63855; 30-segment search to (2, 1) 0.31% slower than the cycloid with joints within 0.023; tautochrone times from 9 heights equal to pi sqrt(r/g) within 4.4e-10, a circle of the same bottom curvature 1.0034..1.0718 s; sin(theta)/v spread 3.6e-6).
- 2026-12-30: `examples/catenary.py` 5/5 (chain gap to the catenary 2.65e-2, 6.54e-3, 1.63e-3, 4.07e-4 for N = 10..80, ratio 4.00; parabola with the same sag 0.184 off; horizontal tension 3.4056 vs w a 3.4057, link tension vs w y 4.7e-5; involute tangent length a to 6.8e-9; rolled parabola focus on f cosh(X/f) to 2.3e-7; square-wheel centre height range 6.7e-16 b, against 0.4142 b on a flat road).
- 2026-12-30: `examples/euler_spiral.py` 5/5 (max |kappa - 2s| 1.8e-6 on [0, 6]; limit (0.62666, 0.62666) within 1.2e-6 after the tail term; transition curvature steps 1e-5 per sample vs a 0.025 jump without the clothoid, dkappa/ds = 2; knife edge I(0) = 0.25, peak 1.3704 at v = 1.217, Cornu distance form equal to the integral).
- 2026-12-30: `examples/spidron.py` 5/5 (central hexagon radius 0.577350 at 30 degrees; equilateral sides 1/sqrt3 and isosceles base 1 with a 120-degree apex; thirds of the area each; 96 triangles in 8 levels cover the hexagon once with share 0.99984758 = 1 - 3^-8; arm of 16 alternating triangles turning 30 degrees and shrinking 0.577350 per level; spidron and hornflake halves never overlap).
- 2026-12-30: `examples/polyhexes.py` 5/5 (fixed 1, 3, 11, 44, 186, 814, 3652, 16689; free 1, 1, 3, 7, 22, 82, 333, 1448; one-sided 1, 1, 3, 10, 33, 147, 620, 2821; holes 1, 2, 13 at n = 6, 7, 8; stabilisers agree with the classes and orbit sums reproduce the fixed and one-sided counts; up to n = 6 our classes are 2 / 3 / 9 / 9 / 23 / 69 plus one 3-fold-only hexahex, which differs from the page's symmetry table).
- 2026-12-30: `examples/ammann_beenker.py` 5/5 (1521 accepted points within radius 20 all mapped onto accepted points by the 45-degree map, none on the window edge; 6512 tiles all unit squares or 45-degree rhombi, random points covered exactly once; 984 squares and 1392 rhombi within radius 25, ratio 1.4146; vertex density 1.1986 vs 1.2071; 6 vertex stars with 3..8 edges).
- 2026-12-30: `examples/rep_tiles.py` 5/5 (rep-4/rep-9 splits: L-tromino 1/4, L-tetromino 4/14, P-pentomino 2/5; all 30 re-checked as exact covers; 6 chair splits give 4096 trominoes filling the 64x chair exactly; orientation shares 0.2422, 0.25, 0.25, 0.2578, two children keep the parent's orientation).
- 2026-12-30: `examples/sierpinski_curves.py` 5/5 (XF and A/B systems trace the same path for orders 1..9, 3^n segments, no point revisited; even orders end at (1, 0), odd at (0.5, 0.866), 60 degrees apart; order 10 meets exactly 3^k level-k triangles for k = 1..8; closed curve shares 0.6471 .. 0.4199 for orders 1..7, extrapolated 0.4167 = 5/12; length growth 1.714 .. 1.992).
- 2026-12-29: `examples/pinwheel_tiling.py` 5/5 (all children of 156 splits are exact 2:1 right triangles of area 1/5; four meet at the long leg's midpoint; each child turned by arctan(1/2) or its complement; 60,000 random points each in exactly one of 625 tiles; distinct directions 4, 13, 22, 32, 38, 48, 54, 64 over generations 1..8, every 30-degree sector reached but unevenly).
- 2026-12-29: `examples/rauzy_fractal.py` 5/5 (tribonacci lengths; frequencies 0.543689, 0.295598, 0.160713 match 1/b^k; radius 0.6529 at 10^4 points vs 0.6576 at 2.56 million; piece area shares 0.5421, 0.2961, 0.1618 with 0.6% shared pixels; lattice translates cover 99.5% of a window exactly once; area 0.6125 vs cell 0.6063).
- 2026-12-29: `examples/zeckendorf.py` 5/5 (every n <= 3000 has exactly one representation and greedy finds it; the page's examples hold; strings without "11" of length m number F(m+2); 5000 Fibonacci codes decode from one 211,144-bit stream; every integer in [-3000, 3000] has one negafibonacci representation, 24 -> 100101001; Knuth's product commutative and associative over 64,000 triples).
- 2026-12-29: `examples/kolakoski_sequence.py` 5/5 (10^7 terms; 6,666,659 run lengths equal the sequence; no cube with period up to 300 in 10^6 terms; density of 1s 0.500005 at 10^7, below the 0.500080 bound; 344 blocks of length 2..12 all appear reversed; stage lengths each the sum of the stage before).
- 2026-12-29: `examples/calkin_wilf_tree.py` 5/5 (1,048,575 nodes, all distinct and reduced, all 139 reduced p/q with p+q <= 21 present; 100,000 terms equal fusc(n)/fusc(n+1), Newman's step 0 mismatches in 20,000; 65,535 nodes match bit-reversed Stern-Brocot; hyperbinary counts match to n = 600; index 1081 gives 53/37, 3/4 at index 14).
- 2026-12-29: `examples/fibonacci_word_fractal.py` 5/5 (words to n = 26 have Fibonacci lengths and match 0->01, 1->0, density of 1s 0.381966; 28,657 steps visit 28,658 distinct points with no reused edge; end-to-end ratio over three orders 2.4142, 2.4172, 2.4159 vs 2.4142; box-counting slope 1.640 vs 1.6379).
- 2026-12-29: `examples/ford_circles.py` 5/5 (279 fractions with q <= 30: 555 tangent pairs, 38,226 disjoint, 0 overlapping, 0 mismatches with the Farey test; F_5, F_8, F_13 have 11, 23, 59 terms with all neighbours tangent; 555 Descartes triples exact; area sum to q = 100,000 is 0.8722840410 vs 0.8722840411).
- 2026-12-29: `examples/bertrand_paradox.py` 5/5 (1 million chords each: 0.3339, 0.4997, 0.2496; 255,584 straws: 0.4999; on a smaller off-centre circle: endpoints 0.4808, radial 0.4991, midpoint 0.4015, straws 0.5017; mean chords 1.2744, 1.5707, 1.3333 vs 4/pi, pi/2, 4/3).
- 2026-12-29: `examples/buffon_needle.py` 5/5 (2 million drops: l/t = 0.5, 0.833, 1 give 0.31832, 0.53046, 0.63600 vs 0.31831, 0.53052, 0.63662; circle always 2 crossings, zigzag and spiral within 0.4% of 2L/(pi t); Lazzarini needs exactly 1,808 crossings, probability 0.0137, while 3,408 throws have a typical error of 0.051; grid P(A) 0.3187, P(A, not B) 0.2389, variance ratio 2.223).
- 2026-12-29: `examples/spherical_harmonics.py` 5/5 (49 functions to degree 6, Gram error 6.4e-14; Laplacian ratio within 2.6e-7 of -l(l+1); nodal counts l - |m| latitude and |m| meridian for five samples; 4 pi sum per degree 1, 3, ..., 13 with spread 4e-15; our probe's projection error 0.78, 0.52, 0.40 ... 0.24 for degree 0 to 6).
- 2026-12-29: `examples/polyiamonds.py` 5/5 (free counts n = 1..8: 1, 1, 1, 3, 4, 12, 24, 66, one-sided 1, 1, 1, 4, 6, 19, 43, 120; smallest asymmetric 5, smallest 3-fold without mirror 7; 6 x 6 rhombus: first tiling in 0.9 s, all 624 in about 65 s, 156 distinct under its 4 symmetries).
- 2026-12-28: `examples/soma_cube.py` 5/5 (2 tricubes and 8 tetracubes up to rotation, 7 non-box pieces with 27 cubes and one mirror pair; 11,520 raw fillings in about 85 s, 240 distinct; the T piece on exactly 2 corners in every filling; 11,520 x 96 self-rotations = Parker Brothers' 1,105,920 under our reading).
- 2026-12-28: `examples/ames_room.py` 5/5 (corners off their rays 4.6e-17; walls flat to 1e-15 m with the collineation vs floor 0.243 m and ceiling 0.213 m off-plane with corner sliding; peephole render difference 0.0000, from 0.6 m aside 0.086; same 1.7 m person 16.5 vs 10.3 deg, ratio 1.60 vs depth ratio 1.58; far floor corner 1.28 m lower).
- 2026-12-28: `examples/hinged_dissection.py` 5/5 (EH = 0.658037, EH^2 = sqrt(3)/4; piece areas sum to 0.433013 with no double cover; of 64 quarter-turn hinge settings only 180/180/180 makes a 0.6580 x 0.6580 square, next best fills 0.799; of 8 turning-direction choices only +-- swings with no overlap, the others overlap by 0.05 to 0.14).
- 2026-12-28: `examples/pentomino_tiling.py` 5/5 (63 fixed, 18 one-sided, 12 free pieces; tilings 3 x 20: 2, 4 x 15: 368, 5 x 12: 1,010, 6 x 10: 2,339, 8 x 8 with 2 x 2 hole: 65, all equal to the published counts; about 200 s in pure Python, so its time budget is 600 s).
- 2026-12-28: `examples/peyote_stitch.py` 4/4 (24 x 40 chart: mean error 0.056 offset-aware vs 0.073 square-grid; flat passes 5,5,5,5 at 10 wide vs 6,5,6,5 at 11 wide; tube passes close after 6 of 12, 13 of 13, 10 of 20, 21 of 21 beads).
- 2026-12-28: `examples/hexaflexagon.py` 5/5 (10-triangle strip: 3 of 512 hinge sets close into a hexagon, all every third hinge, layers 1, 2, 1, 2, 1, 2, gluing determinant -1.00; 19-triangle strip: 681 of 262,144 sets pass the footprint test, 18 stack 3 deep in every sector with at least 8 folds, none of those one-sided; flexing itself untested).
- 2026-12-28: `examples/magic_lantern.py` 5/5 (200 mm lens, screen 4 m: traced magnification -19.00 vs -d_i/d_o -19.00, rays from one slide point within 0.00 mm; rails 2 to 8 m: brightness ratio 18.5 vs (M ratio)^2 18.8; chromatrope rings 11.9 mm/rad vs K/Q 12.0; dissolve mid-point 1.00 by area vs 0.50 by diameter).
- 2026-12-28: `examples/shadow_play.py` 5/5 (lamp at 200 cm: figure 20 cm off casts 41.2 cm vs 41.7 predicted, 60 cm off 52.9 vs 53.6; 6 cm lamp, 40 cm off: 10-90% edge 1.00 cm measured vs 1.03 predicted; 4 mm holes contrast 0.95 at 0.4 mm penumbra, 0.05 at 25.7 mm; filling the 90 cm screen gives 88.8 cm and 20.9 mm penumbra with the lamp at 200 or 400 cm = 1.5 cm x 1.4), under 1 s.
- 2026-12-28: `examples/pietra_dura.py` 6/6 (searched vs random colour error per piece 0.129 vs 0.381 down to 0.008 vs 0.197; rotations bring the total from 0.372 to 0.316; 4 agate pieces with 0 shared stone, error +0.5%; fruit brightness correlation with the shading 0.87 chosen vs -0.18 random; 654 mm of joints show 0.19% at a 0.05 mm gap, 1.93% at 0.5 mm), about 2 s.
- 2026-12-28: `examples/needlepoint.py` 8/8 (thread lengths per stitch: half cross 2.41, basketweave 3.41, continental 3.65, against the source's claim that basketweave uses most; back covered 58% / 100% / 83%; skew half cross 0.79, continental 1.79, basketweave 0.79 deg; basketweave 100 stitches each once, backs all 2 threads; Bargello 96 x 48 covered with steps of 0 or 2; chart error 0.024 / 0.015 / 0.013 / 0.011 at 5 / 10 / 14 / 18 mesh; petal outline 0.078 at 10 vs 0.060 at 20), about 1 s.
- 2026-12-28: `examples/macrame.py` 6/6 (24 cords: 1 piece alternating vs 6 sinnets; cord use longest/shortest 4.0 same groups, 2.4 alternating, 1.0 with roles swapped; 11 x 16 Cavandoli chart as 176 hitches, 66 vertical, each row starting where the last ended; holder 264 cm, vertical cords 16.2 to 33.0 cm; swatch reads back 176/176), under 1 s. Reverse half hitches not modelled.
- 2026-12-28: `examples/smocking.py` 8/8 (flat 96, gathered 32: honeycomb alone stretches to 48, with cable rows 32; tying every 2nd / 3rd / 4th pleat gap gives 48 / 64 / 72 as predicted; stitch slack 0 / 0.5 / 1 gives 48 / 54 / 60; relaxed panel stitches within 0.02 links, link strain median 0.35%, worst 5.0%; width 0.33 of flat; tied gaps 0.02 vs open 2.49, even halfway between rows), about 11 s.
- 2026-12-28: `examples/intarsia.py` 10/10 (circle on white: 2 white strands and 1 blue, from 2 connected areas; carry 32 stitches flat vs 793 in the round; capping carries at 2 stitches turns 3 bobbins into 7; argyle 15 bobbins, 212 with the diagonals knitted in; stranded floats up to 22 stitches; bobbins median 3.7 yd, largest 8.0; render reads back 100%), under 1 s.
- 2026-12-28: `examples/terrazzo.py` 10/10 (749 chips, volume fraction 0.187 vs mean area fraction over 24 depths 0.188; chip share 0.002 at 0.2 mm vs 0.250 in the middle, 90% by 2.18 mm; line fraction 0.261 = area fraction 0.261; mean section diameter 0.7859 D vs pi/4; random packing 0.535 one size, 0.589 two sizes; 12 m floor cracks into bays 1.48 to 1.53 m with L_c 2.85 m, none with dividers every 2.28 m; skipping grits 50 vs 47 passes; grade mix recovered within 0.04), about 25 s.
- 2026-12-28: `examples/zentangle.py` 10/10 (border through all four dots, bowing 1.2%; string ends 607 / 566 / 589 / 638 per side over 300 strings, chi-square 4.6; 5 sections, 6 borders, 0 shared patterns; echo spacing 16.0 px for 16 asked, variation 0.03 as offsets vs 0.44 as scaled copies on a crescent; 159 orbs, closest 29.1 px vs 29, furthest free site 34.6 px; shading rank correlation -1.00 within 2.4 mm; density difference across borders 0.14), about 1 s.
- 2026-12-28: `examples/repousse.py` 10/10 (half-width 11.2 / 8.0 / 5.6 / 4.0 mm on pitch 0.25 / 1 / 4 / 16 N/mm^3, exponent -0.249 vs -0.25; depth per blow 0.086 falls to 0.015 mm; no anneal peak strain 1.13 vs 0.43 annealing every 15, depth 1.26 vs 1.91 mm; thickness 0.481 / 0.400 / 0.306 mm at h/a 0.2 / 0.5 / 0.8, area within 0.2% of pi(a^2+h^2); design correlation 0.997 both sides vs 0.986 back only, vein error 0.117 vs 0.314 mm; liner ripple 0% at 0.5 mm step, 100% at 2 mm; planisher 26.1 to 6.2 um; shading rank correlation 0.92), about 3 s.
- 2026-12-28: `examples/gold_leaf.py` 10/10 (beating stages give 0.221 um if the shoder leaf goes in whole, 0.055 um if quartered, bracketing the quoted 0.1 um; 0.1 um leaf transmits most at 500 nm, reflects red 0.94 vs blue 0.41; decay 47.0 /um = 4 pi k/lambda; leaf overlap of 10 mm closes every gap for 2 mm hand jitter, 2 mm leaves gaps on every panel; burnished half-width 3.9 vs 18.4 deg; shell-gold coverage matches 1 - exp(-na/A) within 0.01; front hue 36 deg, transmitted 176 deg), under 1 s. Gold's refractive index is a rough table we typed in, not checked against measured data.
- 2026-12-28: `examples/cloisonne.py` 10/10 (66 sealed areas for 66 design cells; phi 0.55 gives 0.55 / 0.80 / 0.91 / 0.96 mm, 4 firings to within 0.05 mm = closed form; meniscus rise 0.198 mm in a 3 mm cell, finite differences vs cosh 0.47 um; overfill by the mean pits 193/400 cells, by the worst + 0.01 mm none; red leaking across wire 0 vs 0.11 with no wall; plique-a-jour ruby darker and more saturated with thickness; metal on the face 23.7% vs champleve 60.6%), about 5 s.
- 2026-12-28: `examples/marquetry.py` 10/10 (grain read back within 1.1 deg; partie and contre-partie swap, glue line 0.30 mm for a 0.25 mm kerf; gap 0.25 mm upright, zero at 22.6 deg = atan(0.25/0.6); scorch past the sand line 0.1 / 0.2 / 0.4 / 0.5 mm at 2 / 4 / 8 / 16 s, exponent 0.78; scorch 1.00 at the sand line, 0.03 at 0.5 mm; bookmatch mirror 1.000 vs 0.009; laser offset closes a 0.15 mm beam gap; one-face curvature 0.171 1/m = Timoshenko, balanced 0), about 2 s.
- 2026-12-28: `examples/seal_carving.py` 10/10 (print vs design 0.956, vs mirror 0.624; zhuwen red 0.318 vs characters 0.331, baiwen 0.699 vs ground 0.732, none inside baiwen characters; ground inked over felt 0.96 / 0.20 / 0.00 / 0.00 at 20 / 40 / 80 / 300 um; strokes printed 0.28 on a hard table vs 0.95 on felt for a 28 um warp; impressions without re-inking 0.95, 0.53, 0.00; border ring closed, open after one chip; mixed seal halves 0.97 / 0.00; dry paste tone 0.35 vs 0.79 with variation 0.30 vs 0.18), about 1 s.
- 2026-12-27: `examples/ink_wash.py` 10/10 (tip load centre 0.92 vs edges 0.66; side load edges 0.46 vs 0.78; draining stroke 0.99 to 0.33; white share slow-wet 0.00 vs fast-dry 0.37, 0.00 in the first fifth to 0.69 in the last; streak correlation along 0.37 vs across 0.19; edge 6 px on paper vs 1 px on silk and 5 px drier; wet-on-wet join 6 px vs 2 px onto a dried wash; pressure 21 vs 35 px), about 3 s.
- 2026-12-27: `examples/copperplate.py` 10/10 (open-tine width matches h0 + s |cos(phi - 55)| to 0.1 px at six directions; stem axis 56.6 deg; l 3.00 x-heights high, p 1.87 below; downstroke 7.8 vs upstroke 1.5 px; straight holder at 85 deg keeps 0.89 of the shade, as predicted; swell centred at 94/210 with 2 and 0 px ends; dry share 0.00 at 40 px/s vs 1.00 at 160 px/s; ink 0.33 / 0.22 / 0.15 at x-height 40 / 60 / 90 px), under a second.
- 2026-12-27: `examples/broad_nib.py` 10/10 (width law worst error 0.44 px on a 20 px nib; at 30 deg thinnest 30 deg, thickest 120 deg, vertical 17.8 vs horizontal 10.3 px; o thinnest at 122 and 134 deg for 30 and 45 deg pens; n inked height 54 px = 4 w + w sin 30; ink in the x band 0.56 / 0.43 / 0.35 / 0.26 at 3 / 4 / 5 / 7 nib widths; 45 deg evens verticals and horizontals 14.3 / 14.3 px; 0 deg and 90 deg hairlines 0.28 px; twisting nib 20.0 to 4.7 px), under a second.
- 2026-12-27: `examples/sgraffito.py` 10/10 (middle-coat outline 0.865 / 1.500 / 2.600 mm at 30 / 45 / 60 deg vs t tan(theta); visible width 1.00 / 2.20 / 4.20 mm at depth 1.4 / 2.0 / 3.0 mm; shallow cut red only, deep cut red and grey; frieze autocorrelation at 40 px; 50% contrast after 40 vs 80 years for 0.5 vs 1.0 mm top coat; mean chip 2.0 / 5.6 / 49.3 cells and chipped area 0.25 / 1.70 / 21.08 per edge cell at hardness 0.3 / 0.6 / 0.8; slipware luminance ratio 2.15), about 1 s.
- 2026-12-27: `examples/pyrography.py` 10/10 (450 C at 1 to 8 mm/s: tone 0.90 to 0.39, scorch width 0.7 to 0.5 mm; +50 C beats half speed, 0.53 vs 0.39 from 0.26; held dot 0.9 x 0.7 mm along the grain; pine matches maple's 450 C tone at 367 C; stripe variation pine 0.38 vs basswood 0.04; shading scale 0.73 to 0.14; 8x load 1.3 vs 0.5 mm; start blob 0.87 vs 0.53), about 11 s. Widths are on a 0.1 mm grid.
- 2026-12-27: `examples/anthotype.py` 10/10 (yellow dye fastest under blue light, blue under orange, pink under yellow; red dye 0.0343 behind blue glass vs 0.00328 behind red; positive print rank correlation 1.000; beet 32 h fitted, turmeric 43.7 h, coat 0.2 vs 1.6: 26.7 vs 39.5 h; yellow:blue mix 1.00 to 1.51 after 16 h; display contrast 0.675 to 0.186 at 30 days and 0.006 at 90; pH 3 red bleaches under blue glass, pH 10 blue under red; step wedge 6 vs 11 distinguishable steps), about 1 s.
- 2026-12-27: `examples/mokuhanga.py` 10/10 (glazes commute, yellow plus Prussian gives rgb 0.06 0.26 0.07, opaque order difference 0.84; 40 sheets x 6 blocks: worst block-to-block shift 0.156 mm, mean 0.061 mm; straight mark at 2/3 vs 1/6 across: 0.065 vs 0.292 mm; mark carved 0.1 to 0.4 mm off line turns the sheet 1.41 to 5.65 arcmin vs h/s 1.36 to 5.43; ichimonji 10-90% width 26 px for a 40 px brush, dry 0, streaks 0.021 vs 0.243; o-bokashi 74 px; futa-iro red to blue steadily; abraded edge 11 px vs cut 1 px, predicted 8), about 6 s.
- 2026-12-27: `examples/drypoint.py` 10/10 (line weight 114 to 9 um as the needle goes from 20 to 85 deg, x1.44 over hand pressure 0.5 to 2; burred 103 vs upright 9 um; ink held 1330 vs 90 um^2, 77% outside the scratch; pressure 0.3 to 4 gives 55 to 120 um; heavy line 15 good impressions with fitted wear, light line 4, pressure 2 gives 7, steel-faced 297; picture after 30 impressions: drypoint 0.73 to 0.35, etched 0.74 to 0.74; hatching 450 to 120 um gives tone 0.19 to 0.75), about 2 s. White-centre lines and wiping direction untested.
- 2026-12-27: `examples/monotype.py` 10/10 (25% of the ink left after the first print; mean tone 0.816 / 0.379 / 0.114 for print, ghost, third, ghost correlation 0.981; dark field 0.90, rag line 0.60, brush streak 0.00; brush across 0.45 vs along 0.00; trace line 0.547, paper 0.016, hand smudge 0.154; monoprint lines inked in all four prints, painted areas correlate 0.18; spoon pressure 0.252 to 0.734; mirror 0.999 vs 0.464; film 0.25 to 4.0 saturating 0.430 to 1.000), under a second.
- 2026-12-27: `examples/gyotaku.py` 10/10 (direct print matches the mirrored fish 0.955 vs 0.681 unmirrored, indirect 0.907 vs 0.689; scale ink correlation 0.415; inked share 0.978/0.816/0.520/0.270 at bending radius 1/4/16/64; eye 0.132 vs 0.900 around it; fin rays 0.892 vs membrane 0.631 with a light press; tampo dabs 0.458/0.914/0.999/1.000 at 5/20/60/150; scale gaps 0.31/0.90/1.00 inked at ink film 0.25/0.5/0.8; no ink outside the fish), about 7 s.
- 2026-12-27: `examples/lithography.py` 10/10 (pressure wedge column tone within 0.027 of pressure; tone 0.25/0.50/0.75 at pressure 0.25/0.5/0.75; wet stone inks only the grease, dry stone inks all; direct print matches the mirrored drawing 0.998, offset matches the drawing 0.998; 21 tone levels on grain vs 2 on a polished stone; chromolith colour error 0/0.012/0.023/0.036 at 0/2/5/10 px shift; solid 1.000, half 0.501; coarse grain texture 0.396 vs fine 0.196), about a second.
- 2026-12-27: `examples/tatting.py` 10/10 (both notations from the page parse to R 5-5-5-5 with 3 picots; 20-stitch ring radius 3.183 W with picots at stitches 5/10/15; medallion joins exact, neighbour gap 5.11 W; side-join residual crosses zero at 36 stitches; 12-stitch chain over 8 W bows to radius 4.011 W, 171.4 degrees; repeat has 64 ds, 8 picot places, 1 join; rings closed, chains open; 6-fold symmetry), under a second.
- 2026-12-27: `examples/chainmail.py` 10/10 (link test on chain, side-by-side and stacked rings; European 4-in-1 inner rings all degree 4, links only between neighbouring columns; closest centre-lines 0.535 radii, our aspect ratio 2.74; Japanese square 4-in-1 flats 4 / connectors 2; hexagonal 6-in-1 flats 6 / connectors 2; 30% rings removed keeps 0.88 vs 0.50 in the largest piece; 16.7 kg/m^2 at 1.2 mm wire on our geometry; lean 0 links nothing), a few seconds.
- 2026-12-27: `examples/friendship_bracelet.py` 10/10 (four knots per BraceletBook; candy stripe single colour per diagonal, a string crosses in 7 rows; all-forward period 16 rows on 8 strings; chevron rows palindromic; FB/BF lettering 100% on 16 strings with no string moving; greedy F/B 76.8% with 272 same-colour meetings; diamond rows palindromic; rows alternate 4 and 3 knots), under a second.
- 2026-12-27: `examples/aquatint.py` 10/10 (rosin cover 0.172/0.375/0.611/0.845 vs 1 - exp(-n a / A); one constant fitted to 50% at 45 s gives 0.417 at 30 s and 0.546 at 60 s; predicted 30 min tone 1.000; 1 h and 24 h both 1.000 while the bite is 24 times deeper; five-band stop-out lands 0.255/0.49/0.699/0.853/0.955 for 0.25/0.5/0.7/0.85/0.95, the stopped-out band white; coarse rosin grain std 0.335 vs fine 0.113 at 50%; sugar-lift strokes 0.85 dark, outside white; first minute +0.44, last ten minutes +0.000), a few seconds.
- 2026-12-27: `examples/mezzotint.py` 10/10 (pitted area 0.70/0.91/0.98 after 1/2/3 passes vs 1 - (1 - p)^n; mean ink 0.55/0.80/0.96/1.00 after 2/4/8/16 passes; burnished square prints white; naive scraping error 0.429, step-wedge calibrated 0.007; mid-tone angular energy peak/mean 1.42 vs hatching 18.0; 50% tone grain 0.008 at 120 tpi vs 0.019 at 45 tpi; darks lose 0.003 over 20 impressions and fade 10% after 110 at our assumed wear; additive build error 0.049), a few seconds.
- 2026-12-27: `examples/faraday_waves.py` 10/10 (dispersion law gives 0.2306 m/s at 1.702 cm vs the page's 0.23 m/s and 1.7 cm; Mathieu bands at q = 0.15 centred on a = 1 and 4; trace -2.22 in the first tongue, +2.11 in the second; simulated mode peaks at 0.503 x the drive frequency; damped onset q_c = 1.00-1.02 x 2 gamma; 20/60/120 Hz drives select 23.7/8.6/5.2 mm waves; stripes and squares give 2 and 4 Fourier peaks, squares repeat after 2 pi, the 8-fold pattern does not within 40 px; N-fold patterns invariant under pi/N turns), about 10 s.
- 2026-12-27: `examples/pythagoras_tree.py` 10/10 (2^n squares of side 2^(-n/2) and area 1 per iteration; corners meet around right triangles with a^2 + b^2 = c^2 for 45 and 30 degree trees; depth-20 box 5.9941 x 3.9971 inside 6 x 4; first overlap at iteration 5 (area 1/64); half-angle 30 keeps unit squares and overlaps at iteration 4; half-angle 90 has no overlap, area 1.998 at 9 iterations; raster union 10.92 / 13.13 / 14.59 at depth 12 / 17 / 22 against the page's 14.613; asymmetric tree leans, box centre x -0.605), about 9 s.
- 2026-12-27: `examples/brians_brain.py` 10/10 (single-cell rule incl. dying blocking births; 2 on + 2 dying ship at 1 cell per tick; 2 x 2 block diamond with L1 radius t+1 and 4t+4 on cells to tick 100; census of 19683 3 x 3 seeds: 9619 die, 6528 become one ship, 3536 don't repeat within 19 ticks, no still life or oscillator; ships at c orthogonal or c/4 diagonal in equal counts per direction; 6 of 900900 4-on/4-dying fillings of a 4 x 4 box have period 3, none period 1 or 2; 10% soup on fraction 0.029 vs Seeds 0.211; dying = last tick's on), about 70 s.
- 2026-12-27: `examples/wireworld.py` 10/10 (rules on single cells; 1 cell per tick straight and diagonal; loops of 14/22/30 cells emit every 14/22/30 ticks; head-on electrons cancel; T fan-out; Y junction OR; 10 of 512 window fillings pass one pulse one way, none back and leave nothing running; a found diode passes 10/10 pulses forward, 0 back), about 3 s.
- 2026-12-27: `examples/ferrofluid_spikes.py` 10/10 in about 35 s: APG512a k_c 0.6298 per mm, 9.98 mm; linear growth matches the step's response to 6e-4, fastest at 1.05 k_c; 126 spikes with hexagonal order 0.90 and skew 0.83, stripes skew 6e-5 without the quadratic term; spike spacing 7.23 vs 7.26 / k_c (11.5 mm); at eps -0.02 spikes persist (0.37) while a flat surface decays; onset from flat only above 0; linear-law B_c 15.58 mT vs the paper's 17.22.
- 2026-12-27: `examples/tensegrity.py` 10/10: T3 relaxation leaves 7e-14 force; cables stretched, struts squeezed; twist 30.00 (150.00 along struts) with parallel triangles; struts 0.33 apart at closest; one self-stress (singular value 3e-17, next 0.25) with cables + and struts -, and none for regular prisms at 10, 20, 40, 50 degrees; a random linear map keeps the balance to 2e-15; returns to 30 degrees after a push; 4, 5, 6-strut prisms settle at 45.00, 54.00, 60.00 = 90 - 180/n.
- 2026-12-27: `examples/stencil_bridges.py` 10/10: 'BOARD 1986' has 10 islands, matching its letters cut one by one (B 2, 8 2, the rest 1 or 0); 10 bridges make one piece; bridge lengths within 0.75 px of the nearest gap; paint lost 1.46% / 2.98% / 4.36% for 3 / 7 / 12 px bridges; nested rings take 3 bridges from the outside in; a three-tone picture in two layers is one piece per layer and sprays back 99.19% of pixels.
- 2026-12-27: `examples/analemma.py` 10/10: Kepler residual 4e-16, equal areas to 2e-8; Earth 46.88 tall and 7.67 degrees (30.7 min) wide with one crossing; southern lobe 161 vs northern 25 square degrees; tilt only gives equal lobes, eccentricity only a line 3.83 degrees long; equation of time +16.42 / -14.24 min, within 1.14 min of the common approximation; perihelion at the equinox gives equal lobes; Mars and Jupiter with our values give no crossing.
- 2026-12-27: `examples/sundial.py` 10/10: hour lines identical on both solstices and the equinox (1e-14 degrees); Seoul (37.57 N) horizontal 3 pm line 31.372 degrees = arctan(sin L), vertical south 38.401 = arctan(cos L); equatorial lines 15 degrees apart; polar offsets h tan(15 t); equinox nodus path straight to 3e-14, solstice paths fit a conic to 6e-17; equator lines parallel, pole lines 15 apart; equation-of-time approximation peaks 16.45 min on day 303; Seoul runs 32.1 min behind its zone meridian.
- 2026-12-27: `examples/barrier_grid.py` 10/10: 6 frames in 4 px strips; mask moved k strips shows frame k with error 0; open fraction 1/6; half-strip offset 50/50, 1.5-strip slit 2/3 + 1/3; sliding plays 0..5 and back reverses; 1% pitch error cycles every 2422 px vs 2400 predicted; parallax barrier gap 2.31 mm, slit pitch 0.5972 mm: left eye 100% correct at 500 mm, 70% at 650 mm on a 400 mm screen, 0% moved 65 mm sideways.
- 2026-12-27: `examples/popup_vfold.py` 10/10: sectors 40/40/140/140 pass Kawasaki and 40/50 fails (170 vs 190); the solve matches our closed form to 5e-14; piece sides change by under 1e-14; centre crease stays in the bisecting plane; flat on the spine when open and turned 2 phi (80 degrees) when shut; shut tips for phi 30..60 land inside a 6 cm half, below O for phi over 45; 40/50 passes 86.6 degrees through the card.
- 2026-12-27: `examples/popup_card.py` 10/10: rhombus mountain matches O'Rourke's x = w + w cos(theta), z = w sin(theta) exactly; panel lengths change by under 1e-15 from 0 to 180 degrees; 2 x 3.5 box is 2 deep and 3.5 tall at 90 degrees; flat at 0 and 180; shut card: 6 + 5.5 sticks out 1.5 cm past a 10 cm card, 3 + 4 and 5 + 5 do not; crease order valley, mountain, valley with a rhombus's mountain on the spine; a nested box on the back valley reaches 6.5 cm shut.
- 2026-12-27: `examples/ambigram.py` 10/10: seven-segment half turn maps 6 to 9 and keeps 0 1 2 5 8; 07734 reads hELLO; 82 strobogrammatic numbers below 10000 by brute force and by count; DejaVu Sans Mono Bold gives b-q, d-p 0.83, n-u 0.91 and mirror b-d, p-q 0.88; sos, pod, suns, passed score 0.74 to 0.83 in plain type, swims, dollop, yeah 0.24 to 0.38; OR design makes those three read both ways while code, claude, lace lose letters.
- 2026-12-27: `examples/bobbin_lace.py` 10/10: C acbd, T badc, CT cadb, CTC cdab, CTCT dcba; cloth stitch passives move at most 2 slots while both worker threads cross all 15, alternating over and under at rate 1.0; solid half stitch keeps 0% of pairs (median thread range 8); torchon CTCT keeps every pair over 12 rows and its threads turn only at the edges; single-CT ground keeps 0%; 168 moves reversed restore the order.
- 2026-12-27: `examples/kilim_slit_weave.py` 10/10: a 40-pass stripe gives two 40-pass slits; lozenges with steps every 1, 2, 3, 4, 6 passes give typical slits 1, 2, 3, 4, 6 and longest 1, 3, 5, 7, 11; interlocking every 3/5/8 passes caps slits at 3/5/8; full-height stripe 3 pieces vs 1 interlocked; the 81x161 design is symmetric both ways, its border edges (157 passes) drop to 6 after 52 interlocks while the motifs stay at 5 or less; render matches the design in 100% of cells.
- 2026-12-26: `examples/hyperbolic_crochet.py` 10/10: rows grow by 1.2x (12 to 105 stitches over 14 rows) vs +6..7 per round for the flat circle; angle-deficit curvature flat -0.002, every 5th -0.030, every 3rd -0.079 (0.94x and 0.97x of the constant-curvature prediction); relaxed thickness/width flat 0.007 vs hyperbolic 0.071; 17 waves on the 105-stitch edge.
- 2026-12-26: `examples/tablet_weaving.py` 10/10 in under 1 s: staggered threading gives a diagonal with period 4; forward 8 / back 8 mirrors about the turn; twist 24 forward-only vs 0 forward/back (peak 8); S/Z halves mirror the band; random 60 x 16 bitmap and the word CODE woven exactly with A A B B; one-colour cards stripe; A B A B cards check.
- 2026-12-26: `examples/thaumatrope.py` 10/10 in 13 s: at 12 turns/s bird-only pixels 0.27 and cage-only 0.24, background 0.01; bird height +0.16 with the back upside down vs -0.15 upright; vertical-axis bar at +0.31 vs -0.31; ripple 2.70, 1.80, 1.02, 0.53, 0.27, 0.13 at 1..32 turns/s; a cage pixel flashes at the spin rate; each face in view half the time; a still disc shows only the cage.
- 2026-12-26: `examples/letterpress.py` 10/10 in 1 s: print matches normally set text (overlap 1.00) while the forme seen from above does not (0.29); leads and furniture never print; deboss equals over-travel (0, 0.002, 0.004, 0.008 in); worn 'P' 510 -> 0 -> 510 px after makeready; counters 832 -> 247 px with 0..3 px ink spread; lines justified to 520 px; line pitch 62 = body 54 + lead 8; deboss shading only at letter edges.
- 2026-12-26: `examples/screen_print.py` 10/10 in 1 s: k-means separation RMS 0.029; stencils equal the film positives; misregistration opens 913 px of gaps between inks; trap 1..5 px leaves 685, 457, 228, 35, 0; halftone coverage error 0.024 and two 50% translucent screens average 0.360; line fidelity 0.08 to 0.85 from mesh pitch 8 to 2 px; dots near the mesh pitch beat hardest; 15 distinct solid CMYK overprints and 1231 with 6 levels.
- 2026-12-26: `examples/zoetrope.py` 10/10 in 4 s: seen ball tracks the drawn frames (correlation -1.000, mirror-reversed); no drift while a slit sweeps; open drum contrast 0.000 vs 0.98; seen ball width 0.010 to 0.040 rad as slit half-width goes 0.01 to 0.15 while light goes 0.04 to 0.57; 15 pictures per second at 1.25 turns with 12 slits; praxinoscope image travel 1.7e-16 at R/2 vs 0.05 and 0.10 off it; strobe slots; linear zoetrope 20 per second.
- 2026-12-26: `examples/calligram.py` 10/10 in 1 s: 108 words fit the heart at 18 px and not at 19; words in order; no ink outside the heart; text silhouette IoU 0.86 with the heart vs 0.54 with a circle; 17/17 justified pieces end on the edge; line ink spread 0.16; spiral glyphs one advance apart (median 1.001); rain line angles 62.7..74.9 degrees.
- 2026-12-26: `examples/quipu.py` 10/10 in 1 s: 0..99999 round trip; 9 unit knots and 9 higher clusters; 1000/1000 multi-number cords split at unit knots; 40 then 3 equals 43 without place gaps; sum cords and sum of sums; 2000/2000 single-digit errors caught by the sum cord; knot count rule; places run top to bottom. Real museum quipu data untested.
- 2026-12-26: `examples/barker_code.py` 10/10 in 7 s: listed codes have off-peak autocorrelation 1; exhaustive search to length 24 finds codes only at 2, 3, 4, 5, 7, 11, 13; found codes match the article's up to symmetries; 7 and 11 periodic off-peak -1; two targets 4 cells apart resolved by the 13-chip code, not by an uncoded pulse; sidelobes 1/13 (-22.3 dB); 11-chip spreading BER 0.064 vs 0.326 (predicted 0.066); random 13-chip mean peak sidelobe 5.05.
- 2026-12-26: `examples/hadamard_matrix.py` 10/10 in 1 s: Sylvester orders 1..256; Paley I orders 4, 8, 12, 20, 24, 28 (GF(27)), 32, 44; Paley II orders 12, 20, 28, 36, 52; row pairs of order 28 agree in exactly 14 columns; no matrix of order 3, 5, 6, 7 (exhaustive); max 4 x 4 |det| 16 reached by 768 matrices, all Hadamard; Kronecker 24 and 144; Walsh rows have 0..63 sign changes.
- 2026-12-26: `examples/golomb_ruler.py` 10/10 in 10 s: the article's 14 optimal rulers check out; search reproduces lengths 0..55 for orders 1..10; perfect rulers for 2..4 and none of order 5 or 6 (exhaustive); Erdos-Turan Golomb for p = 3..31; mirror and shift; pairwise sums distinct; 10-element Golomb array peak sidelobe 0.44 vs 1.00 for evenly spaced; 91 baselines at order 14. Order 11 (72) found once in 239 s, not run in the test.
- 2026-12-26: `examples/costas_array.py` 10/10 in 2 s: counts 1, 2, 4, 12, 40, 116, 200, 444, 760, 2160 for n = 1..10 match the article; Welch example 3 4 2 1; all primitive roots and shifts for p = 5..31; Lempel-Golomb for q = 5, 7, 8, 9, 11, 13, 16; a + b = 1 corner trim; 30 x 30 Welch overlaps any shift in at most 1 dot (random permutation 4); symmetries; Welch corner trim.
- 2026-12-26: `examples/graeco_latin.py` 10/10 in under 1 s: complete sets for 3, 5, 7, 11 and from GF(4), GF(8), GF(9); 12 order-3 and 576 order-4 Latin squares (4 reduced); none of the 576 extends the GF(4) set; order 2 has no pair; cyclic transversals 0, 3, 0, 15, 0, 133, 0, 2025 for n = 2..9; Z2 x Z3 product has no transversal; product of order-3 pairs is an order-9 pair.
- 2026-12-26: `examples/knight_tour.py` 10/10 in 22 s: Warnsdorff 63/64 starts plain, 64/64 with look-ahead; brute-force counts 1, 0, 0, 0, 1728 on 1x1..5x5; colour alternates every move; closed-tour existence matches Schwenk on all 14 boards with 3 <= m <= n and m*n <= 30 (exhaustive); closed tours found on 3x10, 5x6, 6x6, 8x8, 3x12; 3x8 open only; 180-degree turn keeps a closed tour.
- 2026-12-26: `examples/magic_square.py` 10/10 in under 1 s: orders 3..16 magic; constants 15, 34, 65, 111, 175, 260; brute force finds 8 order-3 squares, 1 up to symmetry (Lo Shu [[4,9,2],[3,5,7],[8,1,6]]); symmetries and complement stay magic; associative for all but 6, 10, 14; order-8 magic line point-symmetric; de la Loubere drops after each multiple of 7; LUX blocks hold 4k+1..4k+4.
- 2026-12-26: `examples/spirolateral.py` 10/10 in under 1 s: turn rule 330/330 vs printed formula 234/330; 4_90 drifts 2.828 per cycle; 2_90 closes in 2; pentagon and pentagram close in 5; 5_90 has 4-fold symmetry; 4_90 with turn 2 reversed closes in 2; path length = cycles x n(n+1)/2; at 90 degrees open exactly for n = 4, 8, ..., 24.
- 2026-12-26: `examples/linocut.py` 10/10 in about 1 s: flipped block equals the design; raised area 87870, 55195, 44725, 3475 px, each inside the last; 5 colours; ink index matches thresholds; coverage 0.98 thick, 0.82 thin; a 2 px shift moves 474 px = 2 x 238 edge crossings, 230 changed after the last colour (237 predicted); ridges along outlines (median |cos| 1.00); tones 0.97 light-first vs 0.19 dark-first.
- 2026-12-26: `examples/cyanotype.py` 10/10 in under 1 s: density 0.000 under an opaque leaf, 0.931 in sun; density 0.393..1.0 for doses 0.5..8; equal dose equal density; print vs picture 0.939 through the negative, -0.939 without; rinse clears the sensitiser; petal 0.59 between 0 and 0.93; bleach brightens 0.27 to 0.60; edge width 0, 1, 6 px at 0, 200, 600 mm.
- 2026-12-26: `examples/penrose_triangle.py` 10/10 in under 1 s: projected gap 1.8e-16; 3D gap 6.9282 = 4 sqrt(3) along the view; right angles; drawn corners 60, 60, 60 vs depicted 90; C's end covers all 784 px of A's start; tones 0.35, 0.55, 0.85; a turned view shows A's start; corner distances 0, 0 and 6.93.
- 2026-12-26: `examples/mirror_anamorphosis.py` 10/10 in about 2 s: reflection angles match to 4e-16; round trip error 0.0036; 279 degrees of table for 140 degrees of mirror; top painted at y -9.51, bottom -1.38, left stays left; eye 10% higher or lower: raw correlation 0.72, 0.97 after a vertical zoom and shift.
- 2026-12-26: `examples/pinscreen.py` 10/10 in under 1 s: one pin darkens a 3x3 patch by 0.100, a group by 0.900; equal-pin patches match (d/c) min(1, s/c) exactly; flush pins white; brightness falls monotonically; a target comes back with mean error 0.016 per pin; pin height ratio tan 15 / tan 30 = 0.464; a 2-pin move changes 2.0% of pins; edge smear 0 pins at s = c, 2 at 3c.
- 2026-12-26: `examples/light_painting.py` 10/10 in about 1 s: exposure adds exactly; 100 vs 300 px/s strokes 3.00x; total exposure 2.0000 for power 1 over 2 s; walking body peak 0.0165 under a 0.03 noise floor, standing 0.200; strobe adds a sharp pose; camera-drag trails correlate 1.0000; orange green/red 0.45 to 1.00 when clipped; stroke-to-background 10.0 at 5 s, 5.0 at 10 s.
- 2026-12-26: `examples/peppers_ghost.py` 10/10 in about 1 s: 4% head-on and 7.69% for a pane; Rp zero at 56.31 degrees; R + T = 1 to 7e-16; at 45 degrees Rs 0.0920, Rp 0.0085, pane 0.0927; viewer-glass-actor path 12.5 = viewer-ghost; fade linear in hidden light; black room adds 0; mirrored text overlap 1.00 vs 0.29.
- 2026-12-25: `examples/pinhole_camera.py` 10/10 in about 11 s: image turned 180 degrees; log-log blur slopes 1.14 (large holes) and -0.98 (small); sharpest 0.235 mm vs 0.332 mm for 2 sqrt(f lambda); optimum ratio red/blue 1.20 (sqrt 1.20) and 100/25 mm 2.00; area ratio 4.00; shadow blur at 0.5 m 1.10 x infinity.
- 2026-12-25: `examples/lenticular.py` 10/10 in about 1 s: each of 12 zone centres shows its frame with error 0; frames step in order across a 36.9 degree cone, zone widths 2.95..3.20 vs 3.00..3.18 predicted; ghost level 0.000 (flip) vs 0.238 (12 frames) with a 2 px spot; a one-strip shift shows the next frame; 1% pitch error shows frames 3, 2, 10, 10, 5, 3 across the print.
- 2026-12-25: `examples/phenakistiscope.py` 10/10 in about 5 s: 12 anchors spaced 29.98 to 30.04 degrees; equal counts step one frame per slit in place and loop after 12 views; drift +2.32 (13 pictures) and -2.73 (11 pictures) degrees per view as predicted; open rim 0.067 and 0.200 for 2 and 6 degree slits; a 12 px dot smears to 55 px with 10 degree slits.
- 2026-12-25: `examples/shadow_art.py` 10/10 in about 1 s: a real object's shadows come back exactly; letters A, B, C lose 17.7% of their shadow pixels, 5.8% after shifts and 0.9 scale; carving keeps all shadows with 14% of the voxels; 2000 random outside voxels each cast a wrong pixel.
- 2026-12-25: `examples/boro.py` 10/10 in about 1 s: 293 holes over 70 years all patched with at least 6 px
  margins; up to 11 layers, correlation with stress 0.79; patches in every decade from the 20s to the 70s;
  running stitch dashes 5 px; age vs lightness 0.97; no stitch on a single layer; 280% more cloth by area.
  Real fibre wear, seam strength and garment shape untested.
- 2026-12-25: `examples/ikat.py` 10/10 in about 1 s: aligned warp ikat shows the dyed warp exactly (bundles of 4
  keep 92.6% of the design); 56 dyed edges all on bundle edges; three yarn colours from two baths; design kept
  92.6 / 90.9 / 88.3 / 82.6% at bundle shifts 0 / 1 / 2 / 4; warp ends only move along their length; weft drift
  16 vs 5 ends; double ikat repeats lose 8% vs 4%; both faces match. Real yarn tension and dye wicking untested.
- 2026-12-25: `examples/kente.py` 10/10 in under 1 s: lift plans need 2 shafts plain and 3 with the pattern; every
  end alternates; warp stripes run along and weft blocks across; 12 x 12 block checkerboard; block edges meet at
  all seams; twelve strips of 24 ends; pattern floats (6.2%) only in weft blocks; warp order mirrors. Real
  warp-faced density, beating and sewing untested; layout and colours are our own.
- 2026-12-25: `examples/mola.py` 10/10 in about 1 s: lower cuts inside upper ones; outline steps -8.9 / -8.0 /
  -8.0 px for an 8 px band; layers 0 1 2 3 4 3 2 1 0 across the body; 2, 3, 5 layers give 2, 3, 5 colours; slits
  show layer 1 and deep slits layer 2; hems take 8 to 19% of each cut; deepest seam shortest; bands 8.0 px wide.
  Real cloth fraying, stitch spacing and hand wobble untested.
- 2026-12-25: `examples/papercut.py` 10/10 in about 25 s: two- and four-fold designs in one piece with 3 px
  bridges; turn and mirror change 0 of 40 000 test points; 2 and 8 mirror lines found by testing every quarter
  degree; holes predicted 43 / 129 and counted 43 / 129; cut share of the sheet equals one wedge; all 16 layers
  cut alike; two folds are not fourfold. Real paper thickness and blade drift untested.
- 2026-12-25: `examples/decorative_mosaic.py` 10/10 in about 5 s: 800 tiles, none crossing an edge; Lloyd move
  3.29 px to 0.06 px in 40 steps; bounding-box fill 0.78 next to edges vs 0.75 Euclidean; tiles by an edge within
  2.7 degrees of it (20.0 Euclidean); first row 6.5 px from the edge for a 6.4 px half tile; area spread 56% to 14%;
  17% grout; Delta E 1.5 after blur. Seeding rows along edges, variable tile size and real cutting untested.
- 2026-12-25: `examples/quilling.py` 9/9 in under 1 s: a 300 mm strip of 0.1 mm paper rolls to 3.13 mm radius in
  26.3 turns; the loose coil keeps 300 mm at 7 mm radius; gaps 0.100 mm tight vs 0.505 mm loose; pinch angles 99
  degrees (teardrop) and 99 / 101 (eye) against 166 unpinched; no turns cross; roundness 0.981 / 0.905 / 0.795; a
  heart of two teardrops touching without overlap. Paper thickness, tool size and relaxed radius are assumed.
- 2026-12-24: `examples/kumiko.py` 10/10 in under 1 s: strips at 0 / 60 / 120 degrees with 37 three-way laps;
  96 = 6 x 4^2 triangles; every asanoha piece meets both strips at 30 degrees and is s / sqrt(3) long; 12 pieces
  30 degrees apart at each crossing; six-fold turn and mirror symmetry; open area 73.8% grid only, 48.7% with
  asanoha at 3 mm strips; cut list sums. Wood movement, kerf and joint tolerances untested.
- 2026-12-24: `examples/tartan.py` 10/10 in under 1 s: three spellings of K R K Y give the same 104-thread sett;
  the symmetric sett mirrors and the asymmetric one does not; every twill float spans 2 threads; same-colour
  crossings solid and blends exactly 50/50; six colours give 21 perceived colours (6 + 15); solids touch only
  at corners; far view equals thread mean; warp and weft swap. Real yarn colours (SRT palette) untested.
- 2026-12-24: `examples/kintsugi.py` 10/10 in about 1 s: 15 radials start at their impacts; 42 cracks all end at
  the rim (10) or on an older crack (32); 3 cracks of the second blow stop on the first and none the other way,
  so the order reads back; concentric cracks stay within 2.6% of their radius; 30 shards, median 784 px near the
  blow vs 3452 px far away; one connected seam network; gold fill and a sealed patch. Real fracture mechanics untested.
- 2026-12-24: `examples/batik.py` 10/10 in about 15 s: waxed cloth stays exactly cloth white; turquoise over
  yellow gives green; light-to-dark order keeps zones apart; three baths give exactly four tones; crack share
  0 / 5.3 / 10.1 / 13.9% at paraffin 0 / 0.3 / 0.6 / 0.9; cracks only inside wax and thin; stamp repeats (0.88)
  more than hand drawing (0.67); crackle visible on white. Real dye uptake and wax bleed untested.
- 2026-12-24: `examples/sudoku.py` 10/10 in about 10 s: 288 complete 4 x 4 grids (OEIS A107739); 20 valid
  distinct full grids; random symmetries keep grids valid and puzzles proper; 200 minimal puzzles, all 4852
  single-clue removals add a second solution; 22 to 27 clues; half-turn symmetric puzzles with 25 to 31 clues;
  singles never place a wrong digit; grade unchanged by symmetries. Harder techniques (pairs, X-wing) untested.
- 2026-12-24: `examples/divisionism.py` 10/10 in about 5 s: 7014 Poisson dots at least 2.6 px apart; 11 pure
  colours; linear vs sRGB mixing Delta E 17.5; error diffusion 9.69 vs nearest 25.68 after a 4 px blur; error 23.97
  / 14.62 / 9.69 / 8.30 at blur 1 / 2 / 4 / 8; mean colour error 0.047 vs 0.178; a sage green made from 7 pure
  colours within Delta E 0.10; canvas gaps brighten. Real paint, dot shape and size variation untested.
- 2026-12-24: `examples/shibori.py` 10/10 in about 2 s: fold map mirrors odd strips; explicit diffusion within
  1e-4 of erfc; dye mass = source x time; creep 2 cells under a 14-cell disc; outer layers 0.66 vs 0.20 in the
  middle of 9; unfolded strips mirror exactly with equal layers; 25 white motifs (9 discs + 16 corner discs);
  white share 17.3% vs boards 25.4%. Real dye chemistry, wicking along the weave and cloth thickness untested.
- 2026-12-24: `examples/fair_isle.py` 10/10 in about 2 s: 24 x 18 cm at 24 / 32 per 10 cm = 58 x 58, stitch aspect
  4/3, square chart 33% too tall; at most two colours per row (39 two, 19 one); floats at most 5 (44 without the
  rule); the run-limited DP equals brute force on 40 random rows; speckling vs catching as above; peerie (6) and OXO
  (8) bands keep floats at 5 in the round on 240 stitches; every palette colour used. Not knitted; yarn amounts,
  ladders at colour changes and circular-row optimisation untested.
- 2026-12-24: `examples/lichtenberg.py` 10/10 in about 75 s: SOR within 0.017 of the log profile around a disc;
  eta 0 uniform over the perimeter (chi-square); every site joins an older one; Eden D 2.01, 99% filled; eta 1 D
  1.68; D falls with eta; the outer 10% of perimeter sites take 60% of the growth at eta 1; 350 / 151 / 73 branch
  ends for eta 1 / 2 / 3; deterministic. Lattice anisotropy at large sizes, eta >= 4 and 3D untested.
- 2026-12-24: `examples/rain_shadow.py` 10/10 in a few seconds: g / c_pd 9.77 K/km; e_s +7.5 / 6.7 / 6.1% per K at
  0 / 15 / 30 C; moist lapse rate of the scheme = formula within 2% (7.59 to 3.32 K/km); cloud base 680 m vs Espy's
  680 m; foehn warming = L dw / c_pd; water budget closes to 1e-12; windward 0.50 vs lee 0 summed rain; lee air
  8.6 K warmer at equal height; east wind on the mirrored map gives the mirrored rain exactly. Land evaporation,
  clouds that drift past the crest, and real rainfall units (mm per year) are not modelled.
- 2026-12-24: `examples/noisy_edges.py` 10/10 in about 15 s: matplotlib's triangulation is Delaunay (676 seeds);
  centroid pieces tile the hull exactly; 65835 noisy points all inside their quads; 0 crossings in 63840 segments;
  shared borders bit-identical whichever cell builds them; the amplitude-0 oddity; length x1.08 / 1.32 / 1.78 / 2.91
  for amplitude 0 / 0.25 / 0.5 / 1; coastline box dimension 0.98 / 1.11 / 1.19; 661 interior cells close up from
  shared borders. Not wired into island_map.py yet.
- 2026-12-24: `examples/tectonic_plates.py` 10/10 in about 60 s: 12000 Fibonacci points (spacing 199 km +- 1.4%);
  11 connected plates (3.4% to 21.9% of the sphere); v tangent to 1e-15 and |v| = |omega| sin(angle); relative motion
  = (omega_a - omega_b) x m and the same type from either side on 1485 boundary edges; two-plate tests: pole on the
  equator gives divergence and convergence by the sign of sin(lon) on 100% of 260 edges, pole at the north pole
  transform on 100% of 288; the depth fits cross at 26.3 Myr; seafloor age 0 at 237 ridge cells; 28.1% land,
  collision zones 3804 m vs 466 m elsewhere; bimodal hypsometry. Plates don't move over time here (no
  subduction, rifting or crust transfer, unlike Cortial et al.); erosion and climate untested.
- 2026-12-24: `examples/nonogram.py` 10/10 in about 20 s: Settle equals brute-force enumeration on 3000 random lines
  (110 with no fit); textbook deductions; all 65536 4 x 4 pictures: 79.90% unique, 78.18% simple, every simple one
  solves back to its picture and is unique; 70.49% of 20000 random 6 x 6 pictures simple vs Batenburg and Kosters'
  exhaustive 70.76%; 0 wrong cells in 200 random 15 x 15 solves; settled share by density; a 25 x 25 picture with
  260 unknown cells made simple by 29 added pixels (95.4% equal to the threshold), 11 sweeps. 2-SAT or guessing
  solvers for non-simple puzzles are not implemented.
- 2026-12-24: `examples/tangram.py` 10/10 in under a second: areas summing to 8 (16 small triangles), lattice
  orientations 4 / 1 / 4, the square solved, 16 convex 8-direction figures of area 8 found up to symmetry, exactly
  13 of them solvable (Wang and Hsiung's count) and 3 proved impossible by exhausting the search, every solution an
  exact cover, one arrangement of the square up to symmetry, a non-convex house solved and an 8 x 1 strip refused;
  picture viewed. Untested: free (off-lattice) placements, paradox figures, solving silhouettes from images.
- 2026-12-24: `examples/dungeon_graph.py` 10/10 in under a second: 515 overlaps separated to 0, Delaunay triangle
  and edge counts equal to 2n-2-h and 3n-3-h, Delaunay MST = all-pairs MST, 2 loops added, every main room reached
  by BFS over the tile map, corridors 3 wide everywhere, 36 hall rooms picked up, loops shortening paths, no edge
  flip raising a smallest angle; picture viewed. Untested: physics-body separation (Adonaac's way), skewed ellipse
  layouts, doors, the 1-tile gap filling step.
- 2026-12-24: `examples/stained_glass.py` 10/10 in about 18 s: chamfer distance within its 8.2% bound, opening
  removing a 3 px spur and keeping the body, a dumbbell split at its 5 px neck, segmentation energy falling, 142
  pieces of 130-881 px all connected, the worst piece rounder after smoothing, nearest-tincture assignment equal to
  brute force, 2 px lead on every joint covering 15.3%, every pixel assigned; picture viewed. Untested: mean-shift
  segmentation (the paper's EDISON), lakes and islands, supervised background patterns, real displacement lighting.
- 2026-12-24: `examples/cross_stitch.py` 10/10 in about 2 s: Lab round trip 7e-16 and white (100, 0, 0), CIE94 textile
  halving lightness steps, k-means squared error never rising, mean dE 4.47 / 3.11 / 2.13 at 6 / 12 / 24 colours, 42
  lone stitches cleaned to 0 at +0.04 dE, dithering's 565 lone stitches, CIE94 vs CIE76 shifting lightness and a-b
  error the expected ways, key counts adding to 4800 and the 100 x 150 size example, 215 backstitch segments in 7
  lines; picture viewed. Untested: matching to a real thread range (DMC tables not shipped), fractional stitches,
  thread length estimates, PDF chart pages.
- 2026-12-24: `examples/ant_foraging.py` 10/10 in about 7 s: the choice rule (0.5 at equal pheromone, h damping),
  a = 2 vs a = 1 commitment 0.913 vs 0.593 over 150 colonies, a 4x shorter branch winning 85% of colonies, a late
  shortcut at 0.000 / 0.044 / 0.856 (plain / evaporation / evaporation and 1/length), food bookkeeping exact,
  pheromone mass balance to 5e-16, deliveries 2.8x faster once trails form, the trail to an emptied pile fading to
  1e-5 of the live ones, 9.9x the deliveries of a random walk, 88% of food pheromone in 3% of cells; picture viewed.
  Untested: ACO on a travelling-salesman graph, ant-mill (circling) dynamics on purpose, GPU versions.
- 2026-12-24: `examples/painterly.py` 10/10 in about 13 s: blur keeps flat colour and mean, first stroke step
  perpendicular to the gradient (7e-15), error 236 -> 17.9 -> 16.6 -> 14.9 over R 8 / 4 / 2, a flat picture needing
  only dabs, stroke lengths 0-16 steps, pointillist all dots (21807), f_c 0.25 straighter than 1, T 200 fewer strokes
  and rougher (33.6 vs 14.9), R-2 strokes at gradient 10.0 vs 0.6 median; render viewed. Untested: anti-aliased cubic
  B-spline strokes (we draw polylines with round caps), textured brushes, video coherence, the paper's 500 px images.
- 2026-12-24: `examples/galaxy_density_wave.py` 10/10 in about 1 s: disc radii KS 0.0023 against the Freeman
  curve, 0.505 of bulge stars inside R_e, aligned ellipses a bar (slope +0.005) and tilted ones a spiral (1.351),
  circles no pattern (0.014 vs noise 0.011), no winding after 16 inner laps, painted arms winding 29 / 18 / 10 deg,
  arms gone where orbits turn round (0.007), disc scale length 1.05, slope rising with tilt; render viewed. Untested:
  Berg's extra-arm perturbation (our version did not change the arm count), dust lanes, H II regions sized by orbit
  spacing, a GPU / three.js version, real rotation curves.
- 2026-12-23: `examples/street_tensor.py` 10/10 in about 4 s: T v = +R v and -R v to 2e-16 for the two families, a
  grid field gives straight 30 deg streets (8e-16) crossing at exactly 90, radial rings hold their radius to 1.3e-7,
  lap error 1.7e-6 / 5.5e-8 / 1.7e-9 at steps 0.04 / 0.02 / 0.01, same-family streets never nearer than d_sep / 2,
  degenerate-point indices sum to the boundary index, 391 crossings with median 0.16 deg off square, street length
  per area 62.8 downtown vs 28.1 outside; render viewed. Untested: the paper's adaptive Cash-Karp steps, boundary
  and height-field basis fields, brush editing with Laplacian smoothing, rotation and noise fields, minor roads per
  block, the street graph as polygons for buildings.
- 2026-12-23: `examples/island_map.py` 10/10 in about 3 s: 1265 Poisson points with closest pair 0.0220 and no hole
  over 0.024, 2532 corners = 2n - h - 2 and every region a closed polygon, 164 border regions ocean and 24 lake
  regions not touching it, all 1109 land corners draining to the coast, elevation KS 0.0001 against 1 - (1 - y)^2,
  30 rivers with 9 confluences and flow conserved, moisture uniform and 0.80 near fresh water vs 0.10 far, 13 land
  biomes, beaches only on the ocean, same map on a second run; render viewed. Untested: noisy edges, mapgen4-style
  wind and rain shadow, temperature by latitude, Lloyd relaxation instead of Poisson disc, a JavaScript version.
- 2026-12-23: `examples/low_poly.py` 10/10 in about 3 s: 300 random points give 602 triangles = 2n - h - 2 with
  empty circumcircles and areas summing exactly, a linear-ramp image needs only its 4 corners, a pyramid 16 vertices
  at RMSE 0.0008, every pixel painted once with flat colour = owned mean, worst squared error 1.485 -> 0.014 over 400
  insertions in 0.3 s, linear RMSE greedy 0.023 / edges 0.068 / random 0.056 / grid 0.058, flat greedy 0.030 best,
  edge triangles median 2 px vs 19 px in flat parts; render viewed. Untested: Garland-Heckbert's data-dependent edge
  swaps, colour quantisation, SVG export, a JavaScript (delaunator) version, video coherence.
- 2026-12-23: `examples/origami_flat_fold.py` 10/10 in about 4 s: 40 Kawasaki vertices close and 40 nudged ones
  don't, valid assignments by searching stack orders 8 = 2^3 on eight generic degree-6 vertices and equal to Hull's
  crimp recursion, |M - V| = 2 for every valid one, 8 and 30 for equal 90 and 60 deg sectors (2 C(2n, n-1)), Miura 8x6
  alternating sums 6e-14 and fold maps consistent to 4e-15, nudged vertex breaks 5 vertices, Miura M/V legal at 35/35
  and the wrong colouring at 0/35, rows fold onto each other to 1e-15 and columns slide 0.8207 as predicted; render
  viewed. Untested: global layer order for multi-vertex patterns (NP-hard in general), rigid folding motion in 3D,
  tree-method design (TreeMaker), curved creases, a JavaScript or SVG-export version.
- 2026-12-23: `examples/dungeon_generation.py` 10/10 in about 1.5 s: 39 BSP leaves cover the 96x64 map exactly
  once, 39 rooms inside their leaves with zero overlap, one connected floor, 38 corridors for 39 rooms, leaf-area
  spread 0.15 vs 1.25 for narrow and wide split ranges, cave flips per round 3389 -> 49 over 8 rounds, largest open
  square 22.7 vs 12.2 cells for the 4-5 rule vs the R1/R2 variant, flood fill keeps 1 of 2 caves (61% open), fill
  40-55% sweep monotone; render viewed. Untested: drunkard's-walk caves, room-and-corridor placement without BSP,
  Delaunay plus minimum-spanning-tree room graphs, doors, loops, a JavaScript version.
- 2026-12-23: `examples/pigment_mixing.py` 10/10 in about 5 s: R <-> K/S round trip 3e-14, R monotone from 1, blue +
  yellow 50/50 hue 119 deg saturation 0.42 vs RGB average hue 51 saturation 0.26, 10% blue in white luminance 0.397 vs
  0.866, three-way mix associative to 2e-15, latent round trip exact on 600 random colours, kmerp endpoints exact, 6 of
  9 steps blue -> yellow saturated green (RGB lerp 0), 300 pigment-made colours refit to 9e-16, 35% of random RGB
  colours paintable; render viewed. Untested: spectral K and S from measured paints with CIE colour matching,
  Saunderson surface correction, two-constant mixing, the paper's surrogate pigments and lookup tables, GPU shader.
- 2026-12-23: `examples/hex_grid.py` 10/10 in about 3 s: 127-hex map = 1 + 3N(N+1), three distance forms equal
  to breadth-first steps, rings of 6k as closed neighbour walks, six rotations = identity at exactly 60 deg on screen,
  pixel round trip exact and 34795/34795 random points rounded to the nearest centre, 16002 contiguous lines, odd-r
  round trip, wraparound mirror centres folding 420 outside hexes back exactly once, a 271-tile hex Truchet with 71
  closed loops; render viewed. Untested: flat-top layout in the checks, field of view, A* on hex maps, hex-based
  cellular automata.
- 2026-12-23: `examples/watercolor.py` 10/10 in about 40 s: vertices 10 x 2^k, zero spread keeps the area to 1e-9,
  area change mean -0.0007 +- 0.0014 over 400 deformations, fade width 1.3 px at a low-spread edge vs 30.9 px at a
  high-spread one, centre coverage 0.870114 = 1 - 0.96^50, texture circles mean 0.0334 W (cut Gaussian 0.0328) with
  coverage falling to 0.742, glaze order changes the colour (green channel 0.676 vs 0.599 vs 0.566), seeded
  determinism, spreads shrinking 8 -> 1.0-2.7 px; render viewed. Untested: pigment physics (Curtis et al.), paper
  grain and wet-edge darkening, GPU versions, p5.js port.
- 2026-12-23: `examples/straight_skeleton_roofs.py` 10/10 in about 1 s: 40 random convex footprints (4-9 edges)
  each with n - 2 nodes and 2n - 3 arcs, event-node heights on the plane envelope to 4e-16, arcs on its creases to
  3e-16, clipped faces summing to the footprint (1e-15) with corners on polygon corners or event nodes (3e-14),
  hexagon peak at the apothem to 1e-15, weighted faces at atan(1/w) (45, 63.435, 26.565 deg), 8 x 5 hipped ridge 3 vs
  gable ridge 8, the L-footprint envelope trap; render viewed. Untested: split events (non-convex footprints, holes),
  multiple simultaneous events in general, roofs from CGAL or Blender, offset/bevel use.
- 2026-12-23: `examples/butterfly_subdivision.py` 10/10 in about 3 s: original vertices bit-identical after 3 steps
  on five meshes, V + E and 4F with Euler characteristic, 3/4 + sum s_j = 1 for K 3..20, cubic heights reproduced on
  the regular lattice to 2e-13 (quartic 1.2e-2 off), affine invariance 2e-15, edge points the same from either end,
  edge-point-to-midpoint gap falling 0.276 per step, max dihedral 46 -> 26 -> 14 -> 8 -> 4.5 deg, ring normal spread
  at valence 3 after 5 steps 109.5 deg original vs 10.9 modified (valence 4: 4.8 vs 6.1), icosahedron radius
  0.96-1.00 vs Loop 0.70-0.71; render viewed. Untested: the 10-point tension (w != 0) stencil, boundary and crease
  rules, both-ends-extraordinary fairness, limit tangents.
- 2026-12-23: `examples/shape_grammar.py` 10/10 in about 1.5 s: Subdiv 17 as (2, 1r, 2r, 1.5) -> 2, 4.5, 9, 1.5
  and the overrun case, Repeat counts ceil(W/2.4) with equal tiles summing to W, 269 shapes with every child inside
  its parent (9e-16) and leaves covering the facade exactly, 89 expansions with levels never decreasing, replaced
  shapes kept and queryable, occlusion 30 / 5 / 1 tiles none / part / full with 30 windows and none behind the annex,
  snapped ledges 0 m off vs 0.253 m unsnapped, 0/6 vs 6/6 mixed floors, style frequencies within |z| 1.15 over 900
  floors, same seed same building; render viewed. Untested: 3D volumes beyond the drawn box faces, roofs, the
  papers' visibility queries, control-grammar locators (rows, columns), CityEngine itself.
- 2026-12-23: `examples/sqrt3_subdivision.py` 10/10 in about 2 s: F x3 per step and x9 per two, V + F, Euler
  characteristic on four meshes (torus chi 0), old valences kept and every new vertex valence 6, alpha_6 = 1/3 with
  alpha_n in (0,1) for n 3..20, flat lattice: inner vertices still (4e-16), new edges 1/sqrt3 at 30 deg to 1e-12, two
  steps put inner vertices on the 1/3 lattice (3.6e-15, 379/379 sites), octahedron stays inside its cage, old-vertex
  moves fall 0.333 per step on an all-valence-6 torus (icosahedron 0.32-0.40), max dihedral 1/3 per two steps,
  shrink equal to Loop, fixed-boundary slivers measured; render viewed. Untested: the boundary trisection rule, the
  adaptive (generation-indexed) refinement, the interpolatory sqrt(3) variant, limit-point evaluation.
- 2026-12-23: `examples/chimera.py` 10/10 in about 12 s: O(N) field equals the double sum to 3e-16, 73 locked and
  183 drifting at A 0.995 and beta 0.18 with Omega -0.7314, the rule R(x) >= |Delta| matches 99.2% of oscillators,
  R(x) fits |c + a cos x| to 6e-3, drift rates sqrt(Delta^2 - R^2) within 1.7% (median), the in-phase state turns
  at -sin(alpha) exactly, A 0 locks everyone, same seed same run; render viewed. Untested: the exponential
  Kuramoto-Battogtokh kernel, 2D spiral chimeras, chimera drift and collapse at small N, the (A, beta) stability map.
- 2026-12-23: `examples/eden_growth.py` 10/10 in about 32 s: a 30000-cell lattice cluster is compact, its axis vs
  diagonal extent within run scatter, 7779 off-lattice discs never overlap (closest pair 1.000000000), off-lattice
  radius round to 0.5%, front speed 0.500 vs Takeuchi's 0.5139, off-lattice width rising (fit 0.32 over t 55-115),
  strip beta 0.317 (L 1024, 8 runs), saturation alpha 0.37 at L 16-64, same seed same cluster; render viewed.
  Untested: Tracy-Widom fluctuation statistics, Takeuchi's exact inactivity test, noise-reduced Eden, 3D, GPU.
- 2026-12-23: `examples/pulse_coupled.py` 10/10 in about 5 s: f and g inverse to 2e-16 and concave, h' = -e^(b eps)
  and R' = e^(2 b eps) exactly (1.349859), a pair escapes the fixed point at that rate and locks after 43 rounds,
  30/30 starts of 100 flies synchronise (17-52 cycles) with groups never splitting, linear f keeps a pair apart for
  2000 flashes, b -3 settles at the attracting fixed point 0.541352, median sync time falls with eps (63.8, 24.3,
  11.7) and b (50.0, 24.3, 12.7), event times match 1e-5 fixed steps, same seed same history; render viewed.
  Untested: delays, refractory periods, local (spatial) coupling, noise, different frequencies per fly.
- 2026-12-22: `examples/kuramoto.py` 10/10 in about 28 s: mean-field form equals the pairwise sum to 9e-16, RK4
  order 3.99, r = sqrt(1 - K_c/K) within 0.001 for K 1.25-4 (N 4000, gamma 0.5), r 0.050 / 0.021 / 0.017 below K_c
  for N 500 / 2000 / 8000, locked phases at sin(theta - psi) = omega/(K r) to 6e-3 and a locked fraction 0.8710
  vs 0.8712 predicted, drifters at sqrt(omega^2 - (K r)^2) (median error 0.06%), Gaussian onset between 0.85 and
  1.15 K_c, identical oscillators to r = 1, lattice waves deterministic; render viewed. Untested: pulse-coupled
  (Mirollo-Strogatz) fireflies, noise, networks other than all-to-all and the square lattice, GPU.
- 2026-12-22: `examples/doo_sabin.py` 10/10 in about 4 s: V' = 2E, E' = 4E, F' = F + E + V with Euler
  characteristic and consistent orientation on four meshes, all new vertices valence 4, face weights sum to 1 (cos
  formula alone 3/4), quads 9:3:3:1, face-map eigenvalues 1, 1/2, 1/2, 1/4... for n 3..10, quad torus equals tensor
  Chaikin to 3e-16, non-quad count fixed and pentagons shrinking by 0.5000 per step, affine invariance 2e-16, max
  dihedral 45 -> 30.5 -> 18.9 -> 10.6 -> 6.1 deg; render viewed. Untested: boundaries and creases, exact
  evaluation, the simpler centroid-averaging variant, sqrt(3) and mid-edge schemes.
- 2026-12-22: `examples/loop_subdivision.py` 10/10 in about 3 s: V + E, 2E + 3F, 4F and Euler characteristic over 3
  steps on five meshes (torus chi 0), valence-6 masks equal the quartic box-spline mask (10/16, 1/16; 3/8, 1/8), 1-ring
  eigenvalues match 1, 5/8 - n beta and 3/8 + cos(2 pi k/n)/4 to 1e-15 for n 3..12 with 5/8 - n beta = l1^2, Loop =
  Warren at n 3 and 6, limit-point formula with vertex and ring rates as predicted, affine invariance 2e-16, max
  dihedral 22.1 -> 12.7 -> 6.5 -> 3.3 -> 1.65 deg; render viewed. Untested: boundaries and creases, Stam's exact
  evaluation, Butterfly and sqrt(3) schemes, adaptive subdivision, GPU.
- 2026-12-22: `examples/falling_sand.py` 10/10 in about 11 s: a 700-grain pour keeps every grain and settles to
  flanks of 0.93 cells per cell (Margolus 1.00, centre offset 0.00), scan-order bias +5.13 vs -0.08 cells for sand
  and -8.7 / -15.7 vs -2.1..+1.2 for water, one row per step (a top-down scan without the moved flag falls 49 rows
  in 1 step), water level flat to 1 cell, sand under water under oil with counts kept, the 16-state block table
  mirror-symmetric, conserving and idempotent, Margolus 0.5 ms per step on 400x600 vs 60 ms for one Python scan step,
  same seed same pile; render viewed. Untested: fire, gas, rigid bodies, chunked multithreading, a GPU or p5.js
  version, cell velocity.
- 2026-12-22: `examples/diamond_square.py` 10/10 in about 4 s: 1D midpoint displacement within 3.6% of lag^(2H) on
  dyadic pairs for H 0.3 / 0.5 / 0.8, odd/even lag-2 variance 0.998 / 0.867 / 1.249 (stationary only at H 0.5),
  diamond-square keeps control points exactly while square-square moves them, crease ratio 9.06 vs 1.00 with no noise
  and 1.178 vs 0.993 (spectral 1.002) with noise, structure-function slopes 0.60 / 0.94 / 1.44 for 2H 0.6 / 1.0 / 1.6
  (spectral 0.67 / 1.02 / 1.51 at the same lags), spectrum slope -2.54 / -3.52 for -2.6 / -3.6, seamless wrap 0.984,
  same seed same map; render viewed. Untested: non-power-of-2 sizes, triangle subdivision, GPU, a p5.js version.
- 2026-12-22: `examples/catmull_clark.py` 10/10 in about 8 s: V + E + F vertices and Euler characteristic kept
  (cube, prism, ring of 8 cubes), all quads after one step, extraordinary count 6 -> 8 -> 8 -> 8 on a prism,
  valence-4 regions equal tensor-product B-spline refinement to 4e-16, convergence to the limit point at 1/4 per
  step, max dihedral 90 -> 43 -> 26 -> 14 -> 7 -> 3.5 deg, all 48 cube symmetries kept, affine invariance 4e-16 and
  bounding box kept, the ring stays genus 1; render viewed. Untested: boundaries, creases and corners (semi-sharp
  rules), Stam's exact evaluation, Loop and Doo-Sabin schemes, OpenSubdiv.
- 2026-12-22: `examples/seashell_patterns.py` 10/10 in about 15 s: Hopf point sigma_H = 0.98467 with period 6.348,
  oscillation at 0.995 sigma_H with period 6.391 (grows 16x) and decay at 1.005 (0.40x), relaxation spikes at
  sigma 0.2 (period 41.47, converged to 0.03% between dt 0.01 and 0.005), diffusion locking, pacemaker period 34.6
  and linearly widening entrained zone, Turing check at sigma 1.2 and 36 stationary peaks vs 34.3 predicted; four
  shells viewed. Untested: branching (hormone feedback), crossing lines, cone-shaped shell geometry, colour by a
  second pigment.
- 2026-12-22: `examples/gierer_meinhardt.py` 10/10 in about 40 s: uniform state exact and stable without diffusion,
  single-mode growth equal to the top eigenvalue of J - k^2 D to 0.001 (5 modes, both signs), Turing threshold
  Dh_c = 11.858 (noise variance 4.5e-16 x at 0.85 Dh_c, 2.2e5 x at 1.2 Dh_c), saturation threshold kappa_c = 0.0695
  the same way, pattern wavenumber 0.550 / 0.530 vs fastest 0.535 / 0.544, spots vs stripes by skew and area,
  positivity, 10 vs 42 peaks on 128 vs 512 units, dt 0.05 (12x the explicit diffusion limit) within 0.47% of dt 0.01
  mid-growth; render viewed. Untested: GM 1972's depletion (substrate) model, source gradients and polarity, growing
  domains, seashell (1D + time) pictures, GPU.
- 2026-12-21: `examples/multiscale_turing.py --selftest` 9/9 in about 2 s (FFT disc = direct average, wavelength
  doubles with the radius, field spans [-1, 1], pattern visible by step 20 and settling, every scale wins pixels and
  adds fine detail, 4-fold and 5-fold symmetry, tileable, deterministic) plus a render check; `multiscale_turing.png`
  (5 scales, plain and 5-fold, 200 steps, about 30 s) viewed. Untested: GPU version, weighted scale selection,
  colour blending schemes beyond the one shown.
- 2026-12-21: `examples/lyapunov_fractal.py --selftest` 9/9 in about 3 s (ln 2 at r = 4, fixed-point branch ln|2 - r|
  to 1e-13, logistic-map signs around 3.57 and the period-3 window, superstable floor, letter swap = mirror bit for
  bit, 'A' ignores b, convergence, rotation sensitivity, AB 21% chaotic) plus a determinism check;
  `lyapunov_fractal.png` (AB, AABAB, BBBBBBAAAAAA) viewed. Untested: 3D versions with a third letter, GPU rendering.
- 2026-12-21: `examples/buddhabrot.py --selftest` 8/8 in about 4 s (bulb rejection never drops an escaping c and
  leaves the picture bit-identical; all orbit points land in |z| <= 2; Nebulabrot channels nested per pixel; limit
  sensitivity; mirror error halves when samples x4; grid beats random; escape is permanent), plus 2 render checks;
  `buddhabrot.png` (1.5M samples, about 30 s) viewed. Untested: Green's 50000-step limits and billions of samples,
  importance sampling (Metropolis), the anti-Buddhabrot.
- 2026-12-21: `examples/image_quilting.py --selftest` 10/10 in about 2 s: DP cut = brute force on 30 surfaces; FFT
  window errors = direct sums; chosen block within 1.1 x the best; boundary jump ratio 1.15 quilted vs 3.92 matched
  without the cut and 17.9 for random blocks; colour mean within 0.006, std within 6.7%; 120 distinct blocks of 121;
  stripes keep their frequency; transfer correlation with the target 0.75, 0.76, 0.77 over 3 passes (plain quilt
  -0.07) while the boundary ratio stays under 1.5. `image_quilting.png` viewed. Untested: photographic samples, the
  paper's optional blur between passes, other correspondence maps (orientation).
- 2026-12-21: `examples/marbling.py` (drops, straight and circular tines, vortex; exact inverse raster renderer and
  adaptively subdivided vector renderer with SVG; from Jaffer's "Dropping Paint" and "Mathematics" pages, nothing
  copied). `--selftest` passes 9 checks in about 20 s: inverse after forward to 3e-12 for all four maps; Jacobian
  determinant 1 to 2e-6; six drops at one point leave boundaries at sqrt(6..1) r to 7e-14; after 40 overlapping
  drops and 8 tines every drop still covers pi r^2 of pixels (0.06% average, 0.26% worst, 2x2 supersampling);
  vector and raster renders differ on 1.35% of pixels, 5 of 360000 away from a boundary (sub-pixel filaments);
  a tine moves points z u^d exactly; a drop combed by 12 alternating tines keeps its polygon area to 1e-3 with an
  outline 2.2x longer; with its 64 starting points only, edges reach 38 px and cut the zigzag's tips; the 116-op
  gallery pattern renders at 800x800 in about 7 s. Untested: wavy and serpentine tines, Oseen-flow strokes, paint
  bleeding, printing the SVG on a plotter.
- 2026-12-21: `examples/dual_contouring.py` (QEF vertices on surface-nets faces, batched SVD with 0.1 truncation,
  bisection for the crossings, CSG helpers; from Ju, Losasso, Schaefer and Warren 2002 and Boris the Brave's
  tutorial, nothing copied). `--selftest` passes 7 checks in about 6 s: an axis-aligned box off the grid has all 8
  corners to 3e-8 cells and its volume exact, where surface nets and marching tetrahedra miss corners by 0.83 and
  0.65 cells; a rotated box gives 4 of 8 corners exactly (3 of the others sit in cells with no sign change) and
  96.5% of vertices within 1e-3 cells of the surface vs 85.5% for surface nets; on a CSG part the 99th-percentile
  vertex distance is 0.031 vs 0.210 cells; faces identical to surface nets, so the non-manifold edges are too (10 on
  the rotated box, 2 on the CSG part); without truncation vertices fly 29000 cells. Interpolated crossings first
  put the corners 0.17-0.6 cells off: near a box corner the SDF is not linear along an edge.
  Untested: octree simplification, manifold dual contouring, GPU.
- 2026-12-21: `examples/isosurface_mesh.py` (marching tetrahedra and naive surface nets in NumPy, OBJ export, a
  painter's-algorithm render; from Paul Bourke's "Polygonising a scalar field" and 0fps's "Smooth voxel terrain
  (part 2)", nothing copied). `--selftest` passes 10 checks in about 8 s: a plane's vertices on the plane to 1.5e-16
  with outward normals; spheres at 17 / 33 / 65 samples closed, oriented, V - E + F = 2 for both methods; marching
  tetrahedra area -0.63 / -0.16 / -0.04% and volume -1.22 / -0.31 / -0.08% (4.0x per halving), surface nets about
  2.3x those errors; 3.0x fewer triangles with surface nets; torus 0 and two fused tori -2 for both; metaballs split
  and merge; on white noise marching tetrahedra stays manifold while surface nets has 2176 edges with 4 faces; OBJ
  round trip; a 97^3 gyroid in 0.9 s. Untested: marching cubes' own 256-case table, dual contouring (sharp creases
  such as the gyroid's ball clip come out stair-stepped), GPU versions.
- 2026-12-20: `examples/aizawa_halvorsen.py` (Halvorsen symmetry, invariant line, exponents; Aizawa polar form, z axis,
  symmetry breaking, chaos vs torus; circulant flow equilibria from Rajagopal et al. 2025; MathWorld, arXiv 2603.15155,
  nothing copied).
- 2026-12-20: `examples/ikeda.py` (Ikeda map: complex/real forms, det J = u_x u_y, exponents of the u = 0.9 attractor,
  period-doubling flip points by Newton on f^p, Feigenbaum ratios, Lyapunov plane; from Wikipedia and arXiv 2408.11254,
  nothing copied).
- 2026-12-20: `examples/chaotic_maps.py` (Henon attractor dimensions and exponents, standard map area, reversibility,
  golden-curve fence, diffusion and entropy; from Wikipedia and the Scholarpedia standard-map article, nothing copied).
- 2026-12-20: `examples/chaotic_flows.py` (Roessler and Thomas flows, c sweep, Lyapunov spectra, labyrinth walk;
  from Brown AM34 notes, Wikipedia and arXiv 2408.09525, nothing copied).
- 2026-12-20: `examples/schottky.py` (Moebius pairings of circles, depth-first limit sets, Indra's necklace;
  from Wikipedia's Schottky group and Indra's Pearls pages and a Luxembourg student report, formulas our derivation).
- 2026-12-19: `examples/droste.py` (straight and twisted Droste effect by pulling back through log and exp,
  self-similarity of the twist; from the Leiden "Escher and the Droste effect" pages, formulas our derivation).
- 2026-12-19: `examples/integer_sequences.py` (Recaman arcs, Thue-Morse turtle, Collatz coral and stopping
  times; facts checked against OEIS A005132 and Wikipedia, drawings our own).
- 2026-12-19: `examples/circle_inversion.py` (inversion of points and circles, annular and inverted Steiner
  chains, Pappus chain by inversion at A, inverted raster picture; from Wikipedia, formulas our derivation).
- 2026-12-19: `examples/lorenz.py` (Lorenz flow with RK4 and its tangent map, Benettin Lyapunov spectrum,
  Kaplan-Yorke dimension, Lorenz return map, rho sweep; written from Bourke's page and course notes, nothing copied).
- 2026-12-19: `examples/hitomezashi.py` (hitomezashi from bit sequences, loop tracing, parity colouring,
  region counting; checks the loop theorems of Defant and Kravitz, arXiv 2201.03461, nothing copied).
- 2026-12-19: `examples/percolation.py` (site and bond percolation on square, triangular and honeycomb
  lattices, vectorised cluster labelling checked against a flood fill, threshold and exponent measurements;
  written from Wikipedia's Percolation threshold and Percolation critical exponents pages, nothing copied).
- 2026-12-19: `examples/fractal_dimension.py` (Cantor, Koch, Sierpinski, carpet, Vicsek, Menger and
  Minkowski fractals as exact rasters or polylines, 1D/2D/3D box counting, log-log fits and their pitfalls;
  written from Wikipedia's Minkowski-Bouligand dimension and List of fractals by Hausdorff dimension pages,
  nothing copied).
- 2026-12-19: `examples/rosettes.py` (C_n and D_n rosettes from symmetrised polar fields, two-mirror
  kaleidoscope folding with Brewster's angles, three-mirror triangle kaleidoscopes; written from Wikipedia's
  Point groups in two dimensions and Kaleidoscope pages, nothing copied).
- 2026-12-19: `examples/isometric.py` (true isometric and 2:1 dimetric projections, pixel line steps,
  diamond tiles and screen-to-tile picking, painter's-algorithm voxels checked against a ray cast; written
  from Wikipedia's Isometric projection and Isometric video game graphics pages, nothing copied).
- 2026-12-19: `examples/weaving.py` (weaving drafts to drawdowns, plain, twill and satin structures,
  colour-and-weave houndstooth, point-threaded diamond twill, fabric analysis back to a draft; written from
  Wikipedia's Weaving, Twill, Satin weave and Houndstooth pages, Handwoven's draft guide and Arizona's
  Fabric Analysis notes, nothing copied).
- 2026-12-19: `examples/prime_spirals.py` (Ulam spiral from any start, Sacks spiral, Klauber's triangle,
  ray quadratics, prime-richness ratios, diagonal excess vs random dots; written from Wikipedia's Ulam spiral
  page, nothing copied).
- 2026-12-19: `examples/lissajous_knots.py` (Lissajous and billiard knots, projection crossings, arcs and
  signs, exact Alexander polynomials, checks of the page's square, mod-2 square and Arf claims; written from
  Wikipedia's Lissajous knot page, nothing copied).
- 2026-12-19: `examples/self_avoiding.py` (exact SAW counts to 10 steps, shortest trapping walk, growing
  walks, pivot-algorithm sampling with a uniformity check and the n^(3/4) law; written from Wikipedia's
  Self-avoiding walk page, nothing copied).
- 2026-12-19: `examples/frieze.py` (all 7 frieze groups with Conway's names, footprint friezes and
  symmetrised strip functions, checks against Wikipedia's symmetry table, no extra symmetry, pixel-exact
  footprints; written from Wikipedia's Frieze group page, nothing copied).
- 2026-12-19: `examples/evolution.py` (Nature of Code string GA, Sims-style expression images with six
  mutation kinds, subtree crossover and Lisp text, automatic or favourite-based selection; written from
  Sims' SIGGRAPH 1991 paper and The Nature of Code ch. 9, nothing copied).
- 2026-12-19: `examples/torus_knots.py` (torus knots and links, diagram crossings and alternation,
  double-reflection tube frames with closing-angle correction, painter's-algorithm tube render, OBJ export;
  written from Wikipedia's Torus knot, the Wang et al. RMF abstract and Hanson's TR407, nothing copied).
- 2026-12-19: `examples/domain_coloring.py` (domain colouring with the page's HSL scheme and an OKLab
  version, modulus and phase bands, winding numbers; written from Wikipedia's Domain coloring and
  Argument principle pages, nothing copied).
- 2026-12-19: `examples/wallpaper.py` (all 17 wallpaper groups as operation sets in lattice coordinates,
  patterns by averaging random waves over the group, checks for exact and no extra symmetry, mirrors vs
  glides, p3m1 vs p31m, orbifold cost; written from Wikipedia's Wallpaper group page, nothing copied).
- 2026-12-19: `examples/random_walks.py` (Brownian and Levy walks, accept-reject sampling, loop erasure,
  Wilson's uniform spanning tree mazes; written from Wikipedia's Loop-erased random walk and Levy flight
  pages and The Nature of Code ch. 0, nothing copied).
- 2026-12-19: `examples/op_art.py` (op art warps: compressed checkerboard, radial lens bulge, wavy line
  field with a crossing-free spacing rule; moiré of parallel, rotated and ring gratings, fringe speed;
  written from Wikipedia's Op art, Moiré pattern and Line moiré pages, nothing copied).
- 2026-12-19: `examples/wang_tiles.py` (edge Wang tile sets of 8/12/18, random scanline tiling,
  diamond-sample textures with feathered seams, corner tiles, the 47-tile blob set and autotiling;
  written from Cohen, Shade, Hiller and Deussen 2003 and Boris the Brave's Classification of Tilesets,
  nothing copied).
- 2026-12-18: `examples/phyllotaxis.py` (Vogel sunflower heads, parastichy detection, angle sensitivity,
  rational spokes, the cylindrical model with ABOP's hexagonal (5, 8, 13) and (3, 5, 8) points, the
  Fibonacci sphere lattice and its cap-area test; written from ABOP chapter 4, MathWorld's Vogel Spiral
  and Gonzalez arXiv:0912.4540, nothing copied).
- 2026-12-18: `examples/guilloche.py` (band rosettes between wavy envelopes, geometric-lathe roulettes with
  phasing, rose-engine cams with pumping, straight-line engine, moiré beat of sampled fine lines, SVG
  export; written from Wikipedia's Guilloché, MathWorld's Guilloche Pattern, Pegg's MAA column and
  Keith Peters' Coding Curves 12, nothing copied).
- 2026-12-18: `examples/apollonian.py` (Apollonian gaskets from Descartes' theorem and its complex form,
  integral gaskets, gaskets from any three tangent circles, the D3 gasket, swaps as inversions in dual
  circles, a random-inversion chaos game, SVG export; written from Wikipedia's Apollonian gasket and
  Descartes' theorem pages and Graham et al. arXiv math/0010298, nothing copied).
- 2026-12-18: `examples/escape_time.py` (Mandelbrot and Julia sets with smooth count, distance estimate
  and histogram colouring, cardioid/bulb and periodicity tests, inverse iteration for Julia boundaries,
  Burning Ship, Newton basins with damping; written from Wikipedia's Plotting algorithms for the
  Mandelbrot set, Julia set, and Wikiwand's Burning Ship and Newton fractal pages, nothing copied).
- 2026-12-18: `examples/ifs_flames.py` (chaos game for affine IFS and polygons with vertex rules,
  Barnsley fern, deterministic IFS, |det| probabilities, fractal flames with 14 variations, colour index,
  log-density display with gamma and vibrancy, supersampling, random flame search; written from Draves
  and Reckase's paper and Wikipedia's Barnsley fern, Chaos game and Fractal flame, nothing copied).
  11 checks; density estimation filtering, final transforms and animation untested.
- 2026-12-18: `examples/mirror_curves.py` (mirror curves on a grid of dots: trace, gcd rule, joining
  mirrors, kolam with 4-fold turn symmetry, Celtic over/under weave, Chaikin rounding, single-path SVG;
  written from Jablan et al. arXiv:1106.3784, the Visual Mathematics mirror-curves pages and Wikipedia's
  Kolam, nothing copied). 11 checks; physical drawing or plotting untested.
- 2026-12-18: `examples/maurer_rose.py` (rose curves with integer and rational k, Maurer roses, times-table
  chords and their envelope, single-path SVG; written from Wikipedia's Maurer rose, Rose (mathematics)
  and Cardioid articles, nothing copied) added; `--selftest` passes 11 checks in about a second: petal
  counts for k = 1..8, closing ranges and petals for 7 rational k, rose area pi/4 or pi/2, 361-point
  closed walk, distinct-vertex count from gcd(d, 360) on 18 (n, d) pairs, d = 1 within 0.0006 of the
  rose, (n, 360 - d) mirrored, chord envelope (m P + Q)/(m + 1) vs neighbouring-chord intersections,
  m - 1 cusps at radius (m-1)/(m+1), SVG path. Untested: a physical plot, animated d sweeps.
- 2026-12-18: `examples/langtons_ant.py` (Langton's ant, Turk-Propp rule-string ants, relative turmites,
  reverse stepping, symmetry test; written from Wikipedia's Langton's ant and Turmite articles, nothing
  copied) added; `--selftest` passes 11 checks in about 2 s: the first 4 steps, the highway from step
  9977 with period 104 and a 2-cell diagonal shift, 11000 steps undone back to a blank grid, 10 random
  starts escaping, LLRR / RLLR returning to symmetry while RL / RLR stop, LRRRRRLLR's 180 x 180 square
  97% coloured, colour = visits mod k, turmite isotropy, 1M steps in 0.2 s. Untested: hexagonal ants,
  absolute turmites, more than one ant.
- 2026-12-18: `examples/marching_squares.py` (contour lines of a sampled field with interpolated ends,
  saddle rules, edge-keyed joining into polylines, topographic map, metaball levels; written from the
  Wikipedia Marching squares article and Jamie Wong's metaballs article, nothing copied) added;
  `--selftest` passes 11 checks in about a second: the 16-case table, circle radius error 0.008 vs
  0.5 cells for midpoints, area and length within 0.2%, closed loops on a padded field, even-odd fill
  vs threshold IoU 0.98, nested levels never touch, metaball outline at f = 1 and the merge at gap
  2 sqrt(2) r, saddle rule vs the true centre (84 of 129), every crossed edge used twice, 9 levels of
  601^2 in 0.3 s. Untested: marching cubes (3D), smooth GLSL isolines, plotter output.
- 2026-12-18: `examples/space_filling_curves.py` (Hilbert and Peano curves built by copying and
  mirroring numpy arrays, Moore and Gosper L-systems, Z-order bit interleaving, curve-order dithering;
  written from Wikipedia's Hilbert curve, Moore curve, Z-order curve and Gosper curve articles) added;
  `--selftest` passes 11 checks in under a second: Hilbert, Peano and Moore cover their grids once with
  unit steps; Moore closes; Z-order matches bit interleaving and jumps up to 127 cells; Hilbert windows
  1.46 vs Z-order 2.79; aligned 8x8 blocks are single runs in Hilbert and Z-order, not row-major;
  dithering along Hilbert keeps every block within 0.96 px; Gosper 7^n steps, no repeated point, end
  at sqrt(7)^n, 19.107 degree turn per order. Untested: 3D Hilbert, Hilbert index of arbitrary
  rectangles, plotter output.
- 2026-12-18: `examples/dragon_curve.py` (Heighway dragon from the regular paperfolding sequence, four
  dragons around a point, twindragon and terdragon L-systems; written from Wikipedia's Dragon curve and
  Regular paperfolding sequence articles) added; `--selftest` passes 11 checks in about 2 s: the
  lowest-set-bit rule, folding and substitution give the same 4095 turns; runs of at most 3; no edge
  used twice up to order 16; 6727 double points at order 14, no crossings; end distance sqrt(2)^n;
  inside + boundary/4 = 0.4997 of 2^n at n = 16; boundary ratio 1.70 (dimension about 1.53); four
  dragons share no edge and cover the start's neighbourhood; twindragon closes; terdragon 3^n steps.
  Untested: Levy C curve, other folding sequences, SVG plotter output.
- 2026-12-18: `examples/penrose_pentagrid.py` (Penrose P3 rhombus tilings from de Bruijn's pentagrid,
  cut and project, five-wave quasicrystal interference; written from David Austin's AMS Feature Column,
  Wikipedia's Penrose tiling article and the preface of D'Andrea's guide) added; `--selftest` passes 11
  checks in about 2 s: unit rhombs with 36/72/108/144 corners and area ratio phi; 2931 thick / 1816 thin
  (1.614); every edge shared by two rhombs; 600 random points each in exactly one rhomb; 7 vertex kinds
  with sum gamma 0 vs 11 with 0.3; fivefold symmetry for equal offsets; no translation symmetry;
  perpendicular image stays within radius 1.85 while the patch doubles; 5 waves are 10-fold symmetric.
  Untested: kite-and-dart (P2) tilings, deflation/substitution, other multigrids (7- or 8-fold).
- 2026-12-18: `examples/sandpile.py` (Abelian sandpile on a grid with a sink: batch toppling, odometer,
  Dhar's burning test, identity and inverses of the sandpile group, the one-cell fractal pile, random
  driving and avalanches; written from Meester, Redig and Znamenski's introduction and the Sage sandpile
  tutorial) added; `--selftest` passes 11 checks in about 12 s: three random serial orders match the
  batch result and odometer; final = start - L @ odometer; recurrent counts 192 (2x2) and 2415 (2x3)
  equal det of the reduced Laplacian; burning test = reachable from the full pile; the 20x30 identity
  and 5 inverses check out; the pile is D4 symmetric with diameter ~ N^0.48; a driven 48x48 pile ends
  recurrent at mean height 2.106. Untested: other graphs (hexagonal, torus), GPU/shader version.
- 2026-12-18: `examples/islamic_star.py` (Hankin's polygons-in-contact method on 4.4.4.4, 6.6.6, 4.8.8 and
  3.12.12 tilings, Kaplan's greedy ray pairing, strands, over-under interlacing solved as a parity
  problem, parquet deformations; written from Kaplan's Graphics Interface 2005 paper) added;
  `--selftest` passes 11 checks in about 2.4 s: the tilings fill a lattice cell exactly (e.g. 3.12.12
  12.0622) with unit edges; regular-polygon star tips sit at the closed-form distance to 5.5e-7 for
  n = 4, 6, 8, 12; theta near 0 reaches the vertices and near 90 the centre; Kaplan's figure-3 angles
  pair every ray inside its tile; strands run straight through contact points (58 strands from 600
  segments); nodes are tips or 4-way crossings; the octagon motif is 8-fold; interlacing has 0 conflicts
  on all four tilings; no crossings inside tiles; a 4.8.8 parquet deformation drifts 22.8 -> 67.2 degrees
  with every ray paired. Untested: Kaplan's rosette transform and second pass, non-regular tilings
  (Altair, girih tiles), SVG/plotter output, strap outlines with exact miter joins.
- 2026-12-18: `examples/string_art.py` (thread portraits on a ring of pins: super-sampled canvas, clamped
  overlap, error-driven greedy that winds one continuous thread, the darkest-line shortcut for comparison,
  importance maps; written from Birsak et al. 2018 and Demoussel et al., Bridges 2022) added; `--selftest`
  passes 11 checks in about 6 s: 64 pins give 2016 chords; rasterised chords are gap-free with Bresenham's
  count; an opaque chord drawn twice changes nothing, 30% thread stacks then clamps; least squares wants
  48% of 496 weights outside [0, 1]; ss = 1, 2, 4 give 2, 5, 16 grey levels and RMS 0.351, 0.238, 0.204;
  the greedy error never rises and stops on its own (0.394 -> 0.204 at 61 chords); 30% thread takes 173
  chords to 0.166; on a pale image the greedy stops at 12 chords (0.116) while darkest-line reaches 0.682
  at 400; weighting the eyes 20x cuts their RMS 0.209 -> 0.109; the path is one thread with 2 odd pins.
  Untested: real photos, Birsak's remove step and pin-wrap sides, colour threads, a winding machine.
- 2026-12-18: `examples/harmonograph.py` (damped lateral and rotary harmonographs drawn with additive ink,
  written from Wikipedia's harmonograph page and Keith Peters' Coding Curves 05) added; `--selftest`
  passes 10 checks: undamped 1:1 is an ellipse of area pi A B |sin dphi|; 3:2 closes after 2pi and not
  pi; fitted peak decay equals d; detuning by 0.01 brings the line back every 314.2 = pi/delta; with
  A = 390 px and d = 0.001, 93.3% of 10 million points sit under half a pixel; a lateral swing is two
  counter-rotating circles of half size (rebuilt to 5e-15), linking it to Fourier epicycles; RK4
  pendulum: small-swing period matches 2pi sqrt(L/g) and lengths 4:9 give 3:2; 30 degrees runs 1.0174x,
  matching the elliptic-integral series; the pen stays inside the summed envelope. The 4-panel render is
  identical on two runs. Untested: a p5.js or plotter (SVG) version, pintographs, real-machine friction.
- 2026-12-18: `examples/superformula.py` (Gielis superformula in 2D, a log-space form for huge n, and the
  3D supershape as a spherical product with a painter's-algorithm render; written from Paul Bourke's
  supershape page and Wikipedia) added; `--selftest` passes 12 checks in about 0.6 s: m = 0 and m = 4,
  n = 2 are unit circles; m = 4, n1 = n2 = n3 = n is the superellipse to 3e-15 for n = 1/2 .. 20; polar
  areas match the gamma formula (Piet Hein's n = 2.5, 6:5 gives 4.057122), 2pi and 2; m = 5 is 5-fold
  only with n2 = n3 (otherwise it needs 2 turns, m = 6 is 3-fold), always mirror-symmetric; m = 7/6 closes
  after 6 turns with n2 = n3 and 12 otherwise, 1/6 after 6 (Bourke's 12pi); 60% NaN without abs; n = 4000
  direct gives 988 inf samples, log space stays on the square to 1.7e-4; starfish max/min radius 1.23 ->
  181 as n1 goes 0.5 -> 0.02; two circles make the unit sphere (volume 4.1869 vs 4.1888), two n = 200
  squares a cube (max-norm 1 +- 0.0035, volume 7.995); the m = 7 starfish mesh closes at the poles. The
  3-panel render is identical on two runs. Untested: OBJ/STL export, the toroidal variant, separate m for
  the two terms, a shader or p5.js version.
- 2026-12-17: `examples/hyperbolic_tiling.py` (regular {p,q} tilings in the Poincaré disc by folding
  into the fundamental triangle, written from the hypertiling paper's disc model and edge-reflection
  constant) added; `--selftest` passes 10 checks in about 0.5 s: only (p-2)(q-2) > 4 is accepted; the
  third mirror is a geodesic (c^2 - 1 = R^2 to 4.4e-16); the vertex angle is pi/q and cosh of the vertex
  distance equals cot(pi/p)cot(pi/q) (both to 4.4e-16); inversion in the mirror keeps hyperbolic distance
  (8.0e-15 over 400 pairs); 70536 {7,3} pixels fold home in at most 51 reflections; the measured {7,3}
  triangle area 0.07488 matches Gauss-Bonnet 0.07480; colours agree after a 2pi/7 turn about the centre and
  a 2pi/3 turn about a vertex; breadth-first {7,3} layers have 7, 21, 56, 147, 385 tiles (ratio 2.619,
  golden ratio squared 2.618); the panned render is identical twice. The 5-panel render takes about 1 s
  and is identical on two runs; `--p 5 --q 5 --size 400` was run. Untested: Escher-style motif warping,
  a GPU shader, uniform (non-regular) tilings, the half-plane and Klein models, a proper tile colouring.
- 2026-12-17: `examples/photomosaic.py` (photomosaic from a generated tile pool: k x k colour signatures,
  nearest / greedy / optimal no-repeat matching with an own Hungarian solver, shift-and-scale colour
  correction after Finkelstein & Range) added; `--selftest` passes 10 checks in about 12 s: the cost matrix
  equals direct distances (8.9e-15); finer signatures average back to the mean colour; the solver equals
  brute force over every permutation on 20 small problems (gap 0); on 432 cells and 600 tiles total cost is
  nearest 53.88 (394 repeats) <= optimal 225.47 <= greedy 307.39; no random pair or free-tile swap improves
  the optimum (0 of 2000); the 3x3 signature lowers pixel MSE from 0.0398 to 0.0340; correction hits the cell
  mean to 6.8e-15, stays in [0, 1] and a pure shift keeps contrast; MSE falls 0.0340 / 0.0265 / 0.0214 /
  0.0183 as correction goes 0 / 0.3 / 0.6 / 1; cell-mean correlation with the target is 0.807 raw and
  0.966 with 60% correction (random tiles 0.024), and optimal cost falls with pool size; renders repeat. The
  5-panel render (2400 tiles, 660 cells) takes about 4 s and is identical on two runs; `--target` with
  `--tiles-dir` (30 tiles, falls back to repeats) and with generated tiles was run. Untested: real photo
  pools, Lab or wavelet signatures, adjacency penalties against neighbouring repeats, non-grid
  (Voronoi or variable-size) cells, video mosaics.
- Reference-only (not executed): the p5.js usage block in `js-snippets.md` (needs a browser) and the
  three.js remark; JS snippets were run in Node, not inside p5/three.
