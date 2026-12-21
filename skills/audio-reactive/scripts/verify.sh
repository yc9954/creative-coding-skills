#!/usr/bin/env bash
# Verify the audio-reactive skill headlessly. Usage: scripts/verify.sh <outdir>
# Needs: python3 + numpy + Pillow, node >= 18, ffmpeg/ffprobe.  No browser, no microphone.
# Writes: features.csv, report.json, timeline.png, montage.png, audio_reactive.mp4, mp4_frame.png
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1   # keep the skill folder clean
OUT=${1:-"$(cd "$(dirname "$0")/../../.." && pwd)/gallery/audio-reactive"}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
HERE=$(cd "$(dirname "$0")/.." && pwd); EX="$HERE/examples"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT

echo "== 1. synthesise test track with known kicks"
python3 "$EX/make_test_wav.py" "$WORK/test.wav" "$WORK/truth.json" --bpm 120 --bars 8 --seed 7
cp "$WORK/truth.json" "$OUT/truth.json"

echo "== 2. offline features @30fps + onset scoring (features.py)"
python3 "$EX/features.py" "$WORK/test.wav" "$OUT/features.csv" --fps 30 --truth "$WORK/truth.json" --report "$OUT/report.json"
python3 - "$OUT/report.json" <<'EOF'
import json, sys
r = json.load(open(sys.argv[1]))
ok = r["precision"] >= 0.9 and r["recall"] >= 0.9 and abs(r["bpm_estimate"] - r["bpm_truth"]) / r["bpm_truth"] < 0.02
print(f"onsets: precision={r['precision']:.3f} recall={r['recall']:.3f} f1={r['f1']:.3f} "
      f"({r['hits']}/{r['truth']} kicks, {r['detected']} detected, mean offset {r['mean_offset_ms']:.1f} ms); "
      f"bpm {r['bpm_estimate']} vs {r['bpm_truth']} -> {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
EOF

echo "== 2b. generalisation: other seeds / tempos (scores only)"
for cfg in "1 113" "2 126" "3 139"; do
  set -- $cfg
  python3 "$EX/make_test_wav.py" "$WORK/g.wav" "$WORK/g.json" --seed "$1" --bpm "$2" >/dev/null
  python3 "$EX/features.py" "$WORK/g.wav" "$WORK/g.csv" --truth "$WORK/g.json" --report "$WORK/g_rep.json" >/dev/null
  python3 - "$WORK/g_rep.json" <<'EOF'
import json, sys
r = json.load(open(sys.argv[1])); ok = r["f1"] >= 0.9 and abs(r["bpm_estimate"] - r["bpm_truth"]) / r["bpm_truth"] < 0.02
print(f"  bpm {r['bpm_truth']:.0f}: P={r['precision']:.3f} R={r['recall']:.3f} est {r['bpm_estimate']} -> {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
EOF
done

echo "== 2c. flux band experiment (why the kick band is 70-160 Hz)"
python3 "$EX/flux_band_experiment.py" "$WORK/test.wav" "$WORK/truth.json" | tee "$OUT/flux_band_experiment.txt"

echo "== 3. render frames from features + montage + timeline"
python3 "$EX/render_from_features.py" "$OUT/features.csv" "$WORK/frames" --size 640x360 \
  --montage "$OUT/montage.png" --timeline "$OUT/timeline.png" --truth "$WORK/truth.json"

echo "== 4. mux frames + audio -> MP4"
ffmpeg -loglevel error -y -framerate 30 -i "$WORK/frames/f_%05d.png" -i "$WORK/test.wav" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$OUT/audio_reactive.mp4"
ffprobe -v error -show_entries stream=codec_type,codec_name:format=duration -of compact "$OUT/audio_reactive.mp4"
nstreams=$(ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "$OUT/audio_reactive.mp4" | sort -u | tr '\n' ' ')
[ "$nstreams" = "audio video " ] || { echo "FAIL: expected audio+video streams, got '$nstreams'"; exit 1; }
ffmpeg -loglevel error -y -ss 4.5 -i "$OUT/audio_reactive.mp4" -frames:v 1 "$OUT/mp4_frame.png"

echo "== 5. analysis.js in Node: truth scoring, parity with features.py, simulated Uint8 analyser path"
node "$EX/test_analysis_node.mjs" "$WORK/test.wav" "$WORK/truth.json" "$OUT/features.csv"

echo "== 6. syntax check of browser code (not executed: no browser here)"
node --check "$EX/p5sound-sketch.js"
python3 - "$EX/browser-visualizer.html" "$WORK/inline.mjs" <<'EOF'
import re, sys
src = open(sys.argv[1]).read()
m = re.search(r'<script type="module">(.*?)</script>', src, re.S)
open(sys.argv[2], "w").write(m.group(1))
EOF
node --check "$WORK/inline.mjs" && echo "browser-visualizer.html inline module: syntax OK"

echo "== 7. blank-image check (grayscale stddev >= 3)"
python3 - "$OUT"/timeline.png "$OUT"/montage.png "$OUT"/mp4_frame.png <<'EOF'
import sys
from PIL import Image, ImageStat
bad = 0
for p in sys.argv[1:]:
    im = Image.open(p); sd = ImageStat.Stat(im.convert("L")).stddev[0]
    print(f"{'OK   ' if sd >= 3 else 'BLANK'} {p} {im.size[0]}x{im.size[1]} stddev={sd:.1f}"); bad += sd < 3
sys.exit(1 if bad else 0)
EOF
echo "== 8. pitch tracking (YIN): difference identity, d' dips, interpolation accuracy, gross error by step and SNR, missing fundamental, voicing, melody at 30 fps, CSV, WAV"
python3 "$EX/pitch_yin.py" --out "$OUT/pitch_yin.png"
echo "== 9. harmony: FMP pitch bands, chroma per pitch class, Krumhansl-Schmuckler worked example, profile neighbours, key of 72 songs, chords per frame, fifths-wheel colour, CSV, WAV"
python3 "$EX/chroma_key.py" --out "$OUT/chroma_key.png"
echo "== 10. pYIN: threshold priors, candidate probabilities, Viterbi vs brute force, clean and noisy melody vs YIN, voicing switches, prior in noise, octave leap, speed"
python3 "$EX/pitch_pyin.py" --out "$OUT/pitch_pyin.png"
echo "ALL CHECKS PASSED -> $OUT"
