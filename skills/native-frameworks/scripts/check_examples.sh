#!/usr/bin/env bash
# Offline checks for the native-frameworks skill. There is no Processing PDE, openFrameworks or
# Cinder SDK here; steps that need an extra tool (py5 jars, gradle, xvfb) SKIP without it:
#   1. Processing .pde  -> JDK parser (scripts/PdeParse.java), parse only, no Processing jar
#   2. oF GLSL shaders  -> glslangValidator (files carry their own #version 150)
#   3. nannou examples  -> nannou_render: builds with nannou 0.20 (Bevy), renders under Xvfb on
#                          Mesa lavapipe Vulkan, 14 pixel checks (examples/nannou/nannou_render).
#                          Runs when CHECK_NANNOU=1 or a build is already cached (the first build
#                          compiles ~450 crates); CHECK_NANNOU=1 also runs `cargo check` on nannou_sketch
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
#   8. Processing .pde  -> scripts/PdeBuild.java (our small stand-in for the preprocessor) turns each
#                          sketch folder into Java, javac type-checks it against core.jar, then both
#                          sketches run: HeadlessSVG writes concentric.svg (60 rings); FlowFieldExport
#                          runs with P2D (JOGL natives, xvfb) and a generated harness presses s, p, v:
#                          PNG twice identical, SVG with 900 paths, valid PDF
#   9. Processing P3D   -> javac P3DChecks.java, run with JOGL natives under xvfb: 7 checks (flat fill,
#                          documented default camera/perspective via screenX/Y, ortho, depth test and
#                          DISABLE_DEPTH_TEST, lights shading, PShape group, deterministic poster)
#  10. Processing PShader -> javac ShaderChecks.java (shaders in HeadlessJava/shaders/), run with P2D under
#                          xvfb: 5 checks (set() uniforms + resetShader, gl_FragCoord direction, filter()
#                          identity/invert away from edges, automatic texOffset, deterministic poster)
#  11. cinder_style -> our Python model of Cinder's Timeline (apply/appendTo/Options/cues/pingPong):
#                     10-check --selftest, renders the gallery sheet twice, identical and not blank
#  12. nap_style -> our Python model of NAP's JSON resources, hot reload with rollback and entity/component
#                  instances: 11-check --selftest, renders the gallery sheet twice, identical and not blank
#  13. c4_style -> our Python model of C4 (iOS, Swift): math helpers, shapes, ViewAnimation sequence/group
#                 timing and the curve option bits: 11-check --selftest, render twice, identical, not blank
#   C++ (openFrameworks, Cinder) is NOT compiled: it needs the oF / Cinder headers and libs.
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

echo "== 3. nannou (render + pixel checks; cargo check of the sketch)"
nr="$here/examples/nannou/nannou_render"
ncache="${NANNOU_TARGET:-$HOME/.cache/creative-coding-skills/nannou-target}"
if ! command -v cargo >/dev/null; then
  echo "SKIP nannou (no cargo)"
elif [ "${CHECK_NANNOU:-0}" = 1 ] || [ -x "$ncache/debug/nannou_render" ]; then
  gal="${GALLERY:-$here/../../gallery/native-frameworks}"; mkdir -p "$gal"
  if "$nr/run_nannou.sh" "$gal/nannou_phyllotaxis.png"; then echo "OK   nannou_render (render + 14 checks)"
  else echo "FAIL nannou_render"; status=1; fi
  if [ "${CHECK_NANNOU:-0}" = 1 ]; then
    tmp=$(mktemp -d); cp -r "$here/examples/nannou/nannou_sketch" "$tmp/"
    (cd "$tmp/nannou_sketch" && CARGO_TARGET_DIR="$ncache" cargo check --quiet) && echo "OK   nannou_sketch (cargo check)" || { echo "FAIL nannou_sketch"; status=1; }
    rm -rf "$tmp"
  fi
