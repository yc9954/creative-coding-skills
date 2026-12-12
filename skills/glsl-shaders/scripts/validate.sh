#!/usr/bin/env bash
# Validate a ShaderToy-style fragment shader for BOTH targets with glslangValidator:
#   - GLSL ES 1.00 (WebGL1, headless-gl renderer, p5.js WebGL1 fallback)
#   - GLSL ES 3.00 (WebGL2: ShaderToy, three.js, p5.js 2.x default WebGL2 context)
# plus lint_es1.py for WebGL1 loop rules (Appendix A) that glslangValidator does not check.
# Usage: validate.sh shader.frag [more.frag ...]   (needs glslangValidator: apt install glslang-tools / brew install glslang)
# Set CC_NO_LINT=1 to skip the ES1 loop lint (e.g. for ShaderToy-only, ES3-only shaders).
set -u
command -v glslangValidator >/dev/null || { echo "glslangValidator not found (apt install glslang-tools | brew install glslang)"; exit 5; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
status=0
for f in "$@"; do
  body=$(grep -v -E '^\s*precision\s+\w+\s+float\s*;' "$f")
  uni=""
  for u in "vec3 iResolution" "float iTime" "float iTimeDelta" "int iFrame" "vec4 iMouse" "sampler2D iChannel0"; do
    n=${u#* }; grep -qE "uniform\s+\w+\s+$n\b" "$f" || uni+="uniform $u;"$'\n'
  done
  if grep -qE 'void\s+main\s*\(' "$f"; then main100=""; main300=""; else
    main100=$'\nvoid main(){ vec4 c=vec4(0.0); mainImage(c, gl_FragCoord.xy); gl_FragColor=c; }'
    main300=$'\nout vec4 cc_out;\nvoid main(){ vec4 c=vec4(0.0); mainImage(c, gl_FragCoord.xy); cc_out=c; }'
  fi
  tex100=""; grep -qE '#\s*define\s+texture\b' "$f" || tex100=$'#define texture texture2D\n'   # same as render.mjs
  printf '#version 100\nprecision highp float;\n%s%s%s%s\n' "$tex100" "$uni" "$body" "$main100" > "$tmp/a.frag"
  printf '#version 300 es\nprecision highp float;\n%s%s%s\n' "$uni" "$body" "$main300" > "$tmp/b.frag"
  r1=$(glslangValidator "$tmp/a.frag" 2>&1); s1=$?
  if sed 's://.*$::' "$f" | grep -qE 'gl_FragColor|texture2D'; then r2="skipped (uses ES1-only gl_FragColor/texture2D)"; s2=0
  else r2=$(glslangValidator "$tmp/b.frag" 2>&1); s2=$?; fi
  if [ -z "${CC_NO_LINT:-}" ]; then r3=$(python3 "$(dirname "$0")/lint_es1.py" "$f" 2>&1); s3=$?; else r3=""; s3=0; fi
  if [ $s1 -eq 0 ] && [ $s2 -eq 0 ] && [ $s3 -eq 0 ]; then case "$r2" in skipped*) es3="$r2";; *) es3=ok;; esac; echo "OK   $f  (ES1.00 ok; ES3.00 $es3)"
  else echo "FAIL $f"; [ $s1 -ne 0 ] && echo "  ES1.00: $r1"; [ $s2 -ne 0 ] && echo "  ES3.00: $r2"; [ $s3 -ne 0 ] && echo "  lint:   $r3"; status=1; fi
done
exit $status
