#!/usr/bin/env python3
"""Evolutionary art: genetic algorithms and Karl Sims-style evolved expression images.

Genetic algorithm (The Nature of Code, ch. 9): keep a population of candidates with DNA, score each with a
fitness function, pick parents in proportion to fitness, make children by crossover (a random midpoint) and
mutation (each gene replaced with a small probability), repeat. The chapter's demo evolves the phrase
"to be or not to be" with 150 members and 1% mutation; 0% mutation stalls, 10% wanders, and scoring with an
exponential of the number of correct letters rewards small gains more strongly.

Evolved images (Karl Sims, "Artificial Evolution for Computer Graphics", SIGGRAPH 1991): the genotype is a
symbolic expression of the pixel coordinates X and Y, built from functions such as + - * / mod min max abs
sin cos atan, noise and colour conversions, with random scalars and colour vectors as leaves. Sims mutates
expressions by
  - replacing a node with a new random expression,
  - nudging a scalar or vector,
  - changing a function into another one,
  - wrapping a node as an argument of a new random function,
  - lifting an argument up to replace its parent,
  - copying a sub-expression from elsewhere in the same expression,
favouring simplifications slightly, with the rate per node scaled down for longer expressions. Two parents
mate by swapping a random sub-expression. A person is the fitness function: 20 to 40 images on screen, one or
two chosen to breed. Here an automatic score (colour spread plus a moderate amount of edges) stands in for the
person so the example can run headless; pass --favourite to breed from one you pick.

  python3 evolution.py --out evolution.png
  python3 evolution.py --evolve 15 --single best.png --size 600     # automatic selection, save the best
  python3 evolution.py --phrase "to be or not to be"                # the Nature of Code string GA
  python3 evolution.py --selftest                                   # 11 checks

Written from Karl Sims' SIGGRAPH 1991 paper (karlsims.com) and The Nature of Code ch. 9
(natureofcode.com); no code copied.
"""
import argparse
import math
import string
import sys

import numpy as np
from PIL import Image, ImageDraw

BG = (14, 15, 20)


# ---------------------------------------------------------------- string GA (Nature of Code)
ALPHABET = string.ascii_lowercase + " "


def ga_phrase(target, pop=150, mut=0.01, seed=0, max_gen=5000, exponential=False):
    """Return generations needed to hit target (or None)."""
    rng = np.random.default_rng(seed)
    L = len(target)
    tgt = np.array([ALPHABET.index(c) for c in target])
    P = rng.integers(0, len(ALPHABET), (pop, L))
    for gen in range(1, max_gen + 1):
        correct = (P == tgt).sum(1)
        if correct.max() == L:
            return gen
        fit = (2.0 ** correct) if exponential else correct / L
        fit = fit + 1e-12
        prob = fit / fit.sum()
        a = rng.choice(pop, pop, p=prob)  # relay-race / roulette selection
        b = rng.choice(pop, pop, p=prob)
        mid = rng.integers(0, L, pop)[:, None]
        cols = np.arange(L)[None, :]
        child = np.where(cols < mid, P[a], P[b])
        m = rng.random((pop, L)) < mut
        child[m] = rng.integers(0, len(ALPHABET), int(m.sum()))
        P = child
    return None


def roulette_counts(fit, draws, rng):
    prob = np.asarray(fit, float) / np.sum(fit)
    return np.bincount(rng.choice(len(fit), draws, p=prob), minlength=len(fit))


# ---------------------------------------------------------------- expression images (Sims)
ARITY = {"+": 2, "-": 2, "*": 2, "/": 2, "mod": 2, "min": 2, "max": 2, "abs": 1, "sin": 1, "cos": 1,
         "atan": 2, "noise": 1, "mix": 3, "hsv": 1, "bw": 1}
FUNCS = list(ARITY)


def value_noise(u, v, seed=7):
    rng = np.random.default_rng(seed)
    G = rng.random((64, 64))
    x, y = u * 4.0, v * 4.0
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    def g(i, j):
        return G[np.mod(j, 64), np.mod(i, 64)]
    a = g(xi, yi) * (1 - fx) + g(xi + 1, yi) * fx
    b = g(xi, yi + 1) * (1 - fx) + g(xi + 1, yi + 1) * fx
    return a * (1 - fy) + b * fy


def hsv_rgb(c):
    h = np.mod(c[..., 0], 1.0)
    s = np.clip(np.abs(c[..., 1]), 0, 1)
    v = np.clip(np.abs(c[..., 2]), 0, 1)
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], -1)


