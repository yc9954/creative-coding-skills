/*
contributors: creative-coding-skills
description: Signed distance to a circle: negative inside, zero on the edge.
use: <float> circleSDF(<vec2> st, <float> radius[, <vec2> center])
*/

#ifndef FNC_CIRCLESDF
#define FNC_CIRCLESDF
float circleSDF(vec2 st, float radius) {
    return length(st) - radius;
}

float circleSDF(vec2 st, float radius, vec2 center) {
    return length(st - center) - radius;
}
#endif
