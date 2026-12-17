#!/usr/bin/env bash
# Converts and renders every ISF example headlessly, validates the GLSL, checks the converter's refusals,
# builds + checks the generated Pure Data patch, runs the eternal-style dataflow graph self-test, and runs
# an Orca grid patch headless with its own interpreter (notes checked, MIDI/WAV written, roll rendered), and,
# when the `csound` command is installed (apt-get install csound), renders the Csound examples offline and
# checks pitch, FM sidebands against Bessel functions, Euclidean onsets and seeded determinism, and, when
# `chuck` is installed (apt-get install chuck), runs the ChucK polyrhythm with --silent and checks sample-exact
# clicks from two shreds, note onsets per voice, pitch and seeded determinism, and, when `pd` is installed
# (apt-get install --no-install-recommends puredata-core), checks pdpatch.py's inlet/outlet table against Pd
# itself and runs the generated OSC synth patch in Pd (batch mode recorded with tabwrite~, plus a real UDP run).
# When `cargo` is installed (https://rustup.rs), builds the glicol crate's engine into a small offline renderer and checks
# pitch, low-pass, an edit landing on the bar line without a click, the parse-error fallback, seq timing and pitch,
# and choose against a model of its block-hash noise.
# Runs an OSCQuery host (HTTP namespace, OSC over UDP, websocket LISTEN/PATH_ADDED when `websockets` is
# installed) against a client that builds a control panel from the namespace.
# Usage: bash scripts/verify.sh [outdir]   (default <repo>/gallery/visual-programming-and-av-tools)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/gallery/visual-programming-and-av-tools}"; mkdir -p "$OUT"
cd "$HERE"
[ -d scripts/node_modules/gl ] || (cd scripts && npm install --no-audit --no-fund)
TMP="$(mktemp -d)"
for f in examples/isf/*.fs; do
  n="$(basename "$f" .fs)"; echo "== ISF $n"
  python3 scripts/isf.py info "$f" > /dev/null
  python3 scripts/isf.py convert "$f" "$TMP/$n.frag"
  { printf '#version 100\nprecision highp float;\nuniform vec3 iResolution; uniform float iTime; uniform float iTimeDelta; uniform int iFrame;\n'; cat "$TMP/$n.frag"; } > "$TMP/${n}_full.frag"
  glslangValidator -S frag "$TMP/${n}_full.frag" > /dev/null && echo "glslangValidator: OK"
  node scripts/render.mjs "$TMP/$n.frag" --out "$OUT/isf_$n.png" --size 640x400 --time 2.5
  python3 "$ROOT/scripts/check_image.py" "$OUT/isf_$n.png"
done
echo "== ISF overrides and refusals"
python3 scripts/isf.py convert examples/isf/rays.fs "$TMP/rays2.frag" --set count=40 --set invert=true --set shape=0 > /dev/null
node scripts/render.mjs "$TMP/rays2.frag" --out "$TMP/rays2.png" --size 640x400 --time 2.5 > /dev/null
python3 - "$OUT/isf_rays.png" "$TMP/rays2.png" <<'PY'
import sys, numpy as np; from PIL import Image
a, b = (np.asarray(Image.open(p).convert('L'), float) for p in sys.argv[1:3])
d = np.abs(a - b).mean(); print(f'--set changes the render: mean abs diff {d:.1f}/255'); assert d > 10
PY
python3 - <<'PY'
import sys; sys.path.insert(0, 'scripts'); from isf import convert
for hdr in ['{"INPUTS":[{"NAME":"inputImage","TYPE":"image"}]}', '{"PASSES":[{"TARGET":"a"},{}]}']:
    try: convert('/*' + hdr + '*/ void main(){}'); raise SystemExit('should have refused ' + hdr)
    except ValueError as e: print('refused:', e)
