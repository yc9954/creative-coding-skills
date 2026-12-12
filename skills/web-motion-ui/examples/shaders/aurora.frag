// Aurora: curtains with a sharp lower edge that wave over x and fade upward; fine vertical rays come
// from 1D value noise along x (constant in y), animated slowly in time.
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = fragCoord / iResolution.xy;
  vec3 col = mix(vec3(0.01, 0.02, 0.06), vec3(0.02, 0.05, 0.12), uv.y);   // night sky
  for (int i = 0; i < 3; i++) {
    float fi = float(i);
    float center = 0.55 + 0.12 * sin(uv.x * (2.0 + fi) + iTime * 0.3 + fi * 1.7);
    float above = uv.y - center;                                   // curtain: sharp lower edge, long fade upward
    float band = smoothstep(-0.03, 0.0, above) * exp(-max(above, 0.0) * (5.0 + 2.0 * fi));
    float rays = pow(noise(vec2(uv.x * 45.0 + fi * 10.0, iTime * 0.4)), 2.0) * 0.8 + 0.2;
    vec3 tint = mix(vec3(0.1, 0.9, 0.6), vec3(0.5, 0.3, 1.0), fi / 2.0);
    col += tint * band * rays * 0.6;
  }
  fragColor = vec4(col, 1.0);
}
