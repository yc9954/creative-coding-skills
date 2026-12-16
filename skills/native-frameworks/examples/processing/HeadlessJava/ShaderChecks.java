// Plain-Java Processing 4 PShader checks (P2D), written here. Shaders live in shaders/.
//   javac -cp core.jar ShaderChecks.java
//   xvfb-run -a java -Djava.library.path=<natives> -cp "core.jar:jogl-all.jar:gluegen-rt.jar:." \
//     ShaderChecks <shaderDir> <outDir>
// Checks: uniforms via set(), which way gl_FragCoord.y points in a PGraphics, filter(PShader)
// with TEXTURE shaders (identity keeps pixels away from edges, invert = 255 - x), the automatic texOffset
// uniform, resetShader(), and a deterministic shader-drawn poster. Exits 1 on any failure.
import processing.core.*;
import processing.opengl.*;
import java.io.File;

public class ShaderChecks extends PApplet {
  static String shaderDir = "shaders", outDir = ".";
  static final int W = 900, H = 600;
  int fails = 0;

  void check(boolean ok, String what) {
    System.out.println((ok ? "PASS " : "FAIL ") + what);
    if (!ok) fails++;
  }

  public void settings() { size(64, 64, P2D); pixelDensity(1); }

  public void setup() {
    try { runChecks(); } catch (Throwable t) { t.printStackTrace(); fails++; }
    System.out.println(fails == 0 ? "ALL OK" : (fails + " check(s) failed"));
    System.out.flush();
    Runtime.getRuntime().halt(fails == 0 ? 0 : 1);
  }

  PShader sh(String name) { return loadShader(new File(shaderDir, name).getAbsolutePath()); }
  static int[] rgb(int c) { return new int[]{(c >> 16) & 255, (c >> 8) & 255, c & 255}; }
  static String s(int[] c) { return c[0] + "," + c[1] + "," + c[2]; }

