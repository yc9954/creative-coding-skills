---
name: sound-and-livecoding
description: Makes sound and music for creative-coding work and links it to visuals - Tone.js 15 (Transport, synths, Sequence/Part, effects, Draw sync, offline render), plain Web Audio synthesis (envelopes, subtractive, FM, drums, look-ahead scheduling), Strudel/TidalCycles mini-notation and patterns, Hydra live-coded visuals with audio FFT, SuperCollider (SynthDef, Pbind, OSCdef), Sonic Pi live_loops, Max/MSP and Pure Data pointers, text-to-MIDI languages Melrose and Handel exported to .mid, and OSC/WebSocket/Web MIDI bridges so sound engines drive TouchDesigner, p5.js or shaders in sync; LiveCodeLab (play patterns) and Shelly-style playgrounds. Use when the user says "Tone.js", "Web Audio synth", "sequencer", "generative music", "algorithmic music", "live coding", "algorave", "Strudel", "TidalCycles", "Hydra", "SuperCollider", "Sonic Pi", "Max/MSP", "Pure Data", "Melrose", "Handel", "LiveCodeLab", "Shelly", "MIDI file", "oscilloscope music", "XY audio", "Karplus-Strong", "plucked string", "physical modelling", "FM synthesis", "Chowning", "Bessel sidebands", "feedback FM", "granular synthesis", "grain cloud", "granular time stretch", "additive synthesis", "Risset bell", "band-limited oscillator", "Gibbs", "Moog ladder", "resonant filter", "subtractive synthesis", "self-oscillation", "reverb", "Schroeder allpass", "feedback delay network", "FDN", "JCRev", "T60", "vocoder", "channel vocoder", "robot voice", "modal synthesis", "struck bar", "drum modes", "xylophone", "phase vocoder", "time stretch", "pitch shift", "state-variable filter", "SVF", "Chamberlin filter", "resonant bandpass sweep", "Shepard tone", "Risset glissando", "endless rising pitch", "auditory illusion", "OSC", "MIDI controller", "sync sound and visuals", "PolyBLEP", "band-limited oscillator", "aliasing", "antiderivative antialiasing", "ADAA", "waveshaping", "hard clipping distortion", "wavetable synthesis", "wavetable oscillator", "mipmapped wavetables", "table interpolation", "웨이브테이블", "Markov chain melody", "Markov music", "n-gram music generation", "마르코프 체인 작곡", "사운드", "생성 음악", "라이브 코딩", "신스", "시퀀서", "오실로스코프", "셰퍼드 음".
---

# Sound and live coding

## When to use
- Making the sound itself: a generative soundtrack for a sketch, a sequencer, a live-coding set, an
  installation's sound engine, or sound that must stay in sync with visuals.
- Not for analysing existing audio to drive visuals (FFT, beat detection, music videos) -> audio-reactive skill.
  Camera input -> computer-vision-input skill.

## Quick start
Browser (serve over http next to the modules; audio starts on a click):
```bash
cp examples/*.js examples/tone-sequencer.html examples/strudel-groove.html examples/hydra-audio.html ./
python3 -m http.server 8000   # /tone-sequencer.html, /strudel-groove.html, /hydra-audio.html (mic)
```
Offline render + measurement in Node (what `verify.sh` runs):
```bash
mkdir deps && cp scripts/package.json deps/ && (cd deps && npm install)
cd examples && node test_render_node.mjs ../deps /tmp/out && python3 spectrogram.py /tmp/out/s.png /tmp/out/tone_song.wav
```
TidalCycles patterns without sound: `bash examples/tidal/run_tidal.sh <strudelDepsDir> out.png` (needs
`apt-get install ghc libghc-colour-dev`) compiles against tidal-core, checks it and compares it with Strudel.
Sonic Pi without its GUI or a sound card: `python3 -I examples/sonicpi/run_sonicpi.py --png out.png` (needs
`apt-get install sonic-pi-server jackd2`) runs `checks.rb` and `piece.rb` on the headless server and measures them.
SuperCollider without an audio device: `sclang examples/supercollider/nrt_pbind.scd out.wav 7` turns a Pbind
into a Score and renders it with `scsynth -N` (non-realtime). Live OSC sketch: `examples/supercollider-osc.scd`;
Sonic Pi: `examples/sonicpi-osc.rb` (open them in their editors).
Run-as-you-type playgrounds (LiveCodeLab-style 3D language, Shelly-style turtle; node only):
```bash
cd examples/livecode-playgrounds && node lcl-render.mjs orbit-ring.lcl /tmp/lcl.png && node turtle-render.mjs garden.turtle /tmp/turtle.png
node lcl-sound.mjs drum-loop.lcl /tmp/loop.wav /tmp/loop.png --edit 4.3:drum-loop-b.lcl   # play/bpm patterns -> WAV
```

## Workflow
1. **Pick the engine** (`references/supercollider-sonicpi-max-pd.md` "Choosing"): web sketch -> Tone.js or
   plain Web Audio; pattern live coding in a browser -> Strudel + Hydra; installation/deep synthesis ->
   SuperCollider; teaching/quick sets -> Sonic Pi; patching/hardware -> Max or Pd.
2. **Start audio on a user gesture** (`Tone.start()`, `ctx.resume()`, Strudel `.play()` in a click).
3. **Schedule on the audio clock**: every note gets an explicit time (`triggerAttackRelease(n, d, time)`,
   `osc.start(t)`); timers only look ahead (~25 ms tick, ~100 ms window).
4. **Drive visuals from the same events**: `Tone.getDraw().schedule(fn, time)`, `PatternScheduler` queue,
   or `pattern.queryArc()` per frame. Across programs: OSC/WebSocket with latency compensation.
5. **Mix with headroom** (peaks < 1) without putting compressors in the sync path (they add look-ahead delay).
6. **Render offline** when the piece is fixed: `Tone.Offline` / `OfflineAudioContext` -> WAV -> mux with
   frames (see the audio-reactive skill for the ffmpeg step).

