#!/usr/bin/env python3
"""OSCQuery host for a generative sketch, plus a client that builds a control panel from the namespace.

OSCQuery (the Vidvox OSCQueryProposal, used by ossia score, VDMX, TouchDesigner's OSCQuery COMPs,
Chataigne and VRChat) lets a controller ask an app "which OSC addresses do you have, of what type, in
what range" instead of typing addresses by hand. This file implements the host side from the spec:

- HTTP JSON namespace: GET /sketch returns the node with FULL_PATH, CONTENTS, TYPE, VALUE, RANGE,
  ACCESS, CLIPMODE, UNIT, DESCRIPTION, TAGS; GET /sketch/twist?VALUE returns only {"VALUE": [...]};
  GET /?HOST_INFO returns NAME, EXTENSIONS, OSC_IP/OSC_PORT/OSC_TRANSPORT and WS_IP/WS_PORT.
  404 for a missing address, 400 for an unknown or unsupported attribute, 204 for VALUE on a node
  that is not readable (ACCESS 0 or 2).
- OSC over UDP (python-osc) writes values, with RANGE + CLIPMODE applied ("both" clips, "none" keeps
  out-of-range values) and RANGE VALS used as an enum (values outside VALS are rejected).
- WebSocket (websockets package, optional): LISTEN / IGNORE an exact address, value changes stream as
  binary OSC frames, and PATH_ADDED is sent as a JSON text frame when a node is added at runtime.

The client side reads the namespace over HTTP and turns each method into a widget by its TYPE/RANGE/ACCESS
(slider, toggle, swatch, dropdown, XY pad, button, readout), then renders the sketch from the values it
reads back. `--selftest` runs the checks; `--out panel.png` renders the panel and the sketch;
`--serve` keeps the host running so a real controller can connect (zeroconf advertising not included).

Written from the OSCQueryProposal README; no code copied. Requires python-osc, numpy, Pillow; websockets
for the streaming part (its checks are skipped without it).
"""
import argparse, asyncio, json, math, struct, sys, threading, time, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
from PIL import Image, ImageDraw
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import ThreadingOSCUDPServer
from pythonosc.osc_message_builder import OscMessageBuilder
from pythonosc.osc_message import OscMessage
from pythonosc.udp_client import SimpleUDPClient

try:
    from websockets.asyncio.server import serve as ws_serve
    from websockets.sync.client import connect as ws_connect
    HAVE_WS = True
except ImportError:
    HAVE_WS = False

ATTRS = ('FULL_PATH', 'CONTENTS', 'TYPE', 'VALUE', 'RANGE', 'ACCESS', 'CLIPMODE', 'UNIT', 'DESCRIPTION',
         'TAGS', 'EXTENDED_TYPE', 'CRITICAL', 'OVERLOADS', 'HTML')
SUPPORTED = {'FULL_PATH', 'CONTENTS', 'TYPE', 'VALUE', 'RANGE', 'ACCESS', 'CLIPMODE', 'UNIT', 'DESCRIPTION', 'TAGS'}


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


class Node:
    def __init__(self, path, type=None, value=None, range=None, access=None, clipmode=None, unit=None,
                 description=None, tags=None):
        self.path, self.type, self.value, self.range, self.access = path, type, value, range, access
        self.clipmode, self.unit, self.description, self.tags = clipmode, unit, description, tags
        self.children = {}   # name -> Node; a node with no TYPE and children is a container
        self.writes = 0      # how many accepted OSC writes (used for the write-only bang)

    def to_json(self, recurse=True):
        j = {'FULL_PATH': self.path}
        if self.type is not None: j['TYPE'] = self.type
        if self.access is not None: j['ACCESS'] = self.access
        if self.type is not None and self.access in (1, 3) and self.value is not None: j['VALUE'] = self.value
        for k, v in (('RANGE', self.range), ('CLIPMODE', self.clipmode), ('UNIT', self.unit),
                     ('DESCRIPTION', self.description), ('TAGS', self.tags)):
            if v is not None: j[k] = v
        if self.children:
            j['CONTENTS'] = {n: (c.to_json() if recurse else {'FULL_PATH': c.path}) for n, c in self.children.items()}
        return j


