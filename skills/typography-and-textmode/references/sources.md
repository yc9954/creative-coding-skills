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

## Word clouds (2026-12-19)
- Jason Davies, "How the Word Cloud Generator Works" (spiral placement, pixel sprites, 32-bit packed board,
  Wordle comparison) — https://www.jasondavies.com/wordcloud/about
- d3-cloud README (strategies, defaults, dropped words) — https://cdn.jsdelivr.net/gh/jasondavies/d3-cloud@main/README.md
  (no code copied; the README states no licence)

## Python vector environments (2026-12-14)
- drawbot-skia on PyPI (API subset, exports, missing features, licence) — https://pypi.org/project/drawbot-skia
- Shoebot, getting started (`sbot file.bot -o out.png`, output formats, `-w`) — https://shoebot.readthedocs.io/en/stable/getstarted.html
- Shoebot documentation index (command categories, libraries) — https://shoebot.readthedocs.io/en/stable/
- Shoebot install page — https://shoebot.readthedocs.io/en/stable/install.html
- Shoebot tutorial page (points to the NodeBox tutorials) — https://shoebot.readthedocs.io/en/readthedocs/tutorial.html
- basil.js 2, technical tutorial — https://basiljs2.netlify.app/tutorials/00-technical
- basil.js 2, getting started — https://basiljs2.netlify.app/tutorials/01-getting-started
- basil.js 2, reference — https://basiljs2.netlify.com/reference/
- Installed packages read locally for signatures: shoebot 1.4.0, drawbot-skia 0.5.1.

## MSDF text (2026-12-21)
- Chlumsky/msdfgen README (MIT) — https://github.com/Chlumsky/msdfgen
- Chlumsky/msdf-atlas-gen (only its listing in search results; README not opened) — https://github.com/Chlumsky/msdf-atlas-gen

## Found by running code here (not from a page)
- opentype.js 2.0.1 `font.getPath` throws on Space Mono's chained-context `ccmp` lookup → glyph-by-glyph layout.
- `glyph.getPath(x, y, size, opts, font)` needs the font argument for variation settings to apply.
- cairosvg 2.9.1 renders `hsl()` fills as black → use `rgb()`.
- Pillow's `ellipse` box is inclusive → dots 1 px too wide unless the radius is reduced by 0.5.
- Space Mono has no U+2500 box-drawing glyphs (fontTools cmap).
- drawbot-skia star import exports a `random` name that shadows the stdlib module.
- drawbot-skia's first run in a fresh container segfaulted once; later runs identical.
- shoebot 1.4.0 pip install needs libgirepository-2.0-dev, Pango gir typelibs and setuptools<81.
