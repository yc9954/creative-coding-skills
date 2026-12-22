# Sources actually read (2026-12)

## Web Audio, scheduling, MIDI
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Best_practices - autoplay policy, resume() in a user gesture.
- https://web.dev/articles/audio-scheduling - "A tale of two clocks": 25 ms timer, ~100 ms look-ahead, visual queue read in requestAnimationFrame.
- https://developer.mozilla.org/en-US/docs/Web/API/Web_MIDI_API - secure context, permission, requestMIDIAccess, onmidimessage data.
- https://developer.mozilla.org/en-US/docs/Web/API/MIDIOutput - send() queues a message (example note-on).
- npm package `node-web-audio-api@2.3.0` - used (not just read) to render the examples offline in Node.

## Tone.js
- https://unpkg.com/tone@15.0.4/README.md - Tone.start, toDestination, Transport usage, setContext.
- https://tonejs.github.io/docs/15.0.4/functions/Offline.html - Offline(callback, duration, channels, sampleRate) -> ToneAudioBuffer.
- npm package `tone@15.1.22` (`build/esm/*.d.ts`, `core/util/Draw.js`, `core/context/OfflineContext.js`) - getters and
  their deprecations, class list, Sequence/Part/Loop signatures, Draw expiration 0.25 s / anticipation 0.008 s,
  Reverb.ready, Pattern names, OfflineContext accepting a native OfflineAudioContext.
- npm package `p5.sound@0.4.2` (`dist/p5.sound.js`) - getAudioContext() docs recommend Tone.setContext(getAudioContext()).

## Strudel / Tidal
- https://strudel.cc/learn/mini-notation - mini-notation symbols.
- https://cdn.jsdelivr.net/npm/@strudel/mini@1.2.6/README.md - mini() parser package usage.
- npm package `@strudel/web@1.4.0` (`README.md`, `dist/`) - initStrudel, play/hush, prebake samples, evaluate, quote rules, m().
- npm packages `@strudel/core@1.3.0`, `@strudel/mini@1.3.0` - used to execute every mini-notation example (miniAllStrings).

## Hydra
- https://hydra.ojack.xyz/docs/docs/learning/interactivity/audio/ - a.fft, setBins, setSmooth, setCutoff, setScale, show/hide.
- https://github.com/hydra-synth/hydra - editor/project overview.
- npm package `hydra-synth@1.4.0` (`README.md`, `src/hydra-synth.js`, `src/glsl/glsl-functions.js`, `src/glsl-source.js`,
  `src/generator-factory.js`, `src/hydra-source.js`, `src/lib/audio.js`) - constructor options, non-global mode,
  function list and defaults, out() error handling, source init methods, Meyda mic analysis, Vite `global` note.
  2026-12-16, re-read for the Node render: `src/hydra-synth.js` (tick time step, renderFbo and render-all passes),
  `src/output.js` (two 8-bit RGBA framebuffers per output), README (autoLoop false + tick, makeGlobal false).
- https://hydra.ojack.xyz/docs/docs/learning/extending-hydra/glsl - setFunction fields (name, type, inputs, glsl),
  the five types and their variables (_st, _c0, _c1) (opened 2026-12-16).

## SuperCollider / Sonic Pi
- https://docs.supercollider.online/Classes/Pbind.html - Pbind keys, play -> EventStreamPlayer, SynthDef .add.
- https://docs.supercollider.online/Classes/OSCdef.html - OSCdef(key, func, path, ...) and NetAddr sendMsg example.
- https://sonic-pi.net/tutorial.html - live_loop, sync/cue basics.
- https://sonic-pi.net/tutorial-12.html - OSC: incoming on port 4560, "/osc*/..." cues, use_real_time, use_osc/osc.

## Bridging
- npm package `osc-js@2.4.1` (`README.md`, `lib/osc.js`) - plugins, BridgePlugin, default WebSocket port 8080.

## Text-to-MIDI languages (Melrose, Handel)
- https://raw.githubusercontent.com/emicklei/melrose/master/README.md - what melrose is, install, MIT license.
- https://pkg.go.dev/github.com/emicklei/melrose - module v1.0.0 and its packages.
- https://melrōse.org/ (https://xn--melrse-egb.org/) - landing page.
- https://xn--melrse-egb.org/tutorial/basic/01-note - note syntax walk-through.
- https://xn--melrse-egb.org/docs/newbies/introduction/ - first steps, play/loop/sequences.
- https://xn--melrse-egb.org/docs/reference/dsl/ - function reference (sequence, progression, track, multitrack, export, ...).
- https://xn--melrse-egb.org/docs/reference/notations/ - note, chord, scale and progression notation.
- Go module `github.com/emicklei/melrose@v1.0.0` (`system/setup.go`, `core/beatmaster.go`, `core/interfaces.go`,
  `core/constants.go`, `dsl/evaluator.go`, `dsl/eval_funcs.go`, `dsl/test_audiodevice.go`, `midi/file/write.go`) -
  context setup without devices, multi-line rule, export path, channel 0 in exported tracks, default velocity.
