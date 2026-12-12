// Processing 4: write a vector file without opening a window (size() with the SVG renderer),
// then quit. Good for batch generation from the command line:
//   processing cli --sketch=/path/to/HeadlessSVG --run        (4.4+)
//   processing-java --sketch=/path/to/HeadlessSVG --run       (older 4.x)
// On a server without a display, run under xvfb-run if the launcher still needs one.
import processing.svg.*;

void setup() {
  size(800, 800, SVG, "concentric.svg");   // renderer + file name: no display window
  randomSeed(7);
  noFill();
  translate(width / 2, height / 2);
  for (int i = 0; i < 60; i++) {
    float r = 20 + i * 6;
    stroke(0, 40 + i * 3);
    beginShape();
    for (int k = 0; k <= 180; k++) {
      float a = TWO_PI * k / 180.0;
      float rr = r + random(-2, 2);
      vertex(cos(a) * rr, sin(a) * rr);
    }
    endShape(CLOSE);
  }
  exit();                                   // required: finishes the file (per the SVG docs)
}
