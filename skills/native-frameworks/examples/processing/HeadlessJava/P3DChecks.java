// Plain-Java Processing 4 P3D (OpenGL) checks, written here. Compile against core.jar and run
// with the JOGL jars + natives under xvfb:
//   javac -cp core.jar P3DChecks.java
//   xvfb-run -a java -Djava.library.path=<natives> -cp "core.jar:jogl-all.jar:gluegen-rt.jar:." P3DChecks <outDir>
// Checks the documented default camera/perspective against screenX/Y and pixels, ortho(),
// the depth test and hint(DISABLE_DEPTH_TEST), lights() shading, PShape groups, and that the
// poster renders identically twice. Prints PASS/FAIL lines and exits 1 on any failure.
import processing.core.*;
import processing.opengl.*;
import java.io.File;

public class P3DChecks extends PApplet {
  static String outDir = ".";
  static final int W = 900, H = 600;
  int fails = 0;

  void check(boolean ok, String what) {
    System.out.println((ok ? "PASS " : "FAIL ") + what);
    if (!ok) fails++;
  }

  public void settings() { size(64, 64, P3D); pixelDensity(1); }

  public void setup() {
    try { runChecks(); } catch (Throwable t) { t.printStackTrace(); fails++; }
    System.out.println(fails == 0 ? "ALL OK" : (fails + " check(s) failed"));
    System.out.flush();
    Runtime.getRuntime().halt(fails == 0 ? 0 : 1);
  }

  static int[] rgb(int c) { return new int[]{(c >> 16) & 255, (c >> 8) & 255, c & 255}; }
  static String s(int[] c) { return c[0] + "," + c[1] + "," + c[2]; }

  void runChecks() {
    // 1. renderer and exact flat colour: a rect at z=0 with no lights keeps its fill exactly
    PGraphics g = createGraphics(200, 100, P3D);
    g.beginDraw(); g.background(20, 30, 40); g.noStroke(); g.fill(200, 100, 50); g.rect(50, 25, 100, 50); g.endDraw();
    g.loadPixels();
    int[] in = rgb(g.pixels[50 * 200 + 100]), out = rgb(g.pixels[5 * 200 + 5]);
    check(g instanceof PGraphics3D && in[0] == 200 && in[1] == 100 && in[2] == 50 && out[0] == 20 && out[2] == 40,
          "createGraphics(P3D) is " + g.getClass().getSimpleName() + "; rect fill " + s(in) + ", background " + s(out));

    // 2. default camera: eye at (w/2, h/2, cameraZ), cameraZ = (h/2)/tan(PI/6); z=0 maps 1:1 to pixels,
    //    and a point halfway to the eye (z = cameraZ/2) is magnified 2x around the centre
    float camZ = (H / 2.0f) / tan(PI * 30.0f / 180.0f);
    PGraphics c = createGraphics(W, H, P3D);
    c.beginDraw();
    float x0 = c.screenX(123, 77, 0), y0 = c.screenY(123, 77, 0);
    float xh = c.screenX(W / 2f + 50, H / 2f, camZ / 2), yh = c.screenY(W / 2f, H / 2f - 40, camZ / 2);
    c.endDraw();
    check(abs(x0 - 123) < 0.01f && abs(y0 - 77) < 0.01f && abs(xh - (W / 2f + 100)) < 0.05f && abs(yh - (H / 2f - 80)) < 0.05f,
          "default camera: screenX/Y(123,77,0) = " + nf(x0, 1, 2) + "," + nf(y0, 1, 2) + "; at z=cameraZ/2 (" + nf(camZ / 2, 1, 1)
          + ") offsets double: x " + nf(xh - W / 2f, 1, 2) + ", y " + nf(yh - H / 2f, 1, 2));

    // 3. ortho(): projection no longer depends on z
    c.beginDraw(); c.ortho();
    float xo = c.screenX(W / 2f + 50, H / 2f, camZ / 2), xo0 = c.screenX(W / 2f + 50, H / 2f, 0);
    c.endDraw();
    check(abs(xo - xo0) < 0.01f && abs(xo - (W / 2f + 50)) < 0.05f, "ortho(): screenX at z=0 and z=cameraZ/2 both " + nf(xo, 1, 2));

    // 4. depth test: the nearer square wins whatever the draw order; DISABLE_DEPTH_TEST makes the last one win
    PGraphics d = createGraphics(100, 100, P3D);
    int[] nearLast = depthPixel(d, false, false), nearFirst = depthPixel(d, true, false), noDepth = depthPixel(d, true, true);
    check(nearLast[0] == 255 && nearFirst[0] == 255 && nearFirst[2] == 0 && noDepth[2] == 255 && noDepth[0] == 0,
          "depth test: near red drawn last " + s(nearLast) + ", drawn first " + s(nearFirst) + "; hint(DISABLE_DEPTH_TEST) -> " + s(noDepth));

    // 5. lights(): a sphere is shaded (spread of values) with lights, flat without them
    int[] litC = spherePixels(true), flatC = spherePixels(false);
    check(litC[0] - litC[1] > 10 && flatC[0] == flatC[1] && flatC[0] == 220,
          "sphere red at centre vs near the rim: lights() " + litC[0] + " vs " + litC[1] + ", noLights " + flatC[0] + " vs " + flatC[1] + " (fill 220)");

    // 6. PShape group: children are kept and drawn by one shape() call
    PShape grp = createShape(GROUP);
    for (int i = 0; i < 12; i++) {
      PShape b = createShape(BOX, 10);
      b.translate(i * 15 - 80, 0, 0);
      b.setFill(color(255, 255, 255));
      b.setStroke(false);
      grp.addChild(b);
    }
    PGraphics sg = createGraphics(200, 60, P3D);
    sg.beginDraw(); sg.background(0); sg.noLights(); sg.translate(100, 30); sg.shape(grp); sg.endDraw();
    sg.loadPixels();
    int lit12 = 0;
    for (int i = 0; i < 12; i++) if (rgb(sg.pixels[30 * 200 + (100 + i * 15 - 80)])[0] > 200) lit12++;
    check(grp.getChildCount() == 12 && lit12 == 12, "createShape(GROUP) with 12 BOX children: " + grp.getChildCount() + " children, " + lit12 + " drawn where expected");

    // 7. the poster renders identically twice and is saved
    PGraphics p1 = createGraphics(W, H, P3D), p2 = createGraphics(W, H, P3D);
    poster(p1); poster(p2);
    p1.loadPixels(); p2.loadPixels();
    boolean same = java.util.Arrays.equals(p1.pixels, p2.pixels);
    java.util.HashSet<Integer> colours = new java.util.HashSet<>();
    for (int i = 0; i < p1.pixels.length; i += 7) colours.add(p1.pixels[i]);
    File png = new File(outDir, "processing-p3d-lattice.png");
    p1.save(png.getAbsolutePath());
    check(same && colours.size() > 500 && png.length() > 20000,
          "P3D poster deterministic (" + colours.size() + " colours in a 1/7 sample), " + png.getName() + " " + png.length() + " bytes");
  }

