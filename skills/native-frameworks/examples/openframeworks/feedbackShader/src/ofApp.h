#pragma once

#include "ofMain.h"
#include "ofxGui.h"
#include "ofxOsc.h"

// Ping-pong feedback: each frame the shader reads last frame (fbo[src]) and writes
// fbo[dst], decaying and warping it, while new marks are drawn on top.
class ofApp : public ofBaseApp {
public:
	void setup() override;
	void update() override;
	void draw() override;
	void keyPressed(int key) override;
	void windowResized(int w, int h) override;

private:
	void allocateBuffers(int w, int h);

	ofFbo fbo[2];
	int src = 0;
	ofShader feedback;

	ofxPanel gui;
	ofxFloatSlider decay;
	ofxFloatSlider warp;
	ofxFloatSlider brush;
	bool showGui = true;

	ofxOscReceiver osc;          // e.g. TouchOSC fader on /1/fader1 -> brush size
	static constexpr int OSC_PORT = 9000;
};
