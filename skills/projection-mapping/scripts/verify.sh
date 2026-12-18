#!/usr/bin/env bash
# Runs every projection-mapping example, checks the numbers they assert, and cross-checks the
# browser corner-pin math against the Python homography. Outputs go to gallery/projection-mapping.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="$ROOT/gallery/projection-mapping"; mkdir -p "$OUT"
cd "$HERE"
python3 -c 'import numpy, PIL' 2>/dev/null || { echo "need: pip install numpy pillow"; exit 1; }
for e in corner_pin edge_blend graycode_calibrate table_space lightform_scan; do
  echo "== $e"; python3 "examples/$e.py" --out "$OUT/$e.png"
  python3 "$ROOT/scripts/check_image.py" "$OUT/$e.png"
done
echo "== mesh_warp (MadMapper/Resolume-style perspective corners + Linear/Bezier warp points, handles, Precision)"
python3 examples/mesh_warp.py --selftest --out "$OUT/mesh_warp.png" | tee /tmp/pm_mesh.log
grep -q '^13/13 checks passed' /tmp/pm_mesh.log; python3 "$ROOT/scripts/check_image.py" "$OUT/mesh_warp.png"
echo "== throw_calc"; python3 examples/throw_calc.py --width-cm 180 --ratio 1.2 --res 1920x1200 --lumens 4800
python3 examples/throw_calc.py --width-cm 180 --distance-cm 260 >/dev/null
echo "== JS corner-pin vs Python"
node examples/cornerpin_check.mjs > /tmp/pm_js.json
python3 - <<'PY'
import json, sys, numpy as np
sys.path.insert(0, 'scripts'); from pmlib import homography, apply_h, css_matrix3d
js = json.load(open('/tmp/pm_js.json'))
dst = np.array([[230,140],[1090,95],[1180,700],[140,640]], float)
H = homography(np.array([[0,0],[800,0],[800,500],[0,500]], float), dst)
dH = np.abs(np.array(js['H']) - H).max()
dp = np.abs(np.array(js['probe']) - apply_h(H, np.array([[400,250],[123,456],[799,1]], float))).max()
print(f'max |H_js - H_py| = {dH:.2e}, max probe diff = {dp:.2e} px')
assert dH < 1e-9 and dp < 1e-6
a = [float(v) for v in js['css'][9:-1].split(',')]; b = [float(v) for v in css_matrix3d(H)[9:-1].split(',')]
assert np.allclose(a, b, rtol=1e-8, atol=1e-12), (a, b)
print('css matrix3d strings agree')
PY
echo "== template parses"
node -e "const s=require('fs').readFileSync('templates/cornerpin.html','utf8').match(/<script>([\s\S]*)<\/script>/)[1]; new Function(s); console.log('cornerpin.html script OK')"
echo "verify: ALL PASSED"
