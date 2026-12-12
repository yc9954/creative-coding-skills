// 2D metaballs: summed inverse-square fields, thresholded with an AA edge, glow and rim.
// Valid in GLSL ES 1.00 and 3.00 (constant loop bound).
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  float t = iTime;
  float field = 0.0;
  vec3 tint = vec3(0.0);
  for (int i = 0; i < 7; i++){
    float fi = float(i);
    vec2 c = 0.22*vec2(sin(t*0.7 + fi*1.9), cos(t*0.9 + fi*2.7 + sin(fi)));
    float r = 0.075 + 0.03*sin(fi*3.1);
    vec2 d = p - c;
    float w = r*r/dot(d, d);                         // inverse-square falloff
    field += w;
    tint += w*(vec3(0.5) + vec3(0.5)*cos(6.28318*(fi/7.0 + vec3(0.0, 0.33, 0.67))));
  }
  tint /= field;
  float px = 1.0/iResolution.y;
  float edge = smoothstep(1.0 - 40.0*px, 1.0 + 40.0*px, field);   // field gradient is steep: widen
  vec3 bg = vec3(0.02, 0.02, 0.05) + 0.6*tint*clamp(field*0.35, 0.0, 1.0); // glow outside
  vec3 inside = tint*(0.6 + 0.4*clamp(1.0/field, 0.0, 1.0)) + 0.35*smoothstep(1.6, 1.0, field); // rim light
  vec3 col = mix(bg, inside, edge);
  col = pow(col, vec3(0.8));
  fragColor = vec4(col, 1.0);
}
