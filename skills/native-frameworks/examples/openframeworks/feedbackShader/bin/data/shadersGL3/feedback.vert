#version 150

// openFrameworks programmable renderer supplies these (see ofBook "Introducing Shaders")
uniform mat4 modelViewProjectionMatrix;
in vec4 position;

void main() {
    gl_Position = modelViewProjectionMatrix * position;
}
