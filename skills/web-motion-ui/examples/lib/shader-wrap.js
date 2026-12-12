// Wraps a ShaderToy-style fragment (void mainImage(out vec4 c, in vec2 fragCoord)) into a WebGL1
// (GLSL ES 1.00) fragment shader with iTime / iResolution / iMouse uniforms. Used by ShaderBackdrop
// and by the headless renderer in scripts/, so both compile exactly the same source.
export const FULLSCREEN_VERTEX = `attribute vec2 position;
void main(){ gl_Position = vec4(position, 0.0, 1.0); }`;

export function wrapFragment(src) {
  return `precision highp float;
uniform float iTime;
uniform vec3 iResolution;
uniform vec4 iMouse;
#line 1
${src}
void main(){ vec4 c = vec4(0.0, 0.0, 0.0, 1.0); mainImage(c, gl_FragCoord.xy); gl_FragColor = vec4(c.rgb, 1.0); }
`;
}
