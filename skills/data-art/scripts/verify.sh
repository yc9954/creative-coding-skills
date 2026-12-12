#!/usr/bin/env bash
# Render every data-art example headlessly (D3 / Plot / Vega-Lite in Node via jsdom -> SVG,
# matplotlib in Python -> PNG), rasterise SVGs with cairosvg, check every PNG is non-blank, and
# fail if any example's own numeric checks fail. Also checks determinism and the browser template.
# Usage: bash scripts/verify.sh [outdir]      (default: <repo>/gallery/data-art)
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/gallery/data-art}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
python3 -c 'import numpy, PIL, cairosvg, matplotlib' 2>/dev/null || { echo "need: pip install numpy pillow cairosvg matplotlib"; exit 1; }
[ -d "$HERE/scripts/node_modules" ] || (cd "$HERE/scripts" && npm install --no-audit --no-fund >/dev/null) || exit 1
FAIL=0

for f in "$HERE"/examples/*.mjs; do
  name=$(basename "$f" .mjs)
  t0=$(date +%s.%N)
  if ! (cd "$HERE/examples" && node "$f" --out "$OUT/$name.svg"); then echo "FAIL $name (example exited non-zero)"; FAIL=1; continue; fi
  python3 -c "import cairosvg,sys; cairosvg.svg2png(url=sys.argv[1], write_to=sys.argv[2], output_width=1200)" "$OUT/$name.svg" "$OUT/$name.png" \
    || { echo "FAIL $name (cairosvg)"; FAIL=1; continue; }
  python3 -c "print(f'   rendered in {$(date +%s.%N)-$t0:.1f}s')"
done
for f in "$HERE"/examples/*.py; do
  name=$(basename "$f" .py)
  (cd "$HERE/examples" && python3 "$f" --out "$OUT/$name.png") || { echo "FAIL $name"; FAIL=1; }
done

echo "== image check"
python3 "$ROOT/scripts/check_image.py" "$OUT"/*.png || FAIL=1

echo "== determinism (same script twice -> identical SVG)"
for name in voronoi_stipple force_network; do
  (cd "$HERE/examples" && node "$name.mjs" --out /tmp/cc_da_det_$name.svg >/dev/null) || FAIL=1
  if cmp -s /tmp/cc_da_det_$name.svg "$OUT/$name.svg"; then echo "identical: $name"; else echo "DIFFERS: $name"; FAIL=1; fi
done

echo "== template script parses"
python3 - "$HERE/templates/d3-sketch.html" > /tmp/cc_da_tpl.mjs <<'PY' || FAIL=1
import re, sys
print(re.search(r'<script type="module">(.*?)</script>', open(sys.argv[1]).read(), re.S).group(1))
PY
node --check /tmp/cc_da_tpl.mjs && echo "d3-sketch.html module script OK" || FAIL=1

if [ $FAIL -ne 0 ]; then echo "verify: FAILED"; exit 1; fi
echo "verify: ALL PASSED -> $OUT"
