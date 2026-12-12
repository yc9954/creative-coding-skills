#!/usr/bin/env bash
# Compile a ShaderToy-style shader through the wrappers documented in references/porting.md,
# using glslangValidator. Host built-ins are STUBBED (declared here), so this proves the GLSL
# is valid for each wrapper, not that the host app itself runs it.
#   webgl2  : #version 300 es, out vec4, main() -> mainImage(outColor, gl_FragCoord.xy)
#   three   : three.js ShaderMaterial prefix (#version 300 es + gl_FragColor/texture2D defines)
#   td      : TouchDesigner GLSL TOP style, #version 460 (TD adds it), stubbed uTDOutputInfo/vUV/TDOutputSwizzle
#   isf     : ISF style (TIME/RENDERSIZE stubbed as uniforms), #version 110 desktop, gl_FragColor
# Usage: port_check.sh shader.frag [...]
set -u
command -v glslangValidator >/dev/null || { echo "glslangValidator not found"; exit 5; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
status=0
for f in "$@"; do
  body=$(grep -v -E '^\s*precision\s+\w+\s+float\s*;' "$f")
  printf '#version 300 es\nprecision highp float;\nuniform vec3 iResolution; uniform float iTime; uniform float iTimeDelta; uniform int iFrame; uniform vec4 iMouse; uniform sampler2D iChannel0;\nout vec4 outColor;\n%s\nvoid main(){ mainImage(outColor, gl_FragCoord.xy); }\n' "$body" > "$tmp/webgl2.frag"
  printf '#version 300 es\nprecision highp float;\nprecision highp int;\n#define varying in\nlayout(location = 0) out highp vec4 pc_fragColor;\n#define gl_FragColor pc_fragColor\n#define texture2D texture\nuniform mat4 viewMatrix; uniform vec3 cameraPosition; uniform bool isOrthographic;\nuniform vec3 iResolution; uniform float iTime; uniform float iTimeDelta; uniform int iFrame; uniform vec4 iMouse; uniform sampler2D iChannel0;\n%s\nvoid main(){ mainImage(gl_FragColor, gl_FragCoord.xy); }\n' "$body" > "$tmp/three.frag"
  printf '#version 460\nstruct TDTexInfo { vec4 res; vec4 depth; };\nuniform TDTexInfo uTDOutputInfo;\nin vec3 vUV;\nvec4 TDOutputSwizzle(vec4 c){ return c; }\nuniform sampler2D sTD2DInputs[1];\n// ---- user code as written for the GLSL TOP ----\nuniform float iTime; uniform float iTimeDelta; uniform int iFrame; uniform vec4 iMouse;\nlayout(location = 0) out vec4 fragColor;\nvec3 iResolution;\n#define iChannel0 sTD2DInputs[0]\n%s\nvoid main(){ iResolution = vec3(uTDOutputInfo.res.zw, 1.0); vec4 c = vec4(0.0); mainImage(c, vUV.st * iResolution.xy); fragColor = TDOutputSwizzle(c); }\n' "$body" > "$tmp/td.frag"
  printf '#version 110\nuniform float TIME; uniform vec2 RENDERSIZE;\n#define iTime TIME\n#define iResolution vec3(RENDERSIZE, 1.0)\n#define iTimeDelta 0.016\n#define iFrame 0\n#define iMouse vec4(0.0)\n#define texture texture2D\nuniform sampler2D iChannel0;\n%s\nvoid main(){ mainImage(gl_FragColor, gl_FragCoord.xy); }\n' "$body" > "$tmp/isf.frag"
  line="PORT $f:"
  for w in webgl2 three td isf; do
    if out=$(glslangValidator "$tmp/$w.frag" 2>&1); then line+=" $w=ok"; else line+=" $w=FAIL"; status=1; echo "$out" | grep ERROR | head -3 | sed "s/^/  [$w] /"; fi
  done
  echo "$line"
done
exit $status