class Host:
    def __init__(self, name='cc-sketch'):
        self.name, self.root, self.lock = name, Node('/'), threading.RLock()
        self.listeners = {}   # websocket -> set of paths
        self.ws_loop = None
        self.http = self.osc = None
        self.ws_port = None

    # --- namespace
    def add(self, path, **attrs):
        with self.lock:
            parts, node = [p for p in path.split('/') if p], self.root
            for i, p in enumerate(parts):
                if p not in node.children:
                    node.children[p] = Node('/' + '/'.join(parts[:i + 1]))
                node = node.children[p]
            for k, v in attrs.items(): setattr(node, k, v)
        self._broadcast_json({'COMMAND': 'PATH_ADDED', 'DATA': path})
        return node

    def find(self, path):
        node = self.root
        for p in [p for p in path.split('/') if p]:
            node = node.children.get(p)
            if node is None: return None
        return node

    def methods(self, node=None):
        node = node or self.root
        out = [node] if node.type is not None else []
        for c in node.children.values(): out += self.methods(c)
        return out

    # --- values
    def write(self, path, args):
        """Apply an incoming OSC message. Returns True if the value changed or a bang was accepted."""
        with self.lock:
            n = self.find(path)
            if n is None or n.type is None or n.access in (0, 1): return False
            if n.type == 'N':
                n.writes += 1; self._broadcast_value(n, []); return True
            vals = list(args)
            # python-osc gives T/F as bools and 'r' as one packed 32-bit int 0xRRGGBBAA
            if n.type == 'r' and vals and isinstance(vals[0], int) and not isinstance(vals[0], bool):
                vals = ['#%08X' % vals[0]]
            if len(vals) != len(n.type): return False
            new = []
            for i, (t, v) in enumerate(zip(n.type, vals)):
                rng = n.range[i] if n.range else None
                cm = n.clipmode[i] if n.clipmode else 'none'
                if t in 'if':
                    if not isinstance(v, (int, float)) or isinstance(v, bool): return False
                    v = int(round(v)) if t == 'i' else f32(float(v))
                    if rng and 'MIN' in rng and cm in ('low', 'both'): v = max(v, rng['MIN'])
                    if rng and 'MAX' in rng and cm in ('high', 'both'): v = min(v, rng['MAX'])
                elif t in 'TF':
                    if not isinstance(v, bool): return False
                elif t == 's':
                    if not isinstance(v, str): return False
                if rng and 'VALS' in rng and v not in rng['VALS']: return False
                new.append(v)
            n.writes += 1
            changed = new != n.value
            n.value = new
        if changed: self._broadcast_value(n, new)
        return changed

    # --- websocket side
    def _broadcast_json(self, msg):
        if not self.ws_loop: return
        data = json.dumps(msg)
        for ws in list(self.listeners):
            asyncio.run_coroutine_threadsafe(ws.send(data), self.ws_loop)

    def _broadcast_value(self, node, vals):
        if not self.ws_loop: return
        b = OscMessageBuilder(node.path)
        for t, v in zip(node.type, vals):
            if t == 'r':
                b.add_arg(int(v[1:], 16), 'r')
            elif t in 'TF':
                b.add_arg(bool(v))
            else:
                b.add_arg(v, t)
        data = b.build().dgram
        for ws, paths in list(self.listeners.items()):
            if node.path in paths:
                asyncio.run_coroutine_threadsafe(ws.send(data), self.ws_loop)

    async def _ws_handler(self, ws):
        self.listeners[ws] = set()
        try:
            async for msg in ws:
                if isinstance(msg, str):
                    try: cmd = json.loads(msg)
                    except ValueError: continue
                    if cmd.get('COMMAND') == 'LISTEN': self.listeners[ws].add(cmd.get('DATA'))
                    elif cmd.get('COMMAND') == 'IGNORE': self.listeners[ws].discard(cmd.get('DATA'))
                else:   # binary frames carry OSC packets, same as UDP
                    m = OscMessage(msg); self.write(m.address, m.params)
        finally:
            self.listeners.pop(ws, None)

    # --- servers
    def start(self, ip='127.0.0.1'):
        host = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def send_json(self, code, obj=None):
                body = b'' if obj is None else json.dumps(obj).encode()
                self.send_response(code)
                if obj is not None: self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

            def do_GET(self):
                u = urllib.parse.urlsplit(self.path)   # the fragment is dropped here, as the spec asks
                path, q = urllib.parse.unquote(u.path) or '/', u.query
                if q == 'HOST_INFO': return self.send_json(200, host.host_info())
                with host.lock:
                    n = host.find(path)
                    if n is None: return self.send_json(404)
                    if not q: return self.send_json(200, n.to_json())
                    if q not in ATTRS or q not in SUPPORTED: return self.send_json(400)
                    j = n.to_json()
                    if q == 'VALUE' and n.type is not None and n.access in (0, 2): return self.send_json(204)
                    if q not in j: return self.send_json(204)
                    return self.send_json(200, {q: j[q]})

        self.http = ThreadingHTTPServer((ip, 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        disp = Dispatcher()
        # return None: newer python-osc sends a handler's return value back as a reply message
        disp.set_default_handler(lambda addr, *args: (self.write(addr, args), None)[1])
        self.osc = ThreadingOSCUDPServer((ip, 0), disp)
        threading.Thread(target=self.osc.serve_forever, daemon=True).start()
        if HAVE_WS:
            ready = threading.Event()

            def run():
                async def main():
                    async with ws_serve(self._ws_handler, ip, 0) as srv:
                        self.ws_port = srv.sockets[0].getsockname()[1]; ready.set()
                        await asyncio.Future()
                self.ws_loop = asyncio.new_event_loop()
                self.ws_loop.run_until_complete(main())
            threading.Thread(target=run, daemon=True).start(); ready.wait(5)
        self.ip = ip
        return self

    def host_info(self):
        ext = {k: True for k in ('ACCESS', 'VALUE', 'RANGE', 'DESCRIPTION', 'TAGS', 'UNIT', 'CLIPMODE')}
        ext.update({k: False for k in ('EXTENDED_TYPE', 'CRITICAL', 'OVERLOADS', 'HTML')})
        ext.update({k: HAVE_WS for k in ('LISTEN', 'PATH_ADDED')})
        info = {'NAME': self.name, 'EXTENSIONS': ext, 'OSC_IP': self.ip, 'OSC_PORT': self.osc.server_address[1],
                'OSC_TRANSPORT': 'UDP'}
        if self.ws_port: info.update({'WS_IP': self.ip, 'WS_PORT': self.ws_port})
        return info

    def stop(self):
        self.http.shutdown(); self.osc.shutdown()


def sketch_host():
    h = Host('cc-sketch')
    h.add('/sketch', description='ring sketch parameters')
    h.add('/sketch/rings', type='i', value=[9], access=3, range=[{'MIN': 3, 'MAX': 24}], clipmode=['both'],
          description='number of rings')
    h.add('/sketch/twist', type='f', value=[0.25], access=3, range=[{'MIN': 0.0, 'MAX': 1.0}], clipmode=['both'],
          unit=['turns'], description='twist per ring', tags=['motion'])
    h.add('/sketch/sides', type='i', value=[6], access=3, range=[{'VALS': [3, 4, 5, 6, 8, 12]}],
          description='polygon sides (enum)')
    h.add('/sketch/shape', type='s', value=['polygon'], access=3, range=[{'VALS': ['polygon', 'star', 'circle']}],
          description='ring shape')
    h.add('/sketch/color', type='r', value=['#E0603AFF'], access=3, description='ring colour')
    h.add('/sketch/mirror', type='T', value=[False], access=3, description='mirror left/right')
    h.add('/sketch/center', type='ff', value=[0.0, 0.0], access=3,
          range=[{'MIN': -1.0, 'MAX': 1.0}, {'MIN': -1.0, 'MAX': 1.0}], clipmode=['both', 'both'], description='centre')
    h.add('/sketch/gain', type='f', value=[1.0], access=3, range=[{'MIN': 0.0, 'MAX': 1.0}], clipmode=['none'],
          description='stroke gain, not clipped (CLIPMODE none)')
    h.add('/sketch/reseed', type='N', access=2, description='write-only bang')
    h.add('/info/fps', type='f', value=[60.0], access=1, description='read-only')
    h.add('/info/label', type='s', access=0, description='no value (ACCESS 0)')
    return h


# --- client side: HTTP helpers, panel builder, sketch renderer
def get(base, path, query=None):
    url = base + urllib.parse.quote(path) + ('?' + query if query else '')
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            body = r.read()
            return r.status, (json.loads(body) if body else None)
    except urllib.error.HTTPError as e:
        return e.code, None


def raw_get(port, target):
    # urllib drops '#...' before sending, so send the request line as is to see the server drop it
    import http.client
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
    c.putrequest('GET', target, skip_accept_encoding=True); c.endheaders()
    r = c.getresponse(); r.read(); c.close()
    return r.status


def walk(node):
    out = [node] if 'TYPE' in node else []
    for c in node.get('CONTENTS', {}).values(): out += walk(c)
    return out


def widget_for(n):
    t, acc, rng = n.get('TYPE', ''), n.get('ACCESS', 3), n.get('RANGE')
    if acc == 2: return 'button'
    if acc == 1: return 'readout'
    if acc == 0: return 'label'
    if rng and 'VALS' in rng[0]: return 'dropdown'
    if t == 'ff' and rng: return 'xy'
    if t in ('f', 'i') and rng and 'MIN' in rng[0]: return 'slider'
    if t in ('T', 'F'): return 'toggle'
    if t == 'r': return 'swatch'
    return 'field'


def render_sketch(p, size=440):
    img = Image.new('RGB', (size, size), (14, 14, 18)); d = ImageDraw.Draw(img)
    col = tuple(int(p['color'][k:k + 2], 16) for k in (1, 3, 5))
    cx, cy = size / 2 * (1 + 0.5 * p['center'][0]), size / 2 * (1 - 0.5 * p['center'][1])
    n, sides = p['rings'], p['sides']
    for k in range(n):
        r = size * 0.45 * (k + 1) / n
        rot = 2 * math.pi * p['twist'] * k / max(n - 1, 1)
        if p['shape'] == 'circle':
            pts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 73)]
        else:
            m = sides * 2 if p['shape'] == 'star' else sides
            pts = []
            for j in range(m + 1):
                rr = r * (0.55 if p['shape'] == 'star' and j % 2 else 1.0)
                a = rot + 2 * math.pi * j / m
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        shade = tuple(int(c * (0.35 + 0.65 * (k + 1) / n)) for c in col)
        w = max(1, int(round(2 * min(p['gain'], 3))))
        d.line(pts, fill=shade, width=w)
    if p['mirror']:
        a = np.asarray(img); img = Image.fromarray(np.maximum(a, a[:, ::-1]))
    return img


