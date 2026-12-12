"""Compiles arduino/sensor_to_serial/framing.h on the host with g++ (no board needed) and checks that the
C++ COBS + CRC-8 produce byte-identical frames to scripts/pclib.py for 300 random payloads."""
import random, subprocess, sys, os, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from pclib import cobs_encode, crc8

exe = os.path.join(tempfile.mkdtemp(), 'host_test')
subprocess.run(['g++', '-std=c++17', '-Wall', '-Werror', '-O1', '-o', exe, os.path.join(ROOT, 'arduino', 'host_test.cpp')],
               check=True)
rng = random.Random(11)
payloads = [bytes(rng.choice([0, rng.randrange(1, 256)]) for _ in range(n))
            for n in [0, 1, 4, 253, 254, 255, 508] + [rng.randrange(1, 600) for _ in range(293)]]
r = subprocess.run([exe], input='\n'.join(p.hex() for p in payloads) + '\n', capture_output=True, text=True)
assert r.returncode == 0, f'{r.returncode} C++ round trips failed'
lines = r.stdout.split('\n')[:-1]
mism = sum(1 for p, l in zip(payloads, lines) if l != cobs_encode(p).hex() + ' ' + f'{crc8(p):02x}')
print(f'C++ framing.h vs pclib.py: {len(payloads)} payloads, {mism} mismatches, C++ round trips OK')
assert mism == 0 and len(lines) == len(payloads)
print('arduino_framing_check: OK')
