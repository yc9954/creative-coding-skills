// nannou 0.20 sketch rendered to PNG with no screen: it runs under Xvfb on a software Vulkan driver
// (Mesa lavapipe), saves the window with `save_screenshot` at a fixed frame and quits.
// Usage: nannou_render <out.png> [seed]      (check_nannou.py checks the picture)
//
// The picture: a phyllotaxis spiral of 600 dots (golden angle 137.508 degrees, radius 9*sqrt(i)) coloured
// by index, plus four calibration marks that check nannou's coordinate system: origin at the window
// centre, +y up. Red square at (+200, +150), green at (-200, +150), blue at (-200, -150), white at (+200, -150).
use nannou::prelude::*;

const W: u32 = 640;
const H: u32 = 480;
const SHOT_FRAME: u64 = 5; // a few frames in, after the swapchain is up
const QUIT_FRAME: u64 = 30;

fn main() {
    nannou::app(model).update(update).run();
}

struct Model {
    _window: Entity,
    out: String,
    seed: u64,
    shot: bool,
}

fn model(app: &App) -> Model {
    let args: Vec<String> = std::env::args().collect();
    let out = args.get(1).cloned().unwrap_or_else(|| "nannou_render.png".into());
    let seed = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(7);
    let _window = app.new_window().size(W, H).view(view).build();
    Model { _window, out, seed, shot: false }
}

fn update(app: &App, model: &mut Model) {
    let f = app.elapsed_frames();
    if f >= SHOT_FRAME && !model.shot {
        app.main_window().save_screenshot(model.out.clone());
        model.shot = true;
        eprintln!("screenshot requested at frame {f}");
    }
    if f >= QUIT_FRAME {
        app.quit();
    }
}

// small integer hash so the jitter depends only on (seed, i), never on time or frame
fn hash01(seed: u64, i: u64) -> f32 {
    let mut x = seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ i.wrapping_mul(0xBF58_476D_1CE4_E5B9);
    x ^= x >> 31;
    x = x.wrapping_mul(0x94D0_49BB_1331_11EB);
    x ^= x >> 29;
    (x >> 40) as f32 / (1u64 << 24) as f32
}

fn view(app: &App, model: &Model) {
    let draw = app.draw();
    draw.background().color(Color::srgb(0.04, 0.04, 0.06));
    let golden = 137.507_76_f32.to_radians();
    for i in 0..600u64 {
        let a = i as f32 * golden;
        let r = 9.0 * (i as f32).sqrt();
        let j = 0.6 + 0.4 * hash01(model.seed, i);
        let hue = (i as f32 / 600.0 + 0.55) % 1.0;
        draw.ellipse()
            .x_y(r * a.cos(), r * a.sin())
            .radius(2.0 + 3.0 * j)
            .color(Color::hsl(hue * 360.0, 0.7, 0.55));
    }
    // calibration marks, 24 px squares
    let marks = [(200.0, 150.0, Color::srgb(1.0, 0.0, 0.0)), (-200.0, 150.0, Color::srgb(0.0, 1.0, 0.0)),
                 (-200.0, -150.0, Color::srgb(0.0, 0.0, 1.0)), (200.0, -150.0, Color::srgb(1.0, 1.0, 1.0))];
    for (x, y, c) in marks {
        draw.rect().x_y(x, y).w_h(24.0, 24.0).color(c);
    }
}
