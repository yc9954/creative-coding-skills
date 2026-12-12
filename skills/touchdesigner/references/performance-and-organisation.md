# Performance and project organisation

## Finding the bottleneck (docs: "Optimize")
- CPU and GPU form a pipeline; the slower one sets the frame rate.
  - Add a **Hog CHOP**: if fps drops, you are CPU-bound.
  - Shrink TOP resolutions drastically (64x64): if fps does not change, you are CPU-bound;
    if it jumps, you are GPU (fill-rate) bound.
- Tools: Performance Monitor (Alt+Y), the **Probe** palette component (live CPU/GPU time and
  memory per OP), middle-click info popup on a node (cook count, last cook time),
  `op.cpuCookTime` / `op.gpuCookTime` from Python, and the **Perform CHOP**.
- Perform CHOP channels (names): `fps`, `msec`, `cook`, `droppedframes`, `gpumemused`,
  `totalgpumem`, `cpumemused`, `activeops`, `totalops`, `cookrate`, `performmode`,
  `gputemp`, ... Record with a Trail CHOP to catch intermittent drops.

## Cheap wins
- **Resolution**: pixel cost scales with area; halving width and height quarters it. Run
  effects at half res and upscale at the end when the look allows.
- **Pixel format**: 8-bit fixed is cheapest; use 16-bit float only where needed (feedback,
  HDR, simulation).
- **Cooking**: anything time-dependent recooks its whole downstream chain every frame. Put
  static parts upstream, cache with a Cache/Null, and avoid viewers on heavy nodes in shows.
- **Python**: avoid per-frame scripts; replace logic with CHOP/DAT networks; check that
  parameter expressions show "(Optimized)" in their tooltip.
- **Rendering**: Early Depth-Test and back-face culling; cheaper light types (cone lights cost
  more than point lights); disable unused Phong features; shadow passes with Draw Depth Only.
- Apply transforms at the Object (Geometry COMP) level, not with Transform SOPs.
- Blur cost grows with filter size; downsample before big blurs.
- Long audio: Audio File In CHOP (streams), not Audio Play CHOP (loads into RAM).
- Turn off virus scanners/unneeded services on show machines.
- **Perform mode** (Window COMP opened as Perform Window) skips drawing the editor UI —
  always show in Perform mode.
- Split heavy work across processes with Touch Out/In TOPs if needed (GPU is still shared).

## Project organisation
- One responsibility per **Base COMP** (input, content scenes, mapping, output, control).
  Communicate between them through In/Out OPs or Select OPs pointing at Nulls, never at
  internal nodes.
- Give reusable COMPs **custom parameters** (Customize Component dialog or
  `comp.appendCustomPage()` APIs) and bind internals to them; the COMP becomes a black box an
  agent can drive with `op('fx').par.Intensity = 0.5`.
- Put Python logic in **extensions** (`ext0object`) instead of scattered Text DATs.
- **External .tox**: Common page `externaltox` (path), `enableexternaltox` (load on start,
  default on), `enableexternaltoxpulse` (reload now), `reloadcustom` / `reloadbuiltin`,
  `savebackup`. Save with `comp.save(path)`; `comp.saveExternalTox(recurse=True)` writes every
  externalised COMP. Each module is then its own file in git.
- **Externalise text**: Text DAT `file` + `syncfile` (`syncfile` live-reloads on disk change
  and writes edits back). Keep `.py`, `.glsl`/`.frag`, `.json` as real files.
- **Clones**: `clone` + `enablecloning` keep many copies in sync with a master COMP.
- Third-party helpers for git workflows: **Embody** (tags COMPs/DATs and writes them to a
  folder tree mirroring the network on save; default folder `lib`), and a lighter
  "save DAT code on save" approach described by Brendan Dawes. Matthew Ragan's
  `touchdesigner-save-external` is another option (not reviewed here).

### Suggested repo layout
```
show/
  show.toe                 # thin: mostly external COMPs
  modules/*.tox            # externaltox per COMP
  python/*.py              # synced Text DATs / extensions
  shaders/*.frag           # synced GLSL DATs
  data/cues.tsv            # Table DATs loaded from file
  Backup/                  # TD's automatic backups -> .gitignore
```
.toe and .tox are binary: commit them, but review changes via the externalised text files.

## Version notes
- Python 3.11.10 in 2025 Official; avoid 3.12+ syntax in scripts meant for TD.
- 2025 Official raised requirements: >= 4 GB GPU memory (8 GB recommended for POPs),
  macOS 13+ on Mac. Opt-in colour-space workflows (linear / ACES / HDR) exist; mixing old
  sRGB-assuming content with a linear project changes the look.