else
  echo "SKIP (set CHECK_NANNOU=1; first build compiles nannou 0.20 + Bevy, ~25 min on 4 cores)"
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

echo "== 8. Processing .pde sketches (PdeBuild -> javac against core.jar -> run)"
if [ -z "$jars" ] || [ ! -f "$jars/core.jar" ] || ! command -v javac >/dev/null || { [ -z "${DISPLAY:-}" ] && ! command -v xvfb-run >/dev/null; }; then
  echo "SKIPPED .pde compile/run (same requirements as step 7; step 1 still parses them)"
else
  tmp=$(mktemp -d)
  natives="${PROCESSING_NATIVES:-$jars/../natives/linux-amd64}"
  pcp="$jars/core.jar:$jars/svg/*:$jars/pdf/*:$jars/jogl-all.jar:$jars/gluegen-rt.jar"
  ex="$here/examples/processing"
  for sk in HeadlessSVG FlowFieldExport; do
    if java "$here/scripts/PdeBuild.java" "$ex/$sk" "$tmp/$sk/src" --harness=3:spv >"$tmp/$sk.build" 2>&1 \
       && javac -d "$tmp/$sk/cls" -cp "$pcp" "$tmp/$sk/src/"*.java >>"$tmp/$sk.build" 2>&1; then
      echo "OK   $sk.pde translated and type-checked against core.jar"
    else grep -v JAVA_TOOL "$tmp/$sk.build" | tail -10; echo "FAIL $sk.pde does not compile"; status=1; fi
  done
  # HeadlessSVG: size(800, 800, SVG, file) moved to settings(); exit() finishes the file
  mkdir -p "$tmp/svgrun"
  if [ -d "$tmp/HeadlessSVG/cls" ] && timeout 120 "${run[@]}" java -cp "$pcp:$tmp/HeadlessSVG/cls" processing.core.PApplet \
       --sketch-path="$tmp/svgrun" HeadlessSVG >"$tmp/svg.log" 2>&1 \
     && python3 -c "
import sys; s = open(sys.argv[1]).read()
n = s.count('<path'); ok = '<svg' in s and 'width=\"800\"' in s and n == 60
print(('OK  ' if ok else 'FAIL') + ' HeadlessSVG.pde ran: concentric.svg, width 800,', n, 'paths (expect 60 rings)'); sys.exit(0 if ok else 1)" "$tmp/svgrun/concentric.svg"; then :
  else grep -vE 'JAVA_TOOL|^\s+at ' "$tmp/svg.log" | tail -5; echo "FAIL HeadlessSVG.pde run"; status=1; fi
  # FlowFieldExport: P2D needs the JOGL natives; the harness presses s (PNG), p (PDF), v (SVG)
  if [ ! -d "$natives" ]; then echo "SKIPPED FlowFieldExport.pde run (no JOGL natives; set PROCESSING_NATIVES)"
  elif [ -d "$tmp/FlowFieldExport/cls" ]; then
    ok=1
    for r in a b; do
      mkdir -p "$tmp/ff$r"
      timeout 180 "${run[@]}" java -Djava.library.path="$natives" -cp "$pcp:$tmp/FlowFieldExport/cls" Harness \
        --sketch-path="$tmp/ff$r" >"$tmp/ff$r.log" 2>&1 && grep -q 'harness done' "$tmp/ff$r.log" \
        || { ok=0; grep -vE 'JAVA_TOOL|^\s+at |X11Util' "$tmp/ff$r.log" | tail -5; }
    done
    if [ $ok = 1 ] && python3 "$here/../../scripts/check_image.py" "$tmp/ffa/export/flowfield-42.png" && python3 -c "
