# Cinder, nannou, and game-engine VFX (brief)

## Cinder (C++)
- libcinder.org lists **0.9.3** as the latest release (macOS and Windows/Visual C++ 2019
  downloads); development continues on GitHub (`cinder/Cinder`). Linux needs a source build.
- Projects are made with **TinderBox** (Cinder's project generator) or CMake from source.
- Skeleton (condensed from `samples/BasicApp/src/BasicApp.cpp` in the Cinder repo):
```cpp
#include "cinder/app/App.h"
#include "cinder/app/RendererGl.h"
#include "cinder/gl/gl.h"
using namespace ci;
using namespace ci::app;

class MyApp : public App {
  public:
    void setup() override {}
    void update() override {}
    void draw() override {
        gl::clear(Color::gray(0.1f));
        gl::color(1.0f, 0.5f, 0.25f);
        gl::drawSolidCircle(getWindowCenter(), 50.0f);
    }
};
void prepareSettings(MyApp::Settings* settings) { settings->setMultiTouchEnabled(false); }
CINDER_APP(MyApp, RendererGl, prepareSettings)
```
  (`gl::drawSolidCircle` and `getWindowCenter` are standard Cinder calls but were not part of
  the sample read; untested.)
- Strengths: modern C++, strong GL abstractions (`gl::Fbo`, `gl::GlslProg`, `gl::Batch`),
  used in commercial installations. Weaker: smaller community and slower release cadence
  than openFrameworks; TinderBox/TinderBox templates may lag the master branch.

### Cinder Timeline (animation)
- `App::timeline()` steps once per frame. `apply(&anim, end, dur, ease)` replaces existing tweens
  on the target at the current time; `appendTo(&anim, ...)` adds after the target's last tween (or
  at the current time). `appendPingPong()`, `add(fn, atTime)` (cue), `find` / `findEndTimeOf`,
  `remove` / `removeTarget` / `clear`, `step` / `stepTo`, `setDefaultAutoRemove`.
- `Tween::Options`: `startFn`, `reverseStartFn`, `updateFn`, `finishFn`, `reverseFinishFn`,
  `easeFn`, `delay`, `startTime`, `autoRemove`, `loop`, `pingPong`, `infinite`,
  `timelineEnd(offset)`, `appendTo(Anim*, offset)`, `lerpFn`.
- Forum (2018): `apply` removes active tweens, so it cannot be used for back-to-back moves;
  `Anim::stop()` removes all tweens on the Anim. Runnable model of these rules:
  `examples/cinder_style/timeline.py` (Python, untested against real Cinder).

## nannou (Rust)
- `examples/nannou/nannou_sketch` (this skeleton + a loop of ellipses) passed `cargo check`
  against nannou 0.20.0 / bevy 0.19.1 on 2026-12-12.
- crates.io versions (index read 2026-12-12): 0.18.1, 0.19.0, **0.20.0**. 0.20 depends on
  **Bevy** (`bevy`, `bevy_egui`); 0.19 was the wgpu/winit design. The README says nannou is
  "built on the Bevy game engine" and "still early days". Tutorials written for <= 0.19 use a
  different `view` signature.
- New project: `cargo new my-project`, add `nannou = "0.20"` under `[dependencies]`,
  `cargo run --release` (first build compiles all dependencies; slow).
- 0.20 skeleton (from `examples/templates/template_app.rs` on master and the guide):
```rust
use nannou::prelude::*;
fn main() { nannou::app(model).update(update).run(); }
struct Model { _window: Entity }
fn model(app: &App) -> Model {
    let _window = app.new_window().view(view).build();
    Model { _window }
}
fn update(_app: &App, _model: &mut Model) {}
fn view(app: &App, _model: &Model) {
    let draw = app.draw();
    draw.background().color(PLUM);
    draw.ellipse().color(STEEL_BLUE);
}
```
  The guide's "create a project" page uses `.simple_window(view)` with
  `fn view(app: &App, _model: &Model, _window: Entity)`.
- 0.19-style view (older tutorials): `fn view(app: &App, model: &Model, frame: Frame)` and
  `draw.to_frame(app, &frame).unwrap();`.
- Choose nannou when the team wants Rust's safety/perf and is fine with a fast-moving API.

## Unity VFX Graph / Unreal Niagara (pointers only)
- **Unity Visual Effect Graph**: node-based, GPU-simulated particles (many more than the
  built-in Particle System); package `com.unity.visualeffectgraph`; reference starts at
  docs.unity.com "Visual Effect Graph". Good for game-like interactive installations already
  built in Unity; property binders connect scene values to exposed properties.
- **Unreal Niagara**: Systems contain Emitters; emitters are stacks of groups (Emitter
  Spawn/Update, Particle Spawn/Update, Event Handler, Render) filled with Modules (HLSL or
  graph); emitters run on CPU or GPU. Docs: dev.epicgames.com "Overview of Niagara Effects".
- Both are full engines: heavier to deploy, but give you physics, cinematics, nDisplay
  (Unreal, multi-display/projection) and VR out of the box. Not covered further here.
