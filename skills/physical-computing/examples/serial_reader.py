"""Reads COBS frames from sensor_to_serial.ino on a real serial port and forwards the value as OSC.
Needs hardware and `pip install pyserial` (untested here). With --selftest it feeds synthetic bytes
through the same decoder instead, which scripts/verify.sh runs."""
import argparse, socket, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import cobs_encode, cobs_decode, crc8, osc_message, EMA

def frames(byte_iter):
    buf = bytearray()
    for b in byte_iter:
        if b: buf.append(b); continue
        try: f = cobs_decode(bytes(buf) + b'\0')
        except (ValueError, IndexError): f = b''
        buf.clear()
        if len(f) == 4 and crc8(f[:3]) == f[3]: yield f[0], f[1] << 8 | f[2]

ap = argparse.ArgumentParser(); ap.add_argument('--port', default='/dev/ttyACM0'); ap.add_argument('--baud', type=int, default=115200)
ap.add_argument('--osc', default='127.0.0.1:9000'); ap.add_argument('--selftest', action='store_true'); a = ap.parse_args()
host, port = a.osc.split(':'); out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

if a.selftest:
    stream = b''.join(cobs_encode(bytes([s & 0xFF, v >> 8, v & 0xFF, crc8(bytes([s & 0xFF, v >> 8, v & 0xFF]))]))
                      for s, v in enumerate(range(0, 1024, 8)))
    got = list(frames(stream))
    assert [v for _, v in got] == list(range(0, 1024, 8))
    print(f'selftest: {len(got)} frames decoded, values 0..{got[-1][1]}; would send /sensor/0 floats to {a.osc}')
    sys.exit(0)

import serial                                    # pip install pyserial
ser = serial.Serial(a.port, a.baud, timeout=1); last = None; smooth = EMA(0.3)
def serial_bytes():
    while True:
        yield from ser.read(ser.in_waiting or 1)      # bytes iterate as ints; empty on timeout
for seq, v in frames(serial_bytes()):
    if last is not None and (seq - last) & 0xFF != 1: print('dropped', (seq - last - 1) & 0xFF, 'frames')
    last = seq
    out.sendto(osc_message('/sensor/0', smooth(v / 1023.0)), (host, int(port)))
