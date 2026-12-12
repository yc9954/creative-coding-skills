---
name: audio-reactive
description: Makes visuals respond to sound - music visualizers, audio-reactive sketches, VJ loops and rendered music videos. Covers Web Audio AnalyserNode (FFT, fftSize, smoothingTimeConstant, mic via getUserMedia and the user-gesture rule), p5.sound for p5.js 2.x (p5.FFT / p5.Amplitude), band energies (bass/mid/treble, log-spaced bins), RMS, spectral-flux onset and beat detection with adaptive threshold, envelope followers, auto-gain, BPM and beat-phase sync, and an offline WAV -> per-frame feature CSV -> rendered frames -> ffmpeg MP4 pipeline, plus TouchDesigner CHOP pointers. Use when the user says "audio reactive", "music visualizer", "sound reactive", "beat detection", "kick detection", "FFT", "spectrum bars", "react to the mic", "sync visuals to music/BPM", "render a music video", "오디오 반응", "음악 시각화", "비트 감지", "사운드 리액티브".
---

# Audio-reactive visuals

## When to use
- Any visual that should move with music or a mic: p5.js / canvas / three.js / shader sketches, VJ sets,
  installations, rendered music videos, TouchDesigner patches.
- Not for *making* sound (synths, sequencers, live coding) -> sound-and-livecoding skill.
  Camera/body input -> computer-vision-input skill. Shader writing -> glsl-shaders skill.

## Quick start
Real-time in a browser (mic or file), using the tested feature module:
```bash
cp examples/analysis.js examples/browser-visualizer.html examples/package.json ./
python3 -m http.server 8000     # open http://localhost:8000/browser-visualizer.html, click "Use microphone"
```
Rendered video (deterministic, frame-accurate, no browser):
```bash
python3 examples/features.py song.wav features.csv --fps 30          # one row per video frame
python3 examples/render_from_features.py features.csv frames/ --size 1280x720
ffmpeg -framerate 30 -i frames/f_%05d.png -i song.wav -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest out.mp4
```
Swap `render_from_features.py` for any renderer that reads `features.csv` row `frame` (p5 `loadTable`,
Blender driver, TouchDesigner `File In DAT`).

## Workflow
1. **Decide real-time or rendered.** Rendered = analyse offline at the video fps (no latency, repeatable).
   Real-time = `AnalyserNode` each animation frame; accept ~1 frame + half-window latency.
2. **Get spectrum + waveform.** Browser: `analyser.fftSize = 2048; analyser.smoothingTimeConstant = 0`,
   `getByteFrequencyData` -> `byteToMag()`, `getFloatTimeDomainData` for RMS. Create/resume the
   `AudioContext` inside a click. Mic constraints: `echoCancellation/noiseSuppression/autoGainControl: false`.
3. **Extract features** with `AudioFeatures.update(mag, wave)` (JS) or `features.py` (Python):
   `rms, bass, mid, treble` (+ `_n` auto-gained 0..1), `flux`, `onset` (0/1), `env` (kick envelope).
4. **Map** features to parameters with distinct time constants (fast flashes, slow colour) - see the table in
   `references/feature-math.md`. Shape with `pow`/`smoothstep`, clamp after gain.
5. **Sync to tempo** if the piece is metric: `estimateBpm()` / `beat_phase`, or better the known BPM from the
   DAW / Tone.js Transport.
6. **Render / perform.** Rendered: frames from the CSV, then ffmpeg mux. Live: test with the real PA level -
   auto-gain hides level differences but not latency.

## Core patterns
```js
import { AudioFeatures, byteToMag } from './analysis.js';
const fx = new AudioFeatures({ sampleRate: ctx.sampleRate, fftSize: analyser.fftSize, fps: 60 });
function draw() {
  analyser.getByteFrequencyData(bytes); analyser.getFloatTimeDomainData(wave);
  const f = fx.update(byteToMag(bytes, analyser.minDecibels, analyser.maxDecibels), wave);
  radius = base * (1 + 0.6 * f.env);          // kick pops
  glow   = f.bass_n ** 2;                       // only loud bass shows
  if (f.onset) palette = (palette + 1) % N;     // discrete change on hits
}
```
- **Bands:** RMS of bins in 20-150 / 150-2000 / 2000-16000 Hz; log-spaced edges for bar displays.
- **Onsets:** half-wave-rectified log spectral flux over **70-160 Hz** (kick attack), peak-normalised,
  causal threshold `median + 1.5*meanAbsDev + 0.1` over 1 s, rising edge, 100 ms refractory.
