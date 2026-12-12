// GLSL MAT vertex shader for an instanced Geometry COMP (TouchDesigner).
// TDDeform() applies the per-instance transform; TDInstanceColor() the per-instance colour
// set on the Geometry COMP's Instance 2 page (Color OP + R/G/B channels).
out vec4 vColor;
out vec3 vWorldNormal;
flat out int vInstanceID;

void main()
{
    // vec4 overload used on purpose: docs list TDDeform(vec3) as returning vec3 in one place, vec4 in another
    vec4 worldPos = TDDeform(vec4(TDPos(), 1.0));
    gl_Position = TDWorldToProj(worldPos);
    vInstanceID = TDInstanceID();
    vColor = TDInstanceColor(TDPointColor());
    vWorldNormal = normalize(TDDeformNorm(TDNormal()));
}
