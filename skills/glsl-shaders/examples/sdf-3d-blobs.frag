// Raymarched smooth-union blobs (quadratic smin, iquilezles.org/articles/smin) with
// fresnel, iridescent cosine-palette tint, studio lighting and a background gradient.
// Valid in GLSL ES 1.00 and 3.00.
float smin(float a, float b, float k){ float h = max(k - abs(a - b), 0.0)/k; return min(a, b) - h*h*k*0.25; }

float map(vec3 p){
  float t = iTime*0.6;
  float d = length(p) - 0.55;
  for (int i = 0; i < 6; i++){
    float fi = float(i);
    vec3 c = 0.8*vec3(sin(t + fi*1.7), cos(t*1.3 + fi*2.3), sin(t*0.7 + fi*3.1));
    d = smin(d, length(p - c) - 0.22 - 0.06*sin(fi), 0.45);
  }
  return d;
}
vec3 calcNormal(vec3 p){
  const vec2 e = vec2(0.001, 0.0);
  return normalize(vec3(map(p + e.xyy) - map(p - e.xyy), map(p + e.yxy) - map(p - e.yxy), map(p + e.yyx) - map(p - e.yyx)));
}
vec3 palette(float t){ return vec3(0.5) + vec3(0.5)*cos(6.28318*(vec3(1.0)*t + vec3(0.0, 0.33, 0.67))); }

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  vec3 ro = vec3(0.0, 0.0, 4.6);
  vec3 rd = normalize(vec3(uv, -1.7));
  vec3 col = mix(vec3(0.10, 0.09, 0.14), vec3(0.32, 0.30, 0.40), uv.y + 0.5);
  col *= 1.0 - 0.5*dot(uv, uv);
  float t = 0.0; bool hit = false;
  for (int i = 0; i < 100; i++){
    float h = map(ro + rd*t);
    if (h < 0.0005){ hit = true; break; }
    t += h;
    if (t > 8.0) break;
  }
  if (hit){
    vec3 p = ro + rd*t, n = calcNormal(p);
    vec3 l = normalize(vec3(-0.5, 0.8, 0.6));
    float dif = clamp(dot(n, l), 0.0, 1.0);
    float fre = pow(1.0 - clamp(dot(n, -rd), 0.0, 1.0), 3.0);
    float spe = pow(clamp(dot(reflect(rd, n), l), 0.0, 1.0), 48.0);
    vec3 base = palette(0.6*dot(n, vec3(0.3, 0.6, 0.2)) + 0.25*fre + 0.1*iTime);
    col = base*(0.18 + 0.85*dif) + vec3(1.0)*spe*0.9 + fre*vec3(0.6, 0.7, 1.0)*0.6;
    col += 0.15*base*clamp(-n.y, 0.0, 1.0);          // bounce light from below
  }
  col = pow(col, vec3(0.4545));
  fragColor = vec4(col, 1.0);
}
