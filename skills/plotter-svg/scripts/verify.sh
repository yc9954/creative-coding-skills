#!/usr/bin/env bash
# Run every plotter example, render SVG -> PNG with cairosvg, fail on errors or blank renders,
# and print draw length / pen-up travel before and after optimisation.
# Usage: scripts/verify.sh [outdir]      (default: ../../gallery/plotter-svg relative to the skill)
# Needs: python3, numpy, cairosvg (render check only; the library itself needs just numpy).
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$HERE/../../gallery/plotter-svg}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
FAIL=0

echo "== library self-test"
python3 "$HERE/scripts/selftest.py" || FAIL=1

JOBS=(
  "flow_lines|flow_lines.py --seed 7"
  "hatched_sphere|hatched_sphere.py --seed 3"
  "truchet_arcs|truchet_arcs.py --seed 5"
  "offset_rings|offset_rings.py --seed 11"
  "ridgelines|ridgelines.py --seed 2"
  "geometric_grid|geometric_grid.py --seed 4"
  "tsp_art|tsp_art.py --seed 1"
  "hidden_lines_3d|hidden_lines_3d.py --seed 2"
  "rutt_etra|image_lines.py --mode rutt"
  "squiggle_spiral|image_lines.py --mode spiral"
  "jigsaw|jigsaw.py --seed 3"
  "kirigami|kirigami.py"
  "embroidery|embroidery_dst.py"
)

printf '\n%-16s %6s %7s %10s %12s %12s %7s %s\n' example time paths draw_mm penup_before penup_after saved result
for job in "${JOBS[@]}"; do
  name="${job%%|*}"; cmd="${job#*|}"
  svg="$OUT/$name.svg"; png="$OUT/$name.png"
  t0=$(date +%s.%N)
  json=$(cd "$HERE/examples" && python3 $cmd --out "$svg" 2>"$OUT/.$name.err" | tail -n 1)
  rc=$?
  t1=$(date +%s.%N)
  secs=$(python3 -c "print(f'{$t1-$t0:.1f}s')")
  if [ $rc -ne 0 ] || [ ! -s "$svg" ]; then
    printf '%-16s %6s  FAIL (exit %s)\n' "$name" "$secs" "$rc"; cat "$OUT/.$name.err"; FAIL=1; continue
  fi
  rm -f "$OUT/.$name.err"
  row=$(python3 - "$svg" "$png" "$json" <<'PY'
import json, sys
import cairosvg
from PIL import Image, ImageStat
svg, png, js = sys.argv[1:4]
cairosvg.svg2png(url=svg, write_to=png, output_width=1200, background_color="white")
sd = ImageStat.Stat(Image.open(png).convert("L")).stddev[0]
r = json.loads(js)
b, a = r["before"], r["after"]
ok = sd >= 3 and a["penup_mm"] <= b["penup_mm"] and abs(a["draw_mm"] - b["draw_mm"]) / max(b["draw_mm"], 1) < 0.1
print(f'{a["paths"]:7d} {a["draw_mm"]:10.0f} {b["penup_mm"]:12.0f} {a["penup_mm"]:12.0f} {r["penup_saved_pct"]:6.1f}% '
      f'{"PASS" if ok else "FAIL"} (stddev {sd:.1f})')
PY
)
  [ $? -ne 0 ] && { row="FAIL (render/check error)"; FAIL=1; }
  case "$row" in *FAIL*) FAIL=1;; esac
  printf '%-16s %6s %s\n' "$name" "$secs" "$row"
done

echo
echo "== TSP art self-test: Lloyd stippling, jump-flood Voronoi, tone, spacing, tour, 2-opt, crossings, small-instance optimum, B-spline, SVG (examples/tsp_art.py --selftest)"
(cd "$HERE/examples" && python3 tsp_art.py --selftest) || FAIL=1
echo "== image to lines self-test: Rutt-Etra lift, horizon vs brute force, cut ends, crossings, spiral spacing, arc length, tone calibration, one path (examples/image_lines.py --selftest)"
(cd "$HERE/examples" && python3 image_lines.py --selftest) || FAIL=1

echo
echo "== 3D hidden lines self-test: ray/triangle, sphere vs analytic, floor behind sphere, eps, depth buffer vs ray casting, SVG (examples/hidden_lines_3d.py --selftest)"
(cd "$HERE/examples" && python3 hidden_lines_3d.py --selftest) || FAIL=1

echo "== jigsaw self-test: tab curves, interlock margin, corner clearance, tiling, simple outlines, shared edges, one tab per edge, unique pieces, cut lines (examples/jigsaw.py --selftest)"
(cd "$HERE/examples" && python3 jigsaw.py --selftest) || FAIL=1

echo "== kirigami self-test: hinge count, one piece, cuts stop at hinges, mechanism closure, Grima cell size, Poisson -1, area x2, no overlap, co-rotation control, SVG (examples/kirigami.py --selftest)"
(cd "$HERE/examples" && python3 kirigami.py --selftest) || FAIL=1

echo "== embroidery DST self-test: ternary round trip, bit table, header, file decode, step limits, tatami, satin, stops, thread, preview (examples/embroidery_dst.py --selftest)"
(cd "$HERE/examples" && python3 embroidery_dst.py --selftest) || FAIL=1

if [ $FAIL -ne 0 ]; then echo "verify: FAILED"; exit 1; fi
echo "verify: ALL PASSED -> $OUT"
