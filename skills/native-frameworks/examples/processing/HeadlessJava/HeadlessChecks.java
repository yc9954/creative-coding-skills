// Plain-Java Processing 4 sketch (a PApplet subclass), compiled with javac against core.jar
// and run under xvfb-run. It checks a handful of Processing behaviours against closed forms,
// writes a poster PNG, and (when the svg/pdf library jars are on the classpath) SVG and PDF exports.
//   javac -cp core.jar HeadlessChecks.java
//   xvfb-run -a java -cp core.jar:svg/*:pdf/*:. HeadlessChecks <outDir>
// Prints one "PASS ..." / "FAIL ..." line per check and exits 1 if any check fails.
import processing.core.*;
import java.io.File;
import java.nio.file.Files;

public class HeadlessChecks extends PApplet {
  static String outDir = ".";
  static final int W = 900, H = 600;
  int fails = 0;

  void check(boolean ok, String what) {
    System.out.println((ok ? "PASS " : "FAIL ") + what);
    if (!ok) fails++;
  }

  public void settings() {
    size(64, 64);            // tiny JAVA2D window; all real work happens offscreen
    pixelDensity(1);
  }

  public void setup() {
    try { runChecks(); } catch (Throwable t) { t.printStackTrace(); fails++; }
    System.out.println(fails == 0 ? "ALL OK" : (fails + " check(s) failed"));
    System.out.flush();
    // exit() lets Processing close the window; the status code is set by the JVM hook below
    Runtime.getRuntime().halt(fails == 0 ? 0 : 1);
  }

  static int[] rgb(int c) { return new int[]{(c >> 16) & 255, (c >> 8) & 255, c & 255, (c >>> 24)}; }

