# Sources (pages actually opened)

- awesome-creative-coding readme (local clone of github.com/terkelg/awesome-creative-coding, HEAD 9643124) — tool names, platforms and one-line descriptions in tools.md; Syphon description.
- https://github.com/mrRay/ISF_Spec — ISF 2.0: JSON header, INPUTS types, PASSES/PERSISTENT/FLOAT, IMPORTED, auto-declared uniforms and IMG_* functions.
- https://git.terata.org/eessppeelllloo/PatchGen/src/branch/main/PdFileFormat/PdFF.txt — Pd file format: record syntax, #N canvas, obj/msg/floatatom fields, connect fields and box numbering.
- https://github.com/sebpiq/pd-fileutils/blob/master/README.md — example patch text (`#X connect 0 0 1 0`).
- https://tidalcycles.org/docs/reference/mini_notation/ — Tidal mini-notation symbols and `d1 $ s "..." # param` syntax.
- https://chuck.cs.princeton.edu/doc/language/time.html — ChucK `dur`, `now`, `=> now`, SinOsc example.
- https://github.com/chaosprint/glicol — Glicol chains, `~` references, seq/sp, choose.
- https://sonic-pi.net/tutorial.html — live_loop, sample with rate:, sleep, with_fx.
- https://spout.zeal.co/ — Spout: Windows GPU frame sharing, supporting apps.
- https://docs.ndi.video/all/getting-started/what-is-ndi — NDI: real-time video/audio over IP, codecs.
- https://github.com/kousun12/eternal — what eternal is (programs as graphs, process art), example graphs and their node kinds, `yarn start/build/deploy`, the three core classes.
- https://raw.githubusercontent.com/kousun12/eternal/master/src/models/NodeBase.js — node schema (input/output/state), process hook, changed-only propagation, pull on connect, serialize.
- https://raw.githubusercontent.com/kousun12/eternal/master/src/models/Graph.js — nodes with positions, edges between named ports, JSON form (name, description, nodes, edges, meta.zoom), no cycle check.
- https://raw.githubusercontent.com/kousun12/eternal/master/LICENSE — MIT, Rob Cheung 2019.

Not re-checked here: the inlet/outlet table in scripts/pdpatch.py (written from Pd's documented
behaviour), Overtone, Orca and Sonic Pi sample names in examples/livecoding (written from memory
and each project's docs), commercial app feature lists, and the Klak/ofx addon names.

## Orca (2026-12-15)
- https://raw.githubusercontent.com/hundredrabbits/Orca/main/README.md -- operator list (A-Z, `*`, `#`,
  IO `: % ! ? ; = $`), lowercase operators act on bang, MIT licence.
- https://raw.githubusercontent.com/hundredrabbits/Orca/main/desktop/sources/scripts/core/orca.js -- frame
  loop: parse a snapshot row by row, release locks, run passive operators or ones next to `*`; base-36 values.
- .../core/operator.js -- listen/output/bang, port locking after an operator runs, move and explode,
  upper-case output when the east neighbour is uppercase.
- .../core/library.js -- ports and rules of each operator (D modulo, U bucket formula, T/P/G/Q/K/V/X/O/J/Y/Z,
  `:` velocity default f and length default 1).
- .../core/io/midi.js and .../core/transpose.js -- note letter + octave to MIDI number (octave*12 + note + 24),
  velocity v/16*127.
- https://raw.githubusercontent.com/hundredrabbits/Orca/main/LICENSE.md -- MIT, Hundredrabbits 2017.
The interpreter was written for this repo from these rules; no Orca code is copied.