import sys; from PIL import Image
d = sys.argv[1]
a = Image.open(d + '/ffa/export/flowfield-42.png').convert('RGB'); b = Image.open(d + '/ffb/export/flowfield-42.png').convert('RGB')
svg = open(d + '/ffa/export/flowfield-42.svg').read(); pdf = open(d + '/ffa/export/flowfield-42.pdf', 'rb').read()
ok = a.size == (1200, 800) and a.tobytes() == b.tobytes() and svg.count('<path') == 900 and pdf[:5] == b'%PDF-' and pdf.rstrip().endswith(b'%%EOF')
print(('OK  ' if ok else 'FAIL') + ' FlowFieldExport.pde ran (P2D): PNG', a.size, 'identical twice:', a.tobytes() == b.tobytes(),
      '| SVG paths', svg.count('<path'), '(expect 900 lines) | PDF', len(pdf), 'bytes')
sys.exit(0 if ok else 1)" "$tmp"; then
      cp "$tmp/ffa/export/flowfield-42.png" "$gal/processing_pde_flowfield.png"
    else echo "FAIL FlowFieldExport.pde run"; status=1; fi
  fi
  rm -rf "$tmp"
fi

echo "== 9. Processing P3D (javac P3DChecks.java + run with JOGL under xvfb)"
natives="${PROCESSING_NATIVES:-${jars:+$jars/../natives/linux-amd64}}"
if [ -z "$jars" ] || [ ! -f "$jars/core.jar" ] || [ -z "$natives" ] || [ ! -d "$natives" ] || ! command -v javac >/dev/null \
   || { [ -z "${DISPLAY:-}" ] && ! command -v xvfb-run >/dev/null; }; then
  echo "SKIPPED Processing P3D (needs core.jar + JOGL jars and natives, javac, and a display or xvfb-run)"
else
  tmp=$(mktemp -d)
  if javac -d "$tmp/cls" -cp "$jars/core.jar" "$here/examples/processing/HeadlessJava/P3DChecks.java" >"$tmp/build.log" 2>&1 \
     && timeout 180 "${run[@]}" java -Djava.library.path="$natives" -cp "$jars/core.jar:$jars/jogl-all.jar:$jars/gluegen-rt.jar:$tmp/cls" \
          P3DChecks "$tmp/out" >"$tmp/run.log" 2>&1 \
     && grep -q '^ALL OK' "$tmp/run.log" \
     && python3 "$here/../../scripts/check_image.py" "$tmp/out/processing-p3d-lattice.png"; then
    grep -E '^PASS' "$tmp/run.log" | sed 's/^/     /'
    cp "$tmp/out/processing-p3d-lattice.png" "$gal/processing_p3d_lattice.png"
    echo "OK   Processing P3DChecks.java: $(grep -c '^PASS' "$tmp/run.log") checks pass"
  else
    grep -vE 'JAVA_TOOL|^\s+at |X11Util|libEGL' "$tmp/build.log" "$tmp/run.log" 2>/dev/null | tail -12; echo "FAIL Processing P3DChecks.java"; status=1
  fi
  rm -rf "$tmp"
fi

echo "== 10. Processing PShader (javac ShaderChecks.java + run with P2D under xvfb)"
if [ -z "$jars" ] || [ ! -f "$jars/core.jar" ] || [ -z "$natives" ] || [ ! -d "$natives" ] || ! command -v javac >/dev/null \
   || { [ -z "${DISPLAY:-}" ] && ! command -v xvfb-run >/dev/null; }; then
  echo "SKIPPED Processing PShader (same requirements as step 9)"
