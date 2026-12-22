"""Shape grammar for buildings: a small CGA-style split grammar (Mueller et al. 2006, after Wonka et al. 2003).

A shape is a symbol plus a scope (here a 2D box: x, y, w, h) plus attributes. Rules replace an active
shape by children that stay inside its scope:
    Subdiv(axis, sizes){A | B | ...}   sizes absolute, or relative "1r" = share of what the absolutes leave
    Repeat(axis, size){A}              ceil(extent / size) equal tiles that fill the scope exactly
    Comp("sidefaces"){A}               a 3D box -> its 4 side faces, each a 2D scope (used for the 3D render)
Rules carry a priority; the derivation always expands the active shape with the highest priority (lowest
level), first come first served - a breadth-first, coarse-to-fine derivation. Replaced shapes stay in the
tree as inactive. Two extras from the papers:
    occlusion query   tile: occ("noparent") == "none" -> window, else wall      (no window behind the annex)
    snap lines        floor splits snap to global lines so neighbours' ledges line up
    control attrs     a choice made once per floor (window style) and inherited, so a floor matches
Own code. Roofs, 3D occlusion and street visibility are not implemented.

    python3 shape_grammar.py --out shape_grammar.png      (render + 10 checks, exit 1 on failure)
"""
import argparse, math, sys, time
import numpy as np


class Shape:
    __slots__ = ("sym", "x", "y", "w", "h", "attr", "parent", "kids", "level")

    def __init__(self, sym, x, y, w, h, attr=None, parent=None):
        self.sym, self.x, self.y, self.w, self.h = sym, x, y, w, h
        self.attr = dict(attr or {})
        self.parent, self.kids, self.level = parent, [], None


def sizes_of(total, spec):
    """Absolute numbers stay; 'Nr' entries share what is left in proportion N."""
    ab = sum(s for s in spec if not isinstance(s, str))
    rel = [float(s[:-1]) for s in spec if isinstance(s, str)]
    left = max(total - ab, 0.0)
    rs = sum(rel) or 1.0
    return [s if not isinstance(s, str) else left * float(s[:-1]) / rs for s in spec]


def subdiv(sh, axis, spec, syms, **attr):
    out, pos = [], (sh.x if axis == "X" else sh.y)
    for L, sym in zip(sizes_of(sh.w if axis == "X" else sh.h, spec), syms):
        if axis == "X":
            out.append(Shape(sym, pos, sh.y, L, sh.h, {**sh.attr, **attr}, sh))
        else:
            out.append(Shape(sym, sh.x, pos, sh.w, L, {**sh.attr, **attr}, sh))
        pos += L
    return out


def repeat(sh, axis, size, sym, snap=None, tol=0.6, **attr):
    """ceil(extent/size) equal tiles; with snap lines, cut at a line when one lies within tol of a cut."""
    ext, start = (sh.w, sh.x) if axis == "X" else (sh.h, sh.y)
    n = max(1, math.ceil(ext / size - 1e-9))
    cuts = [start + ext * k / n for k in range(n + 1)]
    if snap is not None:
        for k in range(1, n):
            near = [s for s in snap if abs(s - cuts[k]) < tol and cuts[k - 1] < s < start + ext]
            if near:
                cuts[k] = min(near, key=lambda s: abs(s - cuts[k]))
    out = []
    for k in range(n):
        a, b = cuts[k], cuts[k + 1]
        if axis == "X":
            out.append(Shape(sym, a, sh.y, b - a, sh.h, {**sh.attr, **attr, "i": k}, sh))
        else:
            out.append(Shape(sym, sh.x, a, sh.w, b - a, {**sh.attr, **attr, "i": k}, sh))
    return out


def overlap(a, b):
    """Area of intersection of two boxes (x, y, w, h)."""
    dx = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    dy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(dx, 0) * max(dy, 0)


def occ(sh, occluders):
    box = (sh.x, sh.y, sh.w, sh.h)
    ov = sum(overlap(box, o) for o in occluders)
    if ov <= 1e-12:
        return "none"
    return "full" if ov >= sh.w * sh.h - 1e-9 else "part"


STYLES = ("plain", "arched", "shuttered", "split")