def render_panel(nodes, values, path_out_sketch, size=(520, 440)):
    img = Image.new('RGB', size, (246, 246, 242)); d = ImageDraw.Draw(img)
    ink, mute, acc = (35, 35, 35), (150, 150, 145), (60, 110, 200)
    d.text((14, 10), 'panel built from GET /  (one widget per OSCQuery method)', fill=ink)
    y = 34
    for n in nodes:
        w, path = widget_for(n), n['FULL_PATH']
        v = values.get(path)
        d.text((14, y + 4), path, fill=ink); d.text((150, y + 4), f"{n.get('TYPE', '')} {w}", fill=mute)
        x0, x1 = 250, 505
        if w == 'slider':
            lo, hi = n['RANGE'][0]['MIN'], n['RANGE'][0]['MAX']
            frac = (v[0] - lo) / (hi - lo)
            d.line([x0, y + 10, x1, y + 10], fill=mute, width=3)
            d.line([x0, y + 10, x0 + (x1 - x0) * min(max(frac, 0), 1), y + 10], fill=acc, width=3)
            d.ellipse([x0 + (x1 - x0) * min(max(frac, 0), 1) - 6, y + 4, x0 + (x1 - x0) * min(max(frac, 0), 1) + 6, y + 16], fill=acc)
            d.text((x1 - 60, y - 6), f'{v[0]:.3g}' + ('  (over MAX, clip none)' if frac > 1 else ''), fill=ink)
        elif w == 'dropdown':
            d.rectangle([x0, y + 1, x0 + 120, y + 19], outline=mute); d.text((x0 + 6, y + 4), str(v[0]), fill=ink)
            d.text((x0 + 130, y + 4), ' | '.join(map(str, n['RANGE'][0]['VALS'])), fill=mute)
        elif w == 'toggle':
            d.rounded_rectangle([x0, y + 2, x0 + 36, y + 18], 8, fill=acc if v[0] else mute)
            d.ellipse([x0 + (20 if v[0] else 2), y + 4, x0 + (34 if v[0] else 16), y + 16], fill=(255, 255, 255))
        elif w == 'swatch':
            d.rectangle([x0, y + 1, x0 + 60, y + 19], fill=tuple(int(v[0][k:k + 2], 16) for k in (1, 3, 5)))
            d.text((x0 + 70, y + 4), v[0], fill=ink)
        elif w == 'xy':
            d.rectangle([x0, y, x0 + 60, y + 60], outline=mute)
            px, py = x0 + 30 + 30 * v[0], y + 30 - 30 * v[1]
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=acc); d.text((x0 + 70, y + 4), f'{v[0]:.2f}, {v[1]:.2f}', fill=ink)
            y += 44
        elif w == 'button':
            d.rounded_rectangle([x0, y + 1, x0 + 80, y + 19], 4, fill=acc); d.text((x0 + 12, y + 4), 'send bang', fill=(255, 255, 255))
        elif w == 'readout':
            d.text((x0, y + 4), f'{v[0]:.1f} (read only)', fill=ink)
        else:
            d.text((x0, y + 4), '(no value, ACCESS 0)', fill=mute)
        y += 28
    return img