## Csound (2026-12-15)
- https://csound.com/manual/opcodes/foscili/ — foscili arguments: carrier = kcps*xcar, modulator = kcps*xmod, kndx index, optional ifn/iphs.
- https://csound.com/manual/opcodes/seed/ — seed 0 uses the clock, a nonzero seed repeats the sequence; rand/randh/randi/rnd/birnd are not affected.
- https://csound.com/manual/opcodes/random/ — i/k/a-rate random between min and max.
- https://csound.com/manual/opcodes/schedule/ — schedule insnum, iwhen, idur, p4...; insnum must be greater than the calling instrument.
- https://csound.com/manual/invoke/cs-options-by-category/ — -o, -W, -d, -m, --omacro, --smacro (a stored copy of the Csound 7 manual; the installed csound is 6.18 and accepted every flag used).
- Ubuntu package csound 1:6.18.1 (installed with apt-get): `csound --version` reports 6.18; the csound-doc HTML manual files were not present on disk.


## ChucK (2026-12-15)
- https://chuck.stanford.edu/doc/language/time.html — `now`, durations (samp, ms, second), chucking a duration to `now` suspends the shred.
- https://chuck.stanford.edu/doc/language/spork.html — `spork ~ f()`, child shreds exit with their parent, sample-synchronous non-preemptive scheduling, `me.yield()`.
- https://chuck.stanford.edu/doc/program/options.html — `--silent` (no real-time audio, `now` still works; for rendering to file), `--srate:N`, `--halt` default.
- https://archive.flossmanuals.net/chuck/ch012_writing-to-disk.html — `dac => Gain g => WvOut w => blackhole;`, rec.ck, `--silent` for faster-than-real-time recording.
- https://www.cs.princeton.edu/~prc/ChucKU/Code/CanonicalReleaseChucKExamples/basic/rec.ck — `me.arg(0)` file name, `w.wavFilename`.
- Not from a page: `Math.srandom`, `Math.random2`, `Std.mtof`, `Std.atoi`, `me.args()`, `closeFile()` and the lost last sample of an ending shred were tried directly against the Ubuntu chuck 1.5.2.1 package (installed with apt-get); the stdlib page opened only lists class names.


## Pure Data (2026-12-15)
- https://msp.ucsd.edu/Pd_documentation/x3.htm — the Pd manual's chapter on running Pd: command-line flags (-nogui, -batch, -nosound, -noprefs, -stderr) and how messages are scheduled against DSP blocks.
- https://github.com/zepadovani/pd-python_NRT — an example of driving Pd in batch (non-realtime) mode from Python and recording to a file; read for the approach only, no code copied.
- Not from a page: inlet/outlet counts (loadbang, route with 1 and 2 selectors and the rest of pdpatch.py's table), the "connection failed" log line, comment numbering and block-start timing of delayed messages were seen directly with the Ubuntu puredata-core 0.54.1 package (installed with apt-get).

## Glicol (2026-12-16)
- https://github.com/chaosprint/glicol -- README: edits update the graph with an LCS diff, "previous music
  will continue" after an error, seq divides a bar by spaces with `_` rests, choose weights by repetition,
  glicol_synth runs on web/desktop/VST/Bela, MIT.
- glicol 0.13.5 crate source (cargo registry, local): Engine API (set_sr, set_bpm, set_seed,
  update_with_code, next_block returning an error code), the bar-line check before applying an update.
- glicol_synth 0.13.5 crate source (local): seq.rs (ratio on the step sample, speed input), choose.rs (one
  pick per block from dasp noise), sawsynth (pitch times 261.63, EnvPerc). LICENSE: MIT, Qichao Lan.
- dasp_signal 0.11.0 crate source (local): Noise, the 1-D integer hash (primes 15731, 789221, 1376312589),
  seed incremented per call. MIT OR Apache-2.0.


## OSCQuery (2026-12-17)
- https://github.com/Vidvox/OSCQueryProposal (README of the OSCQuery proposal): HTTP JSON namespace, attributes
  FULL_PATH / CONTENTS / TYPE / VALUE / RANGE (MIN, MAX, VALS) / ACCESS 0-3 / CLIPMODE / UNIT / DESCRIPTION / TAGS,
  type-tag to JSON mapping (`r` as "#RRGGBBAA"), HOST_INFO fields, status codes 204/400/404, websocket LISTEN /
  IGNORE / PATH_ADDED, zeroconf `_oscjson._tcp`. The page shows no licence; only ideas used, no code copied.
- python-osc (installed, local): `ThreadingOSCUDPServer` sends a handler's return value back as a reply;
  `r` arguments are packed 32-bit ints. websockets 17.4 from PyPI (BSD-3) for the streaming side.

## NodeBox (2026-12-17)
- https://nodebox-github-io.pages.dev/node/documentation/concepts/concepts (NodeBox 3 concepts): a "visual
  functional programming language"; implicit iteration, list matching that runs as many times as the longest
  list with shorter lists wrapping around (5 shapes with 3 colours, ten ellipses with lists of other lengths);
  the rendered node.
- https://nodebox.github.io/node/documentation/concepts/geometry (NodeBox 3 geometry): Geometry, Path, Contour,
  Point; wiggle scope points/contours/paths; connect; sort.
- https://nodebox.github.io/node/reference (NodeBox 3 node reference): node categories and one-line node
  descriptions used to pick the node set. Ideas only; nbnet.py is our own engine and copies no NodeBox code.

## Max .maxpat (2026-12-17)
- https://cycling74.com/forums/specification-for-maxpat-json-format — forum thread asking for a .maxpat spec; the
  reply says the format was reverse-engineered and points to py2max; no official spec is given.
- https://github.com/shakfu/py2max — README only (MIT, PyPI, Patcher/add/link/save API, object database of inlet and
  outlet counts, connection validation). Not installed or used; no code copied.
