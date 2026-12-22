#!/usr/bin/env bash
# Verify the sound-and-livecoding skill headlessly. Usage: scripts/verify.sh <outdir>
# Needs: node >= 18 + npm (network for the first install), python3 + numpy + Pillow.
# Step 9 (live-coding playgrounds) needs only node. Step 10 needs sclang + scsynth (apt-get install
# supercollider-language supercollider-server); without them it is SKIPPED. Step 11 needs the Sonic Pi
# server and JACK (apt-get install sonic-pi-server jackd2; no GUI, no sound card); without them it is SKIPPED.
# Step 12 needs ghc + libghc-colour-dev (apt) and network for tidal-core from Hackage (or TIDAL_CORE_SRC);
# without ghc it is SKIPPED.
# Optional: xvfb-run (step 4b renders hydra-synth on headless-gl; without it SKIPPED), glslangValidator (compiles Hydra shaders), ruby (syntax of the Sonic Pi file), ffmpeg (m4a previews),
#           go >= 1.24 + ALSA headers (libasound2-dev, for Melrose's cgo MIDI driver) to build scripts/melrose-export.
# Env: SL_DEPS=<dir>    reuse an install of scripts/package.json (default: fresh temp dir)
#      WEBAUDIO_LIBDIR  extra LD_LIBRARY_PATH for node-web-audio-api (it links libpipewire-0.3.so.0)
#      REQUIRE_RENDER=1 fail instead of skipping when node-web-audio-api cannot load
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1   # keep the skill folder clean
OUT=${1:-"$(cd "$(dirname "$0")/../../.." && pwd)/gallery/sound-and-livecoding"}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
HERE=$(cd "$(dirname "$0")/.." && pwd); EX="$HERE/examples"
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
skips=0

