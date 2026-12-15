/*
contributors: creative-coding-skills
description: Value noise on the integer lattice with a quintic fade; output in [0, 1].
use: <float> valueNoise(<vec2> st)
*/

#include "hash21.glsl"

#ifndef FNC_VALUENOISE
#define FNC_VALUENOISE
float valueNoise(vec2 st) {
    vec2 i = floor(st);
    vec2 f = fract(st);
    vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
#endif
