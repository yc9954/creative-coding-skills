#version 150

uniform sampler2D prevFrame;   // last frame (bound with setUniformTexture, unit 0)
uniform vec2 resolution;
uniform float decay;
uniform float warp;
uniform float time;

out vec4 outputColor;

void main() {
    vec2 uv = gl_FragCoord.xy / resolution;
    vec2 c = uv - 0.5;
    // slow zoom + swirl so trails flow outward
    float a = warp * 20.0 * sin(time * 0.3);
    mat2 rot = mat2(cos(a), -sin(a), sin(a), cos(a));
    vec2 sampleUv = rot * c * (1.0 - warp) + 0.5;
    vec3 prev = texture(prevFrame, sampleUv).rgb;
    outputColor = vec4(prev * decay, 1.0);
}
