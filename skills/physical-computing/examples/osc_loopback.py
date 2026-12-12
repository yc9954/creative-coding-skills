"""OSC over a real UDP loopback socket, cross-checked against python-osc (pip install python-osc).
Sends our bytes and parses them with python-osc, then the other way round, and tests pattern matching."""
import socket, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import osc_message, osc_bundle, osc_parse, osc_match
from pythonosc.osc_message_builder import OscMessageBuilder
from pythonosc.osc_message import OscMessage
from pythonosc.osc_bundle import OscBundle

rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(('127.0.0.1', 0)); rx.settimeout(2)
tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); port = rx.getsockname()[1]

# 1) our encoder -> UDP -> python-osc decoder
ours = osc_message('/table/plate/3/fill', 0.75, 3, 'sauce', b'\x01\x02\x03', True)
tx.sendto(ours, ('127.0.0.1', port)); data, _ = rx.recvfrom(4096)
m = OscMessage(data)
print('python-osc reads ours:', m.address, m.params)
assert m.address == '/table/plate/3/fill' and m.params[1:4] == [3, 'sauce', b'\x01\x02\x03'] and m.params[4] is True
assert abs(m.params[0] - 0.75) < 1e-7 and len(ours) % 4 == 0

# 2) python-osc encoder -> UDP -> our decoder, byte-identical with our encoder
b = OscMessageBuilder('/cue/go'); b.add_arg(12); b.add_arg(0.5); b.add_arg('intro')
theirs = b.build().dgram
tx.sendto(theirs, ('127.0.0.1', port)); data, _ = rx.recvfrom(4096)
kind, addr, args = osc_parse(data)
print('ours reads python-osc:', addr, args, '| bytes identical:', data == osc_message('/cue/go', 12, 0.5, 'intro'))
assert (addr, args) == ('/cue/go', [12, 0.5, 'intro']) and data == osc_message('/cue/go', 12, 0.5, 'intro')

# 3) bundle with timetag 1 ("immediately")
bun = osc_bundle(1, osc_message('/a', 1), osc_message('/b', 'x'))
pb = OscBundle(bun)
print('bundle elements via python-osc:', [(c.address, c.params) for c in pb])
assert [(c.address, c.params) for c in pb] == [('/a', [1]), ('/b', ['x'])]
assert osc_parse(bun) == ('bundle', 1, [('msg', '/a', [1]), ('msg', '/b', ['x'])])

# 4) address pattern matching (OSC 1.0 wildcards)
cases = [('/table/plate/*/fill', '/table/plate/3/fill', True), ('/table/plate/?/fill', '/table/plate/12/fill', False),
         ('/led/[0-3]', '/led/2', True), ('/led/[!0-3]', '/led/2', False), ('/{left,right}/gain', '/right/gain', True),
         ('/a/*', '/a/b/c', False)]
for p, a, want in cases:
    assert osc_match(p, a) == want, (p, a)
print(f'pattern matching: {len(cases)}/{len(cases)} cases')
print('osc_loopback: OK')