def make_rules(ctx):
    """symbol -> (priority level, rule). ctx holds rng, occluders, snap lines, per-floor control mode."""
    rng = ctx["rng"]

    def facade(sh):
        return subdiv(sh, "Y", [4.2, "1r", 0.7], ["ground", "upper", "cornice"])

    def upper(sh):
        return repeat(sh, "Y", ctx["floor_h"], "floor", snap=ctx.get("snap"))

    def floor(sh):
        style = STYLES[rng.integers(len(STYLES))] if ctx["control"] == "floor" else None
        a = {"style": style} if style else {}
        return subdiv(sh, "Y", [0.22, "1r"], ["ledge", "floorbody"], **a)

    def floorbody(sh):
        return subdiv(sh, "X", [0.7, "1r", 0.7], ["wall", "tiles", "wall"])

    def tiles(sh):
        return repeat(sh, "X", ctx["tile_w"], "tile")

    def tile(sh):
        if occ(sh, ctx["occ"]) != "none":
            return [Shape("wall", sh.x, sh.y, sh.w, sh.h, sh.attr, sh)]
        if ctx["control"] == "tile":
            sh.attr["style"] = STYLES[rng.integers(len(STYLES))]
        return subdiv(sh, "X", ["1r", 1.2, "1r"], ["wall", "wincol", "wall"])

    def wincol(sh):
        return subdiv(sh, "Y", ["1r", 1.6, 0.45], ["wall", "window", "wall"])

    def ground(sh):
        return subdiv(sh, "X", ["1r", 1.8, "1r"], ["shops", "door", "shops"])

    def shops(sh):
        return repeat(sh, "X", 3.6, "shop")

    return {"facade": (1, facade), "upper": (1, upper), "ground": (2, ground), "floor": (2, floor),
            "floorbody": (3, floorbody), "shops": (3, shops), "tiles": (4, tiles), "tile": (5, tile), "wincol": (6, wincol)}


def derive(root, rules):
    """Priority-driven derivation. Returns all shapes (tree order of creation) and the expansion log."""
    active, everything, log, tick = [root], [root], [], 0
    while True:
        cand = [s for s in active if s.sym in rules]
        if not cand:
            break
        lvl = min(rules[s.sym][0] for s in cand)
        s = next(s for s in cand if rules[s.sym][0] == lvl)      # first come first served within the level
        active.remove(s)
        s.level = lvl
        kids = rules[s.sym][1](s)
        s.kids = kids
        active += kids
        everything += kids
        log.append((lvl, s.sym))
        tick += 1
    return everything, log


def building(x, w, h, seed, occluders=(), snap=None, control="floor", floor_h=3.2, tile_w=2.4):
    ctx = {"rng": np.random.default_rng(seed), "occ": list(occluders), "snap": snap, "control": control,
           "floor_h": floor_h, "tile_w": tile_w}
    root = Shape("facade", x, 0.0, w, h)
    return derive(root, make_rules(ctx))