def evaluate(e, X, Y):
    op = e[0]
    if op == "X":
        return np.repeat(X[..., None], 3, -1)
    if op == "Y":
        return np.repeat(Y[..., None], 3, -1)
    if op == "c":
        return np.full(X.shape + (3,), e[1])
    if op == "v":
        return np.broadcast_to(np.array(e[1]), X.shape + (3,)).copy()
    a = [evaluate(s, X, Y) for s in e[1:]]
    with np.errstate(all="ignore"):
        if op == "+":
            r = a[0] + a[1]
        elif op == "-":
            r = a[0] - a[1]
        elif op == "*":
            r = a[0] * a[1]
        elif op == "/":
            r = a[0] / (np.abs(a[1]) + 0.1)
        elif op == "mod":
            r = np.mod(a[0], np.abs(a[1]) + 0.1)
        elif op == "min":
            r = np.minimum(a[0], a[1])
        elif op == "max":
            r = np.maximum(a[0], a[1])
        elif op == "abs":
            r = np.abs(a[0])
        elif op == "sin":
            r = np.sin(3 * a[0])
        elif op == "cos":
            r = np.cos(3 * a[0])
        elif op == "atan":
            r = np.arctan2(a[0], a[1])
        elif op == "noise":
            r = np.repeat(value_noise(a[0][..., 0], a[0][..., 1])[..., None], 3, -1) * 2 - 1
        elif op == "mix":
            t = np.clip(a[2], 0, 1)
            r = a[0] * (1 - t) + a[1] * t
        elif op == "hsv":
            r = hsv_rgb(a[0])
        elif op == "bw":
            r = np.repeat(a[0].mean(-1, keepdims=True), 3, -1)
    r = np.nan_to_num(r, nan=0.0, posinf=4.0, neginf=-4.0)
    return np.clip(r, -1e3, 1e3)


def random_expr(rng, depth=0, max_depth=5):
    if depth >= max_depth or (depth > 1 and rng.random() < 0.3):
        k = rng.random()
        if k < 0.35:
            return ("X",)
        if k < 0.7:
            return ("Y",)
        if k < 0.85:
            return ("c", round(float(rng.uniform(-1, 1)), 3))
        return ("v", tuple(round(float(x), 3) for x in rng.uniform(-1, 1, 3)))
    f = FUNCS[int(rng.integers(len(FUNCS)))]
    return (f,) + tuple(random_expr(rng, depth + 1, max_depth) for _ in range(ARITY[f]))


def size(e):
    return 1 + sum(size(s) for s in e[1:]) if e[0] in ARITY else 1


def nodes(e, path=()):
    yield path, e
    if e[0] in ARITY:
        for i, s in enumerate(e[1:]):
            yield from nodes(s, path + (i + 1,))


def get(e, path):
    for i in path:
        if e[0] not in ARITY or i > ARITY[e[0]]:
            raise IndexError("path runs into a leaf")  # an earlier mutation changed the tree
        e = e[i]
    return e


def put(e, path, new):
    if not path:
        return new
    i = path[0]
    return e[:i] + (put(e[i], path[1:], new),) + e[i + 1:]


def valid(e):
    if e[0] in ("X", "Y"):
        return len(e) == 1
    if e[0] == "c":
        return len(e) == 2 and isinstance(e[1], float)
    if e[0] == "v":
        return len(e) == 2 and len(e[1]) == 3
    return e[0] in ARITY and len(e) == ARITY[e[0]] + 1 and all(valid(s) for s in e[1:])


MUTATIONS = ("replace", "nudge", "change_function", "wrap", "lift", "copy")


def mutate_node(e, root, rng, kind):
    if kind == "replace":
        return random_expr(rng, 2, 4)
    if kind == "nudge":
        if e[0] == "c":
            return ("c", round(float(e[1] + rng.normal(0, 0.3)), 3))
        if e[0] == "v":
            return ("v", tuple(round(float(x + rng.normal(0, 0.3)), 3) for x in e[1]))
        return e
    if kind == "change_function":
        if e[0] in ARITY:
            same = [f for f in FUNCS if ARITY[f] == ARITY[e[0]] and f != e[0]]
            if same:
                return (same[int(rng.integers(len(same)))],) + e[1:]
        return e
    if kind == "wrap":
        f = FUNCS[int(rng.integers(len(FUNCS)))]
        args = [e] + [random_expr(rng, 3, 4) for _ in range(ARITY[f] - 1)]
        rng.shuffle(args)
        return (f,) + tuple(args)
    if kind == "lift":
        if e[0] in ARITY:
            return e[1 + int(rng.integers(ARITY[e[0]]))]
        return e
    if kind == "copy":
        all_nodes = [n for _, n in nodes(root)]
        return all_nodes[int(rng.integers(len(all_nodes)))]
    raise ValueError(kind)


