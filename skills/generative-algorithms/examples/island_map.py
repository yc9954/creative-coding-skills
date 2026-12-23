"""Polygonal island maps: Voronoi-style regions with coast, elevation, rivers, moisture and biomes.

The recipe follows Amit Patel's polygon map generation (Red Blob Games, 2010 series and mapgen2), written here
from the prose: evenly spread points (Poisson disc), their Delaunay triangulation, one corner per triangle (its
centroid), regions = the polygons of corners around each point. Land or water from noise against distance to the
centre; water connected to the border is ocean, the rest are lakes. Corner elevation = distance from the coast in
steps, not counted across lake edges (so lakes sit in valleys), then redistributed so there is more low land than
high. Every corner drains to its lowest neighbour, rivers start at random high corners and follow the drainage to
the sea; they join but never split. Moisture = distance from fresh water (rivers, lakes), redistributed evenly.
Biomes from an elevation x moisture table (the names are Patel's Whittaker-style table; the thresholds are ours).

Own numpy code. python3 island_map.py --out island_map.png   (render + 10 checks, exit 1 on failure)
"""
import argparse, os, sys, time
from collections import deque
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from low_poly import Mesh  # noqa: E402  (our Bowyer-Watson)


def poisson(rng, W, H, r, k=30):
    """Bridson's Poisson-disc sampling."""
    cs = r / np.sqrt(2); gw, gh = int(np.ceil(W / cs)), int(np.ceil(H / cs))
    grid = -np.ones((gh, gw), int); pts = []
    def put(p):
        pts.append(p); grid[int(p[1] / cs), int(p[0] / cs)] = len(pts) - 1
    put(np.array([W / 2, H / 2])); active = [0]
    while active:
        i = active[rng.integers(len(active))]; base = pts[i]; placed = False
        for _ in range(k):
            a = rng.uniform(0, 2 * np.pi); d = r * np.sqrt(1 + 3 * rng.random())
            q = base + d * np.array([np.cos(a), np.sin(a)])
            if not (0.25 * r < q[0] < W - 0.25 * r and 0.25 * r < q[1] < H - 0.25 * r):
                continue
            gx, gy = int(q[0] / cs), int(q[1] / cs)
            nb = grid[max(gy - 2, 0):gy + 3, max(gx - 2, 0):gx + 3].ravel()
            nb = nb[nb >= 0]
            if nb.size and np.min(np.hypot(*(np.array([pts[j] for j in nb]) - q).T)) < r:
                continue
            put(q); active.append(len(pts) - 1); placed = True; break
        if not placed:
            active.remove(i)
    return np.array(pts)


def fbm(x, y, seed, octaves=4):
    """Value-noise fBm on arrays of coordinates in [0, 1]."""
    out = np.zeros_like(x); amp, tot = 1.0, 0.0
    rng = np.random.default_rng(seed)
    for o in range(octaves):
        n = 4 * 2 ** o; g = rng.random((n + 1, n + 1))
        u, v = x * n, y * n; i, j = np.clip(u.astype(int), 0, n - 1), np.clip(v.astype(int), 0, n - 1)
        fu, fv = u - i, v - j; fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        out += amp * ((g[j, i] * (1 - fu) + g[j, i + 1] * fu) * (1 - fv) + (g[j + 1, i] * (1 - fu) + g[j + 1, i + 1] * fu) * fv)
        tot += amp; amp *= 0.5
    return out / tot


BIOMES = {  # (elevation zone, moisture zone) -> name; zones 0..3 low..high, moisture columns wet..dry
    3: ["Snow", "Snow", "Tundra", "Bare", "Scorched", "Scorched"],
    2: ["Taiga", "Taiga", "Shrubland", "Shrubland", "Temperate desert", "Temperate desert"],
    1: ["Temperate rain forest", "Temperate deciduous forest", "Temperate deciduous forest", "Grassland", "Grassland", "Temperate desert"],
    0: ["Tropical rain forest", "Tropical rain forest", "Tropical seasonal forest", "Tropical seasonal forest", "Grassland", "Subtropical desert"],
}
COLOUR = {"Ocean": "#44447a", "Lake": "#336699", "Ice lake": "#99ffff", "Marsh": "#2f6666", "Beach": "#a09077",
          "Snow": "#ffffff", "Tundra": "#bbbbaa", "Bare": "#888888", "Scorched": "#555555", "Taiga": "#99aa77",
          "Shrubland": "#889977", "Temperate desert": "#c9d29b", "Temperate rain forest": "#448855",
          "Temperate deciduous forest": "#679459", "Grassland": "#88aa55", "Tropical rain forest": "#337755",
          "Tropical seasonal forest": "#559944", "Subtropical desert": "#d2b98b"}


