# Python in TouchDesigner (verified API subset)

TD embeds Python (3.11.10 in the 2025 Official release). The `td` module is pre-imported
everywhere: parameter expressions, DAT scripts, callbacks, the Textport (Alt+T).
Signatures below were read from docs.derivative.ca class pages (OP, COMP, Par, Connector,
Channel, CHOP, ScriptTOP, ScriptCHOP, App, Project, td module).

## Finding operators
| Call | Meaning |
|---|---|
| `me` | the OP whose script/expression is running |
| `op('name')`, `op('/project1/geo1')` | first match by path/pattern; `None` if not found. In practice a relative name finds siblings of the running script/expression; `someComp.op('x')` searches inside that COMP. Code sent through an MCP server runs in the server component's context, so use absolute paths there. |
| `ops('noise*')` | list of matches (maybe empty) |
| `opex('x')` | like `op` but raises — recommended inside parameter expressions |
| `parent()`, `parent(2)` | 1st / 2nd parent COMP; `parent.Name` uses a parent shortcut |
| `op.Shortcut` | global OP shortcut set on a COMP |
| `root` | the `/` network |
| `comp.children`, `comp.findChildren(type=..., name=..., depth=..., tags=[...])` | children of a COMP |

## OP members you will use
- `name`, `path`, `type`, `family`, `opType`, `isCOMP`
- `par` (ParCollection) and `pars('pattern*')`
- placement: `nodeX`, `nodeY`, `nodeWidth`, `nodeHeight`, `color` (r,g,b tuple), `comment`, `dock`
- flags: `viewer`, `display`, `render`
- wiring: `inputs`, `outputs`, `inputConnectors`, `outputConnectors`, `setInputs([opA, opB])`
- `cook(force=False, recurse=False)`, `errors(recurse=False)`, `warnings(recurse=False)`
- timing: `cpuCookTime`, `gpuCookTime` (ms, last cook); `cookTime` is deprecated
- storage: `store(key, value)`, `fetch(key, default)`; extensions: `ext.ClassName`
- `destroy()`

## Creating and wiring from Python
`create`, `copy`, `copyOPs` are **COMP** methods (the parent does the creating):
```python
base = op('/project1')
n = base.create(noiseTOP, 'noise1')          # create(opType, name, initialize=True) -> OP
lv = base.create(levelTOP, 'level1')
n.nodeX, n.nodeY = 0, 0
lv.nodeX, lv.nodeY = 150, 0
n.outputConnectors[0].connect(lv)            # output connector appends a connection
lv.inputConnectors[0].connect(n)             # input connector replaces its connection
comp.setInputs([a, b])                       # all inputs at once (None disconnects one)
lv.inputConnectors[0].disconnect()
geo1.outputCOMPConnectors[0].connect(geo2)   # COMP-to-COMP (hierarchy) connectors
dup = base.copy(n, name='noise2')            # copy(OP, name=None, includeDocked=True)
tox = base.loadTox('C:/show/modules/fx.tox') # loadTox(filepath, unwired=False, ...)
```
The OP type tokens are lowercase operator name + family: `noiseTOP`, `feedbackTOP`,
`glslTOP`, `audiospectrumCHOP`, `audiodeviceinCHOP`, `geometryCOMP`, `windowCOMP`,
`cornerpinTOP`, `textDAT`, `boxSOP`, `phongMAT` ... (each operator page links its
`<type>_Class` page, which confirms the token).

## Parameters (Par class)
```python
p = op('geo1').par.tx
p.val = 5                     # constant value (switches to constant mode)
op('geo1').par.tx = 5         # shorthand for the same
p.eval()                      # current value whatever the mode
p.expr = 'absTime.frame'      # expression mode (Python string, evaluated each cook if time-dependent)
p.mode = ParMode.EXPRESSION   # CONSTANT / EXPRESSION / EXPORT / BIND
p.bindExpr = "op('ctrl').par.Speed"   # bind: two-way link to another parameter
p.pulse()                     # pulse buttons, e.g. op('moviein1').par.reload.pulse()
p.menuNames, p.menuLabels     # valid values for menu parameters
p.reset()
```
Menu parameters take the **menu name** (e.g. `'simplex3d'`, `'custom'`), not the label.
Reference-type parameters (TOP/CHOP/COMP fields) take a path string; using `other.path`
avoids relative-path surprises.

