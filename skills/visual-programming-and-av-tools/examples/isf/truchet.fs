/*{
  "ISFVSN": "2",
  "DESCRIPTION": "Animated Truchet tiles (quarter-circle arcs), a VJ loop generator",
  "CATEGORIES": ["Generator", "Pattern"],
  "INPUTS": [
    { "NAME": "tiles", "TYPE": "float", "DEFAULT": 12.0, "MIN": 2.0, "MAX": 40.0 },
    { "NAME": "lineWidth", "TYPE": "float", "DEFAULT": 0.12, "MIN": 0.02, "MAX": 0.4 },
    { "NAME": "ink", "TYPE": "color", "DEFAULT": [0.1, 0.9, 0.8, 1.0] },
    { "NAME": "paper", "TYPE": "color", "DEFAULT": [0.05, 0.05, 0.08, 1.0] },
    { "NAME": "flip", "TYPE": "event" }
  ]
}*/
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void main() {
  vec2 uv = isf_FragNormCoord * vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0) * tiles;
  vec2 id = floor(uv), f = fract(uv);
  float h = hash(id + floor(TIME * 0.5));
  if (h > 0.5 || flip) f.x = 1.0 - f.x;
  float d = min(abs(length(f) - 0.5), abs(length(f - 1.0) - 0.5));
  float aa = 1.5 * tiles / RENDERSIZE.y;
  float m = smoothstep(lineWidth + aa, lineWidth - aa, d);
  gl_FragColor = vec4(mix(paper.rgb, ink.rgb, m), 1.0);
}
