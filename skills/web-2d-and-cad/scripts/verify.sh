#!/usr/bin/env bash
# Runs every web-2d-and-cad example headless in Node. Each example asserts its own check (boolean
# areas, DXF entities, finger-joint mating, Hilbert segment count, seeded determinism, ...); then:
#   - STL: watertight/manifold + volume via stl_tool.py (lantern: closure test, CSG T-junctions)
#   - DXF: entity counts re-parsed independently; SVG: well-formed XML + drawable element counts
#   - every PNG through <repo>/scripts/check_image.py
#   - thi.ng/umbrella poster: closed-form area checks of the @thi.ng/geom calls, seeded determinism
#   - thi.ng dithering (FS/Atkinson/Bayer vs own reference, flat-field tone) and AxiDraw commands on MOCK_SERIAL
#   - F3-style SDF modeller: self-test (sphere/torus/CSG volumes and Euler numbers, a broken mesher as control),
#     vessel STL re-checked by stl_tool.py, OBJ material groups, preview determinism, --watch live reload
#   - Fabric.js 7 via fabric/node: pixels, rotated bbox closed form, mouse-event drag on the interactive Canvas
#     (+ empty-drag control), group scaling, toJSON/loadFromJSON pixel-identical, toSVG vs own render, Grayscale filter
#   - PixiJS 8 via @pixi/node under xvfb-run (headless-gl, WebGL 1): fill/alpha/'add' pixels, ParticleContainer tint grid,
#     static props only after update(), extract crop to bounds, poster twice identical (skipped without xvfb-run)
#   - sketch.js (soulwire) unchanged in jsdom + node-canvas with a manual rAF queue and fake clock: context, lifecycle,
#     autoclear (+ control), interval, mouse/touch as one standard, keys, autopause, globals, seeded poster twice
# examples/browser/*.html (Pixi, Pts, Fabric) need a browser: only their inline JS is syntax-checked.
# Usage: bash scripts/verify.sh [outdir]      (default: <repo>/gallery/web-2d-and-cad)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/gallery/web-2d-and-cad}"; mkdir -p "$OUT"
python3 -c 'import numpy, PIL, cairosvg' 2>/dev/null || { echo "need: pip install numpy pillow cairosvg"; exit 1; }
[ -d "$HERE/scripts/node_modules/makerjs" ] && [ -d "$HERE/scripts/node_modules/@thi.ng/geom" ] && [ -d "$HERE/scripts/node_modules/@thi.ng/geom-axidraw" ] && [ -d "$HERE/scripts/node_modules/@pixi/node" ] || (cd "$HERE/scripts" && npm install --no-audit --no-fund >/dev/null)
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
echo "== thing_geom_poster (thi.ng/umbrella: @thi.ng/geom + @thi.ng/random, areas checked in-script)"
node thing_geom_poster.mjs --out "$OUT/thing_geom_poster.svg"
python3 "$S/svg2png.py" "$OUT/thing_geom_poster.svg" "$OUT/thing_geom_poster.png" 900 "$BG"
node thing_geom_poster.mjs --out /tmp/cc_web2d_tg.svg >/dev/null && cmp /tmp/cc_web2d_tg.svg "$OUT/thing_geom_poster.svg" && echo "  same seed: identical SVG"
node thing_geom_poster.mjs --out /tmp/cc_web2d_tg.svg --seed 8 >/dev/null && ! cmp -s /tmp/cc_web2d_tg.svg "$OUT/thing_geom_poster.svg" && echo "  other seed: different SVG"
echo "== thing_dither_plot (@thi.ng/pixel-dither vs own reference, flat-field tone; @thi.ng/axidraw on MOCK_SERIAL)"
node thing_dither_plot.mjs --out "$OUT/thing_dither_plot.png"
node thing_dither_plot.mjs --out /tmp/cc_web2d_tdp.png >/dev/null && cmp /tmp/cc_web2d_tdp.png "$OUT/thing_dither_plot.png" && echo "  re-run: identical PNG"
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

echo "== fabric_poster_editor (Fabric.js 7 in Node: fabric/node = jsdom + node-canvas)"
node fabric_poster_editor.mjs --out "$OUT/fabric_poster_editor.png"
echo "== sketchjs_jsdom (sketch.js 1.1.3 in jsdom + node-canvas)"
node sketchjs_jsdom.mjs --out "$OUT/sketchjs_particles.png"
echo "== pixi_node_particles (PixiJS 8 via @pixi/node: headless-gl WebGL 1 + node-canvas, needs an X server)"
if command -v xvfb-run >/dev/null; then
  xvfb-run -a -s "-screen 0 1024x768x24" node pixi_node_particles.mjs --out "$OUT/pixi_node_particles.png"