def build(seed, W=1.0, H=1.0, r=0.022):
    rng = np.random.default_rng(seed)
    pts = poisson(rng, W, H, r)
    M = Mesh(W + 1, H + 1, len(pts) + 8)              # its corners sit at (0, 0) .. (W, H)
    for p in pts:
        M.insert(*p)
    P = M.P[:M.n]; T = M.tris()
    nR, nT = len(P), len(T)
    corner = P[T].mean(1)                               # triangle centroids (mapgen2)
    # adjacency
    edge_tris = {}
    for t, (a, b, c) in enumerate(T):
        for e in ((a, b), (b, c), (c, a)):
            edge_tris.setdefault((min(e), max(e)), []).append(t)
    rnb = [set() for _ in range(nR)]; tnb = [[] for _ in range(nT)]
    for (a, b), ts in edge_tris.items():
        rnb[a].add(b); rnb[b].add(a)
        if len(ts) == 2:
            tnb[ts[0]].append(ts[1]); tnb[ts[1]].append(ts[0])
    rtris = [[] for _ in range(nR)]
    for t, tri in enumerate(T):
        for v in tri:
            rtris[v].append(t)
    edge_gap = np.minimum(np.minimum(P[:, 0], W - P[:, 0]), np.minimum(P[:, 1], H - P[:, 1]))
    border = (np.arange(nR) < 4) | (edge_gap < 1.5 * r)            # regions whose cells reach the map edge
    return dict(rng=rng, pts=pts, P=P, T=T, corner=corner, rnb=rnb, tnb=tnb, rtris=rtris, border=border, M=M, edge_tris=edge_tris)