- https://raw.githubusercontent.com/williamjturkel/Max6/master/patch010.maxpat,
  https://raw.githubusercontent.com/williamjturkel/Max6/master/patch065.maxpat and
  https://raw.githubusercontent.com/williamjturkel/Max6/master/scaling-clipping-remapping.maxpat — patches saved by
  Max 6.0.8: the patcher keys, box and patchline shape, and the inlet/outlet counts in OBJECTS. Read and
  checked locally; not copied into the repo.

## cables.gl execution model (2026-12-17)
- https://cables.gl/docs/5_writing_ops/dev_creating_ports/dev_ports_trigger/dev_ports_trigger — inTrigger /
  inTriggerButton / outTrigger, onTriggered, trigger(), MainLoop firing its trigger every frame.
- https://cables.gl/docs/5_writing_ops/dev_creating_ports/dev_creating_ports — port types (trigger, value, string,
  boolean, array, object), onChange, onLinkChanged, get().
- https://cables.gl/docs/5_writing_ops/dev_callbacks/dev_callbacks — op.init (runs twice on load), op.onLoaded,
  op.onDelete, port.onLinkChanged.
- https://cables.gl/docs/5_writing_ops/dev_ops/dev_ops — op naming (Ops.Category.Name), Execute/Trigger port
  names, port constructors, onChange skipped when the linked value equals the current one, unlink restores the
  op-pane value, object/array unlink gives null.
- https://jsdoc.cables.gl/file/cables_dev/cables/src/core/core_port.js — core Port: set() equality check,
  changeAlways, array/texture ports always change, output ports push to links, trigger() walks links in order
  with a trigger stack, exceptions mark a port crashed or disable the downstream op, port type numbers.
  cables is MIT; cablescore.mjs is our own code written from these descriptions, nothing copied or loaded.

