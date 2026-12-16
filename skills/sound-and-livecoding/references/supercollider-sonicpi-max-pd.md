# SuperCollider, Sonic Pi, Max/MSP, Pure Data (SuperCollider NRT rendering and a headless Sonic Pi 3.2 server are run and checked here; the rest is reference only)

## SuperCollider (sclang language + scsynth server)
- Boot: `s.boot;`. Stop everything: Cmd/Ctrl + `.`.
- Instrument: `SynthDef(\name, { |out = 0, freq = 440, amp = 0.1, pan = 0, gate = 1| ... Out.ar(out, sig) }).add;`
  Use `.add` so patterns can look up argument names. Free finished synths with `doneAction: Done.freeSelf`
  (or `2`) in the envelope.
- Patterns: `Pbind(\instrument, \name, \degree, Pseq([0, 2, 4], inf), \dur, 0.25).play` returns an
  EventStreamPlayer (`stop`, `play`, `pause`, `mute`, `reset`). Common list patterns: `Pseq` (in order),
  `Prand` (random element), `Pwhite(lo, hi)` (random numbers), `Pfunc { }` (computed). Keys: `\degree`/`\note`/
  `\midinote`/`\freq`, `\octave`, `\scale`, `\dur`, `\legato`, `\amp`.
- Live replace while running: wrap in `Pdef(\name, Pbind(...)).play` and re-evaluate `Pdef(\name, ...)`.
- Tempo: `TempoClock.default.tempo = 120/60` (beats per second).
- OSC in: `OSCdef(\key, { |msg, time, addr, recvPort| ... }, '/path')` listens on sclang's port, 57120 by
  default (`NetAddr.langPort`). OSC out: `NetAddr("127.0.0.1", 9000).sendMsg("/note", 60, 0.8)`.
- Audio-visual sync: patterns run on the language clock and sound `s.latency` (default 0.2 s) later on the
  server. Delay the visual message by the same latency (`SystemClock.sched(s.latency, { ...; nil })`) or send
  timestamped OSC bundles. Example: `examples/supercollider-osc.scd`.

### Non-realtime (NRT) rendering: no sound card, same file every run
- A `Score` is a list of `[time, oscMessage]`; `scsynth -N` plays it as fast as the CPU allows and writes a
  sound file. The NRT server starts empty, so the score must load its SynthDefs: `[0, ['/d_recv', def.asBytes]]`.
- From a pattern: `pattern.asScore(lengthInBeats, timeOffset: 0.001, server: Server(\nrt, options: ...))`;
  the offset keeps `/d_recv` sorting first. Then `score.add(...)`, `score.sort`, and
  `score.recordNRT(outputFilePath: p, headerFormat: "wav", sampleFormat: "int16", options: o,
  sampleRate: 44100, duration: len, action: { 0.exit })`. `duration` adds the final dummy command;
  synthesis stops at the last command.
- `def.add` before `asScore`: the event looks up the SynthDesc to know which args to send. Without it only the
  default instrument's `out freq amp pan` are sent (checked here: a `harm` arg kept its default).
- `asScore` writes command numbers: 9 = `/s_new`, 15 = `/n_set` (the release: `[15, id, 'gate', 0]` at
  start + sustain). Reading them back gives an exact note list to check the audio against.
- Sample accuracy: bundles run at control-block boundaries (64 samples). `OffsetOut.ar` moves the synth's
  output to the exact sample (first sound at floor(t*sr)+1 in our run); `Out.ar` starts with the block that
  holds t, up to 1.45 ms early. The gate-off is block-quantised either way.
- `Pseed(Pn(seed, 1), pattern)` makes the random choices repeat: same seed, byte-identical WAV here.
- Example and checks: `examples/supercollider/nrt_pbind.scd`, `check_supercollider.py` (verify.sh step 10).
- Headless notes: sclang is a Qt program here; set `QT_QPA_PLATFORM=offscreen`. As root it aborts (Qt
  WebEngine wants its sandbox), so run it as an ordinary user.

