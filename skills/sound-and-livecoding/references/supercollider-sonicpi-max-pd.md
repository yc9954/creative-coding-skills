# SuperCollider, Sonic Pi, Max/MSP, Pure Data (reference only - none installed or tested here)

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
