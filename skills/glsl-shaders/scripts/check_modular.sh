#!/usr/bin/env bash
# Checks for the Lygia-style module library in examples/modular/ and the resolver glsl-include.mjs:
#  1. style: every lib file has a header comment (contributors/description/use) and each function file
#     has an #ifndef FNC_<FILENAME> guard named after the file (Lygia's DESIGN.md conventions)
#  2. each lib file compiles on its own (resolved into a stub shader) for GLSL ES 1.00 and 3.00
#  3. the scene resolves, validates and renders (PNG to $out)
#  4. --no-dedupe (every #include inlined) still compiles and renders byte-identically: the guards work
#  5. negative control: --no-dedupe --strip-guards fails to compile ("function already has a body")
#  6. options: -D FBM_OCTAVES=6 (the scene's own value) is byte-identical; FBM_OCTAVES=1 and a different
#     FBM_NOISE_FNC both change the picture
#  7. the resolver reports an include cycle and a missing file (with file:line) and exits 1
# Usage: scripts/check_modular.sh [outdir]
set -u
here="$(cd "$(dirname "$0")" && pwd)"; skill="$(dirname "$here")"
out="${1:-$(cd "$skill/../.." && pwd)/gallery/glsl-shaders}"; mkdir -p "$out"
mod="$skill/examples/modular"; lib="$mod/lib"; inc="node $here/glsl-include.mjs"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
fail=0
ok() { echo "OK   $*"; }; bad() { echo "FAIL $*"; fail=1; }
same() { python3 -c 'import sys; from PIL import Image, ImageChops as C; a,b=(Image.open(x).convert("RGB") for x in sys.argv[1:]); sys.exit(C.difference(a,b).getbbox() is not None)' "$1" "$2"; }
diffpct() { python3 -c 'import sys; import numpy as np; from PIL import Image; a,b=(np.asarray(Image.open(x).convert("RGB"),dtype=int) for x in sys.argv[1:]); print(round(100*float((abs(a-b).sum(-1)>6).mean()),1))' "$1" "$2"; }

# 1. style
n=0; sbad=0
while IFS= read -r f; do
  n=$((n+1)); rel="${f#$lib/}"; base="$(basename "$f" .glsl)"
  for key in contributors: description: use:; do grep -q "^$key" "$f" || { bad "$rel: header has no $key"; sbad=1; }; done
  if [ -d "$lib/$base" ] && [ "$(dirname "$f")" = "$lib" ]; then continue; fi       # collection file
  [ "$rel" = "math/consts.glsl" ] && continue                                     # constants, guarded one by one
  up="$(echo "$base" | tr '[:lower:]' '[:upper:]')"
  grep -q "^#ifndef FNC_$up\$" "$f" && grep -q "^#define FNC_$up\$" "$f" || { bad "$rel: no FNC_$up guard"; sbad=1; }
done < <(find "$lib" -name '*.glsl' | sort)
[ $sbad -eq 0 ] && ok "style: $n lib files have the header; function files have FNC_<NAME> guards"

# 2. each file alone
cnt=0
while IFS= read -r f; do
  printf '#include "%s"\nvoid mainImage(out vec4 fragColor, in vec2 fragCoord){ fragColor = vec4(0.0, 0.0, 0.0, 1.0); }\n' "$f" > "$tmp/one.frag"
  if $inc "$tmp/one.frag" --out "$tmp/one-r.frag" >/dev/null && bash "$here/validate.sh" "$tmp/one-r.frag" >/dev/null; then cnt=$((cnt+1))
  else bad "${f#$lib/} does not compile on its own"; fi
done < <(find "$lib" -name '*.glsl' | sort)
[ "$cnt" -eq "$n" ] && ok "each of the $n lib files compiles on its own (ES 1.00 + ES 3.00)"

# 3. scene
render() { node "$here/render.mjs" "$1" --out "$2" --size 640x640 --time 2 >/dev/null; }
if $inc "$mod/ink-rings.frag" --out "$tmp/scene.frag" && bash "$here/validate.sh" "$tmp/scene.frag" && render "$tmp/scene.frag" "$out/modular-ink-rings.png"; then
  ok "scene resolved, validated and rendered"
