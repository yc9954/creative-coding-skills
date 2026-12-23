"""Ant foraging with pheromone trails: the binary bridge, then a 2D colony that draws its own trail network.

Part A, the binary bridge (Deneubourg et al.; Perna et al. 2012 review the rule): each ant picks the left
branch with P_L = (h + L)^a / ((h + L)^a + (h + R)^a), where L and R are the pheromone on each branch and
lays pheromone on the branch it used. With a = 2 the colony breaks the symmetry and commits to one branch;
with a = 1 the choice is proportional (a Polya urn) and the colony stays split near 50/50. A shorter branch
wins because its ants come back sooner, so its pheromone grows faster. A branch added later is ignored
unless the old trail evaporates.

Part B, the 2D colony: ants on a grid sense two pheromone fields with three sensors (left, ahead, right).
Searching ants follow the food pheromone and lay home pheromone; ants carrying food follow the home
pheromone and lay food pheromone. Both fields diffuse a little and evaporate. Deposits fade with the time
since the ant last left the nest or a food pile, so trails point the right way.

Run: python3 ant_foraging.py --out ant_foraging.png      (numpy + matplotlib, about 8 s)
"""
import argparse, math, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0 = time.time()
FAILS = []
def check(k, name, ok, msg):
    print(f"[{k:2d}] {'PASS' if ok else 'FAIL'} {name}: {msg}")
    if not ok:
        FAILS.append(k)

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="ant_foraging.png")
args = ap.parse_args()

# ============================================================== Part A: the binary bridge
def p_left(L, R, h=20.0, a=2.0):
    x, y = (h + L) ** a, (h + R) ** a
    return x / (x + y)