## Core patterns
```js
// Tone.js 15 (examples/tone-song.js): Sequence + Part + Draw, Tone passed in so it runs in browser and Node
const seq = new Tone.Sequence((time, note) => {
  synth.triggerAttackRelease(note, '16n', time);
  Tone.getDraw().schedule(() => flash(note), time);     // visual on the frame the note is heard
}, ['C2', null, 'Eb2', 'G1'], '8n').start(0);
Tone.getTransport().bpm.value = 120; Tone.getTransport().start();
```
```js
// Strudel as a pattern engine for your own voices/visuals (examples/pattern-scheduler.js, strudel-groove.js)
const pat = stack(s('bd*4'), s('~ sd ~ sd'), note('<c2 c2 eb2 g1>*8').s('pluck'));
const sch = new PatternScheduler(ctx, pat, { cps: 0.5, play: voiceFor(ctx, out) }); sch.start();
// in draw(): sch.activeAt(sch.cycleAt(ctx.currentTime)) -> haps sounding now
```
```js
// Hydra, non-global, mic FFT (examples/hydra-sketches.js)
osc(20, 0.05, () => a.fft[0] * 2).kaleid(() => 3 + Math.floor(a.fft[1] * 5)).out(o0);
```
Plain Web Audio voices (`examples/webaudio-voices.js`): `kick` (150->50 Hz sine drop), `hat` (high-passed
seeded noise), `pluck` (detuned saws -> resonant low-pass with envelope -> ADSR), `fmBell` (2-op FM, ratio 3.5).
Mini-notation cheat sheet with verified timings: `references/strudel-tidal.md`.
```bash
# music as text -> .mid with no sound card (references/text-to-midi-languages.md)
/tmp/melrose-export -var song -o song.mid examples/melrose/progression.mel        # Melrose: progression('c','ii V I'), tracks
node scripts/handel-to-midi.mjs <deps> examples/handel/arpeggio.handel out.mid  # Handel: chunks + run ... with bpm, loop
python3 examples/midi_pianoroll.py roll.png song.mid out.mid                     # check notes / draw a piano roll
```

Oscilloscope music (`examples/oscilloscope_music.py`, notes in `references/oscilloscope-music.md`): the left
channel drives X and the right drives Y, so a stereo WAV draws on a scope in XY mode. Resample each path
by length for even brightness, order strokes to shorten travel and give travel 1-2 samples, keep each
frame at zero mean, and remember the pitch you hear is the redraw rate (SR / samples per frame).
```bash
python3 examples/oscilloscope_music.py --out osc.png --wav xy.wav   # 10 checks, 4 s demo WAV, phosphor PNG
```

Shepard tones and the Risset glissando (`examples/shepard_tones.py`): sines an octave apart under a
raised-cosine envelope over log frequency (zero at both ends). Step the stack up 12 semitones and you are
back at the start; glide every partial up one octave per few seconds, wrapping at the silent top, and the
pitch seems to rise forever. Integrate frequency into phase (cumsum) for the glide so nothing clicks.
```bash
python3 examples/shepard_tones.py --out shepard.png --wav shepard.wav   # 10 checks, scale + 12 s glissando
```

Karplus-Strong plucked strings (`examples/karplus_strong.py`): a noise burst of N samples circulating
through y[n] = rho ((1 - S) y[n-N] + S y[n-N-1]); pitch fs / (N + S), every partial loses rho |(1 - S) + S e^-iw|
per period so high ones die first. Tune with a first-order allpass, colour the pluck with a pick-position
comb and a pick-direction lowpass on the burst. Rendered offline, so any pitch works (Web Audio needs an
AudioWorklet above ~344 Hz).
```bash
python3 examples/karplus_strong.py --out ks.png --wav pluck.wav   # 11 checks, tuned 8-note melody
```

