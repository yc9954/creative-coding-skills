// TEXTURE shader for filter(): 1 - rgb, alpha kept.
#ifdef GL_ES
precision mediump float;
#endif
#define PROCESSING_TEXTURE_SHADER
uniform sampler2D texture;
varying vec4 vertTexCoord;
void main() { vec4 c = texture2D(texture, vertTexCoord.st); gl_FragColor = vec4(1.0 - c.rgb, c.a); }
