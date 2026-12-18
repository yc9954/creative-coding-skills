"""Wekinator / GRT-style gesture recognition with N-dimensional dynamic time warping, pure numpy.

Follows Gillian, Knapp & O'Modhrain, "Recognition of multivariate temporal musical gestures using
N-dimensional dynamic time warping" (NIME 2011), as we read it:
  * per-step distance is Euclidean over all N channels; the accumulated cost of the best path is
    divided by the path length so sequences of different length compare;
  * a Sakoe-Chiba band (a fraction of the longer length) limits the warp;
  * each gesture's template is the training example with the lowest mean distance to the others;
  * each gesture's rejection threshold is tau = mu + gamma * sigma of the template's distances to its
    other examples (sigma with M-2 in the denominator), gamma ~ 2; farther than tau -> null class 0;
  * pre-processing: per-channel min-max scaling (training ranges), optional z-normalisation,
    downsampling by 5 with a rectangular FIR (moving average) - applied the same way when training and
    when classifying; a sliding window (step 10) for continuous streams.
The hold-off after a detection and the synthetic gestures are ours. Real Wekinator / GRT not run.

Usage: python3 dtw_gestures.py --selftest            (prints PASS/FAIL lines, "N/N checks passed")
       python3 dtw_gestures.py --render out.png
"""
import sys
import numpy as np

GESTURES = {1: "circle", 2: "zigzag", 3: "figure-eight"}


# ---------------------------------------------------------------- synthetic 2-D gestures (ours)
def shape(g, t):
    if g == 1:
        return np.stack([np.cos(2 * np.pi * t), np.sin(2 * np.pi * t)], 1)
    if g == 2:
        tri = 2 * np.abs(2 * ((3 * t) % 1) - 1) - 1
        return np.stack([2 * t - 1, tri], 1)
    if g == 3:
        return np.stack([np.sin(2 * np.pi * t), np.sin(4 * np.pi * t)], 1)
    raise ValueError(g)


def perform(g, rng, n=None, amp=1.0, offset=(0.0, 0.0)):
    """One take: random speed (length), monotone time warp, size, offset and sensor noise."""
    n = n or int(rng.integers(92, 160))
    t = np.linspace(0, 1, n)
    k = rng.uniform(-0.8, 0.8)
    tw = t + 0.15 * k * np.sin(2 * np.pi * t)          # derivative 1 + 0.94k cos > 0: monotone
    xy = shape(g, tw) * amp * rng.uniform(0.85, 1.15) + np.array(offset) + rng.normal(0, 0.05, 2)
    return xy + rng.normal(0, 0.03, xy.shape)


def scribble(rng, n=None):
    """A null gesture: smooth random motion that is none of the three shapes."""
    n = n or int(rng.integers(92, 160))
    t = np.linspace(0, 1, n)[:, None]
    f = rng.uniform(0.3, 1.6, (3, 2)); p = rng.uniform(0, 2 * np.pi, (3, 2)); a = rng.uniform(0.2, 0.6, (3, 2))
    xy = (a[None] * np.sin(2 * np.pi * f[None] * t[..., None] + p[None])).sum(1)
    return xy + rng.normal(0, 0.03, xy.shape)


def idle(rng, n):
    return rng.normal(0, 0.02, (n, 2)) + np.array([1.0, 0.0])   # hand resting where the circle starts


