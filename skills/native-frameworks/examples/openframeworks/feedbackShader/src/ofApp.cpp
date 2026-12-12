#include "ofApp.h"

void ofApp::setup() {
	ofSetFrameRate(60);
	ofSetVerticalSync(true);
	ofSeedRandom(42);                      // deterministic marks
	ofDisableArbTex();                     // normalized 0..1 texture coords for sampler2D (default is ARB rect)

	feedback.load("shadersGL3/feedback");  // loads feedback.vert + feedback.frag from bin/data
	allocateBuffers(ofGetWidth(), ofGetHeight());

	gui.setup();
	gui.add(decay.setup("decay", 0.97f, 0.80f, 1.0f));
	gui.add(warp.setup("warp", 0.002f, 0.0f, 0.02f));
	gui.add(brush.setup("brush", 30.0f, 2.0f, 120.0f));

	osc.setup(OSC_PORT);
}

void ofApp::allocateBuffers(int w, int h) {
	for (auto & f : fbo) {
		f.allocate(w, h, GL_RGBA16F);    // float buffer: slow decay without banding
		f.begin();
		ofClear(0, 0, 0, 255);
		f.end();
	}
}

void ofApp::update() {
	ofxOscMessage m;
	while (osc.hasWaitingMessages()) {
		osc.getNextMessage(m);
		if (m.getAddress() == "/1/fader1" && m.getNumArgs() > 0) {
			brush = ofMap(m.getArgAsFloat(0), 0.0f, 1.0f, 2.0f, 120.0f, true);
		}
	}

	const int dst = 1 - src;
	fbo[dst].begin();
	feedback.begin();
	feedback.setUniformTexture("prevFrame", fbo[src].getTexture(), 0);
	feedback.setUniform1f("decay", decay);
	feedback.setUniform1f("warp", warp);
	feedback.setUniform1f("time", ofGetFrameNum() / 60.0f);   // frame-based, not wall clock
	feedback.setUniform2f("resolution", fbo[dst].getWidth(), fbo[dst].getHeight());
	ofSetColor(255);
	ofDrawRectangle(0, 0, fbo[dst].getWidth(), fbo[dst].getHeight());   // full-screen pass
	feedback.end();

	// new marks on top (mouse, or a wandering point when idle)
	float t = ofGetFrameNum() * 0.01f;
	float x = ofGetMousePressed() ? ofGetMouseX() : ofNoise(t, 1.7f) * fbo[dst].getWidth();
	float y = ofGetMousePressed() ? ofGetMouseY() : ofNoise(t, 9.3f) * fbo[dst].getHeight();
	ofSetColor(ofColor::fromHsb(std::fmod(ofGetFrameNum() * 0.5f, 255.0f), 200, 255));
	ofDrawCircle(x, y, brush);
	fbo[dst].end();

	src = dst;
}

void ofApp::draw() {
	ofSetColor(255);
	fbo[src].draw(0, 0);
	if (showGui) gui.draw();
}

void ofApp::keyPressed(int key) {
	if (key == 'g') showGui = !showGui;
	if (key == 'c') allocateBuffers(ofGetWidth(), ofGetHeight());
	if (key == 's') {
		ofPixels px;
		fbo[src].readToPixels(px);
		ofSaveImage(px, "feedback-" + ofToString(ofGetFrameNum()) + ".png");
	}
}

void ofApp::windowResized(int w, int h) {
	allocateBuffers(w, h);
}
