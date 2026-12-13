#!/usr/bin/env bash
# Offline checks for the native-frameworks skill. None of Processing, openFrameworks,
# Cinder or a GPU window is available here, so these are SYNTAX checks only:
#   1. Processing .pde  -> JDK parser (scripts/PdeParse.java), parse only, no Processing jar
#   2. oF GLSL shaders  -> glslangValidator (files carry their own #version 150)
#   3. nannou example   -> `cargo check` (type-checks against the real crate) only if
#                          CHECK_NANNOU=1, because it downloads and builds Bevy (slow)
#   4. py5 example      -> renders examples/py5/flow_field.py to PNG (needs py5 + Java 17+
#                          + a display; xvfb-run is used when there is no DISPLAY), checks
#                          it is not blank and that the same seed gives identical pixels
#   C++ (openFrameworks) is NOT compiled: it needs the oF headers/libs.
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
status=0

echo "== 1. Processing sketches (Java parse only)"
command -v java >/dev/null || { echo "java not found"; exit 5; }
java -Xshare:auto "$here/scripts/PdeParse.java" $(find "$here/examples/processing" -name '*.pde' | sort) 2>&1 \
  | grep -v '^Picked up JAVA_TOOL_OPTIONS' || status=1
[ "${PIPESTATUS[0]}" -eq 0 ] || status=1

echo "== 2. openFrameworks shaders (glslangValidator)"
command -v glslangValidator >/dev/null || { echo "glslangValidator not found"; exit 5; }
for f in $(find "$here/examples/openframeworks" -name '*.vert' -o -name '*.frag' | sort); do
  if out=$(glslangValidator "$f" 2>&1); then echo "OK   ${f#$here/}"; else echo "FAIL ${f#$here/}"; echo "$out"; status=1; fi
done

echo "== 3. nannou (cargo check)"
if [ "${CHECK_NANNOU:-0}" = 1 ]; then
  tmp=$(mktemp -d); cp -r "$here/examples/nannou/nannou_sketch" "$tmp/"
  (cd "$tmp/nannou_sketch" && cargo check --quiet) && echo "OK   nannou_sketch (cargo check)" || { echo "FAIL nannou_sketch"; status=1; }
  rm -rf "$tmp"
else
  echo "SKIP (set CHECK_NANNOU=1; downloads/builds nannou 0.20 + Bevy)"
fi

echo "== 4. py5 (render + determinism)"
gal="${GALLERY:-$here/../../gallery/native-frameworks}"; mkdir -p "$gal"
py=""; run=(); [ -z "${DISPLAY:-}" ] && run=(xvfb-run -a)
for c in "${PY5_PYTHON:-}" "$HOME/.cache/cc-py5-venv/bin/python" python3; do
  [ -n "$c" ] && command -v "$c" >/dev/null && timeout 120 "${run[@]}" "$c" -c "import py5" >/dev/null 2>&1 && { py="$c"; break; }
done
if [ -z "$py" ]; then
  echo "SKIPPED py5 render (no Python with py5; see examples/py5/README.md)"
else
  tmp=$(mktemp -d)
  ok=1
  for f in a b; do
    timeout 180 "${run[@]}" "$py" "$here/examples/py5/flow_field.py" "$tmp/$f.png" --seed 7 >"$tmp/$f.log" 2>&1 || { ok=0; grep -v JAVA_TOOL "$tmp/$f.log" | tail -5; }
  done
  if [ $ok = 1 ] && python3 "$here/../../scripts/check_image.py" "$tmp/a.png" && cmp -s <(python3 -c "from PIL import Image;import sys;sys.stdout.buffer.write(Image.open('$tmp/a.png').convert('RGB').tobytes())") <(python3 -c "from PIL import Image;import sys;sys.stdout.buffer.write(Image.open('$tmp/b.png').convert('RGB').tobytes())"); then
    cp "$tmp/a.png" "$gal/py5_flow_field.png"; echo "OK   py5 flow_field.py: same seed gives identical pixels"
  else echo "FAIL py5 flow_field.py"; status=1; fi
  rm -rf "$tmp"
fi

echo "== openFrameworks C++ / Cinder: not compiled (no SDK here) -> untested"
exit $status
