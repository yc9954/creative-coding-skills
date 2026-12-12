/*{
  "ISFVSN": "2",
  "DESCRIPTION": "Radial rays around a draggable centre; pick a shape, optionally invert",
  "CATEGORIES": ["Generator"],
  "INPUTS": [
    { "NAME": "center", "TYPE": "point2D", "DEFAULT": [0.5, 0.5], "MIN": [0.0, 0.0], "MAX": [1.0, 1.0] },
    { "NAME": "count", "TYPE": "float", "DEFAULT": 18.0, "MIN": 2.0, "MAX": 64.0 },
    { "NAME": "shape", "TYPE": "long", "VALUES": [0, 1, 2], "LABELS": ["Hard", "Soft", "Spiral"], "DEFAULT": 2 },
    { "NAME": "invert", "TYPE": "bool", "DEFAULT": false }
  ]
}*/
void main() {
  vec2 p = isf_FragNormCoord - center;
  p.x *= RENDERSIZE.x / RENDERSIZE.y;
  float a = atan(p.y, p.x), r = length(p);
  if (shape == 2) a += r * 8.0 - TIME;
  float s = sin(a * count + TIME * 0.5);
  float v = shape == 0 ? step(0.0, s) : 0.5 + 0.5 * s;
  v *= smoothstep(0.75, 0.05, r);
  if (invert) v = 1.0 - v;
  gl_FragColor = vec4(vec3(v) * vec3(0.95, 0.9, 1.0), 1.0);
}
