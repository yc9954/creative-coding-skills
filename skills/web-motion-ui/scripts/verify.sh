#!/usr/bin/env bash
# Headless verification for web-motion-ui (no real browser):
#   esbuild compile of every example + demo page, pure-math unit tests, react-dom/server SSR markup,
#   jsdom-mounted interaction tests on a manual frame clock, headless-gl shader stills, the OGL React
#   component rendering through a real WebGL1 context, Canvas-2D renders, css-doodle generator checks + @svg renders,
#   Theatre.js keyframe playback from a hand-written saved state, contact sheet, blank-image check.
# Usage: bash scripts/verify.sh [outdir]      (default: <repo>/gallery/web-motion-ui)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="$(mkdir -p "${1:-$ROOT/gallery/web-motion-ui}" && cd "${1:-$ROOT/gallery/web-motion-ui}" && pwd)"
cd "$HERE/scripts"
[ -d node_modules/@theatre/core ] || npm ci --no-audit --no-fund >/dev/null
echo "== build";   node build.mjs
echo "== math";    node test-math.mjs
echo "== ssr";     node test-ssr.mjs
echo "== dom";     node test-dom.mjs
echo "== shaders"; node render-shaders.mjs "$OUT"
echo "== ogl";     node test-ogl.mjs "$OUT"
echo "== canvas";  node render-canvas.mjs "$OUT"
echo "== css-doodle"; node render-css-doodle.mjs "$OUT"
echo "== theatre"; node test-theatre.mjs "$OUT"
echo "== lottie (rlottie)"
if python3 -c "import rlottie_python" 2>/dev/null; then
  python3 "$HERE/examples/lottie/lottie_check.py" --out "$OUT/lottie_check.png" --json /tmp/cc_lottie.json
  cmp -s /tmp/cc_lottie.json "$HERE/examples/lottie/cc-lottie.json" && echo "cc-lottie.json matches the generator" \
    || { echo "FAIL cc-lottie.json differs from lottie_check.py output"; exit 1; }
else
  echo "SKIPPED lottie (pip install rlottie-python)"
fi
echo "== images"
python3 contact-sheet.py "$OUT"
python3 "$ROOT/scripts/check_image.py" "$OUT"/*.png "$OUT"/seq/*.png
rm -rf .build
echo "verify: ALL PASSED"
