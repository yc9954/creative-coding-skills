// Polar "infinite tunnel": map (angle, 1/radius) to texture space and shade a procedural
// brick/rib pattern, with depth fog. Valid in GLSL ES 1.00 and 3.00.
float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)))*43758.5453); }

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  float t = iTime;
  p += 0.08*vec2(sin(0.5*t), cos(0.4*t));                 // wobble the centre
  float r = length(p);
  float a = atan(p.y, p.x);
  vec2 uv = vec2(a/6.28318*16.0 + 0.3*t, 0.5/r + 1.2*t);  // 16 tiles around, depth along v
  vec2 id = floor(uv), f = fract(uv);
  f.x = fract(f.x + 0.5*mod(id.y, 2.0));                  // stagger rows like bricks
  float mortar = smoothstep(0.0, 0.06, f.x)*smoothstep(1.0, 0.94, f.x)*smoothstep(0.0, 0.08, f.y)*smoothstep(1.0, 0.92, f.y);
  float n = hash(floor(vec2(uv.x + 0.5*mod(id.y, 2.0), uv.y)));
  vec3 brick = mix(vec3(0.75, 0.32, 0.18), vec3(0.95, 0.65, 0.35), n);
  vec3 col = mix(vec3(0.08, 0.06, 0.05), brick, mortar);
  col *= 0.6 + 0.4*sin(f.y*3.14159);                       // fake curvature shading
  float fog = smoothstep(0.0, 0.45, r);                    // centre is far away
  col = mix(vec3(0.02, 0.03, 0.06), col, fog);
  col += vec3(1.0, 0.7, 0.4)*0.25*exp(-60.0*r*r);           // light at the end
  fragColor = vec4(col, 1.0);
}
