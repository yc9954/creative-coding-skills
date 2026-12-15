/*
contributors: creative-coding-skills
description: Ridged value noise, 1 - |2n - 1|, sharp creases where the noise crosses 0.5; output in [0, 1].
use: <float> ridge(<vec2> st)
*/

#include "valueNoise.glsl"

#ifndef FNC_RIDGE
#define FNC_RIDGE
float ridge(vec2 st) {
    return 1.0 - abs(2.0 * valueNoise(st) - 1.0);
}
#endif