FM synthesis (Chowning, `examples/fm_synthesis.py`): sin(2 pi fc t + I sin(2 pi fm t)) puts components at
fc + n fm with amplitude J_n(I) (Bessel functions, computed here from Bessel's integral without scipy). About
I + 1 sidebands per side matter, so the band is about 2 fm (I + 1); components below 0 Hz fold back with a
sign flip for sines. fc:fm = 1 gives harmonics, irrational ratios give bells. Brass = 400 Hz, ratio 1, index 5
riding the amplitude envelope (brighter when louder); feedback FM turns a sine toward a sawtooth.
```bash
python3 examples/fm_synthesis.py --out fm.png --wav fm.wav   # 10 checks, brass/woodwind/bassoon/clarinet notes
```

Granular synthesis (`examples/granular.py`): sound from short enveloped grains, typically 10 to 30 ms at hundreds
to thousands per second. Shorter grains and steeper envelopes spread wider in frequency; equal grains at a steady
rate (quasi-synchronous) give amplitude modulation, grains at random times (asynchronous) give clouds whose level
grows with the square root of density. Granulating a recording stretches time without changing pitch (read
position advances slower than output) or shifts pitch at the same length (read each grain faster); scatter the
read positions a little ("spray") or the result comes out of tune.
```bash
python3 examples/granular.py --out granular.png --wav cloud.wav   # 12 checks, 6 s cloud + x3 stretched phrase
```

Additive synthesis (`examples/additive.py`): sum sine partials, each with its own frequency, amplitude and
envelope. Square, sawtooth and triangle come from their Fourier series with every harmonic below Nyquist, so
nothing aliases (a naive 1760 Hz saw at 22.05 kHz puts 9% of its power off the harmonic grid). Phases change
the wave's shape and peak, not its spectrum. Risset's bell: 11 inharmonic partials (ratios from the CCRMA
guide), higher ones shorter, and the close pairs .56/.563 and .92/.923 beat at 0.003 f. Bin-centred partials
can come from one inverse FFT.
```bash
python3 examples/additive.py --out additive.png --wav bell.wav   # 11 checks, 3 waves + 3 bells
```

Moog ladder and subtractive synthesis (`examples/moog_ladder.py`): four one-pole low-passes with the output fed
back by k. Linear model H = G^4 / (1 + k G^4): -12 dB at the cutoff with k = 0, -24 dB/octave above it, a
resonant peak as k rises, DC gain 1/(1 + k), self-oscillation at k = 4 (our derivation). Digitally, Huovilainen's
stage y += g (x - y) with a unit-delay feedback rings sharp of Fc, so build a tuning table (solve g for a 180
degree loop at Fc); tanh in each stage bounds the oscillation and adds odd harmonics with drive.
```bash
python3 examples/moog_ladder.py --out ladder.png --wav ladder.wav   # 12 checks, cutoff sweep + self-oscillating note
```

Artificial reverb (`examples/reverb.py`): Schroeder allpasses (g + z^-N)/(1 + g z^-N) spread echoes without
colouring the spectrum; feedback combs set the decay but colour it ((1 + g)/(1 - g) peak to trough). An FDN feeds
N delay lines back through an orthogonal matrix (Householder I - (2/N) 1 1^T needs only a sum per sample); give
each line g = 10^(-3M/(fs T60)) for a chosen decay, a one-pole loss filter for brighter-dies-sooner, coprime
delays totalling at least 0.15 T60 fs samples, and different output sign patterns for a stereo pair.
```bash
python3 examples/reverb.py --out reverb.png --wav reverb.wav   # 12 checks, dry clicks, FDN, JCRev
```

Channel vocoder (`examples/vocoder.py`): split the voice (modulator) into 8 to 20 bands, follow each band's
level (rectify + one-pole), run the synth (carrier) through the same bands, normalise each carrier band and scale
it by the voice's level, then sum. The voice's pitch is gone and the carrier's (a chord, say) takes over; more
bands track the voice's spectrum better; mix noise into the carrier or the s sounds vanish. 16 bands x 50 frames/s
x 8 bits is 6.4 kbit/s of envelope data.
```bash
python3 examples/vocoder.py --out vocoder.png --wav vocoder.wav   # 9 checks, synthetic voice, chord, vocoded chord
```

Modal synthesis (`examples/modal.py`): a struck object as a sum of decaying sines, one two-pole resonator per mode.
Free-free bar modes sit at (x_n/x_1)^2 with cos x cosh x = 1 (1, 2.756, 5.404, 8.933, 13.34, 18.64); a circular
drum's at Bessel roots over 2.4048 (1, 1.594, 2.136, 2.296, ...). Weight each mode by its shape at the strike point:
the middle of a bar misses modes 2 and 4, the center of a drum rings only the m = 0 modes. Measured tables (the
Csound manual's xylophone, tabla, bowls, wine glass) drop straight in.
```bash
python3 examples/modal.py --out modal.png --wav modal.wav   # 11 checks, 4 s bar-and-drum phrase
```

Phase vocoder (`examples/phase_vocoder.py`): read Hann frames every a_a = a_s / alpha samples, write them every
a_s = N/4, and advance each bin's phase by a_s times its instantaneous frequency (bin centre plus the wrapped
phase step over a_a). Lock the bins around each spectral peak to the peak's phase rotation (identity phase
locking, Laroche-Dolson) to keep partials clean. Pitch shift = stretch by r, then resample by r.
```bash
python3 examples/phase_vocoder.py --out pv.png --wav stretched.wav   # 10 checks, x2 stretch and +4 semitones
```

State-variable filter (`examples/svf.py`): two integrators in a loop give lowpass, bandpass and highpass at once;
hp + lp is a notch, hp + lp + bp/Q an allpass. Chamberlin's form (lp += K bp; hp = x - lp - bp/Q; bp += K hp,
K = 2 sin(pi f/fs)) is cheap but drifts sharp up high and goes unstable once K >= sqrt(1/Q^2 + 4) - 1/Q. The
trapezoidal form (K = tan(pi f/fs), hp = (x - (1/Q + K) s_bp - s_lp) / (1 + K/Q + K^2)) is the bilinear transform
of the analog SVF: exact peaks, stable at any cutoff, safe to sweep every sample.
```bash
python3 examples/svf.py --out svf.png --wav svf.wav   # 10 checks, bandpass noise sweep + lowpass wah
```

Aliasing (`examples/antialiasing.py`): a naive saw, square or hard clipper makes harmonics above Nyquist that fold
back as inharmonic tones. PolyBLEP oscillators add a two-sample correction at each jump (after the jump
h * -(1 - d)^2 / 2, before it h * (1 - e)^2 / 2, with d and e the fractional distances, h the step height); the
result is exactly the ideal wave filtered by a 2-sample triangle. ADAA for a waveshaper f replaces f(x[n]) by
(F1(x[n]) - F1(x[n-1])) / (x[n] - x[n-1]) with F1' = f (fallback f of the midpoint when the inputs are close);
second order uses F2'' = f. Both are cheap; pair ADAA with 2x oversampling for drive.
```bash
python3 examples/antialiasing.py --out antialiasing.png --wav antialiasing.wav   # 11 checks, naive vs PolyBLEP sweeps, plain vs ADAA clipping
```

