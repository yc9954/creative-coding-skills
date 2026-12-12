# Browser vs native vs TouchDesigner vs engine: choosing a tool

| Need | Best fit | Why |
|---|---|---|
| Share a link, embed in a site, run on phones | **Browser** (p5.js, three.js, raw WebGL/WebGPU) | zero install, easy to iterate; limited device I/O, GPU varies by device |
| Print / plotter / vector output, generative posters, batch renders | **Processing** (PDF/SVG renderers, PGraphics) or p5.js + svg | first-class vector export, simple CLI batch runs |
| Teaching, quick sketches with Java libraries | **Processing** | huge example base, Contribution Manager libraries |
| Long-running installation with custom C++ (computer vision, many sensors, custom protocols, hardware) | **openFrameworks** | native performance, large addon ecosystem (ofxCv, ofxOsc, ofxKinect...), full control of the main loop |
| Modern-C++ codebase, commercial app polish | **Cinder** | clean GL abstractions; smaller community |
| Rust team, safety + performance | **nannou** | Rust ecosystem; API in flux (0.20 moved to Bevy) |
| Live visuals, VJ, projection mapping, show control, mixing video/audio/sensors without writing an app | **TouchDesigner** | node graph + Python, built-in mapping tools (Kantan, Stoner, camSchnappr), Perform mode; license cost for commercial/high-res (see derivative.ca) |
| Game-like 3D, physics, VR, huge particle counts in a 3D scene | **Unity (VFX Graph) / Unreal (Niagara, nDisplay)** | full engines, but heavier deployment |

Rules of thumb
- **Prototype where you will exhibit.** A browser sketch that must end up on 3 projectors
  will be rewritten; start in TD or oF if the deliverable is an installation.
- **Shaders travel.** Keep the visual core in GLSL; it ports across p5.js, three.js, oF
  (`ofShader`), Processing (`PShader`), Cinder (`gl::GlslProg`) and TD (GLSL TOP: remove
  `#version`, use `TDOutputSwizzle`, `sTD2DInputs`).
- **Glue with OSC/NDI/Spout/Syphon**: it is normal to run sensing in oF/Python and visuals in
  TD (or the reverse), connected by OSC for data and Spout (Windows) / Syphon (macOS) / NDI
  (network) for video.
- **Determinism**: seed every RNG and animate from frame count in every tool, so renders
  can be reproduced.
- **Unattended operation**: native apps and TD both need auto-start, watchdog, and a cold
  boot test; browsers need kiosk mode and wake-lock.
