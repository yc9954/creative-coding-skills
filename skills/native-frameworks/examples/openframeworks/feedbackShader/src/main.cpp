#include "ofMain.h"
#include "ofApp.h"

// Same shape as openFrameworks' emptyExample template (0.12), but asking for an
// OpenGL 3.2 core context so the GLSL 150 shaders in bin/data/shadersGL3 work.
int main() {
	ofGLWindowSettings settings;
	settings.setGLVersion(3, 2);
	settings.setSize(1280, 720);
	settings.windowMode = OF_WINDOW;   // OF_FULLSCREEN for a show

	auto window = ofCreateWindow(settings);
	ofRunApp(window, std::make_shared<ofApp>());
	ofRunMainLoop();
}