else echo "  SKIP: xvfb-run not installed (apt install xvfb); headless-gl gets no context without X"; fi
echo "== browser examples: inline JS syntax (not executed - no browser)"
for f in browser/*.html; do
  python3 -c "import re,sys; s=open(sys.argv[1]).read(); open(sys.argv[2],'w').write('\n'.join(re.findall(r'<script(?: type=\"module\")?>(.*?)</script>', s, re.S)))" "$f" /tmp/cc_web2d_chk.mjs
  node --check /tmp/cc_web2d_chk.mjs && echo "  $f: syntax ok"
done

echo "== determinism (re-render -> identical bytes/pixels)"
node rough_sketch.cjs --out /tmp/cc_web2d_det.svg >/dev/null && cmp /tmp/cc_web2d_det.svg "$OUT/rough_sketch.svg" && echo "  rough_sketch.svg identical"
node tixy.cjs --out /tmp/cc_web2d_det.png >/dev/null && cmp /tmp/cc_web2d_det.png "$OUT/tixy.png" && echo "  tixy.png identical"
node jscad_lantern.cjs --out /tmp/cc_web2d_det.stl >/dev/null && cmp /tmp/cc_web2d_det.stl "$LSTL" && echo "  jscad_lantern.stl identical"

echo "== F3-style SDF modeller (examples/f3_sdf: self-test, vessel scene -> preview + STL/OBJ, live reload)"
F3D="$(mktemp -d)"; F3="$HERE/examples/f3_sdf"
python3 "$F3/f3.py" --selftest
python3 "$F3/f3.py" "$F3/vessel.f3.py" --png "$F3D/vessel.png" --stl "$F3D/vessel.stl" --obj "$F3D/vessel.obj" --res 80 | tee "$F3D/f3.log"
python3 "$S/stl_tool.py" "$F3D/vessel.stl" --png "$F3D/vessel_mesh.png" | tee "$F3D/stl.log"
grep -q 'watertight manifold: True' "$F3D/stl.log"
python3 - "$F3D" <<'PY2'
import re, sys
d = sys.argv[1]
mine = float(re.search(r"'volume': ([0-9.]+)", open(f'{d}/f3.log').read()).group(1))
theirs = float(re.search(r'volume ([0-9.]+)', open(f'{d}/stl.log').read()).group(1))
print(f'  volume f3 {mine:.4f} vs stl_tool {theirs:.4f}'); assert abs(mine - theirs) < 1e-3
obj = open(f'{d}/vessel.obj').read()
groups = re.findall(r'^usemtl (\w+)', obj, re.M); faces = len(re.findall(r'^f ', obj, re.M))
stl_faces = open(f'{d}/vessel.stl').read().count('facet normal')
print(f'  OBJ: {len(groups)} material groups {groups}, {faces} faces (STL {stl_faces})'); assert len(groups) == 3 and faces == stl_faces
from PIL import Image
a = Image.open(f'{d}/vessel.png').convert('RGB'); b = Image.open(f'{d}/vessel_mesh.png').convert('RGB').resize(a.size)
sheet = Image.new('RGB', (a.width * 2 + 8, a.height), (255, 255, 255)); sheet.paste(a, (0, 0)); sheet.paste(b, (a.width + 8, 0))
sheet.save(sys.argv[1] + '/sheet.png')
PY2
cp "$F3D/sheet.png" "$OUT/f3_vessel.png"
python3 "$F3/f3.py" "$F3/vessel.f3.py" --png "$F3D/vessel2.png" >/dev/null && cmp -s "$F3D/vessel.png" "$F3D/vessel2.png" && echo "  preview re-renders byte-identically"
cp "$F3/vessel.f3.py" "$F3D/live.f3.py"
(timeout 60 python3 "$F3/f3.py" "$F3D/live.f3.py" --watch --png "$F3D/live.png" > "$F3D/live.log" 2>&1 &)
for i in $(seq 100); do grep -q "morph" "$F3D/live.log" 2>/dev/null && break; sleep 0.2; done
cp "$F3D/live.png" "$F3D/live1.png"; sleep 1.1
sed -i "s/'morph': 0.35/'morph': 0.9/" "$F3D/live.f3.py"
for i in $(seq 100); do [ "$(grep -c morph "$F3D/live.log")" -ge 2 ] && break; sleep 0.2; done
pkill -f "f3.py $F3D/live.f3.py" || true
cat "$F3D/live.log"
[ "$(grep -c morph "$F3D/live.log")" -ge 2 ] && grep -q "'morph': 0.9" "$F3D/live.log" && ! cmp -s "$F3D/live1.png" "$F3D/live.png" \
  && echo "  --watch re-ran on save and the preview changed" || { echo "FAIL f3 --watch live reload"; exit 1; }
rm -rf "$F3D"

echo "== image checks"
python3 "$ROOT/scripts/check_image.py" "$OUT"/*.png
echo "verify: ALL PASSED"
