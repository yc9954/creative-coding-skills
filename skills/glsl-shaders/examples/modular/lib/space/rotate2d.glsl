/*
contributors: creative-coding-skills
description: Rotates a 2D point by an angle in radians, about the origin or about a centre.
use: <vec2> rotate2d(<vec2> st, <float> radians[, <vec2> center])
*/

#ifndef FNC_ROTATE2D
#define FNC_ROTATE2D
vec2 rotate2d(vec2 st, float radians) {
    float c = cos(radians), s = sin(radians);
    return vec2(c * st.x - s * st.y, s * st.x + c * st.y);
}

vec2 rotate2d(vec2 st, float radians, vec2 center) {
    return rotate2d(st - center, radians) + center;
}
#endif
