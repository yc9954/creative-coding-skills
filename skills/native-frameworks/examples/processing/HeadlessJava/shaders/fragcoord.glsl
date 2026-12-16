// Fragment-only shader that writes gl_FragCoord / res, to see which way y points.
#ifdef GL_ES
precision mediump float;
#endif
uniform vec2 res;
void main() { gl_FragColor = vec4(gl_FragCoord.x / res.x, gl_FragCoord.y / res.y, 0.0, 1.0); }