- https://ddj231.github.io/Handel-Documentation/docs - introduction.
- https://handel-pl.github.io - syntax overview, RunHandel, outputMidi.
- npm package `handel-pl@0.8.24` (`README.md`, `LICENSE`, `package.json`, `dist/HandelExport.js`) - full syntax
  guide, exports (RunHandel, StopHandel, MakeInstrument), the outputMidi branch and exportMidi download link.

## Live-coding playgrounds: LiveCodeLab and Shelly (2026-12-15)
- https://raw.githubusercontent.com/terkelg/awesome-creative-coding/master/readme.md - both listed as online playgrounds.
- https://livecodelab.net/ - what LiveCodeLab is, maintainers, credits (three.js, CoffeeScript, CodeMirror, Buzz.js).
- https://raw.githubusercontent.com/davidedc/livecodelab/master/README.md - purpose, libraries, contributors.
- https://raw.githubusercontent.com/davidedc/livecodelab/master/LICENSE and `package.json` - MIT.
- `src/app/languages/livelangv2/grammar.pegjs` and `interpreter.js` (same repo, raw) - statements, inlinable
  calls, `>>`, times/with, if/then/else, lambdas, lazy `<app>`, doOnce / ✓, child scopes, block-as-argument.
- `src/app/core/matrix-commands.coffee`, `global-scope.coffee`, `time-keeper.coffee`, `livecodelab-core.coffee`,
  and the `scope.add...` lines of `graphics-commands.coffee`, `background-painter.coffee`, `colour-literals.coffee`,
  `other-commands.coffee` (same repo, raw) - command names, argument defaults, beat/pulse/wave formulas.
- https://shelly.dev/ - what Shelly is (turtle drawing, runs as you type).
- https://dev.to/softwaremill/shelly-under-the-hood-15nf - Shelly's design: ANTLR grammar, translated runnable
  form, trampolining, Monaco editor, Konva rendering, challenge and creative modes.
- `src/app/sound/sound-system.coffee`, `pattern-player.coffee`, `samplebank.js`, `src/app/core/time-keeper.coffee`
  (beatLoop and bpm), `livecodelab-core.coffee` (requires, empty-program handling) and `animation-loop.coffee`
  (per-frame clearPatterns) (same repo, raw, opened 2026-12-15) - play/bpm model used by `lcl-sound.mjs`;
  only sample names were taken from the bank, no audio files.
Read only; no code copied. Our examples use their models with our own parser, syntax (turtle) and renderer.

## SuperCollider NRT (2026-12-15)
- https://docs.supercollider.online/Guides/Non-Realtime-Synthesis.html — Score as [time, message], `/d_recv` + `asBytes`, `recordNRT` arguments, the dummy end command, `Server(\nrt, options:)`, `Pattern.asScore` with `timeOffset`.
- https://docs.supercollider.online/Classes/Score.html — `recordNRT` signature, final dummy event, `add`, `sort`.
- Not from a page: OffsetOut vs Out.ar onsets, the 9/15 command numbers in `asScore` output, `def.add` controlling which args are sent, and sclang aborting as root were seen directly with the Ubuntu supercollider-language/-server 3.13.0 packages (installed with apt-get).

## Sonic Pi (run here 2026-12-16)
- https://magazine.raspberrypi.com/articles/surfing-random-streams - Sam Aaron: 441,000 pre-generated values, the stream resets each Run, first rand is 0.75006103515625, use_random_seed picks the start.
- https://sonic-pi.net/tutorial.html - Record button writes a WAV of what is playing; with_fx :reverb and mix: values.
- Installed package `sonic-pi-server` 3.2.2 (Ubuntu), read locally: `app/server/ruby/bin/sonic-pi-server.rb` (OSC commands /run-code, /start-recording, /save-recording), `lib/sonicpi/scsynthexternal.rb` (starts JACK only if none runs), `core.rb` (rand-stream.wav table).

