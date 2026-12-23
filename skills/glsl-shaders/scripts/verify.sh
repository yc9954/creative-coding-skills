#!/usr/bin/env bash
# Validate every example (GLSL ES 1.00 + 3.00 + WebGL1 loop lint) and compile it through the porting
# wrappers, compile the GLSL snippets in references/, render every example (and the feedback pair with
# --bufA) to PNG, render a 3-frame sequence of one animated example, compile the Shader Park sculpture in
# examples/shader-park/ to GLSL with sp-to-frag.mjs and render it, render the vertex-shader-art examples in
# examples/vertexshaderart/ with vsa-render.mjs, and fail on any compile error,
# static sequence or blank image (grayscale stddev < 3). When spirv-cross is installed, it also ports every
# example to HLSL with glsl-to-hlsl.mjs and checks it pixel-for-pixel through glslang's HLSL front end
# (hlsl_roundtrip.py, with three deliberately wrong ports that must differ). It also resolves the Lygia-style
# #include library in examples/modular/ with glsl-include.mjs and runs check_modular.sh (guards, options,
# a guard-stripped negative control, cycle and missing-file errors).
# Usage: scripts/verify.sh [outdir]   (default: <repo>/gallery/glsl-shaders)
set -u
here="$(cd "$(dirname "$0")" && pwd)"; skill="$(dirname "$here")"
out="${1:-$(cd "$skill/../.." && pwd)/gallery/glsl-shaders}"
mkdir -p "$out"
[ -d "$here/node_modules" ] || (cd "$here" && npm install --no-audit --no-fund >/dev/null) || { echo "npm install failed"; exit 5; }
fail=0; imgs=()
echo "== validate (glslangValidator ES1.00 + ES3.00, ES1 loop lint)"
bash "$here/validate.sh" "$skill"/examples/*.frag "$skill"/examples/feedback/*.frag || fail=1
echo "== port check (wrappers from references/porting.md; host built-ins stubbed)"
bash "$here/port_check.sh" "$skill"/examples/*.frag "$skill"/examples/feedback/*.frag || fail=1
echo "== reference snippets (all \`\`\`glsl blocks of each references/*.md compiled together)"
snip="$(mktemp -d)"; trap 'rm -rf "$snip"' EXIT
for md in noise sdf raymarching color patterns; do
  python3 - "$skill/references/$md.md" "$snip/ref-$md.frag" <<'PY'
import re, sys
src = open(sys.argv[1], encoding='utf-8').read()
code = '\n'.join(re.findall(r'```glsl\n(.*?)```', src, flags=re.S))
if not re.search(r'void\s+mainImage\s*\(', code):
    code += '\nvoid mainImage(out vec4 fragColor, in vec2 fragCoord){ fragColor = vec4(0.0, 0.0, 0.0, 1.0); }\n'
open(sys.argv[2], 'w').write(code)
PY
  bash "$here/validate.sh" "$snip/ref-$md.frag" || fail=1
done
if node "$here/render.mjs" "$snip/ref-raymarching.frag" --out "$out/ref-raymarching-template.png" --size 480x480 --time 1; then
  imgs+=("$out/ref-raymarching-template.png"); else echo "RENDER FAIL raymarching template"; fail=1; fi
echo "== render"
for f in "$skill"/examples/*.frag; do
  n="$(basename "$f" .frag)"
  if [ "$n" = kuwahara ]; then   # image filter: before/after of the same region of another gallery picture
    (printf '#define SPLIT 2\n'; cat "$f") > "$snip/kuwahara-split.frag"
    if node "$here/render.mjs" "$snip/kuwahara-split.frag" --image "$skill/../../gallery/generative-algorithms/noise_domain_warp.png" \
         --out "$out/$n.png" --size 800x600; then imgs+=("$out/$n.png"); else echo "RENDER FAIL $n"; fail=1; fi
    continue
  fi
  if [ "$n" = depth-of-field ]; then continue; fi   # needs colour + depth: check_dof.py renders its gallery picture
  if [ "$n" = crt ]; then continue; fi              # image filter: check_crt.py renders its gallery picture
  if [ "$n" = xdog ]; then   # Kuwahara then XDoG lines over the colours: a cartoon of the path-traced room
    (printf '#define EPS 0.35\n#define COLOR 1\n'; cat "$f") > "$snip/xdog-ink.frag"
    if node "$here/render.mjs" "$skill/examples/kuwahara.frag" --image "$skill/../../gallery/threejs/progressive-accumulation.png" \
         --out "$snip/room-kuwahara.png" --size 800x600 \
       && node "$here/render.mjs" "$snip/xdog-ink.frag" --image "$snip/room-kuwahara.png" --out "$out/$n.png" --size 800x600; then
      imgs+=("$out/$n.png"); else echo "RENDER FAIL $n"; fail=1; fi
    continue
  fi
  if node "$here/render.mjs" "$f" --out "$out/$n.png" --size 640x640 --time 2; then imgs+=("$out/$n.png")
  else echo "RENDER FAIL $n"; fail=1; fi
done
echo "== multipass feedback (Buffer A ping-pong, 121 simulated frames)"
if node "$here/render.mjs" "$skill/examples/feedback/image.frag" --bufA "$skill/examples/feedback/bufA.frag" --out "$out/feedback-trails.png" --size 640x640 --time 4; then
  imgs+=("$out/feedback-trails.png"); else echo "RENDER FAIL feedback"; fail=1; fi
seq_src="$skill/examples/sdf-3d-blobs.frag"
echo "== frame sequence (3 frames @ 10 fps) of $(basename "$seq_src")"
if node "$here/render.mjs" "$seq_src" --out "$out/seq/sdf-3d-blobs_%04d.png" --size 320x320 --time 0 --frames 3 --fps 10; then
  imgs+=("$out"/seq/sdf-3d-blobs_000{1,2,3}.png)
  cmp -s "$out/seq/sdf-3d-blobs_0001.png" "$out/seq/sdf-3d-blobs_0003.png" && { echo "SEQUENCE STATIC: frames 1 and 3 identical"; fail=1; }
else echo "RENDER FAIL sequence"; fail=1; fi
echo "== Shader Park (sculpt code -> shader-park-core GLSL ES 3.00 -> ES1/ES3 mainImage port -> render)"
sp_src="$skill/examples/shader-park/coral-bloom.sp.js"
if node "$here/sp-to-frag.mjs" "$sp_src" --out "$snip/sp-discard.frag" --es300 "$snip/sp-es300.frag" \
   && node "$here/sp-to-frag.mjs" "$sp_src" --out "$snip/sp-coral-bloom.frag" --bg 0.035,0.03,0.06 >/dev/null; then
  { glslangValidator -S frag "$snip/sp-es300.frag" >/dev/null && echo "OK   Shader Park's own ES 3.00 output compiles"; } \
    || { echo "FAIL Shader Park ES 3.00 output"; fail=1; }
  bash "$here/validate.sh" "$snip/sp-discard.frag" "$snip/sp-coral-bloom.frag" || fail=1
  if node "$here/render.mjs" "$snip/sp-coral-bloom.frag" --out "$out/shader-park-coral-bloom.png" --size 640x640 --time 2 \
     && node "$here/render.mjs" "$snip/sp-coral-bloom.frag" --out "$snip/sp-t3.5.png" --size 640x640 --time 3.5; then
    imgs+=("$out/shader-park-coral-bloom.png")
    cmp -s "$out/shader-park-coral-bloom.png" "$snip/sp-t3.5.png" && { echo "SHADER PARK STATIC: t=2 and t=3.5 identical"; fail=1; }
  else echo "RENDER FAIL shader-park"; fail=1; fi
else echo "FAIL sp-to-frag"; fail=1; fi
echo "== vertex shader art (vertexId-only vertex shaders via vsa-render.mjs; ES 1.00 vertex compile, render at t=2 and t=3.5)"
for f in "$skill"/examples/vertexshaderart/*.vert; do
  n="vsa-$(basename "$f" .vert)"
  if node "$here/vsa-render.mjs" "$f" --out "$out/$n.png" --size 640x640 --time 2 --glsl-out "$snip/$n.vert" \
     && node "$here/vsa-render.mjs" "$f" --out "$snip/$n-t3.5.png" --size 640x640 --time 3.5; then
    { (printf '#version 100\n'; cat "$snip/$n.vert") > "$snip/$n-100.vert" && glslangValidator -S vert "$snip/$n-100.vert" >/dev/null \
      && echo "OK   $n compiles as a GLSL ES 1.00 vertex shader"; } || { echo "FAIL $n glslangValidator"; fail=1; }
    imgs+=("$out/$n.png")
    cmp -s "$out/$n.png" "$snip/$n-t3.5.png" && { echo "VSA STATIC: $n t=2 and t=3.5 identical"; fail=1; }
  else echo "RENDER FAIL $n"; fail=1; fi
done
echo "== glslViewer / KodeLife workflow (port-host.mjs wrappers, glslviewer-render.mjs one-file multipass stand-in)"
gvok=0; gvn=0
for f in "$skill"/examples/*.frag "$skill"/examples/feedback/bufA.frag; do
  n=$(basename "$f" .frag); gvn=$((gvn+1))
  node "$here/port-host.mjs" "$f" --to glslviewer --out "$snip/$n.gv.frag" >/dev/null \
    && node "$here/port-host.mjs" "$f" --to kodelife --out "$snip/$n.kl.frag" >/dev/null \
    && glslangValidator "$snip/$n.gv.frag" >/dev/null && glslangValidator "$snip/$n.kl.frag" >/dev/null \
    && gvok=$((gvok+1)) || { echo "FAIL port $n (glslViewer GLSL 1.10 / KodeLife GLSL 150 compile)"; fail=1; }
done
echo "OK   $gvok/$gvn shaders wrapped for glslViewer and KodeLife and compiled by glslangValidator"
same=0; tot=0
for f in "$skill"/examples/*.frag; do
  n=$(basename "$f" .frag)
  # the stand-in binds iChannel0 to a feedback buffer, so a filter that reads its own output back as depth changes
  [ "$n" = depth-of-field ] && { echo "SKIP $n pixel match: reads colour + depth from iChannel0, which the glslViewer stand-in feeds back"; continue; }
  tot=$((tot+1))
  node "$here/render.mjs" "$f" --out "$snip/$n.st.png" --size 256x256 --time 2 >/dev/null \
    && node "$here/glslviewer-render.mjs" "$snip/$n.gv.frag" --out "$snip/$n.gv.png" --size 256x256 --time 2 >/dev/null \
    && python3 -c 'import sys; from PIL import Image, ImageChops as C; a,b=(Image.open(x).convert("RGB") for x in sys.argv[1:]); sys.exit(C.difference(a,b).getbbox() is not None)' "$snip/$n.st.png" "$snip/$n.gv.png" \
    && same=$((same+1)) || { echo "FAIL $n: glslViewer wrapper renders differently from render.mjs"; fail=1; }
done
echo "OK   $same/$tot glslViewer wrappers render pixel-identical to render.mjs (t=2, 256x256)"
printf 'void mainImage(out vec4 fragColor, in vec2 fragCoord){ fragColor = vec4(texture(iChannel0, fragCoord/iResolution.xy).rgb, 1.0); }\n' > "$snip/pass.frag"
if node "$here/render.mjs" "$snip/pass.frag" --bufA "$skill/examples/feedback/bufA.frag" --out "$snip/fb.st.png" --size 256x256 --time 3 >/dev/null \
   && node "$here/glslviewer-render.mjs" "$snip/bufA.gv.frag" --out "$snip/fb.gv.png" --size 256x256 --time 3 >/dev/null \
   && python3 -c 'import sys; from PIL import Image, ImageChops as C; a,b=(Image.open(x).convert("RGB") for x in sys.argv[1:]); sys.exit(C.difference(a,b).getbbox() is not None)' "$snip/fb.st.png" "$snip/fb.gv.png"; then
  echo "OK   feedback as DOUBLE_BUFFER_0 matches render.mjs --bufA after 91 frames"
else echo "FAIL feedback DOUBLE_BUFFER_0 mapping"; fail=1; fi
gv="$skill/examples/glslviewer/ink-swirl.frag"
for d in BUFFER_0 DOUBLE_BUFFER_0 MAIN; do
  (printf '#version 120\n#define %s\n' "$d"; cat "$gv") > "$snip/ink-$d.frag"
  glslangValidator "$snip/ink-$d.frag" >/dev/null || { echo "FAIL ink-swirl $d pass compile (GLSL 1.20)"; fail=1; }
done
if node "$here/glslviewer-render.mjs" "$gv" --out "$out/glslviewer-ink-swirl.png" --size 600x600 --time 5 \
   && node "$here/glslviewer-render.mjs" "$gv" --out "$snip/ink-2.png" --size 600x600 --time 5 >/dev/null \
   && node "$here/glslviewer-render.mjs" "$gv" --out "$snip/ink-t3.png" --size 600x600 --time 3 >/dev/null; then
  cmp -s "$out/glslviewer-ink-swirl.png" "$snip/ink-2.png" && echo "OK   ink-swirl repeats byte-identically" || { echo "FAIL ink-swirl not deterministic"; fail=1; }
  cmp -s "$out/glslviewer-ink-swirl.png" "$snip/ink-t3.png" && { echo "GLSLVIEWER STATIC: t=3 and t=5 identical"; fail=1; }
  imgs+=("$out/glslviewer-ink-swirl.png")
else echo "RENDER FAIL glslviewer ink-swirl"; fail=1; fi
echo "== HLSL port (glsl-to-hlsl.mjs -> glslang HLSL front end -> SPIR-V -> spirv-cross -> render; ShaderTool's HLSL side)"
if command -v spirv-cross >/dev/null && command -v spirv-dis >/dev/null; then
  if python3 "$here/hlsl_roundtrip.py" "$snip/hlsl" --size 256 --time 2; then
    cp "$snip/hlsl/hlsl-roundtrip.png" "$out/hlsl-roundtrip.png" && imgs+=("$out/hlsl-roundtrip.png")
  else echo "FAIL hlsl round trip"; fail=1; fi
else echo "SKIPPED hlsl round trip (spirv-cross / spirv-dis not installed; apt-get install spirv-cross spirv-tools)"; fi
echo "== modular GLSL (Lygia-style #include library in examples/modular/lib, glsl-include.mjs resolver, check_modular.sh)"
if bash "$here/check_modular.sh" "$out"; then imgs+=("$out/modular-ink-rings.png"); else echo "FAIL modular"; fail=1; fi
echo "== Mandelbulb (numpy copy of the distance estimate vs escape-time membership; shader hit mask vs numpy tracer)"
python3 "$here/check_mandelbulb.py" || fail=1
echo "== path tracer (examples/path-tracer.frag against closed forms: furnace, closed emitting sphere, Russian roulette, 1/sqrt(N))"
python3 "$here/check_path_tracer.py" || fail=1
echo "== Kuwahara filters (examples/kuwahara.frag via render.mjs --image vs a NumPy reference; edges, lines, stripes)"
python3 "$here/check_kuwahara.py" || fail=1
echo "== XDoG line drawing (examples/xdog.frag vs NumPy; flat fields, ramp crossing, edge lines vs sigma, noise)"
python3 "$here/check_xdog.py" || fail=1
echo "== depth of field (examples/depth-of-field.frag vs NumPy and the thin lens; bokeh disc and hexagon, spill rules)"
if python3 "$here/check_dof.py" "$out"; then imgs+=("$out/depth-of-field.png"); else fail=1; fi
echo "== CRT look (examples/crt.frag vs NumPy; flat field, scanline profile, grille, curved border, fringe, vignette)"
if python3 "$here/check_crt.py" "$out"; then imgs+=("$out/crt.png"); else fail=1; fi
echo "== blank check (grayscale stddev >= 3)"
python3 - "${imgs[@]}" <<'PY' || fail=1
import sys
from PIL import Image, ImageStat
bad = 0
for p in sys.argv[1:]:
    try:
        im = Image.open(p); im.load(); sd = ImageStat.Stat(im.convert('L')).stddev[0]
        ok = sd >= 3.0; bad += not ok
        print(f"{'OK   ' if ok else 'BLANK'} {p} {im.size[0]}x{im.size[1]} stddev={sd:.1f}")
    except Exception as e:
        print(f"FAIL {p} {e}"); bad += 1
sys.exit(1 if bad else 0)
PY
[ $fail -eq 0 ] && echo "verify: ALL PASSED" || echo "verify: FAILED"
exit $fail
