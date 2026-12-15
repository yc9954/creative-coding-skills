/*
contributors: creative-coding-skills
description: Fractal sum of noise octaves; each octave is rotated so lattice lines do not line up.
use: <float> fbm(<vec2> st)
options:
    - FBM_OCTAVES: number of octaves, a constant (default 5)
    - FBM_GAIN: amplitude factor per octave (default 0.5)
    - FBM_LACUNARITY: frequency factor per octave (default 2.0)
    - FBM_NOISE_FNC(UV): the noise to sum (default valueNoise(UV)); include its file first
*/

#include "valueNoise.glsl"
#include "../space/rotate2d.glsl"

#ifndef FBM_OCTAVES
#define FBM_OCTAVES 5
#endif

#ifndef FBM_GAIN
#define FBM_GAIN 0.5
#endif

#ifndef FBM_LACUNARITY
#define FBM_LACUNARITY 2.0
#endif

#ifndef FBM_NOISE_FNC
#define FBM_NOISE_FNC(UV) valueNoise(UV)
#endif

#ifndef FNC_FBM
#define FNC_FBM
float fbm(vec2 st) {
    float sum = 0.0;
    float amp = 0.5;
    float norm = 0.0;
    for (int i = 0; i < FBM_OCTAVES; i++) {
        sum += amp * FBM_NOISE_FNC(st);
        norm += amp;
        st = rotate2d(st, 0.6435) * FBM_LACUNARITY + 7.3;
        amp *= FBM_GAIN;
    }
    return sum / norm;
}
#endif
