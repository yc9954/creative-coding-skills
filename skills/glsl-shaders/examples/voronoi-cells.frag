// Animated Voronoi / Worley cells with per-cell colour and exact border distance (two-pass method
// described by Inigo Quilez, "voronoi edges"). Valid in GLSL ES 1.00 and 3.00.
vec2 hash2(vec2 p){
  p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
  return fract(sin(p)*43758.5453);
}
vec3 palette(float t){ return vec3(0.5) + vec3(0.5)*cos(6.28318*(vec3(1.0, 0.7, 0.4)*t + vec3(0.0, 0.15, 0.20))); }

// returns: x = distance to nearest border, yz = id of the nearest cell
vec3 voronoi(vec2 x, float t){
  vec2 n = floor(x), f = fract(x);
  vec2 mg = vec2(0.0), mr = vec2(0.0);
  float md = 8.0;
  for (int j = -1; j <= 1; j++)
  for (int i = -1; i <= 1; i++){
    vec2 g = vec2(float(i), float(j));
    vec2 o = 0.5 + 0.5*sin(t + 6.2831*hash2(n + g));   // animated feature point
    vec2 r = g + o - f;
    float d = dot(r, r);
    if (d < md){ md = d; mr = r; mg = g; }
  }
  md = 8.0;                                             // second pass: distance to borders
  for (int j = -2; j <= 2; j++)
  for (int i = -2; i <= 2; i++){
    vec2 g = mg + vec2(float(i), float(j));
    vec2 o = 0.5 + 0.5*sin(t + 6.2831*hash2(n + g));
    vec2 r = g + o - f;
    if (dot(mr - r, mr - r) > 0.00001) md = min(md, dot(0.5*(mr + r), normalize(r - mr)));
  }
  return vec3(md, n + mg);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  float scale = 6.0;
  vec3 v = voronoi(p*scale, 0.6*iTime);
  float px = scale/iResolution.y;                      // pixel size in cell units
  vec3 cell = palette(hash2(v.yz).x*0.8 + 0.1);
  cell *= 0.55 + 0.45*smoothstep(0.0, 0.45, v.x);      // shade toward the border
  vec3 col = mix(vec3(0.05, 0.04, 0.06), cell, smoothstep(0.03, 0.03 + 1.5*px, v.x)); // AA border
  col *= 1.0 - 0.3*dot(p, p);
  fragColor = vec4(pow(col, vec3(0.9)), 1.0);
}
