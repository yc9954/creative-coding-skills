# Operator families: what each is for

TouchDesigner (TD) is a node-based, pull-cooked environment. Every node is an operator (OP);
its family decides what data flows on its wires. Wires only connect OPs of the same family;
cross-family data moves through converter OPs (e.g. CHOP to TOP, TOP to CHOP, SOP to DAT) or
through parameter references/expressions.

| Family | Data | Runs on | Use it for | Typical OPs |
|---|---|---|---|---|
| **TOP** (Texture OPerator) | 2D images / textures | GPU | compositing, feedback, video in/out, shaders, final output | Noise, Movie File In, Video Device In, Composite, Level, Transform, Blur, Feedback, GLSL, Render, Corner Pin, Select, Null, Out |
| **CHOP** (CHannel OPerator) | named channels of samples (numbers over time or index) | CPU | audio, control signals, sensors, OSC/MIDI, smoothing, instancing data | LFO, Noise, Audio Device In, Audio Spectrum, Analyze, Math, Lag, Filter, Select, Rename, Merge, Pattern, Script, OSC In, Perform, Null |
| **SOP** (Surface OPerator) | 3D geometry (points, polys) | CPU | classic modelling, loading models, geometry for camSchnappr | Box, Sphere, Grid, File In, Transform, Merge |
| **POP** (Point OPerator) | points/primitives/vertices with arbitrary attributes | GPU | particles, point clouds, large geometry — the modern replacement for SOPs | Grid, Noise, Particle, Feedback, Math, Attribute, Transform, Copy, TOP to POP, CHOP to POP |
| **DAT** (Data OPerator) | text and tables | CPU | Python scripts and callbacks, tables, JSON, network protocols, shader source | Text, Table, Execute, CHOP Execute, Parameter Execute, Script, OSC In, Web Server, Info |
| **MAT** (MATerial) | shading for rendered geometry | GPU | surfaces on Geometry COMPs | Constant, Phong, PBR, GLSL, Line, Point Sprite |
| **COMP** (COMPonent) | containers / 3D objects / UI / windows | — | networks inside networks, 3D scene objects, panels, output windows, reusable .tox modules | Base, Container, Geometry, Camera, Light, Window, Engine, Replicator, Select |

## POPs (verified status)
- POPs became part of the **2025 Official** release (Derivative's "2025 Official Update" post,
  dated Oct 29 2025, calls POPs the "headliner"). They run as GPU compute shaders; SOPs run on
  the CPU. Derivative recommends 8 GB GPU memory for POP work.
- Render POPs the same way as SOPs: put them inside a Geometry COMP (render flag on), point a
  Render TOP at that COMP, assign MATs on the COMP. SOPs and POPs can share one Render TOP.
- Conversions mentioned in "Learning About POPs": TOP to POP (point clouds from images),
  CHOP to POP, POP to DAT (inspect), File In / Point File In / File Out POP, and `OP.points()`
  for CPU access from Python.
- Prefer POPs for anything with many points (particles, point clouds from depth cameras).
  Prefer SOPs only when you need an operator POPs lack (the docs list booleans and NURBS as
  not implemented yet) or when following older tutorials.

## Choosing quickly
- Pixels and anything that ends on a screen/projector -> TOPs.
- Numbers that change over time (audio levels, sensor values, UI sliders) -> CHOPs, then
  export/reference them into parameters.
- Many copies of one mesh -> Geometry COMP instancing fed by a CHOP, DAT, TOP or POP.
- Logic, file IO, networking, callbacks -> DATs + Python.
- Reuse / organisation / output windows -> COMPs.

## Cooking model (why viewers matter)
TD cooks an OP only when something downstream asks for its output (a viewer, an Out/Null
being referenced, a Window COMP, an export). Consequences:
- An OP with no consumer does not cook. Opening its viewer makes it cook.
- Time-dependent OPs (anything animating) force their downstream chain to cook every frame.
- Put rarely-changing work early in a chain and terminate chains with a Null so references
  target a stable node (`null_out`) instead of whatever OP happens to be last.

## Converting between families (common ones)
- CHOP -> TOP: CHOP to TOP (channels become pixels; good for GPU-side instancing data).
- TOP -> CHOP: TOP to CHOP (sample pixels as channels).
- DAT <-> CHOP: DAT to CHOP, CHOP to DAT.
- SOP -> CHOP: SOP to CHOP (point positions as channels).
- TOP -> POP, CHOP -> POP, POP -> DAT: see POP notes above.
(Operator names above are standard TD operators; check each page on docs.derivative.ca for
parameters before scripting them.)
