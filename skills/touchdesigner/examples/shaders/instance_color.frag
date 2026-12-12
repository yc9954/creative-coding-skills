// GLSL MAT pixel shader paired with instance_color.vert. Cheap fake lighting, no TD lights.
in vec4 vColor;
in vec3 vWorldNormal;
flat in int vInstanceID;

layout(location = 0) out vec4 fragColor;

void main()
{
    vec3 lightDir = normalize(vec3(0.3, 1.0, 0.5));
    float diffuse = 0.35 + 0.65 * max(dot(normalize(vWorldNormal), lightDir), 0.0);
    float stripe = (vInstanceID % 2 == 0) ? 1.0 : 0.85;   // alternate bars slightly
    vec4 c = vec4(vColor.rgb * diffuse * stripe, 1.0);
    fragColor = TDOutputSwizzle(TDDither(c));
}
