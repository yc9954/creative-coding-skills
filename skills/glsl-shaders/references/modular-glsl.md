# Modular GLSL with #include (Lygia-style)

GLSL has no module system. Lygia (Patricio Gonzalez Vivo and contributors) is the best-known answer:
a shader library split into one function per file, pulled in with `#include "path"` and resolved by the
host (glslViewer, a bundler plugin, or a small resolver). This file describes its conventions as written in
its README.md and DESIGN.md, and how this skill applies them to its own code in `examples/modular/`.

## License first
Lygia is dual-licensed: the **Prosperity Public License 3.0.0** (non-commercial use; a commercial trial of 30
days) and a **Patron License** that allows commercial use; per the README, contributors and GitHub sponsors
are added to it automatically. Read `LICENSE.md` in the Lygia repo
before using it in client or company work. This repo copies **no Lygia code**: everything in
`examples/modular/lib/` is our own, written to the same layout so the workflow can be tested.

## The conventions (from Lygia's DESIGN.md)
- **One function per file**, file named like the function (`fbm.glsl` holds `fbm`). Several overloads
  of the same function may share the file.
- **Folders by topic**: `math/`, `space/`, `color/`, `generative/`, `sdf/`, `draw/`, `lighting/`, ...
  A folder-level file (`generative.glsl`) includes the whole folder.
- **Header comment** at the top of each file, YAML-like: `contributors`, `description`, `use`
  (call signature), `options` (the defines it reads), plus examples and license in Lygia itself.
- **Include guard named after the function**: `#ifndef FNC_FBM` / `#define FNC_FBM` ... `#endif`.
  Constants get their own guard each (`#ifndef PI` / `#define PI ...`).
- **Options are defines prefixed with the function name**, each with a default behind `#ifndef`
  (`FBM_OCTAVES`, `FBM_GAIN`). The user sets them **before** the `#include`; the first `#define` wins.
  An option can name a function (`FBM_NOISE_FNC(UV)`), which is how a caller swaps the noise inside fbm.
- **Relative includes** inside the library (`#include "../space/rotate2d.glsl"`), so the folder can live
  anywhere; user code includes it by its folder name (`#include "lygia/generative/fbm.glsl"`).
- **Argument order**: optional arguments last; otherwise sorted by size (textures first, then `mat4` ...
  `float`, `int`, `bool`). Overloads of one function share its file (`myFunc(vec2, vec2)` and `myFunc(vec2, float)`).
- **Multi-language**: mostly `.glsl` and `.hlsl` side by side, with `.wgsl`, `.cuh` and `.msl` growing; the
  header notes options a language doesn't support.

## Resolving includes
WebGL and headless-gl don't understand `#include`, so the source must be flattened before compiling.
`scripts/glsl-include.mjs` does that:
```bash
node scripts/glsl-include.mjs examples/modular/ink-rings.frag --out /tmp/ink.frag
node scripts/render.mjs /tmp/ink.frag --out ink.png --size 640x640 --time 2
node scripts/glsl-include.mjs scene.frag --out flat.frag -I . -D FBM_OCTAVES=3   # library at ./lygia, option override
```
- Lookup: relative to the including file, then each `-I` directory.
- `-D NAME=VALUE` is written as the first line, so it beats both the scene's and the library's defaults
  (that is why `ink-rings.frag` guards its own `#define FBM_OCTAVES 6` with `#ifndef`).
- Default: each file inlined once. `--no-dedupe` inlines every `#include`, so only the `FNC_` guards prevent
  duplicate functions; `--strip-guards` disables those guards (a negative control).
- Errors: missing file (with `file:line`), include cycle (with the chain). Exit 1.

Lygia's README names other ways: a local clone next to your shader plus any tool that resolves
`#include`, bundler plugins for vite, esbuild and webpack, and for cloud editors a script from lygia.xyz whose
`resolveLygia()` / `resolveLygiaAsync()` fetch the files over the network (paths like `lygia/v1.1/...` pin a
version). Only the local resolver above was run here.

## Writing a module (this repo's lib)
```glsl
/*
contributors: you
description: one line
use: <float> stroke(<float> d, <float> width[, <float> aa])
options:
    - STROKE_AA: default antialias width in the units of d (default 0.004)
*/
#ifndef STROKE_AA
#define STROKE_AA 0.004
#endif

#ifndef FNC_STROKE
#define FNC_STROKE
float stroke(float d, float width, float aa) {
    return 1.0 - smoothstep(0.5 * width - aa, 0.5 * width + aa, abs(d));
}
float stroke(float d, float width) { return stroke(d, width, STROKE_AA); }
#endif
```
Rules that keep a module portable (checked by `scripts/check_modular.sh`):
- Header first, then option defaults, then includes of what the function calls, then the guarded body.
- The guard name is `FNC_` + the file name in capitals (`circleSDF.glsl` -> `FNC_CIRCLESDF`).
- Each file must compile alone (with a stub `mainImage`) in GLSL ES 1.00 and 3.00, which catches a
  missing include of a helper it uses.
- Loops over an option (`for (int i = 0; i < FBM_OCTAVES; i++)`) need the option to be a constant
  expression for WebGL1.

## Gotchas
- An option set **after** the include is too late: the library's `#ifndef` already set the default, and
  redefining a macro with another value is a compile error.
- Comments around an `#include` are not parsed by `glsl-include.mjs`; keep each include on its own line.
- Without guards, a diamond (`fbm` and `ridge` both including `hash21`) defines a function twice:
  glslangValidator reports `'hash21' : function already has a body`.
- `#include <x>` (angle brackets) is left untouched for hosts with their own include handling.