### Expressions vs exports vs binds — when to use which
- **Expression** (`par.expr`): one-way pull, written in Python, e.g.
  `op('null_level')['chan1'] * 2`. Simple, visible on the parameter. Default choice.
- **Export** (CHOP exports, the old way): a CHOP pushes channels into parameters by name
  (Export flag / `exportmethod`). Fast for many channels, but the link lives on the CHOP side
  and is easy to lose track of.
- **Bind** (`par.bindExpr` / `ParMode.BIND`): two-way link between a parameter and another
  parameter (typical: custom parameter on a COMP <-> internal OP parameter). Use for UI and
  reusable component interfaces.
- Expressions that reference CHOP channels are cheap; avoid heavy Python in expressions that
  cook every frame.

## Callbacks (DATs that run Python on events)
Each callback DAT has toggles that enable each method; the method only runs if its toggle is on.
- **Execute DAT** (toggles `start`, `create`, `exit`, `framestart`, `frameend`,
  `playstatechange`, `devicechange`): `onStart()`, `onExit()`, `onFrameStart(frame)`,
  `onFrameEnd(frame)`, `onPlayStateChange(state)`, `onDeviceChange()`. (The ExecuteDAT class
  page lists the create callback as `create()`; check the template TD generates.)
- **CHOP Execute DAT** (`chop`, `channel`, `offtoon`, `whileon`, `ontooff`, `whileoff`,
  `valuechange`): `onOffToOn(channel, sampleIndex, val, prev)`, `whileOn(...)`,
  `onOnToOff(...)`, `whileOff(...)`, `onValueChange(channel, sampleIndex, val, prev)`.
  (The signature comes from TD's default template as quoted in tutorials; the docs page names
  the methods without arguments.)
- **Parameter Execute DAT** (`op`, `pars`, `valuechange`, `onpulse`, `custom`, `builtin`):
  `onValueChange(par, prev)`, `onPulse(par)`, `onValuesChanged(changes)`.
- **DAT Execute DAT**: `onTableChange(dat)`, `onCellChange(dat, cells, prev)` (from tutorials).

## Script operators
- **Script CHOP** (`callbacks` = DAT with methods; created with a docked callbacks DAT):
  ```python
  def onCook(scriptOp):
      scriptOp.clear()                 # remove channels (keeps length/rate)
      scriptOp.numSamples = 32         # only settable on a Script CHOP
      c = scriptOp.appendChan('tx')    # -> Channel
      c.vals = [0.0] * 32              # writable only inside a Script CHOP
      # or: scriptOp.copyNumpyArray(arr_float32_shape_chans_x_samples, baseName='chan')
  ```
  Inputs: `scriptOp.inputs[0]` (an OP); read with `chop.numpyArray()`, `chop['name']`,
  `chop.chan(...)`, `chop.numChans`, `chop.numSamples`.
- **Script TOP**: `onCook(scriptOp)` + `scriptOp.copyNumpyArray(arr)` where `arr` has shape
  `(h, w, channels)` and dtype uint8, uint16 or float32. Also `loadByteArray('.jpg', bytes)`
  and `copyCUDAMemory(...)`. Callback set also has `onSetupParameters(scriptOp)` and
  `onPulse(par)`.
- Script ops run Python every cook: fine for small data (spectra, a few hundred values),
  slow for per-pixel work — use GLSL for that.

## Running and scheduling
- `op('text1').run()` runs a DAT as a script; `run("expr", delayFrames=1)` /
  `run(callable, delayMilliSeconds=500)` schedules later work (td `run()` returns a Run
  object; `runs` tracks them). Exact keyword names: check the td Module page / `help(run)`.
- `debug(...)` prints with source DAT and line number; preferred over `print`.
- `absTime.frame`, `absTime.seconds` — absolute time (keeps running when the timeline is paused).
- `project.folder` (folder of the .toe), `project.save(path)`, `project.cookRate`,
  `project.realTime`, `project.performOnStart`.
- `app.installFolder`, `app.paletteFolder`, `app.userPaletteFolder`, `app.build`, `app.version`.
- 2025 additions: TDI Library (VS Code autocompletion), Thread Manager (long Python off the
  main thread), tdPyEnvManager (venv/conda for extra packages).

## Extensions (component logic as classes)
Put a class in a Text DAT inside a COMP, set the COMP's `ext0object` to e.g.
`op('./MyExt').module.MyExt(me)`, optionally `ext0promote` so methods are callable as
`op('mycomp').DoThing()`. Use extensions instead of scattered scripts for anything stateful.
