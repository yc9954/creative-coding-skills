#!/usr/bin/env python3
"""Physarum (slime mould) transport networks: Jeff Jones's multi-agent model on a trail map.

Each agent has a heading and three sensors (front-left, front, front-right) at sensor angle SA and
sensor offset SO.  Sensory stage: if F is strongest keep going; if FL (FR) is strongest turn left
(right) by the rotation angle RA; otherwise (F is weakest, or a tie) turn by +-RA at random.
Motor stage: step SS forward if the target cell holds no other agent, depositing `dep` on the trail
map; if it is occupied, don't move, don't deposit, pick a random heading.  Then the trail map is
diffused with a 3x3 mean filter (on a torus, so diffusion keeps the total) and decays by a factor.
Food sources are added to the trail map every step and drop to 1% while an agent sits on them.

Values in Jones's 'Programmable reconfiguration of Physarum machines' (arXiv:0901.4556): 2000 agents
on a 200 x 200 lattice, sensor angle 30 deg, rotation angle 45 deg, sensor offset 9 px, step 1 px,
deposit 5, 3x3 mean diffusion.  The ratio RA/SA sets how coarse the network gets (measured in the self-test).

Differences from the paper, on purpose:
- agents are updated together with a random priority (a shuffled order breaks ties for one target
  cell), not one after another, and a cell vacated in this step counts as occupied until the next;
- decay is multiplicative (trail *= 1 - decay); the paper says the map is "reduced by 0.01" a step.

python3 physarum.py --out physarum.png          (render: free network, network between food, curve)
python3 physarum.py --selftest                   (rule, bookkeeping and network checks)
"""
import argparse
import math
import numpy as np
from PIL import Image, ImageDraw


