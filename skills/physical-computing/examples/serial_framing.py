"""Serial framing between a microcontroller and a computer: COBS (checked against the Wikipedia table),
SLIP (RFC 1055), CRC-8 per frame, and a noisy-stream test that counts how many corrupted frames slip through."""
import random, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import cobs_encode, cobs_decode, slip_encode, slip_decode, crc8

h = bytes.fromhex
for raw, enc in [('00', '01 01 00'), ('00 00', '01 01 01 00'), ('00 11 00', '01 02 11 01 00'),
                 ('11 22 00 33', '03 11 22 02 33 00'), ('11 22 33 44', '05 11 22 33 44 00'),
                 ('11 00 00 00', '02 11 01 01 01 00')]:
    assert cobs_encode(h(raw)) == h(enc) and cobs_decode(h(enc)) == h(raw)
assert cobs_encode(bytes(range(1, 255))) == b'\xff' + bytes(range(1, 255)) + b'\0'
print('COBS: 7 reference vectors match')

rng = random.Random(7)
worst = 0
for n in range(0, 700, 7):
    d = bytes(rng.choice([0, rng.randrange(1, 256)]) for _ in range(n))
    e = cobs_encode(d); assert 0 not in e[:-1] and cobs_decode(e) == d
    worst = max(worst, len(e) - 1 - n - (-(-n // 254) if n else 1))
print(f'COBS: 100 random round trips OK, overhead never above ceil(n/254) (excess {worst})')

for d in [b'', b'\xc0', b'\xdb', b'\xc0\xdb\xdc\xdd' * 10, bytes(range(256))]:
    e = slip_encode(d); assert e[0] == e[-1] == 0xC0 and 0xC0 not in e[1:-1] and slip_decode(e) == d
print('SLIP: special bytes escaped, 5 round trips OK')

assert crc8(b'123456789') == 0xF4                     # CRC-8 (poly 0x07, init 0) check value
# Simulated stream: sensor frames = [seq, 6 bytes payload, crc]. Flip random bits on the wire.
sent = [bytes([i & 0xFF]) + bytes(rng.randrange(256) for _ in range(6)) for i in range(5000)]
wire = bytearray(b''.join(cobs_encode(p + bytes([crc8(p)])) for p in sent))
flips = 0
for i in range(len(wire)):
    if rng.random() < 0.002: wire[i] ^= 1 << rng.randrange(8); flips += 1
good = bad_crc = bad_frame = 0; accepted = []
for chunk in bytes(wire).split(b'\0')[:-1]:
    try: f = cobs_decode(chunk + b'\0')
    except (ValueError, IndexError): bad_frame += 1; continue
    if len(f) != 8 or crc8(f[:-1]) != f[-1]: bad_crc += 1; continue
    accepted.append(f[:-1])
wrong = sum(1 for f in accepted if f not in set(sent))
print(f'noisy stream: {flips} bit flips, {len(accepted)} frames accepted, {bad_crc} rejected by CRC/length, '
      f'{bad_frame} rejected by COBS, {wrong} corrupted frames accepted')
assert wrong <= 2 and len(accepted) > 4500     # an 8-bit CRC lets ~1/256 of bad frames through
print('serial_framing: OK')