def leaves(shapes):
    return [s for s in shapes if not s.kids]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="shape_grammar.png")
    ap.add_argument("--seed", type=int, default=4)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(i, name, ok, msg):
        print(f"[{i:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(i)

    # 1 Subdiv: absolute sizes kept, relative ones share the rest, children tile the parent
    p = Shape("p", 0, 0, 17.0, 5.0)
    ks = subdiv(p, "X", [2, "1r", "2r", 1.5], list("abcd"))
    ws = [k.w for k in ks]
    ok1 = abs(sum(ws) - 17) < 1e-12 and ws[0] == 2 and ws[3] == 1.5 and abs(ws[2] - 2 * ws[1]) < 1e-12 and abs(ks[-1].x + ks[-1].w - 17) < 1e-12
    tight = subdiv(Shape("p", 0, 0, 3.0, 1), "X", [2, "1r", 1.5], list("abc"))
    check(1, "Subdiv", ok1 and tight[1].w == 0.0,
          f"17 split as (2, 1r, 2r, 1.5) -> {', '.join(f'{x:.4f}' for x in ws)}; when the absolutes overrun (3 as 2, 1r, 1.5) the relative part gets "
          f"{tight[1].w} and the row is {sum(k.w for k in tight)} long, not 3: guard the minimum width in a rule condition")

    # 2 Repeat: ceil count, equal tiles no wider than the nominal size, filling exactly
    rows = []
    ok2 = True
    for W in (12.0, 12.1, 13.9, 2.0):
        r = repeat(Shape("p", 0, 0, W, 1), "X", 2.4, "t")
        tw = np.array([k.w for k in r])
        ok2 &= len(r) == math.ceil(W / 2.4 - 1e-9) and np.ptp(tw) < 1e-12 and tw.max() <= 2.4 + 1e-12 and abs(tw.sum() - W) < 1e-12
        rows.append(f"{W}: {len(r)} x {tw[0]:.4f}")
    check(2, "Repeat", ok2, "width 2.4 tiles -> " + "; ".join(rows))

    # a street: annex in front of building 1, buildings 2 and 3 with different floor heights
    annex = (3.0, 0.0, 6.0, 9.0)
    B1, log1 = building(0.0, 14.0, 21.0, a.seed, occluders=[annex])

    # 3 split-grammar restriction: every child inside its parent, split children fill the parent with no overlap
    worst_out, worst_fill = 0.0, 0.0
    for s in B1:
        if s.kids:
            for k in s.kids:
                worst_out = max(worst_out, s.x - k.x, (k.x + k.w) - (s.x + s.w), s.y - k.y, (k.y + k.h) - (s.y + s.h))
            if len(s.kids) > 1:
                ar = sum(k.w * k.h for k in s.kids)
                ov = sum(overlap((k.x, k.y, k.w, k.h), (m.x, m.y, m.w, m.h)) for i_, k in enumerate(s.kids) for m in s.kids[i_ + 1:])
                worst_fill = max(worst_fill, abs(ar - s.w * s.h), ov)
    L1 = leaves(B1)
    cover = sum(s.w * s.h for s in L1)
    check(3, "children inside parents", worst_out < 1e-12 and worst_fill < 1e-9 and abs(cover - 14 * 21) < 1e-9,
          f"{len(B1)} shapes, {len(L1)} leaves: max overhang {worst_out:.1e}, max fill/overlap error {worst_fill:.1e}, leaves cover {cover:.6f} of 294")

    # 4 derivation order: levels never go back, coarse to fine
    lv = [l for l, _ in log1]
    check(4, "priority order", all(x <= y for x, y in zip(lv, lv[1:])),
          f"{len(lv)} expansions, levels {lv[0]}..{lv[-1]}, never decreasing; count per level " +
          ", ".join(f"{k}:{lv.count(k)}" for k in sorted(set(lv))))

    # 5 inactive shapes kept: the tree can be queried after derivation
    inner = [s for s in B1 if s.kids]
    floors = [s for s in B1 if s.sym == "floor"]
    check(5, "derivation tree", len(inner) + len(L1) == len(B1) and all(s.level is not None for s in inner) and len(floors) == math.ceil((21 - 4.2 - 0.7) / 3.2 - 1e-9),
          f"{len(inner)} inactive (replaced) shapes kept beside {len(L1)} terminals; {len(floors)} floors found by querying the tree")

    # 6 occlusion query: no window behind the annex, every unoccluded tile got one
    wins = [s for s in L1 if s.sym == "window"]
    tl = [s for s in B1 if s.sym == "tile"]
    cls = [occ(s, [annex]) for s in tl]
    bad = sum(overlap((w.x, w.y, w.w, w.h), annex) > 0 for w in wins)
    check(6, "occlusion query", bad == 0 and len(wins) == cls.count("none") and cls.count("part") + cls.count("full") > 0,
          f"{len(tl)} tiles: none / part / full = {cls.count('none')} / {cls.count('part')} / {cls.count('full')}; {len(wins)} windows, {bad} behind the annex")

    # 7 snap lines: neighbour's floor ledges line up with building 1's
    lines1 = sorted({round(s.y, 9) for s in B1 if s.sym == "floor"})
    B2s, _ = building(14.0, 10.0, 18.0, a.seed + 1, snap=lines1, floor_h=3.0)
    B2n, _ = building(14.0, 10.0, 18.0, a.seed + 1, snap=None, floor_h=3.0)

    def misalign(B):
        ys = [s.y for s in B if s.sym == "floor"][1:]
        return max(min(abs(y - l) for l in lines1) for y in ys)
    ms, mn = misalign(B2s), misalign(B2n)
    check(7, "snap lines", ms < 1e-9 and mn > 0.2,
          f"floor lines of a 3.0 m-storey neighbour vs a 3.2 m one: worst mismatch {mn:.3f} m without snapping, {ms:.1e} m with")

    # 8 control attribute: one style per floor vs a fresh draw per window
    def mixed(B):
        per = {}
        for w in (s for s in leaves(B) if s.sym == "window"):
            per.setdefault(round(w.y, 6), set()).add(w.attr.get("style"))
        return sum(len(v) > 1 for v in per.values()), len(per)
    Bf, _ = building(0, 20, 24, 11, control="floor")
    Bt, _ = building(0, 20, 24, 11, control="tile")
    mf, nf = mixed(Bf)
    mt, nt = mixed(Bt)
    check(8, "per-floor control", mf == 0 and mt >= nt - 1,
          f"floors with mixed window styles: {mf}/{nf} when the style is chosen at the floor and inherited, {mt}/{nt} when drawn per window")

    # 9 stochastic choice and determinism
    cnt = np.zeros(len(STYLES))
    nfl = 0
    for sd in range(300):
        B, _ = building(0, 14, 14, 1000 + sd)
        for f in (s for s in B if s.sym == "floor"):
            cnt[STYLES.index(f.kids[0].attr["style"])] += 1; nfl += 1
    z = np.abs(cnt - nfl / 4) / math.sqrt(nfl * 0.25 * 0.75)
    Ba, _ = building(0, 14, 21, 7, occluders=[annex]); Bb, _ = building(0, 14, 21, 7, occluders=[annex])
    same = [(s.sym, s.x, s.y, s.w, s.h, s.attr.get("style")) for s in Ba] == [(s.sym, s.x, s.y, s.w, s.h, s.attr.get("style")) for s in Bb]
    check(9, "probabilities", z.max() < 3.5 and same,
          f"{nfl} floors: style counts {cnt.astype(int).tolist()} (expected {nfl / 4:.0f} each, max |z| {z.max():.2f}); same seed, same building: {same}")

    # 10 render: a street of facades + one 3D block whose side faces (Comp) each run the facade grammar
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Polygon as MP
    fig = plt.figure(figsize=(11.2, 7.8), dpi=100, facecolor="#0f0f12")
    pal = {"wall": "#d9c7a7", "ledge": "#8a7a64", "cornice": "#6e604f", "door": "#4a2e22", "shop": "#2e4a5c"}
    wcol = {"plain": "#7fb8e6", "arched": "#f2c46d", "shuttered": "#86c59a", "split": "#e38a8a"}
    bodies = [("#d9c7a7", B1), ("#c9b8d4", B2s)]
    B3, _ = building(24.0, 12.0, 15.0, a.seed + 2, snap=lines1)
    B4, _ = building(36.0, 9.0, 24.0, a.seed + 3, snap=lines1, tile_w=2.0)
    bodies += [("#b9d0c4", B3), ("#e0b8a0", B4)]
    ax = fig.add_axes([0.02, 0.42, 0.96, 0.55], facecolor="#0f0f12")
    for base, B in bodies:
        for s in leaves(B):
            if s.sym == "window":
                st = s.attr.get("style", "plain")
                ax.add_patch(Rectangle((s.x, s.y), s.w, s.h, fc="#1c2430", ec="none"))
                if st == "arched":
                    ax.add_patch(MP(np.c_[s.x + s.w / 2 + s.w / 2 * np.cos(np.linspace(0, np.pi, 20)), s.y + s.h + s.w / 2 * np.sin(np.linspace(0, np.pi, 20)) - s.w / 2], fc=wcol[st], ec="none", alpha=0.9))
                    ax.add_patch(Rectangle((s.x, s.y), s.w, s.h - s.w / 2, fc=wcol[st], ec="none", alpha=0.9))
                elif st == "split":
                    ax.add_patch(Rectangle((s.x, s.y), s.w * 0.46, s.h, fc=wcol[st], ec="none"))
                    ax.add_patch(Rectangle((s.x + s.w * 0.54, s.y), s.w * 0.46, s.h, fc=wcol[st], ec="none"))
                else:
                    ax.add_patch(Rectangle((s.x, s.y), s.w, s.h, fc=wcol[st], ec="none"))
                    if st == "shuttered":
                        ax.add_patch(Rectangle((s.x - 0.3, s.y), 0.3, s.h, fc="#3d6b4c", ec="none"))
                        ax.add_patch(Rectangle((s.x + s.w, s.y), 0.3, s.h, fc="#3d6b4c", ec="none"))
            elif s.sym in ("wall",):
                ax.add_patch(Rectangle((s.x, s.y), s.w, s.h, fc=base, ec="none"))
            elif s.sym == "shop":
                ax.add_patch(Rectangle((s.x, s.y), s.w, s.h, fc=base, ec="none"))
                ax.add_patch(Rectangle((s.x + 0.3, s.y + 0.3), s.w - 0.6, s.h - 1.0, fc=pal["shop"], ec="none"))
            else:
                ax.add_patch(Rectangle((s.x, s.y), s.w, s.h, fc=pal.get(s.sym, base), ec="none"))
    ax.add_patch(Rectangle(annex[:2], annex[2], annex[3], fc="#555a66", ec="#888", lw=0.6, alpha=0.95))
    for l in lines1:
        ax.plot([-0.5, 46], [l, l], color="#ff9e4a", lw=0.4, ls=":", alpha=0.6)
    ax.set_xlim(-1, 46); ax.set_ylim(-0.5, 25.5); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("one grammar, four buildings: per-floor window style, no windows behind the grey annex, floors snapped to the dotted lines",
                 color="#ddd", fontsize=8.5)

    # 3D block: Comp("sidefaces") -> 4 facades, isometric projection, back faces first
    ax = fig.add_axes([0.03, 0.02, 0.4, 0.38], facecolor="#0f0f12")
    bw, bd, bh = 12.0, 8.0, 18.0
    iso = lambda P: np.c_[(P[:, 0] - P[:, 1]) * np.cos(np.pi / 6), (P[:, 0] + P[:, 1]) * np.sin(np.pi / 6) + P[:, 2]]
    faces = [((0, 0), (1, 0), bw), ((bw, 0), (0, 1), bd), ((bw, bd), (-1, 0), bw), ((0, bd), (0, -1), bd)]   # origin, direction, width
    view = np.array([1.0, 1.0])        # isometric camera looks from -x,-y toward +x,+y: faces with normals toward -x/-y visible
    order = sorted(range(4), key=lambda k: -(np.array(faces[k][0]) + np.array(faces[k][1]) * faces[k][2] / 2) @ view)
    for k in order:
        o, dvec, wid = np.array(faces[k][0], float), np.array(faces[k][1], float), faces[k][2]
        F, _ = building(0, wid, bh, a.seed + 10 + k)
        shade = 0.95 if k in (0, 3) else 0.6
        for s in leaves(F):
            q = np.array([[s.x, s.y], [s.x + s.w, s.y], [s.x + s.w, s.y + s.h], [s.x, s.y + s.h]])
            P3 = np.c_[o[0] + dvec[0] * q[:, 0], o[1] + dvec[1] * q[:, 0], q[:, 1]]
            c = wcol.get(s.attr.get("style"), "#7fb8e6") if s.sym == "window" else pal.get(s.sym, "#d9c7a7")
            rgb = np.array(matplotlib.colors.to_rgb(c)) * shade
            ax.add_patch(MP(iso(P3), closed=True, fc=rgb, ec="none"))
    top = np.array([[0, 0, bh], [bw, 0, bh], [bw, bd, bh], [0, bd, bh]], float)
    ax.add_patch(MP(iso(top), closed=True, fc="#6e604f", ec="#4a4036", lw=0.8))       # flat roof closes the box
    ax.set_xlim(-10, 14); ax.set_ylim(-1, 30); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("Comp(\"sidefaces\") of a box: each face runs the facade rule", color="#ddd", fontsize=8)

    ax = fig.add_axes([0.5, 0.05, 0.47, 0.33], facecolor="#0f0f12")
    names = ["facade", "upper/ground", "floor", "floorbody/shops", "tiles", "tile", "wincol"]
    lv = [l for l, _ in log1]
    ax.bar(range(1, 7), [lv.count(k) for k in range(1, 7)], color="#ff9e4a")
    ax.set_xticks(range(1, 7)); ax.set_xticklabels(["1 facade,\nupper", "2 ground,\nfloor", "3 floorbody,\nshops", "4 tiles", "5 tile\n(occ query)", "6 wincol"], fontsize=6.5, color="#aaa")
    ax.tick_params(colors="#aaa", labelsize=7)
    for sp in ax.spines.values(): sp.set_color("#555")
    ax.set_ylabel("expansions", color="#aaa", fontsize=7)
    ax.set_title("derivation runs level by level, coarse to fine (building 1)", color="#ddd", fontsize=8, loc="left")
    fig.savefig(a.out, facecolor=fig.get_facecolor())
    plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
