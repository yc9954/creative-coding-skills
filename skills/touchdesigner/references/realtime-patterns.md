# Real-time patterns: feedback, instancing, audio reactivity

## Feedback loop (TOPs)
Feedback TOP parameters: `top` (Target TOP), `reset` (0 = feedback active, 1 = off),
`resetpulse` (clear in one frame). While active it outputs the **previous frame of its
Target TOP**; its own input only supplies resolution/format and the reset image.

Canonical loop (built by `examples/build_feedback_network.py`):
```
source -> feedback1 -> transform (scale 1.01, rotate) -> level (opacity 0.95 = decay)
source ---------------------------------------------+-> composite (maximum/add/over) -> null_fb
feedback1.par.top = null_fb
```
Knobs: decay = Level `opacity` or a Multiply; motion = Transform `sx/sy/rotate/tx/ty`;
smearing = Blur `size`; colour drift = HSV Adjust; displacement = Displace TOP or a GLSL TOP
that samples last frame with an offset.
Gotchas:
- Use 16-bit float pixel format somewhere in the loop for slow decays; 8-bit leaves ghosts
  that never reach black.
- Resolution changes reset the loop; keep every TOP in the loop the same resolution.
- Feedback is order-dependent: always target a Null at the end of the loop.

## Instancing (Geometry COMP)
Turn on `instancing`, point `instanceop` at a CHOP/DAT/TOP/POP, then map channel (or column)
names to transforms. Instance page (Python names): `instancecountmode`, `numinstances`,
`instanceop`, `instancetx/ty/tz`, `instancerx/ry/rz`, `instancesx/sy/sz`, `instancepx/py/pz`,
per-attribute OP overrides `instancetop`, `instancerop`, `instancesop`, `instancepop`, plus
`instxord`/`instrord` (transform/rotate order). Instance 2 page: `instancecolorop`,
`instancer/g/b/a`, `instancetexs` (per-instance textures).
- One instance per **sample** of the CHOP (or row of a DAT, pixel of a TOP, point of a POP).
- Material: `material` on the Render page. For colour, the instance colour is used by TD's
  built-in MATs; in a GLSL MAT call `TDInstanceColor()` yourself.
- Scale: tens of thousands of instances are fine on a decent GPU when data stays on the GPU
  (TOP or POP sources). A CHOP source means CPU -> GPU upload every frame.
- Example: `examples/build_audio_instancing.py` (Script CHOP makes tx ty tz sy r g b from a
  spectrum; Geometry COMP instances a box per bar).

## Audio reactivity (CHOPs)
| Step | OP | Key params (verified) |
|---|---|---|
| input | Audio Device In CHOP | `active`, `driver`, `device`, `rate`, `bufferlength` |
| file playback | Audio File In CHOP (streams; Audio Play CHOP loads whole file into RAM) | — |
| mono mix | Math CHOP | `chanop='avg'` |
| loudness | Analyze CHOP | `function='rmspower'` (also `maximum`, `average`, ...) |
| smoothing | Lag CHOP | `lag1` (rise), `lag2` (fall) — fast attack, slow release |
| spectrum | Audio Spectrum CHOP | `mode='visual'`, `fftsize`, `frequencylog` (1 = log), `highfreqboost`, `outputmenu='setmanually'` + `outlength` |
| bands | Select/Trim on the spectrum, or Audio Filter CHOP (low/high pass) before Analyze | — |
| onset/beat | threshold the smoothed level (Logic CHOP / Trigger CHOP) or use Audio Spectrum + Slope | — |
Notes:
- Audio Spectrum in `visual` mode with linear frequency gives ~1 sample per Hz (about 22,000
  samples for 1 Hz–22,050 Hz); set `outputmenu='setmanually'` and a small `outlength` (16–128)
  for visuals.
- Audio Device In channel names depend on driver/format; don't hard-code them — use Math CHOP
  `chanop` or Select CHOP patterns.
- Drive visuals by referencing a Null CHOP in expressions: `op('null_level')[0]` or
  `op('null_level')['chan1']`.

## POP particles (2025+)
Particle POP (with optional velocity, force, age attributes) and Feedback POP build GPU
particle loops; Noise POP and Math POP shape attributes; render inside a Geometry COMP.
Builds older than 2025 Official don't have POPs — use the Particle SOP or GPU particle palette
components there. Check the POP operator pages before scripting parameters (not covered by
this skill's mock checker).

## Timing
- Animate from `absTime.seconds` or `me.time.seconds` (component time) — not wall clock.
- Keep the project at a fixed cook rate (`project.cookRate`, usually 60) and design
  movement per frame or per second consistently.
- `project.realTime = False` renders every frame without dropping (offline render via Movie
  File Out TOP), useful for capturing show content.