## Vuo event flow (2026-12-17)
- https://doc.vuo.org/2.0.0/manual/how-events-travel-through-a-node.xhtml — event-only vs data-and-event cables,
  walls, doors, port actions (Count's Increment/Decrement/Set Count), trigger ports never pass input events.
- https://doc.vuo.org/2.0.0/manual/how-events-travel-through-a-composition.xhtml — events move forward only, can't
  overtake, split and join (a node waits for all pieces of one event), one cable at most once per event, nodes
  run once per distinct event.
- https://doc.vuo.org/2.0.2/manual/how-data-travels-through-a-composition.xhtml — data travels with events; the
  only exceptions are drawers and published inputs.
- https://doc.vuo.org/2.0.0/manual/solving-problems-with-event-flow.xhtml — infinite feedback error and the fixes
  (Hold Value, Spin Off Event), deadlocked loops, Enqueue vs Drop event throttling.
  vuoflow.py is our own code written from these pages; no Vuo code used.

## TiXL pull evaluation (2026-12-17)
- https://help.tixl.app/getting-started/HowTixlWorks/ — the graph is a DAG evaluated starting from the output;
  a shared context carries resolution, playtime and camera; a multi-input evaluates all children of its first
  input, then the next; each output keeps its value and a dirty flag and clean outputs return the cache; at frame
  start animated values and live inputs mark everything downstream dirty; an output's update settings can be
  overridden to invalidate it every frame.
- https://github.com/tooll3/t3/wiki/dev.OperatorConventions — PascalCase, short, standard parameter names
  (Position, Rotate, Scale, Color, Seed, Phase), used for the example's op parameters.
  TiXL is MIT; pullgraph.py is our own code written from these pages; no TiXL code used.

## Isadora scene show (2026-12-17)
- https://support.troikatronix.com/support/solutions/articles/13000046020-how-to-run-multiple-scenes-simultaneously-using-the-activate-scene-actor
  — primary vs secondary scenes, Activate/Deactivate Scene inputs (trigger, mode relative/absolute, scene,
  transition above/additive, fade), primary can't be activated, re-activating doesn't reset, Deactivate doesn't
  check, an activated scene that becomes primary loses its status, Broadcaster/Listener send only on change,
  scene order advice (activated scenes first, then blackout and pre-show).
- https://community.troikatronix.com/post/51302 — link scaling needs min/max on both ends (0..1 onto 10..30),
  an integer 0..1 control gives only 0 or 1, Limit Value Scale actor.
- https://community.troikatronix.com/post/50141 — jumps use the scenes' own fade times; a Go trigger uses the
  crossfade times set.
- https://community.troikatronix.com/topic/3011/fade-times-with-jump-and-go-triggers/3 — read; only a bug
  report about jump fades and go triggers, nothing used.
  sceneshow.py is our own code written from these pages; no Isadora code exists to copy.

## vvvv spreads and loop regions (2026-12-17)
- https://thegraybook.vvvv.org/reference/language/loops.html — Repeat and ForEach, input/output splicers,
  accumulators, ForEach runs to the lowest slice count (20 and 15 give 15), Repeat ignores slice counts and
  reads modulo, no direct links out of a region, Index, Break (the breaking iteration completes), Keep has no
  influence on accumulators.
- https://thegraybook.vvvv.org/introduction/lo_6_regions.html — ForEach iterates collections at the same pace,
  Repeat cycles shorter lists.
- https://forum.vvvv.org/t/keep-0-in-foreach-throws-away-accumulator/14234 — Keep throwing away the accumulator
  was a bug; a vvvv dev: keep "will not interfere anymore with accumulators".
- https://forum.vvvv.org/t/how-to-count-within-loop/13015 — an immutable counter in a loop resets unless stored
  back (field or accumulator) or made mutable.
- https://vvvv.org/documentation/tutorial-spreads — beta spreads: 5 X with 2 Y, the third point takes Y slice 0;
  inputs that don't take spreads use the first slice.
- https://forum.vvvv.org/t/question-how-to-do-1-per-second-for-individual-slices/8728 — read; beta-era
  per-slice counting advice, nothing used.
  regions.py is our own code written from these pages; no vvvv code used.

## Spout-style frame sharing (2026-12-17)
- https://github.com/leadedge/spout2 — README: video frame sharing for Windows, texture sharing between
  DirectX/OpenGL apps, a CPU memory-share fallback, the SpoutSettings program; BSD-2-Clause.
- https://docsearch.algolia.com/mcp/docs/repo/leadedge/spout2 — indexed Spout2 docs: DX9 formats, DX11 native
  sharing, the SpoutLibrary C DLL.
- https://rust-digger.code-maven.com/src/spout_texture_share-0.1.0/SpoutGL/Spout.cpp — Spout's sender/receiver
  source, read for behaviour only: taken sender names get _1, _2; sender info holds width, height, share handle,
  format and a top-bit CPU flag; a receiver uses a set name or the active sender; a handle or name change
  re-initialises the receiver and raises IsUpdated(); frame counting with an access mutex; a closed sender
  releases the receiver, which keeps its name and waits.
  memshare.py is our own code and layout; no Spout code copied.

## KlakMath (2026-12-17)
- https://www.npmjs.com/package/jp.keijiro.klak.math — package page: CdsTween, ExpTween, Noise, XXHash, FromTo.
- jp.keijiro.klak.math 2.1.1 from the npm registry (`npm pack`, read locally, not committed): README,
  CHANGELOG, LICENSE (the Unlicense, public domain) and Runtime/CdsTween.cs, ExpTween.cs, Noise.cs, XXHash.cs,
  Rotation.cs, RandomExtensions.cs. klakmath.py is our Python port of the ideas.
- xxhash 4.1.0 from PyPI, used only to check our XXH32 implementation.

## Quartz Composer (2026-12-17)
- https://developer.apple.com/library/archive/documentation/GraphicsImaging/Conceptual/QuartzComposerUserGuide/qc_concepts/qc_concepts.html
  — consumers, processors, providers; rendering layer = execution order, lowest first; consumers pull; providers
  at most once per frame; macros like subroutines, consumers inside run first by layer; Interpolation patch.
- https://developer.apple.com/library/archive/documentation/GraphicsImaging/Conceptual/QuartzComposer_Patch_PlugIn_ProgGuide/plugin_1/plugin_1.html
  — execution modes (provider: when outputs needed, at most once per frame; processor: when outputs needed and
  inputs change; consumer: every frame) and time modes none / idle / time base.
- https://developer.apple.com/library/archive/documentation/GraphicsImaging/Conceptual/QuartzComposer_Patch_PlugIn_ProgGuide/WritingProcessorPatches/WritingProcessorPatches.html
  — processor examples that run only when their input changes (time mode none).
- https://developer.apple.com/library/archive/documentation/GraphicsImaging/Conceptual/QuartzComposerUserGuide/qc_glossary/qc_glossary.html
  — glossary entries for consumer, processor, provider, macro patch.
  qcflow.py is our own code; no Apple code used.

## Notch (2026-12-17)
- https://manual.notch.one/0.9.23/en/docs/javascript/anatomy-of-a-notch-js-script/ — Init (once), Update (every frame), OnKeyPress(key); inputs and outputs as globals declared on the JavaScript node.
- https://manual.notch.one/0.9.23/en/docs/javascript/reference/updatecontext — GlobalTime, Layer, LocalTime, Node, TimeDelta.
- https://manual.notch.one/0.9.23/en/docs/javascript/manipulating-the-scene-with-js/ — Document.FindLayer, layer.FindNode returning undefined; "Group.Property" names for SetFloat, bare names for envelopes; SetFloat persists, SetEnvelopeValue doesn't; globals not available in Initialize.
- https://manual.notch.one/0.9.23/en/docs/javascript/reference/node/setenvelopevalue/ — run-time only, still responds to keyframes and modifiers.
- https://manual.notch.one/1.0/en/docs/workflows/working-with-media-servers/exposed-parameters/ — exposable types, media server data overwrites the property, Unique IDs link compositions, CSV export columns, RFX licence, re-export after network edits, no audio from the server.
- https://manual.notch.one/2026.1/en/docs/reference/nodes/exposed-nodes/expose-to-block/ — Exposed Name, Group, Unique ID, Slider Min/Max, Read Only, DMX Offset, DMX 16 Bit, scope.
- https://manual.notch.one/1.0/en/docs/workflows/working-with-media-servers/blocks/ — a block has no playback of its own; RFX export plus Playback licence; 4 GB file limit; RFX plays up to 4K.
