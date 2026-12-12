// Quarter-circle Truchet tiling with anti-aliased bands and a cosine palette.
// Valid in GLSL ES 1.00 and 3.00 (no bitwise ops; the random flip uses a float hash).
float hash(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1)))*43758.5453); }
vec3 palette(float t){ return vec3(0.5) + vec3(0.5)*cos(6.28318*(vec3(1.0)*t + vec3(0.0, 0.33, 0.67))); }

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  float scale = 9.0;
  vec2 uv = (fragCoord - 0.5*iResolution.xy)/iResolution.y*scale + vec2(0.2*iTime, 0.0);
  vec2 id = floor(uv), f = fract(uv) - 0.5;     // tile id and local coords in [-0.5, 0.5]
  if (hash(id) < 0.5) f.x = -f.x;               // random mirror chooses one of two tile states
  // distance to the two quarter-circle arcs centred on opposite corners
  float d1 = abs(length(f - vec2(0.5)) - 0.5);
  float d2 = abs(length(f + vec2(0.5)) - 0.5);
  float d = min(d1, d2);
  float px = scale/iResolution.y;               // one pixel in tile units
  float band = 1.0 - smoothstep(0.12 - px, 0.12 + px, d);
  float edge = 1.0 - smoothstep(0.0, 1.5*px, abs(d - 0.12));
  // flow coordinate along the arc for stripes
  vec2 c = (d1 < d2) ? f - vec2(0.5) : f + vec2(0.5);
  float a = atan(c.y, c.x);
  float stripes = 0.5 + 0.5*cos(a*8.0 - 3.0*iTime);
  vec3 bg = vec3(0.06, 0.07, 0.10) + 0.03*hash(id + 7.0);
  vec3 col = mix(bg, palette(0.08*(id.x + id.y) + 0.1*iTime)*(0.6 + 0.4*stripes), band);
  col = mix(col, vec3(0.95), 0.6*edge);
  vec2 p = fragCoord/iResolution.xy - 0.5;
  col *= 1.0 - 0.6*dot(p, p);
  fragColor = vec4(col, 1.0);
}