## Sonic Pi (Ruby DSL)
- `live_loop :name do ... sleep 1 end` - re-running the buffer swaps the loop body in time.
- Sync loops with `cue :beat` / `sync :beat`, or `live_loop :x, sync: :beat`. `use_bpm 120`.
- `sample :bd_haus`, `synth :tb303, note: :c2, cutoff: 90, release: 0.2`, `play 60`, `(ring ...).tick`,
  `get`/`set` for shared state between loops.
- OSC out: `use_osc "127.0.0.1", 9000` then `osc "/kick", 1`.
- OSC in: Sonic Pi listens on **port 4560**; messages appear as cues named `"/osc*/address"`:
  `live_loop :in do use_real_time; a, b = sync "/osc*/trigger/prophet"; ... end` (`use_real_time` removes the
  scheduling latency so the reaction is immediate). Incoming network OSC from other machines must be enabled
  in Preferences.
- Example: `examples/sonicpi-osc.rb` (Ruby syntax checked with `ruby -c` only).

### Running Sonic Pi with no GUI and no sound card (run here, Sonic Pi 3.2.2)
- `apt-get install sonic-pi-server jackd2` gives the Ruby server and scsynth without the Qt GUI.
  Start `jackd -r -d dummy -r 44100 -p 1024` first; the server only starts JACK on ALSA when no `jackd` runs.
  Then `/usr/bin/ruby /usr/lib/sonic-pi/app/server/ruby/bin/sonic-pi-server.rb -u` and wait for
  "Sonic Pi Server successfully booted." Put `/usr/bin` first on PATH: its helper scripts call `ruby` and need
  the distro gems (with an rbenv ruby first they fail to load `wavefile`).
- The GUI talks to the server with plain OSC on UDP 127.0.0.1:4557, first argument a GUI id:
  `/run-code id code`, `/stop-all-jobs id`, `/start-recording id`, `/stop-recording id`,
  `/save-recording id path`. `examples/sonicpi/spi_osc.py` sends these with the standard library only.
- The recorder writes 16-bit stereo WAV after Sonic Pi's mixer, in real time: measured timing jitter
  was within 2 ms at bpm 120 on JACK's dummy driver.
- `rand` is not a live generator: the server reads a fixed table of 441,000 values (`rand-stream.wav`,
  seen in `core.rb`), and each Run starts at the same place, so a fresh run's first `rand` is always
  0.75006103515625. `use_random_seed n` jumps to another start; `choose`, `shuffle`, `rrand` use the same stream.
- Ruby inside the buffer works, so a script can `File.write` values out for checking.
- Measured: amp is linear (amp 0.5 -> 0.500 of the peak); `:sine` notes land within 0.2% of equal temperament.
- Example: `examples/sonicpi/run_sonicpi.py` with `checks.rb` and `piece.rb` (verify step 11).

## Max/MSP and Pure Data (pointers)
- Max: `[udpreceive 9000]` -> `[route /note]`; send with `[udpsend 127.0.0.1 9000]`. `[mc.*]` for multichannel,
  `[gen~]` for sample-level DSP, `[jit.*]` / Jitter for video, `[node.script]` to run npm code (e.g. a WebSocket
  bridge). Max for Live puts patches inside Ableton Live.
- Pure Data (vanilla): `[netreceive -u -b 9000]` -> `[oscparse]` -> `[route note]`; send with
  `[oscformat note]` -> `[netsend -u -b]` (`connect 127.0.0.1 9000`). GEM or Ofelia for visuals.
- Both talk to TouchDesigner, SuperCollider, Sonic Pi and browsers (via a bridge) with the same OSC messages.

## Choosing
| Situation | Pick |
|---|---|
| Sound inside a web sketch, reproducible, shareable link | Tone.js or plain Web Audio |
| Pattern live coding in a browser, workshop, algorave | Strudel (sound) + Hydra (visuals) |
| Deep synthesis, multichannel installation, long-running generative system | SuperCollider |
| Teaching, quick live sets, built-in samples | Sonic Pi |
| Patching with hardware, Ableton integration, mixed media | Max/MSP (Max for Live), Pure Data (free) |
| Haskell-based pattern live coding with SuperDirt | TidalCycles |
