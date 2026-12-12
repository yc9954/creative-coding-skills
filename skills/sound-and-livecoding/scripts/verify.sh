#!/usr/bin/env bash
# Verify the sound-and-livecoding skill headlessly. Usage: scripts/verify.sh <outdir>
# Needs: node >= 18 + npm (network for the first install), python3 + numpy + Pillow.
# Optional: glslangValidator (compiles Hydra shaders), ruby (syntax of the Sonic Pi file), ffmpeg (m4a previews).
# Env: SL_DEPS=<dir>    reuse an install of scripts/package.json (default: fresh temp dir)
#      WEBAUDIO_LIBDIR  extra LD_LIBRARY_PATH for node-web-audio-api (it links libpipewire-0.3.so.0)
#      REQUIRE_RENDER=1 fail instead of skipping when node-web-audio-api cannot load
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1   # keep the skill folder clean
OUT=${1:-"$(cd "$(dirname "$0")/../../.." && pwd)/gallery/sound-and-livecoding"}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
HERE=$(cd "$(dirname "$0")/.." && pwd); EX="$HERE/examples"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
skips=0

echo "== 1. syntax: every JS module and the inline modules of the HTML pages"
for f in "$EX"/*.js "$EX"/*.mjs; do node --check "$f"; done && echo "JS modules: syntax OK"
for h in tone-sequencer strudel-groove hydra-audio; do
  python3 - "$EX/$h.html" "$WORK/$h.mjs" <<'EOF'
import re, sys
src = open(sys.argv[1]).read()
mods = re.findall(r'<script type="module">(.*?)</script>', src, re.S)
assert len(mods) == 1, "expected one inline module"
open(sys.argv[2], "w").write(mods[0])
EOF
  node --check "$WORK/$h.mjs" && echo "$h.html inline module: syntax OK"
done
if command -v ruby >/dev/null; then ruby -c "$EX/sonicpi-osc.rb"; else echo "ruby not found: Sonic Pi file not checked"; fi

echo "== 2. pinned npm packages (tone, @strudel/core+mini, hydra-synth, node-web-audio-api)"
DEPS=${SL_DEPS:-$WORK/deps}
if [ ! -d "$DEPS/node_modules/tone" ]; then
  mkdir -p "$DEPS" && cp "$HERE/scripts/package.json" "$DEPS/"
  (cd "$DEPS" && npm install --silent --no-audit --no-fund >/dev/null)
fi
node -e "console.log('tone', require('$DEPS/node_modules/tone/package.json').version, '| @strudel/core', require('$DEPS/node_modules/@strudel/core/package.json').version, '| hydra-synth', require('$DEPS/node_modules/hydra-synth/package.json').version)"

echo "== 3. Strudel mini-notation spec (@strudel/core + @strudel/mini)"
(cd "$EX" && node strudel_check.mjs "$DEPS" 2>&1 | grep -v "loaded 🌀\|not in browser") | tee "$OUT/strudel_check.txt"
grep -q "ALL MINI-NOTATION CHECKS PASSED" "$OUT/strudel_check.txt"

echo "== 4. Hydra sketches -> generated GLSL -> glslangValidator"
mkdir -p "$OUT/hydra_glsl"
(cd "$EX" && node hydra_check.mjs "$DEPS" "$OUT/hydra_glsl") | tee "$OUT/hydra_check.txt"
command -v glslangValidator >/dev/null || { echo "glslangValidator not found: shaders generated, not compiled"; skips=$((skips+1)); }

echo "== 5. offline audio render in Node (Web Audio voices, Strudel->scheduler, Tone.js song)"
set +e
(cd "$EX" && LD_LIBRARY_PATH="${WEBAUDIO_LIBDIR:-}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
  node test_render_node.mjs "$DEPS" "$OUT" 2>&1 | grep -v "loaded 🌀\|not in browser"; exit "${PIPESTATUS[0]}")
rc=$?; set -e
if [ $rc = 3 ]; then
  echo "SKIPPED: node-web-audio-api did not load (on Linux it needs libpipewire-0.3.so.0; set WEBAUDIO_LIBDIR)"
  [ "${REQUIRE_RENDER:-0}" = 1 ] && exit 1; skips=$((skips+1))
elif [ $rc != 0 ]; then exit 1; fi

if [ -f "$OUT/tone_song.wav" ]; then
  echo "== 6. spectrogram of the renders"
  python3 "$EX/spectrogram.py" "$OUT/spectrogram.png" "$OUT/tone_song.wav" "$OUT/strudel_groove.wav"
  if command -v ffmpeg >/dev/null; then
    for w in tone_song strudel_groove; do
      ffmpeg -loglevel error -y -i "$OUT/$w.wav" -c:a aac -b:a 128k "$OUT/$w.m4a" && rm "$OUT/$w.wav"
    done
    echo "previews: tone_song.m4a strudel_groove.m4a"
  fi
  echo "== 7. blank-image check (grayscale stddev >= 3)"
  python3 - "$OUT/spectrogram.png" <<'EOF'
import sys
import numpy as np
from PIL import Image
bad = 0
for p in sys.argv[1:]:
    a = np.asarray(Image.open(p).convert("L"), dtype=np.float64)
    ok = a.std() >= 3
    bad += not ok
    print(f"{'OK   ' if ok else 'BLANK'} {p} {a.shape[1]}x{a.shape[0]} stddev={a.std():.1f}")
sys.exit(1 if bad else 0)
EOF
fi
if [ $skips = 0 ]; then echo "ALL CHECKS PASSED -> $OUT"; else echo "PASSED WITH $skips SKIPPED STEP(S) -> $OUT"; fi
