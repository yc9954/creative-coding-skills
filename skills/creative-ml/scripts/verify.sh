#!/usr/bin/env bash
# Verify the creative-ml skill headlessly. Usage: bash scripts/verify.sh [outdir]  (default <repo>/gallery/creative-ml)
# Needs: python3 + numpy + Pillow; node >= 18 (+ npm and network once, for @tensorflow/tfjs in scripts/).
# No GPU, no browser, no model downloads. NCA training takes ~2-3 min on 4 CPU cores (NCA_ITERS to change).
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-4}
HERE=$(cd "$(dirname "$0")/.." && pwd); EX="$HERE/examples"; ROOT=$(cd "$HERE/../.." && pwd)
OUT=${1:-"$ROOT/gallery/creative-ml"}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
check() { python3 - "$@"; }   # check <json> <python boolean expr over r> <label>
judge() { check "$1" "$2" "$3" <<'EOF'
import json, sys
r = json.load(open(sys.argv[1])); ok = eval(sys.argv[2])
print(f"  {sys.argv[3]}: {'PASS' if ok else 'FAIL'}"); sys.exit(0 if ok else 1)
EOF
}

echo "== 1. CPPN: determinism + resolution independence (1024 box-filtered to 256 vs direct 256 render)"
python3 "$EX/cppn.py" "$OUT" --seed 7
judge "$OUT/cppn_report.json" 'r["deterministic"] and r["res_independence_mean_abs_err_0_255"] < 1.0 and r["p99_abs_err"] < 4.0' "cppn"
python3 "$EX/cppn.py" "$WORK/again" --seed 7 >/dev/null
python3 -c "import json,sys; a,b=[json.load(open(p))['sha256_first16'] for p in sys.argv[1:]]; print('  second run same pixels:', a==b); sys.exit(a!=b)" \
  "$OUT/cppn_report.json" "$WORK/again/cppn_report.json"

echo "== 2. latent walks: lerp vs slerp norms, seamless loop"
python3 "$EX/latent_walk.py" "$OUT"
judge "$OUT/latent_report.json" 'abs(r["slerp_midpoint_norm_mean"]/r["sqrt_d"]-1) < 0.02 and r["lerp_midpoint_norm_mean"]/r["sqrt_d"] < 0.75 and r["slerp_unit_vectors_max_norm_dev"] < 1e-9 and r["loop_closure_max_abs_diff"] < 1e-9' "latent"

echo "== 3. numpy autoencoder on generated shapes"
python3 "$EX/autoencoder.py" "$OUT" --epochs 60
judge "$OUT/autoencoder_report.json" 'r["train_bce_final"] < 0.5*r["train_bce_epoch1"] and r["test_bce_final"] < 1.2*r["train_bce_final"] and r["test_mse_final"] < 0.1*r["pixel_variance_baseline_mse"]' "autoencoder"

echo "== 4. Wekinator-style mapping: kNN classifier + MLP regressor on held-out synthetic sensor data"
python3 "$EX/wekinator_mapping.py" "$OUT"
judge "$OUT/mapping_report.json" 'r["knn5_accuracy_heldout"] > 0.95 and r["mlp_mae_heldout"] < 0.25*r["predict_mean_mae"]' "mapping"

echo "== 4b. Wekinator/GRT-style gesture recognition with N-dimensional DTW (templates, tau = mu + 2 sigma, stream)"
python3 "$EX/dtw_gestures.py" --selftest | tee "$WORK/dtw.txt" | sed 's/^/  /'
grep -q '^14/14 checks passed' "$WORK/dtw.txt"
python3 "$EX/dtw_gestures.py" --render "$OUT/dtw_gestures.png" >/dev/null
python3 -c "from PIL import Image, ImageStat; import sys; s=ImageStat.Stat(Image.open(sys.argv[1]).convert('L')).stddev[0]; print(f'  dtw_gestures.png stddev {s:.1f}:', 'PASS' if s>10 else 'FAIL'); sys.exit(s<=10)" "$OUT/dtw_gestures.png"

echo "== 5. Neural CA: gradient check, train (numpy BPTT), grow, damage, regrow"
python3 -c "import sys; sys.path.insert(0, '$EX'); import nca; e = nca.grad_check(); print(f'  backprop vs finite differences: worst rel err {e:.2e}'); sys.exit(0 if e < 1e-3 else 1)"
python3 "$EX/nca_train.py" "$OUT" --iters "${NCA_ITERS:-900}"
judge "$OUT/nca_report.json" 'r["loss_last100"] < 0.6*r["loss_first100"] and r["grown_mse"] < 0.3*r["empty_canvas_mse"] and r["recovered_mse"] < r["damaged_mse"] and r["after_500_steps_mse"] < 0.4*r["empty_canvas_mse"]' "nca"

