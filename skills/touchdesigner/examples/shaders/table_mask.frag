// GLSL TOP pixel shader: rounded-rectangle table mask with soft (feathered) edge.
// Multiply your content by this to kill spill off the table edge.
// Vectors page: vec0name = uMask
//   x,y = half size as fraction of frame height (y) / aspect-scaled width (x)
//   z = corner radius, w = feather width (same units). Ellipse-ish table: large z.
uniform vec4 uMask;     // x,y = half size (0..0.5 of frame), z = corner radius, w = feather
layout(location = 0) out vec4 fragColor;
void main() {
    vec2 res = uTDOutputInfo.res.zw;
    vec2 p = (vUV.st - 0.5) * res / res.y;          // aspect-correct, centred
    vec2 halfSize = uMask.xy * vec2(res.x / res.y, 1.0);
    vec2 q = abs(p) - halfSize + uMask.z;
    float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - uMask.z;
    float m = 1.0 - smoothstep(-uMask.w, 0.0, d);
    fragColor = TDOutputSwizzle(vec4(vec3(m), 1.0));
}
