#!/usr/bin/env bash
# Runs every physics-simulation example: each one asserts its own numerical check (energy drift,
# constraint error, rest, divergence, settling) and writes a PNG; then every PNG goes through
# <repo>/scripts/check_image.py and a determinism re-run.
# Usage: bash scripts/verify.sh [outdir]      (default: <repo>/gallery/physics-simulation)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/gallery/physics-simulation}"; mkdir -p "$OUT"
python3 -c 'import numpy, PIL' 2>/dev/null || { echo "need: pip install numpy pillow"; exit 1; }
[ -d "$HERE/scripts/node_modules/matter-js" ] && [ -d "$HERE/scripts/node_modules/phaser" ] && [ -d "$HERE/scripts/node_modules/jsdom" ] && [ -d "$HERE/scripts/node_modules/oimo" ] && [ -d "$HERE/scripts/node_modules/ammojs-typed" ] && [ -d "$HERE/scripts/node_modules/@dimforge/rapier3d-compat" ] && [ -d "$HERE/scripts/node_modules/cannon-es" ] && [ -d "$HERE/scripts/node_modules/box2d-wasm" ] && [ -d "$HERE/scripts/node_modules/planck" ] && [ -d "$HERE/scripts/node_modules/gl" ] || (cd "$HERE/scripts" && npm install --no-audit --no-fund >/dev/null)
cd "$HERE/examples"
for e in integrators fixed_timestep springs verlet_rope verlet_cloth soft_body particles nbody collisions stable_fluids pbf double_pendulum magnetic_pendulum barkley cahn_hilliard swift_hohenberg ripple_tank shallow_water swarmalators voronoi_fracture voronoi_fracture_3d manning_friction water_caustics field_lines fireworks pendulum_wave; do
  echo "== $e"; python3 "$e.py" --out "$OUT/$e.png"
done
echo "== matter_stack"; node matter_stack.mjs --out "$OUT/matter_stack.png"
echo "== phaser_galton (Phaser 4 Arcade Physics, Phaser CanvasRenderer on jsdom)"; node phaser_galton.mjs --out "$OUT/phaser_galton.png"
echo "== phaser_webgl (Phaser 4 WebGLRenderer on headless-gl vs CanvasRenderer, Pixelate filter)"; node phaser_webgl.mjs --out "$OUT/phaser_webgl.png"
echo "== phaser_matter (Matter inside Phaser 4 vs standalone matter-js, step counts per frame rate, wrecking ball)"; node phaser_matter.mjs --out "$OUT/phaser_matter.png"
echo "== rigid3d_oimo_ammo (Oimo.js and Ammo.js 3D rigid bodies, same scenes, measured)"; node rigid3d_oimo_ammo.mjs --out "$OUT/rigid3d_oimo_ammo.png"
echo "== rigid3d_rapier_cannon (Rapier and cannon-es 3D rigid bodies, same scenes, measured)"; node rigid3d_rapier_cannon.mjs --out "$OUT/rigid3d_rapier_cannon.png"
echo "== rigid2d_box2d_planck (Box2D 2.4.1 WASM and Planck.js 2D rigid bodies, same scenes, measured)"; node rigid2d_box2d_planck.mjs --out "$OUT/rigid2d_box2d_planck.png"
echo "== image checks"
python3 "$ROOT/scripts/check_image.py" "$OUT"/*.png
echo "== determinism (same inputs -> identical pixels)"
python3 springs.py --out /tmp/cc_phys_det.png >/dev/null
node matter_stack.mjs --out /tmp/cc_phys_det2.png >/dev/null
python3 - "$OUT" <<'PY'
import sys
from PIL import Image, ImageChops
out = sys.argv[1]
for a, b in (('/tmp/cc_phys_det.png', out + '/springs.png'), ('/tmp/cc_phys_det2.png', out + '/matter_stack.png')):
    same = ImageChops.difference(Image.open(a).convert('RGB'), Image.open(b).convert('RGB')).getbbox() is None
    print(f'{b.split("/")[-1]} re-render identical: {same}')
    assert same
PY
echo "verify: ALL PASSED"
