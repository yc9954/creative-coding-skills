#!/usr/bin/env python3
"""Property tests for plotsvg.py. Run: python3 selftest.py  (exit 1 on failure)."""
import math, os, sys, tempfile
import xml.etree.ElementTree as ET
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plotsvg as ps  # noqa: E402

fails = []
def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)

rng = np.random.default_rng(0)
segs = [np.array([a, a + rng.normal(0, 4, 2)]) for a in rng.uniform(0, 200, (400, 2))]
before = ps.stats(segs)
opt = ps.optimize(segs)
after = ps.stats(opt)
check("optimize keeps draw length", abs(before["draw_mm"] - after["draw_mm"]) < 0.5)
check("optimize cuts pen-up travel by > 50%", after["penup_mm"] < 0.5 * before["penup_mm"])

t = np.linspace(0, 2 * np.pi, 101)
circ = np.stack([np.cos(t) * 30 + 50, np.sin(t) * 30 + 50], 1)
pieces = [circ[k:k + 11] if (k // 10) % 2 else circ[k:k + 11][::-1] for k in range(0, 100, 10)]
merged = ps.merge(list(rng.permutation(np.array(pieces, dtype=object))), tol=1e-6)
check("merge joins 10 reversed/shuffled arcs into 1 closed path", len(merged) == 1 and ps.is_closed(merged[0]))
check("merge keeps length", abs(ps.length(merged[0]) - ps.length(circ)) < 1e-6)

srt = ps.sort_paths([circ], start=(90, 50))
check("reloop starts closed path near the pen", math.hypot(*(srt[0][0] - (80, 50))) < 2.5)

sq = ps.rect(0, 0, 100, 100)
hole = ps.rect(25, 25, 50, 50)
hs = ps.hatch_polygon([sq, hole], 1.0, 0.0)
ink = sum(ps.length(h) for h in hs)
check("hatch_polygon even-odd area ~ (100^2-50^2)/spacing", abs(ink - 7500) / 7500 < 0.02)
mid = [h for h in hs if 30 < h[0][1] < 70]
check("hatch rows through the hole are split in two", all(len([g for g in mid if abs(g[0][1] - y) < 1e-9]) == 2
                                                       for y in {round(g[0][1], 9) for g in mid}))
hs45 = ps.hatch_polygon([sq], 1.0, math.pi / 4)
check("rotated hatch covers same area", abs(sum(ps.length(h) for h in hs45) - 10000) / 10000 < 0.03)

hf = ps.hatch_field(lambda x, y: (x - 50) ** 2 + (y - 50) ** 2 < 40 ** 2, (0, 0, 100, 100), 1.0, 0.3, step=0.1)
check("hatch_field disc area ~ pi r^2 / spacing", abs(sum(map(ps.length, hf)) - math.pi * 1600) / (math.pi * 1600) < 0.03)

check("RDP keeps endpoints and drops collinear points", len(ps.simplify(np.stack([np.linspace(0, 10, 50), np.zeros(50)], 1), 0.01)) == 2)

clipped = ps.clip_to_rect([np.array([[-10, 5], [110, 5]])], 0, 0, 100, 100)
check("clip_to_rect trims to the window", len(clipped) == 1 and abs(ps.length(clipped[0]) - 100) < 0.5)

d = ps.Drawing("a4")
check("a4 portrait is 210x297", (d.width, d.height) == (210, 297))
check("a3 landscape is 420x297", (lambda q: (q.width, q.height))(ps.Drawing("a3", landscape=True)) == (420, 297))
d.layer(2, "red", "#d00")
d.layer(1, "black")
d.add(circ, 1)
d.add_many(segs[:20], 2)
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "t.svg")
    res = d.save(p)
    root = ET.parse(p).getroot()
    INK = "{http://www.inkscape.org/namespaces/inkscape}"
    gs = [g for g in root if g.tag.endswith("g")]
    check("svg uses mm units + matching viewBox", root.get("width") == "210mm" and root.get("viewBox") == "0 0 210 297")
    check("layers are inkscape layers, numbered, ascending",
          [g.get(INK + "groupmode") for g in gs] == ["layer", "layer"] and [g.get(INK + "label")[0] for g in gs] == ["1", "2"])
    check("no fills in output", all("fill:none" in g.get("style") for g in gs))
    w, h, layers = ps.read_svg(p)
    check("read_svg round-trips path count", sum(len(v) for v in layers.values()) == res["after"]["paths"])
    check("read_svg round-trips draw length", abs(sum(ps.length(q) for v in layers.values() for q in v) - res["after"]["draw_mm"]) < 0.5)

print(f"{'ALL PASSED' if not fails else str(len(fails)) + ' FAILED'}")
sys.exit(1 if fails else 0)