  void runChecks() {
    // 1. set("tint", r, g, b) reaches a vec3 uniform; the rect takes the shader colour, not fill()
    PGraphics g = createGraphics(100, 80, P2D);
    PShader tint = sh("tint.glsl");
    tint.set("tint", 0.2f, 0.6f, 1.0f);
    g.beginDraw(); g.background(0); g.noStroke(); g.fill(255, 0, 0);
    g.shader(tint); g.rect(10, 10, 50, 50);
    g.resetShader(); g.fill(255, 0, 0); g.rect(70, 10, 20, 20);   // after resetShader(): plain fill again
    g.endDraw(); g.loadPixels();
    int[] in = rgb(g.pixels[30 * 100 + 30]), after = rgb(g.pixels[20 * 100 + 80]), bg = rgb(g.pixels[70 * 100 + 5]);
    check(in[0] == 51 && in[1] == 153 && in[2] == 255 && after[0] == 255 && after[1] == 0 && bg[0] == 0,
          "set(\"tint\", 0.2, 0.6, 1.0) -> " + s(in) + "; after resetShader() fill red -> " + s(after) + "; background " + s(bg));

    // 2. gl_FragCoord in a PGraphics: x grows to the right; measure which way y grows in pixels[]
    PGraphics f = createGraphics(200, 100, P2D);
    PShader fc = sh("fragcoord.glsl");
    fc.set("res", 200f, 100f);
    f.beginDraw(); f.noStroke(); f.shader(fc); f.rect(0, 0, 200, 100); f.endDraw(); f.loadPixels();
    int[] tl = rgb(f.pixels[0]), br = rgb(f.pixels[99 * 200 + 199]), mid = rgb(f.pixels[50 * 200 + 100]);
    // gl_FragCoord is the pixel centre: x = 0.5 -> 0.5/200*255 = 0.6, x = 199.5 -> 254.4
    boolean yUpOnScreen = tl[1] > 200 && br[1] < 50;       // top row has the largest gl_FragCoord.y
    check(tl[0] <= 1 && br[0] >= 254 && abs(mid[0] - 128) <= 1 && yUpOnScreen,
          "gl_FragCoord/res: top-left " + s(tl) + ", bottom-right " + s(br) + ", centre " + s(mid)
          + " -> x grows right, gl_FragCoord.y grows UP (row 0 of pixels[] is the top, y = 99.5)");

    // 3. filter(PShader) with TEXTURE shaders. Measured here: pixels at least 2 px away from a colour
    //    edge pass exactly (identity) or as 255 - x (invert); pixels on or next to an edge come back
    //    blended (up to 46/255 on this image), with or without smooth()/textureSampling(POINT).
    PGraphics src = createGraphics(120, 90, P2D);
    src.beginDraw(); src.background(10, 20, 30); src.noStroke();
    randomSeed(3);
    for (int i = 0; i < 60; i++) { src.fill(random(255), random(255), random(255)); src.ellipse(random(120), random(90), 20, 20); }
    src.endDraw(); src.loadPixels();
    int[] before = src.pixels.clone();
    boolean[] flat = new boolean[before.length];
    int nFlat = 0;
    int R = 2;   // "flat" = the whole 5x5 neighbourhood has one colour (a 3x3 test still saw changes)
    for (int y = R; y < 90 - R; y++) for (int x = R; x < 120 - R; x++) {
      boolean f3 = true;
      for (int dy = -R; dy <= R && f3; dy++) for (int dx = -R; dx <= R; dx++)
        if (before[(y + dy) * 120 + x + dx] != before[y * 120 + x]) { f3 = false; break; }
      if (f3) { flat[y * 120 + x] = true; nFlat++; }
    }
    src.beginDraw(); src.filter(sh("identity.glsl")); src.endDraw(); src.loadPixels();
    int flatChanged = 0, edgeChanged = 0, edgeMax = 0;
    for (int i = 0; i < before.length; i++) {
      int[] a0 = rgb(before[i]), b0 = rgb(src.pixels[i]);
      int e = max(abs(a0[0] - b0[0]), max(abs(a0[1] - b0[1]), abs(a0[2] - b0[2])));
      if (flat[i] && e > 0) flatChanged++;
      if (!flat[i] && e > 0) { edgeChanged++; edgeMax = max(edgeMax, e); }
    }
    int[] afterId = src.pixels.clone();
    src.beginDraw(); src.filter(sh("invert.glsl")); src.endDraw(); src.loadPixels();
    int invErr = 0;
    for (int i = 0; i < before.length; i++) if (flat[i]) {
      int[] a0 = rgb(before[i]), b0 = rgb(src.pixels[i]);
      for (int k = 0; k < 3; k++) invErr = max(invErr, abs((255 - a0[k]) - b0[k]));
    }
    check(nFlat > 2000 && flatChanged == 0 && invErr <= 1,
          "filter(identity): " + flatChanged + " of " + nFlat + " pixels in flat 5x5 areas changed; near edges " + edgeChanged
          + " changed (max " + edgeMax + "/255); filter(invert) in flat areas max error vs 255 - x: " + invErr);

    // 4. texOffset is filled in by Processing: texOffset * size = (1, 1) -> 255, 255
    PGraphics t = createGraphics(160, 40, P2D);
    PShader to = sh("texoffset.glsl");
    to.set("size", 160f, 40f);
    t.beginDraw(); t.background(0); t.filter(to); t.endDraw(); t.loadPixels();
    int[] tv = rgb(t.pixels[20 * 160 + 80]);
    check(tv[0] >= 254 && tv[1] >= 254, "filter shader texOffset * (160, 40) -> " + tv[0] + "," + tv[1] + " (255 = 1/width, 1/height)");

    // 5. a full-screen shader poster renders identically twice
    PShader warp = sh("warp.glsl");
    warp.set("res", (float) W, (float) H);
    warp.set("seed", 3.0f);
    PGraphics p1 = createGraphics(W, H, P2D), p2 = createGraphics(W, H, P2D);
    for (PGraphics p : new PGraphics[]{p1, p2}) {
      p.beginDraw(); p.noStroke(); p.shader(warp); p.rect(0, 0, W, H); p.resetShader(); p.endDraw(); p.loadPixels();
    }
    boolean same = java.util.Arrays.equals(p1.pixels, p2.pixels);
    java.util.HashSet<Integer> colours = new java.util.HashSet<>();
    for (int i = 0; i < p1.pixels.length; i += 7) colours.add(p1.pixels[i]);
    File png = new File(outDir, "processing-shader-warp.png");
    p1.save(png.getAbsolutePath());
    check(same && colours.size() > 1000 && png.length() > 50000,
          "shader poster deterministic (" + colours.size() + " colours in a 1/7 sample), " + png.getName() + " " + png.length() + " bytes");
  }

  public static void main(String[] args) {
    if (args.length > 0) shaderDir = args[0];
    if (args.length > 1) outDir = args[1];
    new File(outDir).mkdirs();
    PApplet.main(ShaderChecks.class.getName());
  }
}
