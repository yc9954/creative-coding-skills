# Seam carving (content-aware resizing)

`examples/seam_carving.py` resizes a picture or a video frame by removing or inserting seams, the cheapest
8-connected paths of one pixel per row (or column), so that empty sky or wall goes first and objects keep
their shape. Useful for retargeting artwork to another aspect ratio, for removing an object, and as a glitch
or "melting" effect when pushed past its limits.

## The algorithm
- Energy, backward (Avidan and Shamir 2007): `e = |dI/dx| + |dI/dy|`. Cumulative cost
  `M(i, j) = e(i, j) + min(M(i-1, j-1), M(i-1, j), M(i-1, j+1))`; the seam ends at the smallest value of the last
  row and is traced back through the stored choices. O(H W) per seam.
- Energy, forward (Rubinstein, Shamir and Avidan 2008): charge the edges a removal creates.
  `C_U = |I(i, j+1) - I(i, j-1)|`, `C_L = C_U + |I(i-1, j) - I(i, j-1)|`, `C_R = C_U + |I(i-1, j) - I(i, j+1)|`;
  `M(i, j) = P(i, j) + min(M(i-1, j-1) + C_L, M(i-1, j) + C_U, M(i-1, j+1) + C_R)`, P an optional per-pixel weight.
- Remove k seams: recompute after every removal (the image changed). Keep a map of original columns to draw the
  seams or to enlarge.
- Enlarge by k: find the first k seams removal would take, duplicate each once (new pixel = mean of the seam pixel
  and its neighbour). Inserting the single best seam k times only stretches one stripe. Past about 50% the paper
  enlarges in steps.
- Object removal: P = -large on the object (and +large on what to protect); remove seams until no object pixel is
  left; enlarge back if the old width is wanted. Heights: transpose. Both dimensions: the paper's transport map
  picks the order of horizontal and vertical seams (not implemented here).

## What the selftest measured (`--selftest`, 10 checks in about 5 s)
- The DP seam equals the brute-force best of every 8-connected path on 40 random 6x5 grids, for both energies.
- The forward cost of a seam equals the summed |difference| of the pixel pairs that become neighbours, exactly,
  for seams that stay off the edge columns.
- Edge columns: removing one joins no new neighbours, so the exact cost there is 0. Taken literally, every seam
  becomes a straight edge column (100% of 60) and carving turns into cropping (a disc near the edge squashed to
  0.31 aspect). The paper's formulas replicate the edge pixel, which charges `|I(i,1) - I(i,0)|`; the example does that.
- Objects: carving 25% off a picture with three textured discs keeps them round (aspect 1.00), bicubic scaling
  makes them 0.74-0.77.
- Lines: four thin lines across a textured field, 30% carved, come out in 5 pieces with backward energy and unbroken
  (4) with forward energy.
- Flat objects: a flat red disc costs forward energy nothing inside, so forward carving squashed it to 0.79 where
  backward kept 1.00; a protect mask brought it back to 1.00. In the gallery's room the small yellow ball shrinks
  with forward energy and grows wide when enlarging, for the same reason. Protect what matters, or mix the energies.
- Enlarging 240 -> 288 with 48 distinct seams per row: no run of identical columns longer than 2; inserting the best
  seam 48 times gives a run of 34.
- Removing a disc of 34 px (with margin) took 33 seams and left no pixel of it; the other discs kept their shape.
- Speed in NumPy (row loop, vectorised over columns): 5-8 ms per seam at 240x150.

## Elsewhere
- ImageMagick: `-liquid-rescale` (needs liblqr). GIMP: the Liquid Rescale plug-in. Photoshop: Content-Aware Scale.
  Not run here.
- Video: carve seams over x-y-t with graph cuts (Rubinstein 2008), not frame by frame, or the frames flicker.