## TidalCycles (run here 2026-12-16)
- https://tidalcycles.org/docs/reference/mini_notation/ - Euclid third parameter "moving the pattern left by the number of steps" with the (3,8,1..3) table; `?`, `|`, `{}%`, `@`, `!`.
- https://strudel.cc/learn/mini-notation - Strudel's offset text ("controls the starting position"), `?` 50% removal, `|` random choice.
- https://hackage.haskell.org/package/tidal-core - versions (1.10.2 latest) and the package page; tarball tidal-core-1.10.2 (GPL-3) read locally: tidal-core.cabal dependencies, Sound/Tidal/*.hs (scale signature, iter/rotL).

## Antialiasing: PolyBLEP and ADAA (2026-12-20)
- https://mac.kaist.ac.kr/pubs/ValimakiPeknenNam-jasa2012.pdf - V. Valimaki, J. Pekonen and J. Nam, "Perceptually
  informed synthesis of bandlimited classical waveforms using integrated polynomial interpolation" (JASA 131(1),
  2012): two-sample PolyBLEP from the integrated linear interpolator, d = p(n) / (f0/fs), step-height scaling,
  higher Lagrange and B-spline orders, alias-free limits (about 2.1 kHz for two samples at 44.1 kHz).
- https://dafx.de/paper-archive/details/vem_XXF5qBbfiWOH2RVVAA - J. D. Parker, V. Zavalishin and E. Le Bivic,
  "Reducing the Aliasing of Nonlinear Waveshaping Using Continuous-Time Convolution" (DAFx 2016): abstract only.
- https://ccrma.stanford.edu/~jatin/Notebooks/adaa.html - J. Chowdhury's ADAA notebook: first- and second-order
  formulas, the close-input fallback, hard-clip and tanh antiderivatives, half-sample delay.

## State-variable filter (2026-12-20)
- https://arxiv.org/pdf/2111.05592.pdf - V. Lazzarini and J. Timoney, "Improving the Chamberlin Digital State
  Variable Filter": analog hp/bp/lp transfer functions, Chamberlin denominator with K = 2 sin(pi f/fs), a stability
  bound attributed to Dattorro, drift above fs/4, integrators (1 + z^-1)/(1 - z^-1) with K = tan(pi f/fs), the
  corrected hp equation, notch, allpass and bp/Q outputs, the Butterworth remark.
- https://ccrma.stanford.edu/~jos/svf - J. O. Smith, "Digital State-Variable Filters" (landing page and contents):
  trapezoidal SVF credited to Simper, stable and exactly tuned at all corners; Chamberlin as the historical form.

## Phase vocoder (2026-12-20)
- https://en.wikipedia.org/wiki/Phase_vocoder - STFT analysis and resynthesis, time-scale modification by moving
  frames, horizontal vs vertical phase coherence, Flanagan and Golden 1966, Griffin and Lim 1984, Laroche and
  Dolson 1999, Roebel 2003 for onsets.
- https://www.ee.columbia.edu/~dpwe/papers/LaroD99-pvoc.pdf - J. Laroche and M. Dolson, peak-based pitch shifting:
  peaks louder than two neighbours on each side, regions between peaks, identity phase locking, 75% overlap with a
  Hann window for fractional shifts, pitch shifting as stretch plus resampling.
- https://ar5iv.arxiv.org/html/2202.07382 - Z. Prusa and N. Holighaus, "Phase Vocoder Done Right": a_a, a_s, alpha,
  the classical phase update with a wrapped backward difference, phasiness from lost vertical coherence, phase
  gradient heap integration, Hann, a_s = 1024 at 44.1 kHz (first 100000 characters read).

## Modal synthesis (2026-12-20)
- https://ccrma.stanford.edu/workshops/dsp2008/prc/modal.pdf - Perry R. Cook, "Modal Synthesis" slides: mass-spring-
  damper modes, excitation driving resonant filters, bar modes 1.0, 2.765, 5.404, 8.933, plates and drums
  inharmonic (round = Bessel) with centre and edge strikes, residual excitation.
- https://csound.com/manual/misc/modalfreq/ - Csound manual Table E.1, modal frequency ratios compiled by John Bower
  (contributed by Scott Lindroth): uniform aluminum and wooden bars, xylophone, vibraphones, tabla, wood plates,
  Tibetan bowls, wine glass, pot lid and more (ratios used as data).
- https://en.wikipedia.org/wiki/Vibrations_of_a_circular_membrane - modes as Bessel functions of order m times
  cos(m theta), frequencies tied to Bessel roots, decomposition into normal modes (formulas did not render).
- https://en.wikipedia.org/wiki/Euler%E2%80%93Bernoulli_beam_theory - free-free and cantilever beam modes (the
  equations and roots did not render; the frequency equation used is our own derivation).

