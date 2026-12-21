#!/usr/bin/env bash
# Render every typography / textmode example headlessly: Node (opentype.js) examples write SVG that
# cairosvg rasterises; Python (numpy + Pillow) examples write PNG. Each example asserts its own
# numeric checks and exits non-zero on failure; every PNG must pass the repo's blank-image check.
# Usage: bash scripts/verify.sh [outdir]      (default: <repo>/gallery/typography-and-textmode)
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/gallery/typography-and-textmode}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
python3 -c 'import numpy, PIL, cairosvg, fontTools, matplotlib' 2>/dev/null || { echo "need: pip install numpy pillow cairosvg fonttools matplotlib"; exit 1; }
[ -d "$HERE/scripts/node_modules" ] || (cd "$HERE/scripts" && npm install --no-audit --no-fund >/dev/null) || exit 1
FAIL=0

echo "== Node / opentype.js examples"
for f in "$HERE"/examples/*.mjs; do
  name=$(basename "$f" .mjs)
  (cd "$HERE/examples" && node "$f" --out "$OUT/$name.svg") || { echo "FAIL $name"; FAIL=1; continue; }
  python3 -c "import cairosvg,sys; cairosvg.svg2png(url=sys.argv[1], write_to=sys.argv[2], output_width=1200)" "$OUT/$name.svg" "$OUT/$name.png" \
    || { echo "FAIL $name (cairosvg)"; FAIL=1; }
done
n=$(ls "$OUT"/seq/kinetic/frame_*.svg 2>/dev/null | wc -l); echo "kinetic frames written: $n"; [ "$n" -ge 2 ] || FAIL=1

echo "== Python / numpy + Pillow examples"
for f in "$HERE"/examples/*.py; do
  name=$(basename "$f" .py)
  (cd "$HERE/examples" && python3 "$f" --out "$OUT/$name.png") || { echo "FAIL $name"; FAIL=1; }
done
[ -s "$OUT/ascii_art.txt" ] && [ -s "$OUT/textmode_plasma.ans" ] || { echo "FAIL text outputs missing"; FAIL=1; }

echo "== python-vector: DrawBot API (drawbot-skia) and shoebot (NodeBox grammar)"
PV="$HERE/examples/python-vector"
if python3 -c "import drawbot_skia" 2>/dev/null; then
  (cd "$PV" && python3 drawbot_poster.py --out "$OUT/drawbot_poster.png") || { echo "FAIL drawbot_poster"; FAIL=1; }
  python3 - "$OUT" <<'PY2' || { echo "FAIL drawbot_poster outputs"; FAIL=1; }
import sys; from PIL import Image
o = sys.argv[1]
assert Image.open(f"{o}/drawbot_poster.png").size == (595, 842)
assert open(f"{o}/drawbot_poster.pdf", "rb").read(5) == b"%PDF-"
svg = open(f"{o}/drawbot_poster.svg").read()
assert svg.count("<ellipse") > 1000 and svg.count("<text") > 20
print("drawbot_poster: png 595x842, pdf and svg written")
PY2
else
  echo "SKIPPED drawbot_poster (pip install drawbot-skia)"
fi
SBOT=${SBOT:-$(command -v sbot || true)}
if [ -n "$SBOT" ] && [ -x "$SBOT" ]; then
  (cd "$PV" && "$SBOT" shoebot_grid.bot -o "$OUT/shoebot_grid.png" && "$SBOT" shoebot_grid.bot -o "$OUT/shoebot_grid.svg" \
    && "$SBOT" shoebot_grid.bot -o /tmp/cc_ty_sbot2.png) >/dev/null 2>&1 || { echo "FAIL shoebot_grid"; FAIL=1; }
  grep -q "<path" "$OUT/shoebot_grid.svg" && cmp -s /tmp/cc_ty_sbot2.png "$OUT/shoebot_grid.png" \
    && echo "shoebot_grid: svg has paths, png identical on second run" || { echo "FAIL shoebot_grid checks"; FAIL=1; }
else
  echo "SKIPPED shoebot_grid (pip install shoebot; set SBOT=/path/to/sbot)"
fi

echo "== image check"
python3 "$ROOT/scripts/check_image.py" "$OUT"/*.png || FAIL=1

echo "== determinism (second run -> identical bytes)"
(cd "$HERE/examples" && python3 dithering.py --out /tmp/cc_ty_det.png >/dev/null) && cmp -s /tmp/cc_ty_det.png "$OUT/dithering.png" \
  && echo "identical: dithering" || { echo "DIFFERS: dithering"; FAIL=1; }
(cd "$HERE/examples" && node glyph_points.mjs --out /tmp/cc_ty_det.svg >/dev/null) && cmp -s /tmp/cc_ty_det.svg "$OUT/glyph_points.svg" \
  && echo "identical: glyph_points" || { echo "DIFFERS: glyph_points"; FAIL=1; }

echo "== template script parses"
python3 - "$HERE/templates/kinetic-type.html" > /tmp/cc_ty_tpl.mjs <<'PY' || FAIL=1
import re, sys
print(re.search(r'<script type="module">(.*?)</script>', open(sys.argv[1]).read(), re.S).group(1))
PY
node --check /tmp/cc_ty_tpl.mjs && echo "kinetic-type.html module script OK" || FAIL=1

echo "== bundled fonts carry their licence"
ls "$HERE"/examples/fonts/OFL-*.txt >/dev/null 2>&1 && grep -q "SIL OPEN FONT LICENSE" "$HERE"/examples/fonts/OFL-SpaceGrotesk.txt "$HERE"/examples/fonts/OFL-SpaceMono.txt \
  && echo "OFL texts present" || { echo "FAIL licence files"; FAIL=1; }

if [ $FAIL -ne 0 ]; then echo "verify: FAILED"; exit 1; fi
echo "verify: ALL PASSED -> $OUT"
