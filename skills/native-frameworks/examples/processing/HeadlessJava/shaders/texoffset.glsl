// TEXTURE shader that writes texOffset * size, which is 1.0 when texOffset = (1/w, 1/h).
#ifdef GL_ES
precision mediump float;
#endif
#define PROCESSING_TEXTURE_SHADER
uniform sampler2D texture;
uniform vec2 texOffset;
uniform vec2 size;
varying vec4 vertTexCoord;
void main() { gl_FragColor = vec4(texOffset.x * size.x, texOffset.y * size.y, 0.0, 1.0); }
