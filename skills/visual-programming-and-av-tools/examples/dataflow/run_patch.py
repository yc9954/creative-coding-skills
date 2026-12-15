#!/usr/bin/env python3
"""Run an eternal-style patch (av_patch.json) offline: tick the Transport N steps, then save the graph
diagram + the Canvas output as PNG and the Synth output as WAV.

  python3 run_patch.py av_patch.json --steps 64 --out patch.png --wav patch.wav
  python3 run_patch.py av_patch.json --selftest
"""
import argparse
import colorsys
import hashlib
import json
import os
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                       # noqa: E402
from PIL import Image, ImageDraw         # noqa: E402
from graph import Graph                  # noqa: E402
import nodes                             # noqa: E402,F401  (registers the node types)


def run(data, steps):
    g = Graph.from_json(data)
    g.start()
    clock = next(n for n in g.nodes.values() if type(n).__name__ == 'Transport')
    for _ in range(steps):
        clock.tick()
    return g


def canvas_image(node, scale=4):
    w = len(node.image[0][0])
    img = np.zeros((len(node.image), w, 3))
    for y, (row, hue) in enumerate(node.image):
        on = np.array(colorsys.hls_to_rgb(0.55 + 0.35 * hue, 0.62, 0.75))
        off = np.array(colorsys.hls_to_rgb(0.55 + 0.35 * hue, 0.12, 0.4))
        img[y] = np.where(np.array(row)[:, None] == 1, on, off)
    im = Image.fromarray((img * 255).astype(np.uint8))
    return im.resize((w * scale, len(node.image) * scale), Image.NEAREST)


def diagram(g, size=(980, 420)):
    im = Image.new('RGB', size, (22, 24, 30))
    d = ImageDraw.Draw(im)
    W, H = 150, 46
    port = {}
    for nid, n in g.nodes.items():
        x, y = g.pos[nid]
        for i, k in enumerate(n.inputs):
            port[(nid, 'in', k)] = (x, y + 14 + 12 * i)
        for i, k in enumerate(n.outputs):
            port[(nid, 'out', k)] = (x + W, y + 14 + 12 * i)
    for a, b, c, e in g.edges:
        (x0, y0), (x1, y1) = port[(a, 'out', b)], port[(c, 'in', e)]
        pts = [(x0 + (x1 - x0) * t + 0, y0 + (y1 - y0) * (3 * t * t - 2 * t ** 3)) for t in np.linspace(0, 1, 24)]
        d.line(pts, fill=(240, 180, 70), width=2)
    for nid, n in g.nodes.items():
        x, y = g.pos[nid]
        d.rounded_rectangle([x, y, x + W, y + H], 6, fill=(44, 48, 60), outline=(120, 130, 150))
        d.text((x + 8, y + 4), n.title, fill=(235, 235, 240))
        d.text((x + 8, y + 26), type(n).__name__, fill=(150, 160, 175))
        for (pid, kind, k), (px, py) in port.items():
            if pid == nid:
                d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(240, 180, 70))
    return im