# simplifying kinds (lift) a little more likely than growing ones (wrap), as Sims suggests
KIND_P = np.array([0.16, 0.2, 0.2, 0.12, 0.18, 0.14])


def mutate(e, rng, rate=2.0):
    """Visit every node; each mutates with probability rate / size, so longer expressions are not
    mutated more overall."""
    n = size(e)
    out = e
    for path, _ in list(nodes(e)):
        if rng.random() < rate / n:
            try:
                cur = get(out, path)
            except (IndexError, TypeError):
                continue
            kind = MUTATIONS[int(rng.choice(len(MUTATIONS), p=KIND_P))]
            out = put(out, path, mutate_node(cur, out, rng, kind))
    return out


def crossover(a, b, rng):
    pa = [p for p, _ in nodes(a)]
    pb = [n for _, n in nodes(b)]
    return put(a, pa[int(rng.integers(len(pa)))], pb[int(rng.integers(len(pb)))])


def to_str(e):
    if e[0] in ("X", "Y"):
        return e[0]
    if e[0] == "c":
        return repr(e[1])
    if e[0] == "v":
        return "#(" + " ".join(repr(x) for x in e[1]) + ")"
    return "(" + e[0] + " " + " ".join(to_str(s) for s in e[1:]) + ")"


def from_str(s):
    toks = s.replace("#(", " VEC ").replace("(", " ( ").replace(")", " ) ").split()
    pos = 0

    def parse():
        nonlocal pos
        t = toks[pos]
        pos += 1
        if t == "(":
            f = toks[pos]
            pos += 1
            args = []
            while toks[pos] != ")":
                args.append(parse())
            pos += 1
            return (f,) + tuple(args)
        if t == "VEC":
            vals = []
            while toks[pos] != ")":
                vals.append(float(toks[pos]))
                pos += 1
            pos += 1
            return ("v", tuple(vals))
        if t in ("X", "Y"):
            return (t,)
        return ("c", float(t))
    return parse()


def to_image(e, n):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    X, Y = x / n * 2 - 1, 1 - y / n * 2
    v = evaluate(e, X, Y)
    return np.clip(0.5 + 0.5 * np.tanh(0.7 * v), 0, 1)


def score(img):
    """Stand-in for a person: colourful, with a moderate share of edges, not flat and not noise."""
    spread = float(img.std(axis=(0, 1)).mean()) + 0.5 * float(np.std(img - img.mean(-1, keepdims=True)))
    g = np.abs(np.diff(img.mean(-1), axis=0)).mean() + np.abs(np.diff(img.mean(-1), axis=1)).mean()
    clipped = float(((img < 0.03) | (img > 0.97)).mean())  # flat, saturated areas read as harsh
    return spread * math.exp(-((g - 0.04) / 0.035) ** 2) * (1 - clipped) ** 2


def evolve(gens, pop=24, seed=0, n=48, keep=2):
    rng = np.random.default_rng(seed)
    P = [random_expr(rng) for _ in range(pop)]
    history = []
    for g in range(gens + 1):
        sc = [score(to_image(e, n)) for e in P]
        order = np.argsort(sc)[::-1]
        shown, seen = [], set()
        for i in order:  # nine best with different pictures
            key = to_image(P[i], 12).round(2).tobytes()
            if key not in seen:
                seen.add(key)
                shown.append(P[i])
            if len(shown) == 9:
                break
        history.append((float(sc[order[0]]), P[order[0]], shown))
        if g == gens:
            break
        parents = [P[i] for i in order[:keep]]  # one or two chosen to breed, as in Sims' interface
        nxt = list(parents)
        while len(nxt) < pop:
            if rng.random() < 0.3:
                c = crossover(parents[int(rng.integers(keep))], parents[int(rng.integers(keep))], rng)
            else:
                c = mutate(parents[int(rng.integers(keep))], rng)
            if size(c) <= 60:
                nxt.append(c)
        P = nxt
    return history


