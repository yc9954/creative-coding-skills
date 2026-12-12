#!/usr/bin/env bash
# Validate every .wgsl example and every ```wgsl block in references/ with Tint (Dawn) + wgsl_reflect,
# check that known-bad WGSL is rejected, then (if a WebGPU adapter exists, e.g. Dawn's OpenGL backend
# on Mesa llvmpipe) execute: semantics checks, the uniform-layout probe, compute examples checked
# against CPU references (+ numpy cross-check), fragment shaders rendered to PNG, a 3-frame sequence,
# and a blank check on every PNG. Prints SKIPPED (not failure) when no adapter exists.
# Usage: scripts/verify.sh [outdir]   (default: <repo>/gallery/webgpu-wgsl)
set -u
here="$(cd "$(dirname "$0")" && pwd)"; skill="$(dirname "$here")"; repo="$(cd "$skill/../.." && pwd)"
out="${1:-$repo/gallery/webgpu-wgsl}"
mkdir -p "$out"
[ -d "$here/node_modules" ] || (cd "$here" && npm install --no-audit --no-fund >/dev/null) || { echo "npm install failed"; exit 5; }
fail=0; imgs=()
dump="$(mktemp -d)"; trap 'rm -rf "$dump"' EXIT

echo "== validate examples (Tint via Dawn + wgsl_reflect; compute entry points also build pipelines)"
node "$here/validate.mjs" "$skill"/examples/*.wgsl || fail=1
echo "== validate \`\`\`wgsl blocks in SKILL.md and references/"
node "$here/validate.mjs" --md "$skill/SKILL.md" "$skill"/references/*.md || fail=1
echo "== selftest: invalid WGSL must be rejected"
node "$here/validate.mjs" --selftest || fail=1

probe="$(node "$here/probe.mjs" 2>/dev/null | tail -1)"
echo "== adapter: $probe"
if [[ "$probe" != ADAPTER* ]]; then
  echo "SKIPPED execution: no WebGPU adapter (only syntax/validation was checked)"
else
  echo "== WGSL semantics executed on the GPU"
  node "$here/semantics_check.mjs" || fail=1
  echo "== uniform layout probe"
  node "$skill/examples/uniform-layout.mjs" || fail=1
  echo "== compute examples vs CPU references"
  run() { local n="$1"; shift; if node "$skill/examples/$n.mjs" --out "$out/$n.png" "$@"; then imgs+=("$out/$n.png"); else echo "FAIL $n"; fail=1; fi; }
  run game-of-life --dump "$dump"
  run reaction-diffusion
  run particles
  run boids
  if node "$skill/examples/prefix-sum.mjs" --dump "$dump"; then :; else echo "FAIL prefix-sum"; fail=1; fi
  echo "== numpy cross-check of dumped GPU results"
  python3 "$here/check_numpy.py" "$dump" || fail=1
  echo "== fragment shaders -> PNG"
  for f in "$skill"/examples/fullscreen-art.wgsl "$skill"/examples/sdf-raymarch.wgsl; do
    n="$(basename "$f" .wgsl)"
    if node "$here/render.mjs" "$f" --out "$out/$n.png" --size 640x640 --time 3.5; then imgs+=("$out/$n.png")
    else echo "RENDER FAIL $n"; fail=1; fi
  done
  echo "== frame sequence (3 frames @ 10 fps) of sdf-raymarch"
  if node "$here/render.mjs" "$skill/examples/sdf-raymarch.wgsl" --out "$out/seq/sdf-raymarch_%04d.png" --size 320x320 --time 0 --frames 3 --fps 10; then
    imgs+=("$out"/seq/sdf-raymarch_000{1,2,3}.png)
    cmp -s "$out/seq/sdf-raymarch_0001.png" "$out/seq/sdf-raymarch_0003.png" && { echo "SEQUENCE STATIC"; fail=1; }
  else echo "RENDER FAIL sequence"; fail=1; fi
  echo "== blank check (grayscale stddev >= 3)"
  python3 "$repo/scripts/check_image.py" "${imgs[@]}" || fail=1
fi
echo "SKIPPED browser host examples/browser-fullscreen.html (no browser in this environment)"
[ $fail -eq 0 ] && echo "verify: ALL PASSED" || echo "verify: FAILED"
exit $fail