class Physarum:
    def __init__(self, n=200, agents=2000, sa=30.0, ra=45.0, so=9.0, ss=1.0, dep=5.0, decay=0.1,
                 seed=1, food=None, food_w=10.0, p_cd=0.0, blind=False):
        self.n, self.sa, self.ra = n, math.radians(sa), math.radians(ra)
        self.so, self.ss, self.dep, self.decay, self.p_cd = so, ss, dep, decay, p_cd
        self.rng = np.random.default_rng(seed)
        self.trail = np.zeros((n, n))
        cells = self.rng.choice(n * n, agents, replace=False)          # one agent per cell to start
        self.pos = np.stack([cells % n, cells // n], 1).astype(float) + 0.5
        self.head = self.rng.uniform(0, 2 * math.pi, agents)
        self.food = np.array(food if food is not None else [], dtype=int).reshape(-1, 2)
        self.food_w, self.blind = food_w, blind
        self.moves = self.fails = 0

    def cell(self, p):
        return np.floor(p).astype(int) % self.n

    def sense(self, angle):
        p = self.pos + self.so * np.stack([np.cos(angle), np.sin(angle)], 1)
        c = self.cell(p)
        return self.trail[c[:, 1], c[:, 0]]

    def turn(self, fl, f, fr, rnd):
        """Turn per agent in radians (positive = towards +angle, called 'right' here)."""
        t = np.zeros_like(f)
        straight = (f > fl) & (f > fr)
        left = (fl > f) & (fl > fr)
        right = (fr > f) & (fr > fl)
        other = ~(straight | left | right)
        t[left] = -self.ra
        t[right] = self.ra
        t[other] = np.where(rnd[other] < 0.5, -self.ra, self.ra)
        return t

    def occupancy(self):
        occ = np.zeros((self.n, self.n), int)
        c = self.cell(self.pos)
        np.add.at(occ, (c[:, 1], c[:, 0]), 1)
        return occ, c

    def step(self):
        h = self.head
        fl, f, fr = self.sense(h - self.sa), self.sense(h), self.sense(h + self.sa)
        if self.blind:                                  # control: same walk, sensors ignored
            fl = f = fr = np.zeros_like(f)
        self.head = (h + self.turn(fl, f, fr, self.rng.random(len(h)))) % (2 * math.pi)
        # motor stage: random priority, a target cell must hold no agent before the step
        occ, cur = self.occupancy()
        new = (self.pos + self.ss * np.stack([np.cos(self.head), np.sin(self.head)], 1)) % self.n
        tgt = self.cell(new)
        same = (tgt == cur).all(1)
        free = same | (occ[tgt[:, 1], tgt[:, 0]] == 0)
        order = self.rng.permutation(len(h))
        cand = order[free[order] & ~same[order]]
        ckey = tgt[cand, 1] * self.n + tgt[cand, 0]
        _, first = np.unique(ckey, return_index=True)                   # first in shuffled order wins
        ok = same.copy()
        ok[cand[first]] = True
        self.pos[ok] = new[ok]
        fail = ~ok
        self.head[fail] = self.rng.uniform(0, 2 * math.pi, fail.sum())
        if self.p_cd:
            cd = self.rng.random(len(h)) < self.p_cd
            self.head[cd] = self.rng.uniform(0, 2 * math.pi, cd.sum())
        c = self.cell(self.pos[ok])
        np.add.at(self.trail, (c[:, 1], c[:, 0]), self.dep)
        self.moves += int(ok.sum()); self.fails += int(fail.sum())
        # food: stimulus every step, 1% while an agent covers it
        if len(self.food):
            occ, _ = self.occupancy()
            covered = occ[self.food[:, 1], self.food[:, 0]] > 0
            self.trail[self.food[:, 1], self.food[:, 0]] += self.food_w * np.where(covered, 0.01, 1.0)
        self.trail = diffuse(self.trail) * (1 - self.decay)


def diffuse(t):
    s = np.zeros_like(t)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            s += np.roll(np.roll(t, dy, 0), dx, 1)
    return s / 9.0


def top_share(t, frac=0.1):
    v = np.sort(t.ravel())[::-1]
    return v[: int(len(v) * frac)].sum() / max(v.sum(), 1e-12)


def component(mask, seed):
    """Cells of `mask` 8-connected to `seed` (x, y), by repeated dilation on a torus."""
    reach = np.zeros_like(mask)
    reach[seed[1], seed[0]] = mask[seed[1], seed[0]]
    while True:
        grown = reach.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                grown |= np.roll(np.roll(reach, dy, 0), dx, 1)
        grown &= mask
        if (grown == reach).all():
            return reach
        reach = grown


def food_ring(n, k=5, r=0.32):
    return [(int(n / 2 + r * n * math.cos(2 * math.pi * i / k + 0.3)),
             int(n / 2 + r * n * math.sin(2 * math.pi * i / k + 0.3))) for i in range(k)]


def mst_length(pts):
    pts = np.array(pts, float); k = len(pts); used = [0]; total = 0.0
    while len(used) < k:
        best = min(((np.linalg.norm(pts[i] - pts[j]), j) for i in used for j in range(k) if j not in used))
        total += best[0]; used.append(best[1])
    return total


# ------------------------------------------------------------------ checks
def selftest():
    bad = 0

    def check(ok, msg):
        nonlocal bad
        print(('OK   ' if ok else 'FAIL ') + msg)
        bad += not ok

    # sensory rule on hand-made readings
    m = Physarum(n=20, agents=4, seed=0)
    fl = np.array([1, 5, 1, 2, 3.]); f = np.array([5, 1, 1, 1, 3.]); fr = np.array([1, 1, 5, 2, 3.])
    rnd = np.array([0.9, 0.9, 0.9, 0.2, 0.7])
    t = np.degrees(m.turn(fl, f, fr, rnd))
    check(list(t) == [0, -45, 45, -45, 45],
          'sensory rule: F strongest -> 0, FL -> -RA, FR -> +RA, F weakest or a tie -> random +-RA')

    # diffusion keeps the total on a torus; decay takes off exactly its factor
    r = np.random.default_rng(2).random((50, 50))
    check(abs(diffuse(r).sum() - r.sum()) < 1e-9 * r.sum(), '3x3 mean diffusion on a torus keeps the total trail')

    m = Physarum(n=200, agents=2000, seed=4)
    totals, ok_book, ok_occ = [], True, True
    for i in range(300):
        before, mv = m.trail.sum(), m.moves
        m.step()
        expect = (before + m.dep * (m.moves - mv)) * (1 - m.decay)
        ok_book &= abs(m.trail.sum() - expect) < 1e-7 * max(expect, 1)
        occ, _ = m.occupancy()
        ok_occ &= occ.max() <= 1
        totals.append(m.trail.sum())
    check(ok_book, f'every step: total = (previous + {m.dep:g} x successful moves) x (1 - decay), so failed moves deposit nothing')
    check(ok_occ, 'never two agents in one cell (300 steps, 2000 agents on 200 x 200)')
    eq = m.dep * 2000 * (1 - m.decay) / m.decay
    frac_fail = m.fails / (m.moves + m.fails)
    check(0.5 * eq < totals[-1] < 1.0 * eq,
          f'total trail settles below the all-move equilibrium dep x N x (1-d)/d = {eq:.0f}: {totals[-1]:.0f} ({frac_fail:.1%} of moves blocked)')

    # network formation: the same agents with their sensors ignored are the control
    def run(blind, steps=1000):
        q = Physarum(n=200, agents=2000, seed=7, blind=blind)
        for _ in range(steps): q.step()
        return q
    m, ctl = run(False), run(True)
    s1, s0 = top_share(m.trail), top_share(ctl.trail)
    check(s1 > 0.4 and s1 > 1.5 * s0, f'trail condenses into a network: top 10% of cells hold {s1:.0%} of the trail after 1000 steps, {s0:.0%} when the agents ignore their sensors')
    c = m.cell(m.pos); on = m.trail[c[:, 1], c[:, 0]]
    check(np.median(on) > np.percentile(m.trail, 90),
          f'agents ride the network: median trail under an agent {np.median(on):.1f} > 90th percentile of the map {np.percentile(m.trail, 90):.1f}')

    # RA/SA sets the mesh: count the holes of the network (background pieces of 20+ cells)
    def holes(t):
        bg = t < t.mean(); seen = np.zeros_like(bg); k = 0
        while True:
            idx = np.argwhere(bg & ~seen)
            if not len(idx): return k
            y, x = idx[0]; comp = component(bg, (x, y)); seen |= comp
            k += comp.sum() >= 20
    hs = []
    for sa, ra in [(45, 22.5), (30, 30), (22.5, 45)]:
        q = Physarum(n=200, agents=2000, sa=sa, ra=ra, seed=11)
        for _ in range(800): q.step()
        hs.append(holes(q.trail))
    check(hs[0] > hs[2], f'RA/SA sets the mesh: holes in the network after 800 steps at RA/SA 0.5, 1, 2 = {hs[0]}, {hs[1]}, {hs[2]} (a larger ratio gives a coarser network)')

    # food: one piece of network joins all sources; the same seed without food is the control.
    # Food cells get stimulus directly, so lying on the network is partly by construction; the check
    # is that a single connected piece runs through all five.
    n = 200; food = food_ring(n)
    def fed(f):
        q = Physarum(n=n, agents=800, seed=3, food=f)
        for _ in range(1500): q.step()
        mask = q.trail > 2 * q.trail.mean()
        comp = component(mask, food[0])
        return sum(bool(comp[y, x]) for x, y in food), sum(bool(mask[y, x]) for x, y in food), mask.mean()
    j_food, _, cov = fed(food)
    _, on_ctl, cov_ctl = fed(None)
    check(j_food == 5 and on_ctl < 5,
          f'with 5 food sources one connected piece of network (trail > 2x mean, {cov:.0%} of cells) runs through all 5; '
          f'without food the network passes {on_ctl} of those 5 points ({cov_ctl:.0%} of cells)')

    # determinism
    a = Physarum(n=80, agents=300, seed=9); b = Physarum(n=80, agents=300, seed=9)
    for _ in range(50): a.step(); b.step()
    check(np.array_equal(a.trail, b.trail) and np.array_equal(a.pos, b.pos), 'same seed, same run (trail and positions bit-identical)')
    print('physarum selftest:', 'all checks passed' if not bad else f'{bad} FAILED')
    return bad


# ------------------------------------------------------------------ render
PAL = np.array([[10, 12, 24], [40, 30, 90], [140, 60, 150], [235, 140, 90], [255, 240, 200]], float)


def shade(t, hi):
    v = np.clip(np.log1p(t) / np.log1p(hi), 0, 1) * (len(PAL) - 1)
    i = np.minimum(v.astype(int), len(PAL) - 2); w = (v - i)[..., None]
    return (PAL[i] * (1 - w) + PAL[i + 1] * w).astype(np.uint8)


def render(out, seed):
    n = 300
    free = Physarum(n=n, agents=6000, seed=seed)
    curve = []
    for i in range(1200):
        free.step()
        if i % 10 == 0: curve.append(top_share(free.trail))
    food = food_ring(n, k=6, r=0.34)
    fed = Physarum(n=n, agents=4500, seed=seed + 1, food=food, food_w=20.0)
    for _ in range(1800): fed.step()
    W, H = 1240, 700
    img = Image.new('RGB', (W, H), (246, 244, 238)); d = ImageDraw.Draw(img); ink = (40, 40, 40)
    for k, (m, title) in enumerate([(free, f'free network: {6000} agents, SA 30, RA 45, SO 9, 1200 steps'),
                                    (fed, f'6 food sources: 4500 agents, 1800 steps')]):
        im = Image.fromarray(shade(m.trail, np.percentile(m.trail, 99.5))).resize((560, 560), Image.LANCZOS)
        x0 = 20 + k * 600
        img.paste(im, (x0, 70)); d.text((x0, 50), title, fill=ink)
        if k == 1:
            for fx, fy in food:
                cx, cy = x0 + (fx + 0.5) * 560 / n, 70 + (fy + 0.5) * 560 / n
                d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], outline=(30, 200, 120), width=3)
    d.text((20, 14), 'Physarum transport network (Jones multi-agent model): sense, turn, step and deposit; diffuse 3x3; decay', fill=ink)
    # curve panel along the bottom
    x0, y0, w, h = 20, 645, 1160, 45
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=(180, 180, 180))
    pts = [(x0 + i * w / (len(curve) - 1), y0 + h - c * h) for i, c in enumerate(curve)]
    d.line(pts, fill=(140, 60, 150), width=2)
    d.text((x0 + w + 6, y0), f'{curve[-1]:.0%}', fill=ink)
    d.text((x0 + 4, y0 + 2), 'share of trail in the top 10% of cells, free network, steps 0-1200', fill=(110, 110, 110))
    img.save(out)
    print('wrote', out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='physarum.png')
    ap.add_argument('--seed', type=int, default=5)
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        raise SystemExit(selftest())
    render(a.out, a.seed)
