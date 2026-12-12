# Tone.js 15 and plain Web Audio

## Loading
- npm `tone` (15.1.22 checked). Browser without a bundler: `<script src="https://unpkg.com/tone@15.1.22/build/Tone.js">`
  -> global `Tone`. The ESM build (`build/esm`) has bare imports (tslib, standardized-audio-context) and needs a bundler.
- Audio starts only after a user gesture: `await Tone.start()` (Web Audio: `await ctx.resume()`) inside a click handler.

## Tone 15 API essentials (names checked against the 15.1.22 type definitions)
| Need | Code |
|---|---|
| Clock / tempo | `const t = Tone.getTransport(); t.bpm.value = 120; t.start('+0.1'); t.stop()` (the old `Tone.Transport` singleton is deprecated in favour of the getters) |
| Output | `Tone.getDestination()`, `node.toDestination()`, `node.connect(other)` |
| Current time | `Tone.now()` (context time + lookAhead) |
| Visual sync | `Tone.getDraw().schedule(() => draw(), time)` inside an audio callback -> runs on the animation frame closest to `time` |
| Instruments | `Synth, MonoSynth, FMSynth, AMSynth, DuoSynth, MembraneSynth (kicks), MetalSynth, NoiseSynth, PluckSynth, PolySynth(Voice, opts), Sampler({urls, baseUrl})` |
| Play | `synth.triggerAttackRelease('C4', '8n', time)`; PolySynth takes arrays of notes |
| Effects | `FeedbackDelay, PingPongDelay, Reverb (async IR: await reverb.ready), Freeverb, JCReverb, Chorus, Phaser, Distortion, BitCrusher, AutoFilter, Tremolo, Vibrato, PitchShift` |
| Patterns | `new Tone.Sequence(cb, values, '8n')` (null = rest, nested arrays subdivide), `new Tone.Part(cb, [[time, value], ...])` (`loop`, `loopEnd`), `new Tone.Loop(cb, '4n')`, `new Tone.Pattern(cb, notes, 'upDown')`, `transport.scheduleRepeat(cb, '16n')` |
| Analysis | `new Tone.FFT(64)` (`getValue()` dB), `Tone.Waveform(512)`, `Tone.Meter()`, `Tone.Analyser` |
| Offline render | `const buf = await Tone.Offline(({ transport }) => { ...; transport.start(); }, seconds)` -> `ToneAudioBuffer` |
| Time notation | `'4n'` quarter, `'8n.'` dotted, `'8t'` triplet, `'1m'` bar, `'0:2:0'` bars:beats:sixteenths, `'+0.5'` relative |

Callbacks receive `time` - **always pass it to `triggerAttack*`**. Never use `Tone.now()` or wall clock inside a
Sequence callback: the callback runs ~0.1 s *before* the sound (look-ahead), on the main thread.

## Sharing the context with p5.sound (p5.js 2.x)
p5.sound 0.4.x is itself built on Tone.js. Create Tone objects on p5's context:
`Tone.setContext(getAudioContext())` *before* making any Tone node; otherwise there are two AudioContexts
and nodes cannot be connected between them.

## Plain Web Audio (no library) - see `examples/webaudio-voices.js`
- Graph: `OscillatorNode / AudioBufferSourceNode -> BiquadFilterNode -> GainNode -> destination`.
  Source nodes are one-shot: create per note, `start(t)`, `stop(t_end)`; they are garbage-collected after.
- Envelopes are AudioParam automation: `setValueAtTime`, `linearRampToValueAtTime`,
  `exponentialRampToValueAtTime` (target must be > 0), `setTargetAtTime(target, start, tau)` (reaches ~95 % after 3 tau),
  `cancelScheduledValues`. Setting `.value` while automation is scheduled is ignored/unsafe.
- A GainNode's gain is 1 until the first automation event; schedule `setValueAtTime(0, t)` (the voices only
  start their sources at `t`, so this is harmless there).
- FM: connect a modulator oscillator through a gain (deviation in Hz) into `carrier.frequency`.
- Noise: fill an AudioBuffer once (seeded generator for reproducibility) and reuse it.
- A DelayNode inside a feedback cycle has a minimum delay of one render quantum (128 frames) - fine for echoes,
  too long for Karplus-Strong above ~344 Hz at 44.1 kHz; use an AudioWorklet for physical models.
- `DynamicsCompressorNode` (and Tone's Limiter/Compressor built on it) delays the signal by its look-ahead:
  measured 8.73 ms in node-web-audio-api (`test_render_node.mjs`). Keep audio-visual sync paths free of it,
  or offset visuals.

## Scheduling and visual sync (the "two clocks" pattern)
JS timers jitter by tens of ms; the audio clock does not. Run a timer every ~25 ms that schedules everything
due in the next ~100 ms at exact `ctx.currentTime`-based times (`examples/pattern-scheduler.js` does this),
push `{time, what}` into a queue, and in `requestAnimationFrame` pop items whose `time <= ctx.currentTime`
to drive visuals. Tone.js does exactly this internally (`lookAhead` 0.1 s) and exposes it as `Tone.getDraw()`.
`Draw` skips callbacks older than `expiration` (0.25 s) - in a background tab or an offline render they are dropped.

## Measured here (`test_render_node.mjs`, node-web-audio-api 2.3.0 offline)
- `adsr()` hits peak 1.000, sustain 0.501 (target 0.5), 0.025 after release; pluck 219.3 Hz for 220; FM bell
  tail 440.03 Hz; kick sweep 131 -> 50.4 Hz; hat zero-crossing rate 12.8 kHz.
- Strudel pattern -> PatternScheduler -> voices: 16/16 kicks, max timing error 0.36 ms.
- Tone 15.1.22 song via `new Tone.OfflineContext(nativeOfflineCtx)`: kicks within 3.1 ms of the beat (<= one
  128-sample render quantum), bass notes within 0.14 % of equal-tempered pitch (measured on the steady part;
  the filter-envelope attack biases any pitch estimate by ~2 % in the first 100 ms).
- `Tone.Offline()` itself failed in Node (standardized-audio-context rejects node-web-audio-api's context);
  wrapping a native OfflineAudioContext with `new Tone.OfflineContext(ctx)` + `Tone.setContext()` works.