PY
echo "== OSCQuery host + panel (examples/oscquery/oscquery_host.py)"
python3 examples/oscquery/oscquery_host.py --selftest --out "$OUT/oscquery_panel.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/oscquery_panel.png"
echo "== NodeBox-style list-matching network (examples/nodebox_style/nbnet.py)"
python3 examples/nodebox_style/nbnet.py examples/nodebox_style/poster.json --selftest --out "$OUT/nodebox_style_poster.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/nodebox_style_poster.png"
echo "== Max .maxpat generator, checker and offline run (examples/maxpat/maxpatgen.py)"
python3 examples/maxpat/maxpatgen.py --selftest --out "$OUT/maxpat_patch.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/maxpat_patch.png"
echo "== cables-style trigger/value patch engine (examples/cables_style/cablescore.mjs)"
node examples/cables_style/cablescore.mjs --selftest --out "$OUT/cables_style_ring.png"
node examples/cables_style/cablescore.mjs --load examples/cables_style/ring_patch.json --out "$TMP/cables_reload.png" > /dev/null
cmp "$OUT/cables_style_ring.png" "$TMP/cables_reload.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/cables_style_ring.png"
echo "== Vuo-style event flow (examples/vuo_style/vuoflow.py)"
python3 examples/vuo_style/vuoflow.py --selftest --out "$OUT/vuo_style_sample_hold.png"
python3 examples/vuo_style/vuoflow.py --out "$TMP/vuo_again.png" > /dev/null
cmp "$OUT/vuo_style_sample_hold.png" "$TMP/vuo_again.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/vuo_style_sample_hold.png"
echo "== TiXL-style pull evaluation (examples/tixl_style/pullgraph.py)"
python3 examples/tixl_style/pullgraph.py --selftest --out "$OUT/tixl_style_pull.png"
python3 examples/tixl_style/pullgraph.py --out "$TMP/tixl_again.png" > /dev/null
cmp "$OUT/tixl_style_pull.png" "$TMP/tixl_again.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/tixl_style_pull.png"
echo "== Notch-style JS node + exposed parameters (examples/notch_style/notchscript.py)"
python3 examples/notch_style/notchscript.py --selftest --out "$OUT/notch_style_exposed.png" | tee "$TMP/notch.log"
grep -q '^12/12 checks passed' "$TMP/notch.log"
python3 examples/notch_style/notchscript.py --out "$TMP/notch_again.png" > /dev/null
cmp "$OUT/notch_style_exposed.png" "$TMP/notch_again.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/notch_style_exposed.png"
echo "== Isadora-style scene show (examples/isadora_style/sceneshow.py)"
python3 examples/isadora_style/sceneshow.py --selftest --out "$OUT/isadora_style_scenes.png"
python3 examples/isadora_style/sceneshow.py --out "$TMP/isadora_again.png" > /dev/null
cmp "$OUT/isadora_style_scenes.png" "$TMP/isadora_again.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/isadora_style_scenes.png"
echo "== vvvv-style spreads and regions (examples/vvvv_style/regions.py)"
python3 examples/vvvv_style/regions.py --selftest --out "$OUT/vvvv_style_regions.png"
python3 examples/vvvv_style/regions.py --out "$TMP/vvvv_again.png" > /dev/null
cmp "$OUT/vvvv_style_regions.png" "$TMP/vvvv_again.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/vvvv_style_regions.png"
echo "== Spout-style frame sharing (examples/frame_sharing/memshare.py)"
python3 examples/frame_sharing/memshare.py --selftest --out "$OUT/spout_style_memshare.png"
python3 examples/frame_sharing/memshare.py --selftest --out "$TMP/memshare_again.png" > /dev/null
cmp "$OUT/spout_style_memshare.png" "$TMP/memshare_again.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/spout_style_memshare.png"
echo "== KlakMath-style motion helpers (examples/klak_style/klakmath.py)"
python3 examples/klak_style/klakmath.py --selftest --out "$OUT/klak_style_math.png"
python3 examples/klak_style/klakmath.py --out "$TMP/klak_again.png" > /dev/null
cmp "$OUT/klak_style_math.png" "$TMP/klak_again.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/klak_style_math.png"
echo "== Quartz Composer-style evaluation (examples/quartz_style/qcflow.py)"
python3 examples/quartz_style/qcflow.py --selftest --out "$OUT/quartz_style_layers.png"
python3 examples/quartz_style/qcflow.py --out "$TMP/qc_again.png" > /dev/null
cmp "$OUT/quartz_style_layers.png" "$TMP/qc_again.png"
python3 "$ROOT/scripts/check_image.py" "$OUT/quartz_style_layers.png"
echo "== Pd patch"
python3 examples/pd_osc_synth.py --out "$OUT/osc_synth.pd"
python3 "$ROOT/scripts/check_image.py" "$OUT/osc_synth.png"
echo "== eternal-style dataflow graph (examples/dataflow)"
python3 examples/dataflow/run_patch.py examples/dataflow/av_patch.json --selftest
python3 examples/dataflow/run_patch.py examples/dataflow/av_patch.json --steps 64 --out "$OUT/eternal_style_patch.png" --wav "$TMP/patch.wav"
python3 - "$TMP/patch.wav" <<'PY'
import sys, wave, numpy as np
w = wave.open(sys.argv[1]); x = np.frombuffer(w.readframes(w.getnframes()), '<i2')
rms = np.sqrt((x.astype(float) ** 2).mean()); print(f'patch.wav: {len(x) / w.getframerate():.2f} s, rms {rms:.0f}'); assert rms > 500
PY
python3 "$ROOT/scripts/check_image.py" "$OUT/eternal_style_patch.png"
echo "== Orca grid (examples/livecoding/orca_grid.py)"
python3 examples/livecoding/orca_grid.py --selftest
python3 scripts/check_orca.py "$OUT/orca_melody.png" "$TMP"
python3 "$ROOT/scripts/check_image.py" "$OUT/orca_melody.png"
echo "== Csound (examples/livecoding/csound: tone.csd + euclid_fm.csd rendered offline, audio measured)"
if command -v csound >/dev/null; then
  python3 -I examples/livecoding/csound/check_csound.py --png "$OUT/csound_euclid_fm.png" 2>&1 | grep -v -e RuntimeWarning -e "Z = 10"
  [ "${PIPESTATUS[0]}" -eq 0 ]
  python3 "$ROOT/scripts/check_image.py" "$OUT/csound_euclid_fm.png"
