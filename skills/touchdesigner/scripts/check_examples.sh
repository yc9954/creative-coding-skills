#!/usr/bin/env bash
# Offline checks for the touchdesigner skill (TouchDesigner itself cannot run here).
#   1. python3 -m py_compile on every .py (syntax only; TD ships Python 3.11, this may be newer)
#   2. scripts/mock_td.py runs every examples/build_*.py against a strict mock whose
#      parameter names / menu values were copied from docs.derivative.ca, and executes any
#      Script CHOP onCook() callback it generated with a fake input CHOP (needs numpy)
#   3. glslangValidator on every shader, after prepending STUB declarations of the TD
#      built-ins (vUV, sTD2DInputs, TDOutputSwizzle, TDDeform, ...). The stubs only mimic
#      the documented signatures; passing means "valid GLSL 4.60 given those signatures".
# Usage: scripts/check_examples.sh        (run from anywhere)
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
status=0

echo "== 1. py_compile"
for f in "$here"/examples/*.py "$here"/scripts/*.py; do
  if python3 -m py_compile "$f" 2>"$tmp/err"; then echo "OK   ${f#$here/}"; else echo "FAIL ${f#$here/}"; cat "$tmp/err"; status=1; fi
done
find "$here" -name __pycache__ -type d -prune -exec rm -rf {} +

echo "== 2. mock TD run (parameter names, menus, wiring, expressions)"
(cd "$tmp" && python3 -I "$here/scripts/mock_td.py" "$here"/examples/build_*.py) || status=1

echo "== 3. glslangValidator with TD built-in stubs"
command -v glslangValidator >/dev/null || { echo "glslangValidator not found (apt install glslang-tools)"; exit 5; }

TOP_PRELUDE='#version 460
#define TD_NUM_2D_INPUTS 1
struct TDTexInfo { vec4 res; vec4 depth; };
uniform sampler2D sTD2DInputs[TD_NUM_2D_INPUTS];
uniform TDTexInfo uTD2DInfos[TD_NUM_2D_INPUTS];
uniform TDTexInfo uTDOutputInfo;
in vec3 vUV;
vec4 TDOutputSwizzle(vec4 c) { return c; }
float TDSimplexNoise(vec2 p) { return 0.0; }
float TDSimplexNoise(vec3 p) { return 0.0; }
float TDSimplexNoise(vec4 p) { return 0.0; }
float TDPerlinNoise(vec2 p) { return 0.0; }
float TDPerlinNoise(vec3 p) { return 0.0; }
vec3 TDHSVToRGB(vec3 c) { return c; }
#line 1'

MAT_VERT_PRELUDE='#version 460
vec3 TDPos() { return vec3(0.0); }
vec3 TDNormal() { return vec3(0.0, 1.0, 0.0); }
vec4 TDPointColor() { return vec4(1.0); }
vec4 TDDeform(vec4 p) { return p; }
vec3 TDDeformNorm(vec3 n) { return n; }
vec4 TDWorldToProj(vec4 v) { return v; }
vec4 TDWorldToProj(vec3 v) { return vec4(v, 1.0); }
int TDInstanceID() { return 0; }
vec4 TDInstanceColor(vec4 c) { return c; }
vec3 TDInstanceTexCoord(vec3 t) { return t; }
#line 1'

MAT_FRAG_PRELUDE='#version 460
vec4 TDOutputSwizzle(vec4 c) { return c; }
vec4 TDDither(vec4 c) { return c; }
#line 1'

for f in "$here"/examples/shaders/*.frag "$here"/examples/shaders/*.vert; do
  base=$(basename "$f")
  if grep -qE '^\s*#version' "$f"; then echo "FAIL $base: remove #version (TD inserts it)"; status=1; continue; fi
  case "$base" in
    *.vert) prelude="$MAT_VERT_PRELUDE"; ext=vert ;;
    instance_*.frag) prelude="$MAT_FRAG_PRELUDE"; ext=frag ;;
    *.frag) prelude="$TOP_PRELUDE"; ext=frag ;;
  esac
  printf '%s\n' "$prelude" > "$tmp/s.$ext"; cat "$f" >> "$tmp/s.$ext"
  if out=$(glslangValidator "$tmp/s.$ext" 2>&1); then echo "OK   $base"; else echo "FAIL $base"; echo "$out"; status=1; fi
done

# The projection builder carries inline copies of two shaders: make sure they match the files.
echo "== 4. inline shader copies match files"
python3 -I - "$here" <<'EOF' || status=1
import re, sys, pathlib
here = pathlib.Path(sys.argv[1])
src = (here / 'examples/build_projection_output.py').read_text()
ok = True
for var, fname in (('GRID_FALLBACK', 'table_grid.frag'), ('MASK_FALLBACK', 'table_mask.frag')):
    inline = re.search(var + r" = '''(.*?)'''", src, re.S).group(1).strip()
    body = '\n'.join(l for l in (here / 'examples/shaders' / fname).read_text().splitlines()
                     if not l.startswith('//')).strip()
    same = inline == body
    ok &= same
    print(('OK   ' if same else 'FAIL ') + f'{var} == shaders/{fname} (comments stripped)')
sys.exit(0 if ok else 1)
EOF

exit $status
