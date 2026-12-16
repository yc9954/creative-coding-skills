# Protocols for installations

All byte layouts below are implemented in `scripts/pclib.py` and checked by `scripts/verify.sh`.

## OSC 1.0 (Open Sound Control)
- Packet = message or bundle. Message = address (OSC-string starting `/`) + type-tag string (starts `,`)
  + arguments. Every field is padded with zeros to a multiple of 4 bytes; numbers are big-endian.
- Tags: `i` int32, `f` float32, `s` string, `b` blob (int32 size + bytes + padding). Common extras:
  `T`/`F` (no data), `h` int64, `d` float64, `t` timetag.
- Bundle = `#bundle\0` + 8-byte NTP timetag (`1` = immediately) + elements, each prefixed with an int32 size.
- Over UDP one datagram is one packet. Over TCP each packet is prefixed by its int32 size (OSC 1.0).
- Address patterns: `?` one char, `*` any run, `[abc]`, `[a-z]`, `[!abc]`, `{foo,bar}`; matched part by part
  between slashes (so `/a/*` does not match `/a/b/c`).
- Tools: python-osc (Python), `osc` / `node-osc` (Node), oscP5 (Processing), ofxOsc (openFrameworks),
  TouchDesigner OSC In/Out CHOP/DAT, Max `udpsend`/`udpreceive`, Pd `netreceive -u -b` + `oscparse`.
- Gotcha: UDP drops packets silently. For "go" cues send state (`/scene 3`) not toggles, and resend at a
  steady rate, so a lost packet is repaired by the next one.

## DMX512 over Ethernet: Art-Net 4 and sACN (ANSI E1.31)
- A DMX universe = 512 channel bytes. A fixture uses consecutive channels from its start address
  (an RGB par: 3 channels; moving heads often 10-40). Map fixtures in a table and write it down.
- **Art-Net ArtDmx** (UDP port 6454): `Art-Net\0`, OpCode 0x5000 sent low byte first, ProtVer 14,
  Sequence (0 disables), Physical, SubUni, Net, Length (big-endian, even, 2-512), data.
  15-bit Port-Address = Net (7 bits) << 8 | Sub-Net (4) << 4 | Universe (4); valid 1-32767.
- **sACN / E1.31** (UDP port 5568, multicast `239.255.<universe hi>.<universe lo>`): root layer with the
  `ASC-E1.17` identifier and a 16-byte CID (make one UUID per sender and keep it), framing layer with a
  64-byte source name, priority (default 100; higher wins when two sources send the same universe),
  sequence and universe (1-63999), DMP layer with start code 0 then up to 512 values. A full packet is 638 bytes.
- Send at a steady rate (consoles commonly refresh around 30-44 Hz) even when nothing changes.
- Libraries: `sacn` (Python, Node), `stupidArtnet` / OLA (Open Lighting Architecture), TouchDesigner DMX Out CHOP.

## MIDI
- Status bytes: Note Off 0x8n, Note On 0x9n, Control Change 0xBn (controllers 0-119; 120-127 are channel
  mode), Program Change 0xCn, Pitch Bend 0xEn (14-bit, centre 0x2000), Clock 0xF8 (24 per quarter note),
  Start 0xFA, Stop 0xFC. Data bytes are 7-bit (0-127). `n` is the channel 0-15.
- Standard MIDI File: `MThd` (format, tracks, ticks per beat) + `MTrk` chunks of delta-time (variable-length
  quantity) + event. `pclib.smf_format0` writes one; mido (`pip install mido`) reads and writes them, and
  with python-rtmidi it opens real ports.
- MIDI controllers are the cheapest physical UI for a show: 8 faders map well to 8 parameters.

## Timecode: SMPTE LTC and MIDI timecode (MTC)
- Rates: 24, 25, 29.97 drop-frame and 30 fps. Drop-frame keeps frame counting at 30 per second but skips
  labels 00 and 01 at the start of every minute except each tenth minute, so 10 minutes hold 17982 frames
  and one hour of 29.97 DF is 107892 frames, 3.6 ms off the wall clock. Counting 30 fps non-drop at 29.97
  drifts 3.6 s per hour. Write drop-frame times with a `;` before the frames (`01:00:59;29`).
- LTC is audio: 80 bits per frame, biphase mark (a transition at every bit edge, and a 1 has another one
  in the middle). Bits 0-63 carry BCD frames, seconds, minutes, hours, user bits and flags (bit 10 is the
  drop-frame flag); bits 64-79 are the sync word `0011111111111101`. Read backwards it arrives as
  `1011111111111100`, which is how a decoder knows the tape runs in reverse. A polarity bit (27, or 59 at
  25 fps) makes the number of zeros even, so every frame starts on the same edge.
- Decoding LTC means finding transitions, not levels, so it survives inverted wiring, a gain change and
  speed changes: track the bit period from the long intervals and treat two short intervals as a 1.
- MTC sends time over MIDI as 8 quarter-frame messages (`F1 0n`, n = piece << 4 | nibble), 4 per frame:
  frames low/high, seconds, minutes, hours low, and hours high with the rate code (0=24, 1=25, 2=29.97 DF,
  3=30) in bits 5-6 of the hour. The full time is known only after all 8 pieces, 2 frames later, so a
  receiver adds 2 frames. A full-frame SysEx `F0 7F 7F 01 01 hh mm ss ff F7` jumps to a time at once
  (after a locate or a stop). Pieces arrive 7..0 when running backwards.
- libltc (LGPL-3, `apt install libltc-dev`) is the usual C library for LTC encode and decode.
  `examples/timecode_sync.py` does it in numpy and checks itself against libltc through
  `examples/timecode/ltc_ref.c`.

## Serial between a microcontroller and a computer
- Raw `Serial.print` lines are fine for debugging but have no framing or checksum. For data use binary
  frames: payload + CRC-8, COBS-encoded, `0x00` delimiter. COBS adds at most 1 byte per 254, and the
  receiver resyncs at the next zero after a glitch. SLIP (RFC 1055: END 0xC0, ESC 0xDB) is the older option
  and what OSC-over-serial (SLIP-OSC) uses.
- Put a sequence byte in every frame to count drops. Budget bandwidth: bytes per frame x fps x 10 bits per byte
  must stay under the baud rate (115200 baud is about 11.5 kB/s).
- Browser: the Web Serial API reads the same frames (secure context, user click, limited browser support).

## Browser hardware APIs
Web Serial, WebMIDI (`navigator.requestMIDIAccess`, `onmidimessage` gives raw status/data bytes), WebHID and
Web Bluetooth all need a secure context and user permission, and support varies by browser (check MDN's
compatibility tables). For a kiosk, pin the browser version you tested.
