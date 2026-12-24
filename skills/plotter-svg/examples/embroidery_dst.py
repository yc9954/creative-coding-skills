#!/usr/bin/env python3
"""Machine embroidery: tatami fill, satin border and a running-stitch star, written as a Tajima DST file.

python3 embroidery_dst.py --out embroidery.svg     # writes embroidery.svg (preview) and embroidery.dst
python3 embroidery_dst.py --selftest               # 10 checks on the encoder and the stitches

An embroidery machine wants needle positions, not outlines. Three stitch types cover most designs:
- running stitch: points at most 2.5 mm apart along a path, always on its corners (outlines, details);
- satin: a zigzag across a narrow column, 0.4 mm apart, that lays shiny parallel threads;
- tatami fill: rows 0.4 mm apart filled with stitches about 3.5 mm long, the needle points shifted from row to
  row so they don't line up into a visible groove.
DST stores each move as dx, dy in 0.1 mm units, -121..121 per record, as plus/minus bits for 1, 3, 9, 27, 81
spread over 3 bytes (balanced ternary); byte 3 also carries the jump (0x80) and stop / colour change (0x40)
flags, and its two low bits are always set. A 512-byte ASCII header (LA, ST, CO, extents...) comes first and
00 00 F3 ends the pattern. Layout from the EduTech Wiki DST page and KDE's Tajima Ternary page; code is our own.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import plotsvg as ps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="embroidery.svg")
ap.add_argument("--selftest", action="store_true")
a = ap.parse_args()

# ---- DST encoding -------------------------------------------------------------------------------------------
# (byte index, bit) for the +/- of each weight, per axis, from the published table
YBITS = {1: ((0, 7), (0, 6)), 9: ((0, 5), (0, 4)), 3: ((1, 7), (1, 6)), 27: ((1, 5), (1, 4)), 81: ((2, 5), (2, 4))}
XBITS = {1: ((0, 0), (0, 1)), 9: ((0, 2), (0, 3)), 3: ((1, 0), (1, 1)), 27: ((1, 2), (1, 3)), 81: ((2, 2), (2, 3))}

def ternary(v):
    """Balanced ternary digits of v (|v| <= 121) for weights 1, 3, 9, 27, 81."""
    assert -121 <= v <= 121
    out = {}
    for w in (1, 3, 9, 27, 81):
        r = ((v + 1) % 3) - 1                               # digit in {-1, 0, 1}
        out[w] = r; v = (v - r) // 3
    assert v == 0
    return out

def encode(dx, dy, kind="stitch"):
    b = [0, 0, 0x03]
    for w, d in ternary(dx).items():
        if d: by, bit = XBITS[w][0 if d > 0 else 1]; b[by] |= 1 << bit
    for w, d in ternary(dy).items():
        if d: by, bit = YBITS[w][0 if d > 0 else 1]; b[by] |= 1 << bit
    if kind == "jump": b[2] |= 0x80
    elif kind == "stop": b[2] |= 0x40
    elif kind == "end": return bytes([0, 0, 0xF3])
    return bytes(b)

def decode(rec):
    dx = dy = 0
    for w, (p, m) in XBITS.items():
        dx += w * (((rec[p[0]] >> p[1]) & 1) - ((rec[m[0]] >> m[1]) & 1))
    for w, (p, m) in YBITS.items():
        dy += w * (((rec[p[0]] >> p[1]) & 1) - ((rec[m[0]] >> m[1]) & 1))
    f = rec[2] & 0xC0
    kind = {0x00: "stitch", 0x80: "jump", 0x40: "stop", 0xC0: "stop"}[f]
    if rec == bytes([0, 0, 0xF3]): kind = "end"
    return dx, dy, kind

def header(name, n_stitch, n_colour, xs, ys, end):
    fields = [("LA:", f"{name[:16]:<16}", 20), ("ST:", f"{n_stitch:7d}", 11), ("CO:", f"{n_colour:3d}", 7),
              ("+X:", f"{max(xs):5d}", 9), ("-X:", f"{-min(xs):5d}", 9), ("+Y:", f"{max(ys):5d}", 9), ("-Y:", f"{-min(ys):5d}", 9),
              ("AX:", f"{end[0]:+6d}", 10), ("AY:", f"{end[1]:+6d}", 10), ("MX:", f"{0:+6d}", 10), ("MY:", f"{0:+6d}", 10),
              ("PD:", "******", 10)]
    h = b""
    for tag, val, size in fields:
        s = (tag + val).encode("ascii")
        h += (s + b"\r").ljust(size, b" ")[:size - 1] + b"\r" if len(s) + 1 <= size else s[:size - 1] + b"\r"
    h += b"\x1a" + b" " * 3                                   # end-of-header marker area (offset 124, 4 bytes)
    return h.ljust(512, b" ")

def write_dst(path, blocks, name="DESIGN"):
    """blocks: list of (colour index, list of (x, y, kind)) in mm. Returns bytes and the decoded absolute points."""
    recs = []; cx = cy = 0; xs = [0]; ys = [0]; n_st = 0; n_col = 0; trace = []
    for bi, pts in enumerate(blocks):
        if bi > 0:
            recs.append(encode(0, 0, "stop")); n_col += 1
        for (x, y, kind) in pts:
            tx, ty = int(round(x * 10)), int(round(y * 10))
            while (tx, ty) != (cx, cy):                     # split long moves into steps of at most 121
                sx = max(-121, min(121, tx - cx)); sy = max(-121, min(121, ty - cy))
                last = (cx + sx, cy + sy) == (tx, ty)
                k = kind if last else "jump"
                recs.append(encode(sx, sy, k)); cx += sx; cy += sy; xs.append(cx); ys.append(cy)
                trace.append((cx, cy, k)); n_st += 1
    recs.append(encode(0, 0, "end"))
    body = b"".join(recs)
    data = header(name, n_st, n_col, xs, ys, (cx, cy)) + body
    with open(path, "wb") as f:
        f.write(data)
    return data, trace

def read_dst(data):
    hd = data[:512]; body = data[512:]; x = y = 0; pts = []
    for i in range(0, len(body), 3):
        dx, dy, k = decode(body[i:i + 3])
        if k == "end": break
        x += dx; y += dy
        if k != "stop": pts.append((x, y, k))
    return hd, pts

# ---- stitch generation (mm, y up) ---------------------------------------------------------------------------
def running(path, step=2.5):
    """Running stitch: every corner is a needle point (uniform resampling would cut the star's tips), and each
    segment is split into equal stitches of at most `step`."""
    path = np.asarray(path, float); out = [path[:1]]
    for p, q in zip(path[:-1], path[1:]):
        n = max(int(np.ceil(np.linalg.norm(q - p) / step)), 1)
        out.append(p + (q - p) * (np.arange(1, n + 1) / n)[:, None])
    return np.vstack(out)

def satin_ring(cx, cy, r, width=3.0, density=0.4):
    n = int(2 * math.pi * r / density); th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rr = np.where(np.arange(n) % 2 == 0, r - width / 2, r + width / 2)
    return np.stack([cx + rr * np.cos(th), cy + rr * np.sin(th)], 1)

def tatami_disc(cx, cy, r, spacing=0.4, stitch=3.5, angle=math.radians(30)):
    """Rows of stitches across a disc, boustrophedon, needle points shifted by stitch/3 from row to row."""
    pts = []; ca, sa = math.cos(angle), math.sin(angle)
    rows = np.arange(-r + spacing / 2, r, spacing)
    for k, v in enumerate(rows):
        half = math.sqrt(max(r * r - v * v, 0))
        if half < 0.5: continue
        shift = (k % 3) * stitch / 3
        us = np.arange(-half + shift, half, stitch)
        us = np.r_[-half, us[us > -half + 0.5], half]
        if k % 2: us = us[::-1]
        for u in us:
            pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    return np.array(pts)

def star(cx, cy, r1, r2, n=5):
    th = np.linspace(math.pi / 2, math.pi / 2 + 2 * math.pi, 2 * n + 1)
    rr = np.where(np.arange(2 * n + 1) % 2 == 0, r1, r2)
    return np.stack([cx + rr * np.cos(th), cy + rr * np.sin(th)], 1)

def design():
    fill = tatami_disc(0, 0, 22)
    border = satin_ring(0, 0, 23.5)
    st = running(star(0, 0, 15, 6.5))
    blocks = [[(x, y, "stitch") for x, y in fill], [(x, y, "stitch") for x, y in np.vstack([border, border[:1]])],
              [(x, y, "stitch") for x, y in st]]
    # long gaps become jumps: the first point of every block is reached by jumping
    for b in blocks:
        b[0] = (b[0][0], b[0][1], "jump")
    return blocks, fill, border, st

def selftest():
    fails = []
    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok: fails.append(k)
    # 1. Every step -121..121 on both axes encodes and decodes back.
    bad = sum(decode(encode(dx, dy))[:2] != (dx, dy) for dx in range(-121, 122) for dy in range(-121, 122))
    check(1, "balanced-ternary round trip", bad == 0, f"all {243 * 243} (dx, dy) pairs decode to themselves")
    # 2. Bit layout against the published table.
    want = {(1, 0): "010003", (-1, 0): "020003", (0, 1): "800003", (0, -1): "400003", (9, 0): "040003", (0, 9): "200003",
            (3, 0): "000103", (0, 3): "008003", (27, 0): "000403", (0, -27): "001003", (81, 0): "000007", (0, 81): "000023",
            (-81, 0): "00000b", (0, -81): "000013"}
    got = {k: encode(*k).hex() for k in want}
    check(2, "bit layout matches the published table", got == want and encode(0, 0, "jump").hex() == "000083" and encode(0, 0, "stop").hex() == "000043",
          "x+1 = 01 00 03, y+1 = 80 00 03, x+81 = 00 00 07, y-81 = 00 00 13, jump 00 00 83, stop 00 00 43, end 00 00 f3")
    blocks, fill, border, st = design()
    tmp = "/tmp/_emb_selftest.dst"
    data, trace = write_dst(tmp, blocks)
    hd, pts = read_dst(data)
    # 3. Header: 512 bytes, fields where the KDE table puts them.
    ok3 = len(hd) == 512 and hd[0:3] == b"LA:" and hd[20:23] == b"ST:" and hd[31:34] == b"CO:" and hd[38:41] == b"+X:" and hd[114:117] == b"PD:"
    stc = int(hd[23:30]); coc = int(hd[34:37])
    check(3, "512-byte header at the published offsets", ok3 and stc == len(trace) and coc == 2,
          f"LA at 0, ST at 20 ({stc} records), CO at 31 ({coc} colour changes), +X at 38, PD at 114; {len(data)} bytes in all")
    # 4. Decoding the file gives back every needle point on the 0.1 mm grid.
    want_pts = []
    for b in blocks:
        for x, y, k in b: want_pts.append((int(round(x * 10)), int(round(y * 10))))
    dec = [(x, y) for x, y, k in pts]
    hit = set(dec)
    check(4, "file decodes to the design", all(p in hit for p in want_pts) and dec[-1] == want_pts[-1],
          f"{len(want_pts)} needle points, all found among {len(dec)} decoded positions; cumulative drift 0 (integer steps)")
    # 5. No stitch longer than 12.1 mm; long travels become jumps.
    P = np.array(dec, float) / 10; d = np.r_[np.linalg.norm(P[0]), np.linalg.norm(np.diff(P, axis=0), axis=1)]
    kinds = [k for _, _, k in pts]
    longest = d[[k == "stitch" for k in kinds]].max()
    check(5, "every record within 12.1 mm", d.max() <= 12.1 * math.sqrt(2) + 1e-9 and longest <= 12.1 + 1e-9,
          f"longest sewn stitch {longest:.2f} mm, longest jump record {d.max():.2f} mm; {kinds.count('jump')} jump records")
    # 6. Tatami: row spacing 0.4 mm, stitches at most 3.5 mm, needle points not aligned in neighbouring rows.
    lens = np.linalg.norm(np.diff(fill, axis=0), axis=1)
    sewn = lens[lens < 3.6]
    ca, sa = math.cos(math.radians(30)), math.sin(math.radians(30))
    u = fill[:, 0] * ca + fill[:, 1] * sa; v = -fill[:, 0] * sa + fill[:, 1] * ca
    rows_v = np.round((v + 22 - 0.2) / 0.4).astype(int)
    aligned = 0; tot = 0
    for rv in np.unique(rows_v)[:-1]:
        a1 = u[rows_v == rv]; a2 = u[rows_v == rv + 1]
        inner1 = a1[(a1 > a1.min() + 0.6) & (a1 < a1.max() - 0.6)]
        for q in inner1:
            tot += 1; aligned += np.abs(a2 - q).min() < 0.3
    rv_means = np.array([v[rows_v == q].mean() for q in np.unique(rows_v)]); sp = np.diff(rv_means)
    check(6, "tatami rows: spacing, stitch length, staggered points", sewn.max() <= 3.5 + 1e-9 and aligned / tot < 0.1 and np.allclose(sp, 0.4, atol=1e-9),
          f"{len(np.unique(rows_v))} rows exactly 0.4 mm apart, {len(fill)} fill points, stitches up to {sewn.max():.2f} mm; "
          f"{100 * aligned / tot:.1f}% of inner needle points within 0.3 mm of one in the next row (no groove)")
    # 7. Satin: zigzag 3 mm wide, 0.4 mm apart along the ring.
    rr = np.linalg.norm(border, axis=1); mids = (border[:-1] + border[1:]) / 2
    spacing = np.linalg.norm(np.diff(mids, axis=0), axis=1).mean()
    check(7, "satin column width and density", abs(rr.max() - rr.min() - 3.0) < 1e-9 and abs(spacing - 0.4) < 0.02,
          f"{len(border)} zigzag points between r = {rr.min():.2f} and {rr.max():.2f} mm, {spacing:.3f} mm apart along the ring")
    # 8. Colour order and the end record.
    stops = sum(1 for i in range(512, len(data) - 3, 3) if data[i + 2] & 0x40 and data[i + 2] != 0xF3)
    check(8, "three colours, two stops, end record", stops == 2 and data[-3:] == bytes([0, 0, 0xF3]),
          "fill, then stop, satin border, then stop, star outline; file ends 00 00 F3")
    # 9. Thread estimate: total sewn length.
    sewn_len = sum(d[i] for i, k in enumerate(kinds) if k == "stitch") / 1000
    check(9, "stitch count and thread length", 1000 < len(trace) < 20000 and 3 < sewn_len < 8,
          f"{len(trace)} records, {sewn_len:.2f} m of top thread (fill {len(fill)}, satin {len(border) + 1}, star {len(st)} points)")
    # 10. SVG preview.
    d_ = build(blocks)
    check(10, "SVG preview with one layer per colour", len(d_.layers) == 3, f"page {d_.width:.0f} x {d_.height:.0f} mm")
    print(f"{10 - len(fails)}/10 checks passed")
    return 1 if fails else 0

def build(blocks):
    d = ps.Drawing(60, 60)
    colours = [("fill", "#2f6fbf"), ("satin border", "#d4a017"), ("star", "#c92a2a")]
    for i, (b, (nm, col)) in enumerate(zip(blocks, colours)):
        d.layer(i + 1, nm, col, 0.25)
        P = np.array([(x, y) for x, y, _ in b])
        d.add(np.stack([P[:, 0] + 30, 30 - P[:, 1]], 1), layer=i + 1)   # y up in the design, down in SVG
    return d

if a.selftest:
    sys.exit(selftest())
blocks, *_ = design()
dst = os.path.splitext(a.out)[0] + ".dst"
write_dst(dst, blocks, "STAR")
d = build(blocks)
res = d.save(a.out, optimize=False)                       # stitch order is the sewing order: never re-sort it
res["before"] = res["after"]; res["penup_saved_pct"] = 0.0
print(json.dumps(res))
