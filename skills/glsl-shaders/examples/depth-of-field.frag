// Depth of field with bokeh, as a one-pass post effect: scatter written as a gather.
// Reads one picture from iChannel0 laid out side by side: the left half is the colour, the right half is depth
// (red channel, 0 = ZNEAR .. 1 = ZFAR). Render the doubled width:
//   node scripts/render.mjs examples/depth-of-field.frag --image colour_depth.png --size 1280x480
// The left half of the output is the blurred picture; the right half shows the circle of confusion (orange =
// nearer than focus, blue = farther).
//   Thin lens (GPU Gems ch. 23): CoC = A f (z - z_f) / (z (z_f - f)). With everything but z fixed this is
//   CoC_px = KCOC |z - FOCUS| / z, so KCOC = aperture * focal length / (FOCUS - focal length), in pixels.
//   Scatter-as-gather: every neighbour q within MAXR pixels adds its colour to this pixel p if its own bokeh shape
//   (a disc, or a polygon with SIDES blades) of radius CoC(q) covers p, weighted by 1 / (area of that shape), so a
//   lone bright pixel spreads into a flat-topped disc with its energy kept. A neighbour behind p may only spread as
//   far as p's own CoC, so a blurry background never smears over a sharp foreground, while a blurry foreground
//   does spill over a sharp background (the gather-only method in the survey can't do that).
// Written from the formulas; no code copied. Checked against NumPy in scripts/check_dof.py.
#ifndef FOCUS
#define FOCUS 4.0          // distance in focus (same units as ZNEAR / ZFAR)
#endif
#ifndef KCOC
#define KCOC 30.0          // CoC radius in pixels = KCOC |z - FOCUS| / z
#endif
#ifndef ZNEAR
#define ZNEAR 1.0
#endif
#ifndef ZFAR
#define ZFAR 20.0
#endif
#ifndef MAXR
#define MAXR 10            // largest CoC radius in pixels; the loop is (2 MAXR + 1)^2 taps
#endif
#ifndef SIDES
#define SIDES 0            // 0: round aperture; 5, 6, 8 ...: polygonal blades
#endif
#define PI 3.14159265

vec2 halfSize() { return vec2(floor(iResolution.x * 0.5), iResolution.y); }

vec3 colourAt(vec2 p) { return texture(iChannel0, (p + 0.5) / iResolution.xy).rgb; }

float depthAt(vec2 p) {
  vec2 q = p + vec2(halfSize().x, 0.0);
  return mix(ZNEAR, ZFAR, texture(iChannel0, (q + 0.5) / iResolution.xy).r);
}

float cocOf(float z) { return max(min(KCOC * abs(z - FOCUS) / z, float(MAXR)), 0.5); }

// how far d is from the centre in units where the bokeh shape's edge is at distance r
float shapeDist(vec2 d) {
  float len = length(d);
#if SIDES > 0
  float s = 2.0 * PI / float(SIDES);
  float a = atan(d.y, d.x);
  float k = mod(a, s) - 0.5 * s;            // angle from the nearest edge's normal; vertices sit at 0, s, 2s ...
  return len * cos(k) / cos(0.5 * s);       // circumradius r: inside when this is <= r
#else
  return len;
#endif
}

float shapeArea(float r) {
#if SIDES > 0
  return max(0.5 * float(SIDES) * r * r * sin(2.0 * PI / float(SIDES)), 1.0);
#else
  return max(PI * r * r, 1.0);
#endif
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
  vec2 hs = halfSize();
  vec2 p = floor(fragCoord);
  if (p.x >= hs.x) {                                   // right half: the circle of confusion
    vec2 q = p - vec2(hs.x, 0.0);
    float z = depthAt(q), c = cocOf(z) / float(MAXR);
    vec3 near = vec3(1.0, 0.55, 0.15), far = vec3(0.25, 0.55, 1.0);
    fragColor = vec4((z < FOCUS ? near : far) * c, 1.0);
    return;
  }
  float zp = depthAt(p), rp = cocOf(zp);
  vec3 sum = vec3(0.0); float wsum = 0.0;
  for (int j = -MAXR; j <= MAXR; j++) {
    for (int i = -MAXR; i <= MAXR; i++) {
      vec2 q = p + vec2(float(i), float(j));
      if (q.x < 0.0 || q.y < 0.0 || q.x > hs.x - 1.0 || q.y > hs.y - 1.0) continue;
      float zq = depthAt(q), rq = cocOf(zq);
      float r = zq > zp ? min(rq, rp) : rq;          // background spreads no wider than p's own blur
      float cover = clamp(r - shapeDist(vec2(float(-i), float(-j))) + 0.5, 0.0, 1.0);
      float w = cover / shapeArea(r);
      sum += w * colourAt(q); wsum += w;
    }
  }
  fragColor = vec4(sum / max(wsum, 1e-6), 1.0);
}