def bridge(rng, n_ants=1000, h=20.0, a=2.0, t_left=1, t_right=1, evap=0.0, open_left_at=0, steps=None, by_length=False):
    """Event-driven bridge. One ant leaves per tick; it lays one unit when it leaves and one when it gets back
    (t_left / t_right ticks later), so a short branch is reinforced sooner. by_length: the return deposit is
    10 / trip length instead of 1 (the Ant System rule, pheromone ~ 1 / tour length). Returns the share of the
    last half of departures that took the left branch, and the trace of choices."""
    L = R = 0.0
    pending = []                     # (arrival tick, branch)
    choices = []
    steps = steps or n_ants
    for t in range(steps):
        L *= 1 - evap; R *= 1 - evap
        while pending and pending[0][0] <= t:
            _, b = pending.pop(0)
            amt = 10.0 / (t_left if b == 0 else t_right) if by_length else 1.0
            if b == 0: L += amt
            else: R += amt
        if t < open_left_at:
            go_left = False
        else:
            go_left = rng.random() < p_left(L, R, h, a)
        if go_left:
            L += 1; pending.append((t + 2 * t_left, 0))
        else:
            R += 1; pending.append((t + 2 * t_right, 1))
        pending.sort()
        choices.append(go_left)
    choices = np.array(choices)
    return choices[len(choices) // 2:].mean(), choices

rng = np.random.default_rng(7)

# 1. Choice function: one half at equal pheromone, rising in L, a larger h makes small differences matter less.
eq = p_left(37, 37); r1 = p_left(30, 20, h=5); r2 = p_left(30, 20, h=100)
mono = np.all(np.diff([p_left(L, 20) for L in range(0, 100)]) > 0)
check(1, "choice function", abs(eq - .5) < 1e-12 and mono and r1 > r2 > .5,
      f"P = {eq:.3f} at equal pheromone, rising in L, 30 vs 20 gives {r1:.3f} with h = 5 and {r2:.3f} with h = 100")

# 2. Symmetric bridge: a = 2 commits to one branch, a = 1 stays split.
maj2 = np.array([max(s, 1 - s) for s in (bridge(rng, 600, a=2.0)[0] for _ in range(150))])
maj1 = np.array([max(s, 1 - s) for s in (bridge(rng, 600, a=1.0)[0] for _ in range(150))])
check(2, "nonlinear choice breaks the symmetry", maj2.mean() > 0.85 and maj1.mean() < 0.65,
      f"mean share of the busier branch (second half): a = 2 {maj2.mean():.3f}, a = 1 {maj1.mean():.3f} (150 colonies each)")

# 3. Unequal branches: the short one (left, 10 ticks each way vs 40) wins most colonies.
short = np.array([bridge(rng, 600, a=2.0, t_left=10, t_right=40)[0] for _ in range(150)])
won = np.mean(short > 0.5)
check(3, "the shorter branch wins", won > 0.8, f"short branch chosen by most ants in {won * 100:.0f}% of 150 colonies "
      f"(mean short share {short.mean():.3f})")

# 4. Short branch opened after the colony settled on the long one. Plain ants stay stuck (as real Lasius do);
# evaporation alone barely helps; evaporation plus deposits weighted by 1 / length (Ant System) switches.
late = {}
for key, kw in (("plain", {}), ("evap", dict(evap=0.02)), ("evap+length", dict(evap=0.02, by_length=True)),
                ("length", dict(by_length=True))):
    late[key] = np.mean([bridge(rng, 1600, a=2.0, t_left=10, t_right=40, open_left_at=400, **kw)[0] for _ in range(40)])
check(4, "a late shortcut needs evaporation and length-weighted deposits", late["plain"] < 0.1 and late["evap"] < 0.2
      and late["length"] < 0.1 and late["evap+length"] > 0.7,
      "short-branch share, 40 colonies each: " + ", ".join(f"{k} {v:.3f}" for k, v in late.items()))

# ============================================================== Part B: 2D colony
N = 160
NEST = np.array([80.0, 80.0]); NEST_R = 5.0
FOODS = np.array([[30.0, 40.0], [130.0, 60.0], [100.0, 135.0]]); FOOD_R = 6.0

def colony(seed, steps=2500, n_ants=500, sense=True, evap=0.012, diff=0.15, sensor_d=6.0, sensor_a=0.6,
           turn=0.45, wiggle=0.25, tau=120.0, food_amount=(2500, 6000, 6000), keep=(), thresh=0.02, sight=10.0):
    rng = np.random.default_rng(seed)
    home = np.zeros((N, N)); food = np.zeros((N, N))
    stock = np.array(food_amount, float)
    pos = NEST + rng.normal(0, 1, (n_ants, 2))
    hd = rng.uniform(0, 2 * np.pi, n_ants)
    carry = np.zeros(n_ants, bool)
    timer = np.zeros(n_ants)
    delivered = []; total = 0; taken = 0; snaps = {}; mass_err = 0.0; empty_at = {}
    for t in range(steps):
        if sense:
            def look(off):
                a = hd + off
                p = pos + sensor_d * np.stack([np.cos(a), np.sin(a)], 1)
                ix = np.clip(p[:, 0].astype(int), 0, N - 1); iy = np.clip(p[:, 1].astype(int), 0, N - 1)
                return np.where(carry, home[iy, ix], food[iy, ix])
            l, c, r = look(sensor_a), look(0.0), look(-sensor_a)
            felt = np.maximum(np.maximum(l, c), r) > thresh            # detection threshold (Perna et al.)
            go_l = felt & (l > c) & (l > r); go_r = felt & (r > c) & (r > l)
            hd = hd + turn * go_l - turn * go_r
        # goal in sight: carriers near the nest and searchers near a pile with food head straight for it
        goal = np.where(carry[:, None], NEST, pos)
        dn = np.hypot(*(pos - NEST).T); see = carry & (dn < NEST_R + sight)
        for k, f in enumerate(FOODS):
            near = (~carry) & (np.hypot(*(pos - f).T) < FOOD_R + sight) & (stock[k] > 0)
            goal[near] = f; see |= near
        if see.any():
            v = goal[see] - pos[see]; hd[see] = np.arctan2(v[:, 1], v[:, 0])
        hd = hd + rng.normal(0, wiggle, n_ants)
        pos = pos + np.stack([np.cos(hd), np.sin(hd)], 1)
        out_x = (pos[:, 0] < 1) | (pos[:, 0] > N - 2); out_y = (pos[:, 1] < 1) | (pos[:, 1] > N - 2)
        hd = np.where(out_x, np.pi - hd, hd); hd = np.where(out_y, -hd, hd)
        pos = np.clip(pos, 1, N - 2)
        timer += 1
        amt = np.exp(-timer / tau) * (timer < 4 * tau)             # lost ants stop marking
        ix = pos[:, 0].astype(int); iy = pos[:, 1].astype(int)
        before = home.sum() + food.sum()
        np.add.at(food, (iy[carry], ix[carry]), amt[carry])
        np.add.at(home, (iy[~carry], ix[~carry]), amt[~carry])
        deposit = amt.sum()
        for k, f in enumerate(FOODS):
            hit = (~carry) & (np.hypot(*(pos - f).T) < FOOD_R)
            n = int(min(hit.sum(), stock[k]))
            if n:
                idx = np.flatnonzero(hit)[:n]
                carry[idx] = True; hd[idx] += np.pi; timer[idx] = 0; stock[k] -= n; taken += n
                if stock[k] == 0: empty_at[k] = t
        at = carry & (np.hypot(*(pos - NEST).T) < NEST_R)
        if at.any():
            total += int(at.sum()); carry[at] = False; hd[at] += np.pi; timer[at] = 0
        timer[(~carry) & (np.hypot(*(pos - NEST).T) < NEST_R)] = 0
        delivered.append(total)
        new = []
        for F in (home, food):
            P = np.pad(F, 1, mode="edge")                   # zero-flux edges keep the mass
            blur = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4
            new.append(((1 - diff) * F + diff * blur) * (1 - evap))
        expect = (before + deposit) * (1 - evap)
        home, food = new
        mass_err = max(mass_err, abs(home.sum() + food.sum() - expect) / max(expect, 1e-9))
        if t in keep:
            snaps[t] = (home.copy(), food.copy(), pos.copy(), carry.copy())
    return dict(delivered=np.array(delivered), home=home, food=food, pos=pos, carry=carry, stock=stock,
                taken=taken, total=total, snaps=snaps, mass_err=mass_err, empty_at=empty_at)

STEPS = 2500
run = colony(3, STEPS, keep=(300, 900))
base = colony(3, STEPS, sense=False)
d = run["delivered"]

# 5. Food is conserved: taken from piles = delivered + carried right now.
check(5, "food bookkeeping", run["taken"] == run["total"] + run["carry"].sum() and run["stock"].sum() + run["taken"] == 14500,
      f"taken {run['taken']} = delivered {run['total']} + carried {int(run['carry'].sum())}, piles left {run['stock'].astype(int).tolist()}")

# 6. Pheromone fields: diffusion with zero-flux edges keeps mass, so each step's total is (old + deposits) x (1 - evap).
check(6, "pheromone mass balance", run["mass_err"] < 1e-9 and run["home"].min() >= 0 and run["food"].min() >= 0,
      f"worst relative error {run['mass_err']:.1e} over {STEPS} steps, fields non-negative")

# 7. The colony learns, then forgets: deliveries speed up once trails form, and the trail to a pile that runs
# out fades (no more carriers lay food pheromone on it) while the live trails stay.
r0, r1 = d[300], d[900] - d[600]
def mid_food(k):
    m = 0.5 * (NEST + FOODS[k]); ix, iy = int(m[0]), int(m[1])
    return run["food"][iy - 2:iy + 3, ix - 2:ix + 3].max()
dead = mid_food(0); live = min(mid_food(1), mid_food(2))
check(7, "trails form, and fade when the food runs out", r1 > 2 * r0 and 0 in run["empty_at"] and dead < 0.05 * live,
      f"{r0} deliveries in steps 0-300, {r1} in 600-900 ({r1 / max(r0, 1):.1f}x); pile 1 empty at step {run['empty_at'].get(0)}, "
      f"food pheromone midway to it {dead:.3g} vs {live:.3g} on the live trails")

# 8. Pheromone guidance beats a random walk with the same wiggle and the same pick-up rules.
check(8, "trails beat wandering", run["total"] > 3 * max(base["total"], 1),
      f"{run['total']} deliveries with sensing vs {base['total']} without ({run['total'] / max(base['total'], 1):.1f}x)")

# 9. Trails are thin: the busiest 3% of cells hold a large share of the food pheromone.
f = np.sort(run["food"].ravel())[::-1]
top = f[: int(0.03 * f.size)].sum() / f.sum()
check(9, "food pheromone concentrates into trails", top > 0.3, f"top 3% of cells hold {top * 100:.1f}% of the food pheromone")

# ============================================================== render
fig, axs = plt.subplots(2, 3, figsize=(15, 10), facecolor="#f4efe6")
for a in axs.ravel():
    a.set_facecolor("#fbf8f2")
def field_rgb(home, food):
    h = np.sqrt(home / (np.percentile(home, 99.5) + 1e-9)).clip(0, 1)
    f = np.sqrt(food / (np.percentile(food, 99.5) + 1e-9)).clip(0, 1)
    img = np.ones((N, N, 3)) * np.array([0.08, 0.07, 0.10])
    img += h[..., None] * np.array([0.15, 0.35, 0.75]) + f[..., None] * np.array([0.95, 0.55, 0.12])
    return img.clip(0, 1)
def scene(a, home, food, pos, carry, title):
    a.imshow(field_rgb(home, food), origin="lower", extent=(0, N, 0, N))
    a.scatter(pos[~carry, 0], pos[~carry, 1], s=1.5, c="#e8e8e8", lw=0)
    a.scatter(pos[carry, 0], pos[carry, 1], s=3, c="#ffd75e", lw=0)
    a.add_patch(plt.Circle(NEST, NEST_R, fill=False, ec="w", lw=1.2))
    for fpos in FOODS:
        a.add_patch(plt.Circle(fpos, FOOD_R, fill=False, ec="#7dd87d", lw=1.2))
    a.set_xticks([]); a.set_yticks([]); a.set_title(title, fontsize=10)
for a, t in ((axs[0, 0], 300), (axs[0, 1], 900)):
    hm, fd, p, c = run["snaps"][t]
    scene(a, hm, fd, p, c, f"step {t}: home pheromone blue, food pheromone orange")
scene(axs[0, 2], run["home"], run["food"], run["pos"], run["carry"], f"step {STEPS}: {run['total']} deliveries")

a = axs[1, 0]
a.plot(run["delivered"], color="#c0392b", label="pheromone sensing")
a.plot(base["delivered"], color="#7f8c8d", label="random walk")
a.set_xlabel("step"); a.set_ylabel("food delivered"); a.legend(fontsize=9); a.set_title("deliveries over time", fontsize=10)

a = axs[1, 1]
_, ch2 = bridge(np.random.default_rng(11), 600, a=2.0)
_, ch1 = bridge(np.random.default_rng(11), 600, a=1.0)
_, chs = bridge(np.random.default_rng(12), 600, a=2.0, t_left=10, t_right=40)
w = 40
for ch, lab, col in ((ch2, "symmetric, a = 2", "#2e5fa1"), (ch1, "symmetric, a = 1", "#7f8c8d"), (chs, "left 4x shorter, a = 2", "#c0392b")):
    a.plot(np.convolve(ch, np.ones(w) / w, mode="valid"), color=col, label=lab)
a.set_ylim(0, 1); a.set_xlabel("ant"); a.set_ylabel("share going left (40-ant window)")
a.legend(fontsize=9); a.set_title("binary bridge", fontsize=10)

a = axs[1, 2]
a.hist(maj2, bins=20, range=(0.5, 1), alpha=0.7, color="#2e5fa1", label="a = 2")
a.hist(maj1, bins=20, range=(0.5, 1), alpha=0.7, color="#7f8c8d", label="a = 1")
a.set_xlabel("share of the busier branch"); a.set_ylabel("colonies"); a.legend(fontsize=9)
a.set_title("150 colonies each: commitment needs a > 1", fontsize=10)
fig.tight_layout()
fig.savefig(args.out, dpi=80, facecolor=fig.get_facecolor())

img = plt.imread(args.out)[..., :3]
std = float(img.std() * 255)
check(10, "render is not blank", std > 15, f"{args.out}, pixel std {std:.1f}, {time.time() - T0:.1f} s")
sys.exit(1 if FAILS else 0)
