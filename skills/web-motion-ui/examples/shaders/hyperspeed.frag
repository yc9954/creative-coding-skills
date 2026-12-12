// Hyperspeed: streaks radiating from the centre; polar coords, angle bucketed into lanes, each lane
// carries dashes moving outward at a per-lane speed. Brightness grows with radius (perspective cue).
float hash(float n){ return fract(sin(n * 91.345) * 47453.5453); }
void mainImage(out vec4 fragColor, in vec2 fragCoord){
  vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
  float r = length(p), a = atan(p.y, p.x);
  float lanes = 90.0;
  float lane = floor((a / 6.28318 + 0.5) * lanes);
  float h = hash(lane);
  float speed = 0.6 + 1.4 * h;
  float z = fract(log(r + 0.001) * 1.5 - iTime * speed + h * 10.0);  // log radius = depth
  float dash = smoothstep(0.0, 0.05, z) * smoothstep(0.35, 0.1, z);
  float laneMask = smoothstep(0.5, 0.2, abs(fract((a / 6.28318 + 0.5) * lanes) - 0.5));
  vec3 tint = mix(vec3(0.2, 0.6, 1.0), vec3(1.0, 0.25, 0.6), step(0.5, h));
  vec3 col = tint * dash * laneMask * smoothstep(0.05, 0.6, r) * 1.6;
  fragColor = vec4(col + vec3(0.01, 0.01, 0.03), 1.0);
}
