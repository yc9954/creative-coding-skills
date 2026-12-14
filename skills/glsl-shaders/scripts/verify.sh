#!/usr/bin/env bash
# Validate every example (GLSL ES 1.00 + 3.00 + WebGL1 loop lint) and compile it through the porting
# wrappers, compile the GLSL snippets in references/, render every example (and the feedback pair with
# --bufA) to PNG, render a 3-frame sequence of one animated example, compile the Shader Park sculpture in
# examples/shader-park/ to GLSL with sp-to-frag.mjs and render it, render the vertex-shader-art examples in
# examples/vertexshaderart/ with vsa-render.mjs, and fail on any compile error,
# static sequence or blank image (grayscale stddev < 3).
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