else echo "SKIPPED Csound (csound not installed; apt-get install csound)"; fi
echo "== ChucK (examples/livecoding/chuck: polyrhythm.ck run with --silent, recorded with WvOut, audio measured)"
if command -v chuck >/dev/null; then
  python3 -I examples/livecoding/chuck/check_chuck.py --png "$OUT/chuck_polyrhythm.png" 2>&1 | grep -v -e RuntimeWarning -e "Z = 10"
  [ "${PIPESTATUS[0]}" -eq 0 ]
  python3 "$ROOT/scripts/check_image.py" "$OUT/chuck_polyrhythm.png"
else echo "SKIPPED ChucK (chuck not installed; apt-get install chuck)"; fi
echo "== Glicol (examples/livecoding/glicol: the glicol crate rendered offline, audio measured)"
if command -v cargo >/dev/null || [ -x "$HOME/.cargo/bin/cargo" ]; then
  examples/livecoding/glicol/run_glicol.sh "$OUT/glicol_piece.png" 2>&1 | grep -v -e RuntimeWarning -e "Z = 10"
  [ "${PIPESTATUS[0]}" -eq 0 ]
  python3 "$ROOT/scripts/check_image.py" "$OUT/glicol_piece.png"
else echo "SKIPPED Glicol (cargo not installed; https://rustup.rs)"; fi
echo "== Pd in Pd itself (IO table vs Pd, generated patch run in batch mode and over UDP)"
if command -v pd >/dev/null; then
  python3 -I scripts/check_pd.py --png "$OUT/pd_osc_synth_run.png" 2>&1 | grep -v -e RuntimeWarning
  [ "${PIPESTATUS[0]}" -eq 0 ]
  python3 "$ROOT/scripts/check_image.py" "$OUT/pd_osc_synth_run.png"
else echo "SKIPPED Pd run (pd not installed; apt-get install --no-install-recommends puredata-core)"; fi
rm -rf "$TMP"
echo "SKIPPED the Pd patch with real audio output and a GUI, the eternal web app, ISF in a VJ host, the Orca app itself, and the other examples/livecoding snippets except Csound, ChucK and Glicol (not installed here), Glicol in the browser (glicol.org) with real-time audio, and ChucK with real-time audio"
echo "verify: ALL PASSED"
