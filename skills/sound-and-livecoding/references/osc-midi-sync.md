# Connecting sound and visuals: OSC, WebSocket, MIDI, shared clocks

## Strategies (best first)
1. **One program, one clock**: generate sound and visuals in the same page/process from the same event list
   (Tone.Draw, PatternScheduler, a Strudel pattern queried by both). Sample-accurate, no network.
2. **Sound engine sends events** (note, kick, section changes) over OSC/WebSocket; visuals react. Latency =
   network (~1 ms on localhost) + the engine's own audio latency, which you compensate on the sending side.
3. **Visuals analyse the audio** (audio-reactive skill): works with any source, but onsets arrive late and
   musical structure (which note, which section) is lost.
4. **Shared tempo** (MIDI clock or Ableton Link): both sides run their own clocks locked to one tempo/phase.

## OSC conventions
- UDP, address + typed args (`/note 60 0.8`). Typical ports: SuperCollider sclang 57120, scsynth 57110,
  Sonic Pi 4560 (incoming), anything free (e.g. 9000) for your visuals. Firewalls block UDP across machines.
- Prefer few rich messages (`/note pitch vel dur`) over many tiny ones; send normalised 0..1 controls.
- Browsers cannot speak UDP: run a bridge. `osc-js` (npm) `BridgePlugin` in Node opens a WebSocket server
  (default 8080) for the page and forwards to/from UDP:
  ```js
  const OSC = require('osc-js');
  new OSC({ plugin: new OSC.BridgePlugin({ udpClient: { port: 9000 } }) }).open();   // node bridge.js
  // page: const osc = new OSC(); osc.open({ port: 8080 }); osc.on('/note', m => flash(m.args[0]));
  ```
  (The computer-vision-input skill has a tested round trip of this bridge.)

## Web MIDI (limited availability - not in every major browser, check MDN; HTTPS/localhost + permission prompt)
```js
const midi = await navigator.requestMIDIAccess();          // { sysex: true } only if you need SysEx
midi.inputs.forEach((input) => input.onmidimessage = (e) => {
  const [status, d1, d2] = e.data;                          // e.timeStamp: performance.now() time base
  const cmd = status & 0xf0;
  if (cmd === 0x90 && d2 > 0) noteOn(d1, d2 / 127);         // note on (velocity 0 = note off)
  if (cmd === 0xb0) cc[d1] = d2 / 127;                      // control change: knobs/faders
  if (status === 0xf8) clockTick();                         // MIDI clock: 24 ticks per quarter note
});
const out = [...midi.outputs.values()][0];
out?.send([0x90, 60, 0x7f]);                                // middle C now
out?.send([0x80, 60, 0], performance.now() + 500);          // note off in 500 ms (scheduled send)
```
- MIDI clock: 24 pulses per quarter note (`0xF8`), start `0xFA`, continue `0xFB`, stop `0xFC`. BPM =
  60000 / (24 * average ms between ticks) - average over a beat or more; single intervals jitter.
- Map controller CCs to visual parameters directly; they are already 0..127.
- Ableton Link (tempo + beat phase over the LAN) is supported by Live, Max, TouchDesigner, Sonic Pi, Bitwig;
  browsers need a native helper.

## Latency budget (typical, not measured here)
Audio output buffer 5-20 ms, Bluetooth speakers 100-300 ms (avoid for AV work), projector processing 16-50 ms,
display vsync up to one frame. Calibrate on site: flash + click, film at high frame rate, shift visuals or
audio by the measured offset.
