// Silk: domain-warped sine folds lit by a fake normal from the height-field gradient.
float h(vec2 p, float t){ p += 0.4 * vec2(sin(p.y * 1.7 + t), cos(p.x * 1.3 - t));
  return sin(p.x * 2.0 + sin(p.y * 1.5 + t * 0.7) * 1.5) * 0.5 + 0.5; }
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y * 4.0;
  float t = iTime * 0.5, e = 0.01;
  float v = h(p, t);
  vec3 n = normalize(vec3(h(p + vec2(e, 0.0), t) - v, h(p + vec2(0.0, e), t) - v, e * 3.0));
  float light = 0.35 + 0.65 * max(dot(n, normalize(vec3(-0.4, 0.5, 0.8))), 0.0);
  float spec = pow(max(dot(n, normalize(vec3(0.2, 0.3, 1.0))), 0.0), 24.0);
  vec3 base = mix(vec3(0.35, 0.18, 0.45), vec3(0.85, 0.75, 0.95), v);
  fragColor = vec4(base * light + spec * 0.4, 1.0);
}