Wavetables (`examples/wavetable.py`): store one period, read it with a phase accumulator in float64, and
interpolate: 1-point (truncate), 2-point (linear) or Puckette's 4-point cubic with guard points (1 before, 2 after)
so the lookup never wraps. Error falls 6 / 12 / 24 dB per doubling of the table. For bright waves keep one
band-limited table per octave (harmonics below Nyquist at the octave's top note) and crossfade toward the next,
duller table across the octave; morphing is a plain crossfade of tables.
```bash
python3 examples/wavetable.py --out wavetable.png --wav sweep.wav   # 10 checks, error vs table size, mipmap vs one table
```

Markov melodies (`examples/markov_melody.py`): count, for every context of the last k notes, which note
came next in the source tunes; generate by drawing the next note with those counts as weights. Learn pitch and
rhythm as separate chains; learn each tune on its own (joining them invents transitions); back off to a lower
order when a context has no successor; write a type-0 MIDI file.
```bash
python3 examples/markov_melody.py --out markov_melody.png --mid tune.mid   # 10 checks, orders 0..5
```

## Gotchas
- No sound before a user gesture; a page that "works on reload" may just have had a click earlier.
- Inside Tone callbacks use the `time` argument; `Tone.now()`/`Date.now()` there makes sloppy timing.
- `Tone.Transport`, `Tone.Destination`, `Tone.Draw` are deprecated - use `getTransport()` etc.
- With p5.sound (p5 2.x) call `Tone.setContext(getAudioContext())` before creating Tone nodes.
- `exponentialRampToValueAtTime` cannot reach 0; ramp to 0.001 or use `setTargetAtTime`.
- A DelayNode in a feedback loop is at least 128 frames - no Karplus-Strong above ~344 Hz without an AudioWorklet.
- Karplus-Strong tuning: the allpass coefficient (1 - d)/(1 + d) gives delay d only as f -> 0 (439.76 Hz, about 1 cent flat, at
  440 Hz with N = 49); solve C for the phase delay at the note itself. Measure pitch by maximising the windowed
  DTFT, not by parabolic autocorrelation, which is biased unless the period is near a half sample.
- Markov melodies: order 2 is the useful middle on a two-tune corpus (46% of 6-note runs copied, 0.59 bits per
  note); orders 3 and 4 copied 71-86% and, in all 50 runs, ended stuck repeating the closing "60 55 60" figure of
  Frere Jacques for good, an absorbing loop of the chain; order 5 copied 95% but hit dead ends, backed off and
  escaped. Watch for loops (cap repeats or mix orders) rather than only raising the order.
- Wavetables: one full-band table is not a band-limited oscillator. A 2048-point saw with 1023 harmonics had
  non-harmonic power of -21, -15 and -11 dB at 330, 1244 and 3520 Hz; octave mipmaps brought it to -72, -68 and
  -80 dB. Switching tables at an octave border without a crossfade jumps the spectral centroid by 2.6 kHz at
  1280 Hz (59 Hz with it). Band-limited saws overshoot to about 1.17 (Gibbs): leave headroom.
- PolyBLEP's gain is all below the top octave: aliases under 5 kHz drop 38-46 dB, but near Nyquist only about
  8 dB, because the triangle passes sinc^2(1/2) = -7.8 dB there, and real harmonics droop the same way (-6.8 dB at
  22.4 kHz). Use a higher-order BLEP or oversample when the top octave matters. ADAA adds 0.5 (first order) or 1
  (second order) sample of delay and a cos(pi f/fs) droop; subtract it inside feedback loops and filters.
- SVF numbers in print need checking: the Chamberlin stability bound as we read it in the Lazzarini-Timoney paper
  is negative at Q = 0.7, while the poles say K < sqrt(1/Q^2 + 4) - 1/Q (1.029 there); and with
  D = s^2 + (K/Q) s + K^2 a Butterworth needs Q = 1/sqrt(2), not sqrt(2) (+3 dB at the corner).
- Phase vocoder timing: centre analysis frame k on input sample k a_a and synthesis frame k on output sample
  k a_s (pad and trim by N/2). Padding the input by a whole frame shifted a stretched chirp 13 Hz flat at x2
  (our measurement). Clicks still smear (0.4 ms -> 23.5 ms at x2); onset handling is a separate fix.
- Modal ratio tables disagree: Perry Cook's slides give a bar's second mode as 2.765, but cos x cosh x = 1 gives
  2.7565 (the Csound table's 2.756), and the Csound "uniform aluminum bar" upper modes sit 0.2-0.8% above the
  ideal beam. Use the computed ratios for an ideal bar and measured tables only for the named instrument.
- Vocoder carrier: a dark synth (nothing above 3 kHz) turns a voice's s sounds into silence (0% of the
  hiss band, our measurement); 30% noise in the carrier brings it back to 84%. Normalise each carrier band by its
  own envelope or the carrier's spectral tilt fights the voice's.
- Measuring reverb time per band: a brick-wall FFT band filter rings for seconds and made a 1.8 s FDN read
  5.7 s in 100-500 Hz; use a smooth (Hann over log frequency) band before fitting the energy decay curve.
  JCRev's four combs are feedback combs, though a page writes them as g + z^-N; their gains give one shared
  T60 (2.52 s at 44.1 kHz, our finding).
- A digital ladder with g = 1 - exp(-2 pi Fc/Fs) and plain unit-delay feedback resonates sharp: 500 Hz ->
  518 Hz, 2 kHz -> 2321 Hz, 5 kHz -> 7653 Hz at 44.1 kHz (our measurement), and needs k above 4 to oscillate.
  Tune with a table, or oversample. The tanh version also pulls a self-oscillation about 3.5% flat.
- Additive tables found online need checking: the CCRMA guide's triangle list gives 0.20408 for harmonic 7
  (1/49 is 0.020408) and leaves out the alternating signs a triangle needs (all-positive odd harmonics miss
  by 0.33). A square's partial sum always overshoots 8.95% of the jump (Gibbs); taper with Lanczos sigma.
- Granular time stretch with grains on a fixed grid and no random offset puts a pure tone on lines at
  f/stretch + m fs/hop (our derivation): 440 Hz stretched x4 with 551-sample hops comes out at 430.15 Hz. Add a
  random read offset of a few periods (spray) per grain, or align grain phases, before trusting the pitch.
- FM vs PM: driving an oscillator's frequency input integrates the modulator, so a cosine at deviation D is phase
  modulation with index D / fm. Sum the instantaneous frequency at half-sample midpoints, or a plain cumsum is
  off by up to 2 pi D / (2 fs) rad (0.085 at 300 Hz deviation). One-sample feedback FM stays periodic up to
  index ~2 here and turns noisy by 3 (our measurement); the CCRMA page advises staying below about 1.
- Compressor/limiter nodes delay audio (8.7 ms measured here) - keep them out of tight AV sync paths.
- Strudel: in `@strudel/web` strings are plain JS (use `m("...")` for methods); in Node call `miniAllStrings()`;
  samples load from the network; `.scale()` needs `@strudel/tonal`.
- Hydra's `a` is microphone-only, and `a.fft[0]` without an arrow function is read once. `out()` swallows
  shader errors (blank canvas, warning in console).
- Hydra on screen has `_st.y` growing downward (the last pass flips the output). Feedback goes through 8-bit
  outputs, so `src(o0).mult(0.9)` trails stop at 4/255 and never reach black. In Node, hydra-synth runs on
  headless-gl under `xvfb-run` with a stub `window`, `autoLoop: false` and `tick(ms)` (`examples/hydra_render.mjs`).
- SuperCollider sounds `s.latency` (0.2 s) after the language event - delay OSC to visuals by the same amount.
- SuperCollider NRT: `pattern.asScore(len, timeOffset: 0.001)` + `[0, ['/d_recv', def.asBytes]]` + `sort` +
  `recordNRT(..., duration: len)`. Call `def.add` first, or the event sends only the default instrument's
  controls (out, freq, amp, pan) and your own args keep their defaults. Use `OffsetOut.ar`: `Out.ar` starts
  a note with its 64-sample control block (up to 1.45 ms early); gate-off still lands on a block. In the
  Score, commands are numbers (9 = /s_new, 15 = /n_set). As root, sclang (Qt WebEngine) will not start; run
  it as an ordinary user.
- Sonic Pi receives OSC on 4560 as `"/osc*/..."` cues; remote OSC must be enabled in its preferences.
- Melrose `export` writes all tracks on MIDI channel 1; Handel MIDI has no tempo event (times are seconds
  at 120 bpm), velocity 127 and no instrument. Read note times in seconds.
- Clipping: sum of voices easily exceeds 1.0 - set levels (or a master gain) and check peaks.

## Where to look next
- `references/tonejs-and-webaudio.md` - Tone 15 API table, p5.sound context sharing, Web Audio synthesis rules, two-clock scheduling, measured numbers.
- `references/strudel-tidal.md` - mini-notation table, core functions, @strudel/web usage, Tidal pointers.
- `references/hydra.md` - embedding, all 52 functions by type, sources/feedback, audio.
- `references/supercollider-sonicpi-max-pd.md` - SC patterns/OSC/latency, Sonic Pi OSC, Max/Pd objects, choosing.
- `references/text-to-midi-languages.md` - Melrose and Handel syntax, the two headless MIDI exporters and their shims.
- `references/livecode-playgrounds.md` - LiveCodeLab's language model (inlinable calls, `>>`, beat defaults, doOnce), its `play`/`bpm` sound path (16th-note patterns, queue cleared every tick), and Shelly's trampolined runner, with our runnable languages.
- `references/oscilloscope-music.md` - XY audio drawing: channel mapping, redraw rate = pitch, constant beam speed, stroke order, AC coupling, phosphor simulation.
- `references/osc-midi-sync.md` - sync strategies, OSC ports, osc-js bridge, Web MIDI + MIDI clock, latency budget.
- `references/sources.md` - URLs and packages read.

## Verification status
Command run: `WEBAUDIO_LIBDIR=<dir with libpipewire-0.3.so.0> bash skills/sound-and-livecoding/scripts/verify.sh gallery/sound-and-livecoding`
(Node 22 + npm packages pinned in `scripts/package.json`: tone 15.1.22, @strudel/core/mini 1.3.0, hydra-synth
1.4.0, node-web-audio-api 2.3.0, handel-pl 0.8.24; Go module emicklei/melrose v1.0.0; Python 3 + numpy + Pillow; glslangValidator 15.1; ruby; ffmpeg; Linux, no
browser, no audio device). libpipewire was extracted from the Ubuntu package into a temp dir (not installed);
without it the render step is reported as SKIPPED. All checks passed:
- Syntax: every `.js`/`.mjs`, the inline modules of the three HTML pages (`node --check`), `sonicpi-osc.rb` and `examples/sonicpi/*.rb` (`ruby -c`).
- Strudel: 26/26 mini-notation and pattern-function assertions (`strudel_check.txt`).
- Hydra: 5 generated fragment shaders (3 sketches) compile as GLSL ES 1.00; misspelled-function negative control caught.
- Hydra rendered (2026-12-16, hydra-synth 1.4.0 on headless-gl WebGL 1 under xvfb-run, `hydra_render.txt`): 7/7 checks.
  solid(0.2, 0.6, 1) reads 51,153,255; after 25 ticks of 40 ms time is 1.000 s (2.000 with speed 2) and osc(20, 0.3,
  0.8) matches its formula on every pixel (0/255; time 0 would be 36 off); `_st` (0,0) top-left, (1,1)
  bottom-right; blend/add/mult/diff and a setFunction combine within 1/255; mult(0.9) feedback stalls at 4/255 after
  80 frames, as 8-bit rounding each frame predicts; render() layout o0 o2 / o1 o3; the gallery sketch
  (`hydra_render.png`) renders twice identically.
- Offline Web Audio render: ADSR peak 1.000 / sustain 0.501 / release tail 0.025; pluck 219.3 Hz (220);
  FM bell 440.03 Hz; kick 131 -> 50.4 Hz; compressor look-ahead 8.73 ms.
- Strudel groove -> PatternScheduler -> voices: 16/8/16/32/6 events (bd/sd/hh/pluck/bell in 4 cycles), 16/16
  kicks heard within 0.36 ms of the grid, peak 0.69.
- Tone.js song offline: 17/17 kicks within 3.06 ms, bass pitches within 0.14 %, peak 0.772, Draw hooks fired.
- `spectrogram.png` non-blank (stddev 68.7) and visually inspected; `tone_song.m4a`, `strudel_groove.m4a` previews.
- Text-to-MIDI (Go 1.24.7 + libasound2-dev, handel-pl 0.8.24): Melrose example 21/21 notes as written;
  Handel example byte-identical over two runs, 24 chord + 8 bass notes on the expected 1.2 s grid;
  `midi_languages_roll.png` non-blank (stddev 31.2) and inspected.
- Live-coding playgrounds (step 9, node only): LiveCodeLab-style language 22/22 self-test checks (scoping,
  `>>` chains, beat defaults, times/if/lambdas/lazy, doOnce -> ✓, run as you type keeps the last good frame);
  `livecodelab-orbit-ring.png` 4 frames, 14 shapes each, stddev 57.6. Shelly-style turtle 10/10 checks
  (direct recursion overflows at depth 100000, the trampolined runner finishes it; runaway loop stopped by the
  step budget; every typed prefix safe); `shelly-turtle-garden.png` 1148 segments, stddev 44.0. Both inspected.
  LiveCodeLab-style sound (`lcl-sound.mjs`) 20/20 checks (16th-note steps, whitespace ignored, only `x` plays,
  bpm clamp 20..250 and change from the next tick, no de-duplication, edits and deletions take effect on the
  next tick, steps dropped below the tick rate, sample-bank name check); every scheduled hit found in the
  rendered audio within 6 ms (10/10) while a one-character-per-beat reading explains 2/10;
  `livecodelab-drum-loop.png` + `.m4a` (8 s, live edit at 4.3 s, 89 hits), inspected.
- SuperCollider 3.13 (Ubuntu packages, step 10, added 2026-12-15): `check_supercollider.py` renders
  `nrt_pbind.scd` with sclang + `scsynth -N`. Test note 440.000 Hz, peak 0.2500, silent after its release.
  16 printed notes start at 0.001 + the sum of 0.25 0.25 0.5 with sustain dur*legato, all C minor
  pentatonic (worked out from MIDI numbers here). In the audio each note's first sample is exactly
  floor(start*44100)+1 and it lasts sustain + 50 ms within 1.51 ms; 16/16 pitch peaks; with `Out.ar` the
  same notes start on 64-sample block boundaries. Seed 7 twice is byte-identical; seed 8 keeps the times.
  `supercollider-nrt-pbind.png` inspected.
- Sonic Pi 3.2.2 (Ubuntu packages `sonic-pi-server` + `jackd2`, step 11, added 2026-12-16): `examples/sonicpi/run_sonicpi.py`
  boots JACK's dummy driver and Sonic Pi's Ruby server with no GUI, sends `/run-code` and the recorder commands
  over OSC (`spi_osc.py`) and measures Sonic Pi's own 16-bit WAV. At use_bpm 120 ring notes are 0.5 s apart
  within 2 ms and all 8 notes sit on their beats; C4 E4 G4 C5 measured 261.7 330.0 391.7 523.3 Hz; amp 0.5
  gives 0.500 of amp 1's peak; with_fx :reverb leaves a tail the dry note does not have. A fresh run's first
  `rand` is 0.75006103515625 every time (the value Sam Aaron's article gives); use_random_seed repeats a
  stream, another seed changes it, choose() follows it. The seeded live_loop piece (`piece.rb`) correlates 0.96
  with itself across two takes and 0.79 with seed 7. `sonicpi-live-loops.png` inspected.
- TidalCycles pattern engine (tidal-core 1.10.2 from Hackage, GHC 9.4 + libghc-colour-dev from apt, step 12,
  added 2026-12-16): `examples/tidal/TidalCases.hs` 18/18 exact checks (subdivision, Bjorklund and the docs'
  rotation table, alternation, polymeter, every/iter, `?` = degradeBy 0.5, time-pure randomness, scales).
  The same 18 patterns in Strudel 1.3.0: 14 identical (Strudel (5,8,6) = Tidal (5,8,2)); Euclid rotation runs the other way in Strudel and the
  random streams differ (recorded in `compare_tidal_strudel.py`). `tidal-vs-strudel.png` inspected.
- Markov melodies (step 27, added 2026-12-22), 10 checks in about 3 s: the lecture's AUma counts 6/6/3/2/2
  reproduced; generated transition frequencies within 0.0045 of the matrix over 200k steps; stationary vector equals
  the cyclic source's pitch mix to 4e-16; copy share 0.003 -> 0.950 over orders 0..5; every (k+1)-run of order-k
  output occurs in a tune; loops at orders 3-4 and back-off at order 5 as in the gotcha; entropy 2.53 -> 0.08 bits;
  rhythm chain keeps the source's values and mean beat (1.032); MIDI written and read back exactly; piano rolls
  viewed. Untested: listening, variable or fractional order, constraint-based Markov generation.
- Wavetables (step 26, added 2026-12-22), 10 checks in under a second: error per table doubling -6.01 / -12.04 /
  -24.08 dB for 1 / 2 / 4-point sine lookup; 4-point at 128 points -143.2 dB vs -144.7 dB in Puckette's table 2.1;
  guard points equal modular indexing exactly; table harmonics 2/(pi m) to 1e-16; mipmap aliasing as in the gotcha;
  pitch 440.00000 Hz; crossfade removes the brightness step; table morph = mixed spectra to 6e-17; sweep render.
  `wavetable.png` (one-table vs mipmap sweep spectrograms, error vs size) viewed. Untested: listening, real-time
  use in Web Audio (PeriodicWave builds band-limited tables itself), drawn or sampled single-cycle waves.
- Antialiasing (step 25, added 2026-12-20), 11 checks: BLEP residuals = integrated triangle minus step (6e-17);
  PolyBLEP saw = continuous saw * 2-sample triangle at 260 samples (1e-11) and harmonics = i/(pi m) sinc^2(m f0/fs)
  (2e-16); loudest alias under 5 kHz naive -> PolyBLEP -39.8 -> -78.0 dB at 440 Hz, -19.1 -> -64.8 dB at 4978 Hz,
  near Nyquist only 8.0-8.5 dB; square keeps even harmonics at 0; clip and tanh antiderivatives by quadrature
  (4e-15); ADAA1 = 2-tap and ADAA2 = 3-tap average below the clip level, 0.500 sample lag; hard clip x3 at
  1244 Hz alias power plain -40.4, ADAA1 -47.5, ADAA2 -53.1, ideal 4x oversampled -68.7, ADAA1 + ideal 2x -70.2 dB;
  tanh x10 at 2.49 kHz -22.2 -> -29.4 dB; WAV round trip. Untested: listening, higher-order BLEPs, ADAA in
  feedback loops, real (non-ideal) resampling filters, the paper's own residual tables (only read as text).
- State-variable filter (step 24, added 2026-12-20), 10 checks: Chamberlin outputs obey the printed denominator
  (1e-16); stability limit from the poles 1.029236 / 1.561553 / 1.902498 for Q 0.7 / 2 / 10 = sqrt(q^2 + 4) - q;
  Chamberlin peaks +0.06% at 500 Hz to +2.00% at 13 kHz (Q 30); trapezoidal = bilinear analog SVF to 1e-13,
  peaks exact to 18 kHz, stable at 21 kHz with Q 50; notch 0.0003, allpass |H| = 1, bp/Q unity; Butterworth Q;
  a 200 Hz-20 kHz sweep blows up Chamberlin past 15.2 kHz, not the trapezoidal form; WAV round trip.
  Untested: listening, nonlinear (saturating) SVFs, Simper's own paper.
- Phase vocoder (step 23, added 2026-12-20), 10 checks: STFT round trip 1e-15 and x1 stretch 2e-11;
  instantaneous frequency 441.300000 Hz from a 441.43 Hz bin; x0.5 / 1.5 / 2 stretches keep 441.30 Hz with 0.05%
  level ripple; a 5-partial tone x1.5 has spectral error 0.037 classical vs about 1e-4 phase-locked; clicks smear
  0.4 -> 23.5 ms; a chirp hits each frequency at twice the time; x1.5 pitch shift lands 661.95 Hz; peak picking
  finds 5 partials; WAV round trip. Untested: listening, transient handling (Roebel), PGHI phase integration.
- Modal synthesis (step 22, added 2026-12-20), 11 checks: free-free roots 4.7300, 7.8532, 10.9956, 14.1372 and
  ratios 2.7565 / 5.4039 / 8.9330 / 13.3443 / 18.6379 (Cook's 5.404 and 8.933 match, 2.765 doesn't); Csound
  aluminum bar 0.23-0.78% above; mode shapes have free ends to 6e-11; a middle strike leaves mode 2 at 1.8e-10;
  resonator = closed form (4e-13); spectral peaks on the ratios; membrane ratios 1, 1.593, 2.136, 2.295, 2.653,
  2.917; centre strike leaves m > 0 at 3e-6; Csound xylophone ratios render as listed; WAV round trip.
  Untested: listening, measured damping per mode, nonlinear (pitch-glide) drums.
- Vocoder (step 21, added 2026-12-20), 9 checks: 16 resonator bands peak at 1 (1e-14) with 3.22 dB summed
  ripple; follower reads a sine's amplitude 1.000, 63% in 9.8 ms; 98.20% of output power on the 110 Hz carrier's
  harmonics (voice pitch gone); band-level error vs the voice 8.42 / 7.03 / 6.30 / 5.83 dB for 4 / 8 / 16 / 32
  bands; hiss share 0% -> 84% with noise in a dark carrier; chord carrier peaks all on A, C#, E harmonics;
  6.4 kbit/s envelopes correlate 0.972; WAV round trip. Untested: a real voice recording, listening, live input.
- Reverb (step 20, added 2026-12-20), 12 checks: allpass |H| = 1 within 7e-16 and energy 1, taps g then
  (1 - g^2)(-g)^(k-1); allpass = direct/g - ((1 - g^2)/g) comb (one echo apart); comb peak/trough 5.667;
  Householder N = 8 orthogonal with entries 0.75/-0.25, lossless FDN keeps its energy to 1e-12; measured T60
  0.619/1.493/2.501 s for 0.6/1.5/2.5; loss filters give 1.79 s low and 0.65 s at 9-12 kHz (0.65 predicted);
  echo density 80 -> 1820 -> 43920 per second; coprime delays meet 0.15 t60 fs; JCRev combs share T60 2.52 s,
  feedforward reading dies by 0.55 s; stereo taps correlate -0.016; WAV round trip. Untested: Freeverb's exact
  values (only in a figure), modulated delays, listening.
- Moog ladder (step 19, added 2026-12-20), 12 checks: Levien-style matrix run (2^10 Euler steps per sample)
  matches the analog response times the hold's sinc within 0.012 dB to Fs/8; -12.05 dB at the cutoff with k = 0;
  -24.24 dB per octave; DC gain 1/(1 + k); impulse shrinks at k = 3.9 and grows at 4.1, ringing at 1006 Hz;
  untuned digital ladder rings sharp as predicted by its loop phase (0.2%); a tuning table puts the ring on Fc
  within 0.18% from 500 Hz to 8 kHz; linear ladder blows up past the edge while tanh settles at 0.185 amplitude;
  drive raises the 3rd harmonic from 1e-3 to 0.25; saw brightness tracks the cutoff sweep (r 0.999); WAV round
  trip. Untested: Huovilainen's half-sample compensation and oversampling, listening, a Web Audio worklet.
- Additive synthesis (step 18, added 2026-12-20), 11 checks: RMS error of the Fourier series falls as
  N^-0.49 (saw), N^-0.50 (square), N^-1.50 (triangle); square peak 1.1790 at 1000 odd harmonics vs (2/pi) Si(pi)
  1.178980; naive 1760 Hz saw 9.33% off-grid power vs 1.8e-12 additive; CCRMA triangle table typo and sign
  check; random phases keep the 12 magnitudes but move the crest factor 1.96 -> 2.19; a 4096-point IFFT equals
  the oscillator bank (1.6e-13); bell pairs beat at 1.49 Hz (1.50 predicted); centroid 669 -> 317 Hz; spectral
  peaks recover all 11 ratios; WAV round trip. Untested: listening, the bell's original durations and detunes
  (only in figures), McAulay-Quatieri tracking of a real recording.
- Granular synthesis (step 17, added 2026-12-20), 12 checks: Hann grain -3 dB width x duration 1.441, 1.441,
  1.438, 1.438 for 5 to 40 ms; power outside +-300 Hz grows Hann < 5 ms ramps < 1 ms ramps < rectangle; grains at
  50/s give lines on 50 Hz multiples (0.15 Hz); Hann grains at 50% overlap sum to 1 (4e-16); the naive x4 stretch
  lands on 430.14 Hz as derived; with spray x4 stretch centres at 439.64 Hz and x1.5 shift at 661.85 Hz; held notes
  and 3rd harmonics survive a x3 stretch (0.24%); Poisson onsets and RMS x2.03/x2.01 per x4 density; reversed grain
  has the same magnitude spectrum; WAV round trip. Untested: listening, real recordings, multichannel spatial grains.
- FM synthesis (step 16, added 2026-12-20), 10 checks: Bessel's integral matches the CCRMA table (J0..J2 at
  index 1, 2, 3) to 3e-4; least-squares sideband amplitudes equal J_n(I) with J_-n = (-1)^n J_n (error 1e-11);
  fc +- fm (I + 1) holds at least 99.00% of the power for I = 1..10; ratio 1 and 0.25 land on 400 Hz and 100 Hz
  grids, 1.1414 on neither; with fc = fm the folded components equal J_(k-1) - (-1)^(k+1) J_(k+1) (our
  algebra, 2e-16); FM with deviation 300 Hz = PM with index 3 to 1e-4; feedback FM periodic at 0.8, noisy at 3,
  2nd/1st harmonic 0.496 at 1.5; brass brightness tracks the envelope (r 0.942); WAV round trip.
  Untested: listening quality, DX7 operator algorithms, a Web Audio version.
- Karplus-Strong (step 15, added 2026-12-20), 11 checks: block-vectorised loop equals the per-sample
  recurrence exactly; pitch fs/(N + 1/2) for N = 50, 100, 200 within 3e-7; stretch S = 0.2 gives fs/(N + 0.2);
  partials 1, 5, 10 lose 0.9956, 0.9837, 0.9477 per period vs rho cos(pi f / fs) 0.9955, 0.9839, 0.9477; with
  S = 0.2 the 10th lasts longer (0.9654 = prediction); energy per period never grows; a pick at 1/4 cuts
  harmonic 4 to 0.088 of its neighbours; p = 0.6 drops the centroid 4879 -> 3356 Hz; the solved allpass hits
  440.000 Hz (445.45 untuned); 16-bit WAV round trip. Untested: listening quality, the AudioWorklet version.
- Shepard tones (step 14, added 2026-12-20), 10 checks: 8 partials exactly an octave apart; step 12 is
  sample-identical to step 0; partial amplitudes fitted back out of the signal match the raised cosine to
  3e-15; the spectral centre wobbles 0.03 octave over 24 Shepard steps while a plain 5-harmonic tone
  climbs 1.00 octave per 12 steps; a tritone pair sits exactly half an octave between partials; the
  glissando's spectra 6 s apart correlate 1.000 (3 s apart -0.01); tracked partial rate 0.163 octave/s vs
  1/6; all 9 wraps in 60 s happen at amplitude under 1e-11; 16-bit WAV round trip 0.5 LSB. Untested: how it
  sounds to listeners (the illusion itself, the tritone paradox) - only numbers were checked.
- Oscilloscope music (step 13, added 2026-12-16), 10 checks: Lissajous 200/300 Hz puts each frequency in its
  own channel and the figure repeats after 480 samples (1/gcd) and at no shorter shift; a 400-sample frame
  repeated at 48 kHz has every spectral line above -60 dB at a multiple of 120 Hz; step-length spread
  (std/mean) is 0.44 with equal samples per segment and 0.023 after resampling by length, and the simulated
  phosphor at the segment middles varies 20x vs 1.10x; greedy stroke order cuts travel for CSOXY from 4.47
  to 2.73 half-widths; 2-sample travel moves glow at 10% of the strokes; the cube route walks all 12 edges in
  15 moves without leaving them (3 redrawn); a 5 Hz first-order high-pass (our model of an AC-coupled
  output) pulls a figure 0.4 off centre all the way back within 2 s and leaves a zero-mean one alone; the
  4 s demo survives a 16-bit WAV round trip within 0.5 LSB. `oscilloscope_music.png` renders the same twice.
Untested: real browsers and speakers (autoplay, CDN bundles `Tone.js`/`@strudel/web`/`hydra-synth`, Hydra
in a browser (it was rendered on headless-gl), its camera/video/image sources and mic analysis, Strudel's own `.play()` engine and samples, Web MIDI), Melrose live MIDI playback and Handel in a browser, LiveCodeLab and Shelly themselves (we ran our own languages on their models; LiveCodeLab's own samples and timing in a browser not heard), Handel `rshift`/`lshift`
(failed in our Node run), SuperCollider with a sound card and the live `supercollider-osc.scd` (only the NRT
example was run), scide, Sonic Pi's Qt GUI, live_loop hot-swapping while running, OSC in/out and MIDI from Sonic Pi (`sonicpi-osc.rb` is syntax-checked only), Sonic Pi 4.x, Max/Pd objects (pointers only), TidalCycles in GHCi with SuperDirt (only its pattern engine was run), and listening quality (only numbers
and the spectrogram were checked); oscilloscope music on a real scope or sound card (the phosphor is our
simulation, the high-pass corner is an assumed value, and a DAC's reconstruction filter is not modelled).