# ---------------------------------------------------------------- render
def grid(exprs, size_px, cell=None, gap=4):
    k = 3
    cell = cell or (size_px - gap * (k - 1)) // k
    im = Image.new("RGB", (size_px, size_px), BG)
    for i, e in enumerate(exprs[:9]):
        img = Image.fromarray((to_image(e, cell) * 255).astype(np.uint8))
        im.paste(img, ((i % k) * (cell + gap), (i // k) * (cell + gap)))
    return im


def render(out, seed=3, gens=10):
    W, H, P = 1000, 340, 230
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((20, 14), "Evolutionary art (Sims-style expressions)", fill=(200, 200, 210))
    hist = evolve(gens, seed=seed)
    p1 = grid(hist[0][2], P)
    p2 = grid(hist[-1][2], P)
    rng = np.random.default_rng(seed + 1)
    best = hist[-1][1]
    fam = [best] + [mutate(best, rng) for _ in range(8)]
    p3 = grid(fam, P)
    a, b = hist[-1][2][0], hist[0][2][0]
    kids = [a, b] + [crossover(a, b, rng) if i % 2 else crossover(b, a, rng) for i in range(7)]
    p4 = grid(kids, P)
    labels = ("generation 0: random expressions", f"generation {gens}: two parents per round",
              "the best and 8 mutants", "two parents, then 7 crossovers")
    for i, (p, s) in enumerate(zip((p1, p2, p3, p4), labels)):
        x = 20 + i * 245
        im.paste(p, (x, 40))
        dr.text((x, 284), s, fill=(200, 200, 210))
    im.save(out)
    return im


# ---------------------------------------------------------------- self-test
def selftest(tmp="/tmp"):
    res = []

    def check(name, ok, info):
        res.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}: {info}")

    target = "to be or not to be"
    # 1 converges with the chapter's settings; bigger populations need fewer generations
    g150 = [ga_phrase(target, 150, 0.01, s, 4000) for s in range(6)]
    g1000 = [ga_phrase(target, 1000, 0.01, s, 4000) for s in range(4)]
    ok = all(g is not None for g in g150 + g1000) and np.median(g1000) < np.median(g150)
    check("string GA finds the phrase; 1000 members need fewer generations than 150",
          ok, f"generations, population 150: {g150}; 1000: {g1000} (chapter: about 1089 and 71 in one run each)")

    # 2 mutation rate matters
    g0 = [ga_phrase(target, 150, 0.0, s, 1500) for s in range(6)]
    g10 = [ga_phrase(target, 150, 0.10, s, 1500) for s in range(6)]
    stall0 = sum(g is None for g in g0)
    stall10 = sum(g is None for g in g10)
    check("0% mutation stalls when a letter is missing; 10% keeps breaking what was found",
          stall0 >= 3 and stall10 >= 3, f"runs not done in 1500 generations: 0% {stall0}/6, 10% {stall10}/6 (1%: 0/6 above)")

    # 3 exponential fitness
    ge = [ga_phrase(target, 150, 0.01, s, 4000, exponential=True) for s in range(6)]
    check("scoring with 2^correct finds the phrase faster than the plain fraction",
          all(g is not None for g in ge) and np.median(ge) < 0.5 * np.median(g150),
          f"median generations {np.median(ge):.0f} vs {np.median(g150):.0f} (our measurement)")

    # 4 roulette selection is proportional to fitness
    rng = np.random.default_rng(1)
    fit = np.array([1, 2, 3, 4, 10], float)
    c = roulette_counts(fit, 200000, rng)
    exp = fit / fit.sum() * 200000
    chi2 = float(((c - exp) ** 2 / exp).sum())
    check("parents are picked in proportion to fitness", chi2 < 20, f"counts {c.tolist()} vs expected {np.round(exp).astype(int).tolist()}, chi-square {chi2:.1f} (4 df)")

    # 5 expressions: valid, finite, round-trip through text
    rng = np.random.default_rng(2)
    ok = True
    for _ in range(60):
        e = random_expr(rng)
        img = to_image(e, 32)
        e2 = from_str(to_str(e))
        ok &= valid(e) and np.isfinite(img).all() and img.min() >= 0 and img.max() <= 1 and e2 == e
    check("random expressions are valid, give finite colours and survive a trip through Lisp text", ok,
          "60 random expressions, e.g. " + to_str(random_expr(np.random.default_rng(5), max_depth=2))[:70])

    # 6 each mutation keeps the expression valid
    rng = np.random.default_rng(3)
    counts = {k: 0 for k in MUTATIONS}
    ok = True
    for t in range(1200):
        e = random_expr(rng)
        paths = [p for p, _ in nodes(e)]
        path = paths[int(rng.integers(len(paths)))]
        kind = MUTATIONS[t % len(MUTATIONS)]
        e2 = put(e, path, mutate_node(get(e, path), e, rng, kind))
        ok &= valid(e2) and np.isfinite(to_image(e2, 8)).all()
        counts[kind] += 1
    check("all six of Sims' mutation kinds keep expressions valid", ok, ", ".join(f"{k} {v}" for k, v in counts.items()))

    # 7 mutation rate scales with 1 / size: about the same number of changes for small and large
    rng = np.random.default_rng(4)
    small = [e for e in (random_expr(rng, max_depth=3) for _ in range(400)) if 4 <= size(e) <= 10][:100]
    large = [e for e in (random_expr(rng, max_depth=7) for _ in range(400)) if size(e) >= 30][:100]

    cs = np.mean([mutate_count(e, rng) for e in small])
    cl = np.mean([mutate_count(e, rng) for e in large])
    check("mutations per expression stay about the same for short and long expressions", 0.6 < cl / cs < 1.6,
          f"mean mutated nodes: {cs:.2f} (size 4-10) vs {cl:.2f} (size 30+)")

    # 8 a slight bias towards simpler expressions
    rng = np.random.default_rng(6)
    drift = []
    for _ in range(300):
        e = random_expr(rng, max_depth=5)
        drift.append(size(mutate(e, rng)) - size(e))
    check("mutation drifts slightly towards simpler expressions", -3 < np.mean(drift) < 0,
          f"mean size change {np.mean(drift):+.2f} nodes per mutation round (Sims: simplify a little more often)")

    # 9 crossover mixes both parents
    rng = np.random.default_rng(7)
    ok, mixed = True, 0
    for _ in range(200):
        a, b = random_expr(rng), random_expr(rng)
        c = crossover(a, b, rng)
        ok &= valid(c)
        sa = {to_str(n) for _, n in nodes(a)}
        sb = {to_str(n) for _, n in nodes(b)}
        sc = {to_str(n) for _, n in nodes(c)}
        mixed += bool(sc & (sb - sa)) and bool(sc & sa)
    check("subtree crossover gives valid children that carry parts of both parents", ok and mixed > 120,
          f"{mixed}/200 children contain sub-expressions found only in the second parent plus some of the first")

    # 10 automatic selection improves the score
    hist = evolve(8, seed=11, n=40)
    best = [h[0] for h in hist]
    check("with the two best kept each round, the best score never drops and rises overall",
          all(b2 >= b1 - 1e-12 for b1, b2 in zip(best, best[1:])) and best[-1] > best[0],
          "best score by generation " + ", ".join(f"{b:.3f}" for b in best))

    # 11 render
    a_ = render(f"{tmp}/ev_a.png", gens=4)
    b_ = render(f"{tmp}/ev_b.png", gens=4)
    A_, B_ = np.asarray(a_, float), np.asarray(b_, float)
    sd = float(A_.mean(-1).std())
    check("render is deterministic and not blank", np.array_equal(A_, B_) and sd > 10, f"stddev {sd:.1f}")

    n_ok = sum(res)
    print(f"{n_ok}/{len(res)} checks passed")
    return n_ok == len(res)


def mutate_count(e, rng, rate=2.0):
    """Number of nodes chosen for mutation in one pass (the decision step of mutate)."""
    n = size(e)
    return sum(1 for _ in nodes(e) if rng.random() < rate / n)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="evolution.png")
    ap.add_argument("--evolve", type=int, default=0, help="generations of automatic selection for --single")
    ap.add_argument("--single", help="write the best image here")
    ap.add_argument("--favourite", help="a Lisp expression to breed from instead of a random start")
    ap.add_argument("--size", type=int, default=600)
    ap.add_argument("--phrase", help="run the string GA on this phrase (lower case and spaces)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.phrase:
        g = ga_phrase(a.phrase, seed=a.seed)
        print(f"found after {g} generations" if g else "not found")
        return
    if a.single:
        if a.favourite:
            e = from_str(a.favourite)
            rng = np.random.default_rng(a.seed)
            kids = [e] + [mutate(e, rng) for _ in range(8)]
            grid(kids, a.size).save(a.single)
            print(f"wrote {a.single} (your expression and 8 mutants)")
            return
        hist = evolve(a.evolve, seed=a.seed)
        e = hist[-1][1]
        Image.fromarray((to_image(e, a.size) * 255).astype(np.uint8)).save(a.single)
        print(f"wrote {a.single}\n{to_str(e)}")
        return
    render(a.out)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
