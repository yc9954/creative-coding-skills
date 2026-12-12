// GLSL TOP pixel shader: projector alignment grid + slow colour ramp (no inputs needed).
// Vectors page: vec0name = uParams, vec0valuex = absTime.seconds
uniform vec4 uParams;   // x = time (s)
layout(location = 0) out vec4 fragColor;
void main() {
    vec2 res = uTDOutputInfo.res.zw;
    vec2 p = vUV.st * res;
    float g = step(fract(p.x / 80.0), 0.03) + step(fract(p.y / 80.0), 0.03);
    vec3 c = mix(vec3(0.05), vec3(1.0), clamp(g, 0.0, 1.0));
    c += 0.25 * vec3(vUV.st, 0.5 + 0.5 * sin(uParams.x));
    fragColor = TDOutputSwizzle(vec4(c, 1.0));
}
