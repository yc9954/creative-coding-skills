#!/usr/bin/env bash
# Re-render every p5.js example headlessly and fail on errors or blank images.
# Usage: bash scripts/verify.sh [outdir]      (default: ../../gallery/p5js relative to this skill)
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:-$here/../../gallery/p5js}"; mkdir -p "$out"
[ -d "$here/scripts/node_modules/gl" ] || (cd "$here/scripts" && npm install --no-audit --no-fund >/dev/null)
fail=0
for f in "$here"/examples/*.js "$here"/templates/sketch.js; do
  name=$(basename "$f" .js)
  if ! node "$here/scripts/render.mjs" "$f" --out "$out/$name.png" --seed 7; then echo "FAIL $name"; fail=1; fi
done
# one animated example as a short sequence (proves frameCount-driven frames differ)
node "$here/scripts/render.mjs" "$here/examples/orbit-loop.js" --frames 30 --every 10 --out "$out/seq/orbit_%04d.png" --seed 7 || fail=1
python3 - "$out" <<'PY' || fail=1
import sys, glob
from PIL import Image, ImageStat, ImageChops
out = sys.argv[1]; bad = 0
files = sorted(glob.glob(out + '/*.png')) + sorted(glob.glob(out + '/seq/*.png'))
for p in files:
    sd = ImageStat.Stat(Image.open(p).convert('L')).stddev[0]
    print(f"{'OK  ' if sd >= 3 else 'BLANK'} {p.split('/')[-1]} stddev={sd:.1f}"); bad += sd < 3
seq = sorted(glob.glob(out + '/seq/*.png'))
if len(seq) >= 2:
    d = ImageChops.difference(Image.open(seq[0]).convert('RGB'), Image.open(seq[1]).convert('RGB')).getbbox()
    print('animation frames differ:', d is not None); bad += d is None
sys.exit(1 if bad else 0)
PY
# determinism: the same seed must give byte-identical pixels
node "$here/scripts/render.mjs" "$here/examples/flow-field.js" --out /tmp/cc_p5_det_a.png --seed 3 >/dev/null
node "$here/scripts/render.mjs" "$here/examples/flow-field.js" --out /tmp/cc_p5_det_b.png --seed 3 >/dev/null
python3 -c "
from PIL import Image, ImageChops; import sys
same = ImageChops.difference(Image.open('/tmp/cc_p5_det_a.png'), Image.open('/tmp/cc_p5_det_b.png')).getbbox() is None
print('same seed -> identical image:', same); sys.exit(0 if same else 1)" || fail=1
# WEBGL mode: headless-gl (WebGL 1) under xvfb, pixel checks + the WEBGL examples + a short sequence
echo "== WEBGL mode (render-webgl.mjs, headless-gl WebGL 1 under xvfb)"
python3 "$here/scripts/check_webgl.py" || fail=1
for f in "$here"/examples/webgl/*.js; do
  name=$(basename "$f" .js)
  node "$here/scripts/render-webgl.mjs" "$f" --out "$out/webgl-$name.png" --seed 7 || { echo "FAIL webgl $name"; fail=1; }
done
seqd=$(mktemp -d)
node "$here/scripts/render-webgl.mjs" "$here/examples/webgl/lit-forms.js" --frames 30 --every 10 --out "$seqd/lit_%04d.png" --seed 7 || fail=1
python3 - "$out" "$seqd" <<'PY' || fail=1
import sys, glob
from PIL import Image, ImageStat, ImageChops
out, seqd = sys.argv[1:3]; bad = 0
for p in sorted(glob.glob(out + '/webgl-*.png')):
    sd = ImageStat.Stat(Image.open(p).convert('L')).stddev[0]
    print(f"{'OK  ' if sd >= 3 else 'BLANK'} {p.split('/')[-1]} stddev={sd:.1f}"); bad += sd < 3
seq = sorted(glob.glob(seqd + '/*.png'))
diff = len(seq) == 3 and all(ImageChops.difference(Image.open(a).convert('RGB'), Image.open(b).convert('RGB')).getbbox() for a, b in zip(seq, seq[1:]))
print('WEBGL animation frames 10/20/30 differ:', diff); bad += not diff
sys.exit(1 if bad else 0)
PY
rm -rf "$seqd"
[ $fail -eq 0 ] && echo "verify: ALL PASSED" || { echo "verify: FAILED"; exit 1; }