  void runChecks() throws Exception {
    // 1. background() on an offscreen JAVA2D buffer writes the exact colour
    PGraphics g = createGraphics(40, 30);
    g.beginDraw(); g.background(51, 153, 255); g.endDraw();
    g.loadPixels();
    int[] p = rgb(g.pixels[0]);
    check(p[0] == 51 && p[1] == 153 && p[2] == 255 && p[3] == 255 && g.pixels.length == 40 * 30,
          "background(51,153,255) -> " + p[0] + "," + p[1] + "," + p[2] + " alpha " + p[3] + ", pixels.length " + g.pixels.length);

    // 2. colorMode(HSB): hue 0, full saturation/brightness is pure red; hue 1/3 is green
    g.beginDraw(); g.colorMode(HSB, 1); g.noStroke();
    g.fill(0, 1, 1); g.rect(0, 0, 20, 30);
    g.fill(1f / 3f, 1, 1); g.rect(20, 0, 20, 30);
    g.endDraw(); g.loadPixels();
    int[] red = rgb(g.pixels[5 * 40 + 5]), green = rgb(g.pixels[5 * 40 + 30]);
    check(red[0] == 255 && red[1] == 0 && red[2] == 0 && green[0] == 0 && green[1] == 255 && green[2] == 0,
          "colorMode(HSB,1): hue 0 -> " + red[0] + "," + red[1] + "," + red[2] + "; hue 1/3 -> " + green[0] + "," + green[1] + "," + green[2]);

    // 3. 50% alpha fill over black: 255 * 128/255 blended -> about 128
    PGraphics a = createGraphics(10, 10);
    a.beginDraw(); a.background(0); a.noStroke(); a.fill(255, 128); a.rect(0, 0, 10, 10); a.endDraw();
    a.loadPixels();
    int v = rgb(a.pixels[55])[0];
    check(abs(v - 128) <= 1, "fill(255,128) over black -> " + v + " (expect 128 +/- 1)");

    // 4. blendMode(ADD): 100 + 100 = 200 per channel; default BLEND would give 100
    a.beginDraw(); a.background(100); a.blendMode(ADD); a.fill(100); a.rect(0, 0, 10, 10); a.endDraw();
    a.loadPixels();
    int add = rgb(a.pixels[55])[0];
    check(add == 200, "blendMode(ADD) 100+100 -> " + add);

    // 5. randomSeed/noiseSeed make sequences repeat; noise() stays in [0,1)
    randomSeed(7); float r1 = random(1), r2 = random(10, 20);
    noiseSeed(7); float n1 = noise(0.3f, 1.7f);
    randomSeed(7); float r1b = random(1), r2b = random(10, 20);
    noiseSeed(7); float n1b = noise(0.3f, 1.7f);
    noiseSeed(8); float n2 = noise(0.3f, 1.7f);
    float lo = 1, hi = 0;
    noiseSeed(7);
    for (int i = 0; i < 20000; i++) { float n = noise(i * 0.013f, i * 0.007f); lo = min(lo, n); hi = max(hi, n); }
    check(r1 == r1b && r2 == r2b && r2 >= 10 && r2 < 20 && n1 == n1b && n1 != n2 && lo >= 0 && hi < 1,
          "randomSeed/noiseSeed repeat; noise over 20000 samples in [" + nf(lo, 1, 3) + ", " + nf(hi, 1, 3) + "]");

    // 6. map / lerp / constrain / lerpColor closed forms
    int c = lerpColor(color(0, 0, 0), color(200, 100, 50), 0.5f);
    int[] lc = rgb(c);
    check(map(5, 0, 10, 100, 200) == 150 && lerp(2, 4, 0.25f) == 2.5f && constrain(12, 0, 10) == 10
          && lc[0] == 100 && lc[1] == 50 && lc[2] == 25,
          "map 150, lerp 2.5, constrain 10, lerpColor midpoint " + lc[0] + "," + lc[1] + "," + lc[2]);

    // 7. transforms: translate then rotate(HALF_PI) sends local (10,0) to (50+0, 40+10)
    PGraphics t = createGraphics(100, 100);
    t.beginDraw(); t.background(0); t.translate(50, 40); t.rotate(HALF_PI);
    float sx = t.screenX(10, 0), sy = t.screenY(10, 0);
    t.noStroke(); t.fill(255); t.rect(9, -1, 2, 2);  // a 2x2 dot around local (10,0)
    t.endDraw(); t.loadPixels();
    int dot = rgb(t.pixels[50 * 100 + 49])[0], away = rgb(t.pixels[40 * 100 + 60])[0];
    check(abs(sx - 50) < 1e-3 && abs(sy - 50) < 1e-3 && dot > 200 && away == 0,
          "translate(50,40)+rotate(HALF_PI): screenX/Y(10,0) = " + nf(sx, 1, 2) + "," + nf(sy, 1, 2) + ", dot drawn there, nothing at the unrotated spot");

    // 8. pixels[] round trip: write a pixel with updatePixels, read it back with get()
    PImage img = createImage(8, 8, RGB);
    img.loadPixels(); img.pixels[3 * 8 + 5] = color(10, 20, 30); img.updatePixels();
    int[] got = rgb(img.get(5, 3));
    check(got[0] == 10 && got[1] == 20 && got[2] == 30, "pixels[y*w+x] write, get(5,3) -> " + got[0] + "," + got[1] + "," + got[2]);

    // 9. the poster renders identically twice, is not blank, and saves as PNG
    PGraphics p1 = createGraphics(W, H), p2 = createGraphics(W, H);
    poster(p1); poster(p2);
    p1.loadPixels(); p2.loadPixels();
    boolean same = java.util.Arrays.equals(p1.pixels, p2.pixels);
    java.util.HashSet<Integer> colours = new java.util.HashSet<>();
    for (int i = 0; i < p1.pixels.length; i += 7) colours.add(p1.pixels[i]);
    File png = new File(outDir, "processing-java-orbits.png");
    p1.save(png.getAbsolutePath());
    check(same && colours.size() > 200 && png.length() > 10000,
          "poster deterministic (" + colours.size() + " colours in a 1/7 sample), " + png.getName() + " " + png.length() + " bytes");

    // 10. vector export through the svg library jar, if it is on the classpath
    boolean haveSvg = true;
    try { Class.forName("processing.svg.PGraphicsSVG"); } catch (ClassNotFoundException e) { haveSvg = false; }
    if (haveSvg) {
      File svg = new File(outDir, "processing-java-orbits.svg");
      PGraphics vg = createGraphics(W, H, SVG, svg.getAbsolutePath());
      poster(vg);
      vg.dispose();
      String s = new String(Files.readAllBytes(svg.toPath()), "UTF-8");
      int paths = s.split("<path", -1).length - 1 + s.split("<line", -1).length - 1 + s.split("<circle", -1).length - 1 + s.split("<ellipse", -1).length - 1;
      check(s.contains("<svg") && s.contains("width=\"" + W + "\"") && paths > 100,
            "createGraphics(SVG, file) + dispose(): " + svg.getName() + " has <svg width=" + W + "> and " + paths + " shape elements");
    } else {
      System.out.println("SKIP svg export (processing.svg.PGraphicsSVG not on the classpath)");
    }

    // 11. PDF export through the pdf library jar (iText inside), if it is on the classpath
    boolean havePdf = true;
    try { Class.forName("processing.pdf.PGraphicsPDF"); } catch (ClassNotFoundException e) { havePdf = false; }
    if (havePdf) {
      File pdf = new File(outDir, "processing-java-orbits.pdf");
      PGraphics pg = createGraphics(W, H, PDF, pdf.getAbsolutePath());
      poster(pg);
      pg.dispose();
      byte[] b = Files.readAllBytes(pdf.toPath());
      String head = new String(b, 0, Math.min(8, b.length), "ISO-8859-1");
      String all = new String(b, "ISO-8859-1");
      check(head.startsWith("%PDF-") && all.contains("%%EOF") && b.length > 5000,
            "createGraphics(PDF, file) + dispose(): " + pdf.getName() + " starts " + head.trim() + ", ends with %%EOF, " + b.length + " bytes");
    } else {
      System.out.println("SKIP pdf export (processing.pdf.PGraphicsPDF not on the classpath)");
    }
  }

  // Concentric orbits of seeded dots; drawn into any PGraphics (raster or SVG recorder).
  void poster(PGraphics g) {
    randomSeed(2026); noiseSeed(2026);
    g.beginDraw();
    g.background(14, 16, 24);
    g.noStroke();
    g.colorMode(HSB, 360, 100, 100, 100);
    float cx = W * 0.5f, cy = H * 0.5f;
    for (int ring = 0; ring < 26; ring++) {
      float r = 18 + ring * 11;
      int n = 12 + ring * 6;
      float hue = (200 + ring * 6) % 360;
      for (int k = 0; k < n; k++) {
        float a = TWO_PI * k / n + noise(ring * 0.3f, k * 0.05f) * 0.8f;
        float rr = r + (noise(ring * 0.2f + 9, k * 0.1f) - 0.5f) * 14;
        float d = 2 + 5 * noise(k * 0.2f, ring * 0.5f);
        g.fill(hue + random(-12, 12), 55 + random(30), 70 + random(30), 85);
        g.ellipse(cx + cos(a) * rr * 1.25f, cy + sin(a) * rr * 0.82f, d, d);
      }
    }
    g.endDraw();
  }

  public static void main(String[] args) {
    if (args.length > 0) outDir = args[0];
    new File(outDir).mkdirs();
    PApplet.main(HeadlessChecks.class.getName());
  }
}
