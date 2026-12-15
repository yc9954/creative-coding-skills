# Live-coding playgrounds: LiveCodeLab and Shelly

Both are browser playgrounds where the drawing updates **as you type**, with no Run button.
Neither can be run here (both sites are out of reach from the checker, and Shelly's source is
not public), so this skill ships two small languages of its own that follow their models and run
headlessly in Node: `examples/livecode-playgrounds/`.

| | LiveCodeLab | Shelly |
|---|---|---|
| What | 3D visuals + sound, for VJs, teaching, kids | Logo-style turtle drawing with challenges |
| Made by | Davide Della Casa, Guy John and others (MIT) | Adam Warski / SoftwareMill |
| Engine | three.js, CodeMirror, PEG.js grammar (`livelangv2`) | ANTLR grammar (antlr4ts), Monaco, Konva |
| Here | `lcl-lang.mjs` + `lcl-render.mjs` (own parser, own renderer) | `turtle-lang.mjs` + `turtle-render.mjs` (own syntax) |

## LiveCodeLab's language model (read from its grammar and interpreter)
- **Tabs make blocks.** A tab-indented block under a call belongs to that call.
- **Inlinable calls** (`move`, `rotate`, `scale`, `bigger`, `smaller`, `fill`, `stroke`, `noFill`,
  `noStroke`, and the shapes `box`, `ball`, `peg`, `rect`, `line`) can be chained on one line with
  `>>` or just a space: `rotate >> move 1, 0, 0 >> box`. The interpreter passes the chained part as a
  trailing function argument; the command pushes the matrix (or style), runs it, then pops. With no
  trailing block the change persists for the rest of the frame.
- **Argument rules** (from `matrix-commands.coffee`): one number repeats to x, y, z (`move 2` =
  `move 2, 2, 2`); two numbers leave z at 0 (scale: 1); no numbers fall back to the beat clock:
  `rotate` -> `beat/4*pi` on x and y, `move` -> `sin/cos(beat/2*pi)`, `scale` -> `0.5 + pulse()`.
- **Clock** (`time-keeper.coffee`): `beat()` counts beats at `bpm`; `pulse(f) = exp(-((beat*f mod 1)^0.3 - 0.5)^2 / 0.05)`;
  `wave(f) = sin(beat*f*pi)`; `time` is seconds.
- **Statements**: `name = expr`, `n times [with i]`, `if ... then ... else ...` or with blocks, lambdas
  `(a, b) -> expr`, lazy `<app>` (which becomes inlinable), lists and `list[i]`, `doOnce` (the editor
  rewrites it to `✓ doOnce` after it ran, so it never runs again).
- **Scope**: each block gets a child scope (prototype chain), so assignments inside a block stay local.

```text
bpm 100
fill gold
scale 0.8 + pulse() * 0.4 >> ball 1.6
12 times with i
	rotate 0.5, 0, i * pi / 6 + time * 0.4
		move 2.4, 0, 0
			fill 255, 90 + i * 12, 60 + i * 8
				rotate time * 2, i, 0 >> box 0.6
```

## Shelly's design (read from SoftwareMill's write-up)
- Expressions, named functions, loops, conditionals and recursion; `pen` / `fill` choose colours and patterns.
- The parse tree is translated into a separate runnable form, and the runner is **trampolined** so deep
  recursion and long loops do not overflow the browser's JS stack.
- Challenge mode (step-by-step tasks) and creative mode (share as image, code or a custom challenge).

The syntax in `turtle-lang.mjs` is this repo's own (Shelly's exact syntax was not available):
```text
def tree(len, depth)
  if depth == 0
    return
  end
  forward len
  left 22
  tree(len * 0.72, depth - 1)
  right 44
  tree(len * 0.72, depth - 1)
  left 22
  back len
end
pen brown
tree(60, 9)
```
Commands: `forward`, `back`, `left`, `right`, `penup`, `pendown`, `home`, `goto x, y`, `pen <colour>`,
`width n`, `fill <colour> ... end`, `repeat n ... end`, `if ... else ... end`, `let x = e`, `def f(a) ... end`,
`return e`, and `sin`/`cos` in degrees.

## Running as you type, safely
- Re-run the whole program on every edit; when an edit does not parse, keep drawing the **last version that ran**.
- Give every run a **step budget** so a half-typed `repeat 1000000000` stops instead of freezing the page
  (`BudgetExceeded` in `turtle-lang.mjs`).
- Trampoline the runner (each step returns a thunk to a driver loop) instead of recursing in JS. The
  self-test shows a directly recursive runner throwing `RangeError` at depth 100000 while the trampolined
  one finishes the same program.
- For a frame-driven language (LiveCodeLab), the program is a pure function of `time`: re-run it every frame,
  so edits and the beat clock share one code path.

## Commands
```bash
cd examples/livecode-playgrounds
node lcl-render.mjs --selftest                      # 22 checks
node lcl-render.mjs orbit-ring.lcl out.png          # 4 frames, 0.35 s apart
node turtle-render.mjs --selftest                   # 10 checks
node turtle-render.mjs garden.turtle out.png        # final drawing + 4 frames of typing it
```

## Gotchas
- Our renderer is a small software rasterizer: camera, primitive sizes and default colours are ours, not
  LiveCodeLab's three.js scene, so a real LiveCodeLab program will look similar but not identical.
- How a lazy lambda forwards a trailing block (`flash = <scale 0.5>` then `flash >> ball`) is our choice;
  LiveCodeLab's exact behaviour there was not checked.
- In a run-as-you-type editor a ReferenceError (calling a function before its `def` is finished) is normal:
  treat it like a syntax error and keep the last frame.

Untested: LiveCodeLab itself (site and its three.js renderer), its sound commands (`play`, sample patterns),
MIDI input and the autocoder; Shelly itself and its real syntax.