def client_values(base, nodes):
    vals = {}
    for n in nodes:
        if n.get('ACCESS', 3) in (1, 3):
            code, j = get(base, n['FULL_PATH'], 'VALUE'); vals[n['FULL_PATH']] = j['VALUE'] if code == 200 else None
    return vals


def wait_value(base, path, pred, timeout=2.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        code, j = get(base, path, 'VALUE')
        if code == 200 and pred(j['VALUE']): return j['VALUE']
        time.sleep(0.01)
    return get(base, path, 'VALUE')[1]['VALUE']


def selftest(out=None):
    fails = []

    def check(ok, msg):
        print(('OK   ' if ok else 'FAIL ') + msg)
        if not ok: fails.append(msg)

    h = sketch_host().start()
    base = f'http://127.0.0.1:{h.http.server_address[1]}'
    code, info = get(base, '/', 'HOST_INFO')
    check(code == 200 and info['OSC_PORT'] == h.osc.server_address[1] and info['OSC_TRANSPORT'] == 'UDP'
          and info['NAME'] == 'cc-sketch' and info['EXTENSIONS']['VALUE'] and not info['EXTENSIONS']['OVERLOADS'],
          f"HOST_INFO: NAME, OSC_PORT {info['OSC_PORT']} = bound UDP port, EXTENSIONS lists what is supported")
    code2, info2 = get(base, '/sketch/twist', 'HOST_INFO')
    check(info2 == info, '?HOST_INFO ignores the path')

    code, ns = get(base, '/')
    nodes = walk(ns)

    def paths_ok(node, url):
        return node['FULL_PATH'] == url and all(paths_ok(c, (url.rstrip('/') + '/' + k)) for k, c in node.get('CONTENTS', {}).items())
    check(code == 200 and paths_ok(ns, '/') and len(nodes) == 11 and 'TYPE' not in ns['CONTENTS']['sketch'],
          f'GET / returns the tree: FULL_PATH matches the address at every level, {len(nodes)} methods, containers have no TYPE')
    sub = get(base, '/sketch/twist')[1]
    check(sub == ns['CONTENTS']['sketch']['CONTENTS']['twist'], 'GET /sketch/twist equals that node inside GET /')

    c, j = get(base, '/sketch/twist', 'VALUE')
    c2, j2 = get(base, '/sketch/twist', 'RANGE')
    check(c == 200 and j == {'VALUE': [0.25]} and j2 == {'RANGE': [{'MIN': 0.0, 'MAX': 1.0}]},
          '?VALUE and ?RANGE return only that attribute')
    codes = (get(base, '/sketch/nope')[0], get(base, '/sketch/twist', 'BOGUS')[0], get(base, '/sketch/twist', 'OVERLOADS')[0],
             get(base, '/sketch/reseed', 'VALUE')[0], get(base, '/info/label', 'VALUE')[0], get(base, '/sketch', 'VALUE')[0],
             raw_get(h.http.server_address[1], '/sketch/twist?VALUE#frag'))
    check(codes == (404, 400, 400, 204, 204, 204, 200),
          f'status codes 404 missing, 400 unknown and unsupported attribute, 204 VALUE on write-only/ACCESS 0/container, '
          f'fragment dropped: {codes}')
    check('VALUE' not in get(base, '/sketch/reseed')[1] and get(base, '/info/fps', 'ACCESS')[1] == {'ACCESS': 1},
          'write-only bang has no VALUE; read-only node reports ACCESS 1')
    typed = {p: get(base, p, 'VALUE')[1]['VALUE'] for p in ('/sketch/color', '/sketch/mirror', '/sketch/center', '/sketch/rings')}
    check(typed == {'/sketch/color': ['#E0603AFF'], '/sketch/mirror': [False], '/sketch/center': [0.0, 0.0], '/sketch/rings': [9]},
          "JSON types follow the type tags: r '#RRGGBBAA', T bool, ff two numbers, i integer")

    # --- OSC writes over UDP
    cl = SimpleUDPClient('127.0.0.1', info['OSC_PORT'])
    cl.send_message('/sketch/twist', 0.3)
    v = wait_value(base, '/sketch/twist', lambda v: v != [0.25])
    check(v == [f32(0.3)] and v[0] != 0.3, f"OSC float lands as float32: 0.3 -> {v[0]!r}")
    cl.send_message('/sketch/twist', 2.5); cl.send_message('/sketch/rings', 100)
    tw = wait_value(base, '/sketch/twist', lambda v: v == [1.0]); rg = wait_value(base, '/sketch/rings', lambda v: v == [24])
    cl.send_message('/sketch/gain', 1.7)
    gn = wait_value(base, '/sketch/gain', lambda v: v != [1.0])
    check(tw == [1.0] and rg == [24] and abs(gn[0] - 1.7) < 1e-6,
          f'CLIPMODE both clips (twist 2.5 -> {tw[0]}, rings 100 -> {rg[0]}); CLIPMODE none keeps gain {gn[0]:.3f} > MAX 1')
    cl.send_message('/sketch/center', [3.0, -0.5])
    ce = wait_value(base, '/sketch/center', lambda v: v[1] == -0.5)
    check(ce == [1.0, -0.5], f'ff with per-element RANGE/CLIPMODE: (3.0, -0.5) -> {ce}')
    cl.send_message('/sketch/sides', 7); cl.send_message('/sketch/shape', 'blob'); cl.send_message('/sketch/sides', 5)
    sd = wait_value(base, '/sketch/sides', lambda v: v == [5]); time.sleep(0.05)
    sh = get(base, '/sketch/shape', 'VALUE')[1]['VALUE']
    check(sd == [5] and sh == ['polygon'], f'RANGE VALS as enum: sides 7 rejected then 5 accepted ({sd}), shape "blob" rejected ({sh})')
    cl.send_message('/info/fps', 1.0); cl.send_message('/sketch/twist', 'x')
    time.sleep(0.1)
    check(get(base, '/info/fps', 'VALUE')[1]['VALUE'] == [60.0] and get(base, '/sketch/twist', 'VALUE')[1]['VALUE'] == [1.0],
          'writes to a read-only node and wrongly typed writes are ignored')
    b = OscMessageBuilder('/sketch/color'); b.add_arg(0x20C8A0FF, 'r'); cl.send(b.build())
    b = OscMessageBuilder('/sketch/mirror'); b.add_arg(True); cl.send(b.build())
    col = wait_value(base, '/sketch/color', lambda v: v != ['#E0603AFF']); mi = wait_value(base, '/sketch/mirror', lambda v: v == [True])
    check(col == ['#20C8A0FF'] and mi == [True], f"OSC 'r' 0x20C8A0FF -> {col[0]}; T -> {mi[0]}")
    b = OscMessageBuilder('/sketch/reseed'); b.add_arg(None); cl.send(b.build()); cl.send(b.build())
    t0 = time.monotonic()
    while h.find('/sketch/reseed').writes < 2 and time.monotonic() - t0 < 2: time.sleep(0.01)
    check(h.find('/sketch/reseed').writes == 2, 'write-only bang (TYPE N) counts 2 sends')

    # --- websocket streaming
    if HAVE_WS:
        with ws_connect(f"ws://127.0.0.1:{info['WS_PORT']}") as ws:
            ws.send(json.dumps({'COMMAND': 'LISTEN', 'DATA': '/sketch/twist'}))
            time.sleep(0.1)
            cl.send_message('/sketch/twist', 0.5); cl.send_message('/sketch/rings', 12); cl.send_message('/sketch/twist', 0.5)
            got = []
            try:
                while True: got.append(ws.recv(timeout=0.4))
            except TimeoutError:
                pass
            msgs = [OscMessage(m) for m in got if isinstance(m, bytes)]
            check(len(msgs) == 1 and msgs[0].address == '/sketch/twist' and msgs[0].params == [0.5],
                  f'LISTEN /sketch/twist: {len(msgs)} binary OSC frame for the change, none for /sketch/rings or the repeat')
            ws.send(json.dumps({'COMMAND': 'IGNORE', 'DATA': '/sketch/twist'})); time.sleep(0.1)
            cl.send_message('/sketch/twist', 0.6)
            h.add('/sketch/speed', type='f', value=[0.0], access=3, range=[{'MIN': 0.0, 'MAX': 4.0}], clipmode=['both'])
            got = []
            try:
                while True: got.append(ws.recv(timeout=0.4))
            except TimeoutError:
                pass
            texts = [json.loads(m) for m in got if isinstance(m, str)]
            check(not any(isinstance(m, bytes) for m in got) and texts == [{'COMMAND': 'PATH_ADDED', 'DATA': '/sketch/speed'}]
                  and get(base, '/sketch/speed', 'TYPE')[1] == {'TYPE': 'f'},
                  'IGNORE stops the stream; adding /sketch/speed sends PATH_ADDED and GET finds it')
            b = OscMessageBuilder('/sketch/speed'); b.add_arg(9.0, 'f'); ws.send(b.build().dgram)
            sp = wait_value(base, '/sketch/speed', lambda v: v != [0.0])
            check(sp == [4.0], f'binary OSC frame sent over the websocket is applied like UDP (9.0 clipped to {sp[0]})')
    else:
        print('SKIPPED websocket checks (pip install websockets)')

    # --- client panel + sketch, rendered twice from read-back values
    cl.send_message('/sketch/twist', 0.35); cl.send_message('/sketch/rings', 14); cl.send_message('/sketch/shape', 'star')
    cl.send_message('/sketch/center', [0.0, 0.0]); cl.send_message('/sketch/gain', 1.0)
    wait_value(base, '/sketch/shape', lambda v: v == ['star']); wait_value(base, '/sketch/gain', lambda v: v == [1.0])
    wait_value(base, '/sketch/center', lambda v: v == [0.0, 0.0]); wait_value(base, '/sketch/twist', lambda v: abs(v[0] - 0.35) < 1e-6)
    nodes = walk(get(base, '/')[1]); vals = client_values(base, nodes)
    kinds = [widget_for(n) for n in nodes]
    check(sorted(set(kinds)) == ['button', 'dropdown', 'label', 'readout', 'slider', 'swatch', 'toggle', 'xy']
          and len(kinds) == len(nodes), f'panel: {len(kinds)} widgets of 8 kinds chosen from TYPE/RANGE/ACCESS alone')
    p = {k.split('/')[-1]: (v[0] if v and len(v) == 1 else v) for k, v in vals.items() if k.startswith('/sketch/')}
    a = np.asarray(render_sketch(p)); b2 = np.asarray(render_sketch(p))
    check((a == b2).all() and a.std() > 5, f'sketch from read-back values renders the same twice (std {a.std():.1f})')
    h.stop()
    if out:
        panel = render_panel(nodes, vals, None)
        sk = render_sketch(p)
        W = panel.width + sk.width + 20
        img = Image.new('RGB', (W, max(panel.height, sk.height)), (246, 246, 242))
        img.paste(panel, (0, 0)); img.paste(sk, (panel.width + 20, 0)); img.save(out)
        print('wrote', out)
    if fails:
        print(f'{len(fails)} check(s) failed'); sys.exit(1)
    print('oscquery_host: all checks passed')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out')
    ap.add_argument('--serve', action='store_true', help='run the host until Ctrl-C (binds 0.0.0.0)')
    a = ap.parse_args()
    if a.serve:
        h = sketch_host().start('0.0.0.0'); print(json.dumps(h.host_info(), indent=1), 'HTTP port', h.http.server_address[1])
        try:
            while True: time.sleep(1)
        except KeyboardInterrupt:
            h.stop()
    else:
        selftest(a.out)
