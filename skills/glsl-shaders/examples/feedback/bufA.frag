// Feedback "Buffer A": reads its own previous frame (iChannel0), zooms/rotates it slightly,
// fades it, and draws new bright orbiting dots on top -> spiralling light trails.
// Render: node ../../scripts/render.mjs image.frag --bufA bufA.frag --time 4 --out trails.png
// ShaderToy: put this in Buffer A with iChannel0 = Buffer A; image.frag in Image with iChannel0 = Buffer A.
// Valid in GLSL ES 1.00 (texture() is #defined to texture2D by the tools) and 3.00.
vec3 palette(float t){ return vec3(0.5) + vec3(0.5)*cos(6.28318*(t + vec3(0.0, 0.33, 0.67))); }

void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 uv = fragCoord/iResolution.xy;
  vec2 p = (fragCoord - 0.5*iResolution.xy)/iResolution.y;
  // previous frame, sampled slightly zoomed-in and rotated around the centre
  vec2 q = uv - 0.5;
  float a = 0.006;
  q = mat2(cos(a), sin(a), -sin(a), cos(a))*q*0.992;
  vec3 prev = texture(iChannel0, q + 0.5).rgb;
  // multiplicative fade + a small subtraction: with 8-bit buffers a pure *0.97 decay gets stuck
  vec3 col = max(prev*0.975 - 1.5/255.0, 0.0);
  if (iFrame == 0) col = vec3(0.0);                 // clear on the first frame
  float t = iTime;
  for (int i = 0; i < 5; i++){
    float fi = float(i);
    vec2 c = 0.33*vec2(cos(t*(0.9 + 0.13*fi) + fi*1.3), sin(t*(1.1 + 0.07*fi) + fi*2.1));
    float d = length(p - c);
    col += palette(0.2*fi + 0.05*t)*smoothstep(0.022, 0.0, d)*0.9;
  }
  fragColor = vec4(min(col, 1.0), 1.0);
}