# ---------------------------------------------------------------- ND-DTW
def dtw(a, b, band=0.2, normalise=True, want_path=False):
    """Accumulated Euclidean cost of the best warping path, divided by its length (Gillian 2011).
    band: Sakoe-Chiba half-width as a fraction of the longer length (None = unconstrained)."""
    n, m = len(a), len(b)
    D = np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1))
    r = max(n, m) if band is None else max(int(np.ceil(band * max(n, m))), abs(n - m))
    C = np.full((n + 1, m + 1), np.inf); C[0, 0] = 0.0
    L = np.zeros((n + 1, m + 1), int)
    for i in range(1, n + 1):
        jc = i * m / n
        lo, hi = max(1, int(np.floor(jc - r))), min(m, int(np.ceil(jc + r)))
        for j in range(lo, hi + 1):
            c = (C[i - 1, j - 1], C[i - 1, j], C[i, j - 1])
            s = int(np.argmin(c))
            pi, pj = ((i - 1, j - 1), (i - 1, j), (i, j - 1))[s]
            C[i, j] = D[i - 1, j - 1] + c[s]; L[i, j] = L[pi, pj] + 1
    cost = C[n, m] / (L[n, m] if normalise else 1)
    if not want_path:
        return float(cost)
    path, i, j = [], n, m
    while i > 0 and j > 0:
        path.append((i - 1, j - 1))
        c = (C[i - 1, j - 1], C[i - 1, j], C[i, j - 1]); s = int(np.argmin(c))
        i, j = ((i - 1, j - 1), (i - 1, j), (i, j - 1))[s]
    return float(cost), path[::-1], C[1:, 1:]


# ---------------------------------------------------------------- pre-processing + model
def downsample(x, f=5):
    if f <= 1:
        return x
    k = np.ones(f) / f                                # rectangular FIR of order f, then keep every f-th
    y = np.stack([np.convolve(x[:, c], k, mode="valid") for c in range(x.shape[1])], 1)
    return y[::f]


class DTWClassifier:
    def __init__(self, gamma=2.0, band=0.2, factor=5, znorm=False):
        self.gamma, self.band, self.factor, self.znorm = gamma, band, factor, znorm

    def prep(self, x):
        x = np.asarray(x, float)
        if self.znorm:
            x = (x - x.mean(0)) / (x.std(0) + 1e-9)
        else:
            x = (x - self.lo) / (self.hi - self.lo)
        return downsample(x, self.factor)

    def fit(self, data):
        """data: {label: [raw (n_i, N) arrays]}; labels > 0 (0 is the null class)."""
        allx = np.concatenate([x for xs in data.values() for x in xs])
        self.lo, self.hi = allx.min(0), allx.max(0)
        self.templates, self.tau, self.stats, self.raw_len, self.win = {}, {}, {}, {}, {}
        for g, xs in data.items():
            P = [self.prep(x) for x in xs]
            M = len(P)
            Dm = np.zeros((M, M))
            for i in range(M):
                for j in range(i + 1, M):
                    Dm[i, j] = Dm[j, i] = dtw(P[i], P[j], self.band)
            mean_to_others = Dm.sum(1) / (M - 1)
            best = int(np.argmin(mean_to_others))
            d = np.delete(Dm[best], best)              # M-1 distances from the template
            mu, sd = d.mean(), d.std(ddof=1)            # ddof=1 on M-1 values: M-2 in the denominator
            self.templates[g], self.tau[g] = P[best], mu + self.gamma * sd
            self.stats[g] = dict(template_index=best, mean_dist=mean_to_others, mu=mu, sigma=sd)
            self.raw_len[g] = len(xs[best])
            self.win[g] = int(np.median([len(x) for x in xs]))
        return self

    def predict(self, x):
        p = self.prep(x)
        dist = {g: dtw(p, t, self.band) for g, t in self.templates.items()}
        g = min(dist, key=dist.get)
        return (g if dist[g] <= self.tau[g] else 0), dist

    def stream(self, xs, step=10, hold_off=True):
        """Sliding windows over a continuous stream, every `step` samples. Each gesture is tested on a window
        as long as its median training take; the closest one under its tau wins. After a detection the
        next window starts past the detected one (our hold-off)."""
        events, s, wmax = [], 0, max(self.win.values())
        while s + wmax <= len(xs):
            best = None
            for g, t in self.templates.items():
                d = dtw(self.prep(xs[s:s + self.win[g]]), t, self.band)
                if d <= self.tau[g] and (best is None or d < best[1]):
                    best = (g, d)
            if best:
                events.append((s, best[0], best[1]))
                if hold_off:
                    s += self.win[best[0]]; continue
            s += step
        return events


