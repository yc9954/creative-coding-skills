#!/usr/bin/env bash
# Runs every web-2d-and-cad example headless in Node. Each example asserts its own check (boolean
# areas, DXF entities, finger-joint mating, Hilbert segment count, seeded determinism, ...); then:
#   - STL: watertight/manifold + volume via stl_tool.py (lantern: closure test, CSG T-junctions)
#   - DXF: entity counts re-parsed independently; SVG: well-formed XML + drawable element counts
#   - every PNG through <repo>/scripts/check_image.py
# examples/browser/*.html (Pixi, Pts, Fabric) need a browser: only their inline JS is syntax-checked.
# Usage: bash scripts/verify.sh [outdir]      (default: <repo>/gallery/web-2d-and-cad)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/gallery/web-2d-and-cad}"; mkdir -p "$OUT"
python3 -c 'import numpy, PIL, cairosvg' 2>/dev/null || { echo "need: pip install numpy pillow cairosvg"; exit 1; }
[ -d "$HERE/scripts/node_modules/makerjs" ] || (cd "$HERE/scripts" && npm install --no-audit --no-fund >/dev/null)
S="$HERE/scripts"; BG='#f6f3ec'
cd "$HERE/examples"

echo "== makerjs_panel";      node makerjs_panel.cjs --out "$OUT/makerjs_panel"
echo "== makerjs_finger_box"; node makerjs_finger_box.cjs --out "$OUT/makerjs_finger_box"
echo "== paper_boolean";      node paper_boolean.cjs --out "$OUT/paper_boolean.svg"
echo "== rough_sketch";       node rough_sketch.cjs --out "$OUT/rough_sketch.svg"
echo "== turtle_hilbert";     node turtle_hilbert.cjs --out "$OUT/turtle_hilbert.svg"
for f in makerjs_panel makerjs_finger_box paper_boolean rough_sketch turtle_hilbert; do
  python3 "$S/svg2png.py" "$OUT/$f.svg" "$OUT/$f.png" 1000 "$BG"
done
echo "== zdog_scene";   node zdog_scene.cjs --out "$OUT/zdog_scene.png"
echo "== two_scene";    node two_scene.cjs --out "$OUT/two_scene.png"
echo "== tixy";         node tixy.cjs --out "$OUT/tixy.png"
echo "== canvas_sketch_shim (canvas_sketch_poster.js)"; node canvas_sketch_shim.cjs --out "$OUT/canvas_sketch_poster.png" --ppi 100
echo "== fragment_shim (fragment_sketch.js: lifecycle, props, seamless loop)"
node fragment_shim.mjs fragment_sketch.js --selftest
node fragment_shim.mjs fragment_sketch.js --out "$OUT/fragment_sketch.png" --frames 4 --size 300
echo "== joy_turtle (JOY.JS-style action lists: validate, preview, URL round trip)"
node joy_turtle.cjs --selftest
node joy_turtle.cjs --out "$OUT/joy_turtle.png" --size 300

echo "== jscad_twist_vase (strict watertight)"
node jscad_twist_vase.cjs --out "$OUT/jscad_twist_vase.stl"
python3 "$S/stl_tool.py" "$OUT/jscad_twist_vase.stl" --png "$OUT/jscad_twist_vase.png" --elev 20 \
  --expect-volume 155146.9732 --tol 1e-5
echo "== jscad_lantern (CSG: closure test, T-junctions allowed)"
LSTL=/tmp/cc_web2d_lantern.stl                      # 3.6 MB ASCII: kept out of the gallery
VOL=$(node jscad_lantern.cjs --out "$LSTL" | tee /dev/stderr | awk '/measureVolume/{print $3}')
python3 "$S/stl_tool.py" "$LSTL" --png "$OUT/jscad_lantern.png" --allow-tjunctions \
  --expect-volume "$VOL" --tol 1e-4

echo "== DXF / SVG structure (independent re-parse)"
python3 - "$OUT" <<'PY'
import sys, collections, xml.etree.ElementTree as ET
out = sys.argv[1]
def dxf_entities(p):
    lines = [l.strip() for l in open(p)]
    pairs = list(zip(lines[0::2], lines[1::2]))
    sec, ents = None, collections.Counter()
    for i, (code, val) in enumerate(pairs):
        if code == '2' and i and pairs[i - 1] == ('0', 'SECTION'): sec = val
        elif code == '0' and sec == 'ENTITIES' and val not in ('ENDSEC', 'SECTION', 'EOF'): ents[val] += 1
    return dict(ents)
expect = {'makerjs_panel': {'LINE': 76, 'ARC': 6, 'CIRCLE': 6}, 'makerjs_finger_box': {'LINE': 408, 'ARC': 216}}
for name, want in expect.items():
    got = dxf_entities(f'{out}/{name}.dxf'); print(f'  {name}.dxf entities {got}'); assert got == want, want
want_svg = {'paper_boolean': 13, 'rough_sketch': 188, 'turtle_hilbert': 16}
for name, n in want_svg.items():
    root = ET.parse(f'{out}/{name}.svg').getroot()
    k = sum(1 for e in root.iter() if e.tag.split('}')[-1] in ('path', 'polyline', 'circle'))
    print(f'  {name}.svg drawable elements {k} (expected {n})'); assert k == n
PY

echo "== browser examples: inline JS syntax (not executed - no browser)"
for f in browser/*.html; do
  python3 -c "import re,sys; s=open(sys.argv[1]).read(); open(sys.argv[2],'w').write('\n'.join(re.findall(r'<script(?: type=\"module\")?>(.*?)</script>', s, re.S)))" "$f" /tmp/cc_web2d_chk.mjs
  node --check /tmp/cc_web2d_chk.mjs && echo "  $f: syntax ok"
done

echo "== determinism (re-render -> identical bytes/pixels)"
node rough_sketch.cjs --out /tmp/cc_web2d_det.svg >/dev/null && cmp /tmp/cc_web2d_det.svg "$OUT/rough_sketch.svg" && echo "  rough_sketch.svg identical"
node tixy.cjs --out /tmp/cc_web2d_det.png >/dev/null && cmp /tmp/cc_web2d_det.png "$OUT/tixy.png" && echo "  tixy.png identical"
node jscad_lantern.cjs --out /tmp/cc_web2d_det.stl >/dev/null && cmp /tmp/cc_web2d_det.stl "$LSTL" && echo "  jscad_lantern.stl identical"

echo "== image checks"
python3 "$ROOT/scripts/check_image.py" "$OUT"/*.png
echo "verify: ALL PASSED"
