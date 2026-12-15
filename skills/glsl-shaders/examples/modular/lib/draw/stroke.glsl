/*
contributors: creative-coding-skills
description: Antialiased line of a given width along the zero set of a distance value; 1 on the line, 0 away.
use: <float> stroke(<float> d, <float> width[, <float> aa])
options:
    - STROKE_AA: default antialias width in the units of d (default 0.004); ES 1.00 has no fwidth without an extension
*/

#ifndef STROKE_AA
#define STROKE_AA 0.004
#endif

#ifndef FNC_STROKE
#define FNC_STROKE
float stroke(float d, float width, float aa) {
    return 1.0 - smoothstep(0.5 * width - aa, 0.5 * width + aa, abs(d));
}

float stroke(float d, float width) {
    return stroke(d, width, STROKE_AA);
}
#endif
