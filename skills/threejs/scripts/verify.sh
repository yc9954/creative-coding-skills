#!/usr/bin/env bash
# Static API check (three r187 + r162), then headless render of the template and every example with
# three r162 on headless-gl (WebGL1, under xvfb), a 3-frame sequence of one animated example, and a
# blank check. Fails on a missing API, a shader compile error, a GL error, a static sequence or a
# blank image (grayscale stddev < 3).
# Usage: scripts/verify.sh [outdir]   (default: <repo>/gallery/threejs)
set -u
here="$(cd "$(dirname "$0")" && pwd)"; skill="$(dirname "$here")"
out="${1:-$(cd "$skill/../.." && pwd)/gallery/threejs}"
mkdir -p "$out"
[ -d "$here/node_modules" ] || (cd "$here" && npm install --no-audit --no-fund >/dev/null) || { echo "npm install failed"; exit 5; }
fail=0; imgs=()
echo "== API check (THREE.* names and addon imports exist in three 0.187.0 and 0.162.0; syntax; importmap pin)"
node "$here/check_api.mjs" "$skill"/templates/index.html "$skill"/examples/*.html || fail=1

echo "== curves, tubes, Line2 widths, raycasting (check_curves.mjs, pixels via render.mjs)"
xvfb-run -a node "$here/check_curves.mjs" || fail=1
echo "== MarchingCubes addon against closed forms (check_marching.mjs, no GL)"
node "$here/check_marching.mjs" || fail=1
echo "== progressive accumulation: running mean, 1/sqrt(N), seeds, 8-bit drift, reset, fp16 model (check_accum.mjs)"
xvfb-run -a node "$here/check_accum.mjs" || fail=1

render() { # name src args...
  local n="$1" src="$2"; shift 2
  if node "$here/render.mjs" "$src" --out "$out/$n.png" "$@"; then imgs+=("$out/$n.png")
  else echo "RENDER FAIL $n"; fail=1; fi
}
echo "== render (three r162 + headless-gl, supersampled 2x)"
render template "$skill/templates/index.html" --size 640x480 --time 1 --ss 2
for f in "$skill"/examples/*.html; do
  n="$(basename "$f" .html)"
  case "$n" in
    feedback-trails) render "$n" "$f" --size 800x600 --time 3 ;;   # stateful: warms up from t=0 at 30 fps
    fullscreen-shader) render "$n" "$f" --size 640x640 --time 2 ;;
    gpgpu-flow) render "$n" "$f" --size 800x600 --time 4 --ss 2 ;;   # stateful simulation
    progressive-accumulation) render "$n" "$f" --size 800x600 --time 32 --fps 32 ;;   # 1025 samples, no ss (jitter antialiases)
    *) render "$n" "$f" --size 800x600 --time 2 --ss 2 ;;
  esac
done
seq_src="$skill/examples/instanced-grid.html"
echo "== frame sequence (3 frames @ 10 fps) of $(basename "$seq_src")"
if node "$here/render.mjs" "$seq_src" --out "$out/seq/instanced-grid_%04d.png" --size 400x300 --time 0 --frames 3 --fps 10; then
  imgs+=("$out"/seq/instanced-grid_000{1,2,3}.png)
  cmp -s "$out/seq/instanced-grid_0001.png" "$out/seq/instanced-grid_0003.png" && { echo "SEQUENCE STATIC: frames 1 and 3 identical"; fail=1; }
else echo "RENDER FAIL sequence"; fail=1; fi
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
if [ "$fail" = 0 ]; then echo "verify: ALL PASSED ($out)"; else echo "verify: FAILED"; fi
exit "$fail"
