#!/usr/bin/env bash
# Offline OCR with Tesseract.js in Node: make a poster with known words, read it three ways, check against truth.
# usage: run_ocr.sh [outdir]   (default <repo>/gallery/creative-ml)
# Needs node >= 18, npm (network once, to fetch tesseract.js 7.0.0 and @tesseract.js-data/eng 1.0.0 into the cache),
# python3 + numpy + Pillow. No browser, no CDN at run time; the model loads from node_modules.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../../.." && pwd)
OUT=${1:-"$ROOT/gallery/creative-ml"}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
CACHE=${OCR_CACHE:-"$HOME/.cache/creative-coding-skills/ocr"}; mkdir -p "$CACHE"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
if ! cmp -s "$HERE/package-lock.json" "$CACHE/package-lock.json" || [ ! -d "$CACHE/node_modules/tesseract.js" ]; then
  cp "$HERE/package.json" "$HERE/package-lock.json" "$CACHE/"
  (cd "$CACHE" && npm ci --ignore-scripts --no-audit --no-fund >/dev/null)
fi
cp "$HERE/ocr_poster.mjs" "$CACHE/"   # run from the cache so its imports resolve to the cached node_modules
python3 "$HERE/make_poster.py" "$WORK/poster.png" "$WORK/truth.json" --seed 1
python3 "$HERE/flatten.py" "$WORK/poster.png" "$WORK/flat.png"
python3 -c "import sys; from PIL import Image; Image.open(sys.argv[1]).rotate(270, expand=True).save(sys.argv[2])" \
  "$WORK/poster.png" "$WORK/rot270.png"
node "$CACHE/ocr_poster.mjs" "$WORK/ocr.json" raw="$WORK/poster.png" raw_again="$WORK/poster.png" \
  flat="$WORK/flat.png" rot270="$WORK/rot270.png"
python3 "$HERE/check_ocr.py" "$WORK/truth.json" "$WORK/ocr.json" "$WORK/poster.png" "$OUT/ocr_poster.png" "$OUT/ocr_report.json"
