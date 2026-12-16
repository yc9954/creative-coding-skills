// Fragment-only COLOR shader: every fragment gets the uniform colour.
#ifdef GL_ES
precision mediump float;
#endif
uniform vec3 tint;
void main() { gl_FragColor = vec4(tint, 1.0); }
