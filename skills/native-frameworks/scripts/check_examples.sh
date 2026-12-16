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
#   5. OPENRNDR example -> gradle installDist (Kotlin 2.4, OPENRNDR 0.5.0 from Maven Central),
#                          renders Orbits.kt twice under xvfb, checks not blank and identical
#                          pixels for the same seed (SKIP_OPENRNDR=1 to skip; no gradle -> SKIPPED)
#   6. graphics_chain -> our NumPy model of AsyncGraphics/PixelKit chains: --selftest, then
#                        renders the gallery sheet and checks it is not blank
#   7. Processing Java  -> javac HeadlessChecks.java against a real Processing core.jar (the one
#                          py5 bundles, or PROCESSING_JARS=<dir with core.jar, svg/, pdf/>), runs it
#                          under xvfb: 11 checks (colour, HSB, alpha, ADD, seeds, map/lerp,
#                          transforms, pixels[], deterministic poster, SVG and PDF export)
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

echo "== 5. OPENRNDR (gradle build + render twice + determinism)"
orx="$here/examples/openrndr"
if [ "${SKIP_OPENRNDR:-0}" = 1 ] || ! command -v gradle >/dev/null; then
  echo "SKIPPED OPENRNDR render (no gradle, or SKIP_OPENRNDR=1)"
else
  tmp=$(mktemp -d); ok=1
  # build in a copy so build/ and .gradle/ never land in the repo; dependencies come from Maven Central
  cp -r "$orx/build.gradle.kts" "$orx/settings.gradle.kts" "$orx/src" "$tmp/"
  if (cd "$tmp" && timeout 900 gradle -q --no-daemon --max-workers=1 installDist >"$tmp/build.log" 2>&1); then
    for f in a b; do
      timeout 180 "${run[@]}" "$tmp/build/install/openrndr-orbits/bin/openrndr-orbits" "$tmp/$f.png" 7 >"$tmp/$f.log" 2>&1 \
        || { ok=0; grep -vE 'JAVA_TOOL|^\s+at ' "$tmp/$f.log" | tail -5; }
    done
  else ok=0; grep -E '^e: |FAIL|429' "$tmp/build.log" | head -5; fi
  if [ $ok = 1 ] && python3 "$here/../../scripts/check_image.py" "$tmp/a.png" && cmp -s <(python3 -c "from PIL import Image;import sys;sys.stdout.buffer.write(Image.open('$tmp/a.png').convert('RGB').tobytes())") <(python3 -c "from PIL import Image;import sys;sys.stdout.buffer.write(Image.open('$tmp/b.png').convert('RGB').tobytes())"); then
    cp "$tmp/a.png" "$gal/openrndr_orbits.png"; echo "OK   OPENRNDR Orbits.kt: rendered, same seed gives identical pixels"
  else echo "FAIL OPENRNDR Orbits.kt"; status=1; fi
  rm -rf "$tmp"
fi

echo "== 6. graphics_chain (AsyncGraphics/PixelKit-style NumPy model: selftest + render)"
gc="$here/examples/graphics_chain/graphic.py"
if python3 "$gc" --selftest > /tmp/gc_selftest.$$ 2>&1 && grep -q '^0 failed' /tmp/gc_selftest.$$; then
  echo "OK   graphics_chain selftest ($(grep -c '^OK' /tmp/gc_selftest.$$) checks)"
else
  cat /tmp/gc_selftest.$$; echo "FAIL graphics_chain selftest"; status=1
fi
rm -f /tmp/gc_selftest.$$
if python3 "$gc" --out "$gal/graphics_chain.png" >/dev/null && python3 -c "
import sys, numpy as np; from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB'), float)
sys.exit(0 if a.std() > 20 else 1)" "$gal/graphics_chain.png"; then
  echo "OK   graphics_chain render (gallery/native-frameworks/graphics_chain.png, not blank)"
else echo "FAIL graphics_chain render"; status=1; fi

echo "== 7. Processing Java sketch (javac against core.jar + run under xvfb)"
jars="${PROCESSING_JARS:-}"
if [ -z "$jars" ]; then
  for d in "$HOME"/.cache/cc-py5-venv/lib/python3*/site-packages/py5/jars; do [ -f "$d/core.jar" ] && jars="$d"; done
fi
if [ -z "$jars" ] || [ ! -f "$jars/core.jar" ] || ! command -v javac >/dev/null || { [ -z "${DISPLAY:-}" ] && ! command -v xvfb-run >/dev/null; }; then
  echo "SKIPPED Processing Java (needs javac, a Processing core.jar via PROCESSING_JARS or py5, and a display or xvfb-run)"
else
  tmp=$(mktemp -d)
  cp=("$jars/core.jar:$jars/svg/*:$jars/pdf/*:$tmp/classes")
  if javac -d "$tmp/classes" -cp "$jars/core.jar" "$here/examples/processing/HeadlessJava/HeadlessChecks.java" 2>&1 | grep -v JAVA_TOOL_OPTIONS \
     ; [ "${PIPESTATUS[0]}" -eq 0 ] \
     && timeout 180 "${run[@]}" java -cp "${cp[0]}" HeadlessChecks "$tmp/out" >"$tmp/run.log" 2>&1 \
     && grep -q '^ALL OK' "$tmp/run.log" \
     && python3 "$here/../../scripts/check_image.py" "$tmp/out/processing-java-orbits.png"; then
    grep -E '^(PASS|SKIP)' "$tmp/run.log" | sed 's/^/     /'
    cp "$tmp/out/processing-java-orbits.png" "$gal/processing_java_orbits.png"
    echo "OK   Processing HeadlessChecks.java: $(grep -c '^PASS' "$tmp/run.log") checks pass"
  else
    grep -vE 'JAVA_TOOL|^\s+at ' "$tmp/run.log" 2>/dev/null | tail -15; echo "FAIL Processing HeadlessChecks.java"; status=1
  fi
  rm -rf "$tmp"
fi

echo "== openFrameworks C++ / Cinder: not compiled (no SDK here) -> untested"
exit $status
