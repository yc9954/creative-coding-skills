"""Small, dependency-free helpers for installation hardware: OSC, Art-Net, sACN, SLIP/COBS framing,
CRC-8, Standard MIDI Files, sensor smoothing and LED pixel mapping. Pure Python + optional numpy.
Every function here is exercised by examples/*.py through scripts/verify.sh."""
import math, re, struct

# ---------------------------------------------------------------- OSC 1.0
def _osc_str(s):
    b = s.encode('ascii') + b'\0'
    return b + b'\0' * (-len(b) % 4)

def _osc_blob(b):
    return struct.pack('>i', len(b)) + b + b'\0' * (-len(b) % 4)

def osc_message(address, *args):
    """Encode one OSC message. ints->'i', floats->'f', str->'s', bytes->'b', True/False->'T'/'F'."""
    tags, data = ',', b''
    for a in args:
        if a is True: tags += 'T'
        elif a is False: tags += 'F'
        elif isinstance(a, int): tags += 'i'; data += struct.pack('>i', a)
        elif isinstance(a, float): tags += 'f'; data += struct.pack('>f', a)
        elif isinstance(a, str): tags += 's'; data += _osc_str(a)
        elif isinstance(a, (bytes, bytearray)): tags += 'b'; data += _osc_blob(bytes(a))
        else: raise TypeError(type(a))
    return _osc_str(address) + _osc_str(tags) + data

def osc_bundle(timetag, *elements):
    """timetag: 64-bit NTP int; 1 means 'immediately'. elements: encoded messages/bundles."""
    out = _osc_str('#bundle') + struct.pack('>Q', timetag)
    for e in elements: out += struct.pack('>i', len(e)) + e
    return out

def _read_str(buf, i):
    j = buf.index(b'\0', i)
    return buf[i:j].decode('ascii'), j + 1 + (-(j + 1 - i) % 4)

def osc_parse(buf):
    """Returns ('msg', address, [args]) or ('bundle', timetag, [parsed elements])."""
    if buf.startswith(b'#bundle\0'):
        tt = struct.unpack('>Q', buf[8:16])[0]; i = 16; els = []
        while i < len(buf):
            n = struct.unpack('>i', buf[i:i + 4])[0]; els.append(osc_parse(buf[i + 4:i + 4 + n])); i += 4 + n
        return ('bundle', tt, els)
    addr, i = _read_str(buf, 0)
    if i >= len(buf): return ('msg', addr, [])
    tags, i = _read_str(buf, i); args = []
    for t in tags[1:]:
        if t == 'i': args.append(struct.unpack('>i', buf[i:i + 4])[0]); i += 4
        elif t == 'f': args.append(struct.unpack('>f', buf[i:i + 4])[0]); i += 4
        elif t == 's': s, i = _read_str(buf, i); args.append(s)
        elif t == 'b':
            n = struct.unpack('>i', buf[i:i + 4])[0]; args.append(buf[i + 4:i + 4 + n]); i += 4 + n + (-n % 4)
        elif t == 'T': args.append(True)
        elif t == 'F': args.append(False)
        else: raise ValueError('unsupported tag ' + t)
    return ('msg', addr, args)

def osc_match(pattern, address):
    """OSC address pattern match: ? * [abc] [a-z] [!abc] {foo,bar}, per slash-separated part."""
    pp, aa = pattern.split('/'), address.split('/')
    if len(pp) != len(aa): return False
    for p, a in zip(pp, aa):
        rx = ''; k = 0
        while k < len(p):
            c = p[k]
            if c == '?': rx += '.'
            elif c == '*': rx += '.*'
            elif c == '[':
                j = p.index(']', k); body = p[k + 1:j]
                rx += '[^' + body[1:] + ']' if body.startswith('!') else '[' + body + ']'; k = j
            elif c == '{':
                j = p.index('}', k); rx += '(?:' + '|'.join(map(re.escape, p[k + 1:j].split(','))) + ')'; k = j
            else: rx += re.escape(c)
            k += 1
        if not re.fullmatch(rx, a): return False
    return True

# ---------------------------------------------------------------- Art-Net 4 ArtDmx (UDP 6454)
ARTNET_PORT = 6454
def artdmx(port_address, dmx, sequence=0, physical=0):
    """port_address: 15-bit (Net<<8 | SubNet<<4 | Universe). dmx: 2..512 bytes, padded to even length."""
    dmx = bytes(dmx)
    if len(dmx) % 2: dmx += b'\0'
    assert 2 <= len(dmx) <= 512 and 0 < port_address < 32768
    return (b'Art-Net\0' + struct.pack('<H', 0x5000) + bytes([0, 14, sequence & 0xFF, physical,
            port_address & 0xFF, (port_address >> 8) & 0x7F]) + struct.pack('>H', len(dmx)) + dmx)

