---
name: audio-reactive
description: Makes visuals respond to sound - music visualizers, audio-reactive sketches, VJ loops and rendered music videos. Covers Web Audio AnalyserNode (FFT, fftSize, smoothingTimeConstant, mic via getUserMedia and the user-gesture rule), p5.sound for p5.js 2.x (p5.FFT / p5.Amplitude), band energies (bass/mid/treble, log-spaced bins), RMS, spectral-flux onset and beat detection with adaptive threshold, envelope followers, auto-gain, BPM and beat-phase sync, YIN and pYIN pitch tracking (f0, voicing with an HMM, pitch-class hue) for melody-driven visuals, chromagram, Krumhansl-Schmuckler key finding and chord templates for harmony-driven colour, and an offline WAV -> per-frame feature CSV -> rendered frames -> ffmpeg MP4 pipeline, plus TouchDesigner CHOP pointers. Use when the user says "audio reactive", "music visualizer", "sound reactive", "beat detection", "kick detection", "FFT", "spectrum bars", "react to the mic", "sync visuals to music/BPM", "pitch tracking", "pitch detection", "YIN", "pYIN", "follow the melody", "pitch to color", "chroma", "chromagram", "key detection", "chord detection", "harmony to color", "render a music video", "오디오 반응", "음악 시각화", "비트 감지", "사운드 리액티브".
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
- **Pitch (YIN, `examples/pitch_yin.py`):** difference d(tau) = sum (x_j - x_j+tau)^2 via FFT, normalise
  d'(tau) = d / mean(d[1..tau]), take the first dip under 0.1 (else the first dip within 0.1 of the global
  minimum), refine with a parabola on d. f0 = sr / tau; d'(tau) is the aperiodicity (voiced below ~0.25).
  Map pitch class to hue and octave to height/radius; hold the last colour through unvoiced frames.
- **Harmony (`examples/chroma_key.py`):** pool |X|^2 into MIDI bands (bin k in pitch p when
  F(p - 0.5) <= k fs/N < F(p + 0.5)), sum by p mod 12 -> chroma; key = best Pearson correlation with the
  Krumhansl-Kessler profile rotated to each of 24 keys; chord = best of 24 unit triad templates. For colour, put
  pitch classes on the circle of fifths and take the chroma's circular mean (hue) and resultant length (saturation).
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
- YIN on noisy input: when no dip reaches 0.1, the paper's global-minimum fallback picks a subharmonic (14.5%
  gross error at 5-15 dB SNR here); take the first dip close to the minimum instead (0.5%). The window must be
  longer than the longest period (W = 1024 + 735 lags for a 60 Hz floor at 44.1 kHz); plain autocorrelation
  peaks and plain difference minima land on period multiples (22-34% errors), so normalise.
- Voicing flicker: a thresholded voicing flag (YIN's d' < 0.25) toggled 15-27 times on a melody with 7 true
  voiced/unvoiced changes; pYIN's HMM (stay probability 0.99) toggled 6-7. Drive on/off visuals from pYIN, or
  add hysteresis. In noise pYIN calls frames unvoiced readily: with the mean-0.10 threshold prior a melody at
  10 dB SNR came out 0% voiced, with mean 0.20 84% (YIN 93%).
- Key finding: don't log-compress chroma before summing it (log(1 + 100 c) dropped 69/72 to 55/72 keys here);
  expect misses to the key a fifth away. Bass notes need a long window: at 22.05 kHz and N = 4096, E2 gets one
  bin and Eb2 none.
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
- `examples/pitch_yin.py` - YIN pitch tracker with steps compared, voicing, per-frame pitch CSV and a pitch wheel.
- `examples/pitch_pyin.py` - pYIN: threshold priors, candidate probabilities, 960-state HMM and Viterbi; YIN vs pYIN
  pitch and voicing strips on a noisy melody.
- `examples/chroma_key.py` - chromagram, key finding, chord templates, fifths-wheel colour and a per-frame harmony CSV.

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
- Pitch tracking (step 8, added 2026-12-20), `pitch_yin.py` 10 checks: difference identity (5e-13) and FFT form
  (1e-15); d' = 1 at 0 and 3e-15 at the period, first dip picks T not 2T; 200 clean tones worst error 16.3 cents
  integer lag, 0.42 parabola on d', 0.134 parabola on d; gross error per SNR band 25-40 / 15-25 / 5-15 dB:
  ACF 23.5 / 29.0 / 33.5, difference 22.5 / 22.0 / 33.5, d' 22.5 / 22.0 / 32.5, threshold 0.1 with the paper's
  fallback 0.0 / 0.0 / 14.5, with the first-dip-near-minimum fallback 0.0 / 0.0 / 0.5%; missing fundamental
  220.000 Hz (peak at 880 Hz); white noise d' 0.93-1.00 vs voices 0.009-0.019; a sung-like melody at 30 fps:
  voiced precision 0.985, recall 1.000, median 0.9 cents, nearest note right on 98.5% of frames; CSV and WAV
  round trips; `pitch_yin.png` inspected. Untested: real voices and instruments, polyphony, the paper's step 6,
  pYIN, a browser/AudioWorklet port.
- pYIN (step 10, added 2026-12-21), `pitch_pyin.py` 8 checks in about 15 s: Beta(2, b) threshold priors with means
  0.1003 / 0.1502 / 0.2001; a clean 220 Hz voice gets one candidate with probability 0.969, white noise 0.01 in all;
  Viterbi = brute force on a 3-state HMM; clean melody gross errors 1.1% (YIN 0.9%), voicing recall 100%, no false
  alarms; at 20 / 15 / 10 dB gross errors 1.1 / 1.6 / 0.3% vs YIN 0.7 / 0.5 / 1.0%, voicing switches 6 / 6 / 7 vs
  17 / 23 / 27 (truth 7); the mean-0.10 prior voices 0% at 10 dB, mean 0.20 84%; the C4 -> C5 leap tracked with
  no lag; 5.4 s in about 3 s. pYIN's errors are the first frames of notes, where the window spans a glide.
  Untested: real recordings, the paper's sparse Viterbi and its exact unvoiced weighting in the reference code.
- Harmony (step 9, added 2026-12-20), `chroma_key.py` 10 checks: FMP pitch bands P(76) = 119..126 ... P(39)
  empty; sines land in their pitch class (95.8%+ of energy) in any octave; the Oswego melody ranks F major 0.873,
  C 0.786, A minor 0.699, D minor 0.602, F minor 0.394 exactly; C major's profile neighbours A minor 0.650, G and F
  0.591; key of 72 synthetic I-IV-V songs: sines 71/72, 8 harmonics 69/72 (misses a fifth away), log-compressed
  64 and 55/72; A minor chords 100% of 235 frames; triads on the fifths wheel resultant >= 0.644 vs <= 0.173
  chromatic; CSV and WAV round trips; `chroma_key.png` inspected. Untested: recorded music, tuning offsets,
  drums and noise, other key profiles, a browser port.
- Syntax only (`node --check`): `p5sound-sketch.js`, inline module of `browser-visualizer.html`.
Untested: anything needing a browser or audio device - real `AnalyserNode` output (its exact window
scaling is simulated, not observed), microphone capture and constraints, `p5.sound` 0.4.x runtime
behaviour (API read from its source), Tone.js/Hydra snippets, TouchDesigner networks, and detection on real
commercial music (only synthetic tracks were scored).