# ---------------------------------------------------------------- data sets
def dataset(rng, per=12):
    return {g: [perform(g, rng) for _ in range(per)] for g in GESTURES}


def heldout(model, rng, per=20):
    ok = tot = 0
    for g in GESTURES:
        for _ in range(per):
            ok += model.predict(perform(g, rng))[0] == g; tot += 1
    return ok / tot


def null_reject(model, rng, n=30):
    return float(np.mean([model.predict(scribble(rng))[0] == 0 for _ in range(n)]))


def false_reject(model, rng, per=15):
    return float(np.mean([model.predict(perform(g, rng))[0] == 0 for g in GESTURES for _ in range(per)]))


def make_stream(rng):
    order = [1, 2, 3, 2, 1, 3]
    parts, truth, pos = [idle(rng, 80)], [], 80
    for k, g in enumerate(order):
        x = perform(g, rng, n=125)
        parts.append(x); truth.append((pos, g)); pos += len(x)
        gap = scribble(rng, 120) * 0.5 + np.array([1.0, 0.0]) if k == 2 else idle(rng, 90)
        parts.append(gap); pos += len(gap)
    return np.concatenate(parts), truth


# ---------------------------------------------------------------- self-test
def selftest():
    rng = np.random.default_rng(11)
    res = []

    def chk(name, ok, info=""):
        res.append(ok); print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + info if info else ''}")

    a = shape(1, np.linspace(0, 1, 40)); b = shape(1, np.linspace(0, 1, 40) ** 1.6)
    lock = float(np.sqrt(((a - b) ** 2).sum(1)).mean())
    chk("identity and symmetry", dtw(a, a) == 0 and abs(dtw(a, b) - dtw(b, a)) < 1e-12,
        f"d(a,a)={dtw(a, a)}, d(a,b)-d(b,a)={dtw(a, b) - dtw(b, a):.1e}")
    chk("warping absorbs a tempo change", dtw(a, b, band=None) < 0.25 * lock,
        f"DTW {dtw(a, b, band=None):.3f} vs lockstep {lock:.3f}")
    bands = [dtw(a, b, band=r) for r in (0.0, 0.05, 0.1, 0.2, 0.4)]
    chk("Sakoe-Chiba band: r=0 is lockstep, wider never costs more",
        abs(bands[0] - lock) < 1e-12 and all(x >= y - 1e-12 for x, y in zip(bands, bands[1:])),
        " ".join(f"{x:.3f}" for x in bands))
    s1 = shape(2, np.linspace(0, 1, 30)); s2 = shape(2, np.linspace(0, 1, 90))
    n1, n2 = dtw(s1, s1 + 0.3, band=0), dtw(s2, s2 + 0.3, band=0)   # lockstep: no warp can hide the offset
    u1, u2 = dtw(s1, s1 + 0.3, band=0, normalise=False), dtw(s2, s2 + 0.3, band=0, normalise=False)
    chk("path-length normalisation keeps an offset's cost independent of length",
        abs(n1 - n2) < 1e-9 and abs(n1 - 0.3 * 2 ** .5) < 1e-9 and abs(u2 / u1 - 3) < 1e-9, f"normalised {n1:.3f}/{n2:.3f}, raw {u1:.1f}/{u2:.1f}")

    train = dataset(rng)
    model = DTWClassifier().fit(train)
    st = model.stats[1]
    chk("template = example with the lowest mean distance to the others",
        st["template_index"] == int(np.argmin(st["mean_dist"])) and len(st["mean_dist"]) == 12,
        f"circle template #{st['template_index']}, mean dist {st['mean_dist'].min():.3f}..{st['mean_dist'].max():.3f}")
    d = []
    P = [model.prep(x) for x in train[1]]
    for j in range(12):
        if j != st["template_index"]:
            d.append(dtw(P[st["template_index"]], P[j], model.band))
    d = np.array(d); tau = d.mean() + 2 * np.sqrt(((d - d.mean()) ** 2).sum() / (len(d) - 1))
    chk("threshold tau = mu + 2 sigma (sigma over M-2)", abs(tau - model.tau[1]) < 1e-12,
        f"tau {model.tau[1]:.4f}, mu {st['mu']:.4f}, sigma {st['sigma']:.4f}")
    acc = heldout(model, np.random.default_rng(21))
    chk("held-out takes classified (60 takes, 12 examples each)", acc >= 0.95, f"accuracy {acc:.2f}")
    nr = null_reject(model, np.random.default_rng(31))
    loose = DTWClassifier(gamma=1e6).fit(train)
    nr_loose = null_reject(loose, np.random.default_rng(31))
    chk("scribbles rejected as null (gamma 2) but accepted with no threshold", nr >= 0.8 and nr_loose == 0,
        f"null rejected {nr:.2f} vs {nr_loose:.2f}")
    fr = {gm: false_reject(DTWClassifier(gamma=gm).fit(train), np.random.default_rng(41)) for gm in (0.5, 1, 2, 4)}
    chk("smaller gamma rejects more real gestures", fr[0.5] > fr[2] and all(fr[x] >= fr[y] for x, y in [(0.5, 1), (1, 2), (2, 4)]),
        " ".join(f"g{k}:{v:.2f}" for k, v in fr.items()))
    big = perform(1, np.random.default_rng(51), amp=2.5, offset=(3, -2))
    zmodel = DTWClassifier(znorm=True).fit(train)
    chk("z-normalisation recognises a bigger, moved circle; min-max scaling rejects it",
        model.predict(big)[0] == 0 and zmodel.predict(big)[0] == 1,
        f"min-max -> {model.predict(big)[0]}, z-norm -> {zmodel.predict(big)[0]}")
    full = DTWClassifier(factor=1).fit({g: xs[:6] for g, xs in train.items()})
    cells = len(model.templates[1]) * len(model.prep(train[1][0])), len(full.templates[1]) * len(full.prep(train[1][0]))
    acc_full = heldout(full, np.random.default_rng(61), per=5)
    acc_ds = heldout(DTWClassifier().fit({g: xs[:6] for g, xs in train.items()}), np.random.default_rng(61), per=5)
    chk("downsampling by 5 cuts DTW cells ~25x and keeps accuracy", cells[1] > 20 * cells[0] and acc_ds >= acc_full - 0.07,
        f"cells {cells[0]} vs {cells[1]}, accuracy {acc_ds:.2f} vs {acc_full:.2f}")
    xs, truth = make_stream(np.random.default_rng(71))
    ev = model.stream(xs)
    ev_raw = model.stream(xs, hold_off=False)
    w = int(np.median(list(model.raw_len.values())))
    hits = [any(abs(s - p) <= w // 2 and g == q for s, g, _ in ev) for p, q in truth]
    false = [e for e in ev if not any(abs(e[0] - p) <= w // 2 and e[1] == q for p, q in truth)]
    chk("stream: each of 6 gestures found once, nothing in idle or the scribble",
        all(hits) and not false and len(ev) == 6, f"{len(ev)} events, {sum(hits)}/6 hit, {len(false)} false")
    per = [sum(abs(s - p) <= w // 2 for s, _, _ in ev_raw) for p, _ in truth]
    chk("without the hold-off a gesture fires on several windows", max(per) >= 2 and len(ev_raw) > len(ev),
        f"{len(ev_raw)} events vs {len(ev)}, per gesture {per}")
    i1, i2 = render(None), render(None)
    arr = np.asarray(i1)
    chk("render deterministic and not blank", np.array_equal(arr, np.asarray(i2)) and arr.std() > 10, f"stddev {arr.std():.1f}")
    print(f"{sum(res)}/{len(res)} checks passed")
    return all(res)


# ---------------------------------------------------------------- render
def render(out):
    from PIL import Image, ImageDraw
    W, H = 1000, 340
    img = Image.new("RGB", (W, H), (14, 15, 20)); dr = ImageDraw.Draw(img)
    train = dataset(np.random.default_rng(11))          # the self-test's training set
    model = DTWClassifier().fit(train)
    cols = {1: (90, 200, 255), 2: (255, 170, 70), 3: (150, 240, 130), 0: (230, 80, 110)}
    dr.text((14, 10), "ND-DTW gesture recognition (templates, warp path, stream)", fill=(220, 220, 230))
    for k, g in enumerate(GESTURES):                      # 1. templates with their training takes
        cx, cy = 60 + k * 105, 110
        for x in train[g]:
            p = (x - x.mean(0)) * 38 + [cx, cy]
            dr.line([tuple(q) for q in p], fill=tuple(c // 3 for c in cols[g]), width=1)
        t = model.templates[g]; t = (t * (model.hi - model.lo) + model.lo)
        p = (t - t.mean(0)) * 38 + [cx, cy]
        dr.line([tuple(q) for q in p], fill=cols[g], width=2)
        dr.text((cx - 40, 165), f"{GESTURES[g]} tau {model.tau[g]:.3f}", fill=cols[g])
    probe = model.prep(perform(3, np.random.default_rng(9)))   # 2. cost matrix and warp path
    _, path, C = dtw(probe, model.templates[3], model.band, want_path=True)
    fin = np.isfinite(C); v = np.where(fin, C, 0); v = v / v[fin].max()
    cell = 150 / max(C.shape)
    for i in range(C.shape[0]):
        for j in range(C.shape[1]):
            if fin[i, j]:
                g = int(40 + 180 * v[i, j]); x0, y0 = 360 + j * cell, 30 + i * cell
                dr.rectangle([x0, y0, x0 + cell, y0 + cell], fill=(g // 3, g // 2, g))
    dr.line([(360 + (j + .5) * cell, 30 + (i + .5) * cell) for i, j in path], fill=(255, 240, 120), width=2)
    dr.text((360, 190), "cost matrix inside the band, best path", fill=(200, 200, 210))
    xs, truth = make_stream(np.random.default_rng(71))   # 3. stream with detections
    ev = model.stream(xs)
    X0, X1, Y = 560, 985, 120
    sx = (X1 - X0) / len(xs)
    for c, off in ((0, -40), (1, 40)):
        pts = [(X0 + i * sx, Y + off - 22 * xs[i, c]) for i in range(len(xs))]
        dr.line(pts, fill=(170, 170, 185), width=1)
    for p, g in truth:
        dr.rectangle([X0 + p * sx, 200, X0 + (p + 125) * sx, 208], fill=cols[g])
    for s, g, d in ev:
        dr.polygon([(X0 + s * sx, 222), (X0 + s * sx - 5, 232), (X0 + s * sx + 5, 232)], fill=cols[g])
    dr.text((X0, 16), "stream x / y, truth bars, detections (triangles)", fill=(200, 200, 210))
    for k, g in enumerate(GESTURES):
        dr.text((X0 + k * 120, 250), GESTURES[g], fill=cols[g])
    a = heldout(model, np.random.default_rng(21))
    dr.text((14, 300), f"held-out accuracy {a:.2f}, {len(ev)} stream events for {len(truth)} gestures; "
            "tau = mu + 2 sigma, Sakoe-Chiba 20%, downsample 5", fill=(160, 160, 175))
    if out:
        img.save(out)
    return img


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    if "--render" in sys.argv:
        render(sys.argv[sys.argv.index("--render") + 1]); print("wrote", sys.argv[sys.argv.index("--render") + 1])
