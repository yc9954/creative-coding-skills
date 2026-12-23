#!/usr/bin/env bash
# Verify the xr-and-spatial skill headlessly. Usage: bash scripts/verify.sh [outdir] (default <repo>/gallery/xr-and-spatial)
# Needs: python3 + numpy + Pillow + opencv-python(-headless), node >= 18. No headset, phone, camera or browser.
# Optional (network): API_CHECK=1 downloads three, aframe, mind-ar, @google/model-viewer and @ar-js-org/ar.js with
# `npm pack` and checks that every file path / component / attribute name used by the HTML examples exists.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
HERE=$(cd "$(dirname "$0")/.." && pwd); EX="$HERE/examples"; ROOT=$(cd "$HERE/../.." && pwd)
OUT=${1:-"$ROOT/gallery/xr-and-spatial"}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
judge() { python3 - "$@" <<'EOF'
import json, sys
r = json.load(open(sys.argv[1])); ok = eval(sys.argv[2])
print(f"  {sys.argv[3]}: {'PASS' if ok else 'FAIL'}"); sys.exit(0 if ok else 1)
EOF
}

echo "== 1. equirect <-> cubemap (2048x1024 <-> 6 x 512^2), vs analytic scene and round trip"
python3 "$EX/equirect_cubemap.py" "$OUT" --width 2048
judge "$OUT/cubemap_report.json" 'r["eq_to_cube_vs_analytic_mean_abs_0_255"] < 1.5 and r["roundtrip_mean_abs_0_255"] < 1.5 and abs(r["red_marker_on_F_px"][0]-256) <= 4 and abs(r["red_marker_on_F_px"][1]-256) <= 4 and abs(r["green_marker_equirect_u"]-1536) <= 4' "cubemap"

echo "== 2. fisheye domemaster (180 deg angular fisheye), direct and from equirect"
python3 "$EX/domemaster.py" "$OUT" --size 1024
judge "$OUT/domemaster_report.json" 'r["equidistant_radius_max_err"] < 1e-9 and r["pixel_roundtrip_max_err_px"] < 1e-6 and r["front_marker_px_tilt0"] == [512.0, 0.0] and r["direct_vs_from_equirect_mean_abs_0_255"] < 1.0' "domemaster"
python3 "$EX/domemaster.py" "$WORK/tilt" --size 512 --tilt 25 >/dev/null && cp "$WORK/tilt/domemaster.png" "$OUT/domemaster_tilt25.png"
judge "$WORK/tilt/domemaster_report.json" 'r["pixel_roundtrip_max_err_px"] < 1e-6' "domemaster tilt 25 round trip"

echo "== 3. stereo pair from depth (DIBR) + anaglyph; disparity measured with OpenCV SGBM"
python3 "$EX/stereo_anaglyph.py" "$OUT" --baseline-px 24
judge "$OUT/stereo_report.json" 'r["max_abs_err_px"] <= 1.0' "stereo"

echo "== 4. VR180 side-by-side (ray-traced per eye), angular disparity vs eye geometry"
python3 "$EX/vr180_stereo.py" "$OUT" --size 1024
judge "$OUT/vr180_report.json" 'r["max_disparity_err_deg"] < 0.5 * r["deg_per_px"]' "vr180"

echo "== 5. Web Audio panner math: equal-power law, azimuth, distance models (Node) + numpy cross-check"
node "$EX/test_spatial_math.mjs" "$WORK/pan.json"
python3 "$EX/pan_law_plot.py" "$WORK/pan.json" "$OUT"
judge "$OUT/pan_report.json" 'r["js_vs_numpy_max_abs_diff"] < 1e-12 and abs(r["equal_power_power_range"][0]-1) < 1e-12 and abs(r["linear_pan_centre_power_db"]+3.0103) < 1e-3' "pan law"

echo "== 5b. first-order Ambisonics (AmbiX ACN/SN3D, FuMa, rotation, ring decoders, rE/rV) vs 2-D VBAP"
python3 "$EX/ambisonics.py" --selftest | tee "$WORK/amb.txt" | sed 's/^/  /'
grep -q '^12/12 checks passed' "$WORK/amb.txt"
python3 "$EX/ambisonics.py" --render "$OUT/ambisonics.png" >/dev/null

