# Sources

Pages opened while writing this skill (2026-12):

- opentype.js README — https://cdn.jsdelivr.net/gh/opentypejs/opentype.js@master/README.md
- p5.js `textToPoints` reference — https://p5js.org/reference/p5.Font/textToPoints/
- MDN, Variable fonts guide — https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_fonts/Variable_fonts_guide
- textmode.js — https://code.textmode.art/
- Floyd–Steinberg dithering — https://en.wikipedia.org/wiki/Floyd%E2%80%93Steinberg_dithering
- Atkinson dithering — https://en.wikipedia.org/wiki/Atkinson_dithering
- Ordered dithering / index matrix — https://en.wikipedia.org/wiki/Index_matrix (redirects to Ordered dithering)
- Tanner Helland, "Image Dithering: Eleven Algorithms and Source Code" — https://tannerhelland.com/2012/12/28/dithering-eleven-algorithms-source-code.html
- Halftone — https://en.wikipedia.org/wiki/Halftone
- Pixel sorting implementation notes — https://github.com/DavidMcLaughlin208/PixelSorting
- TIC-80 — https://tic80.com/
- TIC-80 wiki, Palette (Sweetie 16 values) — https://github-wiki-see.page/m/nesbox/TIC-80/wiki/Palette
- awesome-creative-coding (category survey) — https://github.com/terkelg/awesome-creative-coding
- Fonts and their licences: https://github.com/google/fonts/tree/main/ofl/spacegrotesk and
  https://github.com/google/fonts/tree/main/ofl/spacemono (files fetched from raw.githubusercontent.com)

## Found by running code here (not from a page)
- opentype.js 2.0.1 `font.getPath` throws on Space Mono's chained-context `ccmp` lookup → glyph-by-glyph layout.
- `glyph.getPath(x, y, size, opts, font)` needs the font argument for variation settings to apply.
- cairosvg 2.9.1 renders `hsl()` fills as black → use `rgb()`.
- Pillow's `ellipse` box is inclusive → dots 1 px too wide unless the radius is reduced by 0.5.
- Space Mono has no U+2500 box-drawing glyphs (fontTools cmap).
