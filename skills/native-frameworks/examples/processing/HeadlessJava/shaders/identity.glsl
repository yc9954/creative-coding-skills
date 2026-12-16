// TEXTURE shader for filter(): copy the input pixel unchanged.
#ifdef GL_ES
precision mediump float;
#endif
#define PROCESSING_TEXTURE_SHADER
uniform sampler2D texture;
varying vec4 vertTexCoord;
void main() { gl_FragColor = texture2D(texture, vertTexCoord.st); }
