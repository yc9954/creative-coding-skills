---
name: visual-programming-and-av-tools
description: Bridges creative code with node-based and performance tools. Writes ISF (Interactive Shader Format) shaders for VDMX, Resolume and other VJ apps and converts them to plain GLSL; generates and checks Pure Data patches from code; explains what Max/MSP/Jitter, Pure Data, vvvv, cables.gl, Notch, TiXL, ossia score, Isadora, Vuo, NodeBox and eternal are for and how to drive them with OSC/MIDI; writes Max .maxpat patches from code with inlet/outlet counts checked against real Max files, and runs a small subset offline; runs cables.gl-style patches in Node (trigger ports fire depth first in link order, value ports pass only changed values, MainLoop per frame) and shows how trigger order causes a one-frame lag; runs Vuo-style event flow in Python (split events join, walls and doors, data moves only with events, feedback loops refused unless a wall or Spin Off Event breaks them, Enqueue vs Drop throttling); runs TiXL-style pull evaluation in Python (outputs keep a value and a dirty flag, a frame invalidates only what changes by itself and everything downstream of it, a multi-input pulls its first child's whole subtree before the next, an expensive texture is computed once and reused, an output can be forced to update every frame, RenderTarget pulls its child at its own resolution); runs Notch-style show logic in Python (a JavaScript node's Init / Update / OnKeyPress with UpdateContext times, FindLayer / FindNode returning undefined, SetFloat that persists vs SetEnvelopeValue that applies only at run time on top of keyframes and modifiers, exposed parameters that a media server overwrites by Unique ID with linked IDs, Read Only, DMX offset and 16-bit channels, and the exposed-properties CSV); runs an Isadora-style scene show in Python (one primary scene plus any number of secondary scenes started by Activate Scene in relative or absolute mode, above or additive, with fades; Deactivate Scene that doesn't check its target; jumps that crossfade; Broadcaster/Listener that send only on change; links that map the sender's min..max onto the receiver's); runs vvvv-style spreads and loop regions in Python (beta node spreading to the longest spread, gamma ForEach to the shortest, Repeat reading spreads modulo, splicers, accumulators, Keep and Break, and the immutable-counter pitfall); shares frames between two processes Spout-style over shared memory (a names list where a taken name gets _1, an active sender, a frame counter, an access lock, a receiver that reconnects after a resize and waits for a closed sender to come back); ports Keijiro's KlakMath (Unity) helpers to Python (XXHash as a stateless random number generator keyed by index, critically damped spring and exponential tweens that hold up at any frame rate, 1D gradient noise, from-to rotation); runs Quartz Composer-style evaluation in Python (consumers every frame in rendering-layer order, processors only when pulled and an input or the time changed, providers at most once per frame, macros with their own layer order, Interpolation repeat modes); runs NodeBox-style networks from JSON (implicit iteration and list matching over grid, ellipse, colorize, wiggle, connect, sample nodes) to SVG/PNG; publishes a sketch's parameters over OSCQuery (HTTP JSON namespace + OSC + websocket streaming) so ossia score, VDMX or TouchDesigner can find them, and builds a control panel from any OSCQuery namespace; covers VJ and mapping apps (Resolume, VDMX, MadMapper, Millumin, Modul8, Smode, Veejay), a small runnable node-graph (dataflow) engine with JSON patches in the style of eternal, frame sharing with Syphon, Spout and NDI, and live-coding languages beyond SuperCollider (TidalCycles, Sonic Pi, ChucK, Csound, Glicol, Overtone, Orca with a headless grid interpreter). Use when the user mentions ISF, VJ, Notch, Notch Block, Notch JavaScript, SetEnvelopeValue, exposed parameters, Expose To Block, RFX, cables, cables.gl, trigger port, Vuo, event wall, event door, Hold Value, event throttling, TiXL, Tooll, pull evaluation, dirty flag, Isadora, Activate Scene, scene list, cue, Broadcaster, vvvv, vvvv gamma, VL, spread, slice, ForEach region, splicer, accumulator, Spout memoryshare, shared memory, frame sharing between processes, Klak, KlakMath, Keijiro, XXHash, critically damped spring, CdsTween, ExpTween, frame-rate independent smoothing, Quartz Composer, QC composition, consumer patch, processor patch, provider patch, rendering layer, NodeBox, list matching, visuals for a gig, Resolume, VDMX, Max patch, Pd patch, node-based, node graph, dataflow, eternal, Orca, Syphon, Spout, NDI, OSCQuery, OSC parameter discovery, live coding music, or Korean terms like 맥스, 퓨어데이터, VJ, 레졸룸, 노드 기반, 라이브 코딩, 공연 영상.
---

# Visual programming and AV tools

Use this skill when the output has to live inside a node-based or VJ tool, or when code has to talk to
one. TouchDesigner has its own skill (touchdesigner); GLSL technique is in glsl-shaders; Hydra, Strudel,
Tone.js and SuperCollider are in sound-and-livecoding; OSC/MIDI/DMX byte-level work is in
physical-computing; projector geometry is in projection-mapping.

## Quick start
```bash
cd scripts && npm install && cd ..        # headless-gl renderer for ISF previews
bash scripts/verify.sh                    # converts + renders every ISF, builds and checks the Pd patch
python3 scripts/isf.py info examples/isf/rays.fs           # read an ISF header
python3 scripts/isf.py convert examples/isf/rays.fs out.frag --set count=32 --set invert=true
node scripts/render.mjs out.frag --out out.png --size 1280x720 --time 2
```

## Workflow
1. **Find where the visuals will run** (a VJ app, a media server, Max, Pd, TouchDesigner, a browser) and
   pick the hand-off: a shader file (ISF), a live video feed (Syphon/Spout/NDI), or control data (OSC/MIDI).
2. **For VJ apps write ISF**: one generator or effect per file, every tweakable as an `INPUTS` entry with
   sensible `DEFAULT/MIN/MAX`, resolution-independent maths on `RENDERSIZE`, time from `TIME`.
   Preview it here with `isf.py convert` + `render.mjs` before sending it to the performer.
3. **For patchers send OSC**: decide an address map (`/scene`, `/plate/3/fill`), send state at a steady
   rate, and build the receiving patch. For Pd, generate the `.pd` with `scripts/pdpatch.py` and run
   `check()` on it, then run it without a GUI: `pd -nogui -batch -nosound -noprefs -stderr patch.pd`
   computes faster than real time; record with `[tabwrite~]` into a `[table]`, write it with
   `[soundfiler]` (`write -wave file.wav name`) and end with a `; pd quit` message
   (`scripts/check_pd.py` does this); for Max, the `.maxpat` is JSON (boxes + patchlines): generate it with `examples/maxpat/maxpatgen.py`,
   which fills inlet/outlet counts from a table read off real Max files and refuses impossible cords.
   For cables.gl, plan the patch on paper with `examples/cables_style/cablescore.mjs` first: it runs the
   same trigger/value rules in Node, so the order of the Sequence outputs can be checked before building it.
   To let the controller find your parameters instead of typing addresses, publish them over OSCQuery
   (`examples/oscquery/oscquery_host.py`): ossia score, VDMX's OSCQuery Browser, TouchDesigner's OSCQuery
   COMPs and Chataigne read the namespace and build controls from TYPE/RANGE/ACCESS.
4. **For live video between apps** use Syphon (Mac) or Spout (Windows) on one machine, NDI across machines
   (references/frame-sharing.md).
5. **For live-coded music** pick the language the performer knows; examples/livecoding has a starting
   snippet for each. For Orca, write the grid as a `.orca` text file and run it with
   `examples/livecoding/orca_grid.py` to see its notes before opening the app (examples/livecoding/orca.md).
   Csound renders offline with no audio device: `csound -d -m0 --omacro:SEED=7 -o out.wav piece.csd`;
   `examples/livecoding/csound/euclid_fm.csd` builds a whole piece at i-time (a conductor instrument loops
   over steps and calls `schedule`), so the score is one line. ChucK also runs without a sound card:
   `chuck --silent --srate:44100 polyrhythm.ck:out.wav:7` (`file.ck:arg:arg` passes arguments, read with
   `me.arg(i)`); `examples/livecoding/chuck/polyrhythm.ck` records `dac => WvOut w => blackhole`.
   Glicol code runs outside the browser through the `glicol` Rust crate:
   `examples/livecoding/glicol/run_glicol.sh out.png` builds `glicol-render` (needs cargo) and checks the scenes;
   `glicol-render out.f32 8 120 2026 scenes/piece.glicol` renders any .glicol file to raw stereo floats.

## Core patterns
- ISF generator skeleton: JSON header → `void main(){ vec2 uv = isf_FragNormCoord; ... gl_FragColor = ...; }`.
  `long` inputs are popups (`VALUES`/`LABELS`) and arrive as ints; `event` is a one-frame bool;
  `point2D` is in normalised 0..1 here, matching `isf_FragNormCoord`.
- ISF ⇄ ShaderToy mapping: `TIME↔iTime`, `RENDERSIZE↔iResolution.xy`, `gl_FragCoord.xy↔fragCoord`,
  `FRAMEINDEX↔iFrame`. `isf.py` does ISF → plain WebGL1 GLSL.
- Pd from code: `p = Patch(); a = p.obj(x, y, 'osc~ 220'); b = p.obj(x, y+30, 'dac~'); p.connect(a, 0, b, 0)`.
  Boxes are numbered in order of creation from 0; comments go last. `msg()` escapes `;` `,` `$` as Pd does.
- NodeBox-style network (`examples/nodebox_style/nbnet.py`, `poster.json`): every node is a plain function
  and every port is either a value port or a list port. A value port fed a list makes the node run once per
  element; with several lists it runs as many times as the longest one and shorter lists wrap (`i % len`), so
  5 shapes and 3 colours give red, green, blue, red, green. A list port (count, slice, shuffle, connect,
  combine) gets the whole list in one call. Results of the runs are flattened one level. Only nodes upstream of
  the rendered node run, each once per evaluation, so wire one `sample` of 5 hues into `hsb_color` and it runs 5
  times while the 256 ellipses cycle through them.
- Max patch from code (`examples/maxpat/maxpatgen.py`): `P = Patch(); osc = P.add('cycle~')`,
  `P.connect(osc, 0, dac, 0)`, `open('x.maxpat','w').write(P.to_json())`. The file is
  `{"patcher": {fileversion 1, appversion, rect, ..., "boxes": [{"box": {id "obj-N", maxclass, text,
  numinlets, numoutlets, outlettype, patching_rect}}], "lines": [{"patchline": {source [id, outlet],
  destination [id, inlet], hidden, disabled}}]}}`. Objects are `maxclass: "newobj"` with the object and
  its arguments in `text`; UI boxes (message, number, flonum, slider, ezdac~, comment) use their own maxclass.
  `check_maxpat()` reads any .maxpat and reports missing keys, bad ids, out-of-range ports, outlettype
  length != numoutlets, signal cords into control-only objects and counts that differ from the table.
- cables-style patch (`examples/cables_style/cablescore.mjs`, `ring_patch.json`): ops declare ports with
  `op.inTrigger('Execute')`, `op.outTrigger('Next')`, `op.inFloat('Value')`, `op.outNumber('Result')`,
  `op.inArray` / `op.outArray`; logic goes in `port.onChange` (values) and `port.onTriggered` (triggers);
  `out.set(v)` pushes to every linked input, `out.trigger()` runs every linked op. A frame is
  MainLoop → Sequence → (Clear, Timer, Repeat → Circle): Repeat sets its Index output and triggers Next
  once per item, so the value chain (index → angle → sin → x) is recomputed by push before each Circle
  draws. The patch saves to our own JSON (op name, id, typed values, links) and loads back to the same bytes.
- Vuo-style composition (`examples/vuo_style/vuoflow.py`): nodes declare inputs as pass, wall or door and
  outputs as data/event or trigger; `c.cable(src, out, dst, in, event_only=False)`; `c.schedule(t, trigger,
  port, value)` then `c.run()`. Sample and hold: Fire on Display Refresh (time) → Sine → Hold Value's walled
  Value input; Fire Periodically → Hold Value's Refresh → Is Greater + Select Output → two recorders. Each
  trigger has a throttle mode, `c.throttle[(node, port)] = 'enqueue' | 'drop'`.
- TiXL-style pull graph (`examples/tixl_style/pullgraph.py`): `g.add(Cls, name, **params)`,
  `g.connect(src, 'Out', dst, input)`, `g.evaluate('out', Context(time, res))` once per frame. An op's
  `update(ctx)` reads inputs with `self.pull(name, ctx)` (a list for a multi-input) and writes
  `self.outs['Out'].value`. `Op.animated = True` marks a time source; `op.set(param, v)` is a parameter edit
  and dirties only what is downstream; `out.mode = 'always'` is the update-mode override.
- vvvv (per The Gray Book's Loops page and the beta spreads tutorial): beta nodes run to the longest spread and
  wrap the shorter ones, but a gamma ForEach runs only as many times as the shortest spliced spread, so moving a
  patch from beta to gamma silently drops slices (24 positions with 3 colours: 24 circles in beta, 3 in a
  ForEach); use Repeat with the longest count to get beta's behaviour back. Keep only filters what goes into
  output splicers, never accumulators, and the iteration that sets Break still lands. A record (immutable)
  changed inside a loop starts from the old value every iteration unless it goes back out through an
  accumulator (or into a field, or the type is made mutable): the forum's "THE pitfall of immutable objects".
- Notch (per the Notch manual): `SetFloat("Transform.Position X", v)` writes the stored project value and survives a
  save, while `SetEnvelopeValue("Position X", v)` is a run-time value that is never saved; mixing up the two name
  forms is the usual first error. Data from the media server completely overwrites an exposed property, so a script
  writing to an exposed property loses; expose a separate value and combine it in the graph. Properties that share a
  Unique ID across compositions move together (useful for one master fader, surprising after a copy-paste: Notch
  asks whether to make pasted exposed properties unique). Globals from the JavaScript node are not there in Init.
  Exposed parameters need an RFX licence and new ones reach a running block only after re-export and reload; a
  block file can't exceed 4 GB; audio can't come in from the media server.
- Isadora (per TroikaTronix's Activate Scene article and forum answers): a scene you start with Activate Scene
  runs until a Deactivate Scene turns it off, and Deactivate doesn't check its target, so a relative number that
  is off by one leaves the scene running for the rest of the show. Jumping to an active secondary makes it the
  primary scene and it then stops when you leave it; that is why background scenes go first in the Scene List,
  ahead of a blackout and a pre-show scene, where a Go can't reach them. Scaling only works when both ends of a
  link have a range: a 0..1 control sent as an integer arrives as 0 or 1 whatever the receiver's range. A
  Broadcaster stays silent when its value repeats, so re-entering a scene with the same value sends nothing;
  feed it from a Trigger Value fired by an Enter Scene Trigger if a fresh value is needed.
- TiXL (per its "How TiXL works" help page): the graph is pulled from the output, so an op nothing pulls
  never runs, and a static branch (a noise texture, a loaded image) is computed once and handed back from
  cache until a parameter on it or above it changes. Only time, animation and live inputs (OSC, MIDI,
  sensors) dirty things by themselves each frame; an op whose source TiXL can't see changing (a file
  that changes on disk, a custom sensor) needs its output set to update every frame, or it shows a stale
  value. The cache is keyed on the output only, not on the context: the same op pulled under two different
  resolutions in one frame returns whichever was computed first. In pullgraph.py, 10 frames of the demo run
  Noise once and Time 10 times; evaluating everything each frame gives the same pixels at 4x the noise work.
- Notch-style show logic (`examples/notch_style/notchscript.py`): `Document()`, `Layer(name, start)`,
  `Node(name, {'Group.Prop': v})` with `keys` and `modifiers`; a script class with `Init(doc, g)`,
  `Update(doc, g, ctx)` and `OnKeyPress(doc, g, key)` runs in `ScriptNode(doc, layer, script, inputs).frame(t, dt)`;
  `ExposedNode(dmx_offset).expose(node, field, name, group, uid, lo, hi, read_only, dmx16)`, then `host_set(uid, v)`,
  `apply_dmx(universe)` and `export_csv()`. Write the real script in Notch's JS with the same calls.
- Isadora-style show (`examples/isadora_style/sceneshow.py`): `s = Show()`, `Scene(s, name, fade_in, fade_out)`
  in Scene List order (numbered from 1), actors built as `Cls(scene, **inputs)` and joined with
  `link(a, out, b, in)`. `s.start(n)`, `s.at(t, lambda: s.jump(n))`, `s.step()` per frame, `s.stage()` for the
  composited image. An Enter Scene Trigger → Activate Scene (absolute 1, additive, fade 1) in the pre-show scene
  starts a background scene that stays on through every later jump.
- vvvv-style regions (`examples/vvvv_style/regions.py`): `spread_node(fn, *inputs)` is a beta node;
  `foreach({'x': xs, ...}, body, direct=..., acc=...)` and `repeat(count, body, splice=..., ...)` are gamma
  regions. `body(i, slices, direct, acc)` returns `{'out': {...}, 'acc': {...}, 'keep': bool, 'brk': bool}`;
  the result has `.splicers`, `.accumulators`, `.broke`, `.iterations`.
- Spout-style frame sharing (`examples/frame_sharing/memshare.py`, stdlib `multiprocessing.shared_memory` +
  a file lock): `Sender(ns, name, w, h)` registers the name (a taken one comes back as `name_1`), `send(rgba)`
  writes under the lock and bumps the frame counter, `resize(w, h)` makes a new buffer (new handle), `close()`
  removes the name and hands "active" to the next sender. `Receiver(ns, name='')` follows that name or the active
  sender; `receive()` returns `(status, frame)` with status `updated` / `new` (plus `missed`) / `old` / `none`.
- KlakMath-style helpers (`examples/klak_style/klakmath.py`, a port of the public-domain Unity package):
  `Hash(seed).float(i, lo, hi)`, `.in_disk(i)`, `.on_sphere(i)`, `.in_sphere(i)` give the same value for the same
  index every frame, so particle i needs no stored random state; `cds_step((x, v), target, speed, dt)` and
  `exp_step(x, target, speed, dt)` smooth a value toward a moving target; `noise1(p, seed)`; `from_to(v1, v2)`.
- Quartz Composer-style composition (`examples/quartz_style/qcflow.py`): `c = Composition()`; patches are
  `Cls(c, name, layer, **inputs)` with `mode` 'provider' / 'processor' / 'consumer' and `uses_time`;
  `connect(src, out, dst, in)`; `c.render(t)` runs one frame. `Macro(c, name, layer).inner` is a nested
  composition. Each patch counts `runs`, and `c.log` lists the consumers in the order they ran.
- OSC into Pd: `[netreceive -u -b 9000] → [oscparse] → [list trim] → [route freq amp]`
  (`examples/pd_osc_synth.py`).
- OSCQuery host (`examples/oscquery/oscquery_host.py`): `GET /` returns the namespace as JSON (every node has
  `FULL_PATH`; containers have `CONTENTS` and no `TYPE`; methods have `TYPE` plus optional `VALUE`, `RANGE`
  `[{MIN, MAX}]` or `[{VALS: [...]}]`, `ACCESS` 0/1/2/3, `CLIPMODE` none/low/high/both, `UNIT`, `DESCRIPTION`,
  `TAGS`), each as an array with one entry per type-tag letter. `GET /path?VALUE` returns only that attribute,
  `GET /?HOST_INFO` gives `NAME`, `EXTENSIONS`, `OSC_PORT`/`OSC_TRANSPORT` and `WS_PORT`. Values are written
  with plain OSC to `OSC_PORT`; a websocket client sends `{"COMMAND": "LISTEN", "DATA": "/sketch/twist"}` and
  gets each change as a binary OSC frame; the host sends `PATH_ADDED` when a node appears. Run it for a real
  controller with `--serve` (binds 0.0.0.0 and prints the ports).
- Node graph in code (eternal-style, `examples/dataflow/`): nodes declare `inputs` / `outputs` / `state`,
  edges join `node.out` to `node.in` (one edge per input, cycles refused), an input change recomputes
  the node and pushes only outputs whose value changed; `start()` evaluates once in topological order;
  the patch is JSON (`name, description, nodes[id,type,title,x,y,state], edges[from,out,to,in]`).
  Run one offline: `python3 examples/dataflow/run_patch.py examples/dataflow/av_patch.json --out p.png --wav p.wav`.
- Orca grid, headless: `python3 examples/livecoding/orca_grid.py melody.orca --frames 64 --events --mid m.mid`.
  Each frame runs operators row by row from a snapshot; uppercase every frame, lowercase only next to a
  `*`; ports of an operator that ran are locked, so neighbouring letters act as data. `D4` under-left of
  `:` gives a note every 4 frames, `C` + `T` steps through a list of notes, `U` gives Euclidean rhythms.
- Csound: `foscili(amp, kcps, car, mod, ndx)` sounds at kcps*car with sidebands kcps*(car +/- k*mod) of
  amplitude amp*|J_k(ndx)|; `seed N` (N != 0) fixes `random`; `--omacro:NAME=VAL` / `--smacro:NAME=VAL`
  set orchestra / score macros from the command line, and `#ifdef` in the score picks a test section.
  `prints` lines in the log are an easy way to check generated events against the audio.
- Glicol: `name: node args >> node args` chains, `~name` chains are references used as inputs, `o:` is heard.
  An edit (or `update_with_code` in Rust) is diffed into the running graph but only applied at the next bar
  line (240/bpm s), so live edits stay in time and switch without a click; code that fails to parse is
  refused and the old graph keeps playing. `seq` splits a bar by spaces (`_` rests) and sends a pitch ratio
  2^((midi-60)/12) on the step's sample, which `sawsynth`/`squsynth` multiply by 261.63 Hz. `choose`
  picks a new item every 128-sample block (repeat an item to weight it); `set_seed` makes it repeatable.
- ChucK: each `spork ~ f()` is a shred with its own clock; `step => now` suspends it until then, and the
  VM interleaves shreds sample-exactly, so two loops of 0.4 s and 0.3 s stay a 3-against-4 polyrhythm with
  no shared clock. `Math.srandom(seed)` fixes `Math.random2`; `<<< "NOTE", (now/samp)$int >>>` prints the
  exact sample of each event. Children end when the parent shred ends, so the parent waits for the piece.

## Gotchas
- ISF JSON must be strict JSON; one trailing comma and the host refuses the file.
- Image/audio inputs and multi-pass ISF need a real host; the converter refuses them instead of guessing.
- Spout-style receiving (as in Spout's IsUpdated): after the sender resizes or a new sender appears, `receive()`
  gives no frame until the app has read `is_updated()` and re-sized its own image; a receiver with no name
  follows the active sender and jumps to another sender when that one closes, while a named receiver waits for
  its name to come back. Read the buffer under the same lock the sender writes under, or a fast sender tears
  frames (the self-test stamps every pixel's alpha with the frame id and counts mixed frames).
- Smoothing per frame with `x += (target - x) * k` changes speed with the frame rate (0.62 at 30 fps vs 1.00 at
  240 fps after 0.2 s with k 0.15); use `lerp(target, x, exp(-speed * dt))` (identical at both) or the
  critically damped spring, which also keeps its velocity when the target jumps. KlakMath's 1D noise takes
  `int(p)` (towards zero) with `frac(p)` (from floor), so the cell on (-1, 0) repeats the one on (0, 1): keep the
  input positive (add an offset) if that matters.
- Quartz Composer (per Apple's user guide and custom patch guide): a consumer's rendering layer number is its
  execution order, so a Clear with a higher layer than a Sprite wipes it every frame (the self-test gets 0 red
  pixels). Processors and providers only run when a consumer pulls them: a patch feeding a disabled consumer, or
  nothing, never executes. A processor with no time input re-runs only when an input changes; a provider read by
  several consumers still runs once per frame.
- Pd wires refer to box numbers, so inserting a box in the middle renumbers everything after it; generate
  patches from code instead of hand-editing numbers. Comments (`#X text`) take a number too.
- Pd (seen in 0.54.1): `[loadbang]` has no inlet; `[route a]` has 2 inlets but `[route a b]` has only 1;
  a refused wire only prints `a o b i (x->y) connection failed` and the patch still loads, so grep for it.
  A message scheduled with `[delay]` takes effect at the start of the 64-sample block that holds its time.
  In `-batch` mode `[writesf~]` (which writes from a disk thread) once gave an empty file on a busy
  machine; `[tabwrite~]` + `[soundfiler] write` is synchronous.
- Hosts differ in GLSL versions and extensions; keep ISF code GLSL ES 1.00-compatible (no `texture()`,
  no `in/out`) unless the target host documents more.
- Orca: a hand-placed `*` erases itself when its turn comes, so put it after the operator it should
  trigger in reading order (below it); D/U/F bangs are locked and last the whole frame. H and I as notes
  are A and B of the same octave, not of the next.
- ChucK: UGens declared inside a shred leave the graph when the shred ends, before the sample it just set
  is computed, so a shred whose last act is `x => imp.next` is never heard; advance `1::samp => now` first.
- OSCQuery: VALUE, RANGE and the rest are arrays even for one number (`{"VALUE": [0.25]}`); a `f` written
  over OSC comes back as float32 (0.3 reads 0.30000001192092896), so compare with a tolerance. `r` is
  `"#RRGGBBAA"` in JSON but one packed 32-bit int in python-osc. The spec gives both 204 and 400 for an
  unsupported attribute; this host answers 400, and 204 for `?VALUE` on a node that can't be read. Browsers and
  urllib drop `#fragment` before sending. Newer python-osc sends a handler's return value back as a reply, so a
  default handler must return None. UDP writes are handled on separate threads, so two quick writes to the
  same address can land in either order.
- NodeBox-style list matching: an empty list on a value port means zero runs and an empty output, not one run
  with a default; feed a single value instead. `wiggle` with scope `points` breaks a 64-point ellipse into a
  fuzzy blob at offsets well under its radius; use scope `contours` or `paths` to move shapes without
  distorting them. Wiggle here is seeded per call from the seed plus the shape's first point, so the same
  network draws the same picture.
- .maxpat has no published spec (a Cycling '74 forum thread asking for one got none), so take
  numinlets/numoutlets/outlettype from files Max saved: Max 6.0.8 saves `scale` with 6 inlets, `cycle~` with
  2, `number` with outlets `["int", "bang"]`, `message` with `[""]`. A box whose counts don't match what the
  object has may lose cords when Max opens it.
- cables (per core_port.js): a value port ignores a set to the same value (`!==`), so an op that must react
  to every set needs `changeAlways`; array and object ports fire on every set, even with the same array, so
  mutating an array in place and setting it again still updates. A trigger output runs its links in the order
  they were made, depth first; relinking moves a link to the end and changes the order. A value a trigger op
  writes is only seen by ops triggered after it: here, Timer placed after the draw on the Sequence makes every
  frame show the previous frame's time. An exception in a triggered op disables that op for good (the others
  run on); in onChange it marks the port crashed and later sets are ignored. Removing a link from a value input
  restores the value typed in the op pane; from an array/object input it sets null.
- Vuo (per its manual): data only moves when an event crosses the cable, so a value computed behind a wall
  (Hold Value's Value) stays put until something sends an event on (Refresh). A node fed one event through two
  paths waits for both and runs once; fed by two different triggers it runs once per event. A loop an event
  could go round is refused as infinite feedback; put a walled port or Spin Off Event in it (Spin Off starts a
  new event, the old one stops). A slow chain behind an Enqueue trigger falls further behind every frame (here
  60 Hz with 25 ms of work is 517 ms late after 1 s); Drop keeps it live by skipping fires. Comparisons on
  computed values bite: sin(pi) is 1.2e-16, so Is Greater than 0 routes t = 1 s to the positive branch.
- Syphon/Spout share GPU textures on one machine only; NDI goes over the network and adds codec latency.

## Where to look next
- references/isf.md, references/tools.md, references/frame-sharing.md, references/sources.md
- examples/isf/ (plasma, rays, truchet), examples/pd_osc_synth.py, examples/oscquery/oscquery_host.py, examples/maxpat/maxpatgen.py, examples/cables_style/ (cablescore.mjs, ring_patch.json), examples/vuo_style/vuoflow.py, examples/tixl_style/pullgraph.py, examples/isadora_style/sceneshow.py, examples/notch_style/notchscript.py, examples/vvvv_style/regions.py, examples/frame_sharing/memshare.py, examples/klak_style/klakmath.py, examples/quartz_style/qcflow.py, examples/nodebox_style/ (nbnet.py, poster.json), examples/livecoding/ (orca_grid.py, melody.orca, csound/euclid_fm.csd + check_csound.py, chuck/polyrhythm.ck + check_chuck.py, glicol/ renderer + scenes + check_glicol.py),
  examples/dataflow/ (graph.py engine, nodes.py, av_patch.json, run_patch.py)

## Verification status
Verified headlessly by `scripts/verify.sh`:
- 3 ISF generators: header parsed, converted with `isf.py`, validated with glslangValidator (GLSL ES 1.00),
  rendered with headless-gl under xvfb at 640x400, checked non-blank; `--set` overrides change the image;
  an ISF with an image input and one with two passes are refused.
- Pd patch generator: the OSC→sine patch has 14 boxes and 14 wires with no structural problems; a
  deliberately broken copy (wire to a missing box, wire to dac~ inlet 2) is caught; diagram PNG checked.
- Pure Data 0.54.1 (Ubuntu puredata-core, added 2026-12-15): `check_pd.py` wires every outlet and inlet of the
  12 objects in pdpatch.py's table and Pd refuses exactly the first missing port (this found two wrong rows,
  loadbang and route with 2 selectors, now fixed). The generated OSC synth, fed /freq and /amp from an added
  oscformat chain and recorded with tabwrite~ in batch mode: first sound in the 64-sample block of the 100 ms
  message, 220.000 Hz then 440.000 Hz at amplitude 0.2998/0.2992 (0.3 times the lop~ gain, computed), glide
  midpoint 331 Hz, silent after /amp 0; a second run is sample-identical. A real UDP run: OSC packets sent from
  Python to port 9000 print FREQ 330, AMP 0.25, FREQ 523.25. `gallery/.../pd_osc_synth_run.png`.
- eternal-style dataflow patch (clock -> arp -> scale -> synth, clock -> rule 90 CA + LFO -> canvas):
  rule 90 rows match Pascal's triangle mod 2, notes match the arp/scale worked by hand, the first note's
  pitch from an FFT of the rendered audio is 220.0 Hz (A3), re-setting a value runs only that node, an
  unchanged output is not pushed, JSON save -> load -> run gives identical output, bad ports / cycles /
  a second edge into one input / unknown types are refused, editing the rule changes the picture.
- Orca grid interpreter (added 2026-12-15; rules read from the Orca desktop source, MIT): 42 self-test
  checks on single operators (A B L M C D F E e T X V O I Z #, port locking, upper-case output, U against
  Bjorklund for 4 rhythms, 6 note letters to MIDI). `melody.orca` over 64 frames gives exactly C E G A
  every 4 frames and E(3,8) on channel 1 as computed without the interpreter; the .mid round-trips through
  our own reader; WAV has sound; controls: lowercase `d` gives no melody notes, T length 3 never plays A.
- Csound 6.18 (Ubuntu package, added 2026-12-15): `check_csound.py` renders `tone.csd` (pitches 220.00, 330.00,
  440.00 Hz) and `euclid_fm.csd`. FM test tone (kcps 100, car 5, mod 1, index 2): amplitudes at 200..800 Hz match
  0.3*|J_k(2)| within 0.0002; index 0 leaves the 600 Hz sideband 122 dB down. The piece prints 20 notes on exactly
  the E(5,16) steps, all in A major pentatonic; 20 onsets found in the audio within 4.5 ms of them (the pattern
  rotated one step matches 0); 20/20 have a spectral peak at the printed pitch; SEED=7 twice is byte-identical,
  SEED=8 keeps the rhythm and changes the pitches. Spectrogram: `gallery/visual-programming-and-av-tools/csound_euclid_fm.png`.
- ChucK 1.5.2.1 (Ubuntu package, added 2026-12-15): `check_chuck.py` runs `polyrhythm.ck` with `--silent`. Test
  tone 440.000 Hz at amplitude 0.5000; two click shreds give non-zero samples at exactly 1000, 1500, 2000, 3000,
  4000 with 1.0 at 3000 (both shreds on one sample); control without the 1-sample hold loses 4000 and half of
  3000. The piece prints 21 notes at exactly k*17640 and k*13230 samples, all C major pentatonic; each voice's
  band has one onset per note 27 to 50 samples after it (2 ms attack), the half-step-shifted grid matches 0;
  21/21 pitch peaks; seed 7 twice is byte-identical, seed 8 keeps the rhythm. `gallery/.../chuck_polyrhythm.png`.

- Glicol 0.13.5 (the `glicol` crate from crates.io, MIT, added 2026-12-16): `examples/livecoding/glicol/` builds a
  small renderer on the engine (no audio device) and `check_glicol.py` measures it: `sin 440 >> mul 0.5` is
  440.00 Hz at 0.5000; `lpf 400.0 1.0` cuts a 220 Hz saw's 10th harmonic by 32 dB and the fundamental by 1.5 dB.
  An edit handed over at 0.70 s keeps 440 Hz until the 2.0 s bar line and switches at 1.9999 s with no bigger
  sample step than anywhere else (no click); a typo (`mull`) returns error 1 and the old sound plays on, as the
  README says. `seq 60 _ 67 _ 72 _ _ 64` onsets within 4 ms of 0, 1/4, 1/2, 7/8 of the bar at 261.6/392.0/523.3/
  329.6 Hz. `choose` draws once per 128-sample block from a hashed counter; a 10-line model of that predicts
  16/16 notes for two seeds (and why seed 2026 plays ten C4s in a row). The skill's `glicol.glicol` snippet:
  440 Hz, envelope 0.200..0.800 at 1 Hz. Spectrogram: `gallery/visual-programming-and-av-tools/glicol_piece.png`.

- OSCQuery (2026-12-17), 20 checks in `oscquery_host.py --selftest`, run against its own HTTP, UDP and websocket
  servers: HOST_INFO ports equal the bound ones and the path is ignored; `GET /` has FULL_PATH equal to the address
  at every level (11 methods) and `GET /sketch/twist` equals that subtree; `?VALUE`/`?RANGE` return one attribute;
  status 404 missing, 400 unknown or unsupported attribute, 204 `?VALUE` on write-only, ACCESS 0 and containers,
  a raw `#fragment` dropped (200); JSON types follow the tags (`r` "#E0603AFF", `T` false, `ff` two numbers,
  `i` 9). Over UDP: 0.3 lands as 0.30000001192092896; CLIPMODE both clips 2.5 to 1.0 and 100 to 24, none keeps
  1.7 over MAX 1; `ff` clips per element ((3.0, -0.5) to (1.0, -0.5)); VALS rejects 7 and "blob"; read-only and
  wrongly typed writes are ignored; `r` 0x20C8A0FF reads "#20C8A0FF"; a TYPE `N` bang counts 2 sends. With
  `websockets` 17.4: LISTEN gives exactly 1 binary OSC frame for one change (none for another address or a
  repeat), IGNORE stops it, adding a node sends PATH_ADDED, and a binary OSC frame sent over the socket is
  applied and clipped. The client builds 12 widgets of 8 kinds (slider, dropdown, toggle, swatch, XY pad,
  button, readout, label) from TYPE/RANGE/ACCESS alone; 6 runs gave the same PNG:
  `gallery/visual-programming-and-av-tools/oscquery_panel.png`.
- NodeBox-style network (2026-12-17), 15 checks in `nbnet.py --selftest`: 3x3 and 10x10 grids into ellipse
  run 9 and 100 times; 5 shapes x 3 colours give red, green, blue, red, green with colorize run 5 times and
  hsb_color 3 times, and a node the rendered node doesn't need is never run; 10 ellipses fed 10/9/5/2/1 sizes
  always run 10 times with sizes wrapping; count gets the 100-path list once and returns [100]; slice; a shared
  upstream grid runs once; an empty list gives 0 runs; wiggle scopes points/contours/paths behave as described
  and the same seed repeats; unknown node, unknown port and a cycle are refused. The poster network makes 257
  paths (256 dots + 1 line), the SVG has 257 `<path>` elements, and two renders match. Four separate runs gave
  the same PNG (md5 4b89dad2...). Render: `gallery/visual-programming-and-av-tools/nodebox_style_poster.png`.
- Max .maxpat (2026-12-17), 10 checks in `maxpatgen.py --selftest`: the demo writes one top-level
  `patcher` with fileversion 1, 14 boxes and 14 patchlines and every patcher key the sample files carry;
  `check_maxpat` finds nothing wrong in it; the layout has no overlapping boxes and every cord runs downward;
  an unknown object, a missing outlet, a missing inlet and a signal into `number` are refused; a broken copy
  (signal cord into a slider, flonum without outlettype, cycle~ saved with 3 inlets) gives exactly those 4
  problems; read back from JSON and run, the left channel is 220.000 Hz (MIDI 57) and the right 329.601 Hz
  (MIDI 64, 329.628 expected; FFT estimate), the slider at 64 through `scale 0 127 0. 1.` gives 0.5039 and
  replaces the `*~ 0.2` argument, untouched it stays 0.2; the same patch writes the same bytes twice. With
  `--samples DIR` it also reads real .maxpat files: three Max 6.0.8 patches from williamjturkel/Max6 (not
  committed) had 114 boxes of tabled objects, all counts matching, and no structural problems. Three
  renders gave the same PNG. Render: `gallery/visual-programming-and-av-tools/maxpat_patch.png`.
- cables-style engine (2026-12-17), 13 checks in `cablescore.mjs --selftest`, rules taken from the cables docs and
  the core_port.js jsdoc: a fan-out A, B with A → C logs A, C, B (depth first, link order); after unlinking and
  relinking A it logs B, A, C; trigger stack depth 2; the same number set twice fires onChange once, with
  changeAlways 3 times in total, the same array twice fires twice; undefined is stored as null; a linked
  Multiply gives 24 and after unlinking falls back to the typed 5 (10); an unlinked array input is null; a
  throwing op is disabled after one exception and the op after it still logs both frames; onChange throwing on
  13 keeps 13 and ignores 14; trigger → value links are refused. Timer last on the Sequence: frame 4 is
  byte-identical to the timer-first patch's frame 3 (one frame lag). Frame 0 lights all 24 computed circle
  centres and leaves the ring centre dark. Saved JSON (15 ops) loads and renders the same bytes, and
  `ring_patch.json` from the repo renders the same PNG as the built patch (`cmp` in verify.sh).
  Render (frames 0, 10, 20, 30): `gallery/visual-programming-and-av-tools/cables_style_ring.png`.
- Vuo-style event flow (2026-12-17), 10 checks in `vuoflow.py --selftest`, rules from four Vuo manual pages: one
  event split into two Sines and joined at Add runs Add 3 times for 3 events with both new values; two events
  into Hold Value's walled Value run it twice and send nothing (the input behind it stays empty), Refresh sends
  9.0; an event-only cable leaves Count stepping by its own 1 and the recorder keeping 5; Count port actions
  give 1, 2, 3, 2, 10, 11; Select Output runs one branch per event (2 and 1) and the join after both runs 3
  times; a loop a -> b -> a is refused, the same loop through Hold Value is accepted; a loop through Spin Off
  Event counts 1..5 as 1 triggered + 4 spun-off events; 60 Hz with 25 ms of work for 1 s: Enqueue does all 60
  with the last one 516.7 ms late (60 x 25 ms - 59/60 s), Drop does 30 and drops 30. Demo over 4 s: 120 frames,
  16 held samples each equal to sin at the newest frame time, 8 routed positive and 8 not; Hold Value ran 136
  times. Two renders are byte-identical. Render: `gallery/visual-programming-and-av-tools/vuo_style_sample_hold.png`.
- TiXL-style pull evaluation (2026-12-17), 9 checks in `pullgraph.py --selftest`, rules from the TiXL help page
  "How TiXL works": pull order through a multi-input is mi > s1 > a1 > a2 > s2 > b1 (all of the first input,
  then the next); over 10 frames Noise, its RenderTarget and a constant run once while Time, Ring, Dot and the
  Blend run 10 times; editing Ring's Width with time frozen reruns only Ring and the Blend, and an unconnected
  Noise never runs; a constant set to update 'always' reruns 3 times in 3 frames while Noise stays at 1; one
  Time feeding two Sines runs once per frame; y -> x after x -> y is refused as a loop; 4 cached frames equal 4
  frames with every cache cleared (Noise ran 1 vs 4 times); RenderTarget pulls Noise at 60x60 and the 240x240
  layer is exact 4x4 blocks of it; pixels: ring at radius 0.28 (r 0.96), dot at (0.5, 0.8) (g 0.85), centre dark.
  Two renders are byte-identical. Render (t = 0, 1, 2, 3 s): `gallery/visual-programming-and-av-tools/tixl_style_pull.png`.
- Isadora-style scene show (2026-12-17), 10 checks in `sceneshow.py --selftest`: relative +1 from scene 2 targets
  3 and absolute 1 targets 1; activating the primary is refused and activating an active scene keeps its counter
  (3) and clock; a secondary scene's clock runs on through jumps 2 -> 4 -> 1 (1.333 s after 40 frames); jumping
  to an active secondary makes it primary and leaving it stops it; Deactivate aimed one scene off does nothing
  and the intended scene stays on; a Broadcaster fed 1,1,2,2,2,5 sends 3 times and only channel 7 listeners hear
  it; a 0..1 link onto 10..30 gives 10, 20, 30 and clamps 1.5 to 30 (clamping is our choice), an integer 0..1
  sender gives 2 distinct values against 21 for a float; halfway through a 1 s fade-out / 1 s fade-in the stage
  equals half of each scene (error 1.1e-16; the overlapping linear crossfade is our reading); Enter Scene Trigger
  fires 2 times over activate, re-activate, become primary, leave, jump back; the demo keeps AMBIENT running
  additive under PRESHOW, ACT 1 and ACT 2. Two renders are byte-identical.
  Render (t = 0.5, 1.5, 3, 4.5 s): `gallery/visual-programming-and-av-tools/isadora_style_scenes.png`.
- Notch-style JS node and exposed parameters (2026-12-17), 12 checks in `notchscript.py --selftest`: Init once,
  Update every frame, OnKeyPress after that frame's Update; the input global is undefined in Init and 1.5 in
  Update; LocalTime = GlobalTime - 2 s layer start and TimeDelta 1/30 over 30 frames; FindLayer / FindNode give
  undefined for a missing name; SetFloat refuses a bare name and SetEnvelopeValue a dotted one; after OnKeyPress
  the SetFloat value is in the saved project and the envelope value is not; the run-time value is 1.3 plus the
  modifier, and the keyframed rotation reads 90 at 1 s of 0..4 s over 0..360; a host write by Unique ID sets both
  linked properties to 0.75 over a script's 0.2; Read Only refuses the host write and keeps 1.0; DMX offset 100
  puts channels at 101, 102-103 (16 Bit) and 104, 128 gives 0.502 and a 16-bit 0x80/0x00 gives -2 + 4*32768/65535,
  a 16-bit step is 257 times finer; the CSV has Group, Property, UID, Min, Max, Default and 4 rows. Our reading:
  how the envelope value combines with keyframes and modifiers, the DMX channel layout and the linear DMX mapping.
  Two renders are byte-identical: `gallery/visual-programming-and-av-tools/notch_style_exposed.png`.
- vvvv-style spreads and regions (2026-12-17), 11 checks in `regions.py --selftest`: 5 X with 2 Y spread to 5
  points with Y 1,2,1,2,1; a non-spread input uses slice 0 only; ForEach over 20 and 15 slices runs 15 times;
  Repeat 7 over a,b,c reads abcabca; Repeat 5 over (5 X, 2 Y) equals beta spreading while ForEach gives 2; an
  accumulator gives running sums 3,4,8,9,14 and 14 out; Keep false on iteration 0 leaves 4,8,9,14 in the splicer
  and 14 in the accumulator; Break at 3 keeps 1,2,3 and counts 3, Break out true (false when never hit); a
  direct link gives every iteration the whole 5-slice spread; an immutable counter not written back counts
  1,1,1, through an accumulator 1,2,3, a mutable one 1,2,3; demo: 24 circles (beta), 3 (ForEach), spiral breaks
  after 53 iterations with every 4th dropped by Keep (40 kept). Two renders are byte-identical.
  Render (beta, ForEach, Repeat spiral): `gallery/visual-programming-and-av-tools/vvvv_style_regions.png`.
- Spout-style frame sharing (2026-12-17), 10 checks in `memshare.py --selftest`, sender in a child process: a
  second "stage" registers as "stage_1" with "stage" active; a named receiver first reports updated, then gets
  frame 5 pixel-exact; an unchanged frame is old, a jump of 3 is new with 2 missed; a resize to 160x90 reports
  updated until is_updated() is read, then a new 160x90 frame; an unnamed receiver follows the active sender and
  moves to "stage" when "stage_1" closes; a named receiver gets none while its sender is gone and reconnects
  (100x50, frame 77) when it comes back; a 400-frame burst read under the lock gave 332 frames, 0 torn; no
  shared memory is left behind. Two renders are byte-identical (the whole run takes about 2 s).
  Render (frames 3, 9, 17, 26 as received): `gallery/visual-programming-and-av-tools/spout_style_memshare.png`.
- KlakMath-style helpers (2026-12-17), 10 checks in `klakmath.py --selftest`: the hash equals XXH32 of the 4-byte
  word on 2991 inputs (xxhash 4.1.0 from PyPI; two stored vectors when it isn't installed); 20000 floats fall
  1937..2085 per tenth; in_disk puts 0.255 of points inside r 0.5 and in_sphere 0.122 (expected 1/4, 1/8);
  exp tween after 0.2 s is 0.632121 at both 30 and 240 fps while per-frame lerp gives 0.6229 vs 0.9996; the
  spring never passes the target from rest and its error against 1 - (1 + wt)e^-wt at t 0.5 falls 0.0284,
  0.0073, 0.0018 at 30/120/480 fps; after a target jump the spring keeps moving forward one frame; noise is 0 at
  integers, |n| at most 0.829 over 0..50; noise1(-0.3) equals noise1(0.7); from_to is exact to 2e-15 on 200
  random pairs and the quaternion spring reaches a -q target. Two renders are byte-identical.
  Render (tweens, noise, hashed disk, spring chase): `gallery/visual-programming-and-av-tools/klak_style_math.png`.
- Quartz Composer-style evaluation (2026-12-17), 10 checks in `qcflow.py --selftest`: consumers added as 3, 1, 2
  run 1, 2, 3; Clear at layer 1 under a Sprite leaves 2401 red pixels, Clear at layer 2 leaves 0; a Mouse
  provider read by 3 consumers runs 10 times in 10 frames; a Multiply with fixed inputs runs once in 30 frames
  and once more when an input changes; an LFO runs 30 times in 30 frames and not again for a repeated time; an
  unconnected LFO runs 0 times, one feeding a consumer disabled for 6 of 12 frames runs 6; a macro at layer 2
  runs its inner layers 1, 2 between root layers 1 and 3; Interpolation 0..10 over 2 s at 0.5, 1.5, 2.5, 3.5 s
  gives 2.5, 7.5, 10, 10 (none), 2.5, 7.5, 2.5, 7.5 (loop), 2.5, 7.5, 7.5, 2.5 (mirrored). Two renders are
  byte-identical.
  Render (Clear, LFO sprite with mirrored Interpolation size, macro discs on a Mouse provider):
  `gallery/visual-programming-and-av-tools/quartz_style_layers.png`.

Untested: the Orca app (desktop or web) and real MIDI output from it, and operators R `%` `!` `?` `;` `=` `$`
(refused by the interpreter); the eternal web app itself (its graphs, Tone.js and three.js nodes); the ISF files inside VDMX/Resolume or any ISF host, the .pd patch with a sound card and in the Pd GUI,
objects outside the 12 checked in pdpatch.py's table, opening the generated .maxpat in Max (no Max here; counts are from Max 6.0.8 files, newer versions may save more keys), py2max as a cross-check (its install was not allowed here), Max's own object behaviour (`simulate()` is our reading of 11 objects), every
snippet in examples/livecoding except Csound, chuck/ and glicol/ (TidalCycles, Sonic Pi, Overtone, the ChucK
`beeps.ck` loop; none are installed or it never ends), Csound's realtime audio/MIDI and its CsoundQt/Cabbage
front ends, ChucK with a sound card, Glicol in the browser (glicol.org) with real-time audio and its VST/Bela builds, miniAudicle, chugins, Chunity and WebChucK, Syphon/Spout/NDI themselves (real GPU texture sharing, DirectX/OpenGL interop, the Spout memoryshare layout and interop with real apps; memshare.py is our own layout and is not Spout-compatible, and is tested on Linux POSIX shared memory only), the OSCQuery host against real controllers (ossia score,
VDMX OSCQuery Browser, TouchDesigner, Chataigne) and zeroconf `_oscjson._tcp` advertising (no mDNS here), OSCQuery over
TCP/CRITICAL, OVERLOADS, EXTENDED_TYPE and PATH_REMOVED/PATH_RENAMED, Quartz Composer itself (deprecated, macOS only: its editor, .qtz files, real patch library, time bases parent/local/external and Iterator/Render In Image environments, which the pages read don't describe; repeat modes in qcflow.py are our reading), KlakMath in Unity itself (float32 and Burst results, Unity.Mathematics' Random extensions) and the other Klak packages (KlakSpout, KlakNDI, KlakSyphon, Klak Wiring), vvvv itself (beta or gamma, its node library, process nodes and their per-slice state inside loops, which the pages read don't describe; regions.py is our reading), Notch itself (Builder, RFX and Playback licences, Notch Blocks in a media server, its real JS engine and node set; notchscript.py is our reading of the manual), Isadora itself (its actors, Projector and stages, Jump++ and Go triggers, the exact fade curves, user actors, .izz files; sceneshow.py is our reading of the support article and forum answers), TiXL itself (its editor, real operator library, GPU textures and shaders, .t3 symbol files, its own update-mode menu; pullgraph.py is our reading of the help page), Vuo itself (the editor, its real node library, .vuo files, concurrency between triggers on several cores, what Select Output does with an event on Which alone; vuoflow.py runs events one at a time), cables.gl itself (its editor, the real core and op library, WebGL ops, exported patches and their .json format; cablescore.mjs follows the documented rules and is not cables), the NodeBox 3 app itself, its .ndbx files, subnetworks, published ports and its exact node set and random number streams (nbnet.py reimplements the idea, not NodeBox), and every commercial app named in references/tools.md.