else bad "scene"; fi

# 4. no-dedupe
if $inc "$mod/ink-rings.frag" --out "$tmp/nd.frag" --no-dedupe >/dev/null && bash "$here/validate.sh" "$tmp/nd.frag" >/dev/null \
   && render "$tmp/nd.frag" "$tmp/nd.png" && same "$tmp/nd.png" "$out/modular-ink-rings.png"; then
  ok "--no-dedupe: $(grep -c 'float hash21(vec2 p)' "$tmp/nd.frag") copies of hash21's file inlined, guards keep one definition, pixels identical"
else bad "--no-dedupe"; fi

# 5. negative control
$inc "$mod/ink-rings.frag" --out "$tmp/ng.frag" --no-dedupe --strip-guards >/dev/null
r=$(bash "$here/validate.sh" "$tmp/ng.frag" 2>&1); s=$?
if [ $s -ne 0 ] && grep -qiE 'already has a body|redefinition' <<<"$r"; then ok "negative control: guards stripped -> glslangValidator: $(grep -oiE "'[a-z0-9_]+' : function already has a body" <<<"$r" | head -1)"
else echo "$r" | head -5; bad "negative control did not fail with a redefinition"; fi

# 6. options
$inc "$mod/ink-rings.frag" --out "$tmp/o6.frag" -D FBM_OCTAVES=6 >/dev/null && render "$tmp/o6.frag" "$tmp/o6.png"
same "$tmp/o6.png" "$out/modular-ink-rings.png" && ok "-D FBM_OCTAVES=6 equals the scene's own default (byte-identical)" || bad "-D FBM_OCTAVES=6 differs"
$inc "$mod/ink-rings.frag" --out "$tmp/o1.frag" -D FBM_OCTAVES=1 >/dev/null && render "$tmp/o1.frag" "$tmp/o1.png"
p=$(diffpct "$tmp/o1.png" "$out/modular-ink-rings.png")
python3 -c "import sys; sys.exit(0 if $p > 20 else 1)" && ok "-D FBM_OCTAVES=1 changes $p% of pixels" || bad "FBM_OCTAVES=1 changes only $p%"
$inc "$mod/ink-rings.frag" --out "$tmp/or.frag" -D 'FBM_NOISE_FNC(UV)=ridge(UV)' >/dev/null && bash "$here/validate.sh" "$tmp/or.frag" >/dev/null && render "$tmp/or.frag" "$tmp/or.png"
p=$(diffpct "$tmp/or.png" "$out/modular-ink-rings.png")
python3 -c "import sys; sys.exit(0 if $p > 20 else 1)" && ok "-D FBM_NOISE_FNC(UV)=ridge(UV) compiles and changes $p% of pixels" || bad "FBM_NOISE_FNC override changes only $p%"

# 7. resolver errors
mkdir -p "$tmp/cyc"; printf '#include "b.glsl"\n' > "$tmp/cyc/a.glsl"; printf '#include "a.glsl"\n' > "$tmp/cyc/b.glsl"
e=$($inc "$tmp/cyc/a.glsl" --out "$tmp/cyc.frag" 2>&1); s=$?
[ $s -eq 1 ] && grep -q 'include cycle' <<<"$e" && ok "cycle reported: ${e#glsl-include: }" || bad "cycle not reported ($s): $e"
printf 'float x;\n#include "nope/missing.glsl"\n' > "$tmp/miss.frag"
e=$($inc "$tmp/miss.frag" --out "$tmp/m.frag" 2>&1); s=$?
[ $s -eq 1 ] && grep -q 'miss.frag:2: cannot find' <<<"$e" && ok "missing file reported with file:line" || bad "missing file not reported ($s): $e"

[ $fail -eq 0 ] && echo "modular: ALL PASSED" || echo "modular: FAILED"
exit $fail