def write_wav(path, buf, sr=22050):
    pcm = (np.clip(buf, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())


def selftest(path):
    ok = True

    def check(name, cond, info=''):
        nonlocal ok
        ok &= bool(cond)
        print(f"{'ok  ' if cond else 'FAIL'} {name} {info}")
    data = json.load(open(path))
    g = run(data, 32)
    synth, canvas, ca = g.nodes['synth'], g.nodes['canvas'], g.nodes['ca']
    check('canvas got one row per step plus the seed', len(canvas.image) == 33, f'({len(canvas.image)})')
    check('synth got one note per step', len(synth.notes) == 33, f'({len(synth.notes)})')
    # rule 90 from a single cell is Pascal's triangle mod 2: row n has 2^popcount(n) live cells
    pop = [sum(r) for r, _ in canvas.image]
    check('rule 90 rows match Pascal mod 2', all(pop[n] == 2 ** bin(n).count('1') for n in range(33)), str(pop[:9]))
    expect = [57 + [0, 2, 3, 5, 7, 8, 10][d % 7] + 12 * (d // 7)
              for d in ([0, 2, 4, 7, 4, 2, 4, 9][s % 8] + [0, 3, 4, 1][(s // 8) % 4] for s in range(33))]
    check('notes follow arp -> scale by hand', [m for _, m in synth.notes] == expect, str(expect[:8]))
    check('note times are 16ths at 112 bpm', abs(synth.notes[5][0] - 5 * 60 / 112 / 4) < 1e-9)
    # pitch of the first note from the rendered audio (FFT peak)
    buf = synth.render()
    seg = buf[:int(0.1 * 22050)] * np.hanning(int(0.1 * 22050))
    spec = np.abs(np.fft.rfft(seg, 1 << 16))
    f = np.argmax(spec) * 22050 / (1 << 16)
    f0 = 440 * 2 ** ((expect[0] - 69) / 12)
    check('first note pitch from audio', abs(f - f0) < 3, f'({f:.1f} Hz vs {f0:.1f})')
    # only changed values travel: re-setting the same value does nothing downstream
    before = {k: n.calls for k, n in g.nodes.items()}
    g.nodes['lfo'].set_state(hz=0.18)
    after = {k: n.calls for k, n in g.nodes.items()}
    check('same value: only the edited node runs', {k for k in after if after[k] != before[k]} == {'lfo'})
    # a step that leaves `bar` unchanged must not run anything after it
    before = {k: n.calls for k, n in g.nodes.items()}
    g.nodes['clock'].tick()
    after = {k: n.calls for k, n in g.nodes.items()}
    # (arp runs once: its step changed, its chord input did not, so `bar` pushed nothing)
    check('unchanged `every 8` output is not pushed', after['bar'] == before['bar'] + 1 and after['arp'] == before['arp'] + 1,
          f"(arp ran {after['arp'] - before['arp']}x)")
    # save -> load -> run gives identical results
    g2 = run(json.loads(json.dumps(run(data, 0).to_json())), 32)
    h = lambda gg: hashlib.sha256(repr((gg.nodes['canvas'].image, gg.nodes['synth'].notes)).encode()).hexdigest()
    check('JSON round trip gives identical output', h(g2) == h(run(data, 32)))
    check('round trip keeps nodes, edges, state', run(data, 0).to_json()['edges'] == g2.to_json()['edges']
          and [n['state'] for n in g2.to_json()['nodes']] == [n['state'] for n in run(data, 0).to_json()['nodes']])
    loop = {'nodes': [{'id': 'a', 'type': 'Every'}, {'id': 'b', 'type': 'Every'}],
            'edges': [{'from': 'a', 'out': 'step', 'to': 'b', 'in': 'step'}]}
    for bad, why, src in [(('canvas', 'x', 'clock', 'y'), 'no such port', data), (('b', 'step', 'a', 'step'), 'cycle', loop),
                          (('lfo', 'value', 'canvas', 'row'), 'second edge into one input', data)]:
        try:
            Graph.from_json(src).connect(*bad)
            check(f'refuses {why}', False)
        except ValueError as e:
            check(f'refuses {why}', True, f'({e})')
    try:
        Graph.from_json({'nodes': [{'id': 'a', 'type': 'Nope'}], 'edges': []})
        check('refuses unknown node type', False)
    except ValueError:
        check('refuses unknown node type', True)
    g3 = Graph.from_json(json.loads(json.dumps(data).replace('"rule": 90', '"rule": 30')))
    g3.start()
    g3.nodes['clock'].tick()
    check('editing state changes the output (rule 30)', [sum(r) for r, _ in g3.nodes['canvas'].image][1] == 3)
    print('SELFTEST', 'PASSED' if ok else 'FAILED')
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('patch')
    ap.add_argument('--steps', type=int, default=64)
    ap.add_argument('--out', default='patch.png')
    ap.add_argument('--wav')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest(a.patch) else 1)
    g = run(json.load(open(a.patch)), a.steps - 1)
    left, right = diagram(g), canvas_image(g.nodes['canvas'], 4)
    sheet = Image.new('RGB', (left.width + right.width + 30, max(left.height, right.height) + 20), (22, 24, 30))
    sheet.paste(left, (10, 10))
    sheet.paste(right, (left.width + 20, 10))
    sheet.save(a.out)
    if a.wav:
        write_wav(a.wav, g.nodes['synth'].render())
    calls = {k: n.calls for k, n in g.nodes.items()}
    print(f'{g.name}: {a.steps} steps, {len(g.nodes)} nodes, {len(g.edges)} edges, process calls {calls} -> {a.out}')


if __name__ == '__main__':
    main()
