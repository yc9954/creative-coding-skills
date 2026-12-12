#!/usr/bin/env bash
# Offline checks for the native-frameworks skill. None of Processing, openFrameworks,
# Cinder or a GPU window is available here, so these are SYNTAX checks only:
#   1. Processing .pde  -> JDK parser (scripts/PdeParse.java), parse only, no Processing jar
#   2. oF GLSL shaders  -> glslangValidator (files carry their own #version 150)
#   3. nannou example   -> `cargo check` (type-checks against the real crate) only if
#                          CHECK_NANNOU=1, because it downloads and builds Bevy (slow)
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

echo "== openFrameworks C++ / Cinder: not compiled (no SDK here) -> untested"
exit $status
