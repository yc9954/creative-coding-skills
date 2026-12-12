#!/usr/bin/env bash
# Encodes the p5js orbit-loop frames (rendered by skills/p5js/scripts/verify.sh, or rendered here if
# missing) to mp4/webm/gif/prores, checks each file with ffprobe, and checks loop seamlessness.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="$ROOT/gallery/export-and-delivery"; mkdir -p "$OUT"
command -v ffmpeg >/dev/null || { echo "need ffmpeg"; exit 1; }
SEQ=/tmp/cc_export_seq; rm -rf "$SEQ"; mkdir -p "$SEQ"
P5="$ROOT/skills/p5js/scripts"
if [ -d "$P5/node_modules" ]; then
  node "$P5/render.mjs" "$ROOT/skills/p5js/examples/orbit-loop.js" --out "$SEQ/frame_%04d.png" --frames 120 --every 1 --seed 5 >/dev/null
else
  echo "(p5js deps missing, using a synthetic loop)"
  python3 - "$SEQ" <<'PY'
import sys, numpy as np; from PIL import Image
n=60
for i in range(n):
    t=i/n; y,x=np.mgrid[0:240,0:320]
    v=127+127*np.sin(x/20+2*np.pi*t)*np.cos(y/25-2*np.pi*t)
    Image.fromarray(v.astype(np.uint8)).save(f'{sys.argv[1]}/frame_{i:04d}.png')
PY
fi
N=$(ls "$SEQ"/*.png | wc -l); echo "frames: $N"
python3 "$HERE/scripts/loopcheck.py" "$SEQ"
bash "$HERE/scripts/frames2video.sh" "$SEQ" "$OUT/loop" 30 mp4,webm,gif,prores
for f in loop.mp4 loop.webm loop.gif loop.mov; do
  info=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=codec_name,width,height,nb_read_frames -of csv=p=0 "$OUT/$f")
  echo "$f: $info"
  frames=${info##*,}; [ "$frames" -ge 10 ] || { echo "too few frames in $f"; exit 1; }
done
# a broken loop must be detected: drop the 2nd half
BROKEN=/tmp/cc_export_broken; rm -rf "$BROKEN"; mkdir -p "$BROKEN"
ls "$SEQ"/*.png | head -n $((N / 2)) | xargs -I{} cp {} "$BROKEN/"
if python3 "$HERE/scripts/loopcheck.py" "$BROKEN" >/dev/null; then echo "loopcheck failed to flag a cut loop"; exit 1; else echo "loopcheck flags a cut loop: OK"; fi
python3 "$HERE/scripts/print_size.py" --size-mm 297x420 --dpi 300 | tee /tmp/cc_print.txt
grep -q "3508 x 4961" /tmp/cc_print.txt
ffmpeg -y -loglevel error -i "$OUT/loop.mp4" -vf "select=eq(n\,0)" -frames:v 1 "$OUT/loop_first_frame.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/loop_first_frame.png"
echo "verify: ALL PASSED"