def artdmx_parse(p):
    assert p[:8] == b'Art-Net\0' and struct.unpack('<H', p[8:10])[0] == 0x5000
    n = struct.unpack('>H', p[16:18])[0]
    return dict(protver=p[10] << 8 | p[11], sequence=p[12], physical=p[13],
                port_address=p[15] << 8 | p[14], data=p[18:18 + n])

# ---------------------------------------------------------------- sACN / ANSI E1.31 (UDP 5568)
SACN_PORT = 5568
def sacn(universe, dmx, cid=bytes(16), source='creative-coding', priority=100, sequence=0):
    dmx = bytes(dmx); n = len(dmx); assert 1 <= n <= 512 and 1 <= universe <= 63999
    fl = lambda length: struct.pack('>H', 0x7000 | length)
    dmp = fl(10 + 1 + n) + bytes([0x02, 0xA1]) + struct.pack('>HHH', 0, 1, n + 1) + b'\0' + dmx
    frame = (fl(77 + len(dmp)) + struct.pack('>I', 0x00000002) + source.encode()[:63].ljust(64, b'\0') +
             bytes([priority]) + b'\0\0' + bytes([sequence & 0xFF, 0]) + struct.pack('>H', universe) + dmp)
    root = struct.pack('>HH', 0x0010, 0) + b'ASC-E1.17\0\0\0'
    return root + fl(22 + len(frame)) + struct.pack('>I', 0x00000004) + cid + frame

def sacn_multicast(universe):
    return f'239.255.{universe >> 8}.{universe & 0xFF}'

def sacn_parse(p):
    assert p[4:16] == b'ASC-E1.17\0\0\0'
    assert struct.unpack('>I', p[18:22])[0] == 4 and struct.unpack('>I', p[40:44])[0] == 2 and p[117] == 2
    count = struct.unpack('>H', p[123:125])[0]
    return dict(universe=struct.unpack('>H', p[113:115])[0], priority=p[108], sequence=p[111],
                source=p[44:108].rstrip(b'\0').decode(), start_code=p[125], data=p[126:125 + count])

# ---------------------------------------------------------------- serial framing
def cobs_encode(data):
    """COBS-encode and append the 0x00 frame delimiter. Overhead <= ceil(n/254) bytes."""
    data = bytes(data); out, block, last_full = bytearray(), bytearray(), False
    for b in data:
        last_full = False
        if b == 0:
            out += bytes([len(block) + 1]) + block; block = bytearray()
        else:
            block.append(b)
            if len(block) == 254:
                out += b'\xff' + block; block = bytearray(); last_full = True
    if not last_full:          # final group, omitted when the data ends on a full 254-byte block
        out += bytes([len(block) + 1]) + block
    return bytes(out) + b'\0'

def cobs_decode(frame):
    frame = frame.rstrip(b'\0') if frame.endswith(b'\0') else frame
    out, i = bytearray(), 0
    while i < len(frame):
        code = frame[i]
        if code == 0: raise ValueError('zero inside COBS frame')
        out += frame[i + 1:i + code]; i += code
        if code < 0xFF and i < len(frame): out.append(0)
    return bytes(out)

SLIP_END, SLIP_ESC, SLIP_ESC_END, SLIP_ESC_ESC = 0xC0, 0xDB, 0xDC, 0xDD
def slip_encode(data):
    out = bytearray([SLIP_END])
    for b in data:
        if b == SLIP_END: out += bytes([SLIP_ESC, SLIP_ESC_END])
        elif b == SLIP_ESC: out += bytes([SLIP_ESC, SLIP_ESC_ESC])
        else: out.append(b)
    return bytes(out + bytes([SLIP_END]))

def slip_decode(frame):
    out, esc = bytearray(), False
    for b in frame:
        if b == SLIP_END: continue
        if esc: out.append({SLIP_ESC_END: SLIP_END, SLIP_ESC_ESC: SLIP_ESC}[b]); esc = False
        elif b == SLIP_ESC: esc = True
        else: out.append(b)
    return bytes(out)

