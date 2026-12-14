# Python vector drawing: DrawBot, shoebot (NodeBox grammar) and basil.js

Three small "Processing for designers" environments that put type and shapes on a page and export vector
files. They share one idea: a short imperative script, a page, fill/stroke state and `text()`.

## DrawBot API (drawbot-skia here)
- DrawBot is a macOS app; its plain API (`newPage`, `fill`, `rect`, `oval`, `font`, `fontSize`,
  `fontVariations`, `text`, `savedState`, `translate`, `rotate`, `saveImage`) is also implemented by
  **drawbot-skia** (Apache-2.0, pre-alpha, v0.5.1 on PyPI) on top of Skia, so it runs on Linux.
  Import it with `from drawbot_skia.drawbot import *`; it also has a CLI, `drawbot script.py out.png`.
- Exports: PNG, JPEG, PDF, MP4 and SVG (by the file extension given to `saveImage`).
- Missing in drawbot-skia per its page: `textBox`, `FormattedString`, multi-line text and GIF. Lay out
  lines yourself with one `text()` call per line.
- Origin is bottom-left and units are points (A4 = 595 x 842).
- Example: `examples/python-vector/drawbot_poster.py` (dot field driven by a radial wave, a `wght` ramp of
  the bundled Space Grotesk variable font, a ring of letters set with `savedState`/`translate`/`rotate`).
  It tries `from drawBot import *` first, so it should also run in the app; that path is untested here.

Gotchas found here:
- `from drawbot_skia.drawbot import *` exports a `random` name, which shadows the `random` module if you
  imported it first. Import modules after the star import or avoid the name.
- The very first run in a fresh container exited with a segfault (139); every run after it (6/6) passed
  with identical bytes. Most likely the font cache being built on first use. Re-run once before debugging.
- In the SVG export text stays as `<text>` elements and circles are `<ellipse>`, not outlined paths, so
  the SVG needs the font installed where it is opened. Use the PDF when the font must travel.

## shoebot (NodeBox 1 grammar on cairo)
- `.bot` files are Python with drawing commands as globals: `size`, `background`, `colormode(HSB)`,
  `fill`, `stroke`, `rect`, `oval`, `push`/`pop`, `translate`, `rotate`, `transform(CENTER)`, `font`,
  `fontsize`, `text`, and `var(...)` for variables that the windowed mode can expose.
- Headless render: `sbot file.bot -o out.png` (also `.svg`, `.ps`, `.pdf`); `-w` opens a window.
- Origin is top-left, units are pixels. Its docs point to the NodeBox 1 tutorials for the language.
- Example: `examples/python-vector/shoebot_grid.bot` (a rotated-square tiling whose angle and colour follow
  a smooth field, plus typeset words). No `random`, so runs are identical.
- Its SVG export (cairo) has no `<text>`: glyphs become outline paths placed with `<use>` (31 here), so
  the SVG opens correctly without the font. 419 `<path>` elements in this example.

Install notes found here (shoebot 1.4.0 from PyPI, Python 3.13, Debian):
- needs the GObject introspection build files and Pango typelibs:
  `apt-get install libgirepository-2.0-dev gir1.2-pango-1.0 gir1.2-pangocairo-1.0`
- needs `pkg_resources`, which newer setuptools no longer ships: `pip install "setuptools<81"` in its venv.
- verify.sh looks for `sbot` on PATH or in `$SBOT`, and prints SKIPPED when neither is set.

## basil.js (InDesign scripting) - reference only, untested
- basil.js is a JavaScript library that wraps the InDesign scripting API in a Processing-like style:
  scripts add page items (rectangles, ellipses, lines, text frames) to an InDesign document.
- Needs Adobe InDesign (CC 10 or later per its getting-started page); basil goes in
  `~/Documents/basiljs`, scripts run from the Scripts panel or the ExtendScript Toolkit.
- Reference names (basil.js 2): `size`, `units`, `margins`, `page`, `addPage`, `rect`, `ellipse`, `line`,
  `fill`, `stroke`, `noFill`, `text`, `textSize`, `textFont`, `typo`, `random`, `noise`, `loadCSV`,
  `loadJSON`, `mode`, `noLoop`, `println`, `inspect`.
- Nothing here can run it (no InDesign). For the same poster ideas headlessly, use the DrawBot or
  opentype.js examples in this skill; export PDF/SVG and place them in InDesign.

## Choosing
| need | use |
|---|---|
| quick poster/PDF in Python, variable fonts | DrawBot API (drawbot-skia off macOS) |
| NodeBox-style sketches, SVG with outlined paths | shoebot |
| generative layout inside an InDesign document | basil.js (needs InDesign) |
| exact glyph geometry, browser output | opentype.js examples in this skill |