echo "== 5c. autostereograms (SIRDS: symmetric links, hidden-surface removal, decoded back to depth)"
python3 "$EX/autostereogram.py" "$OUT" | sed 's/^/  /'

echo "== 6. syntax of browser examples (not executed: no WebXR device / camera / browser here)"
node --check "$EX/spatial_math.js"
python3 - "$EX" "$WORK" <<'EOF'
import glob, os, re, sys
ex, work = sys.argv[1:]
n = 0
for f in sorted(glob.glob(os.path.join(ex, "*.html"))):
    for i, (attrs, body) in enumerate(re.findall(r"<script([^>]*)>(.*?)</script>", open(f).read(), re.S)):
        if "src=" in attrs or "importmap" in attrs or not body.strip():
            continue
        ext = ".mjs" if "module" in attrs else ".js"
        p = os.path.join(work, f"{os.path.basename(f)}.{i}{ext}")
        open(p, "w").write(body); n += 1
sys.stderr.write(f"  extracted {n} inline scripts\n")
EOF
for s in "$WORK"/*.html.*; do node --check "$s" && echo "  syntax OK: $(basename "$s")"; done
echo "  SKIPPED: live immersive-vr / immersive-ar sessions, hit-test, anchors, hand input, MindAR / AR.js tracking,"
echo "           model-viewer AR, HRTF listening tests (no headset, AR phone, camera or browser here)"

if [ "${API_CHECK:-0}" = "1" ]; then
  echo "== 7. names used vs published packages (npm pack)"
  P="$WORK/pk"; mkdir -p "$P"; miss=0
  for spec in three@0.187.0 aframe@1.8.0 mind-ar@1.2.5 @google/model-viewer@4.4.0 @ar-js-org/ar.js@3.4.8; do
    d="$P/$(echo "$spec" | tr '/@' '__')"; mkdir -p "$d"; (cd "$d" && npm pack "$spec" --silent >/dev/null && tar xzf ./*.tgz)
  done
  has() { if grep -qF -- "$2" "$1"; then echo "  ok  $(basename "$1"): $2"; else echo "  MISSING in $1: $2"; miss=1; fi; }
  T="$P/three_0.187.0/package"
  for f in build/three.module.js examples/jsm/webxr/ARButton.js examples/jsm/webxr/VRButton.js \
           examples/jsm/webxr/XRControllerModelFactory.js examples/jsm/webxr/XRHandModelFactory.js; do
    [ -f "$T/$f" ] && echo "  ok  three@0.187.0 has $f" || { echo "  MISSING three file $f"; miss=1; }
  done
  has "$T/src/renderers/webxr/WebXRManager.js" "this.getHand = function"
  has "$T/src/renderers/webxr/WebXRManager.js" "this.setReferenceSpaceType = function"
  has "$T/examples/jsm/webxr/XRHandModelFactory.js" "'spheres'|'boxes'|'mesh'"
  A="$P/aframe_1.8.0/package/dist/aframe-v1.8.0.js"
  for n in "'ar-hit-test'" "'hand-tracking-controls'" "pinchstarted" "'hide-on-enter-ar'" "'xr-mode-ui'" "overlayElement"; do has "$A" "$n"; done
  M="$P/mind-ar_1.2.5/package/dist/mindar-image-aframe.prod.js"
  for n in imageTargetSrc mindar-image-target targetFound targetLost; do has "$M" "$n"; done
  V="$P/_google_model-viewer_4.4.0/package/dist/model-viewer.min.js"
  for n in ar-modes ar-scale ar-placement ar-status ios-src quick-look scene-viewer; do has "$V" "$n"; done
  R="$P/_ar-js-org_ar.js_3.4.8/package/aframe/build/aframe-ar.js"
  for n in 'registerSystem("arjs"' sourceType debugUIEnabled a-marker; do has "$R" "$n"; done
  [ $miss = 0 ] || exit 1
else
  echo "  SKIPPED: package API-name check (set API_CHECK=1; needs network for npm pack)"
fi

echo "== 8. blank-image check"
python3 "$ROOT/scripts/check_image.py" "$OUT"/*.png "$OUT"/cubemap_faces/*.png
echo "verify: ALL PASSED -> $OUT"