echo "== 1. syntax: every JS module and the inline modules of the HTML pages"
for f in "$EX"/*.js "$EX"/*.mjs; do node --check "$f"; done && echo "JS modules: syntax OK"
for h in tone-sequencer strudel-groove hydra-audio; do
  python3 - "$EX/$h.html" "$WORK/$h.mjs" <<'EOF'
import re, sys
src = open(sys.argv[1]).read()
mods = re.findall(r'<script type="module">(.*?)</script>', src, re.S)
assert len(mods) == 1, "expected one inline module"
open(sys.argv[2], "w").write(mods[0])
EOF
  node --check "$WORK/$h.mjs" && echo "$h.html inline module: syntax OK"
done
if command -v ruby >/dev/null; then for f in "$EX/sonicpi-osc.rb" "$EX"/sonicpi/*.rb; do ruby -c "$f"; done; else echo "ruby not found: Sonic Pi file not checked"; fi

echo "== 2. pinned npm packages (tone, @strudel/core+mini, hydra-synth, node-web-audio-api, handel-pl)"
DEPS=${SL_DEPS:-$WORK/deps}
if [ ! -d "$DEPS/node_modules/tone" ] || [ ! -d "$DEPS/node_modules/handel-pl" ] || [ ! -d "$DEPS/node_modules/gl" ]; then
  mkdir -p "$DEPS" && cp "$HERE/scripts/package.json" "$DEPS/"
  (cd "$DEPS" && npm install --silent --no-audit --no-fund >/dev/null)
fi
node -e "console.log('tone', require('$DEPS/node_modules/tone/package.json').version, '| @strudel/core', require('$DEPS/node_modules/@strudel/core/package.json').version, '| hydra-synth', require('$DEPS/node_modules/hydra-synth/package.json').version)"

echo "== 3. Strudel mini-notation spec (@strudel/core + @strudel/mini)"
(cd "$EX" && node strudel_check.mjs "$DEPS" 2>&1 | grep -v "loaded 🌀\|not in browser") | tee "$OUT/strudel_check.txt"
grep -q "ALL MINI-NOTATION CHECKS PASSED" "$OUT/strudel_check.txt"

echo "== 4. Hydra sketches -> generated GLSL -> glslangValidator"
mkdir -p "$OUT/hydra_glsl"
(cd "$EX" && node hydra_check.mjs "$DEPS" "$OUT/hydra_glsl") | tee "$OUT/hydra_check.txt"
command -v glslangValidator >/dev/null || { echo "glslangValidator not found: shaders generated, not compiled"; skips=$((skips+1)); }

echo "== 4b. hydra-synth itself rendered on headless-gl (WebGL 1) under xvfb-run: pixels vs formulas, feedback, render()"
if command -v xvfb-run >/dev/null; then
  (cd "$EX" && xvfb-run -a -s "-screen 0 1024x768x24" node hydra_render.mjs "$DEPS" "$OUT") | tee "$OUT/hydra_render.txt"
  grep -q 'ALL HYDRA RENDER CHECKS PASSED' "$OUT/hydra_render.txt"
  python3 "$HERE/../../scripts/check_image.py" "$OUT/hydra_render.png"
else echo "SKIPPED: xvfb-run not found (headless-gl gets no context without an X server)"; skips=$((skips+1)); fi

echo "== 5. offline audio render in Node (Web Audio voices, Strudel->scheduler, Tone.js song)"
set +e
(cd "$EX" && LD_LIBRARY_PATH="${WEBAUDIO_LIBDIR:-}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
  node test_render_node.mjs "$DEPS" "$OUT" 2>&1 | grep -v "loaded 🌀\|not in browser"; exit "${PIPESTATUS[0]}")
rc=$?; set -e
if [ $rc = 3 ]; then
  echo "SKIPPED: node-web-audio-api did not load (on Linux it needs libpipewire-0.3.so.0; set WEBAUDIO_LIBDIR)"
  [ "${REQUIRE_RENDER:-0}" = 1 ] && exit 1; skips=$((skips+1))
elif [ $rc != 0 ]; then exit 1; fi

if [ -f "$OUT/tone_song.wav" ]; then
  echo "== 6. spectrogram of the renders"
  python3 "$EX/spectrogram.py" "$OUT/spectrogram.png" "$OUT/tone_song.wav" "$OUT/strudel_groove.wav"
  if command -v ffmpeg >/dev/null; then
    for w in tone_song strudel_groove; do
      ffmpeg -loglevel error -y -i "$OUT/$w.wav" -c:a aac -b:a 128k "$OUT/$w.m4a" && rm "$OUT/$w.wav"
    done
    echo "previews: tone_song.m4a strudel_groove.m4a"
  fi
  echo "== 7. blank-image check (grayscale stddev >= 3)"
  python3 - "$OUT/spectrogram.png" <<'EOF'
import sys
import numpy as np
from PIL import Image
bad = 0
for p in sys.argv[1:]:
    a = np.asarray(Image.open(p).convert("L"), dtype=np.float64)
    ok = a.std() >= 3
    bad += not ok
    print(f"{'OK   ' if ok else 'BLANK'} {p} {a.shape[1]}x{a.shape[0]} stddev={a.std():.1f}")
sys.exit(1 if bad else 0)
EOF
fi
echo "== 8. text-to-MIDI languages: Melrose (Go) and Handel (npm handel-pl) -> .mid -> note check + piano roll"
MIDS=()
if command -v go >/dev/null; then
  if (cd "$HERE/scripts/melrose-export" && go build -o "$WORK/melrose-export" . ) >"$WORK/melrose-build.log" 2>&1; then
    (cd "$WORK" && ./melrose-export -var song -o "$OUT/melrose_progression.mid" "$EX/melrose/progression.mel" | tail -1)
    python3 - "$EX/midi_pianoroll.py" "$OUT/melrose_progression.mid" <<'EOF'
import sys, importlib.util
spec = importlib.util.spec_from_file_location("roll", sys.argv[1]); r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
n = r.read_smf(sys.argv[2])
tr = lambda i: [x for x in n if x[0] == i]
chords = [sorted(x[3] for x in tr(0) if x[1] == t) for t in (0.0, 2.5, 5.0)]
assert chords == [[62, 65, 69], [67, 71, 74], [60, 64, 67]], chords            # Dm G C, whole notes at bpm 96
assert [x[3] for x in tr(1)] == [77, 81, 84, 83, 81, 79, 77, 74, 76], tr(1)       # 8f5 8a5 c6+ 8b5 8a5 g5 = 8f5 8d5 2.e5
assert [x[1] for x in tr(1)][6] == 3.125 and tr(1)[-1][2] - tr(1)[-1][1] == 1.875   # the rest pushes f5 to beat 6 (3.125 s); dotted half = 1.875 s
assert tr(1)[2][4] > tr(1)[0][4], "c6+ should be louder"
assert [x[3] for x in tr(2)] == [38, 31, 36], tr(2)                                # octave(-1, d3 g2 c3)
print("Melrose MIDI: 21 notes match the notation (chords, melody, rest, dot, dynamic, octave)")
EOF
    MIDS+=("$OUT/melrose_progression.mid")
  else
    echo "SKIPPED: melrose-export did not build (needs network for the Go module and ALSA headers, libasound2-dev, for cgo)"; tail -3 "$WORK/melrose-build.log"; skips=$((skips+1))
  fi
else echo "SKIPPED: go not found (Melrose)"; skips=$((skips+1)); fi
set +e
for i in 1 2; do
  LD_LIBRARY_PATH="${WEBAUDIO_LIBDIR:-}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
    node "$HERE/scripts/handel-to-midi.mjs" "$DEPS" "$EX/handel/arpeggio.handel" "$WORK/handel_$i.mid" 2>&1 | grep -v "^ALSA\|Tone.js\|Handel v"
  hrc=${PIPESTATUS[0]}; [ $hrc = 0 ] || break
done
set -e
if [ $hrc = 3 ]; then
  echo "SKIPPED: node-web-audio-api did not load, Handel not run (set WEBAUDIO_LIBDIR)"; skips=$((skips+1))
elif [ $hrc != 0 ]; then exit 1
else
  cmp -s "$WORK/handel_1.mid" "$WORK/handel_2.mid" && echo "Handel MIDI: two runs byte-identical" || { echo "Handel MIDI differs between runs"; exit 1; }
  cp "$WORK/handel_1.mid" "$OUT/handel_arpeggio.mid"
  python3 - "$EX/midi_pianoroll.py" "$OUT/handel_arpeggio.mid" <<'EOF'
import sys, importlib.util
spec = importlib.util.spec_from_file_location("roll", sys.argv[1]); r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
n = r.read_smf(sys.argv[2])
keys = [x for x in n if x[3] >= 59]; bass = [x for x in n if x[3] < 40]
starts = sorted({x[1] for x in keys})
assert starts == [round(1.2 * k, 4) for k in range(8)], starts                    # play 1b + rest 1b at bpm 100 = 1.2 s
assert [sorted(x[3] for x in keys if x[1] == t) for t in starts[:2]] == [[60, 64, 67], [59, 62, 67]]
assert [x[3] for x in bass] == [36, 31] * 4 and bass[1][1] == 1.2, bass           # C2 G1 for 2b, loop for 4
print(f"Handel MIDI: {len(keys)} chord notes + {len(bass)} bass notes match the program")
EOF
  MIDS+=("$OUT/handel_arpeggio.mid")
fi
if [ ${#MIDS[@]} -gt 0 ]; then python3 "$EX/midi_pianoroll.py" "$OUT/midi_languages_roll.png" "${MIDS[@]}"; fi

echo "== 9. live-coding playgrounds: LiveCodeLab-style language with its play/bpm sound path rendered offline, and Shelly-style turtle (no npm, no browser)"
LP="$EX/livecode-playgrounds"
for f in "$LP"/*.mjs; do node --check "$f"; done
node "$LP/lcl-render.mjs" --selftest | tail -1
node "$LP/lcl-render.mjs" "$LP/orbit-ring.lcl" "$OUT/livecodelab-orbit-ring.png"
node "$LP/turtle-render.mjs" --selftest | tail -1
node "$LP/turtle-render.mjs" "$LP/garden.turtle" "$OUT/shelly-turtle-garden.png"
node "$LP/lcl-sound.mjs" --selftest | tail -1
node "$LP/lcl-sound.mjs" "$LP/drum-loop.lcl" "$OUT/livecodelab-drum-loop.wav" "$OUT/livecodelab-drum-loop.png" --seconds 8 --edit "4.3:$LP/drum-loop-b.lcl"
python3 "$HERE/../../scripts/check_image.py" "$OUT/livecodelab-drum-loop.png"
if command -v ffmpeg >/dev/null; then
  ffmpeg -loglevel error -y -i "$OUT/livecodelab-drum-loop.wav" -c:a aac -b:a 96k "$OUT/livecodelab-drum-loop.m4a" && rm "$OUT/livecodelab-drum-loop.wav"
fi
echo "== 10. SuperCollider: Pbind -> Score -> scsynth -N (non-realtime render), notes and timing measured in the audio"
if command -v sclang >/dev/null && command -v scsynth >/dev/null; then
  python3 -I "$EX/supercollider/check_supercollider.py" --png "$OUT/supercollider-nrt-pbind.png" 2>&1 | grep -v -e RuntimeWarning -e "Z = 10"
  [ "${PIPESTATUS[0]}" -eq 0 ]
  python3 "$HERE/../../scripts/check_image.py" "$OUT/supercollider-nrt-pbind.png"
else echo "SKIPPED: sclang/scsynth not installed (apt-get install supercollider-language supercollider-server)"; skips=$((skips+1)); fi
echo "== 11. Sonic Pi 3.x: headless server on JACK's dummy driver, code and recording sent over OSC, audio measured"
if [ -f /usr/lib/sonic-pi/app/server/ruby/bin/sonic-pi-server.rb ] && command -v jackd >/dev/null; then
  python3 -I "$EX/sonicpi/run_sonicpi.py" --png "$OUT/sonicpi-live-loops.png" 2>&1 | grep -v -e RuntimeWarning -e "Z = 10"
  [ "${PIPESTATUS[0]}" -eq 0 ]
  python3 "$HERE/../../scripts/check_image.py" "$OUT/sonicpi-live-loops.png"
else echo "SKIPPED: Sonic Pi server not installed (apt-get install sonic-pi-server jackd2)"; skips=$((skips+1)); fi
echo "== 12. TidalCycles: tidal-core patterns queried in Haskell and checked, then compared with Strudel"
if command -v ghc >/dev/null && ghc-pkg list colour 2>/dev/null | grep -q colour; then
  bash "$EX/tidal/run_tidal.sh" "$DEPS" "$OUT/tidal-vs-strudel.png" 2>&1 | grep -v -e RuntimeWarning
  [ "${PIPESTATUS[0]}" -eq 0 ]
  python3 "$HERE/../../scripts/check_image.py" "$OUT/tidal-vs-strudel.png"
else echo "SKIPPED: ghc or the colour library not installed (apt-get install ghc libghc-colour-dev)"; skips=$((skips+1)); fi
echo "== 13. oscilloscope music: stereo XY signals (Lissajous, text, cube), pitch = redraw rate, constant beam speed, phosphor simulated from the WAV"
python3 "$EX/oscilloscope_music.py" --out "$OUT/oscilloscope_music.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/oscilloscope_music.png"
echo "== 14. Shepard tones and the Risset glissando: octave stacks under a raised-cosine envelope, circular scale, glide without clicks, WAV round trip"
python3 "$EX/shepard_tones.py" --out "$OUT/shepard_tones.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/shepard_tones.png"
echo "== 15. Karplus-Strong plucked strings: pitch fs/(N + S), per-partial decay, pick position and direction, allpass tuning, WAV round trip"
python3 "$EX/karplus_strong.py" --out "$OUT/karplus_strong.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/karplus_strong.png"
echo "== 16. FM synthesis: Bessel sideband amplitudes, Carson bandwidth, ratios, fold-over, FM = PM, feedback FM, brass envelope, WAV round trip"
python3 "$EX/fm_synthesis.py" --out "$OUT/fm_synthesis.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/fm_synthesis.png"
echo "== 17. granular synthesis: grain bandwidth vs duration and envelope, quasi-sync AM, overlap-add, time stretch and pitch shift, clouds, WAV round trip"
python3 "$EX/granular.py" --out "$OUT/granular.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/granular.png"
echo "== 18. additive synthesis: Fourier series convergence, Gibbs, aliasing vs band-limited, phases, IFFT synthesis, Risset bell beats and decay, WAV round trip"
python3 "$EX/additive.py" --out "$OUT/additive.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/additive.png"
echo "== 19. Moog ladder: linear response, -12 dB cutoff, -24 dB/oct, k = 4 edge, digital tuning table, tanh self-oscillation, drive, filter sweep, WAV round trip"
python3 "$EX/moog_ladder.py" --out "$OUT/moog_ladder.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/moog_ladder.png"
echo "== 20. reverb: Schroeder allpass and comb, Householder FDN tuned by T60, frequency-dependent decay, echo density, JCRev, stereo, WAV round trip"
python3 "$EX/reverb.py" --out "$OUT/reverb.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/reverb.png"
echo "== 21. channel vocoder: filter bank, envelope follower, pitch from the carrier, band count, noise for s sounds, chord carrier, 6.4 kbit/s envelopes, WAV round trip"
python3 "$EX/vocoder.py" --out "$OUT/vocoder.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/vocoder.png"
echo "== 22. modal synthesis: free-free bar roots and shapes, Csound and Cook tables, strike position, resonator bank, membrane Bessel modes, centre strike, xylophone, WAV round trip"
python3 "$EX/modal.py" --out "$OUT/modal.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/modal.png"
echo "== 23. phase vocoder: STFT round trip, instantaneous frequency, stretch keeps pitch, phase locking, transient smearing, chirp timing, pitch shift, peak picking, WAV round trip"
python3 "$EX/phase_vocoder.py" --out "$OUT/phase_vocoder.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/phase_vocoder.png"
echo "== 24. state-variable filter: Chamberlin denominator and stability limit, frequency drift, trapezoidal = bilinear SVF, notch/allpass/bandpass, Butterworth Q, cutoff sweep, WAV round trip"
python3 "$EX/svf.py" --out "$OUT/svf.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/svf.png"
echo "== 25. antialiasing: BLEP residual, PolyBLEP = triangle-filtered saw, sinc^2 harmonics, alias levels, square, ADAA antiderivatives, linear-region delay, hard clip and tanh aliasing, WAV round trip"
python3 "$EX/antialiasing.py" --out "$OUT/antialiasing.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/antialiasing.png"
echo "== 26. wavetables: 1/2/4-point error slopes, Puckette table value, guard points, band-limited tables, mipmap aliasing, pitch, octave crossfade, morph"
python3 "$EX/wavetable.py" --out "$OUT/wavetable.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/wavetable.png"
echo "== 27. Markov melodies: lecture counts, transition convergence, stationary mix, copying vs order, loops and back-off, entropy, rhythm chain, MIDI round trip"
python3 "$EX/markov_melody.py" --out "$OUT/markov_melody.png"
python3 "$HERE/../../scripts/check_image.py" "$OUT/markov_melody.png"
if [ $skips = 0 ]; then echo "ALL CHECKS PASSED -> $OUT"; else echo "PASSED WITH $skips SKIPPED STEP(S) -> $OUT"; fi