else
  tmp=$(mktemp -d); hj="$here/examples/processing/HeadlessJava"
  if javac -d "$tmp/cls" -cp "$jars/core.jar" "$hj/ShaderChecks.java" >"$tmp/build.log" 2>&1 \
     && timeout 180 "${run[@]}" java -Djava.library.path="$natives" -cp "$jars/core.jar:$jars/jogl-all.jar:$jars/gluegen-rt.jar:$tmp/cls" \
          ShaderChecks "$hj/shaders" "$tmp/out" >"$tmp/run.log" 2>&1 \
     && grep -q '^ALL OK' "$tmp/run.log" \
     && python3 "$here/../../scripts/check_image.py" "$tmp/out/processing-shader-warp.png"; then
    grep -E '^PASS' "$tmp/run.log" | sed 's/^/     /'
    cp "$tmp/out/processing-shader-warp.png" "$gal/processing_shader_warp.png"
    echo "OK   Processing ShaderChecks.java: $(grep -c '^PASS' "$tmp/run.log") checks pass"
  else
    grep -vE 'JAVA_TOOL|^\s+at |X11Util|libEGL' "$tmp/build.log" "$tmp/run.log" 2>/dev/null | tail -12; echo "FAIL Processing ShaderChecks.java"; status=1
  fi
  rm -rf "$tmp"
fi

echo "== 11. cinder_style timeline (Cinder Timeline/Tween model: selftest + render twice + determinism)"
ct="$here/examples/cinder_style/timeline.py"; tmp=$(mktemp -d)
if (cd "$tmp" && python3 "$ct" --selftest --out "$gal/cinder_timeline.png" > "$tmp/st.log" 2>&1) \
   && grep -q '^10/10 checks passed' "$tmp/st.log" \
   && python3 "$ct" --out "$tmp/again.png" >/dev/null && cmp -s "$gal/cinder_timeline.png" "$tmp/again.png" \
   && python3 "$here/../../scripts/check_image.py" "$gal/cinder_timeline.png" >/dev/null; then
  echo "OK   cinder_style timeline: $(grep -c '^PASS' "$tmp/st.log") checks pass, render identical twice (gallery/native-frameworks/cinder_timeline.png)"
else cat "$tmp/st.log"; echo "FAIL cinder_style timeline"; status=1; fi
rm -rf "$tmp"

echo "== 12. nap_style data model (NAP resources/scene model: selftest + render twice + determinism)"
nd="$here/examples/nap_style/napdata.py"; tmp=$(mktemp -d)
if (cd "$tmp" && python3 "$nd" --selftest --out "$gal/nap_scene.png" > "$tmp/st.log" 2>&1) \
   && grep -q '^11/11 checks passed' "$tmp/st.log" \
   && python3 "$nd" --out "$tmp/again.png" >/dev/null && cmp -s "$gal/nap_scene.png" "$tmp/again.png" \
   && python3 "$here/../../scripts/check_image.py" "$gal/nap_scene.png" >/dev/null; then
  echo "OK   nap_style data model: $(grep -c '^PASS' "$tmp/st.log") checks pass, render identical twice (gallery/native-frameworks/nap_scene.png)"
else cat "$tmp/st.log"; echo "FAIL nap_style data model"; status=1; fi
rm -rf "$tmp"

echo "== 13. c4_style model (C4 iOS math/shapes/animation timing: selftest + render twice + determinism)"
c4="$here/examples/c4_style/c4model.py"; tmp=$(mktemp -d)
if (cd "$tmp" && python3 "$c4" --selftest --out "$gal/c4_shapes_curves.png" > "$tmp/st.log" 2>&1) \
   && grep -q '^11/11 checks passed' "$tmp/st.log" \
   && python3 "$c4" --out "$tmp/again.png" >/dev/null && cmp -s "$gal/c4_shapes_curves.png" "$tmp/again.png" \
   && python3 "$here/../../scripts/check_image.py" "$gal/c4_shapes_curves.png" >/dev/null; then
  echo "OK   c4_style model: $(grep -c '^PASS' "$tmp/st.log") checks pass, render identical twice (gallery/native-frameworks/c4_shapes_curves.png)"
else cat "$tmp/st.log"; echo "FAIL c4_style model"; status=1; fi
rm -rf "$tmp"

echo "== openFrameworks C++ / Cinder C++ / C4 Swift: not compiled (no SDK or Xcode here) -> untested"
exit $status
