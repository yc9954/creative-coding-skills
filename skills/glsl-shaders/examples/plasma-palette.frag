// Classic sine plasma remapped through an Inigo Quilez cosine palette
// (iquilezles.org/articles/palettes). Valid in GLSL ES 1.00 and 3.00.
vec3 palette(float t, vec3 a, vec3 b, vec3 c, vec3 d){ return a + b*cos(6.28318*(c*t + d)); }

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5*iResolution.xy)/iResolution.y*22.0;
  float t = iTime*0.5;
  float v = sin(p.x + t);
  v += sin(0.5*(p.y + t));
  v += sin(0.5*(p.x + p.y + t));
  vec2 c = p + vec2(8.0*sin(t/3.0), 8.0*cos(t/2.0));
  v += sin(sqrt(dot(c, c) + 1.0) + t);
  v *= 0.25;                                          // roughly [-1, 1]
  vec3 col = palette(v + 0.1*t, vec3(0.5), vec3(0.5), vec3(1.0, 1.0, 1.0), vec3(0.0, 0.10, 0.20));
  col *= 0.8 + 0.2*cos(20.0*v);                     // contour banding
  fragColor = vec4(col, 1.0);
}