## Channel vocoder (2026-12-20)
- https://en.wikipedia.org/wiki/Vocoder - band analysis with envelope followers, carrier (noise, sawtooth or a
  synthesizer) through matching filters, pitch discarded, 8 to 20 bands typical, Dudley (Bell Labs from 1928) and
  the 10-band voder at the 1939-40 World's Fair, sibilance channel or noise for unvoiced sounds, about 5 kbit/s,
  amplitude-only vs the phase vocoder.

## Reverb (2026-12-20)
- https://ccrma.stanford.edu/realsimple/Reverb/Reverb_2up.pdf - Julius O. Smith, reverb slides: T60, per-line gain
  10^(-3 M T / t60), Householder and Hadamard matrices, lossless prototype, Schroeder allpass and comb (g 0.7),
  "one echo" difference, 1000/10,000 echoes per second, M >= 0.15 t60 fs, mutually prime delays, JCRev values,
  Jot's first-order tonal correction.
- https://ccrma.stanford.edu/~jos/pasp05/Schroeder_Reverberator_called_JCRev.html - JCRev: three allpasses into
  four combs (written there as g + z^-N), delays about 100 ms / 3^i, a mixing matrix for decorrelated outputs.
- https://ccrma.stanford.edu/~jos/pasp/Schroeder_Allpass_Sections.html - typical g 0.7, colourless reverb as an
  idealisation, diffusion of single reflections.
- https://ccrma.stanford.edu/%7Ejos/pasp/Freeverb.html - Freeverb (public domain, Jezar): eight filtered-feedback
  combs and four allpasses per channel, stereospread 23 (values only in a figure, not used).

## Moog ladder filter (2026-12-20)
- https://dafx.de/paper-archive/2004/P_061.PDF - Antti Huovilainen, "Non-linear digital implementation of the Moog
  ladder filter" (DAFx 2004): four transistor stages, tanh law, forward Euler, stage y(n) = y(n-1) + g (x(n) -
  y(n-1)) with g = 1 - exp(-2 pi Fc/Fs), 45 degrees per analog stage at cutoff, unit-delay phase error, half-sample
  compensation, tuning table, oversampling, input level as "warmth".
- https://levien.com/ladder.pdf - Raph Levien, "A matrix approach to the Moog ladder filter" (2013): linear and
  tanh ODEs, -12 dB at cutoff with k = 0, Euler step matrix raised to 2^N with held input, no tuning tables.

## Additive synthesis (2026-12-20)
- https://en.wikipedia.org/wiki/Additive_synthesis - sum of sines, harmonic and inharmonic partials, slow
  envelopes, inverse-FFT synthesis of bin-centred partials, McAulay-Quatieri and sinusoidal modelling, history.
- https://ccrma.stanford.edu/guides/planetccrma/Additive_Synthesis_on.html - Risset bell ratios and amplitudes
  (11 partials, shorter durations on higher partials); square, sawtooth and triangle harmonic lists (the
  triangle's 7th, 0.20408, should be 0.020408). Examples there are Scheme for Snd; nothing copied.
- https://msp.ucsd.edu/techniques/latest/book-html/node71.html - Miller Puckette: the bell as 11 partials with
  frequency f p + d, quartic attack-decay envelopes and per-partial durations (values only in figures).
- https://caml.music.mcgill.ca/~gary/307/week8/node3.html - Gary Scavone: Risset at Bell Labs (Risset and
  Mathews 1969), Grey's line-segment envelopes, STFT analysis, limits of additive synthesis.

## Granular synthesis (2026-12-20)
- https://en.wikipedia.org/wiki/Granular_synthesis - grains about 1 to 100 ms; density, pitch, envelope, overlap,
  spatial position; time stretching; Gabor 1947, Xenakis (Analogique A-B, 1959), Roads on a computer 1974, Truax
  real time 1986.
- https://www.sfu.ca/~truax/gran.html - Barry Truax: grains under 50 ms, typically 10 to 30 ms, several hundred to
  several thousand per second; short linear attack and decay against clicks, steeper attacks and shorter grains
  widen bandwidth; quasi-synchronous, asynchronous and pitch-synchronous variants; granulating sampled sound to
  slow it without changing pitch (PODX, Riverrun).

## FM synthesis (2026-12-20)
- https://en.wikipedia.org/wiki/Frequency_modulation_synthesis - Chowning at Stanford from 1967, the 1973 AES
  paper, Yamaha DX7 (1983) using phase modulation; harmonic vs inharmonic ratios; sidebands with Bessel amplitudes.
