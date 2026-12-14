# Rule grammars for 3D structures (EisenScript / Structure Synth)

Structure Synth (Mikael Hvidtfeldt Christensen, GPL/LGPL) builds 3D structures from a small rule
language, EisenScript, inspired by Chris Coyne's Context Free (CFDG). `examples/eisenscript.py` is
our own interpreter for a subset of that language, written from the public reference and Learn pages
(no Structure Synth source used). Use it when the look is "recursive, self-similar, architectural":
branching stems, towers, spirals, lattices, colour cubes. For 2D branching prefer `lsystem_plants.py`
or `space_colonization.py`.

## Run
```bash
python3 examples/eisenscript.py --script examples/eisenscript/branching_tree.es --out tree.png
python3 examples/eisenscript.py --script my.es --seed 4 --out a.png --obj a.obj   # OBJ for Blender/three.js
python3 examples/eisenscript.py --selftest
```

## The language in one screen
```
set maxdepth 260          // generations to expand (default 1000)
set maxobjects 9000       // stop after this many primitives
set minsize 0.08          // drop a branch when the frame's unit-cube diagonal is shorter
set seed 11               // our --seed overrides it
set background #14161c
set colorpool list:#e07a5f,#3d405b   // also randomhue, randomrgb, greyscale; used by `color random`
#define STEP 0.45         // plain text substitution

{ color #e9d8b4 } stem                 // top level: start the rule `stem`
rule stem w 30 { box { y STEP rx 2.5 s 0.993 h 0.8 } stem }
rule stem w 2  { { rz 28 s 0.85 } stem  { ry 180 rz 28 s 0.85 } stem }
rule R md 20 > leaf { ... }            // after 20 uses of R in a branch, call `leaf` instead
```
- **Same-name rules** are alternatives; one is picked at random, weighted by `w` (default 1).
- **Transform block** `{ ... }` applies to the action after it: `x y z` move, `rx ry rz` rotate
  (degrees, about the unit cube's centre), `s f` or `s fx fy fz` scale (about the centre), `m` 3x3
  matrix, `fx fy fz` mirror; colour: `h`/`hue` add (wraps 360), `sat`, `b`, `a` multiply, `color`
  sets (`color random` draws from the colour pool), `blend #rgb strength`.
- **Order:** inside one block the rightmost operation acts first, like matrix multiplication
  (`{ x 1 rz 90 }` rotates the box then moves it along the old x; `{ rz 90 x 1 }` moves along the
  rotated x). The self-test checks both.
- **Loops:** `n * { ... } target` places n copies, copy k with the block applied k times.
  `3 * { x 2 } box` puts boxes at x = 2, 4, 6. Loops chain: `10 * {x 1 hue 36} 10 * {y 1 sat 0.9} box`.
- **Every action in a rule body starts from the rule's own frame**; one action does not move the next.
- **Primitives:** `box` (unit cube [0,1]^3 in the local frame), `grid` (its wireframe), `sphere`,
  `line` (along x), `point`.

## Recipes
| Look | Grammar shape | Knobs |
|---|---|---|
| curling stem / tentacle | rule calls itself once with `y step rx a s 0.99` | a = curl per step, s = taper |
| tree / coral | 3 growth rules (w 30 each) + 1 fork rule (w 1-3) calling itself twice | fork weight = bushiness; `minsize` ends twigs |
| spiral staircase | `40 * { y 0.3 ry 15 } box` | step, twist |
| lattice / city | nested loops `n * {x 1} m * {z 1} tower` + random-height rule alternatives | weights of tall vs short |
| colour solid | three chained loops with `hue`, `sat`, `b` | step size per axis |

## Gotchas
- Two self-calls per step double the work each generation: cap with `maxobjects` or shrink with
  `s < 1` plus `minsize`, otherwise the build never ends.
- A rule with only alternatives that all recurse forever needs `maxdepth` or a `md N` retirement.
- Hue in EisenScript is in degrees and *adds*; sat/brightness/alpha *multiply* and clamp to [0,1].
- Our random stream is one per build, so the same script and seed give the same structure here, but
  not the same structure as in Structure Synth itself.
- Wireframe `grid`/`line` render as 1-px lines in the preview; for print, export OBJ and render in
  Blender (see `web-3d-engines-and-dcc`) or replace them with thin boxes.

## Not implemented (use the real app for these)
Structure Synth's raytracer and template exporters (Sunflow, POV-Ray), `triangle[...]`, `mesh`,
`set colorpool image:...`, `set seed initial`, JavaScript animation. Not checked against the real
application: it was not installed here.