- **Envelope:** `env += (x-env) * (x>env ? attack : release)`, coefficients `1-exp(-1/(tau*fps))`.
- **Auto-gain:** divide by a running peak decaying over ~5 s, with a floor above the noise.
- **Tempo:** autocorrelate flux, search one octave (80-160 BPM), parabolic refine.
- **p5.js 2.x:** p5.sound 0.4.x `new p5.FFT(1024).analyze()` returns linear 0..1 floats and has **no
  `getEnergy()`**; compute bands yourself (`examples/p5sound-sketch.js`).

## Gotchas
- `smoothingTimeConstant` default 0.8 smears onsets; set 0 and smooth with your own envelope.
- A sub-bass drone or long 808 tail makes bass-level or 30-150 Hz flux detectors fire on amplitude beating;
  detect kicks on the attack band (measured: `examples/flux_band_experiment.py`).
- Never connect a mic source to `destination` (feedback). In p5.sound 0.4.x every node is wired to the
  speakers on creation - `mic.disconnect()` before `mic.connect(fft)`.
- No audio until a user gesture (`ctx.resume()` / `userStartAudio()` / `Tone.start()` in a click handler).
- `getUserMedia` needs HTTPS or localhost; `file://` pages cannot import ES modules.
- fftSize 2048 at 44.1/48 kHz gives only ~6 bins below 150 Hz; low bars are coarse. Use 4096+ for bass detail
  (cost: more latency and blur in time).
- p5.sound 1.x code (`getEnergy('bass')`, `analyze()` 0..255) breaks on p5.js 2.x with p5.sound 0.4.x.
- Animation speed must come from frame count / audio time, not wall clock, when rendering.
- The first ~2 frames of a stream cannot trigger onsets (no history) - pre-roll a few frames of silence.

## TouchDesigner (pointers, untested here)
`Audio Device In / Audio File In CHOP` -> `Audio Spectrum CHOP` -> band `Trim`/`Select` -> `Analyze CHOP`
(RMS) -> `Lag CHOP` (attack/release) -> `Math CHOP` (range). Kicks: `Audio Filter CHOP` band-pass ->
`Analyze` -> `Slope` -> `Trigger CHOP`. Or start from the palette component `audioAnalysis`
(low/mid/high, centroid, kick, snare, rhythm). Details: `references/web-audio-and-p5sound.md`.

## Where to look next
- `references/feature-math.md` - formulas, tuning knobs, mapping table, tempo, offline pipeline.
- `references/web-audio-and-p5sound.md` - AnalyserNode facts, mic setup, p5.sound 2.x API, Tone.js, Hydra, TouchDesigner.
- `references/sources.md` - URLs read.
- `examples/analysis.js` - browser/Node feature module (bands, flux, onset picker, envelope, auto-gain, BPM, FFT).
- `examples/browser-visualizer.html` - mic/file -> canvas. `examples/p5sound-sketch.js` - p5.js 2.x mic sketch.
- `examples/make_test_wav.py`, `features.py`, `render_from_features.py` - offline pipeline.
- `examples/test_analysis_node.mjs` - Node test of analysis.js; `examples/flux_band_experiment.py`.

## Verification status
Command run: `bash skills/audio-reactive/scripts/verify.sh gallery/audio-reactive` (Python 3 + numpy 2.5 +
Pillow, Node 22, ffmpeg 6.1, Linux, no browser/mic). All checks passed:
- Synthetic 120 BPM track (36 kicks incl. syncopated ones, velocities 0.45-1.0, snare, hats, 55 Hz drone):
  `features.py` onsets precision 1.000, recall 0.972 (35/36; the miss is the kick at t = 0, before any
  history), mean offset 1.9 ms, tolerance 50 ms; BPM estimate 120.02.
- Other seeds/tempos: 113 / 126 / 139 BPM -> P 1.000, R 0.972 each; BPM 112.7 / 127.3 / 138.6 (all < 2 % error).
- `analysis.js` in Node: same scores (BPM 120.09); parity with `features.py` - 0/495 onset mismatches,
  max |diff| 4.9e-7 (flux) and 5.1e-7 (bass_n); simulated browser path (Blackman window, 1/N scale,
  -100..-30 dB Uint8 quantisation, `byteToMag`) -> P 1.000, R 0.972.
- 495 frames rendered, muxed to H.264 + AAC MP4 (16.5 s, both streams checked with ffprobe), frame decoded
  back from the MP4; `timeline.png`, `montage.png`, `mp4_frame.png` non-blank and visually inspected.
- Syntax only (`node --check`): `p5sound-sketch.js`, inline module of `browser-visualizer.html`.
Untested: anything needing a browser or audio device - real `AnalyserNode` output (its exact window
scaling is simulated, not observed), microphone capture and constraints, `p5.sound` 0.4.x runtime
behaviour (API read from its source), Tone.js/Hydra snippets, TouchDesigner networks, and detection on real
commercial music (only synthetic tracks were scored).