echo "== 6. TensorFlow.js CPPN (Node, CPU backend) vs numpy, same weights"
if command -v node >/dev/null && { [ -d "$HERE/scripts/node_modules/@tensorflow/tfjs" ] || (cd "$HERE/scripts" && npm install --no-audit --no-fund >/dev/null 2>&1); }; then
  TFJS_FROM="$HERE/scripts/package.json" node "$EX/test_cppn_tfjs.mjs" "$OUT/cppn_weights.json" "$WORK/tf.json" 2>/dev/null | grep tfjs
  python3 - "$EX" "$OUT/cppn_weights.json" "$WORK/tf.json" <<'EOF'
import json, sys
import numpy as np
sys.path.insert(0, sys.argv[1]); import cppn
j = json.load(open(sys.argv[2])); t = np.array(json.load(open(sys.argv[3]))["data"]).reshape(64, 64, 3)
ref = cppn.cppn(*cppn.coords(64, 64), np.array(j["z"]), ([np.array(w) for w in j["W"]], [np.array(b) for b in j["b"]]))
d = float(np.abs(ref - t).max()); print(f"  tfjs vs numpy max abs diff {d:.2e} (float32 vs float64): {'PASS' if d < 1e-4 else 'FAIL'}")
sys.exit(0 if d < 1e-4 else 1)
EOF
else
  echo "  SKIPPED: node/npm or @tensorflow/tfjs unavailable"
fi

echo "== 7. syntax of browser / code-only examples (not executed: no browser, GPU, server or weights here)"
node --check "$EX/ml5-regression-sketch.js" && node --check "$EX/cppn_tf.js" && echo "  ml5 sketch + cppn_tf.js: syntax OK"
python3 - "$EX/cppn-tfjs.html" "$WORK/inline.mjs" <<'EOF'
import re, sys
open(sys.argv[2], "w").write(re.search(r'<script type="module">(.*?)</script>', open(sys.argv[1]).read(), re.S).group(1))
EOF
node --check "$WORK/inline.mjs" && echo "  cppn-tfjs.html inline module: syntax OK"
python3 -c "import ast,sys; [ast.parse(open(f).read(), f) for f in sys.argv[1:]]; print('  diffusers_img2img_loop.py, comfyui_submit.py: parse OK')" \
  "$EX/diffusers_img2img_loop.py" "$EX/comfyui_submit.py"
if ! grep -nE "(sk-|key_|api_key *= *['\"][A-Za-z0-9])" "$EX"/*.py "$EX"/*.js "$EX"/*.html >/dev/null; then echo "  no hard-coded API keys: PASS"; else echo "  hard-coded key found: FAIL"; exit 1; fi
echo "  SKIPPED: live ml5 / TF.js-in-browser / Teachable Machine / Tesseract.js / diffusers / ComfyUI / Runway runs"
if [ "${API_CHECK:-0}" = "1" ]; then
  mkdir -p "$WORK/ml5" && (cd "$WORK/ml5" && npm pack ml5@1.5.1 --silent >/dev/null && tar xzf ./*.tgz)
  for pat in "neuralNetwork = (inputsOrOptions" "normalizeData() {" "addData(xInputs, yInputs, options = null) {" \
             "predict(_input, _cb) {" "train(optionsOrCallback, optionsOrWhileTraining, callback) {" "callback(result);"; do
    grep -qF "$pat" "$WORK/ml5/package/dist/ml5.js" && echo "  ok ml5@1.5.1: $pat" || { echo "  MISSING ml5: $pat"; exit 1; }
  done
else
  echo "  SKIPPED: ml5 API-name check (set API_CHECK=1; downloads ml5@1.5.1 with npm pack)"
fi

echo "== 8. Tesseract.js OCR in Node (offline model from npm): truth poster, flat-field, rotation retry"
if command -v node >/dev/null && command -v npm >/dev/null; then
  bash "$EX/ocr/run_ocr.sh" "$OUT"
else
  echo "  SKIPPED: node/npm unavailable"
fi

echo "== 9. blank-image check"
python3 "$ROOT/scripts/check_image.py" "$OUT"/*.png
echo "verify: ALL PASSED -> $OUT"
