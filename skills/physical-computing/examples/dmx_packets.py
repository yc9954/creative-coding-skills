"""Builds Art-Net ArtDmx and sACN (E1.31) packets, checks every header field at its spec offset,
sends one ArtDmx frame over UDP loopback and parses it back."""
import socket, struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import artdmx, artdmx_parse, sacn, sacn_parse, sacn_multicast

# 12 RGB fixtures at DMX addresses 1, 4, 7 ... (3 channels each), a warm gradient
dmx = bytearray(512)
for k in range(12):
    dmx[3 * k:3 * k + 3] = bytes([255, int(40 + 15 * k), int(10 * k)])

# Art-Net: Net 0, Sub-Net 0, Universe 1 -> Port-Address 1
p = artdmx(port_address=(0 << 8) | (0 << 4) | 1, dmx=dmx, sequence=7)
assert p[0:8] == b'Art-Net\x00' and p[8:10] == b'\x00\x50'           # OpDmx 0x5000, low byte first
assert p[10:12] == b'\x00\x0e' and p[12] == 7 and p[14] == 1 and p[15] == 0
assert struct.unpack('>H', p[16:18])[0] == 512 and len(p) == 18 + 512
r = artdmx_parse(p); assert r['data'] == bytes(dmx) and r['port_address'] == 1
p2 = artdmx(port_address=(3 << 8) | (2 << 4) | 5, dmx=b'\x01\x02\x03')      # odd length gets padded
assert artdmx_parse(p2)['port_address'] == 0x325 and struct.unpack('>H', p2[16:18])[0] == 4
print(f'ArtDmx: {len(p)} bytes, header fields OK, odd length padded to 4, port-address 0x{0x325:03x} round-trips')

rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(('127.0.0.1', 0)); rx.settimeout(2)
socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(p, ('127.0.0.1', rx.getsockname()[1]))
got, _ = rx.recvfrom(1024); assert artdmx_parse(got)['data'][:6] == bytes([255, 40, 0, 255, 55, 10])
print('ArtDmx over UDP loopback: received and parsed (real port is 6454)')

s = sacn(universe=1, dmx=dmx, source='dinner-show', priority=100, sequence=42)
assert s[0:2] == b'\x00\x10' and s[4:16] == b'ASC-E1.17\x00\x00\x00'
assert struct.unpack('>I', s[18:22])[0] == 4 and struct.unpack('>I', s[40:44])[0] == 2 and s[117] == 2
assert struct.unpack('>H', s[16:18])[0] & 0x0FFF == len(s) - 16              # root PDU length
assert struct.unpack('>H', s[38:40])[0] & 0x0FFF == len(s) - 38              # framing PDU length
assert struct.unpack('>H', s[115:117])[0] & 0x0FFF == len(s) - 115           # DMP PDU length
q = sacn_parse(s)
assert (q['universe'], q['priority'], q['sequence'], q['source'], q['start_code']) == (1, 100, 42, 'dinner-show', 0)
assert q['data'] == bytes(dmx) and len(s) == 638
print(f'sACN: {len(s)} bytes, PDU lengths consistent, multicast group {sacn_multicast(1)}, universe 300 -> {sacn_multicast(300)}')
print('dmx_packets: OK')
