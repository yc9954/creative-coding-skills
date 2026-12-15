/*
contributors: creative-coding-skills
description: Pixel coordinate to a centred, aspect-correct coordinate; the short side spans -1..1.
use: <vec2> centerUV(<vec2> fragCoord, <vec2> resolution)
*/

#ifndef FNC_CENTERUV
#define FNC_CENTERUV
vec2 centerUV(vec2 fragCoord, vec2 resolution) {
    return (2.0 * fragCoord - resolution) / min(resolution.x, resolution.y);
}
#endif
