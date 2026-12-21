# Sources actually read (2026-12)

## Web Audio API (MDN)
- https://developer.mozilla.org/en-US/docs/Web/API/AnalyserNode - properties/methods list, drawing example.
- https://developer.mozilla.org/en-US/docs/Web/API/AnalyserNode/fftSize - power of 2 in 32..32768, default 2048, IndexSizeError.
- https://developer.mozilla.org/en-US/docs/Web/API/AnalyserNode/getByteFrequencyData - 0..255 dB scale, bins linear 0..Nyquist, array sizing.
- https://developer.mozilla.org/docs/Web/API/AnalyserNode/smoothingTimeConstant - default 0.8, range 0..1, Blackman window, affects frequency data only.
- https://developer.mozilla.org/en-US/docs/Web/API/AnalyserNode/getFloatTimeDomainData - fftSize samples, nominal -1..1.
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Best_practices - autoplay policy, `suspended` state, `resume()` in a click.
- https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia - secure context, permission, NotAllowedError/NotFoundError.
- https://developer.mozilla.org/en-US/docs/Web/API/MediaTrackConstraints - echoCancellation / noiseSuppression / autoGainControl.

## p5.sound (p5.js 2.x)
- https://p5js.org/reference/p5.sound/ - current class/function list (FFT: analyze, waveform; Amplitude: getLevel, setInput, smooth; userStartAudio, getAudioContext).
- https://p5js.org/reference/p5.sound/p5.FFT/ - size 16..1024, default 32.
- https://p5js.org/reference/p5.sound/p5.Amplitude - constructor smoothing, methods.
- https://p5js.org/reference/p5.FFT/getEnergy - legacy p5.sound 1.x method (bass/lowMid/mid/highMid/treble), not in 0.4.x.
- https://www.github.com/processing/p5.sound.js - rewrite on Tone.js, works with p5.js 1 and 2.
- npm package `p5.sound@0.4.2` (`dist/p5.sound.js`, fetched with `npm pack`) - read: `p5.FFT` uses Tone FFT with `normalRange: true`, analyser `fftSize = 2*size`; every p5soundNode output connects to `ctx.destination`; `getAudioContext()` docs recommend `Tone.setContext(getAudioContext())`.

## Other libraries
- npm package `tone@15.1.22` type declarations (`build/esm/index.d.ts`, `component/analysis/FFT.d.ts`) - `getTransport`, `getDraw`, `FFT` size 16..16384, dB or normalRange.
- https://unpkg.com/tone@15.0.4/README.md - `Tone.start()`, `toDestination`, `setContext`.
- https://hydra.ojack.xyz/docs/docs/learning/interactivity/audio/ - `a.fft`, `setBins`, `setSmooth`, `setCutoff`, `setScale`, `show`.

## TouchDesigner
- https://docs.derivative.ca/CHOP - CHOP index (Audio Spectrum, Analyze, Lag, Math, Trigger, OSC In ...).
- https://derivative.ca/UserGuide/Palette:audioAnalysis - palette outputs low/mid/high, centroid, kick, snare, rhythm.
- https://forum.derivative.ca/t/how-does-the-audio-spectrum-chop-logarithmic-scaling-work/235742 - Frequency <-> Logarithmic slider behaviour.

## Onset detection
- https://dafx.de/paper-archive/details/_kscRgr98aSFW4l-j1YJuA - Dixon, "Onset Detection Revisited", DAFx 2006: spectral flux performs comparably to phase/complex-domain methods.

## Pitch tracking (2026-12-20)
- https://cagnazzo.wp.imt.fr/files/2013/05/2002_JASA_YIN.pdf - A. de Cheveigne and H. Kawahara, "YIN, a fundamental
  frequency estimator for speech and music" (JASA 111(4), 2002): ACF, difference function and its ACF identity,
  cumulative mean normalised difference, absolute threshold 0.1 with global-minimum fallback, parabolic
  interpolation on the raw difference, best local estimate, Table I gross errors 10.0 -> 0.50%, 25 ms window.

- https://core.ac.uk/download/30696897.pdf (2026-12-21) - M. Mauch and S. Dixon, "pYIN: a fundamental frequency
  estimator using probabilistic threshold distributions" (ICASSP 2014): Beta threshold priors with means 0.10 / 0.15 /
  0.20 over 100 thresholds, p_a = 0.01 for the global-minimum fallback, leftover mass = unvoiced; HMM with 480 bins of
  10 cents from 55 Hz, voiced and unvoiced copies, 0.99 voicing stay, triangular pitch steps of at most 25 bins;
  Viterbi; recall, octave error and voicing figures against YIN. Nothing copied.
- https://essentia.upf.edu/reference/std_PitchYinProbabilistic.html (2026-12-21) - Essentia's PitchYinProbabilistic:
  frame 2048, hop 256, low-RMS threshold, outputs pitch and voiced probability, citing the paper.

## Chroma, key and chords (2026-12-20)
- https://audiolabs-erlangen.de/resources/MIR/FMP/C3/C3S1_SpecLogFreq-Chromagram.html - FMP notebook (Zalkow and
  Mueller): F_pitch(p), the bin set P(p), log-frequency spectrogram, chroma by p mod 12, empty low-pitch bands.
- https://music-computing.github.io/amads/_autosummary/amads.pitch.key.profiles.html - AMADS key-profile docs:
  Krumhansl-Kessler major/minor values (and Temperley, Aarden profiles), from the tonic.
- https://www.cs.oswego.edu/~sjenks/COG316/keyKrum/Krumhansl1 - course page: the same profile values and a worked
  Krumhansl-Schmuckler example (F major 0.873, C major 0.786, A minor 0.699, D minor 0.602, F minor 0.394).
- https://music.informatics.indiana.edu/courses/I546/pdf/temperley.pdf - D. Temperley, "A Bayesian Key-Finding
  Model": the Krumhansl-Schmuckler idea (durations per pitch class correlated with key profiles); read, not run.
- https://essentia.upf.edu/reference/std_Key.html - Essentia Key reference: profile families (krumhansl,
  temperley, edma, bgate, ...); not used.
