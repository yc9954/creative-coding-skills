// A scene built only from #include modules in lib/ (Lygia-style layout, our own code).
// Resolve, then render:  node ../../scripts/glsl-include.mjs ink-rings.frag --out /tmp/ink.frag
//                        node ../../scripts/render.mjs /tmp/ink.frag --out ink.png
// Options are set BEFORE the include, guarded so a resolver -D wins.
#ifndef FBM_OCTAVES
#define FBM_OCTAVES 6
#endif

#include "lib/space/centerUV.glsl"
#include "lib/generative.glsl"
#include "lib/color/cosinePalette.glsl"
#include "lib/sdf/circleSDF.glsl"
#include "lib/draw/stroke.glsl"

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 st = centerUV(fragCoord, iResolution.xy);
    float t = 0.1 * iTime;
    // two-step domain warp
    vec2 q = vec2(fbm(2.0 * st + t), fbm(2.0 * st + vec2(5.2, 1.3) - t));
    float n = fbm(2.0 * st + 3.0 * q);
    vec3 color = cosinePalette(0.55 * n + 0.35 * length(q) + 0.1,
                               vec3(0.45), vec3(0.45), vec3(1.0, 0.9, 0.8), vec3(0.62, 0.48, 0.30));
    color *= 0.55 + 0.6 * n;
    // rings whose radius is pushed by ridged noise, drawn with stroke()
    for (int k = 0; k < 4; k++) {
        float r = 0.25 + 0.17 * float(k);
        float d = circleSDF(st, r + 0.05 * (ridge(3.0 * st + float(k)) - 0.5));
        color = mix(color, vec3(0.97, 0.95, 0.9), stroke(d, 0.012));
    }
    color *= 1.0 - 0.35 * dot(st, st) * 0.5;   // vignette
    fragColor = vec4(color, 1.0);
}
