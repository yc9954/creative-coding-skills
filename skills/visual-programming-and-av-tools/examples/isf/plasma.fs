/*{
  "ISFVSN": "2",
  "DESCRIPTION": "Soft plasma generator with a colour tint",
  "CREDIT": "creative-coding-skills",
  "CATEGORIES": ["Generator"],
  "INPUTS": [
    { "NAME": "speed", "TYPE": "float", "DEFAULT": 0.6, "MIN": 0.0, "MAX": 3.0 },
    { "NAME": "scale", "TYPE": "float", "DEFAULT": 5.0, "MIN": 1.0, "MAX": 20.0 },
    { "NAME": "tint", "TYPE": "color", "DEFAULT": [1.0, 0.55, 0.25, 1.0] }
  ]
}*/
void main() {
  vec2 uv = isf_FragNormCoord * 2.0 - 1.0;
  uv.x *= RENDERSIZE.x / RENDERSIZE.y;
  float t = TIME * speed;
  float v = sin(uv.x * scale + t) + sin(uv.y * scale * 0.8 - t * 1.3)
          + sin((uv.x + uv.y) * scale * 0.6 + t * 0.7) + sin(length(uv) * scale * 1.4 - t * 2.0);
  vec3 col = 0.5 + 0.5 * cos(v * 1.2 + vec3(0.0, 2.1, 4.2));
  gl_FragColor = vec4(mix(col, col * tint.rgb * 1.6, 0.5), 1.0);
}
