/*
contributors: creative-coding-skills
description: Cosine palette a + b * cos(TAU * (c * t + d)), the form described at iquilezles.org/articles/palettes.
use: <vec3> cosinePalette(<float> t[, <vec3> a, <vec3> b, <vec3> c, <vec3> d])
*/

#include "../math/consts.glsl"

#ifndef FNC_COSINEPALETTE
#define FNC_COSINEPALETTE
vec3 cosinePalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(TAU * (c * t + d));
}

vec3 cosinePalette(float t) {
    return cosinePalette(t, vec3(0.5), vec3(0.5), vec3(1.0), vec3(0.0, 0.33, 0.67));
}
#endif
