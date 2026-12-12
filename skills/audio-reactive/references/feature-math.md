# Feature maths, tuning and mapping

All formulas are implemented identically in `examples/features.py` and `examples/analysis.js`
(parity is checked to < 1e-6 by `scripts/verify.sh`).

## Spectrum
Magnitude spectrum of a windowed block (Hann offline, Blackman inside `AnalyserNode`), `N/2` bins,
bin `k` at `k * sr / N` Hz. Offline scaling `2/sum(w)` makes a full-scale sine read ~1.0. Absolute scale
does not matter downstream: everything is either log-compressed and peak-normalised or auto-gained.

## Band levels
`band = sqrt(mean(mag[k]^2 for k in band))` (RMS of bin magnitudes).
Default bands: bass 20-150 Hz, mid 150-2000 Hz, treble 2-16 kHz. For N bars use log-spaced edges
`f_i = fmin * (fmax/fmin)^(i/N)` (`logBandEdges()`); linear bins put 90% of bars above 2 kHz.
At fftSize 2048 / 44.1 kHz, 20-150 Hz is only ~6 bins; low bars may be empty - merge or raise fftSize.

## RMS
`sqrt(mean(x^2))` over the time-domain block. Overall loudness; good for global brightness, bad for beats
(a sustained bass note keeps RMS high).

## Spectral flux (onset detection function)
`flux_t = sum_k max(0, log(1 + C*mag_t[k]) - log(1 + C*mag_{t-1}[k]))` over the kick band.
Half-wave rectification keeps only energy *increases*; log compression makes soft and loud hits comparable.
Spectral flux is a strong magnitude-based onset function (Dixon 2006, "Onset Detection Revisited").

**Pick the kick band at the attack, not the sub.** Reproduce with `examples/flux_band_experiment.py`
(verify.sh step 2c). On `make_test_wav.py` (55 Hz drone, kick sweeping 150->48 Hz) the ratio
weakest-kick-peak / strongest-non-kick-peak is 1.2-2.2 for 30-150 Hz and 0.75-1.35 for 40-120 Hz (the kick
tail beats against the drone at ~7 Hz and the flux sees that modulation as onsets), but 6.9-11.5 for
70-160 Hz. 100-200 Hz scores even higher on this track only because its snares land on kick beats - real
snares/toms live there, so do not copy that. Defaults: band 70-160 Hz, C = 10.
Snare/clap: flux over 1-5 kHz; hats: > 6 kHz.

## Adaptive threshold (causal, real-time safe)
1. Normalise: `f = flux / peak`, `peak = max(flux, peak * exp(-1/(peakS*fps)))` (peakS = 4 s).
2. Over the last `winS` = 1 s of `f` (excluding now): `thr = median + k*meanAbsDev + delta`, k = 1.5, delta = 0.1.
3. Onset if `f > thr` and `f >= f_prev` (rising) and at least `refractoryS` = 0.1 s since the last onset.
Tuning: missed soft hits -> lower `delta`; doubles -> raise `refractoryS` (max ~60 % of the shortest
inter-onset interval); false hits in busy passages -> raise `k`. The first frames cannot fire (no history),
which is why the kick at t = 0 is the one miss in the test (recall 35/36).
Latency: real-time detection is at best one analysis frame late (16.7 ms @ 60 fps) plus half the FFT window.

## Envelope follower (attack / release)
`env += (x - env) * (x > env ? a_att : a_rel)`, `a = 1 - exp(-1/(tau * fps))`.
Typical: attack 5-20 ms (snappy), release 150-400 ms. Feed it the onset impulses (punchy size/flash) or a band
level (smooth glow). At 30 fps, attack < 33 ms is effectively instantaneous.

## Auto-gain / normalisation
`y = x / max(x, peak * decay, floor)`, decay from a 3-10 s hold. Makes a quiet room mic and a club PA both
use the full 0..1 range. Keep `floor` above the noise floor or silence gets amplified to 1.
Alternatives: dB window `(20*log10(x) - minDb) / (maxDb - minDb)` (stable, needs calibration), or
percentile normalisation offline (`x / percentile(x, 98)`).

## Mapping strategies (feature -> visual)
| Feature | Good targets | Avoid |
|---|---|---|
| onset impulse -> env (fast attack) | scale pops, flashes, camera cuts, particle bursts, palette steps | continuous position (jitter) |
| bass_n (smoothed) | size, glow, background lightness, displacement amount | hue (looks random) |
| mid_n | stroke weight, density, rotation speed | |
| treble_n | sparkle, noise amplitude, edge detail, high-frequency texture | big geometry (flickers) |
| beat_phase 0..1 | LFOs locked to tempo: `sin(2*pi*phase)`, step sequencing, quantised cuts | |
| BPM | camera move durations = n beats, `frames_per_beat = fps*60/bpm` | |

- Shape responses: `pow(x, gamma)` (gamma 2 = only loud parts show), `smoothstep(lo, hi, x)`, ease the
  envelope not the raw value. Clamp after gain.
- Use *different* time constants per target: fast for flashes, slow for colour, slower for camera.
- Quantise visual events to beats: trigger on onsets but snap scheduled changes to `beat_phase` wrap.

## Tempo and beat phase
BPM by autocorrelation of the flux curve, searched in one octave (80-160 BPM) because autocorrelation cannot
tell 60 from 120 from 240; double/halve if you know the genre. Parabolic interpolation around the best lag
recovers sub-frame precision (113/126/139 BPM test tracks: estimates 112.7 / 127.3 / 138.6 at 30 fps).
Beat phase: choose the offset whose beat grid collects the most flux, then `phase = ((t - t0)/period) mod 1`.
With a DAW or Tone.js Transport you *know* the BPM - use it instead of estimating.

## Offline (rendered video) pipeline
`WAV -> features.py (CSV, one row per video frame) -> renderer reads row[frame] -> PNG frames -> ffmpeg mux`.
Frame `i` uses audio centred on `i/fps`, so picture and sound line up after muxing (no latency at all).
Any renderer can consume the CSV: p5 (`loadTable`), three.js, Blender (Python driver), TouchDesigner
(`File In DAT`), After Effects (convert to keyframes). Always render from frame index, never wall-clock time.
