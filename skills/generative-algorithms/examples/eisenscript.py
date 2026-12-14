#!/usr/bin/env python3
"""EisenScript-style 3D design grammar (after Structure Synth), written from the language reference.

Rules call rules; each call carries a local frame (4x4 matrix) and an HSV colour. Weighted
alternatives pick a random definition, `md N > other` retires a rule, loops like
`10 * { x 1 hue 36 } box` repeat a transform 1..N times. Output: a shaded PNG from a small numpy
z-buffer renderer, and optionally an OBJ for Blender / TouchDesigner / three.js.

    python eisenscript.py --out tree.png [--script eisenscript/branching_tree.es] [--seed 11] [--obj tree.obj]
    python eisenscript.py --selftest

Supported: set maxdepth|maxobjects|minsize|maxsize|seed|background|colorpool, #define,
rule NAME [w N] [md N [> NAME]], x y z rx ry rz s (1 or 3 values) m (9 values) fx fy fz,
h/hue sat b/brightness a/alpha color blend, primitives box grid sphere line point.
Not supported: triangle, mesh, set raytracer, set seed initial, JavaScript animation.
Differences from Structure Synth: one random stream for the whole build (Structure Synth keeps one
per branch), so the same script and seed give the same structure here but not the same as there.
"""
import argparse, colorsys, hashlib, math, os, re, sys
import numpy as np

PRIMS = {"box", "grid", "sphere", "line", "point"}
NAMED = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "green": "#00ff00", "blue": "#0000ff",
         "yellow": "#ffff00", "orange": "#ffa500", "grey": "#808080", "gray": "#808080"}


def parse_color(tok):
    tok = NAMED.get(tok.lower(), tok)
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", tok)
    if not m:
        raise ValueError(f"colour {tok!r}: use #rgb, #rrggbb or a basic name")
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    hh, ss, vv = colorsys.rgb_to_hsv(*rgb)
    return [hh * 360, ss, vv]


# ---------------------------------------------------------------- parsing
def tokenize(src):
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    defines = {}
    lines = []
    for line in src.split("\n"):
        m = re.match(r"\s*#define\s+(\w+)\s+(\S+)", line)
        if m:
            defines[m.group(1)] = m.group(2)
            continue
        lines.append(line)
    src = "\n".join(lines)
    for k, v in defines.items():
        src = re.sub(rf"\b{re.escape(k)}\b", v, src)
    sets = []
    def grab(m):
        sets.append(m.group(1).split())
        return " "
    src = re.sub(r"(?im)^\s*set\s+([^\n]*)$", grab, src)
    return re.findall(r"[{}*>]|[^\s{}*>]+", src), sets


def parse_transforms(toks, i):
    """Read tokens up to the matching '}' into a list of (op, args)."""
    ops = []
    arity = {"x": 1, "y": 1, "z": 1, "rx": 1, "ry": 1, "rz": 1, "h": 1, "hue": 1, "sat": 1, "b": 1,
             "brightness": 1, "a": 1, "alpha": 1, "fx": 0, "fy": 0, "fz": 0, "m": 9, "color": 1, "blend": 2}
    while toks[i] != "}":
        op = toks[i].lower(); i += 1
        if op == "s":
            n = 1
            while n < 3 and i + n < len(toks) and re.fullmatch(r"-?[\d.]+(e-?\d+)?", toks[i + n]):
                n += 1
            n = 3 if n == 3 else 1
            ops.append(("s", [float(t) for t in toks[i:i + n]])); i += n
        elif op in arity:
            k = arity[op]
            args = toks[i:i + k]; i += k
            ops.append((op, args if op in ("color", "blend") else [float(a) for a in args]))
        else:
            raise SyntaxError(f"unknown transformation {op!r}")
    return ops, i + 1


def parse_action(toks, i):
    loops = []
    while True:
        if i + 1 < len(toks) and toks[i + 1] == "*" and re.fullmatch(r"\d+", toks[i]):
            n = int(toks[i]); i += 2
            assert toks[i] == "{", "expected { after n *"
            ops, i = parse_transforms(toks, i + 1); loops.append((n, ops))
        elif toks[i] == "{":
            ops, i = parse_transforms(toks, i + 1); loops.append((1, ops))
        else:
            return (loops, toks[i].lower() if toks[i].lower() in PRIMS else toks[i]), i + 1


