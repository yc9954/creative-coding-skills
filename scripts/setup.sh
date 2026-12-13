#!/usr/bin/env bash
# Installs what the examples' renderers and checks need. Safe to re-run.
# Node >= 20 and Python >= 3.10 expected. System tools are only reported, never installed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
echo "== npm installs"
find "$ROOT/skills" -name package.json -not -path '*/node_modules/*' | while read -r p; do
  d="$(dirname "$p")"; echo "-- ${d#$ROOT/}"; (cd "$d" && npm install --no-audit --no-fund --silent)
done
echo "== python packages"
python3 -m pip install --quiet numpy pillow opencv-python-headless cairosvg fonttools matplotlib python-osc mido
echo "== optional system tools (install with your package manager if a skill needs them)"
for t in ffmpeg ffprobe glslangValidator xvfb-run g++ java cargo; do
  if command -v "$t" >/dev/null; then echo "  ok      $t"; else echo "  missing $t"; fi
done
cat <<'TXT'
  ffmpeg/ffprobe     export-and-delivery, audio-reactive (video)
  glslangValidator   glsl-shaders validate.sh (apt: glslang-tools, brew: glslang)
  xvfb-run           headless WebGL on Linux servers (glsl-shaders, threejs); not needed on a desktop
  g++                physical-computing host test of the Arduino framing code
  java               native-frameworks Processing parse check
  cargo              native-frameworks nannou check (CHECK_NANNOU=1)
  bpy (optional)     web-3d-engines-and-dcc Blender example: python3.13 -m venv ~/.cache/cc-bpy-venv && ~/.cache/cc-bpy-venv/bin/pip install bpy
  py5 (optional)     native-frameworks py5 example (Java 17+, display or xvfb-run): python3 -m venv ~/.cache/cc-py5-venv && ~/.cache/cc-py5-venv/bin/pip install py5 numpy pillow
TXT
