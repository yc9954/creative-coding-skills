# Learning log

One entry per day of new knowledge added to this repo. Newest first.

Each entry:

```
## YYYY-MM-DD: short title
- Added: what was added and where (skill, file)
- Sources: pages actually opened
- Checked: how it was verified, or "untested" with the reason
- Coverage: which row of docs/coverage.md changed
```

<!-- entries below -->

## 2027-01-03: Cornoid

Read MathWorld on the cornoid. The foot of the perpendicular from one end of a horizontal chord of a circle to the tangent at the other end traces it, matching the parametrization to 5e-16, and the points sit on the stated sextic. The curve crosses itself at (0, +-sqrt(2) a), closing two small loops. A winding-number grid showed why the areas fit together: the loops have winding 2 and the rest winding 1, so the shoelace 3 pi/2 equals 4 + 2 x 2 x loop, which gives the loop area (3 pi - 8)/8 exactly, and the union is the envelope (3 pi + 8)/4. The length 10.6017029 a matched both the polyline and MathWorld's elliptic form with k^2 = -2. Added `examples/cornoid.py` (6/6).

## 2027-01-02: Atriphtaloid

Read MathWorld and 2dcurves on the atriphtaloid, the 'frictionless sea' sextic x^4 (x^2 + y^2) = (a x^2 - b)^2. Both pages show the shapes only as pictures, so I worked them out: solving for y gives two branches with the asymptote x = 0, the curve is circular (its top-degree part vanishes at (1, +-i)), and it stays within the largest root of x^3 = |a x^2 - b|. An oval appears beside each branch exactly when 4a^3 > 27b, the sign of the cubic's discriminant; at equality it shrinks to one isolated point. A grid count of pieces agreed. Added `examples/atriphtaloid.py` (6/6).

## 2027-01-02: Huzita-Hatori origami axioms

Read Wikipedia on the seven origami axioms and wrote a solver for each, treating a fold as a line and folding as reflection. Axioms 1-4 and 7 are direct constructions; axiom 5 is a circle about p2 meeting l1, giving 2, 1 or 0 folds; axiom 6 became a one-scalar root scan over the image of p1 on l1, giving up to three folds, each tangent to both parabolas as the page says. One axiom-6 fold set solved the heptagon cubic 8x^3 + 4x^2 - 4x - 1 = 0, so its three folds mark cos(2 pi k/7). Over 3000 random setups axiom 5 never gave more than 2 folds and axiom 6 never more than 3. Added `examples/origami_axioms.py` (6/6).

## 2027-01-02: Lill's method

Read Wikipedia on Lill's method, the 1867 picture behind Beloch's fold. Draw the coefficients as a path that turns 90 degrees each step, launch a line from the start and turn it at every segment line; if it lands on the end, -tan of the launch angle is a root. Measured: the landing misses by exactly p(x) along the last segment and the k-th turn sits at the k-th Horner partial value, so root finding is a sign scan over one angle. That found every real root of four polynomials, including zero and negative coefficients. The Thales circle solved 3x^2 + 5x - 2, clockwise turns gave -r, walking backwards gave -1/r, and the solution path's lengths over sqrt(1 + r^2) were the deflated polynomial's coefficients. Added `examples/lill_method.py` (6/6).

## 2027-01-02: Beloch's fold

Read Niijima's paper on Beloch's curve. One origami fold solves a real cubic x^3 - ax^2 - bx + c = 0: fold A(-1, 0) onto the line x = 1 and P(b, a + c) onto y = a - c, and the fold's y-intercept is a root. I built it as reflecting over the perpendicular bisector of A and (1, 2r), which gave the cube root of 2 and cos 20 degrees with one fold each. Reflecting P over every fold that keeps A on x = 1 traces a cubic, the paper's Beloch curve; it meets y = a - c once per real root. Its only singular point is P, and the sign of 4p + q^2 decides whether P is isolated, a cusp or a crossing, matching the Hessian -4(4p + q^2). The loop winds once around A when p > 1 and not at all when p < 1. Added `examples/beloch_fold.py` (6/6).

## 2027-01-02: Ophiuride

Read MathWorld and 2dcurves on the ophiuride, a cubic named after the brittle star. Its polar form r = (b sin theta - a cos theta) tan theta sat on the cubic for every (a, b) I tried, and a = 0 gave the cissoid of Diocles, whose circle-and-tangent construction I built too. MathWorld calls it the pedal of a parabola from a point on its vertex tangent without saying which; the parabola (y + a)^2 = -4bx, with its vertex tangent x = 0 through the origin, works to 1e-14. The curve has the asymptote x = b and a node at the origin with slopes 0 and a/b, which closes into the cissoid's cusp at a = 0. MathWorld's curvature formula uses an undefined t; with t = theta it matched finite differences, sign included. Added `examples/ophiuride.py` (7/7).

## 2027-01-02: Besace

Read 2dcurves on the besace and John D. Cook's attempt to fit the Meta logo with one. Eliminating t from x = a cos t + b sin t, y = -sin t (a cos t + b sin t) gives the quartic (x^2 + b y)^2 = a^2 (x^2 - y^2), which is Gerono's lemniscate at b = 0. The curve turned out to be Gerono's lemniscate of radius sqrt(a^2 + b^2), squashed by a/R and then sheared down the parabola -b x^2/R^2, which explains both the parabola limit (it stays exactly a/2 from that parabola) and the loop area (2/3) a R. This form always has width twice its height, so a logo of another aspect needs a separate y scale. The circle construction on 2dcurves was only in images, so it is untested. Added `examples/besace.py` (7/7).

## 2027-01-02: Talbot's curve

Read MathWorld and MacTutor on Talbot's curve, the negative pedal of an ellipse about its centre. The envelope of lines through each ellipse point perpendicular to its radius matched the parametric forms to 7e-16. Cusps and nodes both appear once e^2 > 1/2 (at a^2 + b^2 = 3c^2). The area formula held, but the length 4bK(e) only matched without cusps; with them it equals the signed speed integral (4.56 against a real 6.23 at b/a = 0.55). The curvature formula flips sign between cusps, and the stated tangential angle is the direction of the radius, so the tangent is 90 degrees off. Half the curve between the nodes is the set of points as far from the centre as from the ellipse. Added `examples/talbot_curve.py` (6/6).

## 2027-01-02: Cayley's sextic

Read Wikipedia on Cayley's sextic. Its polar form as stored says r = 4a cos^3(theta/3), but that misses the page's own Cartesian sextic and intercepts; r = a cos^3(theta/3) and the page's parametrization both sit on the sextic to 2e-15. The node at (-a/8, 0) is reached at t = +-pi/3 with two distinct tangents. Dropping perpendiculars from a cardioid's cusp onto its tangents lands on the sextic with a = 2b, and fitting sinusoidal spirals shows the pedal chain cardioid n = 1/2, sextic n = 1/3, its pedal n = 1/4. Fitting needed theta + 2 pi k, because cos(n theta) with fractional n depends on the turn. Added `examples/cayley_sextic.py` (6/6).

## 2027-01-02: Scarabaeus

Read MathWorld on the scarabaeus, r = b cos(2 theta) - a cos(theta), which lies on a sextic and becomes the quadrifolium when a = 0. Half the integral of r^2 over a turn gave (pi/2)(a^2 + b^2) every time, as MathWorld says, but that counts overlapping loops twice: counting winding numbers on a grid, the union of the loops came to 4.91 against 5.59 for a = 1.6, b = 1. Building an actual astroid of size 2b, turning it by -45 degrees, moving its centre to (-a, 0) and dropping perpendiculars from the origin onto its tangents landed every foot on the sextic. The curve passes through the origin four times when |a| < |b| and twice when |a| > |b|.

## 2027-01-02: Conchoid of Durer

Read Wikipedia and MathWorld on Durer's conchoid, his "muschellini" from 1525. Sliding Q along one axis and R along the other with q + r = b, and marking points at distance a from Q on line QR, traces MathWorld's quartic exactly, as does its parametrization, including Durer's own a = 16, b = 13. The branches level off at y = +-a/sqrt2. The two finite singular points sit where x + y = b meets x^2 + y^2 - bx = a^2: one is always a crossing, and the other is a crossing, a cusp at (0, a) or an isolated point that the construction never reaches, as a is above, equal to or below b. The construction lines all touch the parabola sqrt x + sqrt y = sqrt b.

## 2027-01-02: Trident of Newton

Read MathWorld, MacTutor and Wikipedia on the trident of Newton, xy = ax^3 + bx^2 + cx + d. Writing it as y = ax^2 + bx + c + d/x shows the four infinite legs: two run up and down the y-axis on opposite sides, and two climb away as |x| grows. It crosses the x-axis once for x^3 + 1 and three times for x^3 - x^2 - 2x + 1. The curve hugs the parabola y = ax^2 + bx + c with a gap of exactly d/x but never meets it, which is why MacTutor says it is not a parabola. Projectively it has an ordinary double point at infinity, and with d = 0 it breaks into the y-axis and a parabola crossing at (0, c).

## 2027-01-02: Serpentine curve

Read Wikipedia on the serpentine curve, y = abx/(x^2 + a^2). Both parametrizations, x = a cot t and x = a tan t with y = b sin t cos t, land on the cubic, and the curve flattens onto the x-axis. The stored derivative has a factor (a - x)(a - x), which misses the real slope by up to 0.74; with (a^2 - x^2) it matches, giving a maximum b/2 at x = a and a minimum -b/2 at x = -a whatever a is. The second derivative gives inflections at 0 and +-sqrt3 a, and all three lie on the line y = bx/(4a). Both curvature formulas matched, and the flipped curve is just the serpentine with its mirror image.

## 2027-01-01: Bicorn

Read MathWorld on the bicorn, the cocked hat curve. x = a sin t, y = a cos^2 t (2 + cos t)/(3 + sin^2 t) lies on y^2 (a^2 - x^2) = (x^2 + 2ay - a^2)^2, with cusps at (+-a, 0) where the speed and the gradient both vanish. The area matched (16 sqrt3 - 27) pi a^2/3 and the length 5.0565300a. The curvature formula has the right size everywhere, but its sec t factor gives the wrong sign on the upper arc. The tangential angle turned out to be t + atan((sqrt7 - 4) tan(t/2)) - atan((sqrt7 + 4) tan(t/2)); the stored expression is that divided by 6t, probably lost in extraction.

## 2027-01-01: Devil's curve

Read MathWorld on the devil's curve, y^2 (y^2 - a^2) = x^2 (x^2 - b^2). Its polar and parametric forms land on the quartic, and the origin is a crunode whose tangents y = +-(b/a) x come from the lowest-order terms. With |a| < |b| the two bounded lobes stand on the y-axis and reach y = a; with |a| > |b| they lie along the x-axis and reach x = b. At a = b the quartic splits into a circle and the two diagonals. MathWorld's closed form for the lobes' area agreed with a direct polar integral to nine digits for four parameter pairs and approaches pi M^2/2 as the two parameters meet.

## 2027-01-01: Bifolium

Read Wikipedia on the bifolium, whose stored copy had lost its formulas. r = a sin(theta) cos^2(theta) lies on (x^2 + y^2)^2 = a x^2 y, two mirror-image leaves meeting at a triple point where the vertical tangent counts twice. The area came to pi a^2/32 = 0.098 for a = 1, the page's 0.10 rounded. The page's construction, a circle through O with its tangent there and P set off from each circle point Q by OQ parallel to the tangent, lands exactly on the bifolium with a equal to four times the circle's diameter, each side giving one leaf. Turned 90 degrees, it is Kepler's folium with b = 0.

## 2027-01-01: Quadrifolium

Read Wikipedia on the quadrifolium, whose stored copy had lost its formulas. r = a cos(2 theta) lies on the sextic (x^2 + y^2)^3 = a^2 (x^2 - y^2)^2, and turned by 45 degrees on (x^2 + y^2)^3 = 4a^2 x^2 y^2. All four leaves meet at the origin, where the curve has a fourfold point with tangents at 45 and 135 degrees. The area is exactly half the circumcircle, as the page says, and the length came to 8aE(3/4) using the AGM. Writing cos and sin as rational functions of tan(theta/2) gives a rational parametrization, which is why the genus is zero. A circle of radius 3/2 rolling inside one of radius 2, pen at 1/2, draws it.

## 2027-01-01: Bullet-nose curve

Read Wikipedia on the bullet-nose curve. x = a cos t, y = b cot t lies on a^2 y^2 - b^2 x^2 = x^2 y^2, runs up the asymptotes x = +-a and crosses itself at the origin with slopes +-b/a; the projective form is singular at all three coordinate vertices, as the page says. The page's series sum C(2n, n) z^(2n+1) sums to z/sqrt(1 - 4z^2), and the branches are 2b times it at x/(2a); the stored copy's version with 2b added instead does not fit. I found only two real inflections, both at the node, where the page says three. The curve is the reciprocal of the hyperbola a^2 x^2 - b^2 y^2 = 1, and the area under one unbounded branch is ab.

## 2027-01-01: Named quartic curves

The Wikipedia link for the cruciform curve opens the quartic plane curve article, whose stored copy had lost its equations, so I used the usual equations for five named quartics and tested the page's claims. Fourteen random points leave exactly one quartic and fifteen leave none, and fourteen points on the ampersand gave back its coefficients. A Newton search found the ampersand's three crossings, the single triple points of the bean and the bow, and the bicuspid's two cusps at (a, +-a), each of the type the page names. Reciprocals of ellipse points land on the cruciform, whose projective form is singular at the three coordinate vertices, and every right triangle's legs lie on the cruciform set by its altitude.

## 2027-01-01: Kappa curve

Read Wikipedia on the kappa curve. Its parametric and polar forms lie on x^2 (x^2 + y^2) = a^2 y^2, run off to infinity against the asymptotes x = +-a, and pass through the origin twice with opposite bends, a tacnode. The page's slope formula agreed with the parametric slope. Its curvature formula did not match r = a tan(theta) at the same theta, off by up to 2; it matched to rounding once theta was replaced by 90 deg - theta, giving 2/a at the origin. Its tangential angle turned out to be minus the angle between the radius and the tangent. The region under one branch is unbounded, yet its area is pi a^2/4.

## 2027-01-01: Piriform quartic

Read MathWorld on the piriform curve. Its parametric form lies on a^4 y^2 = b^2 x^3 (2a - x) and stops with zero speed at the cusp, where |y| grows like x^1.5. The enclosed area came to pi ab, the same as an ellipse with semiaxes a and b, with the centroid at 5a/4, and the longest vertical chord sat at x = 3a/2 with length 3 sqrt3 b/2. MathWorld's curvature formula agreed with the curvature from the exact derivatives; its numerator factors as -2(s + 1)(2s^2 - 2s - 1) in s = sin t, so the pear has two inflections, at sin t = (1 - sqrt3)/2. Ferreol's circle construction landed on the curve.

## 2027-01-01: Trifolium

Read Wikipedia on the trifolium. The stored copy had lost every formula and named the degree twice (quartic and sextic), so I worked from r = a cos(3 theta), whose points satisfy (x^2 + y^2)^2 = a(x^3 - 3xy^2): a quartic. Lines through the origin all meet it there three times and once more at a cos(3 phi), and its lowest-order terms split into the three tangent lines at 30, 90 and 150 degrees. The area came to pi a^2/4 and the length to 6aE(8/9). Setting b = a in Kepler's folium gives the trifolium mirrored, b = 0 the bifolium and b = 4a the simple folium. A circle of radius 1 rolling inside one of radius 3/2, pen at 1/2, draws it, and so do the feet of perpendiculars from a deltoid's centre to its tangents.

## 2027-01-01: Tschirnhausen cubic

Read Wikipedia on the Tschirnhausen cubic. Its formulas were missing, so I worked from r = a sec^3(theta/3) and the parametric form, which agree to rounding, and whose speed 3a(1 + t^2) is a polynomial, the Pythagorean-hodograph property. The curve crosses itself once, at (-8a, 0), with exactly 60 degrees inside the loop, never inflects, and is sharpest at its vertex. Every line through the origin I tried met it three times with tangents forming an equilateral triangle. Taking the envelope of lines through a parabola's points, each perpendicular to the line from the focus, rebuilt the cubic, and the feet of perpendiculars onto the cubic's tangents fell back on the parabola. A step-by-step chase at twice the target's speed traced the same curve.

## 2027-01-01: Quadratrix of Hippias

Read Wikipedia on the quadratrix of Hippias and the cochleoid. I ran the two motions in a square, a line turning about a corner and a line sliding down, and took their crossing at each step. The crossings landed on x = (2a/pi) phi cot phi and crept towards 2a/pi on the base, where at the last moment both lines are the base itself, Sporus' objection. Cutting the crossing's height into thirds or fifths and reading the curve back gave a third or fifth of 20, 45, 72 and 89 degrees within the trace's resolution. From the endpoint, a rectangle and its geometric-mean square had the quarter circle's area, which is Dinostratus' squaring of the circle. The area under the curve was (2 ln 2)/pi, and inverting the curve about the corner gave r = c sin phi / phi, the cochleoid, which inverted back to the quadratrix.

## 2026-12-31: Kampyle of Eudoxus

Read Wikipedia on the kampyle of Eudoxus. Its Cartesian, polar and parametric forms all describe the same points to rounding, and the curve has nothing between x = -a and x = a apart from the origin, which solves the quartic but sits alone. The curvature changes sign at the four points the page gives, (+-a sqrt6/2, +-a sqrt3/2). The page's Catalan-number series for the upper half matched the exact branch to 1e-15 after 25 terms at x = 2a. Far out the branch hugs the parabola y = x^2/a - a/2, sitting a^3/(8x^2) below it. The Devil's curve and bicorn pages had lost their equations, so I left those curves for later.

## 2026-12-31: Semicubical parabola

Read Wikipedia on the semicubical parabola; its formulas were missing, so I worked from y^2 = x^3 and (t^2, t^3). The points fit one cubic, the tangent vector vanishes only at the cusp, and the tangent at parameter t meets the curve once more, on the lower branch, at -t/2. The length from the cusp to (4, 8) came to 9.073415, the page's 9.073, which is Neile's (8/27)((1 + 9x/4)^(3/2) - 1). The centres of curvature of y = x^2 trace a semicubical parabola with its cusp at (0, 1/2). Sliding a bead along x = k y^(3/2) in a step-by-step simulation, it dropped at exactly its starting speed the whole way down, the isochrone property, while a straight chute fell faster and faster.

## 2026-12-31: Hippopede

Read Wikipedia on the hippopede. I built the torus the page describes, a circle of radius a turned about an axis at distance b, cut it with the plane parallel to the axis and touching the inner equator, and fitted (x^2+y^2)^2 = c x^2 + d y^2: six tori gave c = 4ab and d = 4b(a - b) to rounding, so b = 2a is the lemniscate of Bernoulli. A free quartic fit found the top part (x^2+y^2)^2 and no odd terms. For d > 0 the oval never comes near the origin, which is still a point of the quartic; for d < 0 the two branches cross there at the angles tan^2 = -c/d. Booth's oval loses its dimples, and with them its four inflections, from d/c = 1/2 up.

## 2026-12-31: Fermat's spiral and the lituus

Read Wikipedia on Fermat's spiral and on the lituus. Both branches of r = +-a sqrt(phi) leave the origin along the x axis and never cross each other, and the gap between turns times r closes in on pi a^2. The origin is an inflection point: curvature falls off like r. Every stripe between neighbouring turns measured 2 pi^2 a^2 and the first turn pi^2 a^2. Inverting the spiral in the unit circle gave the lituus, r^2 phi = 1/a^2, hugging the x axis far out. On Vogel's sunflower the golden angle gave nearest-neighbour spacing with a spread of 1.4 percent, against 13 to 58 percent for angles a few tenths of a degree off, and each seed's nearest neighbour sat 34, 55 or 89 seeds away.

## 2026-12-31: Hyperbolic spiral

Read Wikipedia on the hyperbolic spiral; its formulas were missing, so I used r = a/phi and measured the rest. The curve hugs the line y = a far out and winds round the pole without reaching it, and its pitch angle grows outward. Inverting an Archimedean spiral and projecting a helix from a point on its axis both gave r phi constant to 1e-15. A particle under an attractive inverse-cube force, started on the spiral at the matching speed, stayed on it to 6e-12 in RK4, which is why Cotes needed that law. Sector areas came out as (a/2)(r1 - r2), and rolling the spiral along a line made its pole draw a tractrix whose tangent segment is a long. The page's equal-arc race-start property is just r phi = a, so I drew it but did not count it as a check.

## 2026-12-31: Watt's curve

Read Wikipedia on Watt's curve. I traced the midpoint of a rod of length 2c riding on two circles of radius b, 2a apart, taking both positions of the rod for every crank angle. The points fit one sextic and no quintic. The page's conditions held: nothing exists unless a < b + c and c < a + b, the curve reaches the origin when b < a + c, a = c gives the circle r = b plus a Booth curve (the lemniscate when b = sqrt2 c), and the shapes by d^2 = a^2 + b^2 - c^2 came out as listed, with real double points at +-d for d < b and isolated points there for d > b. When a^2 = b^2 + c^2 the branch through the origin leaves its tangent like x^5 instead of x^3, which is Watt's straight line. At b = a + c I found two branches touching with a common tangent, multiplicity 2, not the quadruple point the page names.

## 2026-12-31: Cartesian ovals

Read Wikipedia on Cartesian ovals. I traced d(P, S) + m d(Q, S) = a along rays from P and found that the points of all four sign equations fit one quartic and no cubic; they form two nested ovals with a focus inside both. Chasles' third focus turned up by search at R = -5.4 for m = 1.5, a = 3, c = 1 (and -5/3 for m = 2), and both (P, R) and (Q, R) describe the same oval; the numbers match (a^2 - m^2 c^2)/(c(1 - m^2)), a form I fitted rather than read. The limacon is an oval with one focus at its pole and the other at (a^2 - b^2)/(2a). With m equal to the refractive index, every ray from P bent by Snell's law at the oval goes through Q exactly, while a sphere with the same vertex curvature spreads them over 0.37 units. A free four-parameter fit of an unknown oval kept sliding into the degenerate P = Q solution, so I left the page's wavefront claim untested.

## 2026-12-31: Limacon of Pascal

Read Wikipedia on the limacon. Its formulas were missing from the stored copy, so I built each construction on the page and fitted the traced points to r = b + a cos theta. A circle rolling outside an equal circle gives b = 2R and a = 2d; a circle rolling round a fixed circle of half its radius gives the same curve with the two swapped. By b/a the curve has an inner loop, a cusp at 1, two inflections up to 2 and none after; the trisectrix b/a = 1/2 is exactly the rose r = cos(theta/3). The area is pi (b^2 + a^2/2) with the inner loop counted twice and the perimeter is 4 (a + b) E(k). Pedals and conchoids of circles, inverses of conics from a focus (b/a = 1/e) and the envelope of circles through a point with centres on a circle all landed on limacons; centres on a line, as the stored copy reads, give no envelope.

## 2026-12-31: Kaleidocycle

Read Wikipedia on the kaleidocycle. I modelled the ring as a closed chain of hinges, each tetrahedron carrying two perpendicular opposite edges a apart. With the same twist sign on every link, every closed six-ring Newton found was folded flat at two hinges; alternating the sign gave real rings, all with hinge angles repeating p, q, p, q, p, q on the curve cos p + cos q + cos p cos q = 0. The closure Jacobian has rank 5 there instead of 6, which is why six tetrahedra keep one degree of freedom although the usual count gives none. Following the loop, each tetrahedron's top face runs through all four faces, the page's four sets of six. The ring only turns all the way if the hinge is at most 2a/sqrt3 long; regular tetrahedra overlap. Eight regular tetrahedra turn freely and leave a central gap of a - L/2.

## 2026-12-31: Strophoid

Read Wikipedia on the strophoid. I built it exactly as the page describes: a line turning about O meets the y axis at K, and the two points at distance AK from K on that line trace the curve. They satisfied y^2 (a + x) = x^2 (a - x), one of the two mirror forms, the angle P1 A P2 was a right angle every time, and the branches closed in on x = -a. The loop measured 2a^2 - pi a^2/2 and the region against the asymptote 2a^2 + pi a^2/2. Tilting the base line to 60 degrees kept the right angle and gave a crossing at A with perpendicular tangents, and replacing the line by a circle through O and A gave two exact circles through the same two points. Comparing far-out points needs a relative residual; the absolute one read 1e-5 on points that were exact.

## 2026-12-31: Nephroid and the coffee-cup caustic

Read Wikipedia on the nephroid. I rolled a circle of radius a around one of radius 2a and measured two cusps, length 24a and area 12 pi a^2. Then I reflected 4000 parallel rays inside a circular mirror of radius R and intersected each reflected ray with the next: the points sat within 2e-5 of the rolled nephroid with a = R/4, and a splat of 200k rays was brightest at R/2, the cusp you see in a coffee cup. With the light source on the rim the envelope became a cardioid with a = R/3, whose cusp is a third of the way out on the far side, not at the source. The page's chord rule (each point to the point three times further along) drew the same nephroid, and its centres of curvature formed one half the size, turned 90 degrees.

## 2026-12-30: Folium of Descartes

Read Wikipedia on the folium of Descartes; the stored copy kept the story (Descartes' 1638 challenge, which Fermat answered easily) but none of the formulas, so I measured the standard ones. The rational parametrisation traced the loop for t > 0 and the two wings for t < -1 and -1 < t < 0, leaving the origin along one axis and coming back along the other, and the implicit-differentiation slope matched the curve's own to 3e-5 radians. The loop enclosed 1.5 a^2 and the wings and their asymptote enclosed the same. Turned 45 degrees and stretched along one axis, it became the trisectrix of Maclaurin; a fit picked the stretch 1.7321, the square root of 3, and on that curve the angle seen from (b, 0) was exactly three times the angle at the origin. My first stretch search was far too slow (five minutes); a coarse grid and then a fine one took a second.

## 2026-12-30: Witch of Agnesi

Read Wikipedia on the witch of Agnesi. The page's construction from a circle and its tangent landed on 8a^3/(x^2 + 4a^2) to rounding error, with curvature 1/a at the vertex and inflections at +-2a/sqrt 3, three quarters of the way up. The area to the asymptote came to exactly four circles and the solid about it to two tori, and the best rectangle under it measured 4a by a, all as the page says. One claim did not hold as I read it: besides the vertex, the signed curvature peaks again at +-2.233a, so the vertex is the largest but not the only extreme. Shining rays at random angles from a point one unit up gave hits whose histogram is the scaled witch, the Cauchy density; their running mean still wandered by 1.5 after half a million draws, and equally spaced interpolation of 1/(1 + x^2) blew up to an error of 60 at degree 20 while Chebyshev nodes went down to 0.015.

## 2026-12-30: Deltoid

Read Wikipedia on the deltoid. Rolling a circle of radius a inside one of radius 3a without slipping gave three cusps, area 2 pi a^2 and length 16a, the page's values; the closest the curve comes to the centre is a, which does not match the page's incircle line of 3a/2. Every tangent line cut the curve again at two points exactly 4a apart with the midpoint on the circle of radius a, and the tangency point went round twice for each round of an end, as the page says. So a needle of length 4a can be turned through every direction inside an area of pi L^2 / 8, half the disk it would otherwise sweep. The Simson lines of a triangle, 7200 of them, enveloped a three-cusped curve reaching from R/2 to 3R/2 around the nine-point centre.

## 2026-12-30: Reuleaux triangle

Read Wikipedia on the Reuleaux triangle. Reuleaux 3-, 5- and 7-gons and a body built from a support function with odd harmonics all measured the same caliper width in 3600 directions and the same perimeter pi, as Barbier says, while a plain triangle ranged from 0.866 to 1. The triangle's area 0.70477 was below the pentagon, the heptagon, the disk and 200 random constant-width bodies. Turned through a third of a revolution against all four sides of a square it swept 98.73% of it, the page's 98.8%; a board on such rollers stayed level to 4e-9, while an axle at the centre bounced 0.155 of the width three times per turn. My first smooth body had a negative radius of curvature and grew swallowtails, so the generator now rejects those.

## 2026-12-30: Lemniscate of Bernoulli

Read Wikipedia on the lemniscate. Along the curve the product of the distances to the foci held at c^2 to 2e-15, the tangents at the centre came out at 45 degrees and the two loops enclosed a^2; a shoelace sum over the whole figure eight gives zero because the loops wind opposite ways. Inverting x^2 - y^2 = 1 gave the lemniscate exactly, and all six members of the page's sinusoidal-spiral table landed on their own equations. The page names Watt's crossed parallelogram and a torus slice without proportions, so I searched: cranks of ground/sqrt 2 with the coupler equal to the ground draw it exactly with the foci at the pivots, and only the torus whose centre radius is twice its tube radius gives it. The whole curve measured 5.244115108582 against 2 varpi from the AGM.

## 2026-12-30: Conchoid and cissoid

Read Wikipedia on the conchoid of Nicomedes and the cissoid of Diocles. The cissoid came out the same from the circle-and-tangent difference, from the page's projection locus and from inverting the parabola x = y^2. The line from (2a, 0) to (0, 4a) cut it at a point whose ray from the pole meets the tangent at 2a times the cube root of 2, to 12 digits, and the conchoid with d twice the pole's distance to P trisected 33 angles from 5 to 85 degrees to rounding error. Measuring the parabola's pedal told me something the extract didn't: its asymptote is the parabola's directrix. My first loop count reported two crossings for the cusp case, because sign(r) counts a touch of zero; counting entries into r < 0 fixed it.

## 2026-12-30: Involute gears

Read Wikipedia on involute gears. I built 18- and 30-tooth outlines from the involute of the base circle, then let a test that knows nothing about gears turn the driven outline until a vertex of one entered the other. Over one tooth pitch the ratio came out 0.60000 with a wobble of 7 millionths of the module, and the contact points sat on one straight line at 19.98 degrees, tangent to both base circles. Pulled 2% apart the gears still kept the ratio, while the line tilted to 22.9 degrees, the value acos((rb1 + rb2) / C) gives. Making the upper flanks straight raised the wobble about 3000 times, and a rack with straight 20-degree flanks moved exactly one pitch radius per radian. Two practical lessons: leave a little backlash or the collision search has nowhere to start, and fit the contact point instead of taking the closest outline vertices.

## 2026-12-30: Brachistochrone

Read Wikipedia on the brachistochrone. From rest to a point one across and one down, the cycloid takes 0.583 s, Galileo's quarter circle 0.592, a parabola 0.595 and the straight line 0.639. A 30-joint polyline whose joints I moved one at a time to cut its time, with no cycloid in the search, ended within 0.023 of the cycloid and 0.3% slower, and for an end point two across and one down it dipped below the end before climbing to it, as the cycloid does. Released anywhere on the lower half of the cycloid, a bead reached the bottom after pi sqrt(r/g) to ten digits, while a circle with the same curvature at the bottom took 7% longer from high up.

## 2026-12-30: Catenary

Read Wikipedia on the catenary. A chain of N rigid links with the weight at the joints keeps a constant horizontal pull, so the tangents of its link angles step by a constant; it closes in on y = a cosh(x/a) four times faster each time N doubles, while a parabola with the same sag stays 0.18 off on a 10-wide span. Link tension came out as w times the height above the directrix, as the page says. My first curvature test used rho = y and failed by 40%: the page's statement is that rho equals the normal length down to the axis, which is a cosh^2. Unwinding a string from the vertex traces a tractrix whose tangent to the axis always has length a, a parabola rolled along a line carries its focus on a catenary, and a square of half-side b rolls on bumps y = -b cosh(x/b) with its centre perfectly level, where on a flat road it would rise 41% of b.

## 2026-12-30: Euler spiral

Read Wikipedia on the Euler spiral (I opened the temari page first, but it gives no geometry to build from). Integrating cos(t^2) and sin(t^2) gives a curve whose measured curvature is 2s to within 2e-6, and that winds into (0.62666, 0.62666), the square root of pi/8, once the oscillating tail term is removed. Joining a straight to a circular arc through a clothoid of length 1/(2 Rc) leaves no curvature jump, against a jump of 1/Rc without it. With the optics scaling, the same integrals give knife-edge diffraction: a quarter of the light at the shadow edge and a first bright fringe at 1.37 times the open level, and half the squared distance on the Cornu spiral gives the same numbers.

## 2026-12-30: Spidrons

Read Wikipedia on spidrons. Joining each hexagon corner to the one after next leaves a central hexagon turned 30 degrees and 1/sqrt(3) the size, six equilateral triangles at the corners and six 120-degree isosceles triangles on the edges, each group a third of the area. Repeating that 8 times gives 96 triangles covering all but 3^-8 of the hexagon. Following shared edges picks out six spiral arms that alternate isosceles and equilateral triangles, turning 30 degrees per level; one arm is a semi-spidron. Two of them on a shared long side, half-turned or mirrored, never overlap, which gives the spidron and the hornflake.

## 2026-12-30: Polyhexes

Read Wikipedia on polyhexes and grew them cell by cell on the hexagonal grid. Every count in the page's table up to eight cells came out the same: 16,689 fixed, 2821 one-sided and 1448 free octahexes, with the first hole at six cells and 13 holed shapes at eight. The page's symmetry breakdown did not match. Counting each shape's symmetries directly gives 23 mirror-only and 69 asymmetric shapes up to six cells (the page says 16 and 78), plus one hexahex with 3-fold turns and no mirror. My numbers pass a consistency test: the orbit sizes add up to the fixed and one-sided totals that do match the page.

## 2026-12-30: Ammann-Beenker tiling

Read Wikipedia on the Ammann-Beenker tiling and built it by cut and project: keep the 4D integer points whose shadow in a second plane falls in the regular octagon that the unit 4-cube casts there, and draw them in the first plane. The patch is exactly 8-fold symmetric (1521 points checked), every tile is a unit square or a 45-degree rhombus, and the tiles cover a test disc exactly once. Six kinds of vertex star appear, which matches the page's six window regions. The rhombus-to-square ratio was the surprise: 1.35 inside radius 10, 1.68 inside 11, and 1.4146 inside 25, so frequencies need a big patch.

## 2026-12-30: Rep-tiles and the chair tiling

Read Wikipedia on the chair tiling and on rep-tiles. An exact-cover search over the scaled-up shapes counted every way to fill them with equal copies: the L-tromino splits into 4 copies in exactly one way and into 9 in four ways, the L-tetromino into 4 in four ways and into 9 in exactly 14 ways (the page says at least fourteen), and the P-pentomino has 2 and 5. The L-tromino's only 4-split is the chair substitution; six rounds of it give 4096 trominoes that fill the 64x chair with no gaps or overlaps, and the four orientations end up at about a quarter each.

## 2026-12-30: Sierpinski arrowhead curve and Sierpinski curve

Read Wikipedia on the Sierpinski curves. The arrowhead's XF L-system and its A/B substitution trace the same path when the substitution starts from B; starting from A gives a different path. Even orders all end at (1, 0) and odd orders at (0.5, 0.866), 60 degrees round, as the page says. Square box counting gave a dimension of only 1.53, but counting triangles of the lattice shows the curve meets exactly 3^k of the 4^k triangles at each level, which is log 3 / log 2. The closed Sierpinski curve's share of its square falls 0.647, 0.526, ... 0.420 and extrapolates to 0.4167, the page's 5/12, once G is drawn as the diagonal and the square is taken as the 45-degree hull.

## 2026-12-29: Pinwheel tiling

Read Wikipedia on the pinwheel tiling. My first split (drop the altitude, then halve the bigger triangle at its midpoints) failed the page's test, with only three tiles meeting at the midpoint of the long leg. An exact search over every placement of the small triangle on a 1/5 grid found exactly two five-tile splits, and only one puts four tiles at that midpoint, so the example uses that one. Every child is turned against its parent by arctan(1/2), which is not a rational multiple of pi, so the number of distinct tile directions grows each generation (4, 13, 22, ... 64 over eight generations). By generation 8 every 30-degree sector holds tiles, but unevenly; the page's uniform spread is a limit. I could not confirm its remark about the central tile having no side parallel to the original.

## 2026-12-29: Rauzy fractal

Read Wikipedia on the Rauzy fractal. I built 2.56 million letters of the tribonacci word, walked them as unit steps in 3D and projected the path with the complex eigenvector of the substitution matrix. The cloud stays the same size (radius 0.653 to 0.658) however long the walk gets. Splitting it by letter gives three pieces whose areas follow the letter frequencies 0.544, 0.296 and 0.161. Shifting copies along the lattice from e1-e2 and e1-e3 covers 99.5% of a test window exactly once, and the fractal's area is within 1% of the lattice cell. My first render used a scatter plot and came out striped; a pixel raster fixed it.

## 2026-12-29: Zeckendorf representation

Read Wikipedia on Zeckendorf's theorem. Counting every subset of non-consecutive Fibonacci numbers shows that each number up to 3000 has exactly one representation, and the greedy pick finds it. Written in binary the representations never contain "11", which is why Fibonacci coding can end each code with an extra 1 and decode a run of 5000 codes with no separators. The negafibonacci version covers negative numbers too (24 is 100101001). Knuth's Fibonacci product came out associative over all 64,000 triples up to 40. The chart stacks each number's Fibonacci parts, so the pattern restarts at every Fibonacci number.

## 2026-12-29: Kolakoski sequence

Read Wikipedia on the Kolakoski sequence and generated 10 million terms by reading the sequence as its own run lengths. The run lengths reproduce the sequence, no block of period up to 300 repeats three times in a row in the first million terms, and every block of length 2 to 12 there also appears reversed. The share of 1s is 0.499986 at a million terms and 0.500005 at ten million, under Nilsson's 0.500080 bound; whether it tends to 1/2 is still open, so the example only reports it. My first run overflowed because the run length was an int8 added to the write index.

## 2026-12-29: Calkin-Wilf tree

Read Wikipedia on the Calkin-Wilf tree and checked each claim against a tree built with integer arrays. Twenty levels give 1,048,575 fractions with no repeats, all in lowest terms, and every one of the 139 reduced fractions with p+q <= 21 shows up. Read in breadth-first order they are fusc(n)/fusc(n+1), and Newman's step reproduces them. Reversing the bits of each position turns a Stern-Brocot level into the Calkin-Wilf level (0 mismatches in 65,535 nodes), and fusc(n+1) counts the ways to write n with powers of two used at most twice. The page's examples hold: index 1081 gives 53/37 and 3/4 sits at index 14.

## 2026-12-29: Fibonacci word fractal

Read Wikipedia on the Fibonacci word fractal. Its extract lost the turn directions, so I used the usual odd-even rule (step, then on a 0 turn left at even positions and right at odd ones) and checked what the page says. The 28,657-step curve never revisits a point, the distance between its ends grows by 2.414 every three orders (the silver ratio 1+sqrt(2)), and box counting on the 121,393-step curve gives a slope of 1.640 against the value 1.6379 usually quoted. The density of 1s in the word is 0.381966, which is 1/phi^2. I left the Fibonacci tile and snowflake out.

## 2026-12-29: Ford circles

Read Wikipedia on Ford circles; the extract lost its formulas, so I used the standard ones and checked the page's statements with exact fractions. Among the 279 fractions in [0, 1] with denominators up to 30, 555 pairs touch and every one of them has |ps - qr| = 1, the other 38,226 pairs are apart, and none overlap. Consecutive terms of the Farey sequences F_5, F_8 and F_13 (11, 23 and 59 terms, matching 1 plus the totient sums) are all tangent, and every neighbouring pair with its mediant satisfies Descartes' circle theorem exactly. The total area comes to 0.8722840410 summed to q = 100,000, matching (pi/4) zeta(3)/zeta(4); my first sum overflowed int64 and came out infinite.

## 2026-12-29: Bertrand paradox

Read Wikipedia on Bertrand's paradox. A million chords per method give 0.3339, 0.4997 and 0.2496 for endpoints, radial point and midpoint. Jaynes's straws first came out at 0.506 because I threw them over a square, whose projection onto diagonal directions isn't flat; thrown over a wide disc they give 0.4999. Asking the same question of a smaller off-centre circle shows the translation argument directly: radial chords and straws stay at 0.499 and 0.502, while endpoint chords drift to 0.481 and midpoint chords to 0.402. Mean chord lengths also differ, 4/pi, pi/2 and 4/3, matching the samples to three decimals.

## 2026-12-29: Buffon's needle

Read Wikipedia on Buffon's needle. With two million simulated drops the crossing rate matches 2l/(t pi) for three needle lengths, a circle of diameter t crosses exactly twice every time, and a zigzag and a spiral average within 0.4% of 2L/(pi t), as Barbier's argument says. Lazzarini's 355/113 needs exactly 1,808 crossings out of 3,408 throws; an honest run gets that with probability 0.0137, while the typical error of 3,408 throws is 0.051, about 190,000 times his. Laplace's grid matches the page too: each family crossed with probability 1/pi, and averaging both families gives a variance ratio of 2.223, so 100 grid drops do the work of about 222.

## 2026-12-29: Spherical harmonics

Read Wikipedia on spherical harmonics. The page extract lost its formulas, so I used the standard normalisation and checked everything numerically rather than trust memory: the 49 real harmonics up to degree 6 are orthonormal to 6.4e-14 under Gauss-Legendre quadrature, finite differences give Laplacian/Y within 2.6e-7 of -l(l+1), sign changes show l - |m| latitude circles and |m| meridians as the page says (my first count missed one because a sample sat exactly on a zero), and each degree's squares sum to (2l+1)/4pi everywhere. Projecting our light probe onto bands up to degree 2, the 9 coefficients common in real-time lighting, leaves a 0.40 relative error.

## 2026-12-29: Polyiamonds

Read Wikipedia on polyiamonds. The example grows shapes on the triangular lattice and reduces them by its 12 symmetries, getting 1, 1, 1, 3, 4, 12 free forms for orders 1 to 6 (22 in all, Blokus Trigon's set), then 24 and 66 for orders 7 and 8, which the page doesn't list. Sorting every shape by its symmetry group confirms the page's minimums: the smallest asymmetric shape has 5 triangles and the smallest with 3-fold turning but no mirror has 7. My first version anchored translation on up triangles only and broke on a single turned triangle. With all 12 hexiamonds, exact cover tiles a 6 x 6 rhombus in under a second and finds all 624 tilings in about a minute, 156 once the rhombus's four symmetries are merged.

## 2026-12-28: Soma cube

Read Wikipedia on the Soma cube. The example derives the pieces instead of typing them: growing polycubes gives 2 tricubes and 8 tetracubes up to rotation, and dropping the boxes leaves exactly the seven Soma pieces, 27 cubes with one mirror pair. Exact cover finds 11,520 fillings of the 3 x 3 x 3 cube in about 85 s; reducing them by the cube's 48 symmetries, swapping the mirror pair under reflections, leaves 240, Conway and Guy's number. The T piece sits on exactly two corners in every one, as the page says, and 11,520 times the pieces' 96 self-rotations equals the Parker Brothers figure of 1,105,920, which is our reading of how they counted.

## 2026-12-28: Ames room

I started on kaleidocycles, but my hinge-chain solver kept jumping between solution branches and every closed six-ring of regular tetrahedra collided, so I left it out rather than ship a model I couldn't trust. Read Wikipedia on the Ames room instead. Built it as a perspective collineation centred on the peephole: every corner stays on its ray (off by 4.6e-17) and every wall stays flat, whereas pushing only the far corners back along their rays bends the floor by 0.243 m. The ray-cast peephole images of the two rooms match pixel for pixel, while 0.6 m to the side they differ by 0.086 on average. Two identical 1.7 m people in the back corners subtend 16.5 and 10.3 degrees, a ratio of 1.60 against a depth ratio of 1.58, and the real floor drops 1.28 m toward the far corner.

## 2026-12-28: Hinged dissection

Read Wikipedia on the haberdasher's problem: Dudeney's 1907 four-piece cut from an equilateral triangle to a square, and a 2024 preprint claiming three pieces can't do it. The page has no construction, so I used the classic ruler-and-compass steps and measured everything rather than trust them: EH comes out as 0.658037, whose square is exactly the triangle's area; the cuts make four pieces that cover the triangle once; of the 64 quarter-turn settings of the three hinges only half turns at all three make the square; and of the 8 ways to choose turning directions, only one swings the pieces without any overlap, the rest collide by 0.05 to 0.14 of area.

## 2026-12-28: Pentomino tiling

I looked at kumihimo first, but the page gives no move sequence detailed enough to check a braid model against, so I set it aside. Read Wikipedia on pentominoes instead. The example grows polyominoes one cell at a time and gets 63 fixed, 18 one-sided and 12 free pieces, then counts tilings with a dict-of-sets Algorithm X, confining the X piece to a quarter of the board so whole-board symmetries aren't counted twice. Every count matches the page: 3 x 20 has 2, 4 x 15 has 368, 5 x 12 has 1,010, 6 x 10 has 2,339 and the 8 x 8 with a centre hole has 65. It takes about 200 s in pure Python, so its time budget is 600 s.

## 2026-12-28: Peyote stitch

I first picked tablet weaving and found it was already covered under "Tablet (card) weaving", so I left that file as it was and switched. Read Wikipedia on peyote (gourd) stitch: off-loom bead weaving, even or odd counts, flat, round or tubular. The page has no geometry, so the example uses our own model of columns shifted by half a bead. Sampling a picture at the shifted bead centres gives a mean error of 0.056 against 0.073 for a square-grid chart drawn with the offset; flat passes are 5 beads each at 10 wide but alternate 6 and 5 at 11 wide; in a tube the needle's path closes after n / gcd(n, 2) beads, so 12 and 20 around need a step-up each round while 13 and 21 spiral.

## 2026-12-28: Hexaflexagon

Read Wikipedia on flexagons: the trihexaflexagon folds from nine or ten equilateral triangles every third triangle into a Mobius strip, the hexahexaflexagon needs nineteen, and Tuckerman's traverse cycles twelve faces. The example searches every set of flat folds on a straight strip. For 10 triangles only 3 of 512 sets close into a hexagon, all folding every third hinge as the source says, stacking 1 and 2 deep in alternate sectors, and the glue reverses orientation (determinant -1), so the band is one-sided. For 19 triangles 681 of 262,144 sets pass the footprint test, but only 18 stack 3 deep in every sector, and none of those is one-sided; flat folds alone don't reproduce the real coiled strip, so I left the hexahexaflexagon's flexing as untested rather than claim it.

## 2026-12-28: Magic lantern

Read Wikipedia on the magic lantern: lamp, concave mirror, an upside-down glass slide and one objective lens; moving slides, the chromatrope's two counter-rotating discs, dissolving views with biunial lanterns, and phantasmagoria lanterns rolled on rails behind the screen. The source gives no optics numbers, so the example uses our own 200 mm lens. A ray trace confirms the inversion and the d_i / d_o magnification; rolling the lantern from 2 m to 8 m dims the picture 18.5 times against a predicted 18.8; two spiral discs multiplied give rings moving out at 11.9 mm per radian against K / Q = 12.0 (the first attempt tracked the wrong feature and read 21.9, so it now fits the phase of the radial term); a dissolve run by iris diameter halves the screen at mid-change while one run by area holds it steady.

## 2026-12-28: Shadow play

Read Wikipedia on shadow play: jointed cut-outs between a lamp and a translucent screen, translucent dyed hide, Karagoz's three-by-four-foot screen and 15 inch figures. The source has no geometry, so the example works it out and checks it against renders: the shadow scales by L / (L - d), a disc lamp blurs edges by D d / (L - d), 4 mm perforations read at 0.95 contrast pressed to the screen and vanish (0.05) when held back under a big lamp. Lesson: for a shadow of a given size the blur is D (M - 1), so to make a big shadow sharp you need a smaller flame, not a more distant lamp.

## 2026-12-28: Pietra dura

Read Wikipedia on pietra dura: polished coloured stones cut and fitted so closely the joints nearly vanish, interlocking underneath and held in a frame, no grout. The source says nothing about where on a stone each piece is cut, which is where the art is, so the example models it: a masked template search over procedural agate and malachite slabs, with rotations, finds the patch whose banding already carries the piece's shading (brightness correlation 0.87 with the intended light, -0.18 for a random cut). Lesson: track used stone in the slab's own frame, or rotated cuts overlap.

## 2026-12-28: Needlepoint

Read Wikipedia on needlepoint: canvas from 5 to 24 threads per inch, tent stitch as half cross, continental and basketweave, and the claim that basketweave uses the most wool but doesn't distort the mesh. Tracing each variant's back path explains the distortion: continental's back slants the same way as the front, so a spring-lattice canvas skews 1.79 deg against 0.79 for basketweave. On yarn our path geometry puts continental 7% above basketweave, which disagrees with the source, so the example reports that rather than forcing it. Lesson: the back of the work decides most of what matters.

## 2026-12-28: Macrame

Read Wikipedia on macrame: square knots and half hitches, the double half hitch at the heart of Cavandoli work, and dowels holding dozens of cords. The example shows why alternating square-knot rows make one net (union-find: 1 piece vs 6 sinnets), how unevenly working and filler cords are used (4 to 1 in a sinnet, even when roles swap), and how a two-colour chart becomes Cavandoli hitches with the holder turning at each row end. Lesson: plan cutting lengths per cord, not per piece.

## 2026-12-28: Smocking

Read Wikipedia on smocking: fabric gathered on a dot grid to about a third of its width so it can stretch, cable stitching to stabilise the top and bottom, honeycomb for the stretchy middle, and a sampler to test tension. The example finds how far a smocked panel can open as the shortest edge-to-edge path through the fabric with stitched dots joined: honeycomb rows reach half the flat width, cable rows hold the gathered width, and looser stitches add stretch. A position-based relaxation then shows the cells form with link strain under half a percent at the median. Lesson: a stretch limit is a shortest-path question, not a simulation.

## 2026-12-28: Intarsia knitting

Read Wikipedia on intarsia knitting: one active colour per stitch, a bobbin per colour area, nothing carried across the back, and a piece is topologically a set of single-colour columns, so a blue circle on white needs one blue and two white bobbins. The example links each row's colour runs into strands and reproduces that count, then tracks where each yarn hangs: turning the work flat keeps the yarn where the next row starts (32 stitches of carry over the circle) while knitting in the round sends it to the far end every row (793). Lesson: bobbins follow columns, not connected areas.

## 2026-12-28: Terrazzo

Read Wikipedia on terrazzo: chips in cement or epoxy, metal divider strips against shrinkage cracking, ground with a heavy grinder, pits grouted, then polished. The example casts 3D chips and lets the grinding plane cut them, which brings in stereology: the chip share of the floor averages to the volume fraction (0.188 vs 0.187), a line sees the same share as the area, the top is a binder skin until you grind past about a chip radius, and the grade mix can be read back from section sizes. Lesson: whole cells in a periodic grid, or the packing quietly breaks its own limit.

## 2026-12-28: Zentangle-style tiles

Read the Zentangle Method's eight steps on its own blog and TanglePatterns.com's introduction: corner dots, a border, a pencil string that splits a 3.5 inch tile into sections, a pattern per section in ink, pencil shading, and no up or down. The example builds that pipeline procedurally, with greedy colouring so touching sections never share a pattern, echo lines as true offsets (spacing variation 0.03 against 0.44 for scaled copies on a crescent) and Poisson-disk orbs reseeded into pockets the growth can't reach. Lesson: start strings beyond the border, or a bowed border leaves gaps and sections merge.

## 2026-12-28: Repousse and chasing

Read Wikipedia on repousse and chasing: raise from the back, sink from the front, set in pitch that grips but gives, and anneal again and again because the metal hardens. Treating the plate on pitch as a thin plate on an elastic foundation gives a blow width that scales as (D/k)^(1/4), so soft warm pitch makes broad swells and firm pitch sharp dents. A blow-density planner shows why the sunk veins need the front: from the back alone the vein error is almost three times larger. Lesson: a greedy strike-by-strike planner stalls or overshoots; non-negative densities by projected gradient converge.

## 2026-12-28: Gold leaf

Read Wikipedia on gold leaf: a 25 um bar is beaten through cutch, shoder and mould to leaf around 0.1 um, sold as 8.6 cm squares. Volume conservation through those stages gives 0.06 to 0.22 um depending on whether the shoder leaf is quartered again, which brackets the quoted figure. A thin-film calculation shows why leaf looks gold in front and green held to the light, why overlaps vanish in front but show dark behind, and why 0.5 um leaf is opaque. Lesson: the sign of k in the complex index has to match the phase convention, or the film gains energy.

## 2026-12-28: Cloisonne

Read Wikipedia on cloisonne: wire about 0.25 x 1 mm stood on edge, glued with gum tragacanth and fused rather than soldered, enamel packed wet and fired again and again because the powder sinks each time. The example turns that into numbers: if packed powder fuses to a fraction phi of its depth, each firing closes phi of the gap, so firings grow with log(1/tolerance), 4 for phi 0.55 and 0.05 mm; an underfilled cell takes a cosh-shaped meniscus; and since packing varies from cell to cell, the last convex firing has to cover the worst cell or lapping leaves pits. Lesson: clean slivers out of the design before drawing wire.

## 2026-12-28: Marquetry

Read Wikipedia on marquetry: two glued veneers cut together give a partie and contre-partie, a laser's offset sets the gap, pieces are sand-shaded in hot sand for a few seconds, and a balancing veneer goes on the back. The example adds the geometry and physics behind those: tilting a saw of kerf k through a stack of thickness t closes the gap at atan(k/t), 22.6 deg for 0.25 mm in 0.6 mm veneer; the scorch creeps past the sand line about as t^0.78, faster than heat alone because the scorch also builds up; and classical lamination reproduces Timoshenko's bow for a one-faced panel and gives zero when balanced. Lesson: tilt the bevel the right way, or the gap opens.

## 2026-12-28: Seal carving

Read Wikipedia on East Asian seals: zhuwen raises the characters to print red, baiwen cuts them in so they stay white, the face is carved in mirror writing, and a pile of felt under the sheet with firm pressure gives a clear impression. The example treats the face as a height field and the backing as bend plus give: a 28 um warp prints only 28% of the strokes on a hard table but 95% over felt, while felt inks any ground cut shallower than its give (96% at 20 um, none at 80 um). It also checks that a jitsuin's border ring closes and that one chip opens it. Lesson: flip the impression, since the face meets the paper face to face.

## 2026-12-27: Ink wash brushwork

Read Wikipedia on ink wash painting (one stroke from deep black to silvery grey; unsized Xuan paper shows every stroke; wet-on-wet washes) and the Asian Art Museum sheet on inking (tip loading, side loading, flying white from fast strokes with little moisture). The example is a bristle brush over a fibrous paper: a bristle touches a fibre crest only above a skim threshold that rises with speed and falls with moisture. With that one rule, a slow wet stroke has no white and a fast dry one is 37% white, 0% in its first fifth and 69% in its last, with streaks along the stroke. Unsized paper softens a wet edge to 6 px against 1 px on silk, and dark ink merges into a still-wet wash. Lesson: bilinear splats, or the bristles print a grid.

## 2026-12-27: Copperplate

After the broad nib, the pointed pen. Maria Montes's sheet gives copperplate a 55 deg slant at 2 : 1 : 2, Lettering Daily gives 52 to 60 deg, thin upstrokes without pressure, thick downstrokes and an oblique holder so the nib points along the letter. The example opens two tines in proportion to how much the pen moves down the page: the same line is 7.8 px going down and 1.5 px going up, open tines follow h0 + s |cos(phi - axis)| to 0.1 px, a straight holder at 85 deg keeps 0.89 of the shade, and pushing a full shade faster than our ink feed leaves two tine tracks. Lesson: one skeleton, the pressure rule and the tine axis are enough for shades, hairlines and the slant.

## 2026-12-27: Broad-nib calligraphy

The repo had no broad-edge pen. From Maria Montes's guideline sheet (Foundational 30 deg at 2.5 : 4 : 2.5 nib widths, Italic 45 deg with a 5 deg slant at 5 : 5 : 5, Neuland at 0 and 90 deg) and the Scribblers and Speedball nib notes (variation comes from the nib, not pressure), the example sweeps a nib segment along letter skeletons. Measured widths follow w |sin(phi - alpha)| to 0.44 px on a 20 px nib, an o's thinnest point sits at alpha + 90, a 4 nib-width n inks 4 w + w sin 30 high, and writing gets heavier as the x-height shrinks in nib widths. Lesson: fill the quad between nib positions instead of stamping, and measure width as area / length.

## 2026-12-27: Sgraffito

Read the Wikipedia article on sgraffito: contrasting plaster coats laid on a moist wall and scratched back, two slips on pottery, and Renaissance facades that mostly weathered away. The example treats colour as a function of cut depth through a coat stack: a V tool through to the base outlines each middle coat by t x tan(theta) per side, and pressing deeper widens the line by 2 (d - t1) tan(theta), both matched to 0.005 mm in a section. Weathering a noisy depth off everything loses half the contrast in 40 years for a 0.5 mm top coat and 80 for 1.0 mm. Chipping a set coat as a percolation from the edge makes chips grow from 2 to 49 cells between hardness 0.3 and 0.8; that part is our stand-in, not from the source.

## 2026-12-27: Pyrography

Read the Wikipedia article on pyrography: tone comes from the tip, the temperature and how the iron is applied; grain matters; softwood burns faster and needs less heat; basswood is popular because its grain is not obtrusive. The example burns a 2-D board with heat that runs twice as fast along the fibres and Arrhenius charring. Slower strokes, hotter tips, heavier pressure and a pause on landing all darken or widen the line; a held dot comes out oval along the grain; pine matches maple's tone 83 C cooler and stripes across its bands, basswood stays even. Lesson: with a too-steep char law every line is exactly the tip's width, so the activation temperature and heat loss had to come down before the scorch halo could carry the speed effect.

## 2026-12-27: Anthotype

Read the Wikipedia article on anthotypes: a plant-dye coating bleached by days of sun under leaves or a positive, never fixed. Herschel's summary of which rays destroy which colours, and Vogel's red tinctures whitening behind blue glass but not red, both follow from one assumption: a dye is bleached only by light it absorbs. The example gives each dye a Gaussian absorption band chosen from its colour, splits absorbed light among the dyes of a mix, and fits one quantum constant so beet red takes 4 sunny days. Then turmeric takes 44 h, an 8x thicker coat only 1.5x longer, a yellow-plus-blue green drifts toward yellow, and a print on display loses most of its contrast in a month. I opened the Suminagashi article first and dropped it, since marbling already covers concentric drops.

## 2026-12-27: Moku hanga

Read Wikipedia on Japanese woodblock printing and on bokashi, and the Musashino Art University glossary on kagi and hikitsuke kento. The repo had reduction linocut with opaque inks; moku hanga differs in two ways the example models. Water-based inks are glazes, so overprints multiply and order does not matter. And registration is to the sheet's own cut edge: our contact solver rests a rough-edged sheet on an L at the corner and a straight mark two thirds along, so 40 sheets on 6 blocks stay within 0.16 mm of themselves, a mark placed at one sixth lets the angle wander about four times more, and a mark carved 0.2 mm off line turns every print by h/s. For ichimonji bokashi, ink on one end of a wet strip diffuses into a gradation about as wide as the brush, but only if the strip's wetness tapers; a hard wet edge prints a line.

## 2026-12-27: Drypoint

Read the Wikipedia article on drypoint: the needle barely cuts, the ridge of metal it throws up (the burr) holds the ink, burr size depends on the needle angle, and the burr lasts only ten or twenty good impressions unless the plate is steel-faced. The example models one cross-section: a narrow scratch with a burr, a wiping pad that cannot get under a parabola (grey closing), and softer paper that pulls a limited depth of ink. With that, a 20 deg needle prints a 114 um line and an upright one 9 um, most held ink sits outside the scratch, and with a fitted wear step a heavy line keeps 80% for 15 prints while a light one keeps it for 4. A mixed plate after 30 prints keeps its etched lines unchanged. We could not get the source's white-centred line from this model, so it stays untested.

## 2026-12-27: Monotype

Read the Wikipedia article on monotyping: paint or wipe ink on a smooth plate, take one good print (most of the ink leaves), and any ghost after it is weaker and different. The example keeps an ink film on the plate and moves a pressure-dependent share to the paper: the first print takes 75%, so the ghost is 0.38 against 0.82 and the third 0.11, while correlating 0.98 with the first. Castiglione's dark-field method comes out as a black field with grey rag wipes and near-white brush streaks; a trace monotype prints the drawn line dark with a faint smudge where a hand rested; a monoprint's etched lines repeat in every print while the painted parts do not. Lesson: brush bristles must follow the stroke; keying them on the distance from the centre line fixed stair-stepped streaks.

## 2026-12-27: Gyotaku

Read the Wikipedia article on gyotaku: direct prints are made by rubbing damp washi onto an inked fish and come out reversed; indirect prints paste washi or silk on the fish and dab ink on with tampos, so the relief shows through the right way round; eyes are often painted in afterwards. The example builds a fish height map and models the paper as a sheet that bends with a limited radius, using a grey-level closing by a paraboloid. A stiffer press inks less of the fish (0.98 down to 0.27), the sunken eye stays mostly blank (0.13 against 0.90 around it), scales print on their crowns, and a thicker ink film fills the gaps between them. Lesson: a flat-disk closing let the paper reach the bottom of the eye socket; the paraboloid closing fixed it.

## 2026-12-27: Lithography

Read the Wikipedia article on lithography: grease drawing on limestone, gum arabic and acid so bare stone holds water, oil-based ink that sticks only to the drawing, mirror images in direct printing, one stone per colour in chromolithography, and offset through a blanket. The example rank-normalises a random grain so a crayon pressed at pressure p greases exactly the top p of the grain, which turns pressure into tone (a wedge comes out within 0.027) and explains why a polished stone gives only black or white. Wet inking prints only the grease and dry inking prints everything; direct prints read mirrored and offset prints read right; three colour stones give a colour error that grows from 0 to 0.036 as registration slips by 10 px.

## 2026-12-27: Tatting

Read the Wikipedia article on tatting: lace made of rings and chains of double stitches, with picots left as gaps, written in a compact notation. The example parses both forms the page gives into the same ring (5-5-5-5, three picots), turns stitch counts into geometry (a closed ring's circumference is its stitch count times the stitch width; picots sit at their stitch positions), lays out a six-ring medallion whose rings meet the centre picots exactly, and solves for the outer ring size at which neighbouring rings can join picot to picot (36 stitches, the same as the centre, which makes a hexagonal packing). Chains keep their stitch length and bow to fit the gap. Lesson: an arc-length solve by bisection needs the right monotone direction; the first version ran to the upper bound and returned a straight chain.

## 2026-12-27: Chainmail

Read the Wikipedia article on mail armour: European 4-in-1 dominates, Japan used weaves such as the square 4-in-1 and hexagonal 6-in-1, wire was 1.0 to 1.6 mm. The example builds rings as 3D circles and calls two linked when one crosses the other's disc an odd number of times. A random search over column spacing, row spacing and lean found a European 4-in-1 where every inner ring links exactly four rings in the neighbouring columns, with 0.535 radii between centre-lines, an aspect ratio of 2.74 on our geometry. The Japanese weaves come out with flat rings holding 4 or 6 connectors. Knocking out 30% of rings leaves 0.88 of the European sheet in one piece against 0.50 for the Japanese square weave. Lesson: the first search scored candidates with coarse ring sampling on a small patch; checked properly, its best gap was 0.21, not 0.55.

## 2026-12-27: Friendship bracelets

Read the Wikipedia article on friendship bracelets and two BraceletBook tutorials on the four knots. A forward or backward knot shows the working string and swaps the pair; forward-backward and backward-forward show it and leave the pair in place. The example ties candy stripes (one colour per diagonal, strings return to their order after 16 rows on 8 strings), chevrons and diamonds (palindromic rows), and lettering. Wikipedia says the 1212 pattern uses only FB and BF knots to make letters, and the model shows why: with strings alternating two colours every pair holds both, so any 1-bit picture is exact (100%), while a greedy F/B attempt reaches 76.8% because swaps bring same-coloured strings together 272 times.

## 2026-12-27: Aquatint

Read the Wikipedia article on aquatint. The example lays a rosin ground of random grains (cover matches 1 - exp(-n a / A)), bites bare metal downwards and lets the acid creep under grains, and prints 1 - exp(-depth) ink through a blur. We fitted one bite rate so a 45 s bite prints 50%, then checked the page's other statements as predictions: 30 s and 60 s bracket 50%, 30 minutes prints very dark, and 24 hours prints no darker than one hour while the bite goes 24 times deeper. Staged biting with progressive stop-out, using stage lengths read off the measured bite curve, lands five bands within 0.02 of their targets; a sugar lift opens only the brushed strokes. Lesson: a single creep distance under one-pixel grains made the bite curve jump in one step; uneven grain fusing smoothed it.

## 2026-12-27: Mezzotint

Read the Wikipedia article on mezzotint. The example rocks a depth-map plate pass after pass in turned directions until it prints solid black (mean ink 1.00 after 16 passes), then scrapes it back towards light. Ink held saturates with depth in our model, which is what makes a fully rocked plate print flat black, and it also means scraping by the target tone directly prints far too dark (mean error 0.43). Proofing a step wedge and inverting it brings the error to 0.007, the same move a printmaker makes with trial proofs. A mid tone has no dominant direction (angular energy peak/mean 1.4, hatching 18), finer rockers leave less grain, and saturated pits keep the darks for the first impressions before fading at our assumed wear rate. Von Siegen's additive order reproduces the image too, but in whole-pass steps.

## 2026-12-27: Faraday waves

Read the Wikipedia articles on Faraday waves, the Mathieu function and capillary waves. Their formulas were missing from the copies we read, so we wrote our own model and checked it against the numbers the pages do give: omega^2 = g k + sigma k^3 / rho reproduces the 0.23 m/s minimum at 1.7 cm, and shaking turns one surface mode into a Mathieu equation. A Floquet chart computed by integrating one forcing period shows the tongues at a = 1 and 4; inside the first tongue the multiplier is negative, so the wave flips sign each shake and runs at half the drive (0.503 in simulation), as the Faraday page says. With damping the onset needs q above about 2 gamma (measured 1.00 to 1.02 times). The pattern panel sums N standing waves: stripes, squares, hexagons and the 8- and 10-fold quasiperiodic patterns. Lesson: a periodicity test on a grid where 2 pi is 25.6 pixels made perfect squares look aperiodic.

## 2026-12-27: Pythagoras tree

Read the Wikipedia article on the Pythagoras tree (Albert E. Bosman, 1942). The example builds each level as one array of base edges, with the triangle apex as a swappable function, and checks the page's statements: area 1 per iteration, a 6 x 4 bounding box (5.9941 x 3.9971 at depth 20), the first overlap at iteration 5 measured by exact convex clipping, equal squares and an overlap at iteration 4 for half-angle 30, and area 2 with no overlap for half-angle 90. The page's total area of about 14.613 is harder: a 1000 px per unit raster gives 14.59 at depth 22 but grows with resolution-dependent error because squares near pixel size are over-counted, so the docs report it as an estimate.

## 2026-12-27: Brian's Brain

Read the Wikipedia article on Brian's Brain (Brian Silverman): cells fire, go refractory for one tick and then rest; an off cell fires on exactly two firing neighbours. The example tests the article's claims. A 2 x 2 block grows into a diamond whose L1 radius is exactly t + 1. Of all 19683 3 x 3 seeds, 9619 die, 6528 settle into one ship within 50 ticks (at c orthogonally or c/4 diagonally) and 3536 keep growing; none is a still life or an oscillator. An exhaustive search of 900900 boxes with 4 on and 4 dying cells found the article's period-3 oscillator (6 phase or turn variants). From the same 10% soup, Brian's Brain settles near 2.9% firing cells while Seeds, which lacks the refractory state, sits near 21%. Lesson: the first census board was too small for 50 ticks of light-speed ships, which made them look like escapes.

## 2026-12-27: Wireworld

Read the Wikipedia article on Wireworld (Brian Silverman, 1987): four states and one rule, a conductor fires when one or two of its eight neighbours are electron heads. The page names no specific gate, so the example builds its own devices and checks them: electrons move one cell per tick, a loop of P cells is a clock with period P, head-on electrons cancel, a T copies, a Y acts as OR. Searching all 512 fillings of a 3 x 3 window in a wire found 10 that pass one pulse one way, none back and leave nothing running; one of them passes a 10-pulse train forward and blocks it backward. Lesson: the first version used np.roll, so the board wrapped and electrons came back round on wires that spanned the width, which made fake diodes and fake clocks; a zero-padded neighbour sum fixed it.

## 2026-12-27: ferrofluid spikes

- Read the Wikipedia article on ferrofluids and Gollwitzer et al.'s paper on the surface topography of a magnetic fluid.
- Added `skills/generative-algorithms/examples/ferrofluid_spikes.py` (10 checks): a Swift-Hohenberg pattern model in units of 1/k_c with a quadratic term, scaled to the paper's fluid, plus stripes without the term and a hysteresis test.
- Measured: hexagonal order 0.90 with spikes 11.5 mm apart for k_c 0.630 per mm; spikes survive just below threshold while a flat surface stays flat; the paper's critical-magnetization formula with a linear law gives 15.58 mT against its 17.22 mT.
- Learned: the first growth-rate check failed by 0.28 because the semi-implicit step does not grow like exp(lambda t); comparing with its own update fixed it.

## 2026-12-27: tensegrity prisms

- Read the Wikipedia article on tensegrity.
- Added `skills/generative-algorithms/examples/tensegrity.py` (10 checks): dynamic relaxation with tension-only cables and stiff struts, twist measurement, the equilibrium matrix's null space as the self-stress, a random linear map, a push test and 3 to 6-strut prisms.
- Measured: the T3 prism settles at exactly the article's 150 degrees (30 between cable-joined corners) and has one self-stress state, which vanishes at any other twist; n-strut prisms land on 90 - 180/n.
- Learned: the settled prism can tilt as a whole, so planarity must be checked with plane normals rather than heights.

## 2026-12-27: stencil bridges

- Read the Wikipedia article on stencils (bridges keep islands attached; multi-layer stencils).
- Added `skills/generative-algorithms/examples/stencil_bridges.py` (10 checks): islands from connected components of the uncut sheet, the nearest sheet pixel from a labelled distance transform, straight bridges of a set width, repeated until one piece; also nested rings and a two-layer three-tone picture.
- Measured: 'BOARD 1986' needs 10 bridges and loses 2.98% of its paint with 7 px bridges; the picture's layers spray back 99.19% of pixels.
- Learned: tying the nearest island first and relabelling after each bridge handles islands inside islands without special cases.

## 2026-12-27: analemma

- Read the Wikipedia article on the analemma.
- Added `skills/generative-algorithms/examples/analemma.py` (10 checks): Kepler's equation, true anomaly, right ascension and declination, the equation of time, lobe areas from the self-crossing, and panels for tilt only, eccentricity only, perihelion at the equinox, Mars and Jupiter.
- Measured: Earth's analemma is 46.88 by 7.67 degrees with a southern lobe 6.5 times the northern one; with perihelion at the equinox the lobes are equal.
- Learned: the first date mapping put perihelion at the wrong day and made the equation of time look 11 minutes off the approximation; days since perihelion plus 3 fixed it.

## 2026-12-27: sundials

- Read the Wikipedia article on sundials.
- Added `skills/generative-algorithms/examples/sundial.py` (10 checks): sun directions from hour angle and declination, the style along the pole, shadows projected onto horizontal, vertical, equatorial and polar dial planes, nodus date lines, and a dial face for Seoul.
- Measured: cast shadows match the textbook hour-line formulas to 1e-14 degrees and do not change with the date; the equinox nodus path is a straight line and the solstice paths are conics.
- Learned: the first dial face drew the date lines on the wrong side of the style; checking which way the shadow falls (north of the foot) fixed it.

## 2026-12-27: barrier-grid animation and parallax barriers

- Read the Wikipedia article on barrier-grid animation and stereography.
- Added `skills/generative-algorithms/examples/barrier_grid.py` (10 checks): a 6-frame pinwheel and ball interlaced in 4 px strips, the mask at every offset, crosstalk cases, a 1% pitch-error moire and a two-view parallax barrier traced ray by ray.
- Measured: each offset shows its frame with zero error; moire cycle 2422 px vs 2400 predicted; the barrier is exact at 500 mm, 70% correct at 650 mm on a 400 mm screen, and fully swapped 65 mm sideways.
- Learned: at 30% farther away the centre of the screen still looks right; only a wide screen shows the crossover, so test the edges.

## 2026-12-27: pop-up V-folds

- Read Li, Ju, Gu and Hu's paper on v-style pop-ups (angle condition, flattening) and used Hammack's review for the single-cut V-fold.
- Added `skills/generative-algorithms/examples/popup_vfold.py` (10 checks): the vertex solved directly as a line meeting the unit sphere, a closed form for the symmetric case, a two-V-fold card in 3D, tip-height curves and the flat crease pattern.
- Measured: the popped centre crease always lies in the bisecting plane; shut, the piece turns by 2 phi; an asymmetric 40/50 V-fold swings 86.6 degrees through the card, matching its failed Kawasaki test.
- Learned: the trivial root (the spine itself) always satisfies the conditions, so the solver must pick the other root.

## 2026-12-27: pop-up card parallel folds

- Read the chapter 1 excerpt of O'Rourke's Pop-Up Geometry and Hammack's review of the book.
- Added `skills/generative-algorithms/examples/popup_card.py` (10 checks): box pop-ups as parallelograms built from the two valley points, a skyline card with a nested box, 3D views at 45, 90 and 135 degrees, and the flat cut-and-crease sheet.
- Measured: the model matches the book's circle exactly; a box sticks out of the shut card by w + h minus the card width (1.5 cm for 6 + 5.5 on 10 cm).
- Learned: matplotlib's 3D depth sort hid every box behind the card halves until the draw order was fixed by hand.

## 2026-12-27: ambigrams

- Read the Wikipedia article on ambigrams (types, natural examples, calculator spelling, strobogrammatic numbers).
- Added `skills/generative-algorithms/examples/ambigram.py` (10 checks): a seven-segment model, glyph cells from DejaVu Sans Mono Bold scored by IoU after a half turn or a mirror, and a simple OR design.
- Measured: the classic pairs (b-q, d-p, n-u, b-d, p-q) come out of the pixels; of the article's natural rotational words only sos, pod, suns and passed work in plain type; OR design fixes swims, dollop and yeah but not code, claude or lace.
- Learned: the half-turn centre must be the middle of the x-height band so lowercase letters stay on the line.

## 2026-12-27: bobbin lace

- Read Jo Edkins' half stitch and torchon ground pages and the Wikipedia articles on bobbin lace and lace grounds.
- Added `skills/generative-algorithms/examples/bobbin_lace.py` (10 checks): threads in slots, cross and twist as swaps with over/under recorded, swatches of cloth stitch, half stitch, torchon ground and single-CT ground drawn as braid diagrams.
- Measured: cloth stitch is a plain weave (workers alternate over/under at rate 1.0, passives move at most 2 slots); torchon keeps 100% of pairs, solid half stitch and single-CT ground 0%.
- Learned: the twist at the end of a cloth stitch row acts on one pair, so it needs its own move.

## 2026-12-27: kilim slit weave

- Read the Wikipedia article on kilims (weft-faced plain weave, slits at vertical colour boundaries, interlocking blurs the image).
- Added `skills/generative-algorithms/examples/kilim_slit_weave.py` (10 checks): slit detection on a pass-by-warp design grid, stepped lozenges, interlocks every m passes, a symmetric hooked-lozenge kilim and a woven render.
- Measured: slit length equals the step height k (2k-1 at a lozenge's side tips); straight border edges made 157-pass slits, cut to 6 by 52 interlocks.
- Learned: lozenges that overlap get painted over by the later ones, which broke the top-bottom symmetry; spacing them apart fixed it.

## 2026-12-26: hyperbolic crochet

- Read the Wikipedia article on Daina Taimiņa (fixed-ratio increases, e.g. one extra stitch per five).
- Added `skills/generative-algorithms/examples/hyperbolic_crochet.py` (10 checks): stitch rings joined into triangles, Gaussian curvature from angle deficits, a 3D mass-spring relaxation; a flat circle (+2πh stitches per round) is the control.
- Measured: curvature 0.94x and 0.97x of -(ln(1+1/n)/h)^2 for n=5 and n=3; the flat circle stays flat (thickness/width 0.007) while the hyperbolic piece ruffles (0.071, 17 edge waves).
- Learned: without bending springs the relaxed fabric crinkles stitch by stitch (38 tiny waves) instead of making ruffles.

## 2026-12-26: tablet weaving
- Added: `skills/generative-algorithms/examples/tablet_weaving.py` (card turning model, threading, twist,
  double-face lettering, band drawing), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/tablet_weaving.png`.
- Sources: Wikipedia Tablet weaving.
- Checked: 10/10; any two-colour picture weaves with A A B B cards.
- Coverage: new row "Tablet (card) weaving".

## 2026-12-26: thaumatrope
- Added: `skills/generative-algorithms/examples/thaumatrope.py` (spinning two-face projection, back-face
  orientation, lingering-impression low-pass), SKILL.md description, map row, gotcha and verification,
  verify.sh row, `gallery/generative-algorithms/thaumatrope.png`.
- Sources: Wikipedia Thaumatrope.
- Checked: 10/10; the bird sits in the cage only when the back is drawn the right way up.
- Coverage: new row "Thaumatrope".

## 2026-12-26: letterpress
- Added: `skills/generative-algorithms/examples/letterpress.py` (height-map forme, impression, makeready,
  ink squash, deboss shading), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/letterpress.png`.
- Sources: Wikipedia Letterpress printing.
- Checked: 10/10; a 0.003 in makeready underlay brings a worn sort back.
- Coverage: new row "Letterpress printing".

## 2026-12-26: screen printing
- Added: `skills/generative-algorithms/examples/screen_print.py` (spot separation, stencils, registration and
  trapping, mesh, CMYK halftones), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/screen_print.png`.
- Sources: Wikipedia Screen printing.
- Checked: 10/10; a 5 px trap closes every gap left by the registration offsets.
- Coverage: new row "Screen printing (serigraphy)".

## 2026-12-26: zoetrope optics
- Added: `skills/generative-algorithms/examples/zoetrope.py` (ray model of slit viewing, praxinoscope mirrors,
  strobe and linear zoetropes), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/zoetrope.png`.
- Sources: Wikipedia Zoetrope (Hatching read too; already covered by plotter-svg, so skipped).
- Checked: 10/10; praxinoscope mirrors at R/2 hold the image still.
- Coverage: new row "Zoetrope, praxinoscope and linear zoetrope".

## 2026-12-26: calligrams
- Added: `skills/generative-algorithms/examples/calligram.py` (shaped justified text, font-size fitting,
  spiral and rain text), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/calligram.png`.
- Sources: Wikipedia Calligram.
- Checked: 10/10; text silhouette matches the heart (IoU 0.86).
- Coverage: new row "Calligrams (shaped text)".

## 2026-12-26: quipu knot records
- Added: `skills/generative-algorithms/examples/quipu.py` (knot encoder and reader, sum cords, cord drawing),
  SKILL.md description, map row, gotcha and verification, verify.sh row, `gallery/generative-algorithms/quipu.png`.
- Sources: Wikipedia Quipu.
- Checked: 10/10; every single-digit error caught by the sum cords.
- Coverage: new row "Quipu (khipu) knot records".

## 2026-12-26: Barker codes
- Added: `skills/generative-algorithms/examples/barker_code.py` (exhaustive search, matched-filter radar,
  11-chip spreading), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/barker_code.png`.
- Sources: Wikipedia Barker code.
- Checked: 10/10; no Barker code of any length 14..24.
- Coverage: new row "Barker codes".

## 2026-12-26: Hadamard matrices
- Added: `skills/generative-algorithms/examples/hadamard_matrix.py` (Sylvester, Paley I and II, order
  search, determinant check, Walsh order), SKILL.md description, map row, gotcha and verification, verify.sh
  row, `gallery/generative-algorithms/hadamard_matrix.png`.
- Sources: Wikipedia Hadamard matrix.
- Checked: 10/10; Paley orders up to 52 built and verified.
- Coverage: new row "Hadamard matrices and Walsh functions".

## 2026-12-26: Golomb rulers
- Added: `skills/generative-algorithms/examples/golomb_ruler.py` (branch-and-bound search, perfect-ruler test,
  Erdos-Turan, distance arcs, antenna beam patterns), SKILL.md description, map row, gotcha and verification,
  verify.sh row, `gallery/generative-algorithms/golomb_ruler.png`.
- Sources: Wikipedia Golomb ruler.
- Checked: 10/10; optimal lengths for orders 1..10 match the article's table.
- Coverage: new row "Golomb rulers".

## 2026-12-26: Costas arrays
- Added: `skills/generative-algorithms/examples/costas_array.py` (Welch, Lempel-Golomb, brute-force counts,
  overlap map), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/costas_array.png`.
- Sources: Wikipedia Costas array.
- Checked: 10/10; counts for n = 1..10 match the article's table.
- Coverage: new row "Costas arrays".

## 2026-12-26: Graeco-Latin squares
- Added: `skills/generative-algorithms/examples/graeco_latin.py` (prime and finite-field MOLS, Latin square
  counts, transversals, product construction, colour tilings), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/graeco_latin.png`.
- Sources: Wikipedia Mutually orthogonal Latin squares.
- Checked: 10/10; complete sets of size n - 1 for n = 3, 4, 5, 7, 8, 9, 11.
- Coverage: new row "Graeco-Latin (orthogonal Latin) squares".

## 2026-12-26: knight's tours
- Added: `skills/generative-algorithms/examples/knight_tour.py` (Warnsdorff, pruned closed-tour search,
  small-board counts, Schwenk check), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/knight_tour.png`.
- Sources: Wikipedia Knight's tour.
- Checked: 10/10; counts 1, 0, 0, 0, 1728 match the article's table; Schwenk holds on all 14 small boards.
- Coverage: new row "Knight's tours".

## 2026-12-26: magic squares
- Added: `skills/generative-algorithms/examples/magic_square.py` (de la Loubere, doubly even complement, LUX,
  order-3 brute force, magic line pictures), SKILL.md description, map row, gotcha and verification, verify.sh
  row, `gallery/generative-algorithms/magic_square.png`.
- Sources: Wikipedia Magic square.
- Checked: 10/10; orders 3..16 all magic, Lo Shu found as the only order-3 square up to symmetry.
- Coverage: new row "Magic squares and magic lines".

## 2026-12-26: spirolaterals
- Added: `skills/generative-algorithms/examples/spirolateral.py` (turtle walk with reversed turns, cycles to
  close, symmetry and length checks, a gallery of twelve), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/spirolateral.png`.
- Sources: Wikipedia Spirolateral.
- Checked: 10/10; the turn rule matches the turtle in all 330 cases; the printed formula, as read, in 234.
- Coverage: new row "Spirolaterals".

## 2026-12-26: linocut
- Added: `skills/generative-algorithms/examples/linocut.py` (reduction method on one block, mirrored carving,
  opaque inks light to dark, gouge ridges, speckle, registration), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/linocut.png`.
- Sources: Wikipedia Linocut.
- Checked: 10/10; four colours from one shrinking block, 2 px misregistration halo matches prediction.
- Coverage: new row "Linocut".

## 2026-12-26: cyanotype
- Added: `skills/generative-algorithms/examples/cyanotype.py` (brushed coating, UV dose and saturating
  density, photogram, digital negative, rinse, bleach, tea toning, sun penumbra), SKILL.md description, map
  row, gotcha and verification, verify.sh row, `gallery/generative-algorithms/cyanotype.png`.
- Sources: Wikipedia Cyanotype.
- Checked: 10/10; white under the leaf, mid blue under the petal, positive through the negative.
- Coverage: new row "Cyanotype".

## 2026-12-26: Penrose triangle
- Added: `skills/generative-algorithms/examples/penrose_triangle.py` (open chain of three beams, isometric
  closure, slab-test ray caster, turned view, angle count), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/penrose_triangle.png`.
- Sources: Wikipedia Penrose triangle.
- Checked: 10/10; closes to 1.8e-16 in the view, 6.93 apart in space, false corner fully hidden.
- Coverage: new row "Penrose triangle".

## 2026-12-26: mirror anamorphosis
- Added: `skills/generative-algorithms/examples/mirror_anamorphosis.py` (ray-traced cylindrical mirror,
  table drawing by rasterised quads, view back through the mirror, eye-height sensitivity), SKILL.md
  description, map row, gotcha and verification, verify.sh row, `gallery/generative-algorithms/mirror_anamorphosis.png`.
- Sources: Wikipedia Anamorphosis.
- Checked: 10/10; round trip error 0.0036, the drawing spans 279 degrees, flipped top to bottom.
- Coverage: new row "Mirror anamorphosis".

## 2026-12-26: pinscreen animation
- Added: `skills/generative-algorithms/examples/pinscreen.py` (side-lit pin shadows, grey from shadow length,
  heights inverted from a target, frame-to-frame changes, edge smear), SKILL.md description, map row, gotcha
  and verification, verify.sh row, `gallery/generative-algorithms/pinscreen.png`.
- Sources: Wikipedia Pinscreen animation.
- Checked: 10/10; target greys back with mean error 0.016 per pin, groups of pins needed for tone.
- Coverage: new row "Pinscreen animation".

## 2026-12-26: light painting
- Added: `skills/generative-algorithms/examples/light_painting.py` (additive long-exposure sensor, strokes at
  varying speed, unseen painter, strobe, camera drag, clipping), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/light_painting.png`.
- Sources: Wikipedia Light painting.
- Checked: 10/10; brightness P/v exact, walking painter under the noise floor, identical camera-drag trails.
- Coverage: new row "Light painting".

## 2026-12-26: Pepper's ghost
- Added: `skills/generative-algorithms/examples/peppers_ghost.py` (Fresnel reflectance, two-surface pane,
  mirrored virtual image, front-view composite with fade and mirror-image props), SKILL.md description, map
  row, gotcha and verification, verify.sh row, `gallery/generative-algorithms/peppers_ghost.png`.
- Sources: Wikipedia Pepper's ghost; Wikipedia Fresnel equations.
- Checked: 10/10; 45-degree pane reflects 9.27%, Brewster at 56.31 degrees, ghost fades linearly with light.
- Coverage: new row "Pepper's ghost".

## 2026-12-25: pinhole camera
- Added: `skills/generative-algorithms/examples/pinhole_camera.py` (Fresnel spot of a round hole, blur sweep,
  sharpest hole and its scaling, blurred test chart), SKILL.md description, map row, gotcha and verification,
  verify.sh row, `gallery/generative-algorithms/pinhole_camera.png`.
- Sources: Wikipedia Pinhole camera.
- Checked: 10/10; sharpest 0.235 mm at 50 mm and 550 nm, 0.71 x 2 sqrt(f lambda), sqrt scaling confirmed.
- Coverage: new row "Pinhole camera / camera obscura".

## 2026-12-25: lenticular printing
- Added: `skills/generative-algorithms/examples/lenticular.py` (strip interlacing, paraxial lenticule view,
  ghosting, phasing, banding, stereo eye separation), SKILL.md description, map row, gotcha and verification,
  verify.sh row, `gallery/generative-algorithms/lenticular.png`.
- Sources: Wikipedia Lenticular printing.
- Checked: 10/10; exact frames at zone centres, 1% pitch error bands the print.
- Coverage: new row "Lenticular printing".

## 2026-12-25: phenakistiscope
- Added: `skills/generative-algorithms/examples/phenakistiscope.py` (picture ring and slits, views read from
  the rotated raster, drift for unequal counts, brightness and blur from slit width), SKILL.md description,
  map row, gotcha and verification, verify.sh row, `gallery/generative-algorithms/phenakistiscope.png`.
- Sources: Wikipedia Phenakistiscope.
- Checked: 10/10; drift +2.32 and -2.73 degrees per view as predicted, frames seen in order.
- Coverage: new row "Phenakistiscope".

## 2026-12-25: shadow art
- Added: `skills/generative-algorithms/examples/shadow_art.py` (visual hull of three letter shadows, shift and
  scale search against contradictions, shadow-preserving carving), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/shadow_art.png`.
- Sources: Mitra and Pauly, Shadow Art (Stanford project page).
- Checked: 10/10; lost shadow 17.7% to 5.8%, carving keeps all shadows with 14% of the voxels.
- Coverage: new row "Shadow art".

## 2026-12-25: boro
- Added: `skills/generative-algorithms/examples/boro.py` (stress-driven wear, grouped holes, scrap patches with
  margins, running stitches, fading), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/boro.png`.
- Sources: Wikipedia Boro (textile).
- Checked: 10/10; 293 patches over 70 years, up to 11 layers where the cloth rubs.
- Coverage: new row "Boro".

## 2026-12-25: ikat
- Added: `skills/generative-algorithms/examples/ikat.py` (bundle-bound yarn dyeing, warp shifts, weft drift with
  correction, warp/weft/double ikat), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/ikat.png`.
- Sources: Wikipedia Ikat.
- Checked: 10/10; double ikat repeats lose twice as much to misalignment as single crossings.
- Coverage: new row "Ikat".

## 2026-12-25: kente-style strip cloth
- Added: `skills/generative-algorithms/examples/kente.py` (per-strip lift plans, warp stripes and weft blocks,
  pattern shaft, twelve strips sewn with a half-period shift), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/kente.png`.
- Sources: Wikipedia Kente cloth.
- Checked: 10/10; plain strips need two shafts and patterned ones three, as the article says.
- Coverage: new row "Kente-style strip cloth".

## 2026-12-25: mola
- Added: `skills/generative-algorithms/examples/mola.py` (signed-distance offsets per cloth layer, hems, lattice
  and deep slits, seam lengths), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/mola.png`.
- Sources: Wikipedia Mola (art form).
- Checked: 10/10; a deeper seam came out longer than the one above where the outline is concave.
- Coverage: new row "Mola / reverse appliqué".

## 2026-12-25: folded paper cutting
- Added: `skills/generative-algorithms/examples/papercut.py` (fold map into the wedge, disc cuts placed under
  one-piece and bridge rules, hole count from cut positions, exact symmetry tests), SKILL.md description, map row,
  gotcha and verification, verify.sh row, `gallery/generative-algorithms/papercut.png`.
- Sources: Wikipedia Chinese paper cutting.
- Checked: 10/10; 129 holes predicted and counted for four folds.
- Coverage: new row "Folded paper cutting".

## 2026-12-25: decorative mosaics
- Added: `skills/generative-algorithms/examples/decorative_mosaic.py` (CVT with a turned square metric along a
  distance-gradient field, region-limited sites, grout, Euclidean control), SKILL.md description, map row, gotcha
  and verification, verify.sh row, `gallery/generative-algorithms/decorative_mosaic.png`.
- Sources: Hausner 2001 abstract (Magdeburg NPR bibliography); Waterloo CS798 project page.
- Checked: 10/10; tiles by an edge sit within 2.7 degrees of it; only partly square from random sites.
- Coverage: new row "Decorative tile mosaics".

## 2026-12-25: paper quilling
- Added: `skills/generative-algorithms/examples/quilling.py` (tight and loose coils with conserved strip length,
  teardrop and eye pinches, heart), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/quilling.png`.
- Sources: Wikipedia Quilling; Make: Quilling 101.
- Checked: 9/9; a 300 mm strip rolls to 3.13 mm radius in 26.3 turns.
- Coverage: new row "Paper quilling".

## 2026-12-25: kumiko
- Added: `skills/generative-algorithms/examples/kumiko.py` (triangular jigumi, asanoha infill, a variant fill,
  cut list, open area), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/kumiko.png`.
- Sources: Wikipedia Kumiko (woodworking); Big Sand Woodworking kuruma kikko.
- Checked: 10/10; 96 triangles, 288 asanoha pieces of 23.09 mm for 40 mm triangles.
- Coverage: new row "Kumiko lattice".

## 2026-12-24: tartan
- Added: `skills/generative-algorithms/examples/tartan.py` (threadcount parser for full-count, half-count and
  asymmetric setts, 2/2 twill, solids and blends, far view), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/tartan.png`.
- Sources: Wikipedia Tartan.
- Checked: 10/10; six colours give 21 perceived colours as the article says.
- Coverage: new row "Tartan".

## 2026-12-24: kintsugi
- Added: `skills/generative-algorithms/examples/kintsugi.py` (radial and concentric impact cracks that stop on
  older cracks, shards, gold seams, gold fill, joint-call patch), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/kintsugi.png`.
- Sources: Wikipedia Kintsugi; Wikipedia Forensic glass analysis.
- Checked: 10/10; the order of two impacts reads back from where cracks stop.
- Coverage: new row "Kintsugi".

## 2026-12-24: batik
- Added: `skills/generative-algorithms/examples/batik.py` (wax masks, subtractive dye baths light to dark,
  Voronoi crackle from paraffin, cap vs tulis), SKILL.md description, map row, gotcha and verification, verify.sh
  row, `gallery/generative-algorithms/batik.png`.
- Sources: Wikipedia Batik; Dharma Trading batik introduction.
- Checked: 10/10; dark-first order brings the closest zones from Delta E 40.7 to 19.3.
- Coverage: new row "Batik".

## 2026-12-24: sudoku generation
- Added: `skills/generative-algorithms/examples/sudoku.py` (bitmask search capped at 2 solutions, full grids,
  minimal and half-turn symmetric puzzles, grading by naked and hidden singles), SKILL.md description, map row,
  gotcha and verification, verify.sh row, `gallery/generative-algorithms/sudoku.png`.
- Sources: Wikipedia Mathematics of Sudoku; OEIS A107739.
- Checked: 10/10; 288 4 x 4 grids; 200 minimal puzzles with 22 to 27 clues, 36% solvable by singles.
- Coverage: new row "Sudoku generation".

## 2026-12-24: divisionist pointillism
- Added: `skills/generative-algorithms/examples/divisionism.py` (Poisson-disc dots, 11 pure colours, error diffusion
  over dots in linear light), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/divisionism.png`.
- Sources: Wikipedia Pointillism.
- Checked: 10/10; Delta E 9.7 vs 25.7 for nearest-colour dots after a 4 px blur.
- Coverage: new row "Divisionist pointillism".

## 2026-12-24: itajime shibori
- Added: `skills/generative-algorithms/examples/shibori.py` (accordion folds, clamped boards, layer-depth dye soak with
  creep, unfolding), SKILL.md description, map row, gotcha and verification, verify.sh row,
  `gallery/generative-algorithms/shibori.png`.
- Sources: Wikipedia Shibori.
- Checked: 10/10; the first creep rate dyed the whole disc, so the creep is now slow next to the soak.
- Coverage: new row "Shibori / itajime tie-dye".

## 2026-12-24: machine embroidery (DST)
- Added: `skills/plotter-svg/examples/embroidery_dst.py` (tatami fill, satin ring, running-stitch star, own DST
  writer and reader), SKILL.md map row, gotcha and verification, verify.sh row and self-test,
  `gallery/plotter-svg/embroidery.svg/png/dst`.
- Sources: EduTech Wiki "Embroidery format DST"; KDE Liberty "Tajima Ternary".
- Checked: 10/10; uniform resampling cut the star's tips until corners were kept. Not sewn.
- Coverage: new row "Machine embroidery".

## 2026-12-24: Fair Isle knitting charts
- Added: `skills/generative-algorithms/examples/fair_isle.py` (picture to a two-colours-per-row chart at the gauge,
  run-limited DP for floats, catch count, knitted-stitch render), SKILL.md description, map row, gotcha and
  verification, verify.sh row, `gallery/generative-algorithms/fair_isle.png`.
- Sources: Wikipedia Fair Isle (technique) and Gauge (knitting); knotions on chart proportions.
- Checked: 10/10; speckling changed 9.5% of stitches where catching keeps the front exact (372 catches). Not knitted.
- Coverage: new row "Fair Isle / stranded knitting charts".

## 2026-12-24: Lichtenberg figures (dielectric breakdown model)
- Added: `skills/generative-algorithms/examples/lichtenberg.py` (DBM on a grid with warm-started SOR, eta 0 / 1 / 2 / 3),
  SKILL.md description, map row, gotcha and verification, verify.sh row, `gallery/generative-algorithms/lichtenberg.png`.
- Sources: Wikipedia Dielectric breakdown model and Lichtenberg figure; Hastings 2001 (arXiv cond-mat/0103312).
- Checked: 10/10; D 2.01 / 1.68 / 1.33 / 1.29 against Hastings' 2 / ~1.7 / 1.43 / 1.26. Branch ends per site rose with
  eta, so the check counts branches at a fixed radius.
- Coverage: new row "Lichtenberg figures".

## 2026-12-24: rain shadows and foehn
- Added: `skills/generative-algorithms/examples/rain_shadow.py` (air parcels carried over a heightmap with dry and
  moist adiabatic cooling and saturation adjustment; rain and ground temperature maps), SKILL.md description, map
  row, gotcha and verification, verify.sh row, `gallery/generative-algorithms/rain_shadow.png`.
- Sources: Wikipedia Rain shadow, Foehn wind, Lapse rate, Clausius-Clapeyron relation.
- Checked: 10/10; the scheme's moist lapse rate matched the formula only once pressure was carried hydrostatically
  with the parcel. Land evaporation and yearly rainfall units untested.
- Coverage: new row "Rain shadows and foehn"; the island-map row no longer lists them as untested.

## 2026-12-24: noisy edges for polygon maps
- Added: `skills/generative-algorithms/examples/noisy_edges.py` (centroid dual of a Delaunay mesh, recursive
  midpoint displacement per border, island coastline), SKILL.md description, map row, gotcha and verification,
  verify.sh row, `gallery/generative-algorithms/noisy_edges.png`.
- Sources: Red Blob Games "Noisy edges" (text only; no licence shown, no code read).
- Checked: 10/10; 0 crossings among 63840 segments; coastline box dimension 1.11 at amplitude 0.5.
- Coverage: new row "Noisy edges"; the island-map row no longer lists them as untested.

## 2026-12-24: rotating-squares kirigami
- Added: `skills/plotter-svg/examples/kirigami.py` (slit pattern with hinges, deployed previews at 15/30/45
  degrees), SKILL.md map row, gotcha and verification, verify.sh row and self-test, `gallery/plotter-svg/kirigami.svg/png`.
- Sources: Grima, Manicaro, Attard 2011; Zheng et al. 2023 (arXiv 2206.00153).
- Checked: 10/10; the first rotation sign left 17 mm hinge gaps until flipped. Not laser-cut.
- Coverage: new row "Kirigami / auxetic cut patterns".
- Also: the Godot 3 check in web-3d-engines-and-dcc failed on this run's host (llvmpipe "Illegal instruction",
  no PNG); `check_godot.py` now retries with GALLIUM_DRIVER=softpipe and that skill's verify passes again.

## 2026-12-24: tectonic-plate planets
- Added: `skills/generative-algorithms/examples/tectonic_plates.py` (plates on a Fibonacci sphere, Euler poles,
  boundary classification, seafloor age and depth, collision ranges, trenches and arcs), SKILL.md description, map
  row, gotcha and verification, verify.sh row, `gallery/generative-algorithms/tectonic_plates.png`.
- Sources: Wikipedia Plate tectonics and Seafloor depth versus age; Parsons and Sclater 1977; Cortial et al. 2019
  (abstract).
- Checked: 10/10; per-edge classification was side-dependent until both rotations were taken at the midpoint with
  averaged normals. Plates are static here: no motion over time, subduction or erosion.
- Coverage: new row "Tectonic plates".

## 2026-12-24: nonograms from pictures
- Added: `skills/generative-algorithms/examples/nonogram.py` (clues, a DP line solver, FullSettle, the Adapt loop
  that turns a grey picture into a simple puzzle), SKILL.md description, map row, gotcha and verification, verify.sh
  row, `gallery/generative-algorithms/nonogram.png`.
- Sources: Batenburg and Kosters, "Nonograms" (Leiden) and "Automatic Generation of Japanese Puzzles".
- Checked: 10/10; 6 x 6 simple share 70.49% vs the published 70.76%; scattered dots in the sky raised the added
  pixels from 1 to 29. Colour nonograms and solvers beyond line logic untested.
- Coverage: new row "Nonograms / picross".

## 2026-12-24: laser-cut jigsaw puzzle generator
- Added: `skills/plotter-svg/examples/jigsaw.py` (keyhole tabs with random position, size and side; pieces as
  closed outlines; one cut line per row and column), SKILL.md map row, gotcha and verification, verify.sh row
  and self-test, `gallery/plotter-svg/jigsaw.svg/png`.
- Sources: Hackaday "Laser cut your own jigsaw puzzle" (2016); EPFL record "Creating Personalized Jigsaw
  Puzzles" (abstract only).
- Checked: `--selftest` 10/10; the first tab ranges reached 0.364 of the edge against 0.29 corner clearance,
  narrowed to 0.307 vs 0.327; 48 unique pieces; 13 cuts, 4.71 m. Not cut on a laser.
- Coverage: new row "Jigsaw puzzle generators" (plotter-svg).

## 2026-12-24: tangram
- Added: `skills/generative-algorithms/examples/tangram.py` (the seven pieces on a quarter-triangle lattice, an exact-cover solver, all convex figures of area 8 enumerated and solved); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Wikipedia "Tangram" (piece sizes, Wang and Hsiung's 13 convex tangrams).
- Checked: 10 checks. Found: of the 16 convex 8-direction figures of area 8, exactly 13 can be built and 3 are proved impossible, which matches the 1942 theorem. On the lattice, the classic square has only one arrangement up to symmetry.
- Coverage: new row "Tangram puzzles".

## 2026-12-24: room-graph dungeons
- Added: `skills/generative-algorithms/examples/dungeon_graph.py` (scattered rooms pushed apart, main rooms, Delaunay, MST plus loop edges, L-shaped corridors that pick up small rooms); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Adonaac, "Procedural Dungeon Generation Algorithm" (2015, after TinyKeep).
- Checked: 10 checks, including the Delaunay MST equal to the all-pairs MST (205.141 tiles). Found: adding back 12% of spare edges cut the mean path between main rooms from 62.5 to 58.2 tiles. Only 12 of 150 rooms passed the main-room size test.
- Coverage: new row "Room-graph dungeons".

## 2026-12-24: stained glass
- Added: `skills/generative-algorithms/examples/stained_glass.py` (segmentation, simultaneous opening, neck splits, size limits, seven tinctures, lead and backlight); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Mould, "A Stained Glass Image Filter" (EGSR 2003).
- Checked: 10 checks, including spur removal and neck splitting on test shapes. Found: seven saturated tinctures turn a mostly grey scene into mostly argent and sable (96 of 142 pieces). Plain Lab distance sent the blue sphere to sable; halving the lightness weight fixed that.
- Coverage: new row "Stained glass from pictures".

## 2026-12-24: pendulum wave
- Added: `skills/physics-simulation/examples/pendulum_wave.py` (15 pendulums tuned to 51-65 swings a minute, full nonlinear equation, amplitude-corrected lengths, strobed space-time view); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Harvard Natural Sciences Lecture Demonstrations "Pendulum Waves"; Wikipedia "Pendulum (mechanics)".
- Checked: 10 checks, including the AGM period against RK4 to 1e-6. Found: with the textbook lengths, a 20 deg swing leaves the fastest pendulum half a swing behind after a minute. Lengths from the exact period (1.52% shorter) fix it.
- Coverage: new row "Pendulum wave".

## 2026-12-24: autostereograms
- Added: `skills/xr-and-spatial/examples/autostereogram.py` (random-dot and textured Magic Eye pictures from a depth map, with a decoder that reads the depth back); SKILL.md entry, gotcha and verification notes; verify step and two gallery pictures.
- Sources: Thimbleby, Inglis, Witten, "Displaying 3D images: algorithms for single-image random-dot stereograms" (1994).
- Checked: 10 checks. 99.9% of pixels decode back to within one depth level. Found: the older copy-from-the-left method slides the hidden picture 42 px left.
- Coverage: new row "Autostereograms".

## 2026-12-24: fireworks
- Added: `skills/physics-simulation/examples/fireworks.py` (quadratic-drag shells and stars, peony, willow and ring bursts, long-exposure render); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Zohdi, "On firework blasts and qualitative parameter dependency" (Proc. R. Soc. A, 2016).
- Checked: 10 checks against closed forms. Found: a burst stops growing because of drag (ln growth, 92% of the speed gone in 4 s), and without drag it stays a perfect falling sphere, which looks fake. Rings come from projection: 43.6% of stars land beyond 0.9 R.
- Coverage: new row "Fireworks with air drag".

## 2026-12-24: cross-stitch charts
- Added: `skills/generative-algorithms/examples/cross_stitch.py` (picture to stitch grid, k-means Lab palette, CIE94 textile matching, confetti cleanup, backstitch, symbol chart and floss key); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Setiabudi, Isa, Iswanto 2016 (thread colour matching); Cross Stitched blog on pattern design.
- Checked: 10 checks. Found: dithering barely helps at 12 colours (2.46 vs 2.48 dE after a blur) and makes 565 lone stitches against 42. k-means over all stitches lost the small white sphere.
- Coverage: new row "Cross-stitch charts from pictures".

## 2026-12-24: CRT look shader
- Added: `skills/glsl-shaders/examples/crt.frag` (curved screen, Gaussian scanline beams that widen when bright, aperture grille, chromatic aberration, vignette) and `scripts/check_crt.py`; SKILL.md entry, gotcha and verification notes; verify step and gallery picture.
- Sources: libretro CRT-Royale docs; Cherkasov, "Shader tutorial: CRT emulation" (2014).
- Checked: 10 checks, GPU = NumPy within 2/255. Found: the beams and mask need normalising in linear light or the picture darkens (we keep 1.002 of the mean). Boosted stripes clip on white, so the leak test has to use grey.
- Coverage: new row "CRT / retro monitor look".

## 2026-12-24: ant foraging
- Added: `skills/generative-algorithms/examples/ant_foraging.py` (binary bridge model and a 2D two-pheromone colony that grows trails to three food piles); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Perna et al. 2012 (Argentine ant trail rules); Dorigo, Di Caro, Gambardella 1999 (ant algorithms).
- Checked: 10 checks. Found: without a detection threshold every ant locked onto one highway to a wall and deliveries stopped. A late shortcut takes over only with evaporation plus 1/length deposits (86%), not evaporation alone (4%).
- Coverage: new row "Ant colony foraging and pheromone trails".

## 2026-12-24: field lines
- Added: `skills/physics-simulation/examples/field_lines.py` (RK4 field-line tracer for point charges, line charges and wires; equal-flux seeding, separatrices, null points); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Wikipedia "Field line".
- Checked: 10 checks. Found: even launch angles misdraw 3D point charges. With +4q and -q the separating line leaves at 60 deg, not 45, and even angles send 35% of the lines to -q instead of 25%.
- Coverage: new row "Electric and magnetic field lines".

## 2026-12-24: painterly rendering
- Added: `skills/generative-algorithms/examples/painterly.py` (Hertzmann's layered curved brush strokes with the paper's four styles) on the path-traced room from the gallery; SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Hertzmann, "Painterly Rendering with Curved Brush Strokes of Multiple Sizes" (SIGGRAPH 1998).
- Checked: 10 checks. Every stroke starts perpendicular to the gradient, each smaller brush lowers the error (236 -> 17.9 -> 16.6 -> 14.9), and the curvature filter straightens strokes from 17 to 7 deg per step. Found: brush radii are in pixels, so at 220 px the strokes swirled over whole walls; 320 px reads as painting.
- Coverage: new row "Painterly stroke-based rendering".

## 2026-12-24: density-wave spiral galaxies
- Added: `skills/generative-algorithms/examples/galaxy_density_wave.py` (stars on tilted ellipses, de Vaucouleurs bulge, exponential disc, arm phase measured from the two-arm Fourier term, a painted-arm control that winds); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Ingo Berg's galaxy renderer article; Harsoula et al. on precessing ellipses as the building blocks of spiral arms.
- Checked: 10 checks. The arm pattern keeps its slope (1.351 -> 1.335) after the inner stars lap it 16 times, while arms painted on stars wind from 29 to 10 deg. Found: the measured arm slope only roughly follows the tilt (+27% at low tilt), and a high eccentricity (0.6) makes thin caustic arms; 0.35 looks like a galaxy.
- Coverage: new row "Density-wave spiral galaxies".

## 2026-12-23: tensor-field street networks
- Added: `skills/generative-algorithms/examples/street_tensor.py` (grid and radial tensor basis fields blended by distance, major and minor hyperstreamlines with d_sep seeding and a density map, crossings); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Chen, Esch, Wonka, Mueller and Zhang, "Interactive Procedural Street Modeling" (SIGGRAPH 2008).
- Checked: 10 checks. Crossings sit at 90 deg (median 0.16 off), downtown gets 2.2x the street length per area, and the degenerate points' indices add up to the index around the map. Found: blending splits the radial element's +1 point into two +1/2 points, which makes ring streets spiral unless a street stops when it nears its own older points.
- Coverage: new row "Tensor-field street networks".

## 2026-12-23: polygonal island maps
- Added: `skills/generative-algorithms/examples/island_map.py` (Poisson-disc points on our Bowyer-Watson mesh, ocean and lakes, elevation from coast distance, drainage, rivers, moisture, Whittaker-style biomes); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Amit Patel's polygon map generation page (mapgen2) and part 2 of his 2010 series.
- Checked: 10 checks. Every land corner drains downhill to the coast, rivers keep their flow at all 9 confluences, and lakes sit in valleys (0.14 against 0.30). Found: elevation ties must be broken by BFS order or drainage stalls, and coast corners must stay out of the ranking or the elevation curve is off (KS 0.17).
- Coverage: new row "Polygonal island maps".

## 2026-12-23: low-poly image triangulation
- Added: `skills/generative-algorithms/examples/low_poly.py` (Bowyer-Watson Delaunay, Garland-Heckbert greedy insertion with a heap, Sobel-edge, random and grid points, flat and linear triangle colours) on the path-traced room from the gallery; SKILL.md map row, gotcha and verification notes; geometry reference line; verify job.
- Sources: Garland and Heckbert's terrain approximation report; Laske and Ziegelmeier on Sobel vertex selection.
- Checked: 10 checks. Greedy insertion reaches RMSE 0.023 at 400 points, against 0.055 for random points, and greedy at 200 already beats random at 400. Found: Sobel-edge points work for flat fills (0.032) but double the error with linear ramps (0.068), so pick points to match the painting.
- Coverage: new row "Low-poly image triangulation".

## 2026-12-23: depth of field and bokeh
- Added: `skills/glsl-shaders/examples/depth-of-field.frag` (one-pass scatter-as-gather lens blur from a colour + depth picture, round or polygonal bokeh, CoC view) and `scripts/check_dof.py`; SKILL.md, gotcha and verification notes; verify step and gallery picture.
- Sources: GPU Gems chapter 23, the depth-of-field survey.
- Checked: 10 checks. The shader matches a NumPy reference within 1/255, a point light becomes a flat disc of the thin-lens radius (8.0 vs 8.17 px) and a hexagon of the right area. Found: 8-bit lights all but vanish when spread (use HDR or bigger highlights), and normalising by summed weights makes a near blur over a sharp wall too thin (0.32 where a lens gives about 0.5).
- Coverage: new row "Depth of field and bokeh".

## 2026-12-23: origami flat folding
- Added: `skills/generative-algorithms/examples/origami_flat_fold.py` (single-vertex flat folds with a brute-force stacking search, Kawasaki and Maekawa, Hull's counts, a Miura-ori crease pattern with its fold map and folded shape); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Tom Hull's survey on the combinatorics of flat folds.
- Checked: 10 checks. The stacking search finds exactly 2^n valid assignments for generic vertices and 2 C(2n, n-1) for equal angles, the same as Hull's recursion. Found: a flat Miura is not a single parallelogram (columns slide by 2a cos of the zigzag angle), and colouring each zigzag line one way fails at every vertex.
- Coverage: new row "Origami crease patterns".

## 2026-12-23: water caustics
- Added: `skills/physics-simulation/examples/water_caustics.py` (sunlight refracted by a wavy sea onto a pool floor, by photon splatting and by a light mesh whose brightness is old area / new area; focal depth of a crest; folds past the focus); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Evan Wallace's article on realtime caustics in WebGL; Kragen Sitaker's note on caustic simulation.
- Checked: 10 checks. Flux is conserved to 1e-15, a single crest focuses at 2.100 against the predicted 2.112, and folds appear only past that depth. Found: at the same 4096 surface samples the light mesh is 17x closer to a 4.2M-photon reference than photons, and a grid with 8 vertices per wavelength misses the folds entirely.
- Coverage: new row "Water caustics".

## 2026-12-23: dungeon and cave generation
- Added: `skills/generative-algorithms/examples/dungeon_generation.py` (BSP rooms and corridors; cellular-automaton caves with the 4-5 rule and the R1/R2 variant; flood fill keeping the biggest cave); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: RogueBasin's cave cellular-automaton page and its basic BSP dungeon page.
- Checked: 10 checks. 39 rooms in 39 leaves, no overlap, one connected floor, 38 corridors. The R1/R2 variant halves the biggest open hall (23 to 12 cells across). Found: the starting wall share is a knife edge (40% gives one 83%-open cave, 55% gives about 52 pieces), so flood fill is not optional.
- Coverage: new row "Dungeon and cave generation".

## 2026-12-23: pigment colour mixing
- Added: `skills/generative-algorithms/examples/pigment_mixing.py` (Kubelka-Munk mixing per channel and a Mixbox-style concentration + residual latent with exact round trip; gradients and a brush-dab painting mixed both ways); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Sochorova and Jamriska, "Practical Pigment Mixing for Digital Painting" (2021); an arXiv paper giving the opaque Kubelka-Munk relations.
- Checked: 10 checks. Blue + yellow comes out green (hue 119) where RGB averaging gives a greyish 51; decode(encode(x)) = x exactly for 600 random colours; colours made from the pigments refit to 1e-15. Found: plain projected gradient stalls (residuals up to 0.08) because K/S blows up near zero reflectance; damped Gauss-Newton fixes it; strong pigments dominate tints (10% blue: luminance 0.40 vs 0.87).
- Coverage: new row "Pigment colour mixing".

## 2026-12-23: hexagonal grids
- Added: `skills/generative-algorithms/examples/hex_grid.py` (cube-coordinate hex toolkit with distance, rings, lines, rotation, pixel conversion, odd-r offsets and wraparound, plus a hex Truchet pattern and a movement-range map); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Red Blob Games, "Hexagonal Grids" (Amit Patel).
- Checked: 10 checks. Three distance formulas equal breadth-first steps on all 127 hexes; every random point rounds to the hex with the nearest centre; all 16002 lines in a radius-6 map are contiguous; the wraparound mirrors fold every hex just outside the map back exactly once; a 271-tile hex Truchet closes 71 loops. Found: the 60-degree rotation's direction flips with the y axis; a single odd-r neighbour table is wrong on every odd row; without the nudge 111006 line samples sit exactly on hex edges.
- Coverage: new row "Hexagonal grids".

## 2026-12-23: generative watercolour
- Added: `skills/generative-algorithms/examples/watercolor.py` (Tyler Hobbs's layered deformed-polygon watercolour: recursive midpoint deformation with per-edge spread, 4% layers, circle texture masks, interleaved colours); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Tyler Hobbs, "A Guide to Simulating Watercolor Paint with Generative Art".
- Checked: 10 checks. Deformation doesn't bias the area; a low-spread edge fades over 1.3 px and a high-spread one over 31 px; the centre reaches exactly 1 - 0.96^50 coverage; texture circle sizes match the cut Gaussian. Found: glazes are order dependent (the last ones dominate), so interleave colours; dropping negative circle sizes moves the mean to 0.033 W.
- Coverage: new row "Generative watercolour".

## 2026-12-23: Manning friction
- Added: `skills/physics-simulation/examples/manning_friction.py` (Manning bed friction for the shallow-water solver, applied semi-implicitly, with steady-channel, decay, closed-tank and dam-break tests); SKILL.md pattern, gotcha and verification notes; verify loop.
- Sources: SWASHES (Delestre et al.), friction laws and the MacDonald-type steady solutions.
- Checked: 10 checks. A steep channel settles at the normal depth (n q / sqrt S0)^(3/5) with error halving per grid refinement down to 0.4%; a chosen depth profile is recovered to 0.06%; the friction decay matches its ODE. Found: explicit friction reverses a thin film's flow 122-fold; the slope solver runs about 0.18 x (bed drop per cell / depth) deep; forcing q in the first cell carries only 1.98 of 2.0; coarse-grid numerical damping can outweigh the bed friction.
- Coverage: new row "Manning bed friction".

## 2026-12-23: 3D Voronoi fracture
- Added: `skills/physics-simulation/examples/voronoi_fracture_3d.py` (a block cut into convex polyhedra one cell at a time with bisector planes, impact-biased seeds, a security-radius stop, power cells, inertia tensors, rigid flight with spin); SKILL.md pattern, gotcha and verification notes; verify loop.
- Sources: the Voro++ overview page (LBL); the Houdini Voronoi fracture page from the 2D run.
- Checked: 10 checks. 70 shards fill the block exactly (volume and inertia tensor by the parallel-axis rule to 1e-15), each a closed convex polyhedron, every random point in exactly one shard, its nearest seed's. Found: the radius stop halves the cuts near the hit but barely helps big far shards; power cells can vanish (39 of 60 small seeds lost theirs), so check for empty cells.
- Coverage: new row "3D Voronoi fracture".

## 2026-12-23: straight skeleton roofs
- Added: `skills/generative-algorithms/examples/straight_skeleton_roofs.py` (edge-event wavefront for convex footprints with per-edge speeds, roof faces by half-plane clipping, gable ends, a village rendered from above and four roofs in 3D); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Aichholzer et al., "A novel type of skeleton for polygons" (1995).
- Checked: 10 checks. On 40 random convex footprints the event algorithm gives n - 2 nodes and 2n - 3 arcs and agrees with the lower envelope of the edge planes to 1e-15; weighted faces come out at exactly atan(1/w); an 8 x 5 footprint gets a 3 m hipped ridge or an 8 m gable ridge. Found: the envelope shortcut puts an L-shaped building's roof below ground in both wings, so non-convex footprints need split events; simultaneous events leave coincident nodes; clipped faces can repeat corners (use Newell normals).
- Coverage: new row "Straight skeleton roofs".

## 2026-12-23: Butterfly subdivision
- Added: `skills/generative-algorithms/examples/butterfly_subdivision.py` (interpolating 1-to-4 subdivision with the 8-point regular stencil and the modified rule of Zorin, Schroeder and Sweldens at other valences, compared with Loop); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Zorin, Schroeder and Sweldens, "Interpolating Subdivision for Meshes with Arbitrary Topology" (1996); Zorin's SIGGRAPH 2000 course notes (only a passing mention in the part read).
- Checked: 10 checks. Original vertices stay bit-identical; cubic heights are reproduced to 2e-13 on the regular lattice; at a valence-3 vertex the original rule keeps a 109 degree kink while the modified rule closes it to 11 degrees in 5 steps; an icosahedron keeps radius 0.96-1.00 where Loop shrinks it to 0.71. Found: taking the near instead of the far wing vertex still sums to 1 but makes the surface buckle; at valence 4 the original rule is already fine; the edge-to-midpoint gap falls 0.276 per step, slower than 1/4.
- Coverage: new row "Butterfly subdivision".

## 2026-12-23: shape grammars
- Added: `skills/generative-algorithms/examples/shape_grammar.py` (a small CGA-style split grammar interpreter: Subdiv, Repeat, priority levels, occlusion query, snap lines, per-floor style; a street of four facades and a box whose faces run the same rule); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Mueller, Wonka, Haegler, Ulmer and Van Gool, "Procedural Modeling of Buildings" (2006); "Instant Architecture" (2003, TU Wien copy).
- Checked: 10 checks. Every child stays inside its parent and the leaves cover the facade exactly; derivation levels never go back; no window lands behind the annex; snapped ledges line up exactly where unsnapped ones miss by 0.25 m. Found: absolute sizes that overrun the scope leave relative parts at 0 and push the row past its parent; choosing style per window mixes every floor, choosing per floor mixes none.
- Coverage: new row "Shape grammars".

## 2026-12-23: sqrt(3) subdivision
- Added: `skills/generative-algorithms/examples/sqrt3_subdivision.py` (Kobbelt's scheme on closed meshes and a flat patch, compared with Loop, with a frozen-boundary experiment); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Kobbelt, "sqrt(3)-Subdivision" (SIGGRAPH 2000); Labsik and Greiner's interpolatory variant, read for contrast.
- Checked: 10 checks. Faces x3 per step and x9 per two steps with the Euler characteristic kept; on a flat lattice new edges are exactly 1/sqrt3 long at 30 degrees and two steps land every inner vertex on the 1/3 lattice; vertex moves fall exactly 1/3 per step on a regular torus. Found: per-step measures alternate because the mesh turns 30 degrees each step (compare two steps); shrink is the same as Loop; a merely frozen boundary breeds slivers down to 0.4 degrees after 5 steps.
- Coverage: new row "sqrt(3) subdivision".

## 2026-12-23: Voronoi fracture
- Added: `skills/physics-simulation/examples/voronoi_fracture.py` (2D slab shattered into Voronoi shards around an impact, seeds denser near the hit and more numerous for a harder hit, mass properties, rigid flight, the concave-shape gotcha); SKILL.md map row, gotcha and verification notes; verify loop.
- Sources: Houdini "Voronoi fracture" docs; the RWTH Aachen SCA 2014 adaptive brittle fracture paper; Wikipedia "Sutherland-Hodgman algorithm".
- Checked: 10 checks. 52 shards sum to the slab area exactly, all convex, every one of 20000 random points in exactly one shard (its nearest seed's); median shard area 123x smaller near the hit; shard moments add up to the slab's by the parallel-axis rule to 1e-15. Found: clipping a concave L directly returns one ring with a zero-width bridge for cells crossing the notch (4 of 360), which a convex split fixes.
- Coverage: new row "Voronoi fracture".

## 2026-12-23: chimera states
- Added: `skills/generative-algorithms/examples/chimera.py` (Abrams-Strogatz ring with the cosine kernel in O(N), snapshot, R(x) with its closed-form fit, frequency profile, space-time plot); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Abrams and Strogatz, "Chimera states for coupled oscillators" (2004).
- Checked: 10 checks. 73 of 256 identical oscillators locked and 183 drifting; the lock rule R(x) >= |Delta| matched 99.2% of them; drift rates within 1.7% of sqrt(Delta^2 - R^2). Found: the start written as 6 r exp(-30 x^2) in the text we read locks the whole ring here, while 6 r exp(-0.76 x^2) gives the chimera; all-to-all coupling from the same start locks everyone.
- Coverage: new row "Chimera states".

## 2026-12-23: swarmalators
- Added: `skills/physics-simulation/examples/swarmalators.py` (O'Keeffe-Hong-Strogatz swarmalators, both the paper's unit-vector model and the solvable linear-attraction variant, five states, order parameter sweep); SKILL.md pattern, gotcha and verification notes; verify loop.
- Sources: O'Keeffe, Hong and Strogatz, "Oscillators that sync and swarm" (2017).
- Checked: 10 checks. Sync and async disc radii within 0.3% of (1+J)^(-1/2) and 1, the phase-wave ring within 2% of R2; centroid and mean phase conserved to 1e-17. Found: the closed-form radii belong to the linear-attraction variant; the paper's main model gives an async disc of radius 1.10; finite swarms end about 5% inside the continuum edge, so compare equal-spread radii; S switches on between K -0.45 and -0.3 at J 0.5.
- Coverage: new row "Swarmalators".

## 2026-12-23: Eden growth
- Added: `skills/generative-algorithms/examples/eden_growth.py` (lattice Eden cluster and strip, off-lattice Eden after Takeuchi with a grid for overlap tests, birth-time colouring, width plots); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Takeuchi (2012), off-lattice Eden and KPZ statistics.
- Checked: 10 checks. Off-lattice front speed 0.500 against the published 0.5139 (our runs stop at t 115, the paper's at 2000); strip roughness exponent 0.317 against KPZ 1/3. Found: a single run's width is too noisy to fit, and strips narrower than about 1000 saturate within the fit window (beta 0.19-0.28 at L 256); saturated widths on tiny strips give alpha 0.37, not 1/2; a 30000-cell square-lattice cluster shows no lattice bias beyond run-to-run scatter.
- Coverage: new row "Eden growth".

## 2026-12-23: pulse-coupled oscillators
- Added: `skills/generative-algorithms/examples/pulse_coupled.py` (Mirollo-Strogatz fireflies, event-driven with avalanches and absorption; flash raster, group counts for three curvatures, the two-firefly maps, a firefly field); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Mirollo and Strogatz (1990).
- Checked: 10 checks. The paper's affine maps reproduced exactly (R' = e^(2 b eps)); 30 of 30 random starts of 100 flies ended in one flash. Found: with a fixed pulse per flash every fly fires in the first avalanche at N 100, so pulses are scaled by 1/(N-1); a linear rise keeps a pair apart forever and a concave-up rise drives it to the antiphase point; sync time falls about 5x from eps 0.02 to 0.1.
- Coverage: new row "Pulse-coupled oscillators".

## 2026-12-22: Kuramoto synchronisation
- Added: `skills/generative-algorithms/examples/kuramoto.py` (all-to-all Kuramoto via the order parameter, RK4, Lorentzian and Gaussian frequencies, a firefly flash raster, a 96x96 neighbour-coupled lattice); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Strogatz, "From Kuramoto to Crawford" (2000).
- Checked: 10 checks. r = sqrt(1 - K_c/K) reproduced within 0.001 for K from 1.25 to 4 with 4000 oscillators; the locked fraction 0.8710 vs 0.8712 predicted. Found: random Lorentzian draws contain huge frequencies that wreck the step size, quantile sampling avoids that; below K_c r never reaches 0 (0.017 even at N 8000); a lattice with neighbour coupling is locally smooth (0.987) but globally incoherent (0.14).
- Coverage: new row "Kuramoto synchronisation".

## 2026-12-22: Doo-Sabin subdivision
- Added: `skills/generative-algorithms/examples/doo_sabin.py` (Doo-Sabin on closed meshes with any face sizes: F-, E- and V-faces, six shaded cages and a shrink plot); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Sequin's CS284 notes (weights and eigenvalues); Dodgson's Cambridge notes (9:3:3:1 as tensor Chaikin).
- Checked: 10 checks. A quad torus gives exactly the tensor-Chaikin points (3e-16); the face map has eigenvalues 1, 1/2, 1/2, 1/4... for every n from 3 to 10. Found: the cos weight formula as printed sums to 3/4 per face unless the own corner gets (n+5)/(4n); non-quad faces never disappear and shrink by exactly 1/2 per step; Doo-Sabin shrinks a cube far less than Loop or Catmull-Clark (radius 1.00-1.16 from corners at 1.73).
- Coverage: new row "Doo-Sabin subdivision surfaces".

## 2026-12-22: shallow water equations
- Added: `skills/physics-simulation/examples/shallow_water.py` (1D/2D finite volumes, HLL flux, hydrostatic reconstruction, MUSCL + RK2, dam breaks and a 2D flood over a sloped bed with an island); SKILL.md pattern, gotcha and verification notes; verify loop.
- Sources: SWASHES (Delestre et al.), analytic dam-break and lake-at-rest solutions.
- Checked: 10 checks. Ritter L1 error 0.23% at 800 cells; Stoker middle depth matched to 4 digits (our root of the jump conditions); lake at rest stays at 1e-15 m/s. Found: a plain centred slope term sets a still lake moving at 0.04 m/s; the wet edge on a dry bed trails the exact front by 11-13% of the run-out even on fine grids; x-then-y sweeps leave a 0.75% diagonal asymmetry in a round drop.
- Coverage: new row "Shallow water equations".

## 2026-12-22: Loop subdivision
- Added: `skills/generative-algorithms/examples/loop_subdivision.py` (Loop subdivision of closed triangle meshes, limit points, 1-ring eigen-analysis, six shaded meshes and an eigenvalue plot); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Floater's "Surface subdivision" notes; Funkhouser's COS 526 slides; a Loop lecture page; Wikipedia and Schaefer's tutorial for the smoothness claims.
- Checked: 10 checks. The valence-6 rules equal the quartic box-spline mask; 1-ring eigenvalues match the formulas to 1e-15 and Loop's beta makes 5/8 - n beta exactly the square of the subdominant eigenvalue. Found: a vertex converges at 5/8 - n beta, not at the subdominant rate (the ring tightens at that rate instead); one lecture page's 5/16 for Warren's n = 3 weight would break C1; Loop shrinks small cages a lot (tetrahedron to radius 0.15-0.20).
- Coverage: new row "Loop subdivision surfaces".

## 2026-12-22: falling sand
- Added: `skills/generative-algorithms/examples/falling_sand.py` (sequential powder-game CA with sand, water, oil and walls; Margolus 2x2 block CA in numpy; funnel scene render); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: P. Vigier's falling-sand death-animation post; 80 Level's article on Noita's simulation.
- Checked: 10 checks. Grains conserved, poured piles at 0.93 (sequential) and 1.00 (Margolus) cells per cell, sand settles under water under oil. Found: scanning rows always left to right pushes a collapsing sand block 5.1 cells right, and liquids that always try left first drift 9-16 cells left even with alternating rows; liquids never come to rest under the sideways rule; a Margolus clump falls as every-other-row stripes.
- Coverage: new row "Falling sand".

## 2026-12-22: diamond-square terrain
- Added: `skills/generative-algorithms/examples/diamond_square.py` (1D midpoint displacement, diamond-square and Miller's square-square on a torus, FFT spectral fBm as reference, hillshaded renders, spectra); SKILL.md map row, gotcha and verification notes; verify job.
- Sources: Fournier, Fussell and Carpenter 1982 (CACM); Miller 1986 (SIGGRAPH).
- Checked: 10 checks. With the first offset scaled by sqrt(1 - 2^(2H-2)), endpoint/midpoint pairs follow lag^(2H) within 3.6%; spectrum slopes -2.54 / -3.52 against -2.6 / -3.6. Found: the creases Miller describes are measurable (second differences 9.1x higher on the coarse grid lines with no noise, still 1.18x with full noise, square-square 1.00); lag-2 pairs straddling a coarser boundary differ by 13-25% unless H = 0.5; the last level's white noise flattens the top octave (-1.7 instead of -3.6).
- Coverage: new row "Fractal terrain by subdivision".

## 2026-12-22: ripple tank (2D wave equation)
- Added: `skills/physics-simulation/examples/ripple_tank.py` (staggered leapfrog with walls, sponge edges and variable wave speed; double slit, slow-disc lens, point source, screen intensity); SKILL.md pattern, gotcha and verification notes; verify loop.
- Sources: Strang, MIT 18.086 notes "5.3 The Wave Equation and Staggered Leapfrog".
- Checked: 10 checks. Box modes match the discrete dispersion to 3e-14; the 2D limit r <= 1/sqrt(2) holds (0.70 stays bounded, 0.72 reaches 1e94); r = 1 is exact in 1D; double-slit maxima land within 0.005 of m lambda/d. Found: r = 1/sqrt(2) itself is only marginal (linear growth), so 0.7 is the safe choice; a 40-cell sponge still reflects 4.3% (-26 dB), 80 cells 0.5%; at 5 cells per wavelength waves run 12% slower along an axis than diagonally.
- Coverage: new row "Ripple tank".

## 2026-12-22: Markov-chain melodies
- Added: `skills/sound-and-livecoding/examples/markov_melody.py` (orders 0-5 learned from two public-domain tunes, separate pitch and rhythm chains, back-off at dead ends, minimal MIDI writer/reader, piano rolls); SKILL.md pattern, gotcha and verification notes; verify step 27.
- Sources: MIT 21M.380 lecture notes "Probability and Markov Chains" (2010).
- Checked: 10 checks. The lecture's AUma counts 6/6/3/2/2 reproduced; generated transitions converge to the matrix (0.0045 over 200k steps); the share of copied 6-note runs rises 0.003 -> 0.95 from order 0 to 5. Found: at orders 3-4 every one of 50 runs ended stuck in Frere Jacques's closing "60 55 60" loop, while order 5 hit dead ends, backed off and escaped.
- Coverage: new row "Markov-chain melody generation".

## 2026-12-22: wavetable oscillators
- Added: `skills/sound-and-livecoding/examples/wavetable.py` (1-, 2- and 4-point table lookup with guard points, band-limited saw tables, octave mipmaps with crossfade, table morphing, sweep spectrograms); SKILL.md pattern, gotcha and verification notes; verify step 26.
- Sources: Puckette, Theory and Techniques of Electronic Music, section "Interpolation". (Force-directed edge bundling was tried first and dropped this run: the original paper could not be read here.)
- Checked: 10 checks. Error per doubling -6.01 / -12.04 / -24.08 dB as the book says, 4-point at 128 points -143.2 dB vs the book's -144.7, guard points exact. Found: a single full-band table aliases at -11 to -21 dB on high notes, and octave mipmaps bring that to -68 to -80 dB; switching tables without a crossfade jumps the brightness by 2.6 kHz.
- Coverage: new row "Wavetable oscillators".

## 2026-12-22: Catmull-Clark subdivision surfaces
- Added: `skills/generative-algorithms/examples/catmull_clark.py` (one subdivision step on any closed polygon mesh, cube, prism, torus grid and a ring of 8 cubes, matplotlib render of levels); algorithm-map row, gotcha and verification notes; verify job.
- Sources: K. Joy's Catmull-Clark notes (citing the 1978 paper), Wikipedia for the vertex weights.
- Checked: 10 checks. On an all-valence-4 torus grid one step equals tensor-product cubic B-spline refinement to 4e-16, a regular vertex converges to the (1,4,1)/6 limit point at exactly 1/4 per step, the extraordinary count stays at 8 after step 1 on a prism, and all 48 cube symmetries survive. Found: the cube shrinks to about half its corner radius (0.85-0.87 vs 1.73) after 3 steps.
- Coverage: new row "Catmull-Clark subdivision surfaces".

## 2026-12-22: Voronoi treemaps
- Added: `skills/data-art/examples/voronoi_treemap.py` (power diagram by half-plane clipping, centroid and radius iterations, two-level treemap of a made-up weekly time budget in a circle); examples table row, gotcha and verification notes (the verify script picks it up automatically).
- Sources: Nocaj and Brandes 2012 (EuroVis paper PDF).
- Checked: 10 checks. Cells match the argmin of power distance on 31k samples, areas partition the disc exactly, and leaf areas land within 0.19% median of their values. Found: the radius update as we read it from the paper stalls at 2.1% misplaced area on a 1..49 range; dropping the border cap diverges; a square-root damped update converges to 0.1%.
- Coverage: new row "Voronoi treemaps".

## 2026-12-22: Poisson image editing
- Added: `skills/computer-vision-input/examples/poisson_editing.py` (matrix-free conjugate gradients for the discrete Poisson system, seamless cloning, mixed gradients, seamless tiling, procedural test images); SKILL.md pattern, gotcha and verification notes; verify step 9g.
- Sources: Perez, Gangnet and Blake 2003 (SIGGRAPH paper PDF).
- Checked: 10 checks. CG agrees with a dense solve to 3e-16; the outline jump falls from 0.283 to 0.031; adding any harmonic function to the source changes nothing (2e-15); mixed gradients keep 99% of the wall's mortar contrast under ink vs 1% for plain cloning. Found: cloning shifts the source's colours toward the surroundings (a yellow emblem came out pink), so masks should hug the object.
- Coverage: new row "Poisson image editing".

## 2026-12-22: seashell pigment patterns
- Added: `skills/generative-algorithms/examples/seashell_patterns.py` (1D activator-substrate system drawn as edge x time: synchronous lines across, a pacemaker tent of oblique lines, colliding wave trains, stationary lines along); algorithm-map row, gotcha and verification notes; verify job.
- Sources: Max Planck page and Botany online essay on Meinhardt's shell models, Plath et al. 1997 (collision patterns), Gierer and Meinhardt 1972 eq. 11.
- Checked: 10 checks. Hopf point sigma 0.985 and its period 6.35 (measured 6.39 just below), relaxation period converged in dt, a pacemaker's entrained zone grows at 8.6 cells per 100 time units (R^2 0.999), 36 stationary peaks vs 34.3 predicted. Found: random starting phases stay unsynchronised even with strong diffusion, so lines across need the edge to start in step.
- Coverage: new row "Seashell pigment patterns".

## 2026-12-22: Gierer-Meinhardt activator-inhibitor patterns
- Added: `skills/generative-algorithms/examples/gierer_meinhardt.py` (activator-inhibitor with optional saturation, IMEX Fourier stepping, uniform state and Jacobian, Turing threshold and fastest mode, spots, stripes and a saturation sweep); algorithm-map row, gotcha and verification notes; verify job.
- Sources: Gierer and Meinhardt 1972 (Kybernetik scan), Meinhardt 2012 (Interface Focus).
- Checked: 10 checks. Measured growth rates equal the top eigenvalue of J - k^2 D to 0.001; noise dies below and grows above both the computed Dh threshold (11.86) and saturation threshold (kappa 0.0695); spots at kappa 0, stripes at 0.05. Found: the stripe window is narrow (patterns vanish past kappa 0.07), and spots peak near 8 while stripes peak near 3, so a shared linear colour scale hides the stripes.
- Coverage: new row "Gierer-Meinhardt activator-inhibitor".

## 2026-12-22: pattern formation (Swift-Hohenberg)
- Added: `skills/physics-simulation/examples/swift_hohenberg.py` (pseudospectral Swift-Hohenberg with an exact linear part and ETD1, Lyapunov functional, hexagon-fitting periodic box, labyrinth, spots, bistable pair and a stripes-to-hexagons sweep); physics-simulation SKILL.md row, gotcha and verification notes; verify loop.
- Sources: Gomila, Colet, San Miguel, Oppo (arXiv:cond-mat/0306535), M. C. Cross's pattern demo pages.
- Checked: 10 checks. Growth rates exact to 1e-6, stripe and hexagon amplitudes match the amplitude equations (within 1.1%), stripes and hexagons coexist at eps 0.25, hexagons persist slightly below onset. Found: carrying the rfft2 half-spectrum between steps overflows in growing modes while re-transforming each step is steady; the stripe threshold is 0.62 x the leading-order 4 g2^2/3 at g2 0.3 and 0.96 x at g2 0.075.
- Coverage: new row "Pattern formation (Swift-Hohenberg)".

## 2026-12-22: phase separation (Cahn-Hilliard)
- Added: `skills/physics-simulation/examples/cahn_hilliard.py` (scaled constant-mobility Cahn-Hilliard, stabilised semi-implicit Fourier step, energy and structure-factor length, labyrinth and droplet renders); physics-simulation SKILL.md row, gotcha and verification notes; verify loop.
- Sources: Zhu, Chen, Shen and Tikare 1999 (Phys. Rev. E PDF), Li, Qiao and Tang (arXiv:1410.7541).
- Checked: 10 checks. Linear growth rates within 0.7% of k^2(2 - kappa k^2), interface = sqrt(2) tanh(x/sqrt(kappa)) to 4e-6, mass kept to 4e-17, energy never rises. Found: a plain log-log fit of the domain size gives 0.27 rather than 1/3 while L^3 is linear in t (R^2 0.9994), so fit with an offset; dt = 5 blows up without the stabiliser and a stabilised dt = 4 runs 7% behind dt = 1; a mixture at 0.9 (outside the spinodal) stays mixed.
- Coverage: new row "Phase separation (Cahn-Hilliard)".

## 2026-12-21: spiral waves in excitable media (Barkley model)
- Added: `skills/physics-simulation/examples/barkley.py` (five-point Laplacian with no-flux walls, semi-implicit reaction step, delta trick, broken-wave spiral start, phase-singularity tip finder, three-frame render); physics-simulation SKILL.md row, gotcha and verification notes; verify loop.
- Sources: Barkley 1991 (Physica D paper PDF).
- Checked: 10 checks. One spiral tip, rotation period 2.344 with 0.44% spread, delta trick skips 74% of points as the paper reports (over 70%). Found: explicit Euler on the reaction blows up at the paper's N = 241 (dt/eps 1.11) while a semi-implicit step is stable; fronts run 2.9% under the Nagumo formula; on a coarse grid our diagonal fronts ran ahead, the opposite of the paper's remark.
- Coverage: new row "Excitable media and spiral waves".

## 2026-12-21: multi-scale Turing patterns
- Added: `skills/generative-algorithms/examples/multiscale_turing.py` (disc activator/inhibitor averages by FFT, least-variation scale selection, renormalisation, cyclic n-fold symmetry, colour drifting toward the winning scale); algorithm-map row, gotcha and verification notes; verify step.
- Sources: McCabe's Bridges 2010 paper, Ricky Reusser's notebook (prose).
- Checked: 10 checks. One scale gives a wavelength of about 3 activator radii (9.1 px at r = 3, 18.3 at r = 6); with three scales each wins 27-38% of pixels and fine-band power rises from 0.3% to 8.8%; 4-fold symmetry correlates 0.9985 with its turn, 5-fold 0.97. The paper gives no parameters, so the radii and amounts are our own.
- Coverage: new row "Multi-scale Turing patterns".

## 2026-12-21: Markus-Lyapunov fractals
- Added: `skills/generative-algorithms/examples/lyapunov_fractal.py` (forced logistic map, exponent with a clamped log, Markus-style gold/blue colouring, three panels); algorithm-map row, gotcha and verification notes; verify step.
- Sources: Wikipedia's Lyapunov fractal page, Tiago de Oliveira 2009.
- Checked: 10 checks. The fixed-point branch matches ln|2 - r| to 1e-13 and swapping A and B mirrors the image bit for bit. Found: starting at x0 = 0.5 with r = 4 exactly lands on the repelling fixed point and reports ln 4 instead of ln 2; rotating AABAB to ABAAB flips 1.8% of pixels.
- Coverage: new row "Markus-Lyapunov fractals".

## 2026-12-21: Buddhabrot and Nebulabrot
- Added: `skills/generative-algorithms/examples/buddhabrot.py` (random c with exact cardioid and period-2 bulb rejection, orbit hit histograms for three limits in one pass, median-floored tone map, Nebulabrot RGB, 90-degree turn); algorithm-map row, gotcha and verification notes; verify step.
- Sources: Melinda Green's Buddhabrot technique page, Robert Munafo's Mu-Ency entry.
- Checked: 10 checks. Bulb rejection skips 13.5% of samples with a bit-identical picture; channels nested per pixel; the limit changes the tone-mapped image by 0.18 on average while it moves 0.18% of Mandelbrot pixels; mirror error 0.50 -> 0.26 at 4x samples; grid sampling L1 0.31 vs random 0.37. Green's 50000-step limits untested (scaled to 20/200/2000).
- Coverage: new row "Buddhabrot and Nebulabrot".

## 2026-12-21: image quilting (texture synthesis and transfer)
- Added: `skills/generative-algorithms/examples/image_quilting.py` (procedural pebble sample, raster block placement with B/6 overlap, tolerance pick, minimum error boundary cut, FFT window errors, texture transfer over 3 passes); algorithm-map row, gotcha and verification notes; verify step.
- Sources: Efros and Freeman 2001 (the SIGGRAPH paper PDF).
- Checked: 10 checks. Boundary jump ratio 1.15 for the quilt against 3.92 without the cut and 17.9 for random blocks; transfer correlation with the target rises 0.75, 0.76, 0.77 over three passes. Found: FFT correlation cuts a 2-minute direct search to about a second with identical picks; normalising the target's correspondence map is what lets the texture draw it (0.69 before, 0.77 after).
- Coverage: new row "Image quilting".

## 2026-12-21: coherent line drawing (ETF + FDoG)
- Added: `skills/computer-vision-input/examples/fdog.py` (edge tangent flow with the paper's three weights and sign term, flow-based DoG with streamline integration, iterated FDoG, isotropic DoG for comparison); computer-vision-input SKILL.md paragraph, gotcha and verification notes; verify step 9f; glsl-shaders XDoG note points here.
- Sources: Kang, Lee and Chui 2007 (the NPAR paper PDF).
- Checked: 10 checks on synthetic discs. ETF angle error 20.2 -> 5.3 deg; specks 23 vs 2383 for isotropic DoG at noise 0.03. Found by running: the tanh threshold needs 8-bit intensities (nothing is drawn on 0..1 data), bilinear sampling of the flow lets t and -t cancel (110 specks vs 23 with nearest), and on a weak edge FDoG finds no more of it than DoG, only cleaner. GPU and video untested.
- Coverage: new row "Coherent line drawing".

## 2026-12-21: line integral convolution (LIC)
- Added: `skills/data-art/examples/lic.py` (cell-edge streamline stepping, forward and backward to length L, box and phase-animated Hanning ripple kernels with a closed-form segment integral, 3-degree parallel rule); data-art SKILL.md row, gotcha and verification notes.
- Sources: Cabral and Leedom 1993 (the SIGGRAPH paper PDF).
- Checked: 10 checks. Output variance 0.00400 against 0.00403 predicted from the per-pixel weights; LIC(-V) and LIC(3.7V) equal LIC(V); streaks follow the vortex field within a 4.1 deg median. Found: on raw white noise the streaks lean toward the pixel grid by up to 14.4 deg (1.4 deg after a 1.5 px blur of the noise), which is the paper's aliasing warning made measurable. GPU and fast LIC untested.
- Coverage: new row "Line integral convolution (LIC)".

## 2026-12-21: Lottie animation files
- Added: `skills/web-motion-ui/examples/lottie/lottie_check.py` (builds a six-layer Lottie by hand, plays it with rlottie, checks every frame against its own reading of the spec) and `cc-lottie.json`; Lottie section, gotchas and verification notes in the web-motion-ui SKILL.md; verify.sh step (SKIPPED without rlottie-python).
- Sources: Lottie 1.0 spec (properties page and single page), lottie-docs concepts page.
- Checked: 9 checks with rlottie-python 1.3.8. Easing within 0.019 px of our cubic-bezier solver, rotation within 0.002 deg, trim slope within 0.44%, scale area within 0.43%. Found: rlottie counts `op` as a frame (61 for 0..60), opacity lands about 2.5/255 low, and spatial tangents are followed at nearly constant speed (1.9 px from arc length vs 21 px from the raw parameter). Browser players (lottie-web, dotLottie) untested.
- Coverage: new row "Lottie".

## 2026-12-21: MSDF text (multi-channel signed distance fields)
- Added: `skills/typography-and-textmode/examples/msdf_text.py` (TrueType outline to quadratic segments, corner detection and edge colouring, per-channel pseudo-distance, error correction against a plain SDF, bilinear sampling + median + screen-pixel-range anti-aliasing in numpy); section 12 of `references/techniques.md`; SKILL.md row, gotchas and verification notes.
- Sources: Chlumsky/msdfgen README.
- Checked: 10 checks. Corners: worst convex gap 0.152 texel against 0.486 for an SDF of the same size; near corners 166 vs 793 wrong pixels at 8x; 9 of 16 concave corners within 0.2 texel (SDF 0). Corners closer than 1.5 texels (tiny flats at notch tips) are not resolvable by either. Without error correction 37 probes sat on the wrong side 0.3 to 0.7 texel into the ink at T-junctions; after it, 0, with 11 texels flattened. The GPU shader itself is untested (no browser).
- Coverage: new row "MSDF text".

## 2026-12-21: 3D Gaussian splatting (rendering)
- Added: `skills/web-3d-engines-and-dcc/examples/gaussian_splats/splats.py` (EWA projection, depth-sorted front-to-back compositing with the 1/255 cut and early stop, optional 0.3 px^2 dilation, PLY read/write with the trainers' logit/log/f_dc conventions, a procedural knot-over-disc scene; 10-check selftest), `references/gaussian-splatting.md`, a gotcha, verify.sh step and the two-view gallery render.
- Sources: Kerbl et al. 2023 (ar5iv), PlayCanvas's splat PLY page, a Rust loader's notes on stored forms.
- Checked: projection exact for an isotropic splat and within 0.0% of a Monte Carlo projection far away, but 17.8% off for a big splat close to the camera; compositing order matters exactly as expected; a faint splat's alpha integral matches the closed form once the 1/255 cut is counted (it removes 1/(255 o) of the mass, 7.8% at opacity 0.05). Surprise: without a small dilation a sub-pixel splat vanishes entirely.
- Coverage: new row "3D Gaussian splatting".

## 2026-12-21: Rutt-Etra scan lines and squiggle spirals for plotters
- Added: `skills/plotter-svg/examples/image_lines.py` (`--mode rutt` scan lines lifted by brightness with horizon hidden-line removal; `--mode spiral` one Archimedean squiggle spiral with tone-calibrated amplitude; 9-check selftest), a section in `references/techniques.md`, two gallery SVG/PNGs, verify.sh jobs.
- Sources: the Vasulkas' archive on the Rutt/Etra scan processor, Wikipedia's entry, DrawingBotV3's path-finder docs.
- Checked: horizon visibility matches brute force on all 13640 points, cuts end on the occluding outline, no crossings remain; the spiral keeps its pitch and clearance; ink per area is linear in darkness only after inverting the sine's arc-length curve (R^2 1.0000 vs 0.975).
- Coverage: new row "Image to plotter lines".

## 2026-12-21: mathematical paper marbling
- Added: `skills/generative-algorithms/examples/marbling.py` (drops, straight and circular tines, vortex; raster renderer that pulls pixels back through exact inverses, vector renderer with adaptive subdivision and SVG; 9-check selftest), a row in the SKILL table, a gotcha, verify.sh render and selftest, the gallery pattern.
- Sources: Aubrey Jaffer's "Dropping Paint" and "Mathematics" marbling pages.
- Checked: every map inverts to 1e-12 and has Jacobian determinant 1; concentric drops land exactly at sqrt(k) r; 40 overlapping drops plus tines keep each drop's pi r^2 of paint to 0.26%; vector and raster renders agree except on boundaries and sub-pixel filaments. Surprise: combing stretched an outline 2.2x while its area stayed exact, so fixed vertex counts fail long before area does.
- Coverage: new row "Paper marbling".

## 2026-12-21: seam carving
- Added: `skills/computer-vision-input/examples/seam_carving.py` (backward and forward energy, carve, enlarge, object removal with masks, 10-check selftest, panel render), `references/seam-carving.md`, a gotcha, verify.sh step 9e and the gallery panel of the path-traced room.
- Sources: Avidan and Shamir 2007; Rubinstein, Shamir and Avidan 2008 (MERL report).
- Checked: the DP seam is the brute-force optimum; the forward cost is exactly the energy of the new neighbour pairs; carving keeps discs round where scaling squashes them to 0.74; forward energy keeps thin lines whole (4 pieces vs 5). Surprises: taken literally, the new-edge cost is 0 on the edge columns, which turns carving into cropping; and forward energy has nothing to protect inside a flat-coloured object (a flat disc squashed to 0.79, the gallery's yellow ball shrinks), so a protect mask matters.
- Coverage: new row "Seam carving".

## 2026-12-21: XDoG line drawing
- Added: `skills/glsl-shaders/examples/xdog.frag` (MODE 0 isotropic XDoG, MODE 1 edge-aligned 1D DoG smoothed along the tangent; COLOR and SPLIT options), `scripts/check_xdog.py` (7 checks), an XDoG section in `references/image-filters.md`, a gotcha, verify.sh steps and a gallery picture made by chaining the Kuwahara example into XDoG.
- Source: Winnemoeller, Kyprianidis, Olsen 2012 (the XDoG compendium).
- Checked: GPU = NumPy; flat fields and a ramp land exactly where the closed forms say (the DoG of constants and linear ramps is 0); line width doubles with sigma; the edge-aligned mode removes the specks that noise leaves around an edge. Surprise: as with Kuwahara, the paper's thresholds are in 0..100 Lab units, and the sharpening turns render noise into a hatching-like texture unless the picture is abstracted first.
- Coverage: new row "XDoG line drawing".

## 2026-12-21: Kuwahara filters (painterly smoothing)
- Added: `skills/glsl-shaders/examples/kuwahara.frag` (MODE 0 classic, 1 generalized with polynomial sectors, 2 anisotropic with a structure tensor; SPLIT views), `render.mjs --image` (a picture as iChannel0, NEAREST, bit-exact), `scripts/check_kuwahara.py` (8 checks against a NumPy reference and measured properties), `references/image-filters.md`, a gotcha, verify.sh steps, the before/after gallery picture. `hlsl_roundtrip.py` now skips texture-reading examples, which the porter refuses.
- Sources: Kyprianidis, Kang, Doellner 2009 and Kyprianidis, Semmo, Kang, Doellner 2010 (papers on umsl.edu).
- Checked: edges stay at 0.8 px while noise drops 7x; the classic filter keeps exactly 7/49 of a 1-px line; the anisotropic ellipse keeps stripes (98% vs 83%). Surprise: the papers' 1/(1+s)^q assumes 0..255 pixels; with 0..1 colours q = 8 hardly selects.
- Coverage: new row "Kuwahara filters".

## 2026-12-21: progressive accumulation in three.js
- Added: `skills/threejs/examples/progressive-accumulation.html` (own small path tracer, one sample per frame folded into a running mean in float ping-pong targets, reset on view change), `scripts/check_accum.mjs` (7 checks), a section in `references/render-targets-gpgpu.md`, a gotcha, verify.sh steps and the 1024-spp gallery still.
- Sources: three-gpu-pathtracer's README (API only), a progressive path tracer write-up on gamedev.net.
- Checked: running mean = arithmetic mean; error halves per 4x samples; the same seed every frame never converges; reset vs 32/33 ghost. Surprise: an 8-bit running mean does not just freeze, it drifts brighter (+0.34 after 1024 spp) because dark samples stop counting before bright ones; a CPU model shows fp16 doing the same past ~2500 samples, so the reference's old advice "HalfFloat for anything accumulated" now carries that exception.
- Coverage: new row "Progressive accumulation".

## 2026-12-21: pYIN (probabilistic YIN with an HMM)
- Added: `skills/audio-reactive/examples/pitch_pyin.py` (Beta threshold priors, candidate probabilities, 960-state voiced/unvoiced HMM, Viterbi; a render with pitch lines and voicing strips; 8 checks), verify.sh step 10, a gotcha on voicing flicker.
- Sources: Mauch and Dixon, "pYIN" (ICASSP 2014); Essentia's PitchYinProbabilistic reference page.
- Checked: Viterbi = brute force; pitch errors about 1% for both YIN and pYIN on a synthetic melody; voicing switches 6-7 for pYIN vs 15-27 for thresholded YIN against 7 true changes; the mean-0.10 prior voices 0% of a melody at 10 dB SNR, mean 0.20 84%. pYIN did not reduce pitch errors here: our YIN fallback had already removed most of them.
- Coverage: new row "Pitch tracking with an HMM".

## 2026-12-21: three.js MarchingCubes (metaballs)
- Added: `skills/threejs/examples/marching-metaballs.html` (9 coloured balls melting into a floor, rebuilt every frame), `scripts/check_marching.mjs` (6 checks in plain Node, a verify.sh step), a gotcha, a section in `references/geometry-instancing-points.md`.
- Sources: three 0.162.0 `MarchingCubes.js` (read locally), the three.js docs page for MarchingCubes, a three.js forum thread on its limits.
- Checked: one ball matches the sphere of radius 2 sqrt(s / (subtract + isolation)), volume -0.01% at resolution 96, closed with chi 2; normals within 0.38 deg; default maxPolyCount keeps 10000 of 31208 triangles with only a warning; a missed reset gives x2.354 volume (2.353 predicted); two balls fuse at the predicted distance. Planes add no vertex colour, so the floor rendered black until the palette got a grey base.
- Coverage: row "three.js" updated.

## 2026-12-21: dual contouring (sharp edges and corners)
- Added: `skills/generative-algorithms/examples/dual_contouring.py` (QEF vertices on surface-nets faces, batched SVD with 0.1 truncation, bisection for the crossings, box/sphere/cylinder SDFs and CSG; a three-way render on one CSG part; `--selftest` 7 checks), `dual_faces()` split out of `isosurface_mesh.py`, verify.sh row and step, a Pick-the-job row, notes in `references/noise-and-fields.md`.
- Sources: Ju, Losasso, Schaefer, Warren, "Dual Contouring of Hermite Data" (2002); Boris the Brave, "Dual Contouring Tutorial".
- Checked: axis-aligned box corners to 3e-8 cells and exact volume (surface nets 0.83, tetrahedra 0.65 cells off); rotated box 4 of 8 corners, 3 lost in cells with no sign change; CSG 99th-percentile distance 0.031 vs 0.210 cells; without truncation vertices fly 29000 cells. Interpolated crossings first missed corners by up to 0.6 cells.
- Coverage: new row "Dual contouring".

## 2026-12-21: 3D isosurface meshes (marching tetrahedra, surface nets)
- Added: `skills/generative-algorithms/examples/isosurface_mesh.py` (both methods vectorised in NumPy, welded and oriented meshes, OBJ export, painter's-algorithm render of metaballs, a gyroid sheet and two fused tori; `--selftest` 10 checks), verify.sh row and step, a Pick-the-job row, a section in `references/noise-and-fields.md`.
- Sources: Paul Bourke, "Polygonising a scalar field"; Mikola Lysenko (0fps), "Smooth voxel terrain (part 2)".
- Checked: plane exact to 1.5e-16; spheres closed with chi 2; area and volume errors fall 4.0x per halving, surface nets about 2.3x the error with 3.0x fewer triangles; torus chi 0, fused tori -2; white noise: tetrahedra manifold, surface nets 2176 non-manifold edges; 97^3 gyroid in 0.9 s.
- Coverage: new row "3D isosurface meshing".

## 2026-12-21: glass in the path tracer
- Added: material 2 (glass) in `skills/glsl-shaders/examples/path-tracer.frag`: exact dielectric Fresnel, Snell refraction, total internal reflection, Beer-Lambert absorption (`GLASS_SIGMA_R/G/B`, a light teal by default); a glass sphere in the room; MODE 4 (glass furnace) and MODE 5 (head-on slab); 3 more checks in `scripts/check_path_tracer.py` (13 in all).
- Sources: pbrt 4th edition, "Specular Reflection and Transmission".
- Checked: glass furnace exactly 1 in all 40000 pixels for a sphere and a cube; slab 0.9228 vs 0.9231 (IOR 1.5), 0.7097 vs 0.7101 (2.4), 0.5590 vs 0.5593 with sigma 0.5. Found on the way: without normalising the sphere normal and reflected directions, 68 rim pixels lost light (354 with GLSL `refract()` too); a float32 replay in NumPy showed grazing rays trapped inside after many reflections.
- Coverage: row "Path tracing" updated.

## 2026-12-21: light sampling and multiple importance sampling in the path tracer
- Added: `LIGHT_SAMPLING` 0 / 1 / 2 in `skills/glsl-shaders/examples/path-tracer.frag` (BSDF only, next event estimation only, both with power-heuristic MIS, now the default), a MODE 3 test scene (white floor under a rectangle, orthographic top view), 3 more checks in `scripts/check_path_tracer.py` (10 in all), a section in `references/path-tracing.md`.
- Sources: pbrt 4th edition, "A Better Path Tracer" and "Improving Efficiency".
- Checked: small panel vs the closed-form form factor, RMS 13.8 / 2.1 / 2.0 levels, all unbiased; big panel 0.1 above the floor, RMS 2.1 / 175 / 8.9; room at 32 samples RMS 17.07 / 4.24 / 4.23. A sign error in the light's cosine first made light sampling return black and MIS fall back to BSDF sampling; the closed-form check caught it. `glsl-to-hlsl.mjs` doesn't rewrite `vec2(...)` inside `#define` bodies, so the light is now declared as `const` values.
- Coverage: row "Path tracing" updated.

## 2026-12-21: Monte Carlo path tracing in GLSL
- Added: `skills/glsl-shaders/examples/path-tracer.frag` (Cornell-style room, ceiling light, diffuse and mirror spheres, cosine-weighted bounces, Russian roulette, Wichmann-Hill random numbers, test modes behind #defines), `scripts/check_path_tracer.py` (7 checks) as a verify.sh step, `references/path-tracing.md`.
- Sources: pbrt 4th edition, "Path Tracing" section; Ray Tracing in One Weekend (Lambertian scatter, shadow acne, gamma).
- Checked: furnace 0.804 vs 0.8 with zero spread; uniform hemisphere noise 11.6 vs predicted 11.8 levels; no epsilon and no offset makes the sphere 60% darker; closed emitting sphere matches E(1-a^4)/(1-a) and, with roulette, E/(1-a) = 1.0006 vs 1.0000; error falls 1.99x and 1.98x per 4x samples. A `sin()` seed at 1e5 broke the convergence check before the switch to Wichmann-Hill.
- Coverage: new row "Path tracing".

## 2026-12-20: contour (silhouette) outlines for 3D plotter scenes
- Added: `mesh_contours` and `interp_contours` in `skills/plotter-svg/examples/hidden_lines_3d.py`; the scene now outlines the sphere and torus; `--selftest` 6 -> 8 checks; SKILL.md gotcha, techniques.md note.
- Sources: Benard and Hertzmann, "Line Drawings from 3D Models: A Tutorial" (ar5iv).
- Checked: on a 36 x 18 sphere the mesh contour is up to 0.098 R off the true contour generator, the interpolated one 0.0021 R; both within 0.75% of the apparent circle on the page. Ray-test visibility: mesh contour 100%, interpolated 56% (59% with eps 1e-2), 100% after a 0.005 R push along the normal. Scene: 178 contour edges, 86% of samples visible, pen-up 9224 -> 847 mm.
- Coverage: row "3D scenes to plotter lines" updated.

## 2026-12-20: 3D scenes to plotter lines with hidden lines removed
- Added: `skills/plotter-svg/examples/hidden_lines_3d.py` (UV sphere, torus, striped box and gridded floor as meshes; perspective camera to mm; lines chopped into samples and kept when a ray to the eye hits nothing; vectorised Moeller-Trumbore with bounding-sphere culling; a depth-buffer rasteriser for comparison; `--selftest` 6 checks), verify.sh row and self-test step, a techniques.md note.
- Sources: Fogleman's ln README; a plotter artist's write-up on hiding lines with WebGL.
- Checked: ray/triangle = scalar reference; sphere 98.63% equal to the analytic front-facing test (all misses within |cos| < 0.051); floor behind a sphere 99.97% equal to analytic ray-sphere; eps = 0 loses 0.17%; depth buffer disagrees 25.5% / 20.5% / 2.5% / 0.8% / 6.7% at biases 0 / 1e-4 / 1e-3 / 1e-2 / 5e-2, matching the write-up's "not reliably"; scene SVG inside margins, pen-up 6798 -> 816 mm.
- Coverage: new row "3D scenes to plotter lines".

## 2026-12-20: three.js curves, tubes, fat lines and raycasting
- Added: `skills/threejs/examples/curves-lines.html` (seeded centripetal Catmull-Rom knot, TubeGeometry with vertex colours, six Line2 strands wound along the Frenet frames), `scripts/check_curves.mjs` (6 checks) with `scripts/tests/line-widths.html`, verify.sh step.
- Sources: three 0.162.0 / 0.187.0 npm sources (CatmullRomCurve3, Curve arc length and Frenet frames, TubeGeometry, LineMaterial / LineSegments2, LineBasicMaterial docs, setLineWidth calls).
- Checked: curves through every control point; bulge 2.25 uniform vs 2.034 centripetal vs 2.004 chordal; spacing 94% vs 0.91% (0.82% at 20000 divisions); tube radius 2e-7 and orthonormal frames; raycast 1 hit FrontSide, 2 hits at 9 and 11 DoubleSide; Line2 9 and 4 px exactly, tube 24 px; LineBasicMaterial 9 px here because three calls gl.lineWidth and headless-gl allows 1-255 (three documents 1 px for WebGL). r162 Line2 needs `material.resolution` set by hand; r187 sets it in onBeforeRender.
- Coverage: row "three.js".

## 2026-12-20: p5.js framebuffers, GPU simulation and filter shaders (headless)
- Added: `skills/p5js/examples/webgl/reaction-diffusion.js` (Gray-Scott with FLOAT framebuffer ping-pong and a palette shader), 3 more pixel checks in `scripts/check_webgl.py`; `render-webgl.mjs` now turns texture uploads whose source is the WEBGL canvas itself into read-back pixels (filter() samples the canvas as tex0) and flushes stdout before exit.
- Sources: the p5@2.4.0 npm package source (createFramebuffer, filter(), createFilterShader reference, base filter shader and webgl2Compatibility). Diffusion rates and feed/kill values are our choice.
- Checked: framebuffer and createGraphics textures read back exactly; GPU Gray-Scott = NumPy float32 to 3.4e-7 / 5.1e-7 after 100 / 200 steps, 8-bit framebuffers 0.286 off; createFilterShader invert 255 - c exact; built-in filter(INVERT) fails on WebGL 1 in p5 2.4 ('outColor' undeclared in the base filter shader); headless-gl has no depth textures. p5js verify passes.
- Coverage: row "p5.js" lists framebuffers and filters.

## 2026-12-20: p5.js WEBGL mode rendered headless
- Added: `skills/p5js/scripts/render-webgl.mjs` (jsdom + headless-gl under xvfb, typed arrays copied across realms, drawing buffer kept in step with canvas size), `scripts/check_webgl.py` (6 pixel checks), `examples/webgl/lit-forms.js` (seeded lit primitives, three lights, Phong materials, a `baseMaterialShader().modify()` vertex hook), p5js verify WEBGL section; `gl@8.1.6` added to the skill's package.json.
- Sources: the p5@2.4.0 npm package source (context creation, default camera, lighting.glsl constants, shader hook docs), the gl@8.1.6 npm package.
- Checked: WebGL 1 fallback; ortho rect exactly x 50..149, y 50..99 pure red, `get()` reads it; default perspective 1:1 at z = 0; Lambert sphere 0.73 x 255 n_z within 0.26 levels (p5's diffuseFactor); depth test; hook shifts the silhouette 40.00 px; same seed identical; frames differ. First attempt drew nothing: jsdom's typed arrays come from another realm and headless-gl's bufferData rejected them.
- Coverage: row "p5.js" now lists WEBGL mode.

## 2026-12-20: Harmony for visuals (chroma, key, chords)
- Added: `skills/audio-reactive/examples/chroma_key.py` (FMP-style pitch-band chromagram at 30 fps, Krumhansl-Schmuckler key finding with the Krumhansl-Kessler profiles, 24 triad templates, chroma colour as a circular mean on the circle of fifths, synthetic I-IV-V progressions in all keys, per-frame harmony CSV, a 4-panel picture), audio-reactive verify step 9.
- Sources: the FMP chromagram notebook, the AMADS key-profile docs and an Oswego course page (profile values cross-checked), Temperley's Bayesian key-finding paper, the Essentia Key reference.
- Checked: 10 checks (FMP's pitch-band example reproduced; sines 95.8%+ in their class; the course page's worked ranking reproduced to 3 decimals; C major's profile neighbours A minor 0.650, G and F 0.591; keys 71/72 sines and 69/72 harmonic tones, misses a fifth away, log compression 64 and 55/72; A minor chords 100%; triad colour resultant 0.644+ on fifths vs 0.173 chromatic; CSV; WAV; render).
- Coverage: new row "Harmony for visuals".

## 2026-12-20: Pitch tracking with YIN (audio-reactive)
- Added: `skills/audio-reactive/examples/pitch_yin.py` (FFT difference function, cumulative mean normalised difference, absolute threshold with the paper's fallback and ours, parabolic refinement on d, the paper's steps 1-4 side by side, voicing from d', a sung-like test melody, per-frame pitch CSV with pitch-class hue, a 4-panel picture with a pitch wheel), audio-reactive verify step 8.
- Sources: de Cheveigne and Kawahara, "YIN, a fundamental frequency estimator for speech and music" (JASA 2002).
- Checked: 10 checks (difference identity 5e-13; first dip picks T not 2T; worst error 16.3 cents integer lag, 0.42 on d', 0.134 on d; gross error ACF / difference / d' 22-34% at every SNR, threshold 0.1 0.0 / 0.0 / 14.5% across 25-40 / 15-25 / 5-15 dB with the paper's global-minimum fallback, 0.0 / 0.0 / 0.5% with the first dip within 0.1 of the minimum (our variant); missing fundamental 220.000 Hz; noise d' 0.93-1.00 vs voices under 0.02; melody at 30 fps 0.985 / 1.000 voicing, median 0.9 cents, 98.5% notes; CSV; WAV; render).
- Coverage: new row "Pitch tracking for visuals (YIN)".

## 2026-12-20: Antialiasing (PolyBLEP oscillators and ADAA waveshaping)
- Added: `skills/sound-and-livecoding/examples/antialiasing.py` (two-sample PolyBLEP saw and square, exact-bin alias measurement, hard-clip and tanh antiderivatives, first- and second-order ADAA with close-input fallbacks, ideal FFT oversampling for comparison, a 4-panel picture), verify step 25.
- Sources: Valimaki, Pekonen and Nam (JASA 2012), the Parker, Zavalishin and Le Bivic DAFx 2016 abstract, Jatin Chowdhury's CCRMA ADAA notebook.
- Checked: 11 checks (BLEP residual = integrated triangle minus step; PolyBLEP saw = continuous saw * triangle to 1e-11 with sinc^2 harmonics to 2e-16; aliases under 5 kHz 38-46 dB lower, only 8 dB near Nyquist; square even harmonics 0; antiderivatives by quadrature; ADAA as 2/3-tap averages with 0.5 sample lag; hard clip alias power -40.4 / -47.5 / -53.1 dB for plain / ADAA1 / ADAA2, ADAA1 + ideal 2x -70.2 beats ideal 4x -68.7; tanh -22.2 -> -29.4 dB; WAV; render). The after-jump residual as we read it in the paper's extracted text (d^2/2 + d - 1/2) is 1 at d = 1, so we use -(1 - d)^2/2; the x[n] = x[n-2] ADAA2 fallback is our derivation.
- Coverage: new row "Antialiasing: PolyBLEP oscillators and ADAA waveshaping".

## 2026-12-20: State-variable filter (Chamberlin and trapezoidal)
- Added: `skills/sound-and-livecoding/examples/svf.py` (Chamberlin SVF, the Lazzarini-Timoney trapezoidal SVF, analog reference with bilinear warping, pole-based stability limit, notch/allpass/bandpass mixes, per-sample cutoff sweeps, a 4-panel picture), verify step 24.
- Sources: Lazzarini and Timoney's arXiv 2111.05592, Julius O. Smith's CCRMA SVF tutorial page.
- Checked: 10 checks (Chamberlin denominator; stability limit sqrt(q^2 + 4) - q from the poles, while the printed bound as we read it is negative at Q 0.7; drift +0.06% -> +2.00%; trapezoidal = bilinear SVF to 1e-13; exact peaks; notch/allpass/bp; Butterworth needs Q = 1/sqrt 2 with the paper's D; sweep stability; WAV; render).
- Coverage: new row "State-variable filter".

## 2026-12-20: Phase vocoder
- Added: `skills/sound-and-livecoding/examples/phase_vocoder.py` (Hann STFT at 75% overlap, instantaneous-frequency phase propagation, centred frame alignment, Laroche-Dolson peak regions and identity phase locking, pitch shift by stretch plus resampling, a test phrase with a chirp, notes and clicks, a 4-panel picture), verify step 23.
- Sources: Wikipedia "Phase vocoder", Laroche and Dolson's 1999 peak-based pitch-shifting paper, Prusa and Holighaus's "Phase Vocoder Done Right".
- Checked: 10 checks (round trip 1e-15; instantaneous frequency exact; stretches keep 441.30 Hz with 0.05% ripple; spectral error 0.037 classical vs about 1e-4 locked; click 0.4 -> 23.5 ms; chirp timing; 661.95 Hz shift; 5 peaks; WAV; render). Frame misalignment by N/2 had made a stretched chirp 13 Hz flat.
- Coverage: new row "Phase vocoder".

## 2026-12-20: Modal synthesis (struck bars and drums)
- Added: `skills/sound-and-livecoding/examples/modal.py` (free-free bar roots and mode shapes, circular membrane modes from Bessel's integral, impulse-invariant two-pole resonators, strike-position weights, Csound measured ratio tables, a bar-and-drum phrase, a 4-panel picture), verify step 22.
- Sources: Perry Cook's modal synthesis slides, the Csound manual's modal frequency table, Wikipedia's circular membrane and Euler-Bernoulli beam pages (formulas did not render there).
- Checked: 11 checks (bar roots and ratios, Cook's 2.765 vs 2.7565; Csound aluminum bar 0.23-0.78% above ideal; free ends to 6e-11; middle strike misses mode 2 (1.8e-10); resonator = closed form 4e-13; peaks on ratios; membrane ratios to 1e-3; centre strike m > 0 at 3e-6; xylophone table; WAV round trip; render).
- Coverage: new row "Modal synthesis".

## 2026-12-20: Halvorsen and Aizawa (Langford) flows
- Added: `skills/generative-algorithms/examples/aizawa_halvorsen.py` (Halvorsen, Aizawa and a circulant flow with Jacobians, RK4 tangent-space Lyapunov spectra with QR, vectorised RK4 point clouds, density renders down the symmetry axis and from the side and top, a 4-panel picture), selftest in verify.
- Sources: MathWorld "Halvorsen System" and "Langford System", Martinuzzi and Kantz arXiv 2603.15155, Rajagopal, Nazarimehr, Jafari and Sprott (IJBC 2025).
- Checked: 11 checks (cyclic symmetry exact; invariant line and equilibria; Halvorsen exponents 0.685 / -0.008 / -4.877 summing to -3a, near the paper's rough 0.696; a = 1.3 chaotic; Aizawa polar form; invariant z axis settling at 1.943; f term breaks rotation; chaos at 0.95, torus at 0.8; exponent sum = mean divergence -0.2366; circulant equilibrium and eigenvalues to 5e-4; render).
- Coverage: new row "Halvorsen and Aizawa (Langford) flows".

## 2026-12-20: Ikeda map
- Added: `skills/generative-algorithms/examples/ikeda.py` (complex and real forms, analytic Jacobian, QR Lyapunov exponents, attractor density, a parallel bifurcation sweep, a vectorised Lyapunov plane over (u_x, u_y), Newton continuation of periodic orbits with flip-point bisection, a 4-panel picture), selftest in verify.
- Sources: Wikipedia "Ikeda map", D. F. M. Oliveira's arXiv 2408.11254 (CC BY 4.0).
- Checked: 11 checks (forms agree to 1e-15; det J = u_x u_y; u = 0.9 exponents 0.5087 / -0.7194, sum 2 ln 0.9, Kaplan-Yorke 1.707; periods 1, 2, 4 ... 64 along u_x; phi = 0.6 as printed gives period 1 everywhere; flip points match Table 1 to 9e-9, but the table skips the 4 -> 8 doubling at 0.654509, our finding; Feigenbaum ratios 3.93, 4.54, 4.70, 4.66; 65% of the plane chaotic; bounded disc; render).
- Coverage: new row "Ikeda map".

## 2026-12-20: Channel vocoder
- Added: `skills/sound-and-livecoding/examples/vocoder.py` (a 16-band resonator filter bank run on all bands at once, rectify-and-smooth envelope followers, carrier band normalisation, noise mixing, 8-bit 50 Hz envelope quantisation, a synthetic 'voice' with a gliding pulse train, moving resonances and hiss bursts, an A minor saw chord carrier, a 4-panel picture), verify step 21.
- Sources: Wikipedia "Vocoder".
- Checked: 9 checks (bands peak at 1, 3.22 dB ripple; follower 1.000 and 9.8 ms; 98.20% of output on carrier harmonics; band-level error 8.42 -> 5.83 dB from 4 to 32 bands; hiss 0% -> 84% with noise in a dark carrier; chord peaks on A, C#, E; 6.4 kbit/s envelopes correlate 0.972; WAV round trip).
- Coverage: new row "Channel vocoder".

## 2026-12-20: Artificial reverb (Schroeder, JCRev, FDN)
- Added: `skills/sound-and-livecoding/examples/reverb.py` (Schroeder allpass and feedback comb, JCRev from the CCRMA values, an 8-line Householder FDN with per-line T60 gains and one-pole loss filters, energy decay curve fitting, smooth band filters, echo density counting, stereo output taps, a 4-panel picture), verify step 20.
- Sources: Julius O. Smith's CCRMA reverb slides and his JCRev, Schroeder allpass and Freeverb pages.
- Checked: 12 checks (allpass flat and energy-preserving; allpass vs comb one echo apart; comb peak/trough 5.667; lossless FDN energy kept to 1e-12; T60 0.619/1.493/2.501 s for 0.6/1.5/2.5; low 1.79 s vs high 0.65 s with loss filters; echo density 80 -> 43920/s; mode-density rule; JCRev combs all 2.52 s, our finding, and a feedforward reading has no tail; stereo correlation -0.016; WAV round trip).
- Coverage: new row "Artificial reverb".

## 2026-12-20: Moog ladder filter and subtractive synthesis
- Added: `skills/sound-and-livecoding/examples/moog_ladder.py` (linear ladder run with Levien's Euler-matrix method, analog response, Huovilainen's digital stages with unit-delay feedback, loop-phase prediction of the resonance, a solved tuning table, tanh stages for bounded self-oscillation and drive, a band-limited saw through a sweeping resonant cutoff, a 4-panel picture), verify step 19.
- Sources: Huovilainen's DAFx 2004 paper, Levien's "A matrix approach to the Moog ladder filter".
- Checked: 12 checks (matrix run vs analog x sinc within 0.012 dB; -12.05 dB at cutoff; -24.24 dB/oct; DC gain 1/(1+k), our derivation; k = 4 edge with 1006 Hz ringing; untuned digital ladder rings sharp, 5 kHz -> 7653 Hz, matching our loop-phase prediction to 0.2%; tuning table within 0.18%; tanh settles at 0.185 amplitude, 3.5% flat; drive 3rd harmonic 1e-3 -> 0.25; sweep tracking r 0.999; WAV round trip).
- Coverage: new row "Moog ladder filter and subtractive synthesis".

## 2026-12-20: Additive synthesis
- Added: `skills/sound-and-livecoding/examples/additive.py` (oscillator bank, band-limited square/saw/triangle from their Fourier series, Gibbs constant from Si(pi), aliasing of naive waves, phase vs crest factor, inverse-FFT synthesis, Risset's bell from the CCRMA ratios and amplitudes, beat and centroid measurement, spectral-peak analysis back to partials, a 4-panel picture), verify step 18.
- Sources: Wikipedia "Additive synthesis", the CCRMA Planet CCRMA additive synthesis guide, Miller Puckette's book section on the bell, Gary Scavone's McGill course notes.
- Checked: 11 checks (series error N^-0.49/0.50/1.50; square peak 1.1790 vs 1.178980; naive saw 9.33% off-grid vs 1.8e-12; CCRMA triangle 7th harmonic printed 10x too large and without signs; crest 1.96 vs 2.19 with equal spectra; IFFT = bank to 1.6e-13; bell beats 1.49 Hz vs 1.50; centroid 669 -> 317 Hz; 11 partials recovered; WAV round trip).
- Coverage: new row "Additive synthesis".

## 2026-12-20: Granular synthesis
- Added: `skills/sound-and-livecoding/examples/granular.py` (Hann, trapezoid and rectangular grains, quasi-synchronous trains, Poisson grain clouds with a density curve, overlap-add granulation with spray for time stretch and pitch shift, a 4-panel picture: grain spectra by duration, a cloud thickening from 50 to 1850 grains/s, a phrase and its x3 stretch, quasi-sync spectra), verify step 17.
- Sources: Wikipedia "Granular synthesis", Barry Truax's "Granular Synthesis" page (SFU).
- Checked: 12 checks (Hann -3 dB width x duration 1.44 for 5 to 40 ms; envelope steepness orders the spread; 50/s grains give lines on 50 Hz multiples; 50% overlap sums to 1; a naive grid stretch of 440 Hz x4 lands on 430.14 Hz, matching our derivation f/s + m fs/hop; with spray 439.64 Hz and the x1.5 shift 661.85 Hz; held notes and harmonics move 0.24% at most under x3; clouds are Poisson and RMS doubles per x4 density; reversed grain keeps its spectrum; WAV round trip).
- Coverage: new row "Granular synthesis".

## 2026-12-20: FM synthesis (Chowning)
- Added: `skills/sound-and-livecoding/examples/fm_synthesis.py` (two-operator FM, Bessel functions from Bessel's integral with no scipy, least-squares sideband measurement, ratio and fold-over demos, FM-vs-PM equivalence, one-sample feedback FM, Chowning's brass with the index on the envelope, four of the CCRMA instrument settings to WAV, a 4-panel picture: index sweep spectrogram, J0..J4 with measured points, three ratios, brass spectrogram), verify step 16.
- Sources: Wikipedia "Frequency modulation synthesis", Bill Schottstaedt's "An Introduction To FM" (CCRMA).
- Checked: 10 checks (Bessel table to 3e-4; sidebands = J_n(I) to 1e-11 with J_-n = (-1)^n J_n; Carson band >= 99.00% for I = 1..10; ratio 1 and 0.25 harmonic, 1.1414 not; folded components = J_(k-1) - (-1)^(k+1) J_(k+1), our algebra, to 2e-16; FM = PM to 1e-4 once frequency is summed at half-sample midpoints (a plain cumsum is off by 0.085); feedback FM periodic at 0.8, noisy at 3, 2nd/1st harmonic 0.496 at 1.5, our measurement; brass centroid vs envelope r 0.942; WAV round trip).
- Coverage: new row "FM synthesis".

## 2026-12-20: Karplus-Strong plucked strings
- Added: `skills/sound-and-livecoding/examples/karplus_strong.py` (noise-burst plucks with a block-vectorised delay loop, loss and stretch, pick-position comb and pick-direction lowpass on the burst, an allpass-tuned version solved for the exact note, DTFT pitch measurement, an 8-note WAV and a 4-panel picture: envelope, spectrogram, per-partial decay vs prediction, pick-position spectra); a SKILL.md paragraph, a gotcha, step 15 in `scripts/verify.sh` and a sources section; render `gallery/sound-and-livecoding/karplus_strong.png`.
- Sources: Wikipedia "Karplus-Strong string synthesis", Ben Lynn's Stanford notes, Julius O. Smith III's Extended Karplus-Strong page (CCRMA).
- Checked: 11 checks (vectorised = sample loop exactly; pitch within 3e-7 for N = 50, 100, 200; S = 0.2 pitch 220.06 Hz; partial decay 0.9956/0.9837/0.9477 vs 0.9955/0.9839/0.9477; S = 0.2 partial 10 at 0.9654 as predicted; energy never grows, falls 429x in 2 s; pick at 1/4 leaves harmonic 4 at 0.088 of its neighbours; p = 0.6 centroid 4879 -> 3356 Hz; tuned 440.000 Hz vs 445.45 untuned; WAV round trip; render deterministic). Parabolic autocorrelation pitch was biased (220.25 vs 220.06 Hz); the textbook allpass coefficient (1 - d)/(1 + d) left 440 Hz at 439.76.
- Coverage: new row "Karplus-Strong plucked strings".

## 2026-12-20: Shepard tones and the Risset glissando
- Added: `skills/sound-and-livecoding/examples/shepard_tones.py` (octave stacks under a raised-cosine envelope, the 12-step Shepard scale, Risset's continuous glissando with phase from the running sum of frequency, a plain scale for comparison, WAV writer and a 4-panel picture: log-frequency spectrograms, the envelope with partials, spectral centre over time); a SKILL.md paragraph, step 14 in `scripts/verify.sh` and a sources section; render `gallery/sound-and-livecoding/shepard_tones.png`.
- Sources: Wikipedia "Shepard tone".
- Checked: 10 checks (octave spacing; step 12 identical to step 0; amplitudes fitted back match the envelope to 3.2e-15; spectral centre spread 0.03 octave over 24 Shepard steps vs 1.00 octave per 12 steps for a plain tone; tritone pair exactly half an octave between partials; glissando spectra 6 s apart correlate 1.000, 3 s apart -0.010; tracked rate 0.163 octave/s vs 0.167; 9 wraps in 60 s all at amplitude under 1e-11; WAV round trip 0.5 LSB; render deterministic). Untested: the illusion as heard by people.
- Coverage: new row "Shepard tones and the Risset glissando".

## 2026-12-20: Henon attractor and Chirikov standard map
- Added: `skills/generative-algorithms/examples/chaotic_maps.py` (Henon map and its inverse, fixed points, box-counting and correlation dimensions, QR Lyapunov exponents; standard map and its inverse, colour-per-orbit phase portraits, momentum fencing, diffusion and entropy; 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/chaotic_maps.png`.
- Sources: Wikipedia "Henon map" and "Standard map"; Chirikov and Shepelyansky, "Chirikov standard map" (Scholarpedia 3(3):3550, PDF on the author's site).
- Checked: 13 self-test checks (det -0.3; fixed points; inverse round trip 6e-16; box dimension 1.240 vs 1.261 +- 0.003; correlation dimension 1.202 vs 1.21 +- 0.01; exponents 0.4209 / -1.6248 summing to ln 0.3 to 1e-9; a = 0.2 settles; standard-map det 1 to 5e-9; 20-step reversal 2.9e-10 (50 steps drift to 4e-4); momentum range 4.56 at K = 0.9 vs 30.67 at K = 1.2; diffusion 64.2 vs 67.5 at K = 11.62; entropy 1.6195 vs ln 5 = 1.6094; render deterministic). The box dimension came out 0.02 low with 10^7 points.
- Coverage: new row "Henon attractor and Chirikov standard map".

## 2026-12-20: Roessler and Thomas chaotic flows
- Added: `skills/generative-algorithms/examples/chaotic_flows.py` (Roessler and Thomas flows with vectorised RK4, Benettin Lyapunov spectra, maxima maps, a period-doubling sweep over c, the Hopf points of Thomas by solving b = -cos(x)/2 with b x = sin x, the b = 0 labyrinth walk, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/chaotic_flows.png`.
- Sources: Brown APMA 34 Roessler notes; Wikipedia "Roessler attractor" and "Thomas' cyclically symmetric attractor"; "Thomas Attractor" (arXiv 2408.09525).
- Checked: 12 self-test checks (Roessler equilibria 1.2e-14; c = 4 -> 1 and c = 12.8 -> 6 Poincare points with a = b = 0.1, c = 6 -> 2; unimodal maxima map; spectrum 0.0716 / 0.0004 / -5.379 with sum -5.307 vs mean divergence -5.325; Thomas equilibrium counts 1, 1, 3, 3 at b = 1.5, 1.01, 0.5, 0.2; pitchfork at b = 1; Hopf at 0.3290 / 0.1199; bit-exact cyclic symmetry; exponents sum -0.300000 at b = 0.1, largest 0.0586 vs the paper's 0.0763; rms speed 1.216 vs 1.2247 at b = 0; bounded orbits; render deterministic). Wikipedia's Roessler c values hold for a = b = 0.1; with 0.2 / 0.2 c = 4 is not period one.
- Coverage: new row "Roessler and Thomas chaotic flows".

## 2026-12-20: Schottky groups and Indra's pearls
- Added: `skills/generative-algorithms/examples/schottky.py` (Moebius maps, a closed-form circle pairing, isometric circles, depth-first search over reduced words with an eps cut-off, separated and kissing groups, 4-panel render with nested circles, dust limit sets and Indra's necklace); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/schottky.png`.
- Sources: Wikipedia "Schottky group" and "Indra's Pearls (book)"; a University of Luxembourg student report on Schottky groups (for the book's necklace generators).
- Checked: 12 self-test checks (pairing map 7.8e-16 and outside to inside; circles to circles 8.3e-12; loxodromic generators with fixed points inside their circles; word counts 4, 12, 36 .. 972; free up to length 6; 108/108 nested discs; disc area 1.15, 0.022, 3e-4, under 1e-4 at lengths 2-8; 648 fixed points and 2592 images inside leaf discs; box dimension 0.636; kissing tangency 0 and trace(abAB) = -2; 2012 necklace discs on |z| = 1; render deterministic). The pairing formula, the dimension and the unit-circle necklace are our derivation or measurement.
- Coverage: new row "Schottky groups and Indra's pearls".

## 2026-12-19: Droste effect (Escher's Print Gallery twist)
- Added: `skills/generative-algorithms/examples/droste.py` (a procedural self-containing picture, straight Droste, the log view with both periods and the new diagonal, the twisted spiral by pulling pixels back through log and exp, a zoomed-and-turned copy, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/droste.png`.
- Sources: B. de Smit, "Escher and the Droste effect" (Bridges 2005) and the Leiden project's symmetry page.
- Checked: 11 self-test checks (picture(s z) = picture(z) to 5e-15; double period over exp to 9e-15; twisted self-similarity for s = 4 to 7e-15; s = 256 gives zoom 22.58 and 157.6 degrees; s = 227 gives 22.4 and 153.8 degrees vs the paper's about 22 and 154; seam 5.9e-9 vs 1.36 with a wrong twist; Cauchy-Riemann 8.1e-10; spiral pitch atan(ln s / 2 pi); undoing the twist is the identity; the rendered spiral matches itself zoomed 3.75x and turned 16.7 degrees (4.4/255, 40.4 turned the wrong way); render deterministic). The twist formulas and the 22.58 / 157.6 figures are our derivation.
- Coverage: new row "Droste effect".

## 2026-12-19: Integer sequences as pictures (Recaman, Thue-Morse, Collatz)
- Added: `skills/generative-algorithms/examples/integer_sequences.py` (Recaman terms and arc diagram, Thue-Morse by three definitions and as a Koch-curve turtle, Collatz orbits, memoised stopping times, an orbit "coral" and a stopping-time scatter, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/integer_sequences.png`.
- Sources: OEIS A005132 (Recaman), Wikipedia "Thue-Morse sequence" and "Collatz conjecture".
- Checked: 12 self-test checks (first 40 Recaman terms; first repeat 42 at a(20), a(24); 852655 absent and the smallest missing number 1355 after 10^6 terms; Thue-Morse definitions and recurrences agree on 16384 terms; no overlap in 1024 terms; 010010 at bit 16; Prouhet-Tarry-Escott for k = 1..5; turtle end-point distance (3^(j-1) - 3)/2 for j = 3..9; Collatz 27 = 111 steps, 41 odd, peak 9232; record stopping times below 10..10^6 at 9, 97, 871, 6171, 77031, 837799; every start below 10^6 reaches 1; render deterministic). A float heading drifted 1.4e-4 over 4^9 turtle symbols, fixed with an integer turn count.
- Coverage: new row "Integer sequences as pictures".

## 2026-12-19: Circle inversion (Steiner and Pappus chains)
- Added: `skills/generative-algorithms/examples/circle_inversion.py` (inversion of points and circles, equal-circle rings and their inverted Steiner chains, the Pappus chain built by inversion at A, a checkerboard pulled back through an inversion, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/circle_inversion.png`.
- Sources: Wikipedia "Inversive geometry", "Steiner chain" and "Pappus chain" (their formulas did not render, so the circle image formula, the ring closure ratio and the Pappus construction are our derivation, checked numerically).
- Checked: 13 self-test checks (round trip 1.8e-15; circle images to 1.2e-14; circles through the centre become lines at k^2/(2 rho); orthogonal circles fixed; angle sums 1.3e-6 rad by finite differences and the cross ratio goes to its conjugate; concentric inversions dilate by (r2/r1)^2; ring closure for five (n, m) pairs to 8.9e-15; inverted 9-chains close from 20 starts to 1.1e-15; centres on an ellipse with sum r_alpha + r_beta; 180 touching points on one circle; Pappus tangencies 1.7e-16 and h_n = n d_n to 3.9e-15 for AC/AB 0.3, 0.5, 0.62, 0.8; render deterministic).
- Coverage: new row "Circle inversion".

## 2026-12-19: Magnetic pendulum (fractal basins of attraction)
- Added: `skills/physics-simulation/examples/magnetic_pendulum.py` (bob over three magnets with spring and friction, vectorised RK4 that drops starts once they rest, basin and settle-time maps, an automatic zoom into the busiest boundary, released-bob paths, 4-panel render); a Pick-the-job row, a gotcha and a sources section; render `gallery/physics-simulation/magnetic_pendulum.png`.
- Sources: Wagemakers et al., "Basins of Attraction: A Dynamical Zoo" (arXiv 2504.01580, the equation and Fig. 7 parameters); an HMC Math 164 report on the same model; the Yale fractal geometry lab page (Wada property).
- Checked: 12 checks run with every render (rest points |force| 1.4e-15 and stable; frictionless energy drift 1.6e-9; with friction the energy only falls, by a |v|^2 dt to 3.6e-7; RK4 order 4.02; all 14400 starts in [-2, 2]^2 settle; basin shares 0.343 / 0.329 / 0.329; 120-degree and mirror symmetry on 3000/3000; stopping rule matches a 120 s run on 400/400; uncertainty exponent 0.870 with R^2 0.998, boundary dimension 1.13; third basin found on 79/80 boundary segments within 8 zooms; raising the bob moves rest points in; render deterministic). The exponent, dimension and Wada counts are our measurement; the exponent wandered 0.72-0.87 between samples.
- Coverage: new row "Magnetic pendulum".

## 2026-12-19: Lorenz attractor (a chaotic flow)
- Added: `skills/generative-algorithms/examples/lorenz.py` (vectorised RK4 for the Lorenz flow and its tangent map, Benettin Lyapunov spectrum, Kaplan-Yorke dimension, Lorenz return map of z maxima, lobe-switch test, rho sweep, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/lorenz.png`.
- Sources: Paul Bourke's Lorenz page, Wikipedia "Lorenz system" (formulas did not render), a Harvard Math 118r handout and the UFL PHZ4710 Lorenz notes.
- Checked: 12 self-test checks (equilibria residual 1.4e-14; Hopf at 24.7368421053 = 470/19; tangent-map determinant matches exp(-41/3) to 1e-7; symmetry bit for bit; RK4 order 4.03; Lyapunov 0.910, -0.001, -14.58 summing to -13.6666; Kaplan-Yorke 2.062 vs 2.06 +- 0.01; twins 1e-8 apart separate at 17.1 s vs ln(1e8)/l1 = 20.2 s; Lorenz map slopes 1.38 and -1.40 with cusp 38.55; cusp cut-off predicts 99.9% of lobe switches; rho 0.5 and 15 settle on equilibria; render deterministic). The Lyapunov values, map slopes and lobe-switch rate are our measurement.
- Coverage: new row "Lorenz attractor".

## 2026-12-19: Double pendulum (chaos and the time-to-flip map)
- Added: `skills/physics-simulation/examples/double_pendulum.py` (two uniform rods from the Lagrangian, vectorised RK4, twin-run sensitivity, renormalised Lyapunov estimate, time-to-flip map over all starting angles, 4-panel render); a Pick-the-job row, a gotcha, a verification line and a sources entry in the physics-simulation skill; render `gallery/physics-simulation/double_pendulum.png`.
- Sources: Wikipedia "Double pendulum" (its equations did not render, so the equations of motion, normal modes and the no-flip bound 3 cos t1 + cos t2 > 2 are our derivation).
- Checked: 11 checks run with every render (kinetic energy vs integrating the rods 4.5e-8; energy drift 4.5e-8 over 20 s; RK4 order 4.00; time reversal 6.1e-9; exact mirror symmetry; normal modes 2.680 and 7.189 rad/s in the spectrum; twins grow 1.8e10 vs 8.3; Lyapunov 1.36 vs 0.076 per second; 0 flips among 3179 starts inside the bound, 99% flip far outside; flip map point-symmetric; render deterministic). Untested: point-mass pendulum, 3D motion.
- Coverage: new row "Double pendulum".

## 2026-12-19: Hitomezashi (sashiko stitch patterns)
- Added: `skills/generative-algorithms/examples/hitomezashi.py` (stitches from two bit sequences, loop and path tracing, parity two-colouring, region counting, bits from text, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; render `gallery/generative-algorithms/hitomezashi.png`.
- Sources: Colin Defant and Noah Kravitz, "Loops and Regions in Hitomezashi Patterns" (arXiv 2201.03461, read via ar5iv).
- Checked: 11 self-test checks (degree 2 at every interior point over 60 patterns; 6773 closed loops, paths end on the border; odd widths and heights 1 .. 15+; lengths 4, 12, 20 .. 332 all 4 mod 8; areas 1, 5, 9 .. 401 all 1 mod 4; all-zero bits give 100 unit squares on 20 x 20; 0 colouring conflicts on 40 patterns; regions 0.0738 +- 0.0011 per cell vs 0.0725; bit flips swap a line's stitches; 59 loop sizes up to 29 x 35; render identical twice). Untested: cylindrical patterns, sewing export.
- Coverage: new row "Hitomezashi".

## 2026-12-19: Percolation (random clusters and thresholds)
- Added: `skills/generative-algorithms/examples/percolation.py` (site percolation on square, triangular and honeycomb lattices, bond percolation, vectorised cluster labelling, per-grid spanning thresholds, cluster statistics, 4-panel render with spanning curves); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; render `gallery/generative-algorithms/percolation.png`.
- Sources: Wikipedia "Percolation threshold", "Percolation critical exponents".
- Checked: 11 self-test checks (12/12 grids match a flood fill; median spanning p 0.5935 square, 0.5002 triangular, 0.7127 honeycomb; bond crossing 0.535 over 600 grids; spanning curve steepens from L 16 to 64; largest-cluster share 0.007 at p 0.45 and 0.985 at 0.75; mass exponent 1.853; cluster-size power law R^2 0.9992 with tau 1.896; 10/10 sharp thresholds; label sizes consistent; render identical twice). The measured exponents sit below the page's 91/48 and 187/91 on these grid sizes. Untested: 3D, invasion and continuum percolation.
- Coverage: new row "Percolation".

## 2026-12-19: Fractal dimension by box counting
- Added: `skills/generative-algorithms/examples/fractal_dimension.py` (Cantor, Koch curve and snowflake, Sierpinski triangle via Pascal mod 2, carpet, Vicsek, Menger sponge, Minkowski sausage; box counting in 1D, 2D and 3D; log-log fits; 4-panel render with the fits plotted); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/fractal_dimension.png`.
- Sources: Wikipedia "Minkowski-Bouligand dimension", "List of fractals by Hausdorff dimension".
- Checked: 11 self-test checks (7 dimensions from log N / log s within 1e-4 of the page; exact box counts for Cantor, carpet, Vicsek; Menger 20^k and slope 2.7268; circle 0.991, disc 1.981; drawn Koch 1.2737; pixel-scale fit 1.083; misaligned carpet 1.8646; Pascal mod 2 equals Lucas' rule with 3^m odd entries; Koch length ratio 4/3 and snowflake area 1.59959 of the triangle; Minkowski sausage 1.5019 aligned vs 1.4714 and 1.4223; render identical twice). Untested: Hausdorff dimension proper, dragon boundary 1.5236, random fractals.
- Coverage: new row "Fractal dimension by box counting".

## 2026-12-19: Rosette groups and kaleidoscopes (mandala symmetry)
- Added: `skills/generative-algorithms/examples/rosettes.py` (C_n and D_n rosettes from symmetrised polar fields, two-mirror kaleidoscope folding, mirror orbits, three-mirror triangle folding, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; render `gallery/generative-algorithms/rosettes.png`.
- Sources: Wikipedia "Point groups in two dimensions", "Kaleidoscope".
- Checked: 11 self-test checks (C_n and D_n orders for n = 1..8; D6 mirrors at 0, 30 .. 150 degrees; invariance 6.1e-15 over 12 groups; 0 extra symmetries in 20 tests; D_1 vs C_2 differ (turn 5.11, mirror 2.36); fold invariant to 8.9e-16; Brewster's 45/36/30/22.5/20/18 degrees -> 8/10/12/16/18/20 images; 50 degrees -> 36 images; three-mirror triangles order-independent to 6e-15 vs 0.87 for 70-60-50; crystallographic n = 1, 2, 3, 4, 6; render identical twice, stddev 45.6). Untested: shader version, four-mirror kaleidoscopes.
- Coverage: new row "Rosette groups and kaleidoscopes".

## 2026-12-19: Isometric graphics (projection, 2:1 pixel art, voxels)
- Added: `skills/generative-algorithms/examples/isometric.py` (true isometric and 2:1 projections, pixel line rasterising, diamond tile picking, voxel terrain with the painter's algorithm and a ray-cast reference, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/isometric.png`.
- Sources: Wikipedia "Isometric projection", "Isometric video game graphics".
- Checked: 11 self-test checks (axis lengths 0.816497 and angles 120.000000; tilt 35.264390 deg three ways; 2:1 slope 26.565 and angles 116.565 / 116.565 / 126.870; 2:1 runs all 2, 30-degree runs 1 and 2 with mean 1.737; screen-to-tile error 3.6e-15 and 400 exact centres; tiles cover the screen once, 256 px each; (1, 1, 1) kernel in both views; painter vs ray cast 94.68% identical with all 962 differences on edges; 93 faces drawn + 183 culled = 3 x 92; occlusion order; render identical twice). Untested: staggered maps, tall sprites, game engines.
- Coverage: new row "Isometric graphics".

## 2026-12-19: Word clouds (spiral placement, bit-packed collisions)
- Added: `skills/typography-and-textmode/examples/word_cloud.py` (word sprites from the bundled OFL fonts, square-root size scale, Archimedean and rectangular spirals, a uint32 bit board for collisions, padding, rotation); a row in the examples table, a gotcha and section 11 in `references/techniques.md`; render `gallery/typography-and-textmode/word_cloud.png`.
- Sources: Jason Davies, "How the Word Cloud Generator Works"; the d3-cloud README.
- Checked: 11 checks run on every render (79 of 80 words placed, no shared pixels, no touching pixels with padding 1, sizes 96 .. 12 monotone with weight, 2000/2000 packed vs plain collision probes agree, largest word 0.052 from the centre vs median 0.404, spiral x/y extent 1.67 = aspect, rectangular spiral places 80, 300 x 200 canvas drops 65 without overlap, 15 rotated words taller than wide, 22.5% ink, deterministic, stddev 61.2). Untested: d3-cloud in a browser, frequencies counted from real text.
- Coverage: new row "Word clouds".

## 2026-12-19: Weaving drafts (twill, satin, houndstooth)
- Added: `skills/generative-algorithms/examples/weaving.py` (draft to drawdown, plain / twill / satin structures, colour-and-weave, point threading for diamonds, fabric analysis from drawdown back to draft, draft diagram and shaded cloth render); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; render `gallery/generative-algorithms/weaving.png`.
- Sources: Wikipedia "Weaving", "Twill", "Satin weave", "Houndstooth"; Handwoven, "Learn to read a simple multi-shaft draft"; University of Arizona "Fabric Analysis" notes.
- Checked: 11 self-test checks (rising-shed rule reproduces the notes' 1110 row; plain weave on 2 shafts; twills 2/1 .. 4/3 need a + b shafts; faces 0.75 / 0.25 / 0.50; Z, S and back directions (1, -1, -1); 5HS and 8HS floats 4 and 7 with non-touching interlacings; regular satin moves for n = 4..10 found by weaving every move, none for 4 or 6; houndstooth 32 solid + 32 striped blocks with an 8 x 8 repeat; random 8-shaft draft recovered and rewoven identically; diamond twill mirror-symmetric; render identical twice, stddev 73.6). Untested: Jacquard, double weave, overshot, loom limits.
- Coverage: new row "Weaving drafts".

## 2026-12-19: Prime spirals (Ulam, Sacks, Klauber)
- Added: `skills/generative-algorithms/examples/prime_spirals.py` (Ulam spiral from any start number, Sacks spiral, Klauber's triangle, a prime-richness ratio for any quadratic, a per-diagonal excess test against random dots, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/prime_spirals.png`.
- Sources: Wikipedia, "Ulam spiral".
- Checked: 11 self-test checks (10000-cell spiral with unit steps and odd squares on a diagonal; from 41 the diagonal 1523 .. 41 .. 1601 is 40 primes equal to x^2 - x + 41; Euler fails at 41^2; 8 rays with second difference 8 and the page's b parity; 17983 odd primes all on x + y even; 4x^2 - 2x + 41 ratio 6.66 (page about 6.6) vs 2.75 for 4x^2 + 1; diagonal excess 7.0 vs 0.79; Sacks squares on the axis and Euler's y -127.998 vs -128.020; Klauber rows and columns; render identical twice). Untested: hexagonal and triangular number spirals.
- Coverage: new row "Prime spirals".

## 2026-12-19: Lissajous knots (and Alexander polynomials of any curve)
- Added: `skills/generative-algorithms/examples/lissajous_knots.py` (Lissajous knots and triangle-wave billiard knots, top-view crossings with signs, exact Alexander polynomial by Bareiss determinants and interpolation, 4-panel depth-sorted render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; render `gallery/generative-algorithms/lissajous_knots.png`.
- Sources: Wikipedia, "Lissajous knot".
- Checked: 11 self-test checks (Alexander polynomial correct on 5 knots with known polynomials; 6 coprime triples never self-intersect, closest 0.041, while (2, 4, 3) does; odd / even symmetries 9e-15 and 5e-15; crossings 7, 7, 22, 7, 13 = 2 nx ny - nx - ny; 5 even-case polynomials symmetric with Delta(1) = 1; 18 all-odd knots (13 non-trivial) all perfect squares; even case squares mod 2; determinants 1, 7, 9, 15, 17, 49, 121, 729 all +-1 mod 8 against 3 and 5 for trefoil and figure-eight; billiard knots match; render identical twice, stddev 16.5). The page's formulas did not render, so the parametrisation is the usual one. Untested: naming knots beyond the polynomial, Lissajous-toric knots, tube meshes.
- Coverage: new row "Lissajous knots and billiard knots".

## 2026-12-19: Self-avoiding walks (pivot algorithm, growing walks)
- Added: `skills/generative-algorithms/examples/self_avoiding.py` (exact enumeration of square-lattice SAWs, shortest trapping walk, growing walks, pivot-algorithm sampling, 4-panel render with all 100 four-step walks, a trapped growing walk, a 3000-step pivot walk and a random walk); a Pick-the-job row, a gotcha and a section in `references/agents-and-growth.md`; render `gallery/generative-algorithms/self_avoiding.png`.
- Sources: Wikipedia, "Self-avoiding walk".
- Checked: 11 self-test checks (c_0..c_10 = 1 ... 44100 with c_4 = 100 as on the page; symmetry count equals a full listing for n = 6; growth ratio 2.730; shortest trap 7 moves, the page's own move list; growing walks trapped after 69.6 +- 0.8 steps vs the page's 71; straight 4-step walk 0.040 uniform and 0.036 growing vs 1/27; pivot acceptance 0.31 and walks stay self-avoiding; uniformity chi-square 81.5 on 99 df; exponent 0.758; radius of gyration 621 vs 69; render identical twice, stddev 26.5). Two places where our numbers differ from the page: it calls the shortest trap six steps while listing seven moves, and gives 1/81 where its own 1/3 x 1/3 x 1/3 is 1/27. Untested: 3D and other lattices, Rosenbluth / PERM sampling.
- Coverage: new row "Self-avoiding walks".

## 2026-12-19: Frieze groups (7 border symmetries)
- Added: `skills/generative-algorithms/examples/frieze.py` (the 7 frieze groups as operation sets with Conway's names, footprint friezes and symmetrised strip functions, 7-row render); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; render `gallery/generative-algorithms/frieze.png`.
- Sources: Wikipedia, "Frieze group".
- Checked: 9 self-test checks (operations per period 1, 2, 2, 2, 4, 2, 4; all 7 rows of Wikipedia's mirror, glide and half-turn table match; invariance error 1.3e-14 over 600 points; no extra symmetry across 6 candidate operations x 7 groups; 7 distinct sets; subgroup inclusions, with spinning sidle's mirrors at x = 0 + k/2 and half-turn centres at 1/4 + k/2; footprint rasters exactly symmetric under every operation and one period; footprints per period = group size; render identical on two runs, stddev 51.5). Untested: colour-swapping friezes, friezes bent round a circle (rosettes).
- Coverage: new row "Frieze groups"; the wallpaper row no longer lists frieze groups as untested.

## 2026-12-19: Evolutionary art (genetic algorithms, Sims expressions)
- Added: `skills/generative-algorithms/examples/evolution.py` (the Nature of Code phrase GA, Sims-style expression images with six mutation kinds, subtree crossover, Lisp text in and out, automatic selection or breeding from a favourite, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/agents-and-growth.md`; gallery `gallery/generative-algorithms/evolution.png`.
- Sources: Karl Sims, "Artificial Evolution for Computer Graphics" (SIGGRAPH 1991); Daniel Shiffman, The Nature of Code ch. 9.
- Checked: 11 self-test checks (phrase found in 66-1088 generations with 150 members and 36-41 with 1000, 0% and 10% mutation stall on 6/6 seeds, exponential fitness median 78 vs 158, roulette chi-square 1.7, 60 expressions valid and round-tripped, 1200 mutations valid, mutated nodes 2.10 vs 1.83 by size, size drift -0.36, 134/200 crossovers mix parents, best score 0.281 to 0.457 over 8 generations, deterministic render). Interactive clicking UI and animated genotypes untested.
- Coverage: new row "Evolutionary art".

## 2026-12-19: Torus knots and tube frames
- Added: `skills/generative-algorithms/examples/torus_knots.py` ((p, q) torus knots and links, axis-view crossing counts and over/under alternation, double-reflection rotation-minimising frames with the closing angle spread, a painter's-algorithm tube renderer, OBJ export, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; gallery `gallery/generative-algorithms/torus_knots.png`.
- Sources: Wikipedia, Torus knot; the abstract of Wang et al., "Computation of Rotation Minimizing Frames"; Hanson, "Quaternion Frenet Frames" (Indiana TR407).
- Checked: 11 self-test checks (torus equation 1e-15 and closure, gcd loops 2/3/2/1 and disjoint, crossings 3/5/7/8/10/14 equal to the formula, (3, 2) shows 4 vs 3, (2, q) alternating and (3, 4)/(3, 5) not, 360/7 symmetry of (3, 7), double reflection order 4.07, twist 5.6e-4 vs 1.6e-2 rad per step, seam mismatch 1.7e-16 deg, OBJ 4200 vertices and quads, deterministic render). Other knot families and GPU tubes untested.
- Coverage: new row "Torus knots and tubes along curves".

## 2026-12-19: Domain colouring of complex functions
- Added: `skills/generative-algorithms/examples/domain_coloring.py` (HSL domain colouring as on Wikipedia, an OKLab variant, modulus and phase bands, winding numbers, a restricted expression parser for --f, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; gallery `gallery/generative-algorithms/domain_coloring.png`.
- Sources: Wikipedia, Domain coloring; Argument principle.
- Checked: 11 self-test checks (lightness symmetry 2.5e-16, sixth-root hues green/cyan/blue/magenta/red/yellow, windings 2, 1, -3, 0, 3, pixel hue cycles +1/+2/+3/-1/-2, band counts 5/11/16, Cauchy-Riemann to 1e-9, luminance range HSL 0.07-0.93 vs OKLab 0.14-0.17, 1/f inverts lightness within 0.5/255, exp(1/z) hits every hue and lightness bin, zeros black, deterministic render). Riemann sphere 3D views and animation untested.
- Coverage: new row "Domain colouring".

## 2026-12-19: The 17 wallpaper groups
- Added: `skills/generative-algorithms/examples/wallpaper.py` (all 17 wallpaper groups as operation sets in lattice coordinates, patterns made by averaging random waves over each group, a 17-swatch gallery, single-group output); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; gallery `gallery/generative-algorithms/wallpaper.png`.
- Sources: Wikipedia, Wallpaper group.
- Checked: 11 self-test checks (group sizes 1-12 per cell, rotation orders exactly {1, 2, 3, 4, 6}, invariance error 8e-15, no extra symmetry in 170 group-operation pairs, 17 distinct sets, mirrors and glides as tabulated, p3m1 mirrors through all three 3-fold centre classes and p31m through one, p2/p3/p4/p6 turn by 360/k and not by half, orbifold costs all 2, seamless repeat, deterministic render). Frieze groups, colour groups and motif tiling untested.
- Coverage: new row "Wallpaper groups".

## 2026-12-19: Random walks, Lévy flights and Wilson's maze
- Added: `skills/generative-algorithms/examples/random_walks.py` (lattice, Gaussian and Lévy walks, accept-reject sampling, loop erasure, Wilson's uniform spanning tree with a maze renderer, a Kirchhoff tree count, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/agents-and-growth.md`; gallery `gallery/generative-algorithms/random_walks.png`.
- Sources: Wikipedia, Loop-erased random walk; Lévy flight; Daniel Shiffman, The Nature of Code ch. 0.
- Checked: 11 self-test checks (mean square distance ratios 0.989-1.017, growth exponents 0.492 and 0.661, Hill tail 1.516, accept-reject KS 0.004 and rate 0.332, 200 loop erasures self-avoiding and in order, a 40 x 40 spanning tree, 192 trees of a 3 x 3 grid hit evenly with chi-square 191, LERW exponent 1.261 against 5/4, 28.2% vs 10.2% dead ends, Lévy coverage 1.30x, deterministic render). Self-avoiding walk growth and 3D walks untested.
- Coverage: new row "Random walks".

## 2026-12-19: Op art and moiré
- Added: `skills/generative-algorithms/examples/op_art.py` (a checkerboard compressed toward a fold, a checkerboard under a radial lens, a wavy line field with a crossing-free spacing rule, moiré of parallel, rotated and ring gratings with fringe speed, SVG export, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; gallery `gallery/generative-algorithms/op_art.png`.
- Sources: Wikipedia, Moiré pattern; Line moiré; Op art.
- Checked: 11 self-test checks (pitch beats 128, 64, 102.4 px exact, rotation spacing 85.3/48.8/28.4 vs 86.0/49.1/28.7 px with the beat across the bisector, product beat 51 vs 8e-6 for the average, fringes moved 7.50 px for a 0.5 px shift as predicted, ring overlay correlation 0.999 with 48 fringes on a circle, columns 54.9 to 8.6 px, lens increasing with no rim seam, closest wavy-line gap equal to the phasor bound, 50% white everywhere, SVG, deterministic render). Colour op art and animated moiré untested.
- Coverage: new row "Op art and moiré".

## 2026-12-19: Wang tiles and autotiling
- Added: `skills/generative-algorithms/examples/wang_tiles.py` (edge Wang tile sets of 8, 12 and 18 tiles with random scanline fills, seamless textures from one diamond sample per edge colour with optional feathering of the diagonal seams, corner tiles for coastlines, the 47-tile blob set and autotiling from 8 neighbours, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; gallery `gallery/generative-algorithms/wang_tiles.png`.
- Sources: Cohen, Shade, Hiller and Deussen, "Wang Tiles for Image and Texture Generation" (SIGGRAPH 2003); Boris the Brave, "Classification of Tilesets".
- Checked: 11 self-test checks (two tiles per north-west pair in all three sets, valid 200 x 200 fills, tile shares 0.124-0.126, best shifted-copy match 0.141, edge steps 0.74x an ordinary step, diagonal seams 6.8x and 1.3x after feathering, corner tiles decode back to the vertex grid with all 16 used, corner art joins across edges, 47 blob tiles closed under the dihedral group, an autotiled 300 x 300 map using all 47 with matching edge bits, deterministic render). Aperiodic tile sets, Poisson-disc tiles and engine import untested.
- Coverage: new row "Wang tiles and autotiling".

## 2026-12-18: Phyllotaxis (sunflowers, cones, the Fibonacci sphere)
- Added: `skills/generative-algorithms/examples/phyllotaxis.py` (Vogel heads at any divergence angle, parastichy detection from nearest-neighbour index differences, the cylindrical model with the hexagonal ends of the (5, 8) window, the Fibonacci sphere lattice with a cap-area comparison, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; gallery `gallery/generative-algorithms/phyllotaxis.png`.
- Sources: Prusinkiewicz and Lindenmayer, The Algorithmic Beauty of Plants, ch. 4; MathWorld, Vogel Spiral; Gonzalez, arXiv:0912.4540.
- Checked: 11 self-test checks (golden angle 137.507764 and even spacing within 0.9% across rings, neighbour pairs (34, 55) to (144, 233) outward, golden spread 0.015 against 0.096-0.190 for nearby angles, 5 spokes at 144 deg, minimum spacing 1.676 c for golden and 0.079 to 0.020 for 2/5, encyclic numbers +-1 for six Fibonacci pairs, six equal neighbours at 5/8/13 and 3/5/8 at 138.139535 and 135.918367 deg (ABOP prints 138.139542 and 135.918365), equal sphere bands, cap areas 15% lower RMS and 22% lower max error than a lat-long grid, deterministic render). 3D cone meshes untested.
- Coverage: new row "Phyllotaxis".

## 2026-12-18: Guilloché (engine-turned security patterns)
- Added: `skills/generative-algorithms/examples/guilloche.py` (band rosettes of curves woven between two wavy envelopes, geometric-lathe roulettes with phased copies, rose-engine passes with cams and pumping, a straight-line engine, the moiré beat of sampled fine lines, SVG export, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; gallery `gallery/generative-algorithms/guilloche.png`.
- Sources: Wikipedia, Guilloché; MathWorld, Guilloche Pattern; Ed Pegg Jr, Math Games: Guilloché Patterns (MAA); Keith Peters, Coding Curves 12 (bit-101.com).
- Checked: 11 self-test checks (band curves inside the envelopes and touching both, family mean equal to the band centre to 3e-16, exactly 2m = 36 crossings on all 66 pairs, rosette order 12 and 6 equal to the frequency gcd, lathe orders 12/6/7 equal to gcd(n_k - n_1), a 7/3 wheel closes after 3 turns, rose-engine and line-engine closest approach equal to step - 2A|sin(dphase/2)|, moiré beat within one FFT bin on 4 settings, SVG with one polygon per curve, deterministic render). Engraving, printing and pen-plotter output untested.
- Coverage: new row "Guilloché".

## 2026-12-18: Apollonian gaskets
- Added: `skills/generative-algorithms/examples/apollonian.py` (gaskets from Descartes' theorem: four tangent circles with square roots, then exact swaps k' = 2(k1 + k2 + k3) - k on curvature and curvature times centre; integral gaskets, gaskets from any three tangent circles, the D3 gasket, dual circles and a random-inversion chaos game, SVG export, 4-panel render); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; gallery `gallery/generative-algorithms/apollonian.png`.
- Sources: Wikipedia, Apollonian gasket; Descartes' theorem (Soddy circles); Graham, Lagarias, Mallows, Wilks and Yan, arXiv math/0010298.
- Checked: 11 self-test checks (real and complex Descartes exact on 8256 quadruples, tangency error 2e-13, integer curvatures and Gaussian-integer w, 8 residues mod 24 over 166k circles, D2 symmetry, growth exponent 1.3061 against dimension 1.3057, covered area 0.99874 at k <= 10000 with the gap shrinking as k^-0.70, no overlaps from k = 1.6, 2.5, 4.1, D3 ratio 2 sqrt 3 - 3 and 3-fold symmetry, swap equals inversion in the dual circle with chaos points on the gasket, deterministic render and SVG). Strip packings with lines as circles and a p5.js version untested.
- Coverage: new row "Apollonian gaskets".

## 2026-12-18: Escape-time fractals (Mandelbrot, Julia, Burning Ship, Newton)
- Added: `skills/generative-algorithms/examples/escape_time.py` (vectorised escape-time iteration with smooth count, distance estimate and histogram colouring, cardioid/bulb and periodicity shortcuts, inverse iteration for Julia boundaries, Burning Ship, damped Newton basins, a 4-panel render and single-image mode); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; gallery `gallery/generative-algorithms/escape_time.png`.
- Sources: Wikipedia, Plotting algorithms for the Mandelbrot set; Julia set; Wikiwand, Burning Ship fractal; Newton fractal.
- Checked: 11 self-test checks (known points, smooth count step 0.004 and stable across bailouts, distance estimate ratio 0.45-0.50 on the c = 0 disc and 0.25-0.50 on the c = -2 segment, interior tests catch 91% of inside points at 5% of the work, Julia sets one piece for c in M and empty for c outside, inverse iteration points on the boundary, Burning Ship 20% asymmetric with the Mandelbrot real slice, Newton z^3 - 1 basins 1/3 each and 99.7% three-basin boundary pixels, z^3 - 2z + 2 cycle, histogram hue change 0.0014, render stddev). Deep zoom by perturbation and a GLSL version untested.
- Coverage: new row "Escape-time fractals".

## 2026-12-18: Iterated function systems, the chaos game and fractal flames
- Added: `skills/generative-algorithms/examples/ifs_flames.py` (parallel chaos game for affine IFS and polygons with vertex rules, Barnsley fern, deterministic IFS, abs(det) probabilities, fractal flames with 14 variations from the paper's table, colour index, log-density display with gamma, vibrancy and supersampling, random flame search); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`; gallery `generative-algorithms/ifs_flames.png`.
- Sources: Draves and Reckase, "The Fractal Flame Algorithm" (flam3.com); Wikipedia, Barnsley fern; Chaos game; Fractal flame.
- Checked: 11 self-test checks (fern maps and box, Sierpinski empty middle and dimension 1.585, chaos game vs deterministic IoU 0.99, probabilities, restricted square, julia square root and spherical inversion, bounded variations, colour index halving, log display ratio 10x for 1000x hits, flame search and vibrancy, deterministic render). Our measurements: equal fern probabilities cover 47% of the cells after 1M points; "never the same vertex" on a square has dimension 1.585. Untested: density estimation, final transforms, animation, GPU renderers.
- Coverage: new row "Iterated function systems, chaos game and fractal flames".

## 2026-12-18: Mirror curves (kolam, sona, Celtic knots)
- Added: `skills/generative-algorithms/examples/mirror_curves.py` (ray tracing between edge midpoints of a dot grid with two-sided mirrors, gcd rule, mirrors that join curves, a one-line kolam with 4-fold turn symmetry, Celtic over/under weave, Chaikin rounding, single-path SVG); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`; gallery `generative-algorithms/mirror_curves.png`.
- Sources: Jablan, Radovic, Sazdanovic and Zekovic, arXiv:1106.3784; Visual Mathematics mirror-curves pages (mi.sanu.ac.rs); Wikipedia, Kolam.
- Checked: 11 self-test checks (gcd count on 144 grids, steps used once, join/split rule, one line after gcd - 1 mirrors, 2ab - a - b sites, over/under alternation on 437 curves, rounded line clearance 0.356 cell, 9 x 9 kolam invariant under a quarter turn, deterministic render). Our measurement: orbits of the quarter turns give one line on odd n x n grids (12 of 12 runs), even grids stop at 2, full 8-fold symmetry stays at n. Untested: pulli kolams, non-square grids for kolams, plotting the SVG.
- Coverage: new row "Mirror curves".

## 2026-12-18: Maurer roses, rose curves and times-table circles
- Added: `skills/generative-algorithms/examples/maurer_rose.py` (rose curves for integer and rational k, Maurer roses in integer degrees, times-table chords and their envelope, a single-path SVG for plotters); a Pick-the-job row, a gotcha and a section in `references/geometry-and-sampling.md`.
- Sources: Wikipedia, Maurer rose; Rose (mathematics); Cardioid.
- Checked: `--selftest` 11/11. Petals 1, 4, 3, 8, 5, 12, 7, 16 for k = 1..8; 7 rational k close exactly at the stated range and not before; area error 1e-16; the walk is 361 points from and to the origin; distinct vertices match the gcd(d, 360) count on 18 (n, d) pairs; d = 1 midpoints within 0.0006 of the rose; (5, 263) mirrors (5, 97); envelope formula vs chord intersections within 8e-6 for m = 2..5; m - 1 cusps at radius 1/3, 1/2, 3/5 ... for m = 2..7; SVG one polyline of 361 points; render stddev 54.3. The vertex count, mirror and envelope formula are our derivations, checked numerically.
- Coverage: new verified row (no mention before). Untested: a physical plot, animated d sweeps.

## 2026-12-18: Langton's ant, multi-colour ants and turmites
- Added: `skills/generative-algorithms/examples/langtons_ant.py` (rule-string ants and relative turmites on a flat bytearray, reverse stepping, highway detection from the turn sequence, symmetry test, 4-panel render, `--rule` for one ant); a Pick-the-job row, a gotcha and a section in `references/grids-and-patterns.md`.
- Sources: Wikipedia, Langton's ant; Wikipedia, Turmite.
- Checked: `--selftest` 11/11. 4 steps draw a 2x2 square; the RL turn sequence is periodic from step 9977 with smallest period 104 and shift (-2, 2); 11000 steps undone to a blank grid; 10 random 41x41 starts all got 60 cells away within 48750 steps; symmetric moments in steps 1001..3000: LLRR 103, RLLR 76, RL 0, RLR 0; LRRRRRLLR after 200000 steps a 180 x 180 square, 97.1% coloured; colour = visits mod 12 for RRLLLRLLLRRR; 5 random 2-state turmites rotate with their start direction (46 tables tried); 1M steps in 0.22 s; render stddev 58.6. Shift, escapes, symmetry counts and the square are our measurements.
- Coverage: new verified row (no mention before). Untested: hexagonal-grid ants, absolute turmites, several ants on one grid.

## 2026-12-18: Marching squares (contour lines, topographic maps, metaball outlines)
- Added: `skills/generative-algorithms/examples/marching_squares.py` (cell index, interpolated edge crossings, saddle rules, joining segments by grid-edge id, padded closed loops, topographic map with hypsometric bands and index contours, metaball levels, midpoint vs interpolated comparison); a Pick-the-job row, a gotcha and a section in `references/noise-and-fields.md`.
- Sources: Wikipedia, Marching squares; Jamie Wong, Metaballs and Marching Squares.
- Checked: `--selftest` 11/11. 16-case table 0111121111211110; radius-13 circle max error 0.0078 cells (midpoints 0.498), area 555.07 vs 555.72, length 83.54 vs 83.57 (midpoints 87.84); every loop closed on a padded terrain, segments = crossed edges; even-odd fill vs bilinear threshold IoU 0.980; levels 0.50 and 0.52 share no point; metaball outline f = 1 +- 0.0085, two balls merge between gaps 24 and 20 (theory 22.6); the corner-average saddle rule matched the true centre in 84 of 129 terrain saddles (fixed choices 62 and 67, our measurement); 9 levels of 601^2 in 0.3 s; render stddev 51.7.
- Coverage: new verified row (only a GLSL metaball shader before). Untested: marching cubes (3D), smooth shader isolines, plotter output.

## 2026-12-18: TSP art (a picture as one continuous plotter line)
- Added: `skills/plotter-svg/examples/tsp_art.py` (weighted Voronoi stippling with jump flooding, Hilbert-order start, 2-opt with neighbour lists, closed cubic B-spline version, `--image` for your own picture); a `tsp_art` job and self-test in the skill's verify.sh; example, gotcha and verification lines in SKILL.md; a TSP art section in references/techniques.md; `gallery/plotter-svg/tsp_art.svg` and `.png`.
- Sources: Kaplan and Bosch, TSP Art (Bridges 2005); Evil Mad Scientist wiki, TSP art; Wikipedia, 2-opt.
- Checked: `--selftest` 11/11. Lloyd move 0.51 -> 0 px; jump flooding = brute force on 99.99% of pixels; 0 of 900 points on white paper; points per block vs darkness r = 0.985; nearest-neighbour spread 0.58 -> 0.44 (our measurement); random 34355 / Hilbert 2331 / 2-opt 2096 px; a second 2-opt run finds nothing; crossings 44 -> 0; 2-opt exact on 18 of 20 random 8-city tours, worst 0.8% (our measurement); B-spline turn per sample 61 -> 23 degrees from 6 to 24 samples while the polygon has 157-degree corners; SVG has one closed path per pen and is identical on two runs.
- Coverage: new verified row (no mention before). `--image` ran on a drawn test PNG. Untested: Lin-Kernighan / Concorde, a photograph, line width from cell size, a physical plot.

## 2026-12-18: Space-filling curves (Hilbert, Moore, Peano, Z-order, Gosper)
- Added: `skills/generative-algorithms/examples/space_filling_curves.py` (Hilbert and Peano by copying and mirroring numpy arrays, Moore and Gosper L-systems, Z-order bit interleaving, error diffusion along the Hilbert order); a Pick-the-job row, gotcha and changelog entry in SKILL.md; a section in references/geometry-and-sampling.md; `gallery/generative-algorithms/space_filling_curves.png`. Before this the repo had only a JS turtle Hilbert in web-2d-and-cad and one passing mention.
- Sources: Wikipedia, Hilbert curve; Moore curve; Z-order curve; Gosper curve; Forbes, L-systems course notes (Gosper productions).
- Checked: `--selftest` 11/11. Hilbert orders 1..8 and Peano 1..5 cover their grids once with unit steps; Moore k = 1..6 covers 4..128 grids and closes; Z-order matches bit interleaving, 8191 of 16383 steps jump, longest 127; sliding-window boxes Hilbert 1.43-1.46x vs Z-order 2.66-2.79x (our measurement); aligned 8x8 blocks are single index runs in Hilbert and Z-order but not row-major; Hilbert-order error diffusion keeps every 8x8 block within 0.956 px vs 3.249 for row-major (our measurement); Gosper orders 1..5 have 7^n steps and no repeated point, end at sqrt(7)^n, turn 19.107 degrees per order = atan(sqrt(3)/5) (our measurement).
- Coverage: new verified row. Untested: 3D Hilbert, Hilbert order for non-square rectangles, plotter output.

## 2026-12-18: Dragon curves (paper folding)
- Added: `skills/generative-algorithms/examples/dragon_curve.py` (Heighway dragon from the paperfolding sequence in numpy, four dragons around a point, twindragon and terdragon L-systems); a Pick-the-job row, gotcha and changelog entry in SKILL.md; a section in references/geometry-and-sampling.md; `gallery/generative-algorithms/dragon_curve.png`.
- Sources: Wikipedia, Dragon curve; Wikipedia, Regular paperfolding sequence.
- Checked: `--selftest` 11/11. Lowest-set-bit rule, fold-and-reverse and substitution give the same 4095 turns (RRLRRLLRRRLLRLL..., as on Wikipedia); longest run 3; no edge reused up to order 16; 6727 double points and 0 crossings at order 14; end distance sqrt(2)^n; inside squares 0.436 of 2^n at n = 16, 0.4997 with boundary/4 added (our measurement); boundary 9859 -> 16769 edges (ratio 1.70, dimension about 1.53, our measurement); four order-12 dragons disjoint and covering all 610 edges within radius 10; twindragon closes after 2048 steps; terdragon 2187 steps, end at 3^3.5.
- Coverage: new verified row (no mention before). Untested: Levy C curve, other folding sequences, plotter output.

## 2026-12-18: Penrose tilings from de Bruijn's pentagrid
- Added: `skills/generative-algorithms/examples/penrose_pentagrid.py` (pentagrid -> P3 thick/thin rhombs, symmetric and random offsets, cut and project check, five-wave quasicrystal interference); a Pick-the-job row, gotcha and changelog entry in SKILL.md; a section in references/geometry-and-sampling.md; `gallery/generative-algorithms/penrose_pentagrid.png`. Penrose tilings had only a one-line mention before.
- Sources: David Austin, Penrose Tilings Tied up in Ribbons (AMS Feature Column); Wikipedia, Penrose tiling; preface of D'Andrea, A Guide to Penrose Tilings.
- Checked: `--selftest` 11/11. Unit rhombs with 36/72/108/144 corners, area ratio phi to 1e-9; 2931 thick / 1816 thin = 1.614; edges shared by exactly two rhombs; 600 random points each in exactly one rhomb; sum gamma 0 gives 7 vertex kinds (Wikipedia's number) and vertex index 1..4, sum 0.3 gives 11 kinds and 1..5 (our measurement); equal offsets give exact fivefold symmetry; best translation matches 57% of vertices; perpendicular image radius 1.80 -> 1.85 while the patch doubles; five waves 10-fold symmetric to 5e-14.
- Coverage: new verified row. Untested: kite-and-dart (P2), deflation/substitution, 7- and 8-fold multigrids.

## 2026-12-18: Abelian sandpiles (chip-firing)
- Added: `skills/generative-algorithms/examples/sandpile.py` (batch toppling with numpy, odometer, Dhar's burning test, sandpile group identity and inverses, one-cell fractal pile, random driving and avalanches); a Pick-the-job row, gotcha and changelog entry in SKILL.md; a section in references/geometry-and-sampling.md; `gallery/generative-algorithms/sandpile.png`.
- Sources: Meester, Redig and Znamenski, The Abelian sandpile; a mathematical introduction (arXiv cond-mat/0301481); the Sage sandpile tutorial (math.ucdavis.edu).
- Checked: `--selftest` 11/11. Three random serial orders give the batch result and odometer; final = start - L @ odometer; recurrent counts 192 (2x2) and 2415 (2x3) equal det of the reduced Laplacian; burning test equals 'reachable from the full pile'; the 20x30 identity acts as zero and 5 inverses check out; one-cell piles are D4 symmetric with diameter ~ N^0.48; a pile of 2^14 keeps every grain at 2.20 per cell inside its outline; a driven 48x48 pile ends recurrent at mean height 2.106 with avalanches up to 5381 topplings.
- Coverage: new verified row (no mention before). Untested: hexagonal or torus graphs, GPU version.

## 2026-12-18: Islamic star patterns (Hankin's polygons-in-contact method)
- Added: `skills/generative-algorithms/examples/islamic_star.py` (four regular tilings, rays at the contact angle from every edge midpoint, Kaplan's greedy pairing, strands, over-under interlacing as a parity problem, parquet deformation); a Pick-the-job row, gotcha and changelog in SKILL.md; a section in `references/geometry-and-sampling.md`; self-test and render in `scripts/verify.sh`.
- Sources: Kaplan, Islamic star patterns from polygons in contact (GI 2005); Kaplan's star patterns page.
- Checked: `--selftest` 11/11. Tilings fill each lattice cell exactly; star tips match d = (a - s sin theta)/cos phi to 5.5e-7; theta near 0 / 90 gives vertex / centre; all of Kaplan's example angles pair every ray inside its tile; 58 straight strands from 600 segments; nodes are tips or 4-way X's; 8-fold octagon motif; 0 interlacing conflicts on all four tilings; no crossings inside tiles at 7 angles; a 4.8.8 theta ramp drifts 22.8 -> 67.2 degrees with all rays paired, while squares leave 10 unpaired.
- Coverage: new verified row (no mention before). Untested: rosette transform, second pass, girih/Altair tilings, SVG output.

## 2026-12-18: Computational string art (thread portraits)
- Added: `skills/generative-algorithms/examples/string_art.py` (pins on a ring, super-sampled canvas with clamped overlap, error-driven greedy that winds one continuous thread, darkest-line shortcut, importance map); a Pick-the-job row, gotcha and changelog in SKILL.md; a section in `references/geometry-and-sampling.md`; self-test and render in `scripts/verify.sh`.
- Sources: Birsak et al. 2018 (TU Wien preprint), Demoussel, Larboulette and Dattatreya, Bridges 2022.
- Checked: `--selftest` 11/11. 2016 chords for 64 pins; gap-free chords; opaque overlap idempotent, 30% stacks then clamps; least squares puts 48% of 496 weights outside [0, 1]; ss = 1/2/4 give 2/5/16 greys and RMS 0.351/0.238/0.204; greedy monotone, stops at 61 chords; 30% thread 173 chords, RMS 0.166; pale image: greedy stops at 12 chords (0.116), darkest-line 0.682 at 400 but 0.115 cut at 12; eye weight 20 halves eye RMS; one thread, 2 odd pins.
- Coverage: new verified row (only a passing mention before). Untested: real photos, Birsak's remove step and wrap sides, colour, winding by machine.

## 2026-12-18: Harmonographs (damped pendulum drawings)
- Added: `skills/generative-algorithms/examples/harmonograph.py` (lateral harmonographs with one or two pendulums per axis, an optional rotary term, additive-ink rendering, an RK4 pendulum for period checks); a Pick-the-job row, gotcha and changelog in SKILL.md; a section in `references/geometry-and-sampling.md`; self-test and render in `scripts/verify.sh`.
- Sources: Wikipedia on the harmonograph, Keith Peters' Coding Curves 05 (harmonographs).
- Checked: `--selftest` 10/10. Undamped 1:1 ellipse area pi A B |sin dphi| for 0, 0.5, pi/2; 3:2 closes after 2pi, gap 2.00 after pi; fitted decay 0.013000 for d = 0.013; detuning 0.01 brings the line back every 314.2 (pi/delta); A = 390 px, d = 0.001 puts 93.3% of 10 million points under half a pixel after t = 6659; lateral = two counter-rotating circles to 5e-15; small-swing period 2.00622 s vs 2.00607 and 4:9 lengths give exactly 1.5; a 30-degree swing is 1.01741x, equal to the elliptic-integral series; pen stays inside the summed envelope.
- Coverage: new verified row (only mentioned before as untested). Untested: p5.js or plotter SVG version, pintographs, friction in real machines.

## 2026-12-18: Gielis superformula (2D and 3D supershapes)
- Added: `skills/generative-algorithms/examples/superformula.py` (the superformula, a log-space form for huge exponents, closing length for integer and rational m, the 3D supershape as a spherical product with a painter's-algorithm render); a Pick-the-job row, gotcha and changelog in SKILL.md; a section in `references/geometry-and-sampling.md`; self-test and render in `scripts/verify.sh`.
- Sources: Paul Bourke's Supershapes page, Wikipedia on the superformula and on the superellipse.
- Checked: `--selftest` 12/12. Circles exact; m = 4, n1 = n2 = n3 = n equals |x/a|^n + |y/b|^n = 1 to 3e-15; polar area = gamma formula (Piet Hein 4.057122); m-fold symmetry holds only with n2 = n3 (else period 4pi/m: m = 5 closes after 2 turns, m = 6 looks 3-fold); m = 7/6 closes after 6 vs 12 turns; 60% NaN without abs; n = 4000 gives 988 infinite samples directly, none in log space; starfish arms 1.23 -> 181; sphere and cube volumes 4.1869 / 7.995.
- Coverage: new verified row (no mention before). Correction to a common claim: Bourke's 2pi/m sectors and 12pi for m = 7/6 assume n2 = n3 and a = b. Untested: mesh export, toroidal variant, shader version.

## 2026-12-18: Fourier epicycles (drawing with circles) and spirographs
- Added: `skills/generative-algorithms/examples/fourier_epicycles.py` (naive DFT of a closed path z = x + iy, arms with signed frequency drawn largest first, arc-length resampling of a mouse-like path, square-wave Gibbs ringing with Lanczos sigma, x/y real DFTs vs one complex DFT, spirographs as two arms); a Pick-the-job row, gotcha and changelog in SKILL.md; a section in `references/geometry-and-sampling.md`; self-test and render wired into `scripts/verify.sh`.
- Sources: The Coding Train challenge #130 page, 3Blue1Brown's Fourier series lesson, Wikipedia on the Gibbs phenomenon and on hypotrochoids.
- Checked: `--selftest` 12/12. DFT = FFT / N to 2.3e-15; all arms redraw the samples; unsigned frequencies 0.297 off the star between samples vs 0.006 signed; Parseval gap 2.2e-16 and largest-first wins at every K; move/turn/restart/reverse rules exact; x/y DFTs use 254 arms vs 128; arc-length resampling 0.048 -> 0.026 with 16 arms, pen speed spread 3.38 -> 1.17; square-wave peak 1.1790 at 25/100/400 terms = (2/pi) Si(pi), sigma 1.0237; spirographs close after q turns and a 7/3 one has exactly two DFT arms (+3, -4); R = 2r is an ellipse.
- Coverage: new verified row for Fourier epicycles and spirographs (both had almost no mention before). Untested: a p5.js/canvas version with live mouse input, epitrochoids, harmonographs.

## 2026-12-18: First-order Ambisonics and VBAP for speaker rings, domes and 360 video
- Added: `skills/xr-and-spatial/examples/ambisonics.py` (AmbiX ACN/SN3D encoding, FuMa conversion, yaw rotation, basic and max-rE sampling decoders for a horizontal ring, Gerzon rV/rE, 2-D VBAP, a 4-channel 48 kHz WAV round trip and a decoded 8-speaker render); quick start, workflow, core pattern, gotcha and verification in SKILL.md; an Ambisonics section in `references/stereo-360-dome.md`; step 5b in `scripts/verify.sh`; `gallery/xr-and-spatial/ambisonics.png`.
- Sources: Zotter & Frank, Ambisonics ch. 4; Wikipedia's Ambisonic data exchange formats; YouTube's spatial audio help page; Pulkki's VBAP dissertation.
- Checked: `--selftest` 12/12. Encoding gains exact; FuMa W ratio 1.4142; yaw rotation = re-encode; basic decoder |rV| = 1 aimed at the source; |rE| 2/3 basic and 1/sqrt 2 max-rE at every azimuth (48.2 / 45 deg); rear lobe -0.298 vs -0.133; 3 speakers keep loudness but |rE| varies by 0.50, 4 and 8 keep both (the book's 2N+1 vs 2N+2); VBAP 1.000 on a speaker vs 0.924 midway; WAV channels read back in ACN order; decoded feeds peak as the source passes (worst 9 deg). Our reading: the SN3D form of the ring decoder. Real speakers, binaural and YouTube's injector untested.
- Coverage: the spatial audio row lists Ambisonics and VBAP. textmode.js looked at and skipped again: 0.19.0 needs WebGL2, which headless-gl lacks.

## 2026-12-18: Gesture-over-time recognition with N-dimensional DTW (Wekinator DTW mode / GRT)
- Added: `skills/creative-ml/examples/dtw_gestures.py` (ND-DTW with path-length normalisation and a Sakoe-Chiba band, a classifier that picks each gesture's template and rejection threshold from its takes, min-max or z-normalisation, moving-average downsampling, a sliding-window stream with a hold-off); Quick start, core pattern, gotcha and verification in SKILL.md; a DTW section in `references/techniques.md`; step 4b in `scripts/verify.sh`; `gallery/creative-ml/dtw_gestures.png`.
- Sources: Gillian, Knapp & O'Modhrain, NIME 2011 (ND-DTW paper) and the GRT DTW wiki page.
- Checked: `--selftest` 14/14. Tempo-warped circle 0.051 vs lockstep 0.683; widening the band never raises the cost; an offset costs 0.424 at 30 and 90 samples (raw 12.7 vs 38.2); template = lowest mean distance; tau = mu + 2 sigma with M-2; held-out 0.95; scribbles rejected 1.00 vs 0.00 with no threshold; gamma 0.5/1/2/4 rejects 27/16/4/0 % of real takes; z-norm accepts a 2.5x moved circle that min-max rejects; downsampling by 5 gives 25x fewer cells at the same accuracy; stream 6/6 gestures found once, 0 false, 11 events without the hold-off. Our reading: the paper's formulas; the hold-off and per-gesture window lengths are ours. Real Wekinator and GRT untested.
- Coverage: the ML row now lists the DTW model. Gap queue: only Overtone (blocked) is left, so runs keep taking thin rows.

## 2026-12-18: MadMapper / Resolume-style mesh warp
- Added: `skills/projection-mapping/examples/mesh_warp.py` (a `Mesh` of warp points inside four perspective corners, Linear and Bezier modes, linked and unlinked tangent handles, adding and removing grid lines, Precision as k x k sub-quads); Pick-the-job row, gotcha and verification in SKILL.md; rows in `references/tools.md` and `concepts.md`; a step in `scripts/verify.sh`; `gallery/projection-mapping/mesh_warp.png`.
- Sources: MadMapper "Mesh Warping" guide and Resolume "Output Transformation".
- Checked: `--selftest` 13/13. Perspective centre on the diagonals' crossing vs the corner mean for linear (60 px apart); diagonal straight vs bent 47 px; Bezier with untouched handles equals Linear; linked tangents continuous, unlinked 67 deg; Precision 1/2/4/8 gives 42/12/3.1/0.8 px; on a curved band 4x2 points give Bezier 0.8 px vs Linear 43 px. Our reading: all the maths. The apps themselves untested.
- Coverage: the MadMapper/Resolume row now lists the mesh warp model (the apps stay reference).

## 2026-12-18: Leap Motion / Ultraleap hand data model
- Added: `skills/computer-vision-input/examples/leap_style/leapmodel.py` (synthetic hand shaped like LeapC's LEAP_HAND with digits and bones, pinch/grab measures, a tracker that renews ids after loss, an InteractionBox with clamped and unclamped normalization and the 2D app map, pinch events with hysteresis); SKILL.md usage, gotcha and verification; a Leap section in `references/depth-and-hardware.md`; a step in `scripts/verify.sh`; `gallery/computer-vision-input/leap_hand_model.png`.
- Sources: Ultraleap LeapC reference (LEAP_HAND, LEAP_DIGIT, LEAP_BONE, LeapC Guide) and the Leap Motion developer guide on coordinate systems.
- Checked: `--selftest` 15/15. Open hand pinch 0 / grab 0, fist grab 1.00, pinch distance 89 to 0 mm, zero-length thumb metacarpal, bone chains continuous, thumb on the middle fingertip gives strength 1 at 21 mm index distance, ids renew after a gap, box centre -> (400, 300), one threshold 4 pinch starts vs hysteresis 1. Our reading: strength/grab formulas, bone lengths, box size. A real controller untested.
- Coverage: Leap Motion reference -> partial.

## 2026-12-18: Makey Makey touch-to-key model
- Added: `skills/physical-computing/examples/makey_style/makeymodel.py` (18 high-resistance pull-up inputs with mains hum and hiss, a moving window per input, press above bias+offset and release below bias-offset as settings.h describes, the stock keyCodes map, mouse ramp every 35 loops); SKILL.md usage, gotcha and verification; `references/hardware.md` row; a step in `scripts/verify.sh`; `gallery/physical-computing/makey_touch_keys.png`.
- Sources: SparkFun MaKey MaKey Advanced Guide (programming page), the sparkfun/MaKeyMaKey README, Wikipedia on Makey Makey.
- Checked: `--selftest` 14/14. Defaults give 60%/50% thresholds; a 1 s banana touch is one press and one release within 40 ms; a weak 15 Mohm contact gives 98 presses with no window, 25 with a 32-loop window and 1 with a 40-loop window (two 50 Hz cycles at 1 kHz); a higher bias presses later and releases earlier; the mouse ramps 4 to 10 px. Our reading: the bit-per-sample window, its length, the pull-up value and noise, the ramp formula. A real board untested.
- Coverage: Makey Makey reference -> partial (Leap Motion stays reference).

## 2026-12-17: Notch JavaScript node and exposed parameters as a Python model
- Added: `skills/visual-programming-and-av-tools/examples/notch_style/notchscript.py` (Document / Layer / Node with keyframes and modifiers, a JavaScript-node runtime with Init / Update / OnKeyPress and UpdateContext, SetFloat vs SetEnvelopeValue, an Exposed node with Unique IDs, Read Only, DMX offset and 16-bit channels, CSV export); SKILL.md gotchas, usage and verification; `references/tools.md` row; a step in `scripts/verify.sh`; `gallery/visual-programming-and-av-tools/notch_style_exposed.png`.
- Sources: Notch manual pages on the anatomy of a JS script, UpdateContext, manipulating the scene with JS, SetEnvelopeValue, Exposed Parameters, Expose To Block and Notch Blocks.
- Checked: `--selftest` 12/12. SetFloat lands in the saved project and SetEnvelopeValue doesn't; a host write by Unique ID overrides a script and moves both linked properties; Read Only refuses host writes; DMX offset 100 gives channels 101, 102-103 (16-bit), 104 and a 16-bit step 257 times finer. Our reading: envelope vs keyframe/modifier combination, DMX channel layout and linear mapping. Notch itself untested (commercial, Windows, dongle licence).
- Coverage: Notch Builder reference -> partial.

## 2026-12-17: Unity engine rules as a Python model
- Added: `skills/web-3d-engines-and-dcc/examples/unity_style/unitymodel.py` (Euler ZXY rotation order, Time.deltaTime capped by maximumDeltaTime with the fixed-step clock, MonoBehaviour event order with a mid-frame Instantiate and a `yield return null` coroutine, Mathf.SmoothDamp); SKILL.md gotchas and verification, `references/dcc-tools.md` notes, a step in `scripts/verify.sh`; `gallery/web-3d-engines-and-dcc/unity-time-euler-damp.png`.
- Sources: Unity scripting reference (Transform.eulerAngles, Time.maximumDeltaTime, Time.fixedDeltaTime, Mathf.SmoothDamp, Mathf.PerlinNoise) and manual (Fixed updates, Handling variation in time, Order of execution for event functions). Unity's C# reference source was not read (reference-only licence).
- Checked: `--selftest` 12/12. Euler(90,0,90) on forward is down in Unity's order and +X in XYZ order; FixedUpdate 0/1 per frame at 120 fps and 1/2 at 30 fps, 50 per second; a 1.016 s hitch gives deltaTime 1/3 and 17 fixed steps; SmoothDamp at one smoothTime is 5.93 of 10 (critically damped curve 5.94), maxSpeed 5 caps speed at 4.86/s. Our reading: axis sign conventions, the overshoot guard, fixedDeltaTime default 0.02. Unity itself untested.
- Coverage: Unity reference -> partial.

## 2026-12-17: C4 (iOS, Swift) shapes and animation timing as a Python model
- Added: `skills/native-frameworks/examples/c4_style/c4model.py` (Math helpers, RegularPolygon / Star / Wedge with bounding-box placement, the RegularPolygon setter that rebuilds at width/2, ViewAnimation options and curve bits, ViewAnimation / Sequence / Group on a simulated main run loop); SKILL.md C4 pattern, gotchas and verification; check section 13; `gallery/native-frameworks/c4_shapes_curves.png`.
- Sources: C4iOS README and repository page; C4iOS source (MIT, master cadf156, podspec 3.0.1) read locally; UIViewAnimationOptions values (Microsoft .NET binding page) and Apple's UIView.AnimationOptions page; an Apple developer forum thread on curves with springs; W3C CSS Easing Level 1 for the curve shapes.
- Checked: `--selftest` 11/11. Findings read from the source and made runnable: `.easeInOut` ORs curveEaseIn | curveEaseOut = 0x30000 = curveLinear for view properties; RegularPolygon setters shrink odd-sided or turned polygons (50 -> 45.225 -> 40.907 -> 37.001 for a pentagon); autoreverse without repeat; `random(below:)` traps only for Int.min. Swift/UIKit itself untested (no Xcode); the infinite-repeat completion and the CA curve control points are our reading.
- Coverage: C4 reference -> partial.

## 2026-12-17: NAP Framework data model (JSON resources, hot reload, entities)
- Added: `skills/native-frameworks/examples/nap_style/napdata.py` (resource manager: Objects/Type/mID, pointers by id, embedded objects with generated ids, dependency-first init, cycle and load errors, hot reload that swaps ObjectPtrs and cancels on init failure, device start/stop; scene: entity instances, component dependencies, instance properties, `./` ComponentPtr per instance, update order); `references/nap.md`; SKILL.md NAP pattern, gotchas and verification; check section 12; `gallery/native-frameworks/nap_scene.png`.
- Sources: NAP GitHub readme; docs.nap-framework.tech welcome, manual list, Resource Management, Scene Management, FAQ, ResourceManager class.
- Checked: `--selftest` 11/11 (see SKILL.md Verification); render identical twice and non-blank. A first draft reset the transform in update(), so the orbit declared before it was overwritten every frame: the documented declaration-order update made the planets sit still. Our reading: change detection by property comparison, dependents rebuilt, reverse-order destroy. Real NAP (C++, Vulkan, Napkin) untested.
- Coverage: NAP reference -> partial.

## 2026-12-17: Cinder Timeline (tween sequencing) as a Python model
- Added: `skills/native-frameworks/examples/cinder_style/timeline.py` (Anim + Timeline: apply replaces, appendTo chains, Options delay / callbacks / loop / pingPong / infinite / autoRemove / timelineEnd / appendTo(other, offset), cues, findEndTimeOf, Anim.stop, appendPingPong); SKILL.md Cinder Timeline pattern, gotchas and verification; `references/cinder-nannou-engines.md` Timeline notes; check section 11 in `scripts/check_examples.sh`; `gallery/native-frameworks/cinder_timeline.png`.
- Sources: libcinder.org class reference for Timeline, Tween::Options and TweenBase; the libcinder discourse thread on resetting/restarting timeline animations.
- Checked: `--selftest` 10/10 (apply replaces and starts from the current value, appendTo starts 3/4/6, delay + callbacks once, offset -0.5 overlap and timelineEnd, loop and pingPong values, autoRemove/infinite, single cue, stop + findEndTimeOf, mirrored appendPingPong); render identical twice and non-blank. Our reading: a tween with no start value reads the Anim when it starts; finishFn once on reaching the end. Real Cinder C++ untested (no SDK).
- Coverage: Cinder reference -> partial.

## 2026-12-17 — Quartz Composer-style evaluation (visual-programming-and-av-tools)
- Gap: Quartz Composer was "reference" only (the gap queue has only blocked items).
- Read: Apple's Quartz Composer User Guide (Basic Concepts, glossary) and the Custom Patch Programming Guide
  (execution and time modes, processor examples).
- Added: `examples/quartz_style/qcflow.py` with providers, processors, consumers, rendering layers, macros and
  an Interpolation patch; 10 self-checks with run counts.
- Learned: the rendering layer is the execution order, so Clear must sit below what it should not erase;
  only consumers drive a frame, and a processor nobody pulls never runs.
- Not in the pages read: time bases (parent, local, external) and Iterator; left untested.
- Render: gallery/visual-programming-and-av-tools/quartz_style_layers.png.

## 2026-12-17 — KlakMath-style motion helpers (visual-programming-and-av-tools)
- Gap: only blocked items left in the gap queue, so this run took the Klak row ("reference").
- Read: the npm package page and the jp.keijiro.klak.math 2.1.1 package itself (public domain): CdsTween,
  ExpTween, Noise, XXHash, Rotation.
- Added: `examples/klak_style/klakmath.py`, a Python port with 10 self-checks, including our XXH32 against
  the xxhash package.
- Learned: the exponential tween gives the same value at any frame rate, while the usual per-frame lerp does
  not (0.62 vs 1.00 after 0.2 s at 30 vs 240 fps). The spring keeps velocity through a target jump. KlakMath's
  1D noise repeats the (0, 1) cell on (-1, 0) because it mixes int() and floor().
- Render: gallery/visual-programming-and-av-tools/klak_style_math.png. Unity itself untested.

## 2026-12-17 — Spout-style frame sharing between processes (visual-programming-and-av-tools)
- Gap: Syphon / Spout / NDI was "reference" only. Real Spout needs Windows and a GPU, so this run models the
  part that is the same everywhere: how senders and receivers find each other and agree on frames.
- Read: the Spout2 README and docs index, and Spout's sender/receiver source (BSD-2-Clause) for behaviour.
- Added: `examples/frame_sharing/memshare.py`, a sender in a child process and receivers in the parent over
  POSIX shared memory with a names list, an active sender, frame counting, resize handling and a file lock;
  10 self-checks.
- Learned: a receiver drops its link and reports "updated" when the sender's handle changes, and gives no
  frame until that flag is read; a taken name gets _1; an unnamed receiver jumps to the next active sender.
- Numbers: a 400-frame burst read under the lock gave 332 frames and 0 torn.
- Render: gallery/visual-programming-and-av-tools/spout_style_memshare.png. Real Spout, Syphon, NDI untested.

## 2026-12-17 — vvvv-style spreads and loop regions (visual-programming-and-av-tools)
- Gap: vvvv was "reference" only (next after Isadora). NodeBox already covers list matching, so this run
  takes the part that differs: gamma's loop regions and how they disagree with beta spreading.
- Read: The Gray Book "Loops" and "Regions" pages, the vvvv beta spreads tutorial, and forum threads on Keep
  vs accumulators and on counting inside a loop.
- Added: `examples/vvvv_style/regions.py` with beta spread_node, foreach, repeat, splicers, accumulators,
  Keep, Break and the immutable-counter pitfall; 11 self-checks.
- Learned: beta runs to the longest spread, ForEach to the shortest; Repeat with the longest count restores
  the beta result. Keep never touches accumulators (it used to, and was fixed).
- Not found in the pages read: how process nodes keep per-slice state inside a ForEach; left untested.
- Render: gallery/visual-programming-and-av-tools/vvvv_style_regions.png. vvvv itself untested (Windows).
- Next: Notch, Quartz Composer, Syphon/Spout/NDI if a runnable angle exists; else native-frameworks rows.

## 2026-12-17 — Isadora-style scene show (visual-programming-and-av-tools)
- Gap: Isadora was "reference" only in docs/coverage.md (next after TiXL).
- Read: TroikaTronix's support article on running scenes at once with Activate Scene, and three forum threads
  on link scaling and jump/scene fades.
- Added: `examples/isadora_style/sceneshow.py`, our own scene engine (primary + secondary scenes, Activate and
  Deactivate Scene, Jump with overlapping fades, Enter Scene Trigger, Broadcaster/Listener, Wave Generator,
  link scaling, additive/above compositing), 10 self-checks.
- Learned: the failure modes are about state that outlives a scene: a secondary scene runs until something
  turns it off and Deactivate won't tell you it missed; a Broadcaster that repeats a value stays silent.
- Our choices where the sources are silent: linear overlapping crossfade on a jump, clamping past a range.
- Render: gallery/visual-programming-and-av-tools/isadora_style_scenes.png. Isadora itself untested.
- Next: vvvv spreads, or Notch/Quartz Composer if a runnable angle exists.

## 2026-12-17 — TiXL-style pull evaluation (visual-programming-and-av-tools)
- Gap: TiXL was "reference" only in docs/coverage.md.
- Read: TiXL help "How TiXL works" (evaluation from the output, dirty flags, context, multi-input order, update
  override) and the Tooll 3 operator conventions wiki page.
- Added: `examples/tixl_style/pullgraph.py`, our own pull-evaluated graph with cached outputs and dirty flags,
  Time/Noise/RenderTarget/Ring/Dot/Blend ops, 9 self-checks (pull order, caching, edit locality, unpulled ops,
  'always' mode, shared op once per frame, loop refusal, cached == uncached pixels, context resolution).
- Learned: only time and live inputs dirty things by themselves; anything else changing behind TiXL's back needs
  the update override. The cache ignores the context, so one op pulled at two resolutions in a frame is a trap.
- Render: gallery/visual-programming-and-av-tools/tixl_style_pull.png. TiXL itself untested (Windows, GPU).
- Next: Isadora, vvvv spreads.

## 2026-12-17: Vuo event flow (visual-programming-and-av-tools)
- Gap taken: Vuo was `reference`. vvvv spreads were next on the list, but NodeBox-style list matching already
  covers the same idea, so Vuo's event model (different from cables' triggers and eternal's push) came first.
- `examples/vuo_style/vuoflow.py`: our own engine with pass/wall/door inputs, trigger outputs, event-only cables,
  split-and-join per event, compile-time infinite feedback check, Spin Off Event, Enqueue/Drop throttling with a
  work-time model; demo is a sample-and-hold routed by sign; wired into `scripts/verify.sh`;
  `gallery/visual-programming-and-av-tools/vuo_style_sample_hold.png`.
- Checked (10): join runs once per event, wall stops the event, data behind a wall doesn't move, event-only cable
  carries no data, Count port actions, door routing with a join after it, feedback loop refused / accepted with a
  wall, Spin Off loop 1..5, throttling 60 vs 30 events and 516.7 ms lag, 16 held samples and routing.
- Found: Enqueue on a slow chain lags more every frame; sin(pi) = 1.2e-16 lands on the positive branch.
- Sources: four Vuo manual pages.
- Untested: Vuo itself, real concurrency between triggers, Select Output with an event on Which alone.
- Coverage: Vuo reference -> partial.
- Next candidates: TiXL (pull evaluation with dirty flags), Isadora, vvvv spreads.

## 2026-12-17: cables.gl trigger and value ports (visual-programming-and-av-tools)
- Gap taken: cables was `reference` (one line in tools.md), next on the list after Max.
- `examples/cables_style/cablescore.mjs`: our own Node engine with cables' port API shape (inTrigger/outTrigger,
  inFloat/outNumber, inArray/outArray, onChange/onTriggered, set/trigger), 13 ops, MainLoop per frame, own JSON
  save/load, PNG strip of frames 0/10/20/30; `ring_patch.json`; wired into `scripts/verify.sh`;
  `gallery/visual-programming-and-av-tools/cables_style_ring.png`.
- Checked (13): depth-first link order and relink order, stack depth, equal-value skip vs changeAlways vs arrays,
  undefined to null, push through links, unlink restores the typed value / null, crash handling for triggers and
  onChange, trigger/value links refused, one-frame lag from trigger order, 24 circle centres, JSON round trip.
- Found: in cables a value is only seen by ops triggered after the op that set it, so Sequence order decides
  whether a frame uses this frame's or last frame's value; relinking silently changes the order.
- Sources: four cables docs pages and the core_port.js jsdoc page.
- Untested: cables.gl itself, its real op library, WebGL ops and its patch file format.
- Coverage: cables reference -> partial.
- Next candidates: vvvv-style spreads, Isadora/Vuo, TiXL.

## 2026-12-17: Max .maxpat from code (visual-programming-and-av-tools)
- Gap taken: Max was `reference`, and .maxpat generation was "described only" in the skill.
- `examples/maxpat/maxpatgen.py`: builds patches in code (`add`, `connect`, layered layout), writes .maxpat JSON in
  the shape Max 6.0.8 saves, `check_maxpat()` for any .maxpat, and `simulate()` that reads the file back and runs
  loadbang, message, number/flonum, slider, scale, cycle~, *~, mtof~ and ezdac~ offline; wired into
  `scripts/verify.sh`; `gallery/visual-programming-and-av-tools/maxpat_patch.png`.
- Checked (10, plus 1 with `--samples`): file shape and keys, clean check, layout, 4 refusals, 4 problems found in a
  broken copy, 220.000 / 329.601 Hz from the read-back file, slider gain 0.5039 vs default 0.2, same bytes twice;
  three real Max 6.0.8 patches: 114 boxes, all counts agree with the table.
- Found: there is no public .maxpat spec; counts have to come from files Max saved (`scale` has 6 inlets).
- Not done: installing py2max from PyPI for a cross-check was blocked here, so it is only cited.
- Sources: the Cycling '74 forum thread, the py2max README, three .maxpat files.
- Untested: opening the files in Max, newer Max versions' extra keys, Max's own object behaviour.
- Coverage: Max reference -> partial.
- Next candidates: cables.gl op patterns, vvvv-style spreads, Isadora/Vuo.

## 2026-12-17: Teensy Audio Library patches (physical-computing)
- Gap taken: the Teensy row was `reference`. The Teensy Audio Library's scheduling rules decide latency and
  memory on a real build, and none of that was in the repo.
- `examples/teensy_audio/teensy_audio_sim.py`: our own host simulator of the documented rules (128-sample int16
  blocks, update() in creation order, fan-out shared, one cord per input with the last one winning, backward
  cords one block late, NULL as silence, a fixed AudioMemory pool with usage, peak and failed allocations,
  writable receive copying a shared block) with waveform, mixer, amp, envelope, delay, peak and output objects;
  a demo patch (two oscillators, envelope, 180 ms echo fed back through a backward cord); `to_cpp()` writes the
  Arduino sketch; wired into `scripts/verify.sh`; `gallery/physical-computing/teensy_audio_patch.png`.
- Checked (13): block length; 440 Hz sine; fan-out sharing and when a writable receiver copies; last-cord-wins;
  empty mixer; latency 0/128/384 by creation order; feedback taps halving every 128 samples; AudioMemory(67)
  clean vs 66 with 336 failed allocations; no leaked blocks; clipping not wrapping; 100 ms delay at sample 4410;
  sketch shape plus `g++ -fsyntax-only`; repeatable output.
- Found: whether a writable receiver copies depends on whether earlier-created readers already released the
  block, so the same patch can need one more block if the amp is created first.
- Sources: PJRC's Audio Connections & Memory, Creating New Audio Objects and Teensy Audio Library pages.
- Untested: the real Audio library, a Teensy board and core, the Design Tool's export, the real objects' maths.
- Coverage: Teensy reference -> partial.
- Next candidates: cables.gl op patterns, vvvv-style spreads, Max .maxpat generation.

## 2026-12-17: NodeBox-style list matching (visual-programming-and-av-tools)
- Gap taken: the named gap queue is empty apart from blocked real-browser checks, so I took the NodeBox
  `reference` row. Its core idea, implicit iteration with list matching, was not in the repo.
- `examples/nodebox_style/nbnet.py`: a small engine for NodeBox-style networks in JSON (Point/Path geometry,
  value ports and list ports, lazy pull from the rendered node with a per-evaluation cache, list matching that
  runs as often as the longest list and wraps the shorter ones, results flattened one level) with 19 node types
  (grid, ellipse, rect, colorize, translate, rotate, scale, wiggle, connect, range, sample, random_numbers, count,
  slice, shuffle, combine, hsb_color, distance, wave), SVG and PNG output; `poster.json` draws a 16x16 ripple of
  dots in 5 cycled hues with a line through the grid; wired into `scripts/verify.sh`;
  `gallery/visual-programming-and-av-tools/nodebox_style_poster.png`.
- Checked (15): run counts for 3x3 and 10x10 grids; 5 shapes x 3 colours gives red, green, blue, red, green;
  unneeded nodes never run; 10 ellipses with 10/9/5/2/1 sizes; count and slice take the whole list once; a
  shared upstream runs once; empty list gives 0 runs; wiggle scopes and seed repeatability; unknown node,
  port and cycles refused; poster path count, one SVG path per path, same output twice. Four separate runs
  gave the same PNG.
- Sources: NodeBox 3 concepts, geometry and node reference pages (ideas only, no code copied).
- Untested: the NodeBox 3 app, .ndbx files, subnetworks and its own random streams.
- Coverage: NodeBox reference -> partial.
- Next candidates: cables.gl op patterns, Teensy (physical-computing), vvvv-style spreads.

## 2026-12-17: OSCQuery (visual-programming-and-av-tools)
- Gap taken: the named gap queue was empty, so I took a `reference` row that can run here (ossia score). Its
  open parameter-discovery protocol, OSCQuery, was not in the repo at all.
- `examples/oscquery/oscquery_host.py`: OSCQuery host for a ring sketch (HTTP JSON namespace, attribute queries,
  HOST_INFO, OSC over UDP with RANGE / CLIPMODE / VALS, websocket LISTEN / IGNORE / PATH_ADDED and binary OSC
  frames) and a client that builds a control panel from TYPE / RANGE / ACCESS and renders the sketch from the
  values it reads back; `--serve` for real controllers; wired into `scripts/verify.sh`;
  `gallery/visual-programming-and-av-tools/oscquery_panel.png`.
- Checked (20): HOST_INFO ports; tree FULL_PATHs and subtree equality; single-attribute queries; status codes
  404/400/204 and a dropped fragment; JSON type mapping; float32 landing (0.3 -> 0.30000001192092896); CLIPMODE
  both vs none; per-element `ff` clipping; VALS enum rejection; read-only and wrong-type writes ignored; `r`
  colour; `N` bang; LISTEN gives exactly 1 frame; IGNORE; PATH_ADDED; OSC over the websocket; 12 widgets of 8
  kinds; same sketch twice. 6 full runs gave the same PNG.
- Found on the way: the proposal gives both 204 and 400 for an unsupported attribute (I answer 400); newer
  python-osc sends a handler's return value back as a reply message, so a default handler that returns a bool
  makes it try to build a message with address True; python-osc packs `r` as one 32-bit int, not a tuple;
  urllib drops `#fragment` before sending, so the fragment rule needs a raw request to test.
- Untested: real controllers (ossia score, VDMX OSCQuery Browser, TouchDesigner, Chataigne), zeroconf
  `_oscjson._tcp` advertising, TCP / CRITICAL, OVERLOADS, EXTENDED_TYPE, PATH_REMOVED / PATH_RENAMED.
- Sources: github.com/Vidvox/OSCQueryProposal (README).
- Coverage: "ossia score" reference -> partial.
- Next in the gap queue: another `reference` row that can run here (candidates: cables, NodeBox, Teensy).

## 2026-12-17: gpiozero render claim fixed (physical-computing)
- Gap taken: first item on my queue; SKILL.md said the gpiozero PNG "renders the same twice", but full
  verify runs kept changing `gallery/physical-computing/gpiozero_mock_rig.png`.
- Found: the only changing panel is the HC-SR04 one, which draws raw echo widths from MockTriggerPin's echo
  thread. Cause 1: a ping in flight when `echo_time` changes finishes with the old width, so the step landed one
  bar late in 1 of 6 runs. Cause 2: an isolated late echo (thread scheduling) reads 0.1 to 0.2 m long.
- Changed: `examples/gpiozero_mock_rig.py` aligns the plot on the first near ping and checks that at most one
  in-flight ping kept the old width (17 checks now). Late echoes are left visible on purpose (they are the
  software-timing error gpiozero warns about), and SKILL.md now says so instead of claiming a stable PNG.
- Checked: 8 runs one at a time: 7 identical to the committed PNG, 1 with a late far echo (0.9 m); 12 runs 4 at
  a time: 11 identical, 1 with a late near echo (0.3 m). All 17 checks passed in all 20 runs, and the full
  verify-all run left the committed PNG unchanged for the first time.
- Sources: none new (behaviour measured from gpiozero 2.0.1 MockFactory runs here).
- Coverage: no row changed (Raspberry Pi row already says MockFactory only).
- Next in the gap queue: pick new gaps from awesome-creative-coding.

## 2026-12-17: Mandelbulb (glsl-shaders)
- Gap taken: next item on my gap list; the Mandelbulb (distance-estimated 3D fractals) was not in the repo.
- `examples/mandelbulb.frag`: power-8 triplex iteration, scalar-derivative distance estimate, bounding-sphere
  clip, distance-scaled hit threshold, orbit-trap colour, soft shadow, ACES; `scripts/check_mandelbulb.py` (numpy
  copy of the estimate and tracer, run from `verify.sh`); a "Distance-estimated fractals" section in
  `references/raymarching.md`; `gallery/glsl-shaders/mandelbulb.png`.
- Checked (10): triplex power identities; set bound radius 1.095 < 1.25; 7-fold and y-mirror symmetry (no 8-fold,
  no z-mirror); estimate grows away from the surface; 0 set points inside the promised ball for 2811 points with
  estimate > 3e-3; no tunnelling on 400 rays; iteration convergence; hits on the surface; normals face the viewer;
  shader hit mask vs numpy 99.99%. The shader also passes ES 1.00/3.00, four port wrappers and the HLSL round trip.
- Found on the way: points whose orbit has not escaped in 10 steps get an estimate <= 0 (40 of 3000 outside
  points), and tiny positive estimates (< 3e-3) can still have set points inside their ball, so the hit threshold
  must stay above that; the power-8 bulb has 7-fold symmetry (2pi/(n-1)), not 8-fold. iquilezles.org refused
  automated reading, so its article was not used.
- Untested: other powers, Mandelbox and Julia bulbs, trig-free polynomial power, gradient or Jacobian estimates.
- Sources: MathWorld "Mandelbulb", Hvidtfeldt "Distance Estimated 3D Fractals (V)", Wikipedia "Mandelbulb".
- Coverage: new row "Mandelbulb" (verified).
- Next in the gap queue: fix the gpiozero "renders the same twice" claim; then pick new gaps from awesome-creative-coding.

## 2026-12-17: Photomosaics (generative-algorithms)
- Gap taken: next item on my gap list; photomosaics were not in the repo.
- `examples/photomosaic.py`: generated tile pool (gradients, discs, stripes, checkers, splits, blobs) and a
  generated target scene, k x k colour signatures, nearest / greedy / optimal no-repeat matching with my own
  Hungarian solver, shift-and-scale colour correction, a `--target` / `--tiles-dir` CLI for real images; a
  "Photomosaics" section in `references/geometry-and-sampling.md`; `gallery/generative-algorithms/photomosaic.png`.
- Checked (10): cost matrix vs direct distances; signatures; solver equals brute force on 20 small problems;
  nearest 53.88 <= optimal 225.47 <= greedy 307.39 on 432 cells x 600 tiles; optimum stable under 2000 swaps;
  3x3 signature MSE 0.0340 vs mean colour 0.0398; correction exact to 6.8e-15 and in range; MSE falls with the
  correction amount; cell-mean correlation 0.807 raw, 0.966 corrected, 0.024 random; render repeats.
- Found on the way: nearest matching used only 38 distinct tiles for 432 cells (flat bands); a no-repeat
  mosaic with a pool that misses the target's colours reads noisy (correlation 0.807) until colour correction.
- Untested: real photo pools, Lab or wavelet signatures, neighbour-repeat penalties, non-grid cells, video.
- Sources: Finkelstein & Range "Image Mosaics" (Princeton TR-574-98), Wolfram blog "Making Photo Mosaics".
- Coverage: new row "Photomosaics" (verified).
- Next in the gap queue: Mandelbulb; also fix the gpiozero "renders the same twice" claim.

## 2026-12-17: Hyperbolic tilings in the Poincaré disc (generative-algorithms)
- Gap taken: next item on my gap list; hyperbolic {p,q} tilings (Escher Circle Limit look) were not in the repo.
- `examples/hyperbolic_tiling.py`: per-pixel fold into the fundamental triangle (two straight mirrors and one
  geodesic circle), colour by reflection and inversion counts, edge lines anti-aliased by the conformal
  factor, Mobius panning, a breadth-first tile counter; a "Hyperbolic tilings" section in
  `references/geometry-and-sampling.md`; `gallery/generative-algorithms/hyperbolic_tiling.png`
  ({7,3}, {5,4}, {4,5}, {3,8} and a panned {7,3}).
- Checked (10): only (p-2)(q-2) > 4 accepted; mirror circle orthogonal to the rim (4.4e-16); vertex angle
  pi/q and cosh(OV) = cot(pi/p)cot(pi/q) (4.4e-16); inversion keeps hyperbolic distance (8.0e-15); 70536
  pixels fold home in at most 51 reflections; {7,3} triangle area 0.07488 vs Gauss-Bonnet 0.07480; colours
  agree after 2pi/7 and 2pi/3 turns; {7,3} layers 1, 7, 21, 56, 147, 385 (ratio 2.619 vs 2.618); panned
  render identical twice.
- Found on the way: colouring by the fold's inversion count is not a tile invariant (a heptagon can show two
  colours), so the docs call it decorative; the CLI now refuses non-hyperbolic {p,q} with a message instead
  of a traceback.
- Untested: Escher-style motif warping, a GPU shader, uniform tilings, half-plane and Klein models, a proper
  tile colouring.
- Sources: hypertiling paper (ar5iv 2309.10844), hypertiling edge-reflections docs page.
- Coverage: new row "Hyperbolic tilings" (verified).
- Next in the gap queue: photomosaic, Mandelbulb; also fix the gpiozero "renders the same twice" claim.

## 2026-12-17: Chladni figures (generative-algorithms)
- Gap taken: next item on my gap list; Chladni figures / cymatics were not in the repo.
- `examples/chladni.py`: square-plate figures (both sign families), disc modes from Bessel functions computed
  by Bessel's integral (no scipy), sand drawn by a random walk with step ~ local amplitude, a nodal-domain
  counter; a "Chladni figures" section in `references/noise-and-fields.md`;
  `gallery/generative-algorithms/chladni.png` (8 square figures, 4 disc modes).
- Checked (10): sign flip on swapping n and m, n = m blank; diagonal nodal lines; membrane eigenvalue
  pi^2 (n^2 + m^2) within 2.1e-4; zero slope at the edges; domain counter n x m on sine products; domains
  rise with mode number; Bessel zeros match tables to 1e-9; J3 disc mode has 1 nodal circle and 3
  diameters; grains end at mean |u| 0.025 vs 0.298 uniform and 0.300 for the same walk on a flat plate; more
  steps settle further; seeds repeat.
- Found on the way: a one-sided first difference at the edge is O(h), not 0, so the free-edge check uses a
  second-order formula; the walk called the disc field (Bessel integral) every step and was slow, so the
  field is sampled once on a 512 grid and looked up bilinearly (render 9 s).
- Untested: true plate (biharmonic) modes, free circular plates, sound-driven or GPU versions.
- Sources: Paul Bourke's Chladni page; Wolfram Function Repository ChladniFigure; Wikipedia, Ernst Chladni.
- Coverage: new row "Chladni figures (cymatics, nodal lines of plates)", verified.
- Next in the gap queue: hyperbolic tilings, photomosaic, Mandelbulb.

## 2026-12-17: Particle life, Ventrella's Clusters (generative-algorithms)
- Gap taken: next item on my gap list; particle life (typed particles with an asymmetric attraction
  matrix) was not in the repo.
- `examples/particle_life.py`: tent force kernel with short-range repulsion, species-by-species matrix,
  friction half-life, torus with shortest-wrap distances, chunked O(n^2) forces in numpy; a "Particle
  life" section in `references/agents-and-growth.md`; `gallery/generative-algorithms/particle_life.png`
  (kernel and matrix, three random-matrix worlds with motion trails).
- Checked (10): kernel values and continuity; forces equal a double loop; momentum stays 0 for a symmetric
  matrix and not for an asymmetric one; a chasing pair keeps 0.6 rmax apart and swims at exactly
  F dt / (1 - friction); half-life; Clark-Evans ratio for attraction, sparse and dense repulsion; species
  sort 0.34 -> 1.00; torus shift commutes; dt halving changes little; seeds repeat.
- Found on the way: pure repulsion at 500 particles clumped (Clark-Evans 0.42) instead of spreading; the
  kernel's zero force at beta lets dense particles pack, so the check now covers sparse and dense cases.
  The first render took 97 s; splitting x and y and smaller chunks brought 3 x 700 particles to 21 s.
- Untested: Ventrella's delays and per-pair view horizons, GPU or p5.js versions, a spatial grid.
- Sources: Ventrella's Clusters introduction; a particle-life write-up on zong4.github.io (formulas only).
- Coverage: new row "Particle life (Ventrella's Clusters, attraction matrix)", verified.
- Next in the gap queue: Chladni figures, hyperbolic tilings, photomosaic, Mandelbulb.

## 2026-12-17: Hydraulic erosion of terrain, droplet model (generative-algorithms)
- Gap taken: next item on my own gap list; terrain erosion was not in the repo (terrain only appeared as a
  use of fBm noise).
- `examples/hydraulic_erosion.py`: droplet erosion after Beyer's thesis (bilinear gradient, inertia,
  capacity with a minimum slope, deposit bilinearly, erode with a round brush, evaporation, speed from
  the height drop), droplets moved in numpy batches, D8 flow accumulation, `--heightmap` for any greyscale
  image; a "Hydraulic erosion" section in `references/noise-and-fields.md`;
  `gallery/generative-algorithms/hydraulic_erosion.png` (before, after 60k droplets, height change, drainage).
- Checked (10): gradient exact on a plane; brush cell counts equal the lattice count and weights sum to 1;
  flat map unchanged; terrain lost equals sediment carried off or held (4.5e-13); droplets only go downhill
  on a tilted plane; eroded cells start higher (0.535) than filled ones (0.261); Gini of flow accumulation
  0.615 -> 0.825, above Gaussian blurs (0.731 / 0.763) that also fill pits; pits 703 -> 135; capacity
  2 / 8 / 32 moves 472 / 780 / 1149 and radius 3 is smoother than radius 1; batches of 1000 match one at a
  time (437 vs 440, rank correlation 0.85) and a seed repeats bit for bit.
- Found on the way: my first "erosion follows drainage" check failed (rank correlation -0.31) because
  existing valleys fill with sediment; erosion also removes pits like any blur, so the check now compares
  how much flow gathers into channels against a blur control. Most eroded sediment is still carried when a
  droplet dies at 32 steps, so the example keeps a ledger.
- Untested: comparison with erodr's own output (not built), GPU or pipe-model erosion, thermal erosion.
- Sources: UIUC CS 418 erosion notes; erodr README (MIT, read only).
- Coverage: new row "Hydraulic erosion (droplet model, terrain heightmaps)", verified.
- Next in the gap queue: particle life, Chladni figures, hyperbolic tilings, photomosaic, Mandelbulb.

## 2026-12-16: Slit-scan and time displacement (computer-vision-input)
- Gap taken: next missing technique on the list; slit-scan (strip photos, per-pixel delay maps) was not in
  the repo.
- `examples/slit_scan.py`: strip photograph, time displacement with any delay map (rows, radius, image),
  fractional delays by blending, a streaming ring-buffer `SlitScanner` for live cameras, `--video` for any
  clip OpenCV reads; `references/slit-scan.md`; `gallery/computer-vision-input/slit_scan.png`.
- Checked (10): strip widths 24/12/6/12 = 24 / speed; photo-finish frames equal ground truth; still rows are
  streaks; the front shows first (right-movers mirrored); D = 0 and D = 17 exact; rolling-shutter lean
  -1.500 px/row = -v k; ring buffer of 57 frames equals the whole-clip version; blending cuts row seams
  24.9 -> 9.2; MJPG AVI round trip through OpenCV within 1.24 levels; propeller blade angles spread
  3.56 -> 40.4 deg under a rolling shutter.
- Found on the way: the first lean test wrapped the bar around the 320 px frame and fitted nonsense; a
  straight-line fit on the rolling-shutter blades failed because they break into fragments, so the check
  measures the spread of blade angles around the hub instead.
- Untested: a live webcam, a real rolling-shutter camera, p5.js and shader versions (described only).
- Sources: Golan Levin's informal catalogue of slit-scan video artworks; Wikipedia, Strip photography.
- Coverage: new slit-scan row.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; next missing
  techniques that run here: hydraulic erosion, particle life, Chladni figures.

## 2026-12-16: Lenia, continuous cellular automata (generative-algorithms)
- Gap taken: the queue holds only blocked items; Lenia (Bert Chan's smooth, continuous Game of Life) was not
  in the repo.
- `examples/lenia.py`: ring kernel and growth map from the paper, FFT convolution, Game of Life as the R = T = 1
  case, a seed search for moving creatures, and a 5-panel render (kernel, growth map, glider trail, the
  glider's mu/sigma niche, soups at three mu). Section in `references/grids-and-patterns.md`;
  `gallery/generative-algorithms/lenia.png`.
- Checked (10): kernel sum, zeros and ring peaks (also two rings, beta 1 and 1/2); G(mu) = 1; FFT equals a
  direct sum; 100 Life steps identical to B3/S23; rotation and mirror commute with 60 steps; the seed-354
  glider keeps mass 71.1 (0.19% spread) at 0.615 px/step; two more seeds grow the same creature; it dies at
  mu 0.17 / sigma 0.013 and fills the world at mu 0.11 / sigma 0.025; scaled 1.5x and 2x with R it keeps
  speed/R 0.0473 and mass x f^2; it lives at T 5 to 35 and dies at T 40.
- Found on the way: isolated squares of uniform noise always died; only smooth random blobs (low-passed noise
  in a cone) grew into gliders, 2 in 400 seeds. Measuring motion over 100 steps hid a glider that wraps half
  the 64-cell world, so the search measures 10-step hops.
- Untested: GPU or shader Lenia, multi-kernel/multi-channel and 3D Lenia, the Orbium data from the Lenia
  project (not used, so our glider is only presumed to be that species).
- Sources: Chan, "Lenia: Biology of Artificial Life" (arXiv 1812.05433); Chan, "Lenia and Expanded Universe"
  (arXiv 2005.03742).
- Coverage: new Lenia row.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; next missing
  techniques that run here: slit-scan, hydraulic erosion, particle life.

## 2026-12-16: Oscilloscope music, drawing with stereo audio (sound-and-livecoding)
- Gap taken: the queue holds only blocked items; oscilloscope music (left channel on X, right on Y) was not
  in the repo at all.
- `examples/oscilloscope_music.py`: Lissajous figures, text from a small stroke font of our own, and a rotating
  wireframe cube turned into a 4 s stereo WAV, plus a phosphor simulator that renders the WAV back.
  `references/oscilloscope-music.md`; `gallery/sound-and-livecoding/oscilloscope_music.png` (5 scope screens).
- Checked (10): channel frequencies and the 1/gcd repeat; a 400-sample frame sounds at 120 Hz (every line a
  multiple); beam-speed spread 0.44 -> 0.023 after resampling by length and phosphor variation 20x -> 1.1x;
  greedy stroke order 4.47 -> 2.73; 2-sample travel glows at 10%; the cube route stays on its edges (15 moves
  for 12 edges); a modelled AC-coupled output pulls an off-centre figure back to the middle; WAV round trip.
- Found on the way: the first frame had a DC line in its spectrum because the text was not centred, which is
  also what an AC-coupled output would erase, so frames are now shifted to zero mean; rounding samples per
  stroke gave 399 samples and smeared the 120 Hz harmonics until the leftover samples were handed out by
  largest remainder; a phase of pi/4 on X draws the full 2:3 figure where pi/2 folds it back onto itself.
- Untested: a real scope or sound card, the DAC's reconstruction filter (overshoot at corners), the real
  coupling corner of any interface (5 Hz is our assumption).
- Sources: Mathe-Museum Passau oscilloscope-music page; EE World FAQ on pictures from sound.
- Coverage: new oscilloscope music row.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; next missing
  techniques that run here: Lenia, slit-scan, hydraulic erosion.

## 2026-12-16: Physarum slime-mould transport networks (generative-algorithms)
- Gap taken: the queue holds only blocked items; Physarum, a staple of generative art, was not in the repo
  at all.
- `examples/physarum.py`: Jeff Jones's multi-agent model in numpy (three sensors, turn rule, move only into
  an empty cell, deposit on success, 3x3 diffusion, decay, food sources cut to 1% when covered).
  `gallery/generative-algorithms/physarum.png` (free network, network with 6 food sources, concentration curve).
- Checked (10): the turn rule; diffusion keeps the total; per-step trail bookkeeping; one agent per cell;
  the total settles below the all-move equilibrium; network vs the same agents with sensors ignored (51% vs
  19% of the trail in the top 10% of cells); agents sit on the network; RA/SA 0.5/1/2 give 18/16/13 holes;
  one piece of network runs through all 5 food sources (the no-food run passes 1); bit-identical reruns.
- Found on the way: a plain random walk already puts 19% of the trail in the top 10% of cells, so a
  network check needs that control; 27% of moves are blocked at Jones's density, and those agents must not
  deposit; a summary of the paper said RA > SA branches the network, but on our hole count a larger RA/SA
  gives fewer, larger cells, so the docs give the measurement and not that claim.
- Untested: a GPU (shader) version, p5.js, 3D Physarum, light and repellent stimuli.
- Sources: Jones et al. arXiv:0901.4556; Jones 2015 abstract (UWE repository).
- Coverage: new Physarum row (verified in numpy).
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; the next run
  takes another missing technique that runs here (oscilloscope music, Lenia, slit-scan, hydraulic erosion).

## 2026-12-16: Show timecode, SMPTE LTC and MIDI timecode (physical-computing)
- Gap taken: the queue holds only blocked items; "Physical computing and show control" was partial and had no
  timecode at all (only a "SMPTE time division not supported" note in a MIDI file reader).
- `examples/timecode_sync.py`: an LTC encoder and decoder in numpy (80-bit biphase-mark frames, sync word,
  polarity bit, drop-frame counting, reverse and varispeed reading), MTC quarter frames and full-frame SysEx
  with a small receiver, and an LTC-to-MTC bridge. `examples/timecode/ltc_ref.c` wraps libltc 1.3.2
  (Ubuntu `libltc-dev`, LGPL-3, linked dynamically by our own helper) for the cross-checks.
  `gallery/physical-computing/timecode_sync.png` (one frame's waveform with its bits, forward and reverse
  decode positions, MTC pieces).
- Checked (24): drop-frame round trip over 2 h and its edge cases, 1 h DF = 107892 frames (3.6 ms off) vs
  +3.60 s for 30 fps non-drop at 29.97, counter equal to `ltc_frame_increment`; our bits equal libltc's
  encoder at 25 fps and 29.97 DF; each decoder reads the other's audio; reverse and 0.9x/1.12x; MTC assembly,
  mido parse, full-frame bytes, backward pieces; bridge timing within 0.1% of a frame.
- Found on the way: both decoders drop the first or last frame of a finite clip (they need the next sync
  word or a settled bit period), so clips get a guard frame at each end; the polarity bit really does make
  every frame start on a rising edge; an MTC display time is the piece-7 send time plus a quarter frame,
  which is 2 frames after piece 0.
- Untested: LTC through a real sound card or console, MTC on a real MIDI port, 24 and 30 fps non-drop
  against libltc, user bits and dates, MIDI Show Control and MMC.
- Sources: Wikipedia Linear timecode and MIDI timecode; Ubuntu manpage for ltc.h; `/usr/include/ltc.h` read locally.
- Coverage: new "Show timecode" row (verified for the math and bits); the show-control row stays partial.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; the next run
  takes another thin partial row that runs here.

## 2026-12-16: Raspberry Pi with gpiozero on its MockFactory (physical-computing)
- Gap taken: the queue holds only blocked items; the Raspberry Pi row was thin (systemd unit and a serial
  reader only) and gpiozero, the usual Pi library, was not covered.
- `examples/gpiozero_mock_rig.py`: a breathing lamp (`PWMLED.pulse`), a visitor button with a bounce guard
  and a hold, an HC-SR04 `DistanceSensor` driving a second lamp through `source = inverted(sensor)` and
  `when_in_range`, and an `AngularServo`, all on gpiozero's `MockFactory`;
  `gallery/physical-computing/gpiozero_mock_rig.png` (4 panels, drawn on fixed grids so it renders the same).
- Checked (16): the fps=25 pulse staircase and its step timing; 3 presses + a hold; distance within the
  measured echo widths x 343.26/2; the lamp follows 1 - value; `when_in_range` fires once; servo duty exact
  at 50 Hz; `detach()`; the factory's PWM/non-PWM refusals.
- Found on the way: MockPin stores `bounce_time` but never applies it, so a 3-bounce press fires
  `when_pressed` 3 times; the mock echo thread runs ~160 us long, so 0.687 m reads 0.710 m; a MockFactory
  refuses to reuse a pin as the other PWM kind, so the HC-SR04 and PWM devices need `pin_class` switched in
  between; the first PNG moved one bar between runs until the pings were counted from the step.
- Untested: a real Pi, the lgpio and pigpio factories, real sensors and servos.
- Sources: gpiozero docs (API - Pins, source/values); gpiozero 2.0.1 package source read locally.
- Coverage: Raspberry Pi row extended; still partial.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; the next run
  takes another thin partial row that runs here.

## 2026-12-16: PlayCanvas glTF in, animation and out (web-3d-engines-and-dcc)
- Gap taken: the queue holds only blocked items; last run named PlayCanvas asset loading as the next thin row.
- `examples/playcanvas/playcanvas-gltf-roundtrip.mjs`: a GLB written byte by byte (node hierarchy, a lit and a
  KHR_materials_unlit material, LINEAR / STEP / CUBICSPLINE samplers) loaded from memory as a container asset,
  played on the anim component, exported with `pc.GltfExporter`, read back with our own GLB reader and loaded
  again; `gallery/web-3d-engines-and-dcc/playcanvas-gltf-roundtrip.png` (4 poses). `createPlayCanvasApp` now
  takes extra component systems and resource handlers.
- Checked (25): counts, names, parents, TRS; sRGB mapping of baseColorFactor; LINEAR = nlerp to 2.4e-6 deg;
  short-way sign flip; STEP holds; CUBICSPLINE = Hermite (2e-8); loop; pixel colours; export parse, linear
  factors back to 1e-6; re-import renders 0 values different; PNG twice identical.
- Found on the way: LINEAR rotations are nlerp, not the slerp the glTF sampler schema asks for (2.21 deg off
  between 120 deg keys); unlit materials keep a white diffuse so scene ambient is added (89,188,252 instead of
  63,179,243 until diffuse is set black); the clear colour is not sRGB-encoded; the exporter drops the clip and
  writes a mesh shared by two nodes twice.
- Untested: images and textures inside glTF (no createImageBitmap in Node), skinning, morph targets, Draco,
  the WebGL2 device, the browser loop, the editor.
- Sources: glTF 2.0 animation.sampler schema; playcanvas 2.24.4 package source read locally.
- Coverage: PlayCanvas row extended; still partial.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; the next run
  takes another thin partial row that runs here.

## 2026-12-16: thi.ng dithering and AxiDraw pen-plotter commands (web-2d-and-cad)
- Gap taken: the queue holds only blocked items; the thi.ng row was thin (geom + random only, axidraw and
  pixel named as untested).
- `examples/thing_dither_plot.mjs`: a shaded sphere dithered with @thi.ng/pixel-dither (Floyd-Steinberg,
  Atkinson, 8x8 Bayer, Bayer with remapped input), then a stipple of it plus a frame and a circle turned into
  AxiDraw EBB commands by @thi.ng/geom-axidraw on @thi.ng/axidraw's MOCK_SERIAL;
  `gallery/web-2d-and-cad/thing_dither_plot.png` (dither panels, plot rebuilt from the recorded commands).
- Checked (22): all three ditherers equal our own integer reference on 16384 pixels; flat-field tone per
  method; 1290 pen downs = 1288 dots + 2 outlines; draw distance = both perimeters; every XM duration; grid
  moves return exactly home; nearest-neighbour ordering 4930 mm vs raster 11337 mm pen-up travel; PNG twice
  identical.
- Found on the way: Atkinson turns flat L <= 32 black and L >= 224 white (only 6/8 of the error moves);
  2-colour `orderedDither` doubles contrast (coverage clamp(2L/256 - 0.5, 0, 1)), fixed by feeding 64 + L/2;
  XM truncates each move to whole steps while the library keeps float positions, so off-grid points drifted
  the carriage 0.32 mm in 1391 moves with no sign in the metrics; `draw()` really waits each move.
- Untested: a real AxiDraw on a serial port, @thi.ng/hiccup-svg.
- Sources: package sources of pixel-dither, pixel, axidraw, geom-axidraw and compose read locally.
- Coverage: thi.ng row extended; still partial (no hardware).
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; the next run
  takes another thin partial row that runs here (PlayCanvas asset loading is a candidate).

## 2026-12-16: Matter inside Phaser 4 compared with standalone matter-js (physics-simulation)
- Gap taken: the queue holds only blocked items; last run named Matter inside Phaser as the next thin row.
- `examples/phaser_matter.mjs`: a falling box in Phaser's Matter and in the matter-js npm package, the
  same box stepped at 30, 60 and 144 Hz game frames, manual stepping, and a wrecking ball on a world
  constraint knocking over a 15-box pyramid; `gallery/physics-simulation/phaser_matter.png`.
- Checked: Phaser's bundled Matter equals matter-js 0.20.0 bit for bit; steps per frame measured (first
  frame 0; 60 Hz 1 each; 144 Hz 120 in 2 s; 30 Hz 115 in 2 s, start-up loses 5); `autoUpdate: false` +
  `world.step` is one step per call; 13/15 boxes knocked, game objects track bodies exactly; CANVAS and
  HEADLESS runs identical.
- Found on the way: Phaser's World.update uses Matter's Runner, which also gives up steps when a frame
  takes longer than 33 ms of wall clock, so replays should step the world by hand.
- Untested: real browser frame timing, Matter sensors, PhysicsEditor shapes and the pointer constraint.
- Sources: phaser 4.3.0 and matter-js 0.20.0 package sources read locally.
- Coverage: Phaser row notes Matter inside Phaser as verified.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; the next run
  takes another thin partial row that runs here.

## 2026-12-16: Phaser 4's WebGL renderer run headless and compared with its Canvas renderer (physics-simulation)
- Gap taken: the queue holds only blocked items, so this run took a thin row that runs here: Phaser's
  WebGLRenderer was listed as untested.
- `scripts/phaser-node.mjs` takes `setupPhaser({ createGL })`: jsdom canvases hand Phaser a headless-gl
  (WebGL 1) context. `examples/phaser_webgl.mjs` renders one Arcade scene (60 balls, bars, a tinted
  sprite) with both renderers and a Pixelate camera filter; `gallery/physics-simulation/phaser_webgl.png`.
- Checked: physics state bit-identical under both renderers; 98.48 % of pixels within 8 levels, background
  and ball centres equal; WebGL tint exact, Canvas draws the tinted sprite white; second WebGL run
  byte-identical; Pixelate makes 555/555 edge cells single-coloured with the mean colour kept.
- Found on the way: `window.WebGLRenderingContext` must be headless-gl's real class, or Phaser skips its
  VAO mapping and crashes on `gl.bindVertexArray`; headless-gl needs an X display (xvfb-run).
- Untested: Phaser in a real browser, WebGL 2 contexts, Matter physics inside Phaser.
- Sources: phaser 4.3.0 and gl 8.1.6 package sources read locally.
- Coverage: Phaser row moved from partial to verified.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; the next run
  takes another thin partial row that runs here (Matter inside Phaser is a candidate).

## 2026-12-16: Offline Tesseract.js OCR checked against a poster with known words (creative-ml)
- Gap taken: only blocked items are left in the queue, so this run picked a thin partial row that runs here:
  Tesseract.js was listed in creative-ml but untested.
- `skills/creative-ml/examples/ocr/`: `make_poster.py` draws 27 words with measured boxes (20 clean, a
  6-step contrast ladder from ink 80 to 215, one word at 90 degrees); `ocr_poster.mjs` reads it in Node with
  tesseract.js 7.0.0 and the model from @tesseract.js-data/eng 1.0.0, no CDN; `flatten.py` divides by a
  blurred copy and thresholds; `check_ocr.py` scores each pass and draws `gallery/creative-ml/ocr_poster.png`.
- Checked: raw pass 20/20 clean words, box IoU >= 0.98, identical output twice; raw reads ink 80 and 130 only;
  the flat-field pass reads all 6 (19/20 clean, `field` -> `fleld`); the rotated word is read only from the
  270-degree pass (conf 95, box covers 99% of the word). ~300 ms per pass. Wired into creative-ml verify.sh.
- Found on the way: Node writes eng.traineddata to the working directory unless `cacheMethod: 'none'`; word
  boxes need `{blocks: true}` since v6; adaptive Otsu (`thresholding_method: 1`) reads faint ink but
  turns paper texture into ~140 junk words.
- Untested: Tesseract.js in a browser worker, handwriting, languages other than English.
- Sources: tesseract.js README on unpkg (6.0.1), tesseract.js 7.0.0 and @tesseract.js-data/eng package files read locally.
- Coverage: Machine Learning row now lists Tesseract.js OCR in Node as verified.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; the next run
  takes another thin partial row that runs here.

## 2026-12-16: XOD patch transpiled, compiled for Uno and run in simavr (physical-computing)
- Gap taken: XOD (visual dataflow language for Arduino) was a reference row. FastLED via PlatformIO would need
  PlatformIO's own package servers, which this run didn't try; xod-cli is on npm.
- `xod/threshold-dimmer/` is a patch written here (A0 -> PWM on D9, A0 > 0.5 -> D13). `xod/tool/transpile.js`
  uses xod-cli 0.35.3's libraries to make Arduino C++, arduino-mk compiles it for an Uno (2706 bytes) and
  `xod/sim/sim_xod.c` runs it in simavr with a 0-5-0 V triangle on A0, logging Timer1 and PORTB at each read.
- `check_xod_sim.py`: D9 matches a float32 model of the generated code for 1856/1856 readings (254 duties);
  D13 = VAL > 0.5 every time, switching at 2504 mV up and 2499 mV down; truncating, not rounding, the duty
  is confirmed (the rounding control disagrees 927 times). The pipeline transpiles XOD's own blink example to
  exactly its fixture C++.
- Found on the way: `Continuously` runs once per millis() tick (1.024 ms apart), not per loop(); setup()
  waits 100 ms; `xodc transpile` fails on Node 22 with no detail, and bs-platform must be pinned to 7.1.1.
- Untested: the XOD IDE, uploading, other boards, `xodc compile` (it downloads arduino-cli).
- Sources: xod-cli README on Skypack, npm registry metadata, xod-cli and library patch sources read locally.
- Coverage: XOD row reference -> verified.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK; Overtone needs
  Clojars; next runnable candidates are Teensy (arm-none-eabi in apt, core not in a registry, so likely
  reference) and refreshing thin rows (Phaser, PlayCanvas) whose examples already go further.

## 2026-12-16: nannou 0.20 built and rendered headless on software Vulkan (native-frameworks)
- Gap taken: nannou, the next runnable candidate from the Arduino entry; the row was "reference, not built".
- `examples/nannou/nannou_render/` is a new sketch (phyllotaxis of 600 dots plus four calibration squares).
  Built with nannou 0.20.0 / Bevy 0.19 / rustc 1.97 (about 450 crates, ~25 min on 4 cores), run under Xvfb;
  Bevy picked Mesa lavapipe (llvmpipe) through Vulkan. `save_screenshot` at frame 5, `app.quit()` at 30.
- `check_nannou.py` (14 checks): background srgb(0.04,0.04,0.06) is exactly (10,10,15), so no tonemapping
  on 2D draws; squares confirm origin at centre and +y up; outer radius 225 px (220.3 + dot predicted);
  four dot colours match an HSL model within 1/255; 599 dots; seed 7 twice identical, seed 8 differs.
- Found on the way: 0.20 has no `rgb()`/`hsl()` free functions; colours are Bevy's `Color::srgb` and
  `Color::hsl` with hue in degrees. Noted in SKILL.md.
- Untested: animation timing, audio, egui, macOS/Windows. The verify step runs only with CHECK_NANNOU=1
  or a cached build, because a fresh build is longer than the whole suite.
- Sources: nannou 0.20.0 and bevy_color 0.19 crate sources read locally (plus the nannou guide pages already listed).
- Coverage: nannou row reference -> verified.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK for its
  release tarball; Overtone needs Clojars; next runnable candidates are FastLED via PlatformIO if its
  registry is reachable, then refreshing thin rows (Phaser, PlayCanvas) whose examples already go further.

## 2026-12-16: An Arduino sketch compiled for Uno and run in simavr (physical-computing)
- Gap taken: Overtone was next, but its library comes from Clojars, which this environment's network
  doesn't reach (Maven got a 403 from the proxy); it stays a snippet. Processing Sound is only on GitHub
  releases and the Contribution Manager, not a package registry, so it waits too. Took the Arduino row
  instead ("board compile untested").
- Ubuntu packages (gcc-avr, avr-libc, arduino-core-avr 1.8.6, arduino-mk, libsimavr-dev 1.6) compile
  `sensor_to_serial.ino` for an Uno (2788 bytes) and `arduino/sim/sim_sensor.c` runs it as an ATmega328P:
  A0 gets 1000 mV, a step to 4000 mV, then a 2 Hz sine; every analogRead and UART byte is logged by cycle.
- `check_avr_sim.py`: 200 frames in 2 s, all COBS/CRC-8 good, seq 0..199, frames 10.04 ms apart; all 200
  values equal a float32 model of the sketch's EMA; step to 90% in 11 frames, sine lag 4 frames (EMA theory
  3.7). Found on the way: simavr scales A0 by 1023/Vref, not the datasheet's 1024/Vref (818 vs 819 at 4 V);
  the check models simavr and shows the 1024 model fails.
- Untested: uploading to a real board, real ADC noise, serial_to_leds.ino (FastLED isn't packaged in apt).
- Sources: Microchip AVR ADC conversion-result page; simavr headers, Arduino.mk and the Arduino AVR core read locally.
- Coverage: Arduino row stays partial with the simulated run added.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK to build from
  its release tarball; Overtone needs Clojars allowed; next runnable candidates are nannou (crates.io, needs
  a GPU backend under xvfb) and FastLED via PlatformIO if its registry is reachable.

## 2026-12-16: Glicol engine rendered offline in Rust and measured (visual-programming-and-av-tools)
- Gap taken: Glicol was a snippet only. The `glicol` crate 0.13.5 (crates.io, MIT) is the engine behind
  glicol.org; `examples/livecoding/glicol/` wraps it in a small renderer (Engine::<128>, raw f32 out, an
  optional second file handed over mid-run like Ctrl-Enter) and `check_glicol.py` measures 23 things.
- Read in the crate source and confirmed in audio: an edit is applied only when the next 128-sample block
  crosses a bar line (handed over at 0.70 s, heard at 1.9999 s at 120 bpm), phase-continuous with no click;
  a parse error returns code 1 and the old sound plays on (the README says "previous music will continue").
- `seq` sends 2^((midi-60)/12) on the step's sample and sawsynth multiplies by 261.63 Hz: onsets within 4 ms,
  pitches exact. `choose` picks per block from dasp's integer hash noise (seed + block index); a model of it
  predicts 16/16 notes for seeds 2026 and 7, and explains a run of ten C4s with seed 2026. The skill's
  `glicol.glicol` snippet now runs too (440 Hz, envelope 0.2..0.8 at 1 Hz).
- Untested: glicol.org in a browser with real-time audio, the npm/wasm build, VST and Bela builds.
- Sources: github.com/chaosprint/glicol README; glicol 0.13.5, glicol_synth 0.13.5 and dasp_signal 0.11.0
  crate sources and LICENSE files read locally from cargo's registry.
- Coverage: Glicol row -> verified.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK to build from
  its release tarball; next runnable candidates are Overtone (Clojars) and Processing Sound.

## 2026-12-16: TidalCycles pattern engine run and compared with Strudel (sound-and-livecoding)
- Gap taken: openFrameworks was next, but building it means running a release tarball from outside an
  official package registry, which the routine doesn't allow; it stays at "example source, not built".
  Took TidalCycles instead (Tidal was a snippet only).
- tidal-core 1.10.2 (Hackage, GPL-3, not vendored) compiles with apt's GHC 9.4 + libghc-colour-dev; Ubuntu's
  cabal 3.8 failed Hackage's index signature check, so run_tidal.sh fetches the tarball with a pinned sha256.
- `examples/tidal/TidalCases.hs`: 18 exact checks, including the docs' Euclid rotation table and that `?` is
  degradeBy 0.5 with randomness a pure function of time.
- `cases.mjs` runs the same 18 patterns in Strudel 1.3.0: 14 identical (Strudel (k,n,n-r) = Tidal (k,n,r)). Strudel rotates `(k,n,r)` right where
  Tidal rotates left, and its random stream differs, so Tidal patterns using these sound different in Strudel.
- Untested: GHCi with SuperDirt (no sound), Tidal 1.9 `tidal` package with Ableton Link.
- Sources: tidalcycles.org mini-notation reference, strudel.cc mini-notation, Hackage tidal-core page + source.
- Coverage: TidalCycles / Strudel row -> verified for the pattern engines.
- Next in the gap queue: real-browser rendering stays blocked; openFrameworks needs Alex's OK to build from
  its release tarball; next runnable candidates are Glicol (crates.io / npm), Overtone, Processing Sound.

## 2026-12-16: Sonic Pi run headless and measured (sound-and-livecoding)
- Gap taken: Sonic Pi was a syntax-checked snippet only. Installed Ubuntu's `sonic-pi-server` 3.2.2 (no Qt GUI)
  and ran its Ruby server on JACK's dummy driver, sending `/run-code` and the recorder commands over OSC.
- Added `examples/sonicpi/` (spi_osc.py, checks.rb, piece.rb, run_sonicpi.py) and verify step 11.
- Measured in Sonic Pi's own recording: bpm 120 notes 0.5 s apart within 2 ms; ring/tick C4 E4 G4 C5 within
  0.2%; amp 0.5 = 0.500 of amp 1; reverb tail present; first rand of a fresh run 0.75006103515625 every run,
  matching Sam Aaron's article (rand reads a fixed 441,000-value table); seeded live_loop piece correlates
  0.96 across takes, 0.79 with another seed.
- Gotchas: the server starts JACK on ALSA unless a jackd already runs; its helpers call `ruby` from PATH and
  break under rbenv; `/exit` over OSC did not stop the server here, so the runner kills its own process group.
- Untested: Qt GUI, hot-swapping a live_loop while it plays, OSC/MIDI in and out, Sonic Pi 4.x.
- Sources: magazine.raspberrypi.com surfing-random-streams, sonic-pi.net tutorial, the installed server source.
  The Debian sources page for the tutorial showed a bot check, so it was not read.
- Coverage: Sonic Pi row -> verified for the headless server.
- Next in the gap queue: real-browser rendering stays blocked; next runnable candidates are openFrameworks,
  Processing Video/Sound libraries, Csound or ChucK (apt).

## 2026-12-16: Processing PShader run and measured (native-frameworks)

- Read the "Shaders in Processing" tutorial (shader types, PROCESSING_*_SHADER defines, the uniform and varying
  names Processing fills in, set()). Wrote `examples/processing/HeadlessJava/ShaderChecks.java` and six fragment
  shaders in `HeadlessJava/shaders/` (all written here); check_examples.sh step 10 runs them with P2D under xvfb.
  Poster: `gallery/native-frameworks/processing_shader_warp.png` (domain-warped value noise).
- Checked (5/5): set() reaches a vec3 uniform exactly (51,153,255) and resetShader() returns to fill();
  gl_FragCoord.y grows upwards in a PGraphics; filter(PShader) identity/invert are exact in flat areas;
  texOffset is (1/width, 1/height) inside filter(); the poster renders identically twice.
- Learned: my first filter check failed: filter(identity) changed about 3000 of 10800 pixels. Following it up
  showed a plain beginDraw/endDraw changes nothing, there is no 1 px shift or flip, and the changes are confined
  to pixels within 2 px of a colour edge (a 3x3 flat test still saw 194 changes, 5x5 saw none), with or without
  smooth() or textureSampling(POINT). So filter() is a blur-safe post-process but not a pixel-exact copy.
- Untested: vertex shaders, LIGHT/TEXLIGHT/LINE/POINT types, PImage sampler uniforms, shaders in P3D.
- Coverage: Processing row extended with PShader.
- Next in the gap queue: real-browser rendering stays blocked; next runnable candidates are Sonic Pi (apt),
  openFrameworks, Processing Video/Sound libraries.

## 2026-12-16: Processing P3D checked against its documented camera (native-frameworks)

- P3D was untested. Read the camera() and perspective() reference pages, then wrote
  `examples/processing/HeadlessJava/P3DChecks.java` (written here) and check_examples.sh step 9; it runs with
  py5's JOGL jars and natives on Mesa under xvfb. Poster: `gallery/native-frameworks/processing_p3d_lattice.png`
  (a seeded, lit 13x13 lattice of boxes).
- Checked (7/7): flat rect keeps its exact fill; default camera maps z=0 one unit to one pixel and doubles the
  offset at z = cameraZ/2 (259.8 for height 600), as the documented eye distance (h/2)/tan(PI/6) predicts;
  ortho() removes the z dependence; depth test independent of draw order, DISABLE_DEPTH_TEST makes the last
  draw win; lights() shades a sphere (centre 220, near the rim 199) vs flat 220 without; a 12-box PShape group;
  identical poster across two renders.
- Learned: my first guess for the lights check (a large spread inside the disc) was wrong: lights() saturates
  at the fill colour over the middle of the sphere and only darkens close to the rim, so the check compares
  the centre with a rim pixel.
- Untested: P3D shaders (PShader), textures, OBJ loading, retina pixelDensity(2).
- Coverage: Processing row extended with P3D.
- Next in the gap queue: real-browser rendering stays blocked; next runnable candidates are Sonic Pi (apt),
  openFrameworks, Processing PShader through the same route.

## 2026-12-16: the .pde sketches type-checked and run, P2D included (native-frameworks)

- The two `.pde` examples were only syntax-parsed: a typo such as `circel(...)` passed. Added
  `scripts/PdeBuild.java` (written here): a small stand-in for Processing's preprocessor that wraps a sketch
  folder in a `PApplet` subclass, makes methods public, adds `f` to decimal literals, maps `color`/`#RRGGBB`,
  moves leading `size()` etc. into `settings()`, and can generate a harness that presses keys and exits.
- check_examples.sh step 8: translate, javac against py5's core.jar, run. `HeadlessSVG` writes concentric.svg
  with exactly 60 paths (its 60 rings); `FlowFieldExport` runs with P2D through py5's JOGL jars and natives on
  Mesa under xvfb, the harness presses s/p/v, the PNG is pixel-identical across two runs, the SVG has exactly
  900 paths (N_LINES) and the PDF is valid. Gallery: `gallery/native-frameworks/processing_pde_flowfield.png`.
- Learned: code outside the PDE needs size()/smooth()/pixelDensity() in settings() (Changes in 3.0 page and the
  settings() reference); `--sketch-path=` decides where savePath() and file renderers write; P2D on llvmpipe
  was deterministic here, and the sketch's own exports worked with no code change.
- Untested: the PDE and its real preprocessor (static-mode sketches, other rewrites), P3D, `processing cli`.
- Coverage: Processing row extended (the .pde sketches now compile and run).
- Next in the gap queue: real-browser rendering stays blocked; next runnable candidates are Sonic Pi (apt),
  openFrameworks, Processing P3D through the same route.

## 2026-12-16: Processing run for real from plain Java against core.jar (native-frameworks)

- Processing was a reference row ("needs Java/Processing 4"): the `.pde` files were only syntax-parsed.
  The container has OpenJDK 21 and py5 0.10.12a0, which bundles a Processing 4 `core.jar` with the
  `svg/` and `pdf/` library jars, so a plain-Java `PApplet` subclass can be compiled and run without the PDE.
- Added `examples/processing/HeadlessJava/HeadlessChecks.java` (written here) and step 7 of
  `scripts/check_examples.sh` (javac, then run under xvfb; skips without core.jar, javac or xvfb).
  Poster: `gallery/native-frameworks/processing_java_orbits.png` (seeded noise orbits, 26 rings).
- Checked (11/11 pass, JAVA2D): exact background; `colorMode(HSB, 1)` hue 0 and 1/3 give pure red and green;
  50% alpha over black = 128; `blendMode(ADD)` 100+100 = 200, as the reference formula min(A*factor + B, 255)
  says; seeds repeat and noise stays in [0, 1); map/lerp/constrain/lerpColor closed forms;
  translate+rotate(HALF_PI) via screenX/Y and a drawn dot; pixels[] round trip; the poster renders identically
  twice; `createGraphics(..., SVG|PDF, file)` + `dispose()` write a valid SVG (2262 shapes) and PDF.
- Learned: the SVG and PDF renderers are loaded by class name, so the library jars on the classpath are
  all they need; without the preprocessor every literal needs `f` and the `color` type is `int`;
  the JAVA2D window still wants a display, so the sketch draws into offscreen buffers under xvfb.
- Untested: the PDE, its preprocessor, P2D/P3D (OpenGL), `processing cli`; the two `.pde` sketches were not run.
- Coverage: Processing reference -> verified.
- Next in the gap queue: real-browser rendering stays blocked; next runnable candidates are type-checking the
  `.pde` sketches through a small preprocessor pass, Sonic Pi (apt), openFrameworks.

## 2026-12-16: sketch.js (soulwire) run and checked in jsdom (web-2d-and-cad)

- Sketch.js was a reference row. sketch-js 1.1.3 (MIT) was installed in the skill's scripts/ and its API wiki,
  README and source read; the library runs unchanged in jsdom 31 with node-canvas, a manual animation-frame
  queue, a fake clock and a seeded Math.random.
- Added `examples/sketchjs_jsdom.mjs` (written here), wired into verify.sh; poster
  `gallery/web-2d-and-cad/sketchjs_particles.png` (360 particles, 240 frames, trails with autoclear off).
- Checked: drawing on the sketch is drawing on the context (pixel #ff3366); fullscreen vs fixed size; lifecycle
  order and dt/millis from the clock; autoclear (1 of 4 dots, control keeps 4); interval 3; keys; blur/focus
  autopause and stop/start; the global helpers; the poster renders twice identically.
- Learned: `Sketch.create()` already runs setup, resize, update and draw once before any animation frame;
  every mouse callback also fires its touch twin (and a touchstart fires mousedown), so a sketch that handles
  both pairs gets each event twice; the first frame's dt is 0 because `now` is set at start.
- Untested: a real browser, retina mode, the WEBGL and DOM types, `augment()` on a three.js context.
- Coverage: Sketch.js reference -> verified.
- Next in the gap queue: real-browser rendering stays blocked; next runnable candidates are picogl.js pixels,
  Sonic Pi (apt), openFrameworks.

## 2026-12-16: Hydra (hydra-synth 1.4.0) rendered and checked in Node (sound-and-livecoding)

- Hydra was only a reference line in coverage: its sketches' generated GLSL was compiled, never drawn. Now
  hydra-synth itself runs in Node: its regl pipeline on headless-gl (WebGL 1) under xvfb-run, with a stub
  `window`, `autoLoop: false` and `tick(ms)`. Read: the setFunction docs page, the package README and the
  renderer and output source (hydra-synth is AGPL; only installed, nothing copied).
- Added `examples/hydra_render.mjs` (written here), step 4b of verify.sh; `gallery/sound-and-livecoding/hydra_render.png`
  (osc.kaleid.mult(shape).modulate(noise) blended with src(o0) feedback, 90 frames).
- Checked: solid() pixels exact; 25 ticks of 40 ms give time 1.000 s (2.000 at speed 2) and osc(20, 0.3, 0.8)
  matches its formula on every pixel (time 0 would be 36/255 off); blend, add, mult, diff and a setFunction
  combine within 1/255 of their formulas; render() layout; the sketch renders twice identically.
- Learned: on screen `_st` runs from (0,0) top-left to (1,1) bottom-right, because the final pass flips the
  output (render() puts o1 bottom-left, o2 top-right). Feedback is stored in 8-bit outputs, so a
  `src(o0).mult(0.9)` trail from white stops at 4/255 after 80 frames instead of 0.06, as rounding each frame predicts.
- Untested: Hydra in a browser, camera/video/image sources, mic FFT, screen capture.
- Coverage: Hydra reference -> verified.
- Next in the gap queue: real-browser rendering stays blocked; next runnable candidates are Sketch.js (reference),
  Sonic Pi (apt), openFrameworks, picogl.js pixels.

## 2026-12-16: PixiJS 8 rendered and checked in Node (web-2d-and-cad)

- Pixi.js was a partial row: a browser page that could only be syntax-checked. @pixi/node 8.0.0 (MIT) with
  pixi.js 8.23.0, headless-gl and node-canvas was installed in the skill's scripts/; Pixi's ParticleContainer,
  renderer and v8 migration guides and the @pixi/node README were read.
- Added `examples/pixi_node_particles.mjs` (written here), wired into verify.sh under xvfb-run; poster
  `gallery/web-2d-and-cad/pixi_node_particles.png` (176,923 particles, one additive ParticleContainer).
- Checked: the renderer is WebGL 1; fills read back exactly; 50 % alpha matches src*a + dst*(1-a) within 1;
  'add' gives bg + colour and bg + 2 colours where rects overlap ('normal' control gives the top colour);
  19,200 tinted particles tile the canvas with every cell centre equal to its tint; the poster repeats exactly.
- Learned: headless-gl needs an X server (xvfb-run), or init crashes; a ParticleContainer ignores a change to
  alpha (a static property) until `update()`, measured on every 7th of 19,200 particles; `extract.pixels(container)`
  returns only the content bounds (40x60 for a 40x60 rect), so read a full-size RenderTexture with a frame.
- Untested: the WebGPU renderer, WebGL 2 features, text and Assets loading in Node, any real browser.
- Coverage: Pixi.js partial -> verified.
- Next in the gap queue: real-browser rendering stays blocked; next runnable candidates are Sonic Pi (apt), PlayCanvas
  and Phaser partial rows, openFrameworks.

## 2026-12-16: Box2D (WASM) and Planck.js run and compared (physics-simulation)

- Box2D was the last engine in the guide marked "not run here". box2d-wasm 7.0.0 (Box2D 2.4.1, Zlib) and
  Planck.js 1.5.1 (MIT, a JavaScript rewrite of Box2D) were installed in the skill's scripts/; the Box2D
  hello-world docs and Planck's simulation and fixture pages were read, and Planck's source checked.
- Added `examples/rigid2d_box2d_planck.mjs` (written here, one interface over both), wired into verify.sh;
  figure `gallery/physics-simulation/rigid2d_box2d_planck.png`.
- Checked: both integrate with semi-implicit Euler and agree to 6.5e-6 m (Box2D uses 32-bit floats);
  bounce peaks for four restitution pairs fit only max(a, b), height max(e)^2 within 0.004; with e 0.9 a
  0.82 m/s impact does not bounce while 1.96 m/s leaves at 0.900 of its speed, and lowering the threshold
  to 0.5 m/s makes the slow one bounce at 0.900 too; a body launched at 300 m/s moves exactly 2 m in a step
  and leaves at 120 m/s (60 m/s untouched); 12/12 dominoes, 1.3 m control only the first; runs repeat.
- Learned: polygons carry a 0.01 m skin and contacts settle at 0.005 m overlap, so a box rests 15 mm and a
  circle 5 mm above the ground and a 5-box stack stands 46 mm taller than drawn. The 2 m per step cap is the
  concrete reason pixel units fail. box2d-wasm's loader cannot fetch its .wasm in Node 22; pass wasmBinary.
- Untested: Box2D v3, joints, continuous collision (bullets), the browser build.
- Coverage: new row Box2D / Planck.js, verified.
- Next in the gap queue: only the real-browser item, which is blocked here; the next run picks another
  reference or thin partial row that can run here (Sonic Pi via apt, Pixi.js, openFrameworks).

## 2026-12-16: Rapier and cannon-es run and compared (physics-simulation)

- Rapier and cannon-es were in the engine guide as "not run here". Both are on npm
  (@dimforge/rapier3d-compat 0.21.0, Apache-2.0; cannon-es 0.20.0, MIT), so they were installed in the
  skill's scripts/, the Rapier collider guide and cannon-es docs read, and cannon-es's source checked.
- Added `examples/rigid3d_rapier_cannon.mjs` (written here: the scenes of rigid3d_oimo_ammo.mjs over two new
  adapters), wired into verify.sh; figure `gallery/physics-simulation/rigid3d_rapier_cannon.png`.
- Checked: Rapier free fall fits semi-implicit Euler split into 4 substeps per step (2e-5 m), and with
  numSolverIterations = 1 it fits the one-step formula; cannon-es fits one-step semi-implicit Euler to
  1e-14. Bounce peaks for four restitution pairs (equal product, equal mean) group as Average in Rapier and
  product in cannon-es; controls: Rapier with Multiply bounces to 0.195 of the drop (e^2 0.203), a cannon
  ContactMaterial with e 0.5 bounces exactly like materials 1.0 and 0.5. cannon's default damping 0.01
  matches v <- 0.99^dt v before gravity. Second runs identical.
- Learned: cannon-es's soft contacts add about 0.045 of the drop to every bounce, a centred 5-box stack creeps
  72 mm sideways in 3 s (20 mm at 30 iterations), and a domino row stalls after the first (4 of 12 with
  relaxation 1 and 20 iterations), while Rapier topples all 12 and its stack drifts 0.7 mm. Friction
  values did not change the cannon stall at all.
- Untested: joints, character controllers, the Rapier deterministic and 2D builds, Box2D.
- Coverage: new row Rapier / cannon-es, verified.
- Next in the gap queue: only the real-browser item, which is blocked here; the next run picks another
  reference or thin partial row that can run here (Box2D via box2d-wasm, Sonic Pi via apt, Pixi.js).

## 2026-12-15: Oimo.js and Ammo.js run and compared (physics-simulation)

- Oimo.js and Ammo.js were reference only. Both are on npm (oimo 1.0.9; Ammo.js as ammojs-typed 1.1.0), so
  they were installed in the skill's scripts/ and their READMEs read.
- Added `examples/rigid3d_oimo_ammo.mjs` (written here: one small interface over both engines and the same
  scenes in each), wired into verify.sh; figure `gallery/physics-simulation/rigid3d_oimo_ammo.png`.
- Checked: free fall in both follows semi-implicit Euler (explicit Euler and the exact parabola are off by
  0.08 and 0.04 m after 30 steps); 5-box stacks stay up; 12 dominoes 0.6 m apart all fall in both, and at
  1.3 m apart (wider than their height) only the first falls; a second run gives identical numbers.
- Learned: the two engines combine restitution differently. With 0.9 (ground) and 0.5 (ball) the bounce
  reaches 0.208 of the drop in Ammo (product rule, 0.203) and 0.462 in Oimo (square root of the product,
  0.450). A centred stack still slides 5 to 11 mm in 3 s, and Oimo boxes sink about 2 cm.
- Untested: Oimo joints, Ammo soft bodies, vehicles and its WASM build.
- Next in the gap queue: only the real-browser item, which is blocked here; the next run picks another
  reference or thin partial row that can run here.

## 2026-12-15: Godot run headless and measured (web-3d-engines-and-dcc)

- Godot was reference only (a Godot 4 example nobody had run). Ubuntu packages Godot 3.5.2 (godot3), so it was
  installed with apt-get and the 3.5 command-line page was read (`-s` runs a script that extends SceneTree).
- Added `examples/godot3/` (written here: a Godot 3 port of the knot beads, MultiMesh with per-instance colour
  and an INSTANCE_ID pulse in a spatial shader, built from a SceneTree script with no scene file) and
  `check_godot.py`, wired into verify.sh; figure `gallery/web-3d-engines-and-dcc/godot3-knot-beads.png`.
- Checked under xvfb with GLES3 on llvmpipe: bead centres land where the orthographic camera maths puts them
  (mirrored mapping: 12/83), radii within 0.6 px, the pulse fits 21/21 isolated beads (reversed order 9/21,
  no pulse 4/21), colours off gives white, same seed gives identical pixels.
- Learned: instance colours reach `COLOR` as linear values and the frame is sRGB-encoded, so a centre shows
  sRGB(colour) within 1.1/255 while the colour as written is off by up to 73/255; the viewport image comes
  back upside down (`flip_y()`); with colours off `COLOR` is 1 and shows as 254.
- Untested: the Godot 4 example, `--headless`, export templates, GLES2.
- Next in the gap queue: only the real-browser item, which is blocked here; the next run picks another
  reference or thin partial row that can run here.

## 2026-12-15: Pure Data patch run in Pd itself (visual-programming-and-av-tools)

- The generated Pd patch had only been checked by our own `pdpatch.py`. Ubuntu ships Pd 0.54.1
  (puredata-core), so it was installed with apt-get and the manual's chapter on running Pd was read.
- Added `scripts/check_pd.py` (written here), wired into verify.sh; figure in
  `gallery/visual-programming-and-av-tools/pd_osc_synth_run.png`.
- Checked: every outlet and inlet of the 12 objects in pdpatch.py's table wired in Pd, which refuses
  exactly the first missing port; the OSC synth fed /freq and /amp from an added oscformat chain and
  recorded with tabwrite~ in batch mode gives 220.000 and 440.000 Hz at 0.3 times the computed lop~ gain
  (within 1e-4), a glide midpoint of 331 Hz, silence after /amp 0, the first sound in the block of the
  100 ms message, and a sample-identical second run; a real UDP run prints the values Python sent.
- Learned (and fixed): pdpatch.py's table was wrong for `[loadbang]` (no inlet) and for `[route a b]`
  (one inlet; only a single selector adds the right inlet). Pd only logs a refused wire and loads the
  patch anyway, so the check greps for "connection failed". Comments take box numbers, and a delayed
  message lands at the start of its 64-sample block. Recording with writesf~ in -batch mode
  gave an empty file once while the machine was busy (it writes from a separate disk thread), so the
  check records into a table with tabwrite~ and writes it with soundfiler at the end.
- Untested: the patch with a sound card and the Pd GUI, objects outside the table.
- Next in the gap queue: only the real-browser item, which is blocked here; the next run picks a
  reference or thin partial row that can run here.

## 2026-12-15: SuperCollider rendered in non-realtime mode and measured (sound-and-livecoding)

- SuperCollider was marked "not installable here", but Ubuntu ships 3.13 (supercollider-language,
  supercollider-server), so it was installed with apt-get. Read the Non-Realtime Synthesis guide and the
  Score class page.
- Added `examples/supercollider/nrt_pbind.scd` (written here: a seeded Pbind in C minor pentatonic with a
  short-short-long dur cell, turned into a Score with `asScore` and rendered by `scsynth -N`; `tone` and
  `block` modes) and `check_supercollider.py`, verify.sh step 10; spectrogram in
  `gallery/sound-and-livecoding/supercollider-nrt-pbind.png`.
- Checked: test note 440.000 Hz at peak 0.2500, silent after its release; 16 notes at exactly 0.001 + the
  running dur sum with sustain dur*legato, pitches match MIDI numbers worked out here; every note's first
  sample is floor(start*44100)+1 and it sounds sustain + 50 ms within 1.51 ms; 16/16 pitch peaks; with
  Out.ar the onsets sit on 64-sample blocks; same seed byte-identical, another seed keeps the times.
- Learned: without `def.add` the event sends only out/freq/amp/pan, so a custom arg silently kept its
  default (the test tone peaked at 0.284 instead of 0.25 until this was fixed). `asScore` writes command
  numbers (9 /s_new, 15 /n_set). Out.ar starts a note with its control block, up to 1.45 ms early;
  OffsetOut is sample-exact. sclang aborts as root (Qt WebEngine), so the check runs it as `nobody`.
- Untested: the realtime server and sound card, scide, `supercollider-osc.scd`, Quarks.
- Coverage: SuperCollider row reference -> verified for non-realtime rendering.

Next in the gap queue: Real-browser checks (blocked here); until then, another thin row that can run here
(Pure Data is in apt, and would let the generated .pd patches run in Pd itself).

## 2026-12-15: ChucK run offline and measured (visual-programming-and-av-tools)

- ChucK was a snippet written from memory. Ubuntu ships chuck 1.5.2.1, so it was installed with apt-get
  and run. Read the ChucK pages on time, spork and command-line options, the FLOSS manual chapter on
  writing to disk and the rec.ck example.
- Added `examples/livecoding/chuck/polyrhythm.ck` (written here: two sporked shreds, 3 and 4 notes per
  1.2 s bar, seeded pentatonic pitches, every note printed with its sample; `clicks` and `tone` test
  modes) and `check_chuck.py`, run from `verify.sh` when `chuck` is installed; spectrogram in
  `gallery/visual-programming-and-av-tools/chuck_polyrhythm.png`.
- Checked: test tone 440.000 Hz at 0.5000; two click shreds land on exactly samples 1000, 1500, 2000,
  3000, 4000, summing to 1.0 at 3000; 21 notes at exactly k*17640 and k*13230 samples; each voice's
  frequency band has one onset per note 27 to 50 samples later (the 2 ms attack), half-step-shifted grid
  0 matches; 21/21 pitch peaks; same seed byte-identical, another seed keeps the rhythm.
- Learned: a shred's own UGens leave the graph when it ends, before the sample it just set is computed,
  so the last click of a shred vanished until it waited one more sample (the check keeps a control run
  without that wait). `file.ck:a:b` passes arguments, read with `me.arg(i)`.
- Untested: real-time audio, miniAudicle, chugins, Chunity, WebChucK; `beeps.ck` (an endless loop).
- Coverage: ChucK row reference -> verified.

Next in the gap queue: Real-browser checks (blocked here); until then, another thin row that can run here.

## 2026-12-15: Csound rendered offline and measured (visual-programming-and-av-tools)

- Csound was a snippet written from memory. Ubuntu ships csound 6.18, so it was installed with apt-get
  and run. Read the csound.com manual pages for foscili, seed, random, schedule and the command-line
  options.
- Added `examples/livecoding/csound/euclid_fm.csd` (written here: a conductor instrument computes
  E(5,16) and schedules FM bells with seeded pentatonic pitches; an `#ifdef FMTEST` score section plays a
  steady FM tone) and `check_csound.py`, run from `verify.sh` when `csound` is installed; spectrogram in
  `gallery/visual-programming-and-av-tools/csound_euclid_fm.png`. The old `tone.csd` snippet now runs too.
- Checked: tone.csd pitches 220/330/440 Hz within 0.5 Hz; FM index 2 sideband amplitudes equal
  0.3*|J_k(2)| within 0.0002, index 0 leaves the sideband 122 dB down; 20 printed notes sit on the E(5,16)
  steps, 20 audio onsets within 4.5 ms of them (rotated pattern: 0 matches), every note has its pitch
  peak; same seed is byte-identical, another seed keeps the rhythm and changes the pitches.
- Learned: `--omacro`/`--smacro` let one .csd hold the piece and its test tone; `prints` from the
  conductor gives an event list to check the audio against.
- Untested: realtime audio and MIDI, CsoundQt, Cabbage, Csound 7 (the online manual is for 7).
- Coverage: Csound row reference -> verified.

Next in the gap queue: Real-browser checks (blocked here); until then, another thin row (ChucK is also in apt).

## 2026-12-15: Fabric.js 7 run in Node, including mouse-driven editing (web-2d-and-cad)

- The gap queue held only the blocked real-browser item, so this run took a thin row: Fabric.js was
  browser-only (syntax check). Read the installed fabric@7.4.0 README, CHANGELOG and package.json.
- Added `examples/fabric_poster_editor.mjs` (written here: a sticker poster with a rounded card, circle,
  star polygon, striped group and line), `canvas` (node-canvas) in `scripts/package.json`, the run in
  `verify.sh`; render in `gallery/web-2d-and-cad/fabric_poster_editor.png`.
- Checked (10 checks): fill and background pixels; a 45-degree 120x40 rect's bbox equals (w+h)/sqrt2;
  jsdom mouse events drag an object by exactly the pointer delta, select it and fire one
  `object:modified`, while an empty drag moves nothing; group x2 scale doubles a child's offset;
  toJSON -> loadFromJSON is byte-identical; toSVG rasterized by cairosvg is within mean 0.016 of
  Fabric's render while a moved object gives 6.2% off; Grayscale filter output is grey.
- Learned: Fabric 7 made `'center'` the default origin, so `left`/`top` are centres; the interactive
  Canvas works in Node because its upper canvas lives in a jsdom document.
- Untested: the browser page, text editing by keyboard, touch gestures, the WebGL filter backend.
- Coverage: Fabric.js row partial -> verified.

Next in the gap queue: Real-browser checks (blocked here); until then, another thin row.

## 2026-12-15: Lygia-style #include modules for GLSL, without Lygia's code (glsl-shaders)

- Read Lygia's README.md, DESIGN.md and LICENSE.md. Its licence is Prosperity 3.0.0 (noncommercial,
  30-day commercial trial) plus a Patron licence, so nothing from it was copied.
- Added our own module library `examples/modular/lib/` (11 files: consts, rotate2d, centerUV, hash21,
  valueNoise, ridge, fbm with octave/gain/lacunarity/noise options, cosinePalette, circleSDF, stroke) in
  Lygia's layout, the scene `examples/modular/ink-rings.frag`, the resolver `scripts/glsl-include.mjs`
  (relative and -I lookup, -D overrides, dedupe, cycle and missing-file errors), `scripts/check_modular.sh`
  wired into `verify.sh`, `references/modular-glsl.md`; render in `gallery/glsl-shaders/modular-ink-rings.png`.
- Checked: every lib file has the header and an `FNC_<NAME>` guard and compiles alone in ES 1.00 and 3.00;
  the scene resolves to 12 files and validates and renders; with all 4 copies of hash21 inlined the guards
  keep pixels identical, and with guards stripped glslangValidator reports `function already has a body`;
  `FBM_OCTAVES=6` matches the default byte for byte, `FBM_OCTAVES=1` and `FBM_NOISE_FNC=ridge` change
  97.0% and 97.8% of pixels.
- Learned: options only work when defined before the include, which is why the scene guards its own
  `#define` so a resolver `-D` can still win.
- Untested: Lygia itself, lygia.xyz's `resolveLygia`, bundler plugins (vite, esbuild, webpack).
- Coverage: Lygia row reference -> partial.

Next in the gap queue: Real-browser checks (blocked here).

## 2026-12-15: Phaser 4 Arcade Physics in Node, drawn by Phaser itself (physics-simulation)

- Read the installed phaser@4.3.0 (MIT): README, `CreateRenderer.js`, `Game.step` / `headlessStep`,
  Arcade `World.update`, `Features.canvas`, and the Arcade skill file Phaser ships; jsdom's README on canvas.
- Added `scripts/phaser-node.mjs` (jsdom window with `@napi-rs/canvas` behind `<canvas>` and `<img>`, a
  loop that never ticks by itself) and `examples/phaser_galton.mjs` (written here: a Galton board with
  static circle pegs, capped bin walls and 100 seeded balls); wired into `verify.sh`; render in
  `gallery/physics-simulation/phaser_galton.png`.
- Checked: Arcade free fall equals the semi-implicit Euler closed form to 1e-9; Phaser's CanvasRenderer
  pixels match the background and a ball's fill at its body centre; all 100 balls in the bins, mean bin
  6.43; HEADLESS rerun identical; negative control without pegs: first 20 balls all enter the centre bin.
- Learned: the HEADLESS renderer was not needed for pixels, since jsdom + `@napi-rs/canvas` runs Phaser's
  Canvas renderer; Arcade circles can stall at a crowded spawn point and rest on flat wall tops.
- Untested: Phaser's WebGL renderer, Matter inside Phaser, input, audio, file asset loading.
- Coverage: Phaser reference -> partial; gap item removed. Next in the gap queue: Lygia.

## 2026-12-15: PlayCanvas drawn headless on WebGPU (web-3d-engines-and-dcc)

- Read the PlayCanvas README (AppBase, WebGPU/WebGL2, MIT) and the installed engine build
  (`createGraphicsDevice`, the WebGPU canvas configure path) to see what a canvas must provide.
- Added `scripts/playcanvas-node.mjs` (fake canvas whose WebGPU context hands out a readable texture,
  `navigator.gpu` over Dawn) and `examples/playcanvas/playcanvas-wave-columns.mjs` (written here: 144 lit
  columns on a sine wave, an unlit marker); wired into `verify.sh`; render in
  `gallery/web-3d-engines-and-dcc/playcanvas-wave-columns.png`.
- Sources: PlayCanvas README on jsDelivr (already listed), the npm package `playcanvas@2.24.4`.
- Checked: device is WebGPU, corner = clear colour, marker red at `camera.worldToScreen` and gone when
  disabled (negative control), same time gives identical bytes, t=0 vs t=1 differ on 22.1% of pixels;
  frame inspected visually. Untested: `pc.Application` rAF loop in a browser, WebGL2, asset loading.
- Coverage: PlayCanvas reference -> partial; gap item removed. Next in the gap queue: Phaser.

## 2026-12-15: Orca grid patches, run headless (visual-programming-and-av-tools)

- Read Orca's README and its desktop source (orca.js, operator.js, library.js, io/midi.js, transpose.js;
  MIT) for the frame rules: snapshot row by row, uppercase every frame, lowercase only next to a bang,
  ports locked after an operator runs, base-36 values, note letters to MIDI.
- Added `examples/livecoding/orca_grid.py` (written here, Python): most operators plus `:` MIDI notes,
  .mid writer and reader, a WAV sketch synth and a grid + piano-roll picture; `melody.orca` as the example;
  `scripts/check_orca.py` in `verify.sh`.
- Checks: 42 single-operator self-tests (including U against Bjorklund's algorithm); the melody's notes equal
  the closed form (C E G A every 4 frames, E(3,8) on channel 1); MIDI round trip; two negative controls.
- Learned: a hand-placed `*` before `:` in reading order erases itself first and triggers nothing; H and I
  as notes are A and B of the same octave; output is upper-cased only when the cell east of the operator is
  an uppercase letter.
- Untested: the Orca app and live MIDI from it; R and the IO operators other than `:` (refused).
- Coverage: Orca row reference to partial.
- Gallery: `gallery/visual-programming-and-av-tools/orca_melody.png`. Next in the gap queue: PlayCanvas.

## 2026-12-15: Theatre.js keyframes without the studio (web-motion-ui)

- Read the @theatre/core API page and the projects page (exported state is passed to `getProject` in
  production), then read the saved-state layout from the installed @theatre/core 0.7.2 source.
- Added `examples/vanilla/theatre-sequence.js`: builds the saved state (definitionVersion 0.4.0) from a
  short keyframe list, creates the sheet and object, has its own cubic-bezier reference and a draw function.
  `scripts/test-theatre.mjs` runs it in `verify.sh`.
- Checks: 121 scrub positions for linear, ease-in-out and hold tracks match our reference within 2.1e-4;
  `play({ rate: 2 })` on a manual rafDriver is at 2.000 after 1 s and resolves at the end; two negative
  controls (prop path not JSON-encoded, handles in CSS order) are caught; the frame strip is deterministic.
- Learned: prop paths in the state are JSON strings (`'["x"]'`); each key stores its incoming handle first;
  `play()` before `project.ready` does nothing; manual ticks must use `performance.now()` time because play
  stamps its start with it.
- Untested: @theatre/studio (editor, not used or copied), browser rAF playback.
- Coverage: Theatre.js row reference to partial. Gap queue refilled (PlayCanvas, Phaser, Lygia after Orca).
- Gallery: `gallery/web-motion-ui/theatre-sequence.png`. Next in the gap queue: Orca.

## 2026-12-15: thi.ng/umbrella, @thi.ng/geom poster (web-2d-and-cad)

- Read the @thi.ng/geom README (shape factories, polymorphic operations, SVG via asSvg/svgDoc, ESM only,
  Apache-2.0) and checked the installed versions with npm (geom 8.3.39, random 4.1.54).
- Added `examples/thing_geom_poster.mjs`: a seeded poster of stars and smoothed polygons clipped to 48-gon
  windows, plus a convex hull of a point cloud, written as SVG and rasterized for the gallery.
- Checks: circle, star and N-gon areas against closed forms; clipConvex overlaps exact; every clipped shape's
  area equals our own shoelace sum; the hull holds all cloud points (own edge test); same seed gives an
  identical SVG and another seed differs.
- Learned: the packages are ESM-only, `asPolygon` and `clipConvex` return arrays, and `offset()` on a polygon
  edits its input in place and moves vertices along the bisector (a 10 x 10 square offset by 2 has area 164.50,
  not 196). Use copies and check areas before fabrication.
- Untested: other umbrella packages (hiccup-svg directly, axidraw, pixel).
- Gallery: `gallery/web-2d-and-cad/thing_geom_poster.png` (and its SVG). Next in the gap queue: Theatre.js.

## 2026-12-15: F3, form from function (web-2d-and-cad)

- Identified the awesome-creative-coding entry: F3 ("Form From Function") is Reza Ali's Mac app, sold on the
  Mac App Store 2016 to December 2020. It modelled 3D forms with signed distance functions (booleans,
  blends, morphs, materials), live-coded with immediate feedback, and exported OBJ/STL for rendering and
  3D printing. Source: the author's own project page.
- Added `examples/f3_sdf/f3.py` (NumPy only) and `vessel.f3.py`: scene files with PARAMS, `--watch` re-runs
  on save, sphere-traced preview with material colours, marching tetrahedra mesh, z-up ASCII STL and OBJ/MTL
  with one group per material.
- Self-test: sphere (watertight, Euler 2, volume error 0.08%), torus (Euler 0), box minus sphere (Euler -8),
  blend adds volume, morph endpoints exact, two materials on the mesh. Control: an alternating tetrahedron
  split is not watertight (56264 open edges). The vessel STL is watertight in `stl_tool.py` as well, with the
  same volume.
- Learned: orienting triangles by the field gradient breaks at sharp CSG creases, and orienting with the
  interpolated vertices breaks on near-degenerate triangles; orienting from the tetrahedron, measured on edge
  midpoints, is exact. Thin lattice struts change topology with grid resolution.
- Untested: F3 itself, its GPU renderer, slicing or printing the meshes.
- Gallery: `gallery/web-2d-and-cad/f3_vessel.png` (preview and mesh side by side). With F3 done the queue was down to
  the blocked real-browser item, so three thin "reference" rows that can run here (thi.ng/umbrella,
  Theatre.js, Orca) were added ahead of it.

## 2026-12-15: ShaderTool, GLSL to HLSL ports (glsl-shaders)

- Read: the awesome-creative-coding entry and ShaderTool's Steam page (Windows, DX11/OpenGL 4.3, HLSL and GLSL
  editors, node pipeline, audio input, shader export; marked final). The app can't run here, so the work went
  into its HLSL side.
- Added `scripts/glsl-to-hlsl.mjs`: ports ShaderToy `mainImage` shaders to an HLSL pixel shader (types and
  built-ins renamed, `atan2`, `glsl_mod`, matrix products to `mul()` with the operands swapped because HLSL
  constructors fill rows, scalar casts, `static` globals, `SV_Position` y flip). Refuses textures, arrays and
  stpq swizzles with the line.
- Added `scripts/hlsl_roundtrip.py`: HLSL -> glslang HLSL front end -> SPIR-V -> spirv-cross -> render, compared
  with the GLSL render. All 10 examples are pixel-identical. Negative controls differ: GLSL matrix order (10.6 and
  46.6 mean diff), no y flip (40.7).
- Learned: glslang lowers HLSL `fmod` to `OpFMod`, which has GLSL `mod` semantics, so the round trip can't catch a
  fmod-for-mod port. The first `--naive-mod` control passed silently for that reason; it is now a printed blind
  spot instead of a control.
- Untested: ShaderTool itself, fxc/dxc and a D3D11 device, Unity/Unreal custom nodes.
- Gallery: `gallery/glsl-shaders/hlsl-roundtrip.png`. Wired into the skill's `verify.sh` (skipped when
  spirv-cross is missing). Gap queue: F3 is next.

## 2026-12-15: LiveCodeLab play patterns rendered to audio (sound-and-livecoding)
- Added: `examples/livecode-playgrounds/lcl-sound.mjs` (quarter-beat clock with LiveCodeLab's bpm rules, pattern player, per-frame queue rebuilt from the program, sample-bank name check, own synthesized drum and click voices, WAV writer, onset detector, step-grid + waveform + spectrogram picture), `play` builtin in `lcl-lang.mjs`, `drum-loop.lcl` and `drum-loop-b.lcl` (live edit), a sound section in `references/livecode-playgrounds.md`, SKILL.md lines, verify step 9, `gallery/sound-and-livecoding/livecodelab-drum-loop.png` (the `.m4a` preview is made by the checker but not committed, like the other audio)
- Sources: LiveCodeLab sound-system, pattern-player, samplebank, time-keeper, livecodelab-core and animation-loop sources (raw GitHub)
- Checked: self-test 20 checks (one character per 16th, whitespace ignored, only lowercase x plays, pattern loops by its own length, bpm clamp and change from the next tick, duplicate lines fire twice, live edit and line deletion act on the next tick, empty program plays the last queue once, broken edit keeps the beat, 4 fps drops steps (16 vs 27 hits), bank names checked); all 10 scheduled hits of a groove found in the rendered audio within 6 ms, a one-character-per-beat reading explains 2 of 10; picture viewed. Untested: LiveCodeLab itself, its audio files and browser timing. Real-browser checks skipped: browser downloads are disabled here
- Coverage: Online editors paragraph (LiveCodeLab sound covered); gap queue now ShaderTool, F3, then real-browser checks (blocked here)

## 2026-12-15: Lightform, scan a scene and map effects in projector pixels (projection-mapping)
- Added: `examples/lightform_scan.py` (simulated projector + camera rig: Gray-code capture with ambient light, projector shadows and noise; decode; triangulation into a projector-view photo and depth map; magic wand on colour and depth; own Canny edge detector; striped mask fills and edge glow seen by the camera; wall-only corner-pin masks as the negative control), a Lightform section in `references/tools.md`, SKILL.md lines, verify loop entry, `gallery/projection-mapping/lightform_scan.png`
- Sources: lightform.com, Lightform blog "Top 5 things to know about Lightform projected AR", SIGGRAPH 2018 Labs paper on Lightform, awesome-creative-coding entry
- Checked: 32 patterns decode 47832 of 47832 lit camera pixels, median 0.40 px error, no false decodes in shadow; 96.3% of projector pixels get depth, median error 12.8 mm (95th pct 33.3 mm); magic-wand IoU orange box 0.915, blue box 0.985, ball 0.907; Canny 91.0% precision, 91.6% recall against object and texture edges; corner-pin masks score lower on every object (ball 0.498); 6-panel sheet not blank and viewed. Untested: Lightform devices and Creator (company closed 2022-08-12), a real projector and camera
- Coverage: Lightform gap -> partial; gap queue item removed

## 2026-12-15: LiveCodeLab and Shelly, run-as-you-type playgrounds (sound-and-livecoding)
- Added: `examples/livecode-playgrounds/` with a LiveCodeLab-style language (`lcl-lang.mjs`: own recursive-descent parser for tab blocks, inlinable calls chained with `>>`, `times with`, if/then/else, lambdas, lazy `<app>`, lists, doOnce/✓; interpreter with child scopes and block-as-argument; beat clock with LiveCodeLab's pulse/wave formulas; own software renderer) and a Shelly-style turtle language (`turtle-lang.mjs`: own syntax, trampolined runner, step budget, fill blocks), a shared rasterizer/PNG writer, two example programs, `references/livecode-playgrounds.md`, SKILL.md lines, verify step 9, 2 gallery renders
- Sources: awesome-creative-coding entries, livecodelab.net, LiveCodeLab README, LICENSE, package.json, livelangv2 grammar and interpreter, matrix/time/scope command files, shelly.dev, SoftwareMill's "Shelly under the hood"
- Checked: LiveCodeLab-style self-test 22 checks (scoped vs persistent transforms, one-number repeat, `>>` nesting, rotate/scale beat defaults against the source formulas, wave, times with, if/else, lambda + list index, lazy lambda, fill scope, doOnce, indentation error line, typing every prefix keeps the last good frame, ✓ marking); turtle self-test 10 checks (direct recursion throws RangeError at depth 100000, trampolined runner finishes it; both runners draw the same garden; runaway loop stopped by the budget; every typed prefix safe); both renders viewed. Untested: LiveCodeLab and Shelly themselves (sites unreachable here, Shelly source not public), LiveCodeLab sound
- Coverage: Online editors paragraph (LiveCodeLab, Shelly now partial); gap queue item removed, LiveCodeLab sound added

## 2026-12-15: Alfrid and lightgl.js, small WebGL toolkits (web-3d-engines-and-dcc)
- Added: `examples/alfrid/alfrid-orbit-spheres.mjs` (Alfrid 0.4.0 from npm, run for real on headless-gl: GL.init, CameraPerspective, Geom meshes, GLShader with Alfrid's default attributes and matrix uniforms, FrameBuffer, Draw post pass), `examples/lightgl/lgl.mjs` (own engine on lightgl.js's model: matrix stack, `gl_` built-ins rewritten to a prefix, immediate mode, Mesh, chained Shader.uniforms().draw()) with `lightgl-matrix-tree.mjs`, Alfrid and lightgl sections in `references/web-engines.md`, SKILL.md lines, verify steps, 2 gallery renders
- Sources: Alfrid README and repo facts, Alfrid 0.4.0 package source, lightgl.js README and source files, npm registry metadata
- Checked: Alfrid render passes 5 checks (not blank, lit centre sphere, vignette, nearest ball overlaps the centre sphere, depth test inside the FBO); without our depth renderbuffer the depth check fails (negative control: Alfrid's WebGL1 FrameBuffer attaches no depth when WEBGL_depth_texture is missing). lightgl-style self-test passes 16 checks (rotate in degrees, post-multiply order, push/pop, per-mode stacks, perspective near/far, inverse, name rewriting, README cube draws red, project() matches the GPU, immediate-mode triangle, normal matrix, stack left empty); both renders viewed. Untested: lightgl.js itself (not on npm), Alfrid's WebGL2 path and browser loop
- Coverage: Alfrid gap -> verified, lightgl.js gap -> partial; added LiveCodeLab, Shelly and Lightform to the gap queue (they were gap rows but missing from the queue)

## 2026-12-15: AsyncGraphics and PixelKit, immutable GPU image chains (native-frameworks)
- Added: `examples/graphics_chain/graphic.py` (own NumPy engine on their model: immutable `Graphic`, content circle/rectangle/gradient/noise, effects blended with 8 modes and fit/fill/center/stretch placement, blur, levels, pixelate, edge, kaleidoscope, offset; PixelKit operators `&` `+` `*` `%`; height-1, centre-origin, y-up coordinates; 8 or 16-bit render; `--selftest`), `references/pixelkit-asyncgraphics.md`, SKILL.md lines, checker step 6, `gallery/native-frameworks/graphics_chain.png`
- Sources: AsyncGraphics README, PixelKit README (both MIT; PixelKit archived 2025-02-16 in favour of AsyncGraphics)
- Checked: self-test passes 26 checks (blend modes on constants, source-over at 50% alpha, operators equal modes, fit letterboxes and fill covers a 2:1 layer, a circle at v=+0.25 lands in the upper half, origin centred on a 2:1 frame, blur keeps flat colour flat and is symmetric, 16-bit keeps 4096 levels where 8-bit keeps 256, graphics can't be changed, seeded noise repeats, kaleidoscope repeats per wedge, bad arguments refused); 3-panel sheet not blank and viewed. Untested: the Swift libraries (no Swift or Metal here)
- Coverage: PixelKit and AsyncGraphics gap -> partial; the gap queue now starts with lightgl.js, Alfrid

## 2026-12-15: JOY.JS, programs built by clicking and shared as a link (web-2d-and-cad)
- Added: `examples/joy_turtle.cjs` (own engine on JOY.JS's model: typed fields number/choose/color, editable action lists, modules turtle/instructions/math, step-limited previews like Joy's hover on a step number, program data deflated into a `#joy=` URL hash; a turtle example program and `--selftest`), a JOY.JS section in `references/libraries.md`, a SKILL.md row, verify step, `gallery/web-2d-and-cad/joy_turtle.png`
- Sources: JOY.JS introduction page, getting-started guide, repo README (CC0)
- Checked: self-test passes (a 4 x forward/turn-90 square closes exactly; the example runs 765 actions into 264 segments; pen up moves without drawing; a preview stops after N actions; URL round trip gives the same program and identical pixels at 323 chars; numbers clamp; unknown actions, bad options, missing fields, text in number fields and URLs without data are refused); strip of 3 previews + final render not blank and viewed. Untested: the JOY.JS library itself (browser only)
- Coverage: JOY.JS gap -> partial; the gap queue now starts with PixelKit, AsyncGraphics

## 2026-12-15: eternal, programs as node graphs (visual-programming-and-av-tools)
- Added: `examples/dataflow/` (own push-based dataflow engine `graph.py` on eternal's ideas: input/output/state ports, edges between named ports, only changed outputs propagate, JSON save/load, cycles refused; node types `nodes.py`; the patch `av_patch.json`; `run_patch.py` that runs it offline to a diagram + canvas PNG and a WAV, with `--selftest`), an eternal row and section in `references/tools.md`, a core-pattern note in SKILL.md, verify step, `gallery/visual-programming-and-av-tools/eternal_style_patch.png`
- Sources: eternal README, `src/models/NodeBase.js`, `src/models/Graph.js`, LICENSE (MIT)
- Checked: self-test passes (rule 90 rows = Pascal's triangle mod 2; 33 notes match the arp and scale worked by hand; first note 220.0 Hz from an FFT of the rendered audio; re-setting the same value runs only that node; an unchanged output is not pushed; JSON round trip gives identical output; bad port, cycle, second edge into one input and unknown type refused; rule 30 changes the picture); WAV rms 2411; PNG not blank and viewed. Found while building it: without a pull-first start, a sink fires before its upstream nodes have values (first note came out as MIDI 0). Untested: the eternal web app itself
- Coverage: eternal gap -> partial; JOY.JS stays in the gap queue

## 2026-12-14: Fragment (fragment-tools) sketches (web-2d-and-cad)
- Added: `examples/fragment_sketch.js` (own looping sketch in Fragment's format: props with sliders/options, init/resize/update, `duration` -> playhead, `filenamePattern`), `examples/fragment_shim.mjs` (own headless runner of the documented 2d lifecycle with a `--selftest`), a Fragment section and table row in `references/libraries.md`, verify step, `gallery/web-2d-and-cad/fragment_sketch.png`
- Sources: Fragment README, getting-started guide and sketch API docs, fragment-tools npm page
- Checked: self-test passes (hook order init -> resize -> update; last-to-first step 4.51 vs normal step 4.43 mean diff, while the first draft that shifted tiles by one slot jumped by 20; props change the picture; number props clamp; unknown options rejected; filenamePattern sees props; deterministic); 4-frame strip not blank and viewed. Untested: the Fragment CLI, GUI, hot reload, exports and its p5/three/shader renderers (not installed here)
- Coverage: Fragment.tools gap -> partial, moved to web-2d-and-cad; eternal and JOY.JS stay in the gap queue

## 2026-12-14: Konstrukt-style seamless SVG pattern tiles (generative-algorithms)
- Added: `examples/concrete_patterns.py` (own generator with a Konstrukt-like CLI: `--pattern`, `--width/--height`, `--seed`, `--randomize`, `--color1..3`, `--filename` SVG, `--out` PNG; patterns quarters, hexweave, zigzag; every edge-crossing shape wrapped at 9 offsets inside an SVG `<pattern>`), a "Seamless pattern tiles as SVG" section in `references/grids-and-patterns.md`, verify job + `--selftest`, `gallery/generative-algorithms/concrete_patterns.png`
- Sources: awesome-creative-coding readme (Konstrukt entry), Konstrukt README and LICENSE
- Checked: self-test passes: no colour jump across the tile edge in x and y for all 3 patterns, the `--naive` control shows the seam (edge jump 6.7 vs 0.0), tile (0,0) equals tile (1,1), same seed gives identical SVG bytes, another seed differs, colour flags and any output size work; contact sheet not blank and viewed. Untested: Konstrukt itself (installing and running its binary was not allowed in this environment)
- Coverage: Konstrukt gap -> partial; eternal, JOY.JS and Fragment.tools stay in the gap queue

## 2026-12-14: Melrose and Handel, music as text to MIDI (sound-and-livecoding)
- Added: `scripts/melrose-export/` (Go, melrose v1.0.0 as a library with a silent audio device: evaluates a `.mel` file and exports a variable to .mid), `scripts/handel-to-midi.mjs` (runs the handel-pl browser bundle in Node with a no-device Web Audio context and catches its `outputMidi` file), `examples/melrose/progression.mel`, `examples/handel/arpeggio.handel`, `examples/midi_pianoroll.py` (own small MIDI reader + piano roll), `references/text-to-midi-languages.md`, verify step 8, `gallery/sound-and-livecoding/midi_languages_roll.png` and the two .mid files
- Sources: Melrose README, pkg.go.dev page, melrōse.org landing, tutorial (notes), introduction, DSL reference and notations pages, the module source; Handel documentation intro, handel-pl.github.io, the handel-pl 0.8.24 npm package (README, LICENSE, package.json, bundle)
- Checked: Melrose example 21/21 notes as written (Dm G C chords, melody with rest, dotted half and louder note, bass octave); Handel example two runs byte-identical, 24 chord notes every 1.2 s and 8 bass notes; piano roll not blank (stddev 31.2) and viewed. Found and worked around three Node gaps in handel-pl (hanging Tone start, bare `length`, download link). Found: Melrose export puts every track on channel 1; Handel MIDI has no tempo event. Untested: live MIDI playback, Handel in a browser, Handel `rshift`/`lshift` (failed here), listening
- Coverage: handel and Melrose rows gap -> verified, removed from the gap queue

## 2026-12-14: glslViewer and KodeLife workflow (glsl-shaders)
- Added: `scripts/port-host.mjs` (wraps a `mainImage` shader for glslViewer's `u_*` uniforms or KodeLife's `#version 150` parameters; self-feedback becomes `DOUBLE_BUFFER_0` / `prevFrame`), `scripts/glslviewer-render.mjs` (headless stand-in for glslViewer's one-file `BUFFER_N` / `DOUBLE_BUFFER_N` passes), `examples/glslviewer/ink-swirl.frag` (three passes from one source), `references/glslviewer-kodelife.md`; verify steps; one render in `gallery/glsl-shaders/`
- Sources: glslViewer wiki (Using, Interacting, UNIFORMS, DEFINES, Multiple render passes and Buffers, index) and README; KodeLife manual parameter pages; two published KodeLife sketches for uniform names
- Checked: 11/11 shaders wrapped for both hosts compile with glslangValidator; the 10 glslViewer wrappers render pixel-identical to `render.mjs`; feedback mapped to `DOUBLE_BUFFER_0` matches `render.mjs --bufA` after 91 frames; `ink-swirl.frag` compiles per pass as GLSL 1.20, renders, viewed, repeats byte-identically, t=3 differs from t=5. Untested: glslViewer itself (not in apt or PyPI here) and KodeLife (desktop app); the stand-in's pass order and 8-bit buffers are my choices
- Coverage: ShaderTool, KodeLife, glslViewer row gap -> partial, removed from the gap queue

## 2026-12-14: DrawBot, shoebot and basil.js (typography-and-textmode)
- Added: `examples/python-vector/drawbot_poster.py` (plain DrawBot API, run on drawbot-skia: dot field on a radial wave, variable-font weight ramp, ring of letters; PNG, PDF and SVG) and `examples/python-vector/shoebot_grid.bot` (NodeBox 1 grammar on cairo: field-driven rotated squares and text); both wired into the skill's verify with SKIPPED when the package is missing; `references/python-vector.md` with install notes and basil.js notes; two renders in `gallery/typography-and-textmode/`
- Sources: drawbot-skia on PyPI; shoebot docs index, getting started, install and tutorial pages; basil.js 2 technical and getting-started tutorials and reference; the installed shoebot 1.4.0 and drawbot-skia 0.5.1 packages
- Checked: both render, not blank, viewed (stddev 47.5 and 60.4); drawbot poster 595x842 with PDF and SVG, 6 runs byte-identical; shoebot SVG has outlined glyphs and 2 runs identical. Found: the drawbot-skia star import shadows `random`, one first-run segfault, shoebot needs girepository/Pango typelibs and setuptools<81. Untested: the DrawBot app (macOS), shoebot's window and sliders, basil.js (needs InDesign)
- Coverage: shoebot, DrawBot, basil.js row gap -> partial, removed from the gap queue

## 2026-12-14: Puck.js, Phidgets and libgpiod (physical-computing)
- Added: `puck/sensor_beacon.js` (Puck.js puts light, temperature, battery and a press counter in BLE
  manufacturer data under 0x0590); `examples/puck_adverts.py` (AD-structure parser, decoder, repeat and
  wrap handling, OSC out, `--scan` with bleak); `examples/phidgets_to_osc.py` (VINT hub-port
  VoltageRatioInput -> 1-euro -> OSC); `examples/gpiod_button_led.py` (libgpiod v2 edge events, debounce,
  LED, OSC); `references/boards-ble-phidgets-gpio.md`; verify.sh steps; `gallery/physical-computing/puck_beacon_sim.png`.
- Sources: espruino.com BLE Advertising, Puck.js and Puck.js reference pages; phidgets.com Voltage Ratio
  Input Guide and a Phidgets docs extract; pypi.org gpiod; BeagleBone Cookbook gpiod page; the installed
  phidget22 and gpiod packages.
- Checked: the beacon script ran in Node against an Espruino stand-in (120 simulated s, 67 adverts, every
  field decoded within rounding, 6 presses forwarded once); phidget22 opens time out with EPHIDGET_TIMEOUT
  and pre-attach settings raise EPHIDGET_NOTATTACHED; gpiod settings and EdgeEvent handling checked,
  bounces rejected. Untested: any real Puck.js, Phidget, BLE adapter or GPIO chip, real Espruino firmware.
- Coverage: Puck.js, BeagleBoard, Phidgets gap -> partial, removed from the gap queue

## 2026-12-14: Vertex shader art (glsl-shaders)
- Added: `scripts/vsa-render.mjs`, a headless renderer for vertexId-only vertex shaders (vertexshaderart.com names:
  `vertexId`, `vertexCount`, `time`, `resolution`, `mouse`, `v_color`; seven primitive modes; header line for mode and
  count); `examples/vertexshaderart/phyllotaxis-bloom.vert` (golden-angle point spiral with a travelling ring) and
  `harmonograph-strip.vert` (one damped harmonograph LINE_STRIP); `references/vertexshaderart.md`; a verify.sh section.
- Sources: webglfundamentals "Drawing without data"; ossia score's Vertex Shader Art process and language pages.
- Checked: both shaders compile as GLSL ES 1.00 vertex shaders with glslangValidator; renders at t=2 not blank
  (stddev 47.7, 21.0), viewed, and differ from t=3.5; glsl-shaders verify passes. Untested: vertexshaderart.com
  itself, sound/touch textures, ossia score, TRIANGLES modes.
- Coverage: Vertexshaderart gap -> verified, removed from the gap queue

## 2026-12-14: OPENRNDR (native-frameworks)
- Added: `examples/openrndr/` (Gradle Kotlin project; `Orbits.kt` draws 420 seeded orbit trails around four
  attractors as one batched `contours()` call with a position-tinting shade style, into an offscreen render
  target, saves a PNG and exits), `references/openrndr.md`, SKILL.md quick start, skeleton and gotchas, check 5 in
  `scripts/check_examples.sh`.
- Sources: Maven Central metadata and POMs for OPENRNDR 0.5.0 and the sources jars of openrndr-application,
  openrndr-application-glfw and openrndr-draw. No web page opened.
- Checked: built with Gradle 8.14 / Kotlin 2.4.21 / OPENRNDR 0.5.0 / LWJGL 3.4.3 and run on OpenJDK 21 under xvfb
  (llvmpipe, OpenGL 4.5 core); two renders with seed 7 are pixel-identical and not blank (stddev 44.7);
  `gallery/native-frameworks/openrndr_orbits.png` inspected visually. orx, live windows and other OS natives untested.
- Coverage: OPENRNDR gap -> verified.

## 2026-12-14: Shader Park (glsl-shaders)
- Added: `examples/shader-park/coral-bloom.sp.js` (a Shader Park sculpture: noise-displaced core, 7 radially repeated
  tilted tori and a bead rim, smooth-blended, an `input()` slider), `scripts/sp-to-frag.mjs` (compiles sculpt code with
  shader-park-core and ports its GLSL ES 3.00 output to a ShaderToy `mainImage` that also compiles as ES 1.00),
  `references/shader-park.md`, SKILL.md quick start, gotchas and verification notes.
- Sources: the shader-park-core 0.2.8 npm package (README and bundled source). No web page opened.
- Checked: Shader Park's own ES 3.00 output compiles with glslangValidator; the port, with and without `--bg`, passes
  `validate.sh` (ES 1.00, ES 3.00, WebGL1 loop lint); rendered on headless-gl at t=2 and t=3.5 (frames differ,
  stddev 54.1); `gallery/glsl-shaders/shader-park-coral-bloom.png` inspected visually. Shader Park's three.js, p5,
  TouchDesigner, Hydra and browser targets are untested.
- Coverage: Shader Park gap -> verified (online editors section).

## 2026-12-14: stack.gl and glslify (web-3d-engines-and-dcc)
- Added: `examples/stackgl/stackgl-noise-bloom.mjs` (glslify inlines glsl-noise simplex 3D, glsl-hsl2rgb and
  glsl-fast-gaussian-blur; gl-shader, gl-fbo and a-big-triangle run a field pass, a blur pass and a bloom composite on
  headless-gl), SKILL.md patterns and gotchas, a stack.gl section in `references/web-engines.md`.
- Sources: the READMEs of the 8 npm packages used. No web page opened.
- Checked: 7 checks (glslify output, gl-shader reflection, determinism, time change 87.1%, bloom brightness 41.7 to 48.9);
  `gallery/web-3d-engines-and-dcc/stackgl-noise-bloom.png` inspected visually.
- Coverage: stack.gl gap -> verified.

## 2026-12-14: PicoGL.js (web-3d-engines-and-dcc)
- Added: `examples/picogl/` (transform-feedback particle swirl with ping-pong buffers and RASTERIZER_DISCARD, then one
  instanced draw reading a std140 uniform block; `index.html` for the browser, `check-picogl.mjs` for Node),
  `scripts/fake-webgl2.mjs` (recording WebGL2 stand-in), SKILL.md patterns and gotchas, a PicoGL section in
  `references/web-engines.md`.
- Sources: the picogl 0.17.9 npm package (README, CHANGELOG, types.d.ts, module sources). No web page opened.
- Checked: glslangValidator compiles the 4 GLSL ES 3.00 shaders; 13 recorded-call checks on PicoGL's own code; seeded
  data deterministic; found that PicoGL packs a float after a vec3 at offset 4 while std140 says 3. No pixels: no WebGL2
  headless here (headless-gl is WebGL1, no browser), so the render is untested.
- Coverage: picogl.js gap -> partial.

## 2026-12-14: luma.gl v10 (web-3d-engines-and-dcc)
- Added: `examples/luma/luma-instanced-field.mjs`, a luma.gl engine `Model` with 4000 instanced discs (one interleaved
  instance buffer, WGSL source, a uniform-only shader module driven by `shaderInputs.setProps`), rendered in Node through
  WebGPU (Dawn) with `webgpuAdapter.attach`; `scripts/webgpu-node.mjs`; SKILL.md patterns and gotchas; a luma.gl section in
  `references/web-engines.md`.
- Sources: luma.gl home, getting-started, engine package page, engine cookbook, Model API page; the npm type definitions.
- Checked: uniform triangle colour read back exactly; same time gives identical pixels, time 1.5 differs on 60.9%;
  coverage 60.5%, `setInstanceCount(2000)` 27.5%; both frames viewed (stddev 58.3, 58.6). WebGL2 adapter, browser canvas
  and AnimationLoop untested.
- Coverage: luma.gl gap -> verified.

## 2026-12-14: css-doodle (generative CSS grid patterns)
- Added: css-doodle section and `references/css-doodle.md` in skills/web-motion-ui; `examples/vanilla/css-doodle/index.html` (three seeded grid doodles: leaves, Truchet arcs, random shapes) and three `@svg` drawings in `svg/*.cssd`; `scripts/render-css-doodle.mjs` wired into the skill's verify; three renders in `gallery/web-motion-ui/`
- Sources: css-doodle.com home, getting started and reference pages; yuanchuan.dev article on the @svg syntax; the css-doodle 0.74.0 npm package (README, licence, generator type definitions, shape presets)
- Checked: `@svg` code through css-doodle's own Node generator, rasterized with resvg, not blank, viewed, same seed identical and another seed different; the grid doodles through the generator's `image()`: cell counts match the grids, seeded output repeats, no warnings, colours from the palette; selector behaviour (@nth, @at, @row, @even, @match) checked on generated CSS. Untested: the page in a browser (no Chromium here, download hosts blocked), `update()`, `export()`, animation
- Coverage: css-doodle row gap -> partial, removed from the gap queue

## 2026-12-14: Structure Synth / EisenScript rule grammar
- Added: `examples/eisenscript.py` in skills/generative-algorithms, our own interpreter for an EisenScript subset (weighted rules, `md N > rule`, chained loops, geometry and HSV colour transforms, colour pools, `#define`, box/grid/sphere/line/point) with a numpy z-buffer PNG renderer and OBJ export; three scripts in `examples/eisenscript/`; `references/grammars.md`; three renders in `gallery/generative-algorithms/`
- Sources: structuresynth.sourceforge.net home, reference and Learn pages; the Structure Synth entry in awesome-creative-coding
- Checked: `--selftest` 9/9 (loop counts from the Learn page, transform order, 3:1 weights, retirement, maxdepth, maxobjects, minsize, same seed gives same build); all three scripts render, not blank, viewed; OBJ counts match. Untested: the real Structure Synth app (not installed), its raytracer, triangle/mesh primitives, image colour pools
- Coverage: Structure Synth row gap -> verified, removed from the gap queue

## 2026-12-13: py5 (Processing in Python)
- Added: py5 section in skills/native-frameworks (SKILL.md quick start, module-mode pattern, gotchas), runnable `examples/py5/flow_field.py` (numpy wash via create_image_from_numpy + Processing noise() flow lines), py5 render step in `scripts/check_examples.sh`, render in `gallery/native-frameworks/py5_flow_field.png`
- Sources: py5coding.org home, install, modes, and the run_sketch, create_graphics, create_image_from_numpy and save_frame reference pages; pypi.org/project/py5
- Checked: py5 0.10.12a0 on OpenJDK 21 under xvfb; image not blank (stddev 39.3); two renders with seed 7 are pixel-identical, seed 8 differs. Found that `import py5` fails without a display. Untested: SVG/PDF export (a quick SVG test hung and was stopped), Jupyter/py5bot, P2D/P3D
- Coverage: py5 row gap -> verified, removed from the gap queue