def parse(src):
    toks, sets = tokenize(src)
    rules, top, i = {}, [], 0
    while i < len(toks):
        if toks[i].lower() == "rule":
            name = toks[i + 1]; i += 2
            w, md, sub = 1.0, None, None
            while toks[i] != "{":
                key = toks[i].lower()
                if key in ("w", "weight"):
                    w = float(toks[i + 1]); i += 2
                elif key in ("md", "maxdepth"):
                    md = int(toks[i + 1]); i += 2
                    if toks[i] == ">":
                        sub = toks[i + 1]; i += 2
                else:
                    raise SyntaxError(f"rule {name}: unexpected {toks[i]!r}")
            i += 1
            body = []
            while toks[i] != "}":
                act, i = parse_action(toks, i); body.append(act)
            i += 1
            rules.setdefault(name, []).append(dict(w=w, md=md, sub=sub, body=body))
        else:
            act, i = parse_action(toks, i); top.append(act)
    return rules, top, sets


# ---------------------------------------------------------------- geometry
def T(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


C, CI = T(.5, .5, .5), T(-.5, -.5, -.5)


def about_centre(m3):
    m = np.eye(4); m[:3, :3] = m3; return C @ m @ CI


def rot(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    if axis == "x": r = [[1, 0, 0], [0, c, -s], [0, s, c]]
    elif axis == "y": r = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    else: r = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    return about_centre(np.array(r))


def apply_ops(M, hsv, ops, rng, pool):
    """Geometry composes in reading order (M @ A @ B: the rightmost acts on the object first);
    colour ops are applied right to left for the same reason."""
    for op, a in ops:
        if op in "xyz": M = M @ T(*(a[0] if op == ax else 0 for ax in "xyz"))
        elif op in ("rx", "ry", "rz"): M = M @ rot(op[1], a[0])
        elif op == "s": M = M @ about_centre(np.diag(a * 3 if len(a) == 1 else a))
        elif op == "m": M = M @ about_centre(np.array(a).reshape(3, 3))
        elif op in ("fx", "fy", "fz"):
            d = [1, 1, 1]; d["xyz".index(op[1])] = -1; M = M @ about_centre(np.diag(d))
    hsv = list(hsv)
    for op, a in reversed(ops):
        if op in ("h", "hue"): hsv[0] = (hsv[0] + a[0]) % 360
        elif op == "sat": hsv[1] = min(1, max(0, hsv[1] * a[0]))
        elif op in ("b", "brightness"): hsv[2] = min(1, max(0, hsv[2] * a[0]))
        elif op in ("a", "alpha"): hsv[3] = min(1, max(0, hsv[3] * a[0]))
        elif op == "color": hsv[:3] = pool(rng) if a[0].lower() == "random" else parse_color(a[0])
        elif op == "blend":
            c2, t = parse_color(a[0]), float(a[1]) / (1 + float(a[1]))
            dh = ((c2[0] - hsv[0] + 180) % 360) - 180
            hsv[:3] = [(hsv[0] + dh * t) % 360, hsv[1] * (1 - t) + c2[1] * t, hsv[2] * (1 - t) + c2[2] * t]
    return M, hsv


def build(src, seed=None):
    """Expand the grammar breadth-first. Returns (objects, settings); objects are (prim, M, hsva)."""
    rules, top, sets = parse(src)
    cfg = dict(maxdepth=1000, maxobjects=None, minsize=0.0, maxsize=1e9, seed=0, background="#000000",
               colorpool="randomhue")
    for s in sets:
        k = s[0].lower()
        if k in ("maxdepth", "maxobjects", "seed"):
            if s[1].lower() == "initial": raise SyntaxError("set seed initial is not supported")
            cfg[k] = int(s[1])
        elif k in ("minsize", "maxsize"): cfg[k] = float(s[1])
        elif k in ("background", "colorpool"): cfg[k] = s[1]
    if seed is not None: cfg["seed"] = seed
    rng = np.random.default_rng(cfg["seed"])
    cp = cfg["colorpool"].lower()
    if cp == "randomhue": pool = lambda r: [r.uniform(0, 360), 1.0, 1.0]
    elif cp == "randomrgb": pool = lambda r: parse_color("#%02x%02x%02x" % tuple(r.integers(0, 256, 3)))
    elif cp == "greyscale": pool = lambda r: [0.0, 0.0, r.uniform()]
    elif cp.startswith("list:"):
        cols = [parse_color(c) for c in cfg["colorpool"][5:].split(",")]
        pool = lambda r: list(cols[r.integers(len(cols))])
    else: raise ValueError(f"colorpool {cfg['colorpool']!r} not supported")

    objects = []
    start_state = (np.eye(4), [0.0, 1.0, 1.0, 1.0])     # assumed default colour: red, opaque
    gen = [(None, top, start_state, {})]                  # (rule name or None, body, state, depths)
    for depth in range(cfg["maxdepth"] + 1):
        nxt = []
        for name, body, (M0, c0), depths in gen:
            for loops, target in body:
                states = [(M0, c0)]
                for n, ops in loops:
                    new = []
                    for (M, c) in states:
                        for _ in range(n):
                            M, c = apply_ops(M, c, ops, rng, pool); new.append((M, c))
                    states = new
                for M, c in states:
                    size = np.linalg.norm(M[:3, :3] @ np.ones(3))
                    if not (cfg["minsize"] <= size <= cfg["maxsize"]): continue
                    if target in PRIMS:
                        objects.append((target, M, tuple(c)))
                        if cfg["maxobjects"] and len(objects) >= cfg["maxobjects"]:
                            return objects, cfg
                    else:
                        nxt.append((target, M, c, depths))
        if depth == cfg["maxdepth"]: break
        gen = []
        for target, M, c, depths in nxt:
            name = target
            for _ in range(100):                          # follow retirement substitutions
                if name not in rules: raise NameError(f"no rule or primitive named {name!r}")
                defs = rules[name]
                w = np.array([d["w"] for d in defs]); d = defs[rng.choice(len(defs), p=w / w.sum())]
                if d["md"] is not None and depths.get(name, 0) >= d["md"]:
                    if d["sub"] is None: d = None; break
                    name = d["sub"]; continue
                break
            if d is None: continue
            nd = dict(depths); nd[name] = nd.get(name, 0) + 1
            gen.append((name, d["body"], (M, c), nd))
        if not gen: break
    return objects, cfg


# ---------------------------------------------------------------- meshes, OBJ, render
CUBE_V = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
CUBE_Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
CUBE_E = [(0, 1), (1, 3), (3, 2), (2, 0), (4, 5), (5, 7), (7, 6), (6, 4), (0, 4), (1, 5), (2, 6), (3, 7)]


def sphere_mesh(n=8):
    v, f = [], []
    for i in range(n + 1):
        th = math.pi * i / n
        for j in range(2 * n):
            ph = math.pi * j / n
            v.append([.5 + .5 * math.sin(th) * math.cos(ph), .5 + .5 * math.cos(th), .5 + .5 * math.sin(th) * math.sin(ph)])
    for i in range(n):
        for j in range(2 * n):
            a, b = i * 2 * n + j, i * 2 * n + (j + 1) % (2 * n)
            f.append((a, b, b + 2 * n, a + 2 * n))
    return np.array(v), f


SPH_V, SPH_Q = sphere_mesh()


def xform(M, V):
    return V @ M[:3, :3].T + M[:3, 3]


def write_obj(objects, path):
    nv = 0
    with open(path, "w") as fh:
        fh.write("# EisenScript build\n")
        for prim, M, c in objects:
            if prim in ("box", "sphere"):
                V, Q = (CUBE_V, CUBE_Q) if prim == "box" else (SPH_V, SPH_Q)
                for p in xform(M, V): fh.write("v %.5f %.5f %.5f\n" % tuple(p))
                for q in Q: fh.write("f " + " ".join(str(nv + k + 1) for k in q) + "\n")
                nv += len(V)
            elif prim in ("grid", "line"):
                V = CUBE_V if prim == "grid" else np.array([[0, .5, .5], [1, .5, .5]])
                E = CUBE_E if prim == "grid" else [(0, 1)]
                for p in xform(M, V): fh.write("v %.5f %.5f %.5f\n" % tuple(p))
                for a, b in E: fh.write(f"l {nv + a + 1} {nv + b + 1}\n")
                nv += len(V)


def render(objects, cfg, size=900, ss=2, view=(1.0, 0.75, 1.35)):
    tris, cols, segs, scol = [], [], [], []
    for prim, M, c in objects:
        rgb = colorsys.hsv_to_rgb(c[0] / 360, c[1], c[2])
        if prim in ("box", "sphere"):
            V, Q = (CUBE_V, CUBE_Q) if prim == "box" else (SPH_V, SPH_Q)
            P = xform(M, V)
            for q in Q:
                tris += [P[[q[0], q[1], q[2]]], P[[q[0], q[2], q[3]]]]; cols += [rgb, rgb]
        elif prim in ("grid", "line", "point"):
            if prim == "grid": P = xform(M, CUBE_V); E = CUBE_E
            elif prim == "line": P = xform(M, np.array([[0, .5, .5], [1, .5, .5]])); E = [(0, 1)]
            else: P = xform(M, np.array([[.5, .5, .5], [.5, .5, .5]])); E = [(0, 1)]
            for a, b in E: segs.append((P[a], P[b])); scol.append(rgb)
    pts = np.concatenate([np.array(tris).reshape(-1, 3) if tris else np.zeros((0, 3)),
                          np.array(segs).reshape(-1, 3) if segs else np.zeros((0, 3))])
    lo, hi = pts.min(0), pts.max(0); ctr = (lo + hi) / 2; rad = np.linalg.norm(hi - lo) / 2 + 1e-9
    fwd = -np.array(view) / np.linalg.norm(view); eye = ctr - fwd * rad * 3.2
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    R = np.stack([right, up, -fwd]); W = size * ss; f = W / 2 / math.tan(math.radians(19))

    def proj(P):
        q = (P - eye) @ R.T
        return np.stack([W / 2 + f * q[..., 0] / -q[..., 2], W / 2 - f * q[..., 1] / -q[..., 2], -q[..., 2]], -1)

    bg = np.array(colorsys.hsv_to_rgb(*(lambda h: (h[0] / 360, h[1], h[2]))(parse_color(cfg["background"]))))
    img = np.tile(bg, (W, W, 1)).astype(np.float32); zb = np.full((W, W), np.inf, np.float32)
    light = np.array([0.45, 0.8, 0.4]); light /= np.linalg.norm(light)
    near, far = rad * 2.0, rad * 4.4
    if tris:
        Tw = np.array(tris); Tp = proj(Tw); cols = np.array(cols)
        nrm = np.cross(Tw[:, 1] - Tw[:, 0], Tw[:, 2] - Tw[:, 0])
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        lam = np.abs(nrm @ light)                         # two-sided: mirrored frames flip winding
        for t in range(len(Tp)):
            p = Tp[t]
            x0, y0 = max(int(p[:, 0].min()), 0), max(int(p[:, 1].min()), 0)
            x1, y1 = min(int(p[:, 0].max()) + 1, W - 1), min(int(p[:, 1].max()) + 1, W - 1)
            if x0 > x1 or y0 > y1 or (p[:, 2] <= 0).any(): continue
            ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1] + 0.5
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = p
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9: continue
            w0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
            w1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any(): continue
            z = w0 * az + w1 * bz + w2 * cz
            sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= z < sub
            sub[m] = z[m]
            fog = np.clip((z[m] - near) / (far - near), 0, 1)[:, None] * 0.35
            shade = cols[t] * (0.38 + 0.72 * lam[t])
            img[y0:y1 + 1, x0:x1 + 1][m] = shade * (1 - fog) + bg * fog
    for (a, b), rgb in zip(segs, scol):
        pa, pb = proj(np.array([a, b]))
        if pa[2] <= 0 or pb[2] <= 0: continue
        n = int(max(abs(pb[0] - pa[0]), abs(pb[1] - pa[1]))) + 2
        s = np.linspace(0, 1, n)[:, None]; q = pa * (1 - s) + pb * s
        xi, yi = q[:, 0].astype(int), q[:, 1].astype(int)
        ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < W)
        xi, yi, z = xi[ok], yi[ok], q[ok, 2]
        vis = z <= zb[yi, xi] * 1.002
        for dx in range(ss):                             # ~1 output pixel wide
            img[yi[vis], np.minimum(xi[vis] + dx, W - 1)] = rgb
    img = img.reshape(size, ss, size, ss, 3).mean((1, 3))
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- self-test
def selftest():
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("OK   " if cond else "FAIL ") + msg); ok &= bool(cond)

    centre = lambda M: xform(M, np.array([[.5, .5, .5]]))[0]
    objs, _ = build("3 * { x 2 } box")
    check([round(centre(M)[0], 6) for _, M, _ in objs] == [2.5, 4.5, 6.5], "3 * { x 2 } box -> boxes at x 2, 4, 6 (Learn page)")
    a, _ = build("{ x 1 rz 90 } box"); b, _ = build("{ rz 90 x 1 } box")
    check(np.allclose(centre(a[0][1]), [1.5, .5, .5]) and np.allclose(centre(b[0][1]), [.5, 1.5, .5]),
          "transform order: rightmost acts first ({x 1 rz 90} != {rz 90 x 1})")
    objs, _ = build("10 * { x 1 hue 36 } 10 * { y 1 sat 0.9 } 10 * { z 1 b 0.9 } box")
    hues = {round(c[0]) for _, _, c in objs}
    check(len(objs) == 1000 and len(hues) == 10, f"colour cube: 1000 boxes, 10 hues (got {len(objs)}, {len(hues)})")
    objs, _ = build("set seed 3\n4000 * { x 1 } A\nrule A w 3 { box }\nrule A w 1 { sphere }")
    frac = sum(p == "box" for p, _, _ in objs) / len(objs)
    check(abs(frac - 0.75) < 0.03, f"weights 3:1 -> box share {frac:.3f} (expect 0.75 +- 0.03)")
    objs, _ = build("R\nrule R md 5 > S { { x 1 } R box }\nrule S { sphere }")
    check([p for p, _, _ in objs].count("box") == 5 and [p for p, _, _ in objs].count("sphere") == 1,
          "md 5 > S: 5 boxes then the substitute rule once")
    objs, _ = build("set maxdepth 7\nR\nrule R { { x 1 } R box }")
    check(len(objs) == 7, f"set maxdepth 7 -> 7 generations (got {len(objs)})")
    objs, _ = build("set maxobjects 50\n100 * { x 1 } box")
    check(len(objs) == 50, "set maxobjects 50 stops the build")
    objs, _ = build("set minsize 0.2\nR\nrule R { { s 0.5 x 1 } R box }")
    # size = length of the transformed unit-cube diagonal (reference page): sqrt(3) * 1, .5, .25, .125 >= 0.2
    check(len(objs) == 4, f"set minsize 0.2 ends a shrinking branch after 4 boxes (got {len(objs)})")
    src = open(os.path.join(os.path.dirname(__file__), "eisenscript", "branching_tree.es")).read()
    h = lambda o: hashlib.sha1(b"".join(M.round(9).tobytes() for _, M, _ in o)).hexdigest()
    o1, _ = build(src); o2, _ = build(src); o3, _ = build(src, seed=12)
    check(h(o1) == h(o2) and h(o1) != h(o3), f"branching_tree.es: same seed same build ({len(o1)} objects), other seed differs")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="eisenscript.png")
    ap.add_argument("--script", default=os.path.join(os.path.dirname(__file__), "eisenscript", "branching_tree.es"))
    ap.add_argument("--seed", type=int, default=None, help="overrides set seed in the script")
    ap.add_argument("--size", type=int, default=900)
    ap.add_argument("--obj", help="also write a Wavefront OBJ")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    objs, cfg = build(open(a.script).read(), a.seed)
    if not objs:
        sys.exit("the grammar produced no objects")
    from PIL import Image
    Image.fromarray(render(objs, cfg, a.size)).save(a.out)
    if a.obj:
        write_obj(objs, a.obj)
    kinds = {k: sum(p == k for p, _, _ in objs) for k in sorted(PRIMS)}
    print(f"{os.path.basename(a.script)}: {len(objs)} objects {kinds} -> {a.out}")


if __name__ == "__main__":
    main()
