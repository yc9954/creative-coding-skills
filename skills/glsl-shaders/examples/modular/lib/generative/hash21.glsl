/*
contributors: creative-coding-skills
description: Cheap 2D -> 1D hash in [0, 1). Not for cryptography; patterns show at very large inputs.
use: <float> hash21(<vec2> p)
options:
    - HASH21_SEED: added to the input before hashing (default 0.0)
*/

#ifndef HASH21_SEED
#define HASH21_SEED 0.0
#endif

#ifndef FNC_HASH21
#define FNC_HASH21
float hash21(vec2 p) {
    p = fract((p + HASH21_SEED) * vec2(0.1371, 0.2593));
    p += dot(p, p.yx + 23.71);
    return fract((p.x + p.y) * p.x * 19.19);
}
#endif