def generate(g, seed, nrivers=30):
    P, T, corner, rnb, tnb, rtris, border = (g[k] for k in ("P", "T", "corner", "rnb", "tnb", "rtris", "border"))
    rng = g["rng"]; nR, nT = len(P), len(T)
    x, y = P[:, 0] * 2 - 1, P[:, 1] * 2 - 1
    n = fbm(P[:, 0], P[:, 1], seed)
    water = (0.5 + 0.9 * (n - 0.5) - np.hypot(x, y) * 0.85 < 0) | border
    n2 = fbm(P[:, 0], P[:, 1], seed + 101, octaves=3)
    water |= (n2 < np.quantile(n2, 0.04)) & (np.hypot(x, y) < 0.5)   # a few inland ponds
    # ocean: flood fill through water from the border
    ocean = np.zeros(nR, bool); q = deque(np.nonzero(border)[0]); ocean[border] = True
    while q:
        v = q.popleft()
        for u in rnb[v]:
            if water[u] and not ocean[u]:
                ocean[u] = True; q.append(u)
    lake = water & ~ocean; land = ~water
    # corners: ocean / coast / lake flags
    tw = water[T]; to = ocean[T]; tl = lake[T]
    c_ocean = to.all(1); c_coast = to.any(1) & (~water[T]).any(1)
    c_lake = tl.any(1)
    # elevation: 0/1 BFS distance from the coast, free across lake corners
    INF = 10 ** 9; dist = np.full(nT, INF); order = np.full(nT, INF)
    dq = deque()
    for t in np.nonzero(c_coast)[0]:
        dist[t] = 0; dq.append(t)
    k = 0
    while dq:
        t = dq.popleft()
        if order[t] < INF:
            continue
        order[t] = k; k += 1
        for u in tnb[t]:
            if c_ocean[u]:
                continue
            w = 0 if (c_lake[t] and c_lake[u]) else 1
            if dist[t] + w < dist[u]:
                dist[u] = dist[t] + w
                (dq.appendleft if w == 0 else dq.append)(u)
    landc = ~c_ocean & (dist < INF)
    elev = np.full(nT, -0.1)
    # redistribute inland corners so that P(elevation < y) = 1 - (1 - y)^2: more low land than high; coast stays 0
    idx = np.nonzero(landc)[0]
    inl = idx[~c_coast[idx]]
    key = dist[inl] + 1e-6 * order[inl]
    rank = np.empty(len(inl)); rank[np.argsort(key, kind="stable")] = np.arange(len(inl))
    xr = (rank + 1) / len(inl)
    elev[inl] = 1 - np.sqrt(1 - xr * 0.9999)
    elev[c_coast] = 0.0
    # drainage: each land corner points to the neighbour with the smallest (elevation, BFS order)
    down = -np.ones(nT, int)
    for t in idx:
        if c_coast[t]:
            continue
        best = min(tnb[t], key=lambda u: (elev[u] if not c_ocean[u] else -1, order[u] if order[u] < INF else -1))
        down[t] = best
    # rivers
    flux = np.zeros(nT); river_edges = {}
    cand = [t for t in idx if elev[t] > 0.3 and not c_lake[t] and not c_coast[t]]
    sources = rng.choice(cand, size=min(nrivers, len(cand)), replace=False) if cand else []
    for s in sources:
        t = s; steps = 0
        while down[t] >= 0 and not c_ocean[t] and steps < nT:
            u = down[t]; flux[t] += 1
            river_edges[(t, u)] = river_edges.get((t, u), 0) + 1
            if c_coast[u] or c_ocean[u]:
                flux[u] += 1; break
            t = u; steps += 1
    # moisture: BFS distance from fresh water corners, then even redistribution
    fresh = (flux > 0) | c_lake
    md = np.full(nT, INF); dq = deque(np.nonzero(fresh)[0]); md[fresh] = 0
    while dq:
        t = dq.popleft()
        for u in tnb[t]:
            if md[u] == INF and not c_ocean[u]:
                md[u] = md[t] + 1; dq.append(u)
    moist = np.zeros(nT)
    li = idx[md[idx] < INF]
    rk = np.empty(len(li)); rk[np.argsort(-md[li] + 1e-6 * rng.random(len(li)), kind="stable")] = np.arange(len(li))
    moist[li] = rk / max(len(li) - 1, 1)                # far = 0 (dry), near = 1 (wet)
    # region values and biomes
    r_elev = np.array([elev[rtris[v]].mean() if rtris[v] else 0 for v in range(nR)])
    r_moist = np.array([moist[rtris[v]].mean() if rtris[v] else 0 for v in range(nR)])
    biome = []
    for v in range(nR):
        if ocean[v]:
            biome.append("Ocean")
        elif lake[v]:
            biome.append("Ice lake" if r_elev[v] > 0.6 else "Marsh" if r_elev[v] < 0.1 else "Lake")
        elif any(ocean[u] for u in rnb[v]) and r_elev[v] < 0.1:
            biome.append("Beach")
        else:
            ez = 3 if r_elev[v] > 0.8 else 2 if r_elev[v] > 0.6 else 1 if r_elev[v] > 0.3 else 0
            mz = min(int((1 - r_moist[v]) * 6), 5)
            biome.append(BIOMES[ez][mz])
    return dict(water=water, ocean=ocean, lake=lake, land=land, c_ocean=c_ocean, c_coast=c_coast, c_lake=c_lake,
                dist=dist, order=order, elev=elev, idx=idx, down=down, flux=flux, river_edges=river_edges,
                sources=list(sources), moist=moist, md=md, r_elev=r_elev, r_moist=r_moist, biome=biome)


