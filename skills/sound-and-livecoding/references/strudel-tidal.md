# Strudel (JS port of TidalCycles) and Tidal mini-notation

Packages checked: `@strudel/web` 1.4.0 (browser bundle), `@strudel/core` + `@strudel/mini` 1.3.0 (Node).
Time is measured in **cycles**; tempo is cycles per second (`setcps(0.5)`; 0.5 cps = one 4-beat bar at 120 BPM).
Every pattern is a function of time: `pattern.queryArc(begin, end)` returns "haps" (`whole.begin/end` as
Fractions, `value`), so the same pattern can drive sound *and* visuals.

## Mini-notation (every row verified by `examples/strudel_check.mjs`)
| Code | Onsets in cycle 0 (time:value) | Meaning |
|---|---|---|
| `"bd sd"` | 0:bd 1/2:sd | sequence divides the cycle |
| `"bd*2 sd"` | 0:bd 1/4:bd 1/2:sd | `*` speeds up a step |
| `"[bd bd] sd"` | 0:bd 1/4:bd 1/2:sd | `[]` sub-sequence in one step |
| `"bd . sd sd"` | 0:bd 1/2:sd 3/4:sd | `.` groups without brackets |
| `"<bd sd cp>"` | cycles 0,1,2: bd, sd, cp | `<>` one per cycle (alternation) |
| `"<c e g>*2"` | 0:c 1/2:e | alternation sped up steps through the list |
| `"bd ~ sd -"` | 0:bd 1/2:sd | `~` or `-` rest |
| `"[bd,hh] sd"` | 0:bd 0:hh 1/2:sd | `,` plays in parallel (chords: `"[c,e,g]"`) |
| `"bd!3 sd"` | 0, 1/4, 1/2: bd, 3/4: sd | `!` repeats a step |
| `"bd@3 sd"` / `"bd _ _ sd"` | 0:bd 3/4:sd | `@` / `_` lengthen a step |
| `"bd(3,8)"` | 0, 3/8, 3/4 | Euclidean rhythm (pulses, steps) |
| `"bd(3,8,2)"` | 0, 1/4, 5/8 | ... rotated by 2 steps |
| `"bd sd/2"` | cycle 0: bd, sd; cycle 1: bd | `/` slows a step (sd sounds every other cycle) |
| `"bd:3 sd"` | 0:bd (n=3) 1/2:sd | `:` sample number |
| `"0 .. 3"` | 0,1,2,3 at quarters | range |
| `"hh*16?"` | random subset, same every run | `?` drops 50 % (seeded by time, deterministic) |
| `"[bd\|sd\|cp]*8"` | random choice per step | `\|` random choice |

## Functions (core)
`s("bd sd")` / `sound`, `note("c3 e3")` (names or MIDI numbers), `n("0 2 4")`, `stack(a, b)` (layers),
`cat(a, b)` (one cycle each), `seq(a, b)` (inside one cycle), `.fast(2)`, `.slow(2)`, `.rev()`,
`.every(n, f)` / `.firstOf(n, f)`, `.sometimes(f)`, `.jux(rev)` (stereo), `.fmap(v => ...)` (map values),
signals `sine, saw, square, rand, perlin` with `.range(lo, hi)` and `.slow(n)` for continuous modulation:
`note("c e g").lpf(sine.range(400, 2000).slow(4))`. Effects are just value keys: `.lpf .hpf .room .delay
.gain .pan .speed .bank`. Scales (`.scale("C:minor")`) live in `@strudel/tonal`, not in core.

## Using Strudel in a page (`examples/strudel-groove.html`)
```html
<script src="https://unpkg.com/@strudel/web@1.4.0"></script>
<script>
  initStrudel({ prebake: () => samples('github:tidalcycles/dirt-samples') });
  button.onclick = () => s("bd*4, ~ sd, [~ hh]*4").play();   // click = autoplay permission
  stop.onclick = () => hush();
  // or evaluate REPL code from a textarea: evaluate('note("c a f e").jux(rev)')
</script>
```
- In `@strudel/web`, quotes don't matter (both are plain JS strings); to call pattern methods on a bare string use
  `m("1 2 3").slow(2)` or `evaluate()`. In the REPL (strudel.cc), "double quotes" are mini-notation.
- No samples are loaded by default; `samples(...)` fetches from the network. Synth names `sawtooth`, `square`,
  `triangle`, `sine` need no samples.
- In Node, call `miniAllStrings()` from `@strudel/mini` so strings passed to `s()`/`note()` are parsed as
  mini-notation (otherwise the raw string is the value).

## Pattern engine for your own sound/visuals
`examples/pattern-scheduler.js` queries any Strudel pattern ahead of the audio clock and calls your voice
function with exact times; `activeAt(cycle)` gives the haps sounding now for drawing. Verified: 4 cycles of the
groove -> 16 bd / 8 sd / 16 hh / 32 pluck / 6 bell events, rendered kicks within 0.36 ms of the grid.

## TidalCycles (Haskell) - pointers
Tidal runs in GHCi and sends OSC to **SuperDirt** inside SuperCollider (sclang port 57120); visuals can listen
to the same `/dirt/play` messages by forwarding them (SuperDirt can be told to send to extra addresses) or by
putting a small OSC proxy in between. Mini-notation is the same as above (`d1 $ sound "bd*2 [~ sd]"`).
Not installed or tested here.
