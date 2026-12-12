// nannou 0.20 app skeleton (model / update / view), adapted from nannou's own
// examples/templates/template_app.rs on the master branch. Build: cargo run --release
use nannou::prelude::*;

fn main() {
    nannou::app(model).update(update).run();
}

struct Model {
    _window: Entity,
    phase: f32,
}

fn model(app: &App) -> Model {
    let _window = app.new_window().view(view).build();
    Model { _window, phase: 0.0 }
}

fn update(_app: &App, model: &mut Model) {
    model.phase += 0.01; // frame-based animation (deterministic)
}

fn view(app: &App, model: &Model) {
    let draw = app.draw();
    draw.background().color(BLACK);
    for i in 0..24 {
        let t = model.phase + i as f32 * 0.26;
        let r = 80.0 + 60.0 * (t * 1.3).sin();
        draw.ellipse()
            .x_y(r * t.cos(), r * t.sin())
            .radius(6.0 + i as f32 * 0.5)
            .color(STEEL_BLUE);
    }
}
