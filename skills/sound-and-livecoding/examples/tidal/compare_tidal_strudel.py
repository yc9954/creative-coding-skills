#!/usr/bin/env python3
"""Compares the same patterns queried in TidalCycles (tidal-core, Haskell) and Strudel (JavaScript port).

Input: two files of "name<TAB>onsets" lines (tidal-cases --dump, node cases.mjs). Checks:
  - every case not listed in KNOWN_DIFFERENT gives identical onsets in both engines
  - every case in KNOWN_DIFFERENT still differs (so a change in either engine shows up here)
  - the random cases keep roughly half the events in both engines
Draws both engines' onsets, case by case, to --png (differing cases in orange).
Usage: compare_tidal_strudel.py tidal.tsv strudel.tsv --png out.png
"""
import argparse, sys
from fractions import Fraction

# Measured 2026-12-16, tidal-core 1.10.2 vs @strudel/core + @strudel/mini 1.3.0:
KNOWN_DIFFERENT = {
    'euclid 5,8,2': 'third Euclid parameter: Tidal rotates left (as its docs say), Strudel 1.3.0 rotates right',
    'random ?': 'both deterministic in time, but Strudel does not reproduce Tidal\'s random stream',
    'degradeBy 0.5': 'same as ?',
    'choose |': 'same random stream difference',
}


def load(path):
    rows = {}
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if '\t' in line:
            name, ev = line.split('\t', 1)
            rows[name] = ev
    return rows


def parse(ev):
    out = []
    for tok in ev.split():
        t, v = tok.split(':', 1)
        out.append((Fraction(t), v))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tidal'); ap.add_argument('strudel'); ap.add_argument('--png', required=True)
    a = ap.parse_args()
    T, S = load(a.tidal), load(a.strudel)
    fails = 0

    def check(ok, msg):
        nonlocal fails
        print(('OK   ' if ok else 'FAIL ') + msg)
        fails += not ok
    check(list(T) == list(S) and len(T) >= 15, f'both engines answered the same {len(T)} cases')
    for name in T:
        same = T[name] == S.get(name)
        if name in KNOWN_DIFFERENT:
            check(not same, f'{name}: differs as recorded ({KNOWN_DIFFERENT[name]})')
        else:
            check(same, f'{name}: identical in Tidal and Strudel')
    for name in ('random ?', 'degradeBy 0.5'):
        for eng, rows in (('Tidal', T), ('Strudel', S)):
            n = len(rows[name].split())
            check(8 <= n <= 24, f'{name} in {eng}: kept {n} of 32 events')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names = list(T)
    fig, ax = plt.subplots(figsize=(11, 0.42 * len(names) + 1.2), dpi=110)
    for i, name in enumerate(names):
        y = len(names) - 1 - i
        diff = T[name] != S.get(name)
        for (t, v) in parse(T[name]):
            ax.add_patch(plt.Rectangle((float(t), y + 0.08), 0.06, 0.36, color='#2b6cb0'))
        for (t, v) in parse(S.get(name, '')):
            ax.add_patch(plt.Rectangle((float(t), y - 0.42), 0.06, 0.36, color='#dd6b20' if diff else '#38a169'))
        ax.text(-0.08, y, name, ha='right', va='center', fontsize=9)
    for c in range(1, 7):
        ax.axvline(c, color='#999', lw=0.6, ls=':')
    ax.set_xlim(0, 6.1); ax.set_ylim(-0.6, len(names) - 0.4)
    ax.set_yticks([]); ax.set_xlabel('cycles')
    ax.set_title('Same patterns in TidalCycles (tidal-core 1.10.2, blue) and Strudel 1.3.0 (green = identical, orange = differs)', fontsize=10)
    fig.subplots_adjust(left=0.16, right=0.99, top=0.93, bottom=0.08)
    fig.savefig(a.png); plt.close(fig)
    print(f'onset chart -> {a.png}')
    print('TIDAL/STRUDEL COMPARISON PASSED' if fails == 0 else f'{fails} COMPARISON CHECK(S) FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