- https://ccrma.stanford.edu/software/snd/snd/fm.html - Bill Schottstaedt, "An Introduction To FM": J_n table at
  index 1, 2, 3; about index + 1 significant sidebands and bandwidth 2 fm (index + 1); negative-frequency fold
  (cosines add, sines subtract); ratio examples (1, 0.25, 1.1414); brass, woodwind, bassoon and clarinet settings
  with envelopes; feedback FM (keep the index below about 1). Examples there are CLM Lisp; nothing copied.

## Karplus-Strong (2026-12-20)
- https://en.wikipedia.org/wiki/Karplus%E2%80%93Strong_string_synthesis - noise-burst excitation, a two-sample
  average in the feedback loop with gain below 1, delay D = Fs / F0, fractional delay by interpolation, Jaffe and
  Smith's extensions (1983), the A2 demo with loop gain 0.98.
- https://crypto.stanford.edu/~blynn/sound/karplusstrong.html - Ben Lynn: y[n] = (y[n-N] + y[n-N-1])/2 after N
  random samples, pitch fs / (N + 1/2), H(z) = (1 + z^-1)/2 giving e^{-ia} cos a, loss factor rho, stretch weight
  S, dynamics filter R, allpass C x[n] + x[n-1] - C y[n-1].
- https://ccrma.stanford.edu/~jos/pasp06/Extended_Karplus_Strong_Algorithm.html - Julius O. Smith III, Extended
  Karplus-Strong: pick-direction lowpass (1 - p)/(1 - p z^-1), pick-position comb 1 - z^-floor(beta N + 1/2),
  damping, stiffness and tuning allpass filters, dynamic-level lowpass. Per-partial decay, stretch delay and the
  solved allpass coefficient are our derivations; no code copied.

## Shepard tones (2026-12-20)
- https://en.wikipedia.org/wiki/Shepard_tone - octave-spaced sines, amplitude a raised cosine of the distance in
  semitones from a peak (any smooth curve fading at both ends works, per Shepard), the 12-step Shepard scale
  whose 13th tone is the first, Risset's continuous glissando, the tritone paradox and Deutsch's findings. The
  envelope span (8 octaves from 27.5 Hz), glide rate and checks are our choices; nothing copied.

## Oscilloscope music (2026-12-16)
- https://www.mathe-museum.uni-passau.de/fileadmin/dokumente/fakultaeten/fim/lehrstuhl/forster-heinlein/oscilloscope-music/index.html - Mathe-Museum Passau: XY mode with left channel on X and right on Y, Lissajous example (x = cos 220 Hz, y = sin 440 Hz), shapes from frequency, volume and phase.
- https://www.eeworldonline.com/making-pictures-from-sound-on-an-oscilloscope-faq/ - EE World FAQ (reached from testandmeasurementtips.com): left channel horizontal, right vertical, same signal on both gives a line, sine + cosine a circle; tools OsciStudio, Blender, Audacity and Raber's simulator.
- Beam speed, stroke order, edge routing, AC coupling and the phosphor model are our own measurements in `examples/oscilloscope_music.py`; no oscilloscope-music code was read or copied.
- https://msp.ucsd.edu/techniques/latest/book-html/node31.html - Miller Puckette, "Theory and Techniques of Electronic
  Music", section "Interpolation": fractional index x0 = floor(x), f = x - x0; the 4-point formula; truncating vs
  rounding domains; repeating points at the ends (guard points) for 2- and 4-point lookup; error falls 12 dB per
  doubling for linear and about 24 dB for 4-point; table 2.1 (4-point at 128 points: -144.7 dB). Octave mipmaps and
  the crossfade are our own; code is our own.
- https://ocw.mit.edu/courses/21m-380-music-and-technology-algorithmic-and-generative-music-spring-2010/3897887714108d3a505e0a1993bb5e82_MIT21M_380S10_lec10.pdf
  - MIT 21M.380 (Spring 2010), Meeting 10 "Probability and Markov Chains": order 0/1/higher, learning by counting
  successors, generation by weighted choice, higher order = closer to the source (Shakespeare regenerations), pitch
  and rhythm analysed separately (Mozart example), the athenaCL AUma example 0 1 1 1 1 0 1 2 3 4 0 0 2 1 3 2 4 0 0
  with weights a=6|b=6|c=3|d=2|e=2, history (Markov 1906, Shannon and Weaver 1949, Pinkerton 1956, Olson and Belar).
  Code, corpus entry, loop and back-off findings are our own.
