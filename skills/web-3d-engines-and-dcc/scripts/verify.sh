#!/usr/bin/env bash
# Run every runnable example of web-3d-engines-and-dcc:
#  - OGL, regl, twgl.js, Alfrid 0.4.0, our lightgl.js-style engine (examples/lightgl/lgl.mjs) and stack.gl modules (glslify, gl-shader, gl-fbo) rendered headlessly on headless-gl (WebGL1) under xvfb-run -> PNG
#  - Babylon.js NullEngine scene-graph / animation / NodeMaterial checks (numbers, no PNG)
#  - luma.gl v10 Model on headless WebGPU (Dawn; OpenGL compatibility backend on llvmpipe) -> 2 PNGs + pixel checks
#  - PlayCanvas engine (AppBase + StandardMaterial) on the same headless WebGPU device path -> PNG + pixel checks
#  - picogl.js (WebGL2 only): GLSL ES 3.00 compile with glslangValidator + library run on a recording stub (no pixels)
#  - Blender bpy example (procedural mesh + Geometry Nodes + Cycles CPU) if a Python with `bpy` exists
#    ($CC_BPY_PYTHON, else ~/.cache/cc-bpy-venv/bin/python, else `blender` on PATH)
# then the repo's blank check on every PNG. Parts that cannot run here print SKIPPED (not a failure).
# Usage: scripts/verify.sh [outdir]   (default: <repo>/gallery/web-3d-engines-and-dcc)
set -u
here="$(cd "$(dirname "$0")" && pwd)"; skill="$(dirname "$here")"; repo="$(cd "$skill/../.." && pwd)"
out="${1:-$repo/gallery/web-3d-engines-and-dcc}"
mkdir -p "$out"
[ -d "$here/node_modules" ] || (cd "$here" && npm install --no-audit --no-fund >/dev/null) || { echo "npm install failed"; exit 5; }
fail=0; imgs=()

run_gl() { # name script args...  (exit 4 = SKIPPED: no X display / xvfb-run)
  local n="$1" src="$2"; shift 2
  node "$src" --out "$out/$n.png" "$@"; local rc=$?
  if [ $rc -eq 0 ]; then imgs+=("$out/$n.png")
  elif [ $rc -eq 4 ]; then echo "SKIPPED $n (no X display for headless-gl)"
  else echo "FAIL $n"; fail=1; fi
}
echo "== WebGL1 libraries on headless-gl"
run_gl ogl-instanced-city "$skill/examples/ogl/ogl-instanced-city.mjs" --size 800x600
run_gl regl-phyllotaxis "$skill/examples/regl/regl-phyllotaxis.mjs" --size 800x800
run_gl twgl-torus-ring "$skill/examples/twgl/twgl-torus-ring.mjs" --size 800x600
run_gl stackgl-noise-bloom "$skill/examples/stackgl/stackgl-noise-bloom.mjs" --size 800x600 --time 1.3
run_gl alfrid-orbit-spheres "$skill/examples/alfrid/alfrid-orbit-spheres.mjs" --size 800x600
# negative control: without our depth renderbuffer, Alfrid's WebGL1 FrameBuffer has no depth and the check must fail
if command -v xvfb-run >/dev/null || [ -n "${DISPLAY:-}" ]; then
  nd=$(node "$skill/examples/alfrid/alfrid-orbit-spheres.mjs" --out "$(mktemp -d)/nd.png" --no-depth-fix 2>&1); rc=$?
  if [ $rc -eq 1 ] && grep -q '^FAIL alfrid: depth test' <<<"$nd"; then echo "OK   alfrid negative control (no depth fix -> depth check fails)"
  else echo "$nd"; echo "FAIL alfrid negative control"; fail=1; fi
fi
run_gl lightgl-matrix-tree "$skill/examples/lightgl/lightgl-matrix-tree.mjs" --size 800x600
node "$skill/examples/lightgl/lightgl-matrix-tree.mjs" --selftest; rc=$?
[ $rc -eq 0 ] || [ $rc -eq 4 ] || { echo "FAIL lightgl-style selftest"; fail=1; }

echo "== Babylon.js NullEngine (headless scene logic)"
node "$skill/examples/babylon/babylon-nullengine.mjs" 2>&1 | grep -v '^BJS - ' ; [ "${PIPESTATUS[0]}" -eq 0 ] || { echo "FAIL babylon"; fail=1; }

echo "== luma.gl on headless WebGPU (Dawn)"
node "$skill/examples/luma/luma-instanced-field.mjs" --out-dir "$out"; rc=$?
if [ $rc -eq 0 ]; then imgs+=("$out/luma-field-t0.png" "$out/luma-field-t1.5.png")
elif [ $rc -eq 4 ]; then echo "SKIPPED luma.gl (no WebGPU adapter)"
else echo "FAIL luma.gl"; fail=1; fi

echo "== PlayCanvas on headless WebGPU (Dawn)"
node "$skill/examples/playcanvas/playcanvas-wave-columns.mjs" --out-dir "$out"; rc=$?
if [ $rc -eq 0 ]; then imgs+=("$out/playcanvas-wave-columns.png")
elif [ $rc -eq 4 ]; then echo "SKIPPED playcanvas (no WebGPU adapter)"
else echo "FAIL playcanvas"; fail=1; fi

echo "== picogl.js (WebGL2; recording stub, no pixels)"
node "$skill/examples/picogl/check-picogl.mjs" || { echo "FAIL picogl"; fail=1; }

echo "== Blender Python (bpy)"
bpy_py=""
for c in "${CC_BPY_PYTHON:-}" "$HOME/.cache/cc-bpy-venv/bin/python"; do
  [ -n "$c" ] && [ -x "$c" ] && "$c" -c 'import bpy' >/dev/null 2>&1 && { bpy_py="$c"; break; }
done
bpy_out="$out/bpy-knot-beads.png"
if [ -n "$bpy_py" ]; then
  cmd=("$bpy_py" "$skill/examples/blender/bpy_knot_beads.py" --out "$bpy_out")
elif command -v blender >/dev/null 2>&1; then
  cmd=(blender -b --factory-startup --python-exit-code 1 -P "$skill/examples/blender/bpy_knot_beads.py" -- --out "$bpy_out")
fi
if [ -n "${cmd+x}" ]; then
  log="$(mktemp)"; tmpd="$(mktemp -d)"     # run from an empty dir: Blender may write files into cwd
  if (cd "$tmpd" && "${cmd[@]}") >"$log" 2>&1; then
    grep -E '^evaluated verts' "$log"; imgs+=("$bpy_out")
  else echo "FAIL bpy"; tail -20 "$log"; fail=1; fi
  rm -rf "$log" "$tmpd"
else
  echo "SKIPPED bpy example (no Python with bpy and no blender binary; pip install bpy needs the matching Python)"
fi

echo "== blank check (grayscale stddev >= 3)"
if [ ${#imgs[@]} -gt 0 ]; then python3 "$repo/scripts/check_image.py" "${imgs[@]}" || fail=1; fi
echo "SKIPPED Unity C# examples/unity/*.cs (no Unity editor in this environment)"
echo "SKIPPED Godot examples/godot/*.gd + bead.gdshader (no Godot binary in this environment)"
echo "SKIPPED Houdini / Unreal / TiXL / Notch (pointers only, no runnable example); PlayCanvas in a real browser canvas not run"
[ $fail -eq 0 ] && echo "verify: ALL PASSED" || echo "verify: FAILED"
exit $fail
