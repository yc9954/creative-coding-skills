// Processing 4 sketch: deterministic flow-field lines drawn into an offscreen PGraphics,
// with PNG / PDF / SVG export.  Keys: s = PNG frame, p = PDF (vector), v = SVG (vector),
// r = reseed.  Run: Processing IDE, or `processing cli --sketch=<this folder> --run`
// (Processing 4.4+; older 4.x: `processing-java --sketch=<folder> --run`).
import processing.pdf.*;
import processing.svg.*;

final int W = 1200, H = 800;
final int N_LINES = 900;
final int STEPS = 120;
int seed = 42;
PGraphics canvas;          // raster buffer we draw into and show on screen

void settings() {
  size(W, H, P2D);         // P2D so createGraphics(..., P2D) is allowed
  pixelDensity(1);
}

void setup() {
  canvas = createGraphics(W, H, P2D);
  renderTo(canvas);
}

void draw() {
  image(canvas, 0, 0);
}

// Draw the whole piece into any PGraphics (screen buffer, PDF or SVG recorder).
void renderTo(PGraphics g) {
  randomSeed(seed);
  noiseSeed(seed);
  g.beginDraw();
  g.background(245, 240, 230);
  g.noFill();
  g.strokeWeight(0.8);
  for (int i = 0; i < N_LINES; i++) {
    float x = random(W);
    float y = random(H);
    g.stroke(lerpColor(color(20, 40, 90), color(200, 60, 40), random(1)), 140);
    g.beginShape();
    for (int s = 0; s < STEPS; s++) {
      g.vertex(x, y);
      float a = noise(x * 0.0025, y * 0.0025) * TWO_PI * 2.0;
      x += cos(a) * 2.5;
      y += sin(a) * 2.5;
      if (x < 0 || x > W || y < 0 || y > H) break;
    }
    g.endShape();
  }
  g.endDraw();
}

void keyPressed() {
  if (key == 's') {
    canvas.save(savePath("export/flowfield-" + seed + ".png"));  // savePath: sketch folder, creates dirs
  } else if (key == 'p') {
    // createGraphics with a file path makes a vector recorder; dispose() finishes the file
    PGraphics pdf = createGraphics(W, H, PDF, "export/flowfield-" + seed + ".pdf");
    renderTo(pdf);
    pdf.dispose();
  } else if (key == 'v') {
    PGraphics svg = createGraphics(W, H, SVG, "export/flowfield-" + seed + ".svg");
    renderTo(svg);
    svg.dispose();
  } else if (key == 'r') {
    seed++;
    renderTo(canvas);
  }
}
