// GLSL TOP pixel shader (TouchDesigner). No #version line: TD inserts it.
// Input 0: any image. Uniform uParams set on the GLSL TOP Vectors page:
//   vec0name = uParams, x = time (s), y = warp amount, z = hue drift speed.
// TD provides: vUV, sTD2DInputs[], uTD2DInfos[], uTDOutputInfo, TDOutputSwizzle(),
//              TDSimplexNoise(), TDHSVToRGB().
uniform vec4 uParams;

layout(location = 0) out vec4 fragColor;

void main()
{
    vec2 uv = vUV.st;
    float t = uParams.x;

    // flow-field style warp from 3D simplex noise (TD built-in)
    vec2 n = vec2(TDSimplexNoise(vec3(uv * 3.0, t * 0.2)),
                  TDSimplexNoise(vec3(uv * 3.0 + 17.0, t * 0.2)));
    vec2 warped = uv + n * uParams.y;

    vec4 src = texture(sTD2DInputs[0], warped);

    // tint by a slowly drifting hue, keep source luminance
    float luma = dot(src.rgb, vec3(0.2126, 0.7152, 0.0722));
    vec3 tint = TDHSVToRGB(vec3(fract(t * uParams.z + uv.x * 0.2), 0.6, 1.0));

    // one-pixel offset sample using input resolution info (res = 1/w, 1/h, w, h)
    vec2 px = uTD2DInfos[0].res.xy;
    float edge = abs(luma - dot(texture(sTD2DInputs[0], warped + px).rgb, vec3(0.333)));

    fragColor = TDOutputSwizzle(vec4(tint * luma + edge * 2.0, src.a));
}
