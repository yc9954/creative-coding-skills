#!/usr/bin/env bash
# Verify the computer-vision-input skill headlessly. Usage: scripts/verify.sh <outdir>
# Needs: python3 + numpy + opencv-python(-headless) + Pillow, node >= 18. No webcam, no browser.
# Optional (network): set API_CHECK=1 to download @mediapipe/tasks-vision@1.4.0 and ml5@1.5.1 with
# `npm pack` and check that every API name used in the browser examples exists in those packages,
# and to install osc-js@2.4.1 and run a WebSocket -> UDP OSC bridge round trip.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1   # keep the skill folder clean
OUT=${1:-"$(cd "$(dirname "$0")/../../.." && pwd)/gallery/computer-vision-input"}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
HERE=$(cd "$(dirname "$0")/.." && pwd); EX="$HERE/examples"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT

echo "== 1. synthetic camera clip with ground truth (MJPG AVI)"
python3 "$EX/make_synthetic_video.py" "$WORK/cam.avi" "$WORK/truth.csv" --frames 180 --seed 3

echo "== 2. MOG2 blob tracking + motion energy vs truth"
python3 "$EX/track_blobs.py" "$WORK/cam.avi" "$OUT" --truth "$WORK/truth.csv"
python3 - "$OUT/track_report.json" <<'EOF'
import json, sys
r = json.load(open(sys.argv[1]))
ok = (r["detection_rate"] >= 0.98 and r["false_positive_frames"] == 0 and r["err_raw_mean"] < 1.5
      and r["err_raw_p95"] < 3.0 and r["motion_visitor_mean"] > 10 * r["motion_empty_mean"] + 1e-4)
