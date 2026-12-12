# Data art: from dataset to piece

## Decide what the piece is for
- **Informative data art** keeps a legend, scale and honest encodings (length, area ∝ value,
  equal-area maps). **Expressive data art** may drop axes, but every visual decision should still
  be traceable to a data field or a stated seed. Write the mapping down (field -> channel) before
  drawing; it becomes the wall label.
- One dataset, three readings: overview (shape of the whole), pattern (rhythm, cluster, flow),
  detail (one highlighted record). Pick one per piece.

## Encodings that hold up as art
| data | strong encoding | art forms |
|---|---|---|
| part-of-whole, hierarchy | area (treemap, pack, sunburst) | mosaics, Albers squares, cell biology |
| flows between groups | ribbon width (sankey, chord) | weaving, string art, rivers |
| networks | position via force layout, edge bundling | constellations, neural webs |
| time | angle (radial), x position, rhythm marks | spirals, tree rings, musical staves |
| space | projection + colour/size | dot globes, contour maps, ridgelines over terrain |
| density/scalar fields | dot density (stippling), contours, hatching | engraving, pointillism, topography |

- Area must scale with value: use `d3.scaleSqrt` for radii, never linear radius.
- Colour: sequential for magnitude, diverging around a meaningful zero, categorical ≤ 8 hues.
  Interpolate in Lab/HCL. Test greyscale legibility (convert the PNG to L and look).
- Rhythm in time series shows best when the period maps to a full turn or a row (day-of-year ->
  angle, week -> column). Check the rhythm is really in the data (autocorrelation at that lag)
  before building a piece around it.

## Data sources without surprises
- Bundle only data you are allowed to redistribute (public domain, CC0, or a licence whose
  attribution terms you meet). Record source, licence and retrieval date next to the file.
  The examples here use only synthetic data plus world-atlas (ISC-licensed npm package).
- Prefer synthetic or simulated data for templates and tests; make the generator seeded.
- For live data in an installation, cache the last good response and render from the cache, so a
  network outage never blanks the screen.

## Data to sound
Sonification maps fields to pitch (log frequency, quantised to a scale), loudness, duration,
pan and timbre; time series map naturally to a playhead. Build the audio side with the
**sound-and-livecoding** skill (Tone.js / Web Audio / Strudel) and drive visuals and audio from
the same normalised data array so they stay in sync. Keep pitch ranges within roughly 2-4
octaves and use a musical scale; raw linear Hz mappings sound random.

## Data to physical
- **Pen plotter**: export lines only (no fills), in mm, one layer per colour; ridgelines, contour
  maps, stipples and hatching plot well. Use the **plotter-svg** skill to clip hidden lines, hatch
  areas and order paths.
- **Projection**: author in physical units of the surface and warp with the
  **projection-mapping** skill (e.g. a dot globe on a sphere, a sankey along a table runner).
- **Print**: render SVG at 300 dpi (`cairosvg.svg2png(..., dpi=300)` or `output_width`), keep
  strokes ≥ 0.25 pt, and convert colours to the printer's profile late. See the export-and-delivery
  skill for print sizes.
- **Fabrication**: treemaps and Voronoi cells become laser-cut or CNC tiles; extrude values as
  heights (3D printing: write STL from a height grid).
