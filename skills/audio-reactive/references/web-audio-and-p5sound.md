# Getting audio data: Web Audio, p5.sound 2.x, Tone.js, Hydra, TouchDesigner

## Web Audio API (`AnalyserNode`) - facts that matter
| Property / method | Fact (MDN) | Practical consequence |
|---|---|---|
| `fftSize` | power of 2, 32..32768, default 2048 | 2048 @ 48 kHz = 23.4 Hz bins; 4096 if you need to separate kick from sub |
| `frequencyBinCount` | `fftSize / 2` | size of the frequency arrays |
| `getByteFrequencyData(u8)` | dB values mapped to 0..255, bins spread linearly 0..Nyquist | `minDecibels`/`maxDecibels` (defaults -100 / -30) set the mapping; convert back with `byteToMag()` |
| `getFloatFrequencyData(f32)` | dB per bin | `dbToMag()` for linear |
| `getFloatTimeDomainData(f32)` | `fftSize` samples, nominal -1..1 (can exceed) | RMS / waveform drawing |
| `smoothingTimeConstant` | 0..1, default 0.8; averages with the previous frame (Blackman window, smoothing applied to the frequency data only) | **Set 0 for onset detection** and smooth yourself (attack/release); 0.8 is fine for pretty bars |

Graph: `source -> analyser` (analyser needs no connection to `destination` to work). For a file you also want
to hear: `src.connect(analyser); src.connect(ctx.destination)`. For a mic: **never** connect to destination
(feedback).

```js
// inside a click handler (autoplay policy: "create or resume context from inside a user gesture")
const ctx = new AudioContext();
const analyser = Object.assign(ctx.createAnalyser(), { fftSize: 2048, smoothingTimeConstant: 0 });
const stream = await navigator.mediaDevices.getUserMedia({
  audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
ctx.createMediaStreamSource(stream).connect(analyser);
const bytes = new Uint8Array(analyser.frequencyBinCount), wave = new Float32Array(analyser.fftSize);
// per animation frame:
analyser.getByteFrequencyData(bytes); analyser.getFloatTimeDomainData(wave);
```
- `getUserMedia` needs a secure context: HTTPS, `localhost`, or `file://` (but ES module imports fail on
  `file://`, so serve with `python3 -m http.server`). Errors: `NotAllowedError` (denied / insecure),
  `NotFoundError` (no device).
- Speech-oriented processing (`echoCancellation`, `noiseSuppression`, `autoGainControl`) is designed for
  calls; turn it off for music or your band levels pump. These are constraint names on
  `MediaTrackConstraints`; whether a browser honours `false` varies - check `track.getSettings()`.
- `AudioContext.state` starts `suspended` if created outside a gesture; call `ctx.resume()` in the click.

### Offline in the browser
To pre-analyse a whole file (for a rendered piece or a timeline UI), `decodeAudioData` the file and run
`fftMag()` from `examples/analysis.js` over the channel data at your video fps - exactly what
`test_analysis_node.mjs` does in Node. Do not rely on `AnalyserNode` inside an `OfflineAudioContext` for
frame-accurate features; your own FFT over the samples is deterministic.

## p5.sound for p5.js 2.x (`p5.sound.js` 0.4.x, built on Tone.js)
The p5.sound shipped for p5.js 2 is a rewrite (`processing/p5.sound.js`, npm `p5.sound`, 0.4.2 at time of
writing). Read from its source/reference:
- `new p5.FFT(size)` - size 16..1024, **default 32**. `analyze()` returns a `Float32Array(size)` of
  **linear 0..1** magnitudes (Tone `FFT` with `normalRange: true`), `waveform()` returns samples.
  The underlying analyser `fftSize` is `2 * size`, so bin `k` is at `k * sampleRate / (2 * size)` Hz.
- **No `getEnergy()`, `getCentroid()`, `linAverages()`** (p5.sound 1.x had them). Compute bands yourself
  (`bandEnergy()` in `examples/p5sound-sketch.js`).
- `new p5.Amplitude(smoothing)`, `getLevel()` (0..1), `smooth(s)`. Connect explicitly: `src.connect(amp)`.
- `new p5.AudioIn()`, `start()`, `stop()`. `userStartAudio()` resumes the context from a gesture.
- `loadSound()` is awaited in `async function setup()` (p5 2.x has no `preload`).
- Every p5.sound node connects its output to the speakers when constructed. For the mic call
  `mic.disconnect()` before `mic.connect(fft)`. (Read from the 0.4.2 source; the reference example omits it.)
- `getAudioContext()` returns the shared `AudioContext`; `Tone.setContext(getAudioContext())` before
  creating Tone objects lets the two libraries be patched together.
- For p5.js 1.x sketches the old `p5.sound` (with `getEnergy('bass')`, 0..255 `analyze()`) still applies -
  check which one the page loads before copying code.

## Tone.js (v15)
`new Tone.FFT(size)` (16..16384; `getValue()` = dB per bin unless `normalRange: true`),
`new Tone.Meter({ normalRange: true, smoothing })`, `new Tone.Waveform(size)`. Connect: `player.connect(fft)`.
Sync visuals to musical time with `Tone.getTransport()` and `Tone.getDraw().schedule(cb, time)` - see the
sound-and-livecoding skill.

## Hydra
`a.fft[i]` (Meyda FFT of the mic), `a.setBins(n)`, `a.setSmooth(0..1)`, `a.setCutoff(x)`, `a.setScale(x)`,
`a.show()`. Use inside arrow functions: `osc(10, 0, () => a.fft[0] * 4).out()`.

## TouchDesigner (pointers only, not tested here)
- `Audio Device In CHOP` / `Audio File In CHOP` -> `Audio Spectrum CHOP` (FFT; its Frequency <->
  Logarithmic slider remaps bins toward log spacing) -> `Analyze CHOP` (Average / RMS / Maximum over a
  band you `Trim`/`Select`) -> `Lag CHOP` or `Filter CHOP` for attack/release -> `Math CHOP` (range) ->
  export to TOP/SOP parameters.
- Kick detection: `Audio Filter CHOP` (low-pass/band-pass ~70-160 Hz) -> `Analyze` (RMS) ->
  `Slope CHOP` (rising edge = flux) -> `Trigger CHOP` (threshold, attack/release) -> `Count`.
- Derivative's palette component **audioAnalysis** outputs low/mid/high, spectral centroid, kick, snare and
  rhythm channels - fastest start.
- Offline/rendered: drive TD with the `features.csv` from this skill via a `File In DAT` -> `DAT to CHOP`,
  indexed by `absTime.frame` (not wall time).
