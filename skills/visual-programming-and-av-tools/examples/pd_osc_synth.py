"""Generates a Pure Data patch that listens for OSC on UDP 9000 (/freq <hz>, /amp <0-1>) and plays a
smoothed sine: the receiving end for a sketch that sends OSC (see the physical-computing skill for an OSC
encoder). Checks the patch structure and draws a diagram PNG. scripts/check_pd.py runs it in Pd 0.54.1 itself."""
import argparse, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from pdpatch import Patch, check, records

ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/osc_synth.pd'); a = ap.parse_args()
p = Patch(520, 420)
lb  = p.obj(20, 20, 'loadbang')
on  = p.msg(20, 50, '; pd dsp 1')                     # message box that turns audio on when loaded
rx  = p.obj(180, 20, 'netreceive -u -b 9000')
osc = p.obj(180, 50, 'oscparse')
tr  = p.obj(180, 80, 'list trim')
rt  = p.obj(180, 110, 'route freq amp')
fl  = p.obj(180, 170, 'line~')
fm  = p.msg(180, 140, '$1 50')                        # glide to the new frequency in 50 ms
sn  = p.obj(180, 200, 'osc~')
am  = p.msg(300, 140, '$1 30')
al  = p.obj(300, 170, 'line~')
mul = p.obj(180, 235, '*~')
lp  = p.obj(180, 265, 'lop~ 4000')
dac = p.obj(180, 300, 'dac~')
p.connect(lb, 0, on, 0)
for s, d in [(rx, osc), (osc, tr), (tr, rt)]: p.connect(s, 0, d, 0)
p.connect(rt, 0, fm, 0); p.connect(fm, 0, fl, 0); p.connect(fl, 0, sn, 0)
p.connect(rt, 1, am, 0); p.connect(am, 0, al, 0)
p.connect(sn, 0, mul, 0); p.connect(al, 0, mul, 1); p.connect(mul, 0, lp, 0)
p.connect(lp, 0, dac, 0); p.connect(lp, 0, dac, 1)
p.text(20, 360, 'send /freq 220 and /amp 0.3 as OSC to UDP 9000')
p.save(a.out)

src = open(a.out).read()
nb, nw, probs = check(src)
print(f'{os.path.basename(a.out)}: {len(records(src))} records, {nb} boxes, {nw} wires, problems: {probs or "none"}')
assert not probs and nb == 14 and nw == 14 and '\\; pd dsp 1' in src and '\\$1 50' in src
bad = src.replace('#X connect 12 0 13 1;', '#X connect 12 0 13 2;').replace('#X connect 0 0 1 0;', '#X connect 0 0 99 0;')
_, _, probs2 = check(bad)
print('a broken copy is caught:', probs2)
assert len(probs2) == 2

# diagram: boxes at their patch coordinates, wires from outlet to inlet
B = chr(92); S = 2; img = Image.new('RGB', (560 * S, 400 * S), 'white'); d = ImageDraw.Draw(img)
pos = {}
for k, (kind, x, y, text) in enumerate(p.boxes):
    label = text.replace(B + ';', ';').replace(B + ',', ',').replace(B + '$', '$') if kind != 'floatatom' else '0'
    w = 8 * len(label) + 12; pos[k] = (x * S, y * S, (x + w) * S, (y + 18) * S)
    d.rectangle(pos[k], outline='black', width=2, fill=(250, 250, 250) if kind == 'obj' else (236, 240, 252))
    d.text(((x + 5) * S, (y + 4) * S), label, fill='black', font_size=11 * S)
for a_, o, b, i in p.wires:
    x0, _, x1, y1 = pos[a_]; X0, Y0, X1, _ = pos[b]
    d.line([x0 + o * 30 * S + 4, y1, X0 + i * 30 * S + 4, Y0], fill=(60, 60, 60), width=2)
for x, y, s in p.comments: d.text((x * S, y * S), s.replace(' \\;', ';'), fill=(90, 90, 90), font_size=11 * S)
png = os.path.splitext(a.out)[0] + '.png'; img.save(png); print('wrote', png)
