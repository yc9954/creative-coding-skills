# Orca (100r.co)
Orca is a grid where every letter is an operator that acts on its neighbours each frame. It does not
make sound itself: it sends MIDI, OSC or UDP to other apps (a DAW, Pd, TouchDesigner), so treat it as a
sequencer. `orca_grid.py` here is our own interpreter for a subset, so a patch can be checked and turned
into a .mid / .wav / picture without the app. The Orca app itself is untested in this repo.

```
..4C4......    C: clock, rate 4 mod 4 -> 0 1 2 3, one step every 4 frames
.D4.4TCEGA.    D4: bang every 4 frames; T: pick key (from C) of 4 values -> C E G A
..:03......    ':' channel 0, octave 3, note from T; fires when the bang lands next to it
...........
.3U8.......    U: Euclidean 3 of 8 -> bang
...:12C....    ':' channel 1, octave 2, C
```
`python3 orca_grid.py melody.orca --frames 64 --events --mid out.mid --wav out.wav --out roll.png`

Rules that decide whether a patch works:
- Uppercase operators run every frame; lowercase ones only when a `*` touches one of their four sides.
- Operators run row by row, left to right, from a snapshot taken at the start of the frame. A cell that
  an earlier operator used as an input or output is locked, so letters next to an operator are data.
- A `*` erases itself when its own turn comes, so a hand-placed bang on a cell before `:` in reading
  order is gone before `:` runs; operators that bang (D, U, F) lock the bang cell so it lasts the frame.
- Values are base 36 (0-9, a-z). Outputs of A, B, C, I, L, M, Z are uppercase when the cell east of the
  operator holds an uppercase letter.
- Notes: C D E F G A B, lowercase is sharp, H and I are A and B of the same octave, J upward continues one
  octave higher. Octave 3 C is MIDI 60. Velocity port default f (127 x 15/16 = 119), length default 1.
- Not in the interpreter: R (random), and the IO operators other than `:` (`%` mono, `!` CC, `?` pitch
  bend, `;` UDP, `=` OSC, `$` commands). Grids that use them are refused rather than run wrongly.
