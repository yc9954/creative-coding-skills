#!/usr/bin/env bash
# Runs every skill's checks and prints a summary table; builds gallery/contact-sheet.png.
# Usage: bash scripts/verify-all.sh [skill ...]   (default: all)
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
LOG="$ROOT/gallery/verify-logs"; mkdir -p "$LOG"
skills=("$@"); [ ${#skills[@]} -eq 0 ] && skills=($(ls skills))
declare -A RES
for s in "${skills[@]}"; do
  for cand in "skills/$s/scripts/verify.sh" "skills/$s/scripts/check_examples.sh"; do
    [ -f "$cand" ] && break
  done
  if [ ! -f "$cand" ]; then RES[$s]="no checks (docs only)"; continue; fi
  printf '%-24s ... ' "$s"
  if bash "$cand" >"$LOG/$s.log" 2>&1; then
    if grep -q "SKIPPED" "$LOG/$s.log"; then RES[$s]="PASS (some parts skipped, see log)"; else RES[$s]="PASS"; fi
  else RES[$s]="FAIL (gallery/verify-logs/$s.log)"; fi
  echo "${RES[$s]}"
done
echo; echo "| skill | result |"; echo "|---|---|"
for s in "${skills[@]}"; do echo "| $s | ${RES[$s]} |"; done
python3 - "$ROOT" <<'PY'
import sys, glob, os
from PIL import Image, ImageDraw
root = sys.argv[1]; files = []
for d in sorted(glob.glob(os.path.join(root, 'gallery', '*'))):
    if not os.path.isdir(d) or d.endswith('verify-logs'): continue
    files += sorted(f for f in glob.glob(os.path.join(d, '*.png')))[:6]
if not files: sys.exit()
T, cols = 220, 8; rows = (len(files) + cols - 1) // cols
sheet = Image.new('RGB', (cols * T, rows * (T + 16)), (16, 16, 16)); dr = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    im = Image.open(f).convert('RGB'); im.thumbnail((T, T))
    x, y = (i % cols) * T, (i // cols) * (T + 16)
    sheet.paste(im, (x + (T - im.width) // 2, y + (T - im.height) // 2))
    dr.text((x + 3, y + T + 2), os.path.relpath(f, os.path.join(root, 'gallery'))[:34], fill=(200, 200, 200))
sheet.save(os.path.join(root, 'gallery', 'contact-sheet.png')); print(f'contact sheet: {len(files)} images')
PY
