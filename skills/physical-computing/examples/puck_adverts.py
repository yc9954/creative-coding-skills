"""Read Puck.js sensor beacons (puck/sensor_beacon.js) from BLE advertisements and forward them as OSC.

The beacon puts 7 bytes of manufacturer data under company ID 0x0590 (Espruino). A scanner sees an
advertising packet made of AD structures: [length][type][value...]; type 0xFF is manufacturer-specific
data whose first two bytes are the company ID, little-endian (0x90 0x05 for 0x0590).

  python3 examples/puck_adverts.py --scan [--osc 127.0.0.1:9000]   # needs bleak + a Bluetooth adapter
  python3 examples/puck_adverts.py --selftest --js puck/sensor_beacon.js --out sim.png
The self-test runs the device script in Node against a small Espruino stand-in (NRF, Puck, E, BTN,
setWatch, timers), turns each setAdvertising call into the bytes a radio would send, decodes them
here, checks every field, and plots a simulated two-minute session.
"""
import argparse, json, os, socket, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pclib import osc_message, osc_parse

ESPRUINO_ID = 0x0590
FIELDS = ('version', 'seq', 'light', 'temp_c', 'battery', 'presses', 'held')


def ad_structures(adv):
    """Split raw advertising bytes into (type, value) pairs. Stops at a zero length (padding)."""
    out, i = [], 0
    while i < len(adv):
        n = adv[i]
        if n == 0: break
        if i + 1 + n > len(adv): raise ValueError('truncated AD structure')
        out.append((adv[i + 1], bytes(adv[i + 2:i + 1 + n]))); i += 1 + n
    return out


def manufacturer_data(adv):
    """{company_id: payload} from raw advertising bytes (the same shape bleak gives you)."""
    return {v[0] | v[1] << 8: v[2:] for t, v in ad_structures(adv) if t == 0xFF and len(v) >= 2}


def decode(payload):
    if len(payload) < 7 or payload[0] != 1: return None              # unknown format: ignore
    t = payload[3] - 256 if payload[3] > 127 else payload[3]
    return dict(version=payload[0], seq=payload[1], light=payload[2] / 255, temp_c=t / 2,
                battery=payload[4], presses=payload[5], held=bool(payload[6] & 1))


class Tracker:
    """Per-device state: drop repeats (a beacon sends the same packet many times), count presses
    across the 255 -> 0 wrap, and turn readings into OSC messages."""
    def __init__(self): self.last = {}

    def update(self, addr, r):
        prev = self.last.get(addr)
        if prev and prev['seq'] == r['seq']: return []                 # same update, heard again
        new_presses = 0 if prev is None else (r['presses'] - prev['presses']) & 255
        self.last[addr] = r
        msgs = [osc_message(f'/puck/{addr}/light', float(r['light'])),
                osc_message(f'/puck/{addr}/temp', float(r['temp_c'])),
                osc_message(f'/puck/{addr}/battery', int(r['battery']))]
        msgs += [osc_message(f'/puck/{addr}/press', 1)] * new_presses
        return msgs


def advertising_bytes(name_flags, manufacturer, data):
    """What the radio sends for setAdvertising({}, {manufacturer, manufacturerData}): a flags AD
    (LE General Discoverable, BR/EDR not supported) then the manufacturer-specific AD."""
    flags = bytes([2, 0x01, 0x06]) if name_flags else b''
    body = bytes([manufacturer & 255, manufacturer >> 8]) + bytes(data)
    adv = flags + bytes([len(body) + 1, 0xFF]) + body
    if len(adv) > 31: raise ValueError(f'advertising data is {len(adv)} bytes; BLE 4 allows 31')
    return adv


STUB = r"""
// Minimal Espruino stand-in for running a Puck.js script under Node. Only what sensor_beacon.js uses.
const log = []; let now = 0, timers = [], watches = [], btn = 0, nextId = 1;
const sim = { light: t => 0.5 + 0.45 * Math.sin(t / 9), temp: t => 21.3 + t / 60, batt: t => 97 - Math.floor(t / 50) };
global.E = { getTemperature: () => sim.temp(now / 1000), getBattery: () => sim.batt(now / 1000) };
global.Puck = { light: () => sim.light(now / 1000) };
global.BTN = { read: () => btn }; global.LED2 = 'LED2';
global.digitalPulse = () => {};
global.NRF = { setAdvertising: (data, opt) => log.push({ t: now, data, opt }) };
global.setInterval = (fn, ms) => { timers.push({ fn, ms, at: now + ms, id: nextId }); return nextId++; };
global.setWatch = (fn, pin, opt) => { watches.push({ fn, pin, opt }); return nextId++; };
const press = () => { btn = 1; watches.forEach(w => w.pin === BTN && w.fn({ state: true, time: now / 1000 })); btn = 0; };
require(process.argv[2]);
const presses = [15000, 15400, 61000, 61200, 61400, 98000];          // ms
for (now = 0; now <= 120000; now += 100) {
  if (presses.includes(now)) press();
  for (const t of timers) if (now >= t.at) { t.at += t.ms; t.fn(); }
}
process.stdout.write(JSON.stringify(log));
"""