def crc8(data, poly=0x07, init=0x00):
    """CRC-8 (poly 0x07, the 'CRC-8/SMBUS' parameters). Same code fits in an Arduino sketch."""
    c = init
    for b in data:
        c ^= b
        for _ in range(8): c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c

# ---------------------------------------------------------------- Standard MIDI File (format 0)
def _vlq(n):
    out = [n & 0x7F]; n >>= 7
    while n: out.insert(0, (n & 0x7F) | 0x80); n >>= 7
    return bytes(out)

def smf_format0(events, ticks_per_beat=480, tempo_us=500000):
    """events: list of (abs_tick, status, data1, data2). Returns SMF bytes with tempo + end-of-track."""
    trk = b'\0\xff\x51\x03' + tempo_us.to_bytes(3, 'big'); last = 0
    for tick, st, d1, d2 in sorted(events, key=lambda e: (e[0], e[1] & 0xF0 == 0x90)):
        trk += _vlq(tick - last) + bytes([st, d1 & 0x7F, d2 & 0x7F]); last = tick
    trk += b'\0\xff\x2f\0'
    return b'MThd' + struct.pack('>IHHH', 6, 0, 1, ticks_per_beat) + b'MTrk' + struct.pack('>I', len(trk)) + trk

# ---------------------------------------------------------------- sensor smoothing
class EMA:
    def __init__(self, alpha): self.a, self.y = alpha, None
    def __call__(self, x):
        self.y = x if self.y is None else self.y + self.a * (x - self.y); return self.y

class OneEuro:
    """1-euro filter (Casiez et al., CHI 2012): a low-pass whose cutoff rises with speed."""
    def __init__(self, rate, min_cutoff=1.0, beta=0.0, d_cutoff=1.0):
        self.rate, self.mc, self.beta, self.dc = rate, min_cutoff, beta, d_cutoff
        self.x = self.dx = None
    def _alpha(self, cutoff):
        tau = 1.0 / (2 * math.pi * cutoff); te = 1.0 / self.rate
        return 1.0 / (1.0 + tau / te)
    def __call__(self, x):
        if self.x is None: self.x, self.dx = x, 0.0; return x
        dx = (x - self.x) * self.rate
        self.dx += self._alpha(self.dc) * (dx - self.dx)
        cutoff = self.mc + self.beta * abs(self.dx)
        self.x += self._alpha(cutoff) * (x - self.x)
        return self.x

class Hysteresis:
    """Schmitt trigger: turns on above `on`, off below `off` (on > off). Stops chatter near a threshold."""
    def __init__(self, on, off): self.on, self.off, self.state = on, off, False
    def __call__(self, x):
        if not self.state and x > self.on: self.state = True
        elif self.state and x < self.off: self.state = False
        return self.state

# ---------------------------------------------------------------- LED pixel mapping
def serpentine_xy(w, h):
    """Index -> (x, y) for a zig-zag wired matrix starting top-left going right."""
    return [((i % w) if (i // w) % 2 == 0 else (w - 1 - i % w), i // w) for i in range(w * h)]

def ring_xy(n, cx, cy, r, start_deg=-90):
    return [(cx + r * math.cos(math.radians(start_deg + 360 * i / n)),
             cy + r * math.sin(math.radians(start_deg + 360 * i / n))) for i in range(n)]

def gamma_table(g=2.2):
    return bytes(round(255 * (i / 255) ** g) for i in range(256))

def power_budget(pixels_rgb, ma_per_channel, volts, idle_ma_per_led=0.0):
    """pixels_rgb: iterable of (r,g,b) 0..255 after brightness/gamma. Returns (amps, watts).
    ma_per_channel comes from your LED's datasheet (or a measurement) at full on."""
    ma = sum((r + g + b) / 255 * ma_per_channel + idle_ma_per_led for r, g, b in pixels_rgb)
    return ma / 1000, ma / 1000 * volts

def limit_brightness(pixels_rgb, ma_per_channel, max_amps, idle_ma_per_led=0.0):
    """Uniform scale (0..1) on the colour channels that keeps the frame under max_amps.
    Idle current (the LED's own chip) does not scale with brightness, so it is taken off first."""
    pixels_rgb = list(pixels_rgb)
    idle = len(pixels_rgb) * idle_ma_per_led / 1000
    chan, _ = power_budget(pixels_rgb, ma_per_channel, 1)
    if chan + idle <= max_amps: return 1.0
    return max(0.0, (max_amps - idle) / chan)
