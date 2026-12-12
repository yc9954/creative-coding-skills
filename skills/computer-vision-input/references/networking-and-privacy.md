# Sending tracking data to visuals, and privacy

## Message design
- Send **normalised** coordinates (0..1, origin top-left, state whether mirrored) so the receiver does not
  care about camera resolution. Send events (`/blob/enter id`, `/blob/leave id`) as well as streams.
- Rate: one message per camera frame (30-60 Hz) is fine for OSC/WebSocket on a LAN; bundle per frame.
- Include an ID per person/hand and a "present" flag; receivers should fade out when data stops (timeout
  0.5-1 s), never freeze on the last value.

## OSC (UDP) - TouchDesigner, Max, Pd, SuperCollider, openFrameworks, Processing
`examples/osc_send.py` is a dependency-free OSC 1.0 encoder (int, float, string) with a loopback self-test:
```bash
python3 examples/osc_send.py --selftest                       # encode -> UDP -> decode, 4 messages
python3 examples/osc_send.py track.csv --host 127.0.0.1 --port 7000   # replays /blob/present, /blob/xy, /motion
```
For full features (bundles, timetags) use `python-osc` (`pip install python-osc`).
- TouchDesigner: `OSC In CHOP` (numeric channels named after the address, one per argument) or
  `OSC In DAT` (raw messages/strings). Set the network port; firewall must allow UDP.
- SuperCollider: `OSCdef(\blob, { |msg| msg.postln }, '/blob/xy')` listens on sclang port 57120.
- Max: `[udpreceive 7000]` -> `[route /blob/xy]`. Pd: `[netreceive -u -b 7000]` -> `[oscparse]`.
- p5.js / browsers cannot open UDP. Bridge with a WebSocket.

## WebSocket bridge (browser <-> OSC)
`osc-js` (npm `osc-js`, v2.4.1) has a `BridgePlugin` that runs in Node: browsers connect by WebSocket
(default port 8080) and messages are forwarded to/from UDP.
```js
// node bridge.js  (npm i osc-js)
const OSC = require('osc-js');
const osc = new OSC({ plugin: new OSC.BridgePlugin({ udpClient: { port: 7000 } }) });
osc.open();                       // WS server on 8080, forwards to UDP 7000 (e.g. TouchDesigner)
// browser: const osc = new OSC(); osc.open({ port: 8080 }); osc.send(new OSC.Message('/blob/xy', x, y));
```
Tested in Node (`examples/osc_bridge_test.cjs`, run by `verify.sh` with `API_CHECK=1`): an osc-js WebSocket
client sends `/blob/xy 0.25 0.75`, the bridge forwards it to a UDP socket that decodes it intact. Not tested
from a real browser or into a real TouchDesigner/Max patch.
Or skip OSC: plain `WebSocket` + JSON between a Python tracker (`websockets` package) and p5.js. TouchDesigner
has a `WebSocket DAT` for the same (untested here).

## MediaPipe in the browser -> TouchDesigner
Browser (MediaPipe) -> WebSocket JSON -> TouchDesigner `WebSocket DAT` (parse in a callback) or via the
osc-js bridge -> `OSC In CHOP`. Running the browser on the same machine is simplest; otherwise use the
LAN IP and serve the page over HTTPS or `localhost` (camera needs a secure context).

## Privacy and consent (installations in public)
- Prefer processing on-device and **never storing frames**. Send only derived numbers (positions,
  energy, landmarks). Say so on a sign at the entrance ("This work uses a camera. No images are recorded
  or transmitted.") and keep it true.
- Local law may treat camera images, faces and body data as personal (and biometric) data - e.g. the EU/UK
  GDPR, Korea's PIPA, Illinois BIPA. Recording, face recognition or identifying people needs a legal review,
  explicit consent and a retention policy; ambient motion/pose interaction without storage is the low-risk path.
- Don't run face *recognition* (identity) when face *detection*/landmarks is enough.
- Debug views showing the raw camera feed should be off in the public build; if a mirror view is part of the
  work, don't record it.
- Children: be extra conservative (no storage, no identifiable output).
- Browser: the camera permission prompt is the consent moment for web works; stop tracks when not needed.
- Logs: aggregate counts (visitors/hour) rather than trajectories if you must log.