def selftest(js, out):
    with tempfile.TemporaryDirectory() as d:
        stub = os.path.join(d, 'espruino_stub.js'); open(stub, 'w').write(STUB)
        log = json.loads(subprocess.run(['node', stub, os.path.abspath(js)], check=True,
                                        capture_output=True, text=True).stdout)
    assert log, 'the script never called NRF.setAdvertising'
    tr, series, osc = Tracker(), [], []
    for call in log:
        opt = call['opt']
        assert opt['manufacturer'] == ESPRUINO_ID and opt.get('showName') is False
        assert all(isinstance(b, int) and 0 <= b <= 255 for b in opt['manufacturerData']), 'bytes only'
        adv = advertising_bytes(True, opt['manufacturer'], opt['manufacturerData'])
        md = manufacturer_data(adv)
        assert list(md) == [ESPRUINO_ID] and adv[3:7] == bytes([len(md[ESPRUINO_ID]) + 3, 0xFF, 0x90, 0x05])
        r = decode(md[ESPRUINO_ID]); assert r, 'payload did not decode'
        t = call['t'] / 1000
        assert abs(r['light'] - (0.5 + 0.45 * __import__('math').sin(t / 9))) <= 0.5 / 255 + 1e-9
        assert abs(r['temp_c'] - (21.3 + t / 60)) <= 0.25 + 1e-9 and r['battery'] == 97 - int(t // 50)
        for heard in range(3):                                    # each packet is heard several times
            osc += tr.update('aabb', r)
        series.append((t, r))
    n_press = sum(1 for m in osc if osc_parse(m)[1].endswith('/press'))
    assert n_press == 6, f'expected 6 presses forwarded, got {n_press}'
    assert len(osc) == 3 * len(log) + 6, 'duplicates of the same update must be dropped'
    assert decode(bytes([2, 0, 0, 0, 0, 0, 0])) is None and decode(b'\x01') is None
    assert manufacturer_data(bytes([2, 1, 6, 0, 0])) == {}                   # zero-length padding
    # press counter wrap: 254 -> 3 is 5 new presses
    w = Tracker(); w.update('x', dict(seq=1, presses=254, light=0, temp_c=0, battery=0))
    assert len(w.update('x', dict(seq=2, presses=3, light=0, temp_c=0, battery=0))) == 3 + 5
    print(f'selftest: {len(log)} advertising updates decoded, {len(osc)} OSC messages, 6 presses, wrap ok')
    if out: plot(series, out)


def plot(series, out):
    from PIL import Image, ImageDraw
    W, H, pad = 900, 420, 40
    im = Image.new('RGB', (W, H), (14, 16, 22)); d = ImageDraw.Draw(im)
    t1 = series[-1][0] or 1
    x = lambda t: pad + (W - 2 * pad) * t / t1
    lanes = [('light', 0, 1, (250, 200, 80)), ('temp_c', 21, 23.5, (240, 110, 90)), ('battery', 94, 98, (110, 200, 140))]
    for k, (name, lo, hi, col) in enumerate(lanes):
        y0, y1 = pad + k * 100 + 90, pad + k * 100
        d.text((8, y1), name, fill=col)
        pts = [(x(t), y0 + (y1 - y0) * (r[name] - lo) / (hi - lo)) for t, r in series]
        d.line(pts, fill=col, width=2)
    yb = H - 40; d.text((8, yb - 12), 'presses', fill=(150, 170, 255)); prev = series[0][1]['presses']
    for t, r in series:
        if r['presses'] != prev: d.ellipse([x(t) - 5, yb - 5, x(t) + 5, yb + 5], fill=(150, 170, 255))
        prev = r['presses']
    d.text((W - 260, H - 18), 'simulated Puck.js beacon, 120 s', fill=(140, 140, 150))
    im.save(out); print('wrote', out)


async def scan(osc_to):
    from bleak import BleakScanner                                   # pip install bleak
    host, port = osc_to.split(':'); sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    tr = Tracker()

    def seen(device, adv):
        p = adv.manufacturer_data.get(ESPRUINO_ID)
        r = decode(p) if p else None
        if r:
            for m in tr.update(device.address.replace(':', '').lower(), r): sock.sendto(m, (host, int(port)))
            print(device.address, r)
    async with BleakScanner(seen):
        import asyncio
        while True: await asyncio.sleep(1)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--scan', action='store_true')
    ap.add_argument('--js', default=os.path.join(os.path.dirname(__file__), '..', 'puck', 'sensor_beacon.js'))
    ap.add_argument('--out'); ap.add_argument('--osc', default='127.0.0.1:9000')
    a = ap.parse_args()
    if a.scan:
        import asyncio; asyncio.run(scan(a.osc))
    else:
        selftest(a.js, a.out)