print(f"tracking: detection {r['detection_rate']:.3f}, false-positive frames {r['false_positive_frames']}, "
      f"raw error mean {r['err_raw_mean']:.2f} px / p95 {r['err_raw_p95']:.2f} / max {r['err_raw_max']:.2f}; "
      f"1-euro error mean {r['err_smooth_mean']:.2f} px (lag); motion empty {r['motion_empty_mean']:.5f} "
      f"vs visitor {r['motion_visitor_mean']:.5f} -> {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
EOF

echo "== 3. smoothing filters on noisy landmarks (jitter vs lag)"
(cd "$EX" && python3 smoothing_test.py --noise 3.0) | tee "$OUT/smoothing_test.txt"

echo "== 4. Farneback optical flow on known sub-pixel motion"
python3 "$EX/optical_flow.py" "$OUT" --dx 3.0 --dy -2.0 | tee "$OUT/flow_report.json"
python3 "$EX/optical_flow.py" "$WORK" --dx -1.3 --dy 0.7

echo "== 5. camera -> projector homography"
python3 "$EX/homography.py" "$OUT" --noise 0.7 | tee "$OUT/homography_report.json"

echo "== 6. OSC encoder: UDP loopback self-test"
python3 "$EX/osc_send.py" --selftest

echo "== 7. motion.js (browser frame differencing, One Euro, homography) in Node"
node "$EX/test_motion_node.mjs"

echo "== 8. syntax check of browser code (not executed: no camera/browser here)"
node --check "$EX/ml5-handpose-sketch.js"; node --check "$EX/osc_bridge_test.cjs"
for h in mediapipe-hands webcam-motion; do
  python3 - "$EX/$h.html" "$WORK/$h.mjs" <<'EOF'
import re, sys
m = re.search(r'<script type="module">(.*?)</script>', open(sys.argv[1]).read(), re.S)
open(sys.argv[2], "w").write(m.group(1))
EOF
  node --check "$WORK/$h.mjs" && echo "$h.html inline module: syntax OK"
done

if [ "${API_CHECK:-0}" = "1" ]; then
  echo "== 9. API names vs published packages (npm pack)"
  mkdir -p "$WORK/mp" "$WORK/ml5"
  (cd "$WORK/mp" && npm pack @mediapipe/tasks-vision@1.4.0 --silent >/dev/null && tar xzf ./*.tgz)
  (cd "$WORK/ml5" && npm pack ml5@1.5.1 --silent >/dev/null && tar xzf ./*.tgz)
  D="$WORK/mp/package/vision.d.ts"; M="$WORK/ml5/package/dist/ml5.js"; miss=0
  for pat in "static forVisionTasks(" "class HandLandmarker" "class PoseLandmarker" "class FaceLandmarker" \
             "static HAND_CONNECTIONS" "detectForVideo(videoFrame: ImageSource, timestamp: number" \
             "class DrawingUtils" "drawConnectors(" "drawLandmarks(" "numHands?:" 'delegate?: "CPU" | "GPU"' \
             'type RunningMode = "IMAGE" | "VIDEO"' "handedness: Category[][]"; do
    grep -qF "$pat" "$D" && echo "  ok  tasks-vision: $pat" || { echo "  MISSING tasks-vision: $pat"; miss=1; }
  done
  for pat in "handPose: " "detectStart(" "detectStop(" 'alias: "flipped"' "maxHands" "keypoints3D" "renameScoreToConfidence"; do
    grep -qF "$pat" "$M" && echo "  ok  ml5: $pat" || { echo "  MISSING ml5: $pat"; miss=1; }
  done
  [ $miss = 0 ] || exit 1
  echo "== 9b. osc-js WebSocket -> UDP bridge round trip (npm i osc-js@2.4.1)"
  mkdir -p "$WORK/oscjs" && (cd "$WORK/oscjs" && npm init -y >/dev/null && npm i osc-js@2.4.1 --silent >/dev/null)
  NODE_PATH="$WORK/oscjs/node_modules" node "$EX/osc_bridge_test.cjs"
else
  echo "== 9. API name + osc-js bridge checks skipped (set API_CHECK=1; needs network for npm)"
fi

echo "== 9c. slit-scan and time displacement (strip photo, delay maps, ring buffer, video file)"
python3 "$EX/slit_scan.py" --selftest
python3 "$EX/slit_scan.py" --out "$OUT/slit_scan.png"

echo "== 9e. seam carving (DP vs brute force, forward energy = new edges, lines, objects, enlarging, object removal)"
python3 "$EX/seam_carving.py" --selftest
python3 "$EX/seam_carving.py" --out "$OUT/seam_carving.png" --input "$HERE/../../gallery/threejs/progressive-accumulation.png"
echo "== 9f. coherent line drawing (ETF + FDoG vs isotropic DoG on noisy and weak edges)"
python3 "$EX/fdog.py" --selftest
python3 "$EX/fdog.py" --out "$OUT/fdog.png" --input "$HERE/../../gallery/threejs/progressive-accumulation.png"
echo "== 9g. Poisson image editing (eq. 7 by CG vs dense, seams, harmonic invariance, mixed gradients, seamless tiling)"
python3 "$EX/poisson_editing.py" --out "$OUT/poisson_editing.png"

echo "== 9d. Leap Motion / Ultraleap style hand data (LEAP_HAND/DIGIT/BONE layout, pinch and grab, ids, InteractionBox)"
python3 "$EX/leap_style/leapmodel.py" --selftest --out "$OUT/leap_hand_model.png" | tee "$WORK/leap.log"
grep -q '^15/15 checks passed' "$WORK/leap.log"

echo "== 10. blank-image check (grayscale stddev >= 3)"
python3 - "$OUT"/annotated.png "$OUT"/flow.png "$OUT"/homography.png "$OUT"/slit_scan.png "$OUT"/seam_carving.png "$OUT"/fdog.png "$OUT"/poisson_editing.png "$OUT"/leap_hand_model.png <<'EOF'
import sys
from PIL import Image, ImageStat
bad = 0
for p in sys.argv[1:]:
    im = Image.open(p); sd = ImageStat.Stat(im.convert("L")).stddev[0]
    print(f"{'OK   ' if sd >= 3 else 'BLANK'} {p} {im.size[0]}x{im.size[1]} stddev={sd:.1f}"); bad += sd < 3
sys.exit(1 if bad else 0)
EOF
echo "ALL CHECKS PASSED -> $OUT"