  // Draw a far blue and a near red square over the same pixels and return the centre pixel.
  int[] depthPixel(PGraphics d, boolean nearFirst, boolean noDepth) {
    d.beginDraw(); d.background(0); d.noStroke(); d.noLights();
    if (noDepth) d.hint(DISABLE_DEPTH_TEST); else d.hint(ENABLE_DEPTH_TEST);
    for (int k = 0; k < 2; k++) {
      boolean drawNear = (k == 0) == nearFirst;
      d.pushMatrix();
      d.translate(50, 50, drawNear ? 40 : -40);
      d.fill(drawNear ? 255 : 0, 0, drawNear ? 0 : 255);
      d.rectMode(CENTER); d.rect(0, 0, 40, 40);
      d.popMatrix();
    }
    d.hint(ENABLE_DEPTH_TEST);
    d.endDraw(); d.loadPixels();
    return rgb(d.pixels[50 * 100 + 50]);
  }

  // Red channel at the centre of a sphere's disc and 40 px out (radius 45), with or without lights().
  int[] spherePixels(boolean withLights) {
    PGraphics sp = createGraphics(120, 120, P3D);
    sp.beginDraw(); sp.background(0); sp.noStroke();
    if (withLights) sp.lights(); else sp.noLights();
    sp.fill(220, 120, 60); sp.sphereDetail(48);
    sp.translate(60, 60, 0); sp.sphere(45);
    sp.endDraw(); sp.loadPixels();
    return new int[]{rgb(sp.pixels[60 * 120 + 60])[0], rgb(sp.pixels[60 * 120 + 100])[0]};
  }

  // A seeded lattice of lit boxes seen at an angle.
  void poster(PGraphics g) {
    randomSeed(11); noiseSeed(11);
    g.beginDraw();
    g.background(12, 14, 22);
    g.colorMode(HSB, 360, 100, 100);
    g.directionalLight(0, 0, 90, -0.4f, 0.6f, -1);
    g.ambientLight(0, 0, 25);
    g.noStroke();
    g.translate(W / 2f, H / 2f + 70, 40);
    g.rotateX(-0.62f); g.rotateY(0.72f);
    int n = 13;
    float step = 34;
    for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) {
      float h = 20 + 260 * pow(noise(i * 0.22f, j * 0.22f), 2.2f);
      g.pushMatrix();
      g.translate((i - n / 2f) * step, -h / 2, (j - n / 2f) * step);
      g.fill((190 + h * 0.55f + random(-8, 8)) % 360, 55 + random(25), 85);
      g.box(step * 0.78f, h, step * 0.78f);
      g.popMatrix();
    }
    g.endDraw();
  }

  public static void main(String[] args) {
    if (args.length > 0) outDir = args[0];
    new File(outDir).mkdirs();
    PApplet.main(P3DChecks.class.getName());
  }
}