def region_poly(g, v):
    ts = g["rtris"][v]
    c = g["corner"][ts]
    ang = np.arctan2(c[:, 1] - g["P"][v, 1], c[:, 0] - g["P"][v, 0])
    return c[np.argsort(ang)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="island_map.png")
    ap.add_argument("--seed", type=int, default=4)
    a = ap.parse_args()
    t0 = time.time()
    fails = []

    def check(k, name, ok, msg):
        print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
        if not ok:
            fails.append(k)

    g = build(a.seed); m = generate(g, a.seed)
    P, T, pts = g["P"], g["T"], g["pts"]
    nR, nT = len(P), len(T)

    # 1 Poisson disc: no two points closer than r, and no big empty holes
    d = np.hypot(*(pts[:, None] - pts[None]).transpose(2, 0, 1)); np.fill_diagonal(d, 9)
    gx, gy = np.meshgrid(np.linspace(0.05, 0.95, 120), np.linspace(0.05, 0.95, 120))
    gap = np.min(np.hypot(gx.ravel()[:, None] - pts[None, :, 0], gy.ravel()[:, None] - pts[None, :, 1]), 1).max()
    check(1, "Poisson disc", d.min() >= 0.022 - 1e-12 and gap < 2 * 0.022,
          f"{len(pts)} points, closest pair {d.min():.4f} >= r = 0.022, largest empty disc radius {gap:.4f} < 2r")

    # 2 dual mesh: triangle count and closed polygons
    hull = 4
    closed = sum(len(g["rtris"][v]) == len(g["rnb"][v]) for v in range(4, nR))
    interior = nR - 4
    check(2, "dual mesh", nT == 2 * nR - hull - 2 and closed == interior,
          f"{nT} triangles (corners) = 2n - h - 2 for {nR} points (4 hull corners); all {interior} sampled regions are closed corner polygons")

    # 3 ocean vs lakes
    lake_touch_ocean = sum(any(m["ocean"][u] for u in g["rnb"][v]) for v in np.nonzero(m["lake"])[0])
    nl, seen = 0, set()
    for v in np.nonzero(m["lake"])[0]:
        if v in seen: continue
        nl += 1; st = [v]; seen.add(v)
        while st:
            w = st.pop()
            for u in g["rnb"][w]:
                if m["lake"][u] and u not in seen: seen.add(u); st.append(u)
    check(3, "ocean and lakes", m["ocean"][g["border"]].all() and lake_touch_ocean == 0 and nl >= 1,
          f"all {int(g['border'].sum())} border regions ocean; {int(m['land'].sum())} land, {int(m['lake'].sum())} lake regions in {nl} lakes, none touching the ocean")

    # 4 drainage: every land corner flows strictly down to the coast, no pits, no cycles
    idx, down, elev = m["idx"], m["down"], m["elev"]
    reach = 0; maxlen = 0
    for t in idx:
        s, n_ = t, 0
        while down[s] >= 0 and n_ < nT:
            u = down[s]
            if not ((elev[u], m["order"][u]) < (elev[s], m["order"][s]) or m["c_ocean"][u]):
                break
            s = u; n_ += 1
        reach += m["c_coast"][s] or m["c_ocean"][s]; maxlen = max(maxlen, n_)
    check(4, "drainage", reach == len(idx), f"{reach} of {len(idx)} land corners drain downhill to the coast (longest path {maxlen} steps), no pits or cycles")

    # 5 elevation distribution 1 - (1 - y)^2
    e = np.sort(elev[idx[~m["c_coast"][idx]]]); cdf = np.arange(1, len(e) + 1) / len(e)
    ks = np.abs(cdf - (1 - (1 - e) ** 2)).max()
    lowfrac = (e < 0.3).mean()
    check(5, "elevation", ks < 0.01 and lowfrac > 0.45,
          f"inland corner elevations follow P(e < y) = 1 - (1 - y)^2 (KS {ks:.4f}); {lowfrac:.0%} lie below 0.3, {np.mean(e > 0.8):.1%} above 0.8")

    # 6 rivers join, never split, and carry the sum of their tributaries
    flux = m["flux"]; inflow = np.zeros(nT); srcs = np.zeros(nT)
    for (t, u), c in m["river_edges"].items():
        inflow[u] += c
    for s in m["sources"]:
        srcs[s] += 1
    rc = np.nonzero(flux > 0)[0]
    cons = all(abs(flux[t] - inflow[t] - srcs[t]) < 1e-9 for t in rc)
    outdeg = np.bincount([t for (t, u) in m["river_edges"]], minlength=nT)
    mouths = sum(1 for t in rc if m["c_coast"][t])
    conf = int((np.bincount([u for (t, u) in m["river_edges"]], minlength=nT) >= 2).sum())
    check(6, "rivers", cons and outdeg.max() <= 1 and mouths >= 1,
          f"{len(m['sources'])} sources, {conf} confluences, {mouths} river mouths on the coast; each corner's flow = sources + inflow, at most one way out")

    # 7 moisture: evenly spread and wettest near fresh water
    mo = m["moist"][idx]; mo_s = np.sort(mo)
    ksm = np.abs(mo_s - np.linspace(0, 1, len(mo_s))).max()
    near = m["moist"][idx][m["md"][idx] <= 1].mean(); far = m["moist"][idx][m["md"][idx] >= 6].mean()
    check(7, "moisture", ksm < 0.01 and near > 0.8 and far < 0.3,
          f"land moisture uniform on [0, 1] after ranking (KS {ksm:.4f}); mean {near:.2f} within one step of fresh water vs {far:.2f} six or more away")

    # 8 biomes
    from collections import Counter
    cnt = Counter(m["biome"])
    beach_ok = all(any(m["ocean"][u] for u in g["rnb"][v]) for v in range(nR) if m["biome"][v] == "Beach")
    names = set(cnt) - {"Ocean", "Lake", "Ice lake", "Marsh", "Beach"}
    check(8, "biomes", beach_ok and len(names) >= 8 and sum(cnt.values()) == nR,
          f"{len(names)} land biomes used; " + ", ".join(f"{k} {v}" for k, v in cnt.most_common(6)) + "; every beach touches the ocean")

    # 9 lakes sit in valleys: free steps across lakes keep them low
    lake_e = m["r_elev"][m["lake"]]; land_e = m["r_elev"][m["land"]]
    g2 = build(a.seed); m2 = generate(g2, a.seed)
    same = m2["biome"] == m["biome"] and np.array_equal(m2["elev"], m["elev"])
    check(9, "lakes low, deterministic", (len(lake_e) == 0 or lake_e.mean() < land_e.mean()) and same,
          f"mean lake elevation {lake_e.mean() if len(lake_e) else float('nan'):.2f} vs land {land_e.mean():.2f}; a second run with seed {a.seed} gives the same map")

    # 10 render
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection, LineCollection
    fig = plt.figure(figsize=(11.2, 6.4), dpi=100, facecolor="#1b1b22")
    polys = [region_poly(g, v) for v in range(nR) if g["rtris"][v]]
    vs = [v for v in range(nR) if g["rtris"][v]]
    ax = fig.add_axes([0.01, 0.02, 0.58, 0.94]); ax.set_aspect("equal"); ax.set_axis_off()
    ax.add_collection(PolyCollection(polys, facecolors=[COLOUR[m["biome"][v]] for v in vs], edgecolors=[COLOUR[m["biome"][v]] for v in vs], linewidths=0.3))
    segs = [(g["corner"][t], g["corner"][u]) for (t, u) in m["river_edges"]]
    ws = [0.6 + 0.9 * np.sqrt(m["flux"][t]) for (t, u) in m["river_edges"]]
    ax.add_collection(LineCollection(segs, colors="#336699", linewidths=ws, capstyle="round"))
    coast = [(g["corner"][t1], g["corner"][t2]) for (a_, b_), ts in g["edge_tris"].items() if len(ts) == 2
             for t1, t2 in [ts] if m["ocean"][a_] != m["ocean"][b_]]
    ax.add_collection(LineCollection(coast, colors="#222", linewidths=0.8))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_title(f"island: {nR} regions, {len(m['sources'])} rivers, lakes: {nl}", color="#ddd", fontsize=9)
    for k_, (key, cmap, title) in enumerate((("r_elev", "terrain", "elevation (distance from coast, redistributed)"), ("r_moist", "YlGnBu", "moisture (distance from rivers and lakes)"))):
        ax = fig.add_axes([0.61, 0.51 - 0.49 * k_, 0.38, 0.45]); ax.set_aspect("equal"); ax.set_axis_off()
        val = m[key]; cm = plt.get_cmap(cmap)
        fc = [("#44447a" if m["ocean"][v] else cm(0.25 + 0.75 * val[v]) if key == "r_elev" else cm(val[v])) for v in vs]
        ax.add_collection(PolyCollection(polys, facecolors=fc, edgecolors=fc, linewidths=0.3))
        ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_title(title, color="#ddd", fontsize=8)
    fig.savefig(a.out, facecolor=fig.get_facecolor()); plt.close(fig)
    from PIL import Image
    im = np.asarray(Image.open(a.out).convert("L"), float)
    check(10, "render", im.std() > 15, f"{a.out} {im.shape[1]}x{im.shape[0]}, pixel std {im.std():.1f}")

    print(f"{10 - len(fails)}/10 checks passed in {time.time() - t0:.1f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
