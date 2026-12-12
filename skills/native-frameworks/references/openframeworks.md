# openFrameworks (C++) — reference

Current release on openframeworks.cc/download: **0.12.1** (bugfix release; 0.12.2-RC1 is
listed as a beta). Platforms: Windows (Visual Studio 2026/2022/2019 or MSYS2), macOS/iOS
(Xcode), Linux x64/ARM64 (make, VS Code, CMake), Raspberry Pi, Android, Emscripten.

## Project generator
Never hand-write IDE projects: create/update them with the projectGenerator (GUI ships in the
release zip under `projectGenerator/`; a command-line binary exists too).
CLI usage (from the tool's own option table, `projectGenerator [options] pathName`):
`-o/--ofPath` path to openFrameworks (or env `PG_OF_PATH`), `-a/--addons` comma list,
`-p/--platforms` (help text examples: `osx`, `ios`, `winvs`; the template help also uses `-pvs`; Linux targets are named like `linux64` — confirm with `-l`/`--help` on your build), `-t/--template`, `-r/--recursive`
(update), `-l/--listtemplates`, `-d/--dryrun`, `-v/--verbose`. Values are attached
(`-a"ofxGui,ofxOsc"`); the path comes last. Example:
```
projectGenerator -o"/path/to/of_v0.12.1" -a"ofxGui,ofxOsc" -p"linux64" /path/to/of/apps/myApps/feedbackShader
```
(Option list read from the master branch source; older binaries may lack the newer flags.)
Projects normally live at `of/apps/myApps/<name>` so relative paths to the OF root work.
Addons used are listed in `addons.make`; the generator reads it.
Linux build: `make -j8 && make RunRelease` in the project folder.

## App skeleton (matches the 0.12 emptyExample template)
```cpp
// main.cpp
int main() {
    ofGLWindowSettings settings;
    settings.setSize(1024, 768);
    settings.windowMode = OF_WINDOW;          // or OF_FULLSCREEN
    auto window = ofCreateWindow(settings);
    ofRunApp(window, std::make_shared<ofApp>());
    ofRunMainLoop();
}
```
`ofApp : public ofBaseApp` with `setup()`, `update()`, `draw()` (called in that order each
frame after one setup) plus event callbacks `keyPressed(int)`, `keyReleased(int)`,
`mouseMoved(x,y)`, `mouseDragged(x,y,button)`, `mousePressed`, `mouseReleased`,
`mouseEntered`, `mouseExited`, `windowResized(w,h)`, `dragEvent(ofDragInfo)`,
`gotMessage(ofMessage)`. Use `ofGLFWWindowSettings` for multi-monitor fullscreen options.

## Shaders (programmable renderer)
- Request GL 3.2+: `settings.setGLVersion(3, 2);` in `main()`.
- `shader.load("shadersGL3/shader")` loads `shader.vert` + `shader.frag` from `bin/data`;
  `load(vert, frag, geom)` for explicit files.
- Minimal GLSL 150 vertex shader uses oF's built-ins
  `uniform mat4 modelViewProjectionMatrix; in vec4 position;`; fragment shader declares
  `out vec4 outputColor;`.
- `shader.begin(); shader.setUniform1f("t", v); shader.setUniform2f(...);
  shader.setUniformTexture("tex", fbo.getTexture(), 1); ...draw...; shader.end();`
- **Textures default to ARB rectangle (pixel coordinates).** For `sampler2D` with 0..1 UVs
  call `ofDisableArbTex()` before allocating textures/FBOs; otherwise use `sampler2DRect`
  and pixel coordinates.

## ofFbo (offscreen buffers / feedback)
`fbo.allocate(w, h, GL_RGBA)` (or `GL_RGBA16F`/`GL_RGBA32F` for feedback),
`fbo.begin(); ofClear(0,0,0,255); ... fbo.end(); fbo.draw(0,0);`,
`fbo.getTexture()`, `fbo.readToPixels(pixels)` + `ofSaveImage(pixels, "x.png")`.
Ping-pong two FBOs for feedback (see `examples/openframeworks/feedbackShader`).

## Core addons (ship with oF)
| Addon | Use | Key API |
|---|---|---|
| ofxGui | parameter panels | `ofxPanel gui; gui.setup(); gui.add(slider.setup("name", init, min, max)); gui.draw();` (`ofxFloatSlider`, `ofxIntSlider`, `ofxToggle`, `ofxButton`, `ofxColorSlider`); or `ofParameter<T>` + `ofParameterGroup`; settings saved to `settings.xml` |
| ofxOsc | OSC in/out (TouchOSC, TouchDesigner, Max) | `ofxOscReceiver r; r.setup(port); while (r.hasWaitingMessages()) { ofxOscMessage m; r.getNextMessage(m); m.getAddress(); m.getArgAsFloat(0); }` ; `ofxOscSender` for sending |
| ofxOpenCv | classic OpenCV wrappers (contour finding, background subtraction) | `ofxCvColorImage`, `ofxCvGrayscaleImage`, `ofxCvContourFinder` |
| ofxKinect | Kinect v1 (libfreenect) depth/RGB | `ofxKinect kinect; kinect.init(); kinect.open(); kinect.update(); kinect.getDepthPixels()` (Kinect v2 / Azure need community addons) |
| ofxAssimpModelLoader, ofxSvg, ofxXmlSettings, ofxNetwork, ofxPoco | models, SVG, XML, TCP/UDP | — |
Community addons: ofxaddons.com (e.g. ofxCv for modern OpenCV, ofxSpout/ofxSyphon, ofxMidi).
The ofxKinect / ofxOpenCv rows summarise the addons' standard examples and were not
re-verified line by line for 0.12.1.

## Example in this skill
`examples/openframeworks/feedbackShader/` — `main.cpp`, `ofApp.h/.cpp`, `addons.make`
(ofxGui, ofxOsc), `bin/data/shadersGL3/feedback.vert/.frag`: ping-pong float FBO feedback
shader, GUI sliders, OSC `/1/fader1` controls brush size, `s` saves a PNG.
Generate the IDE project around it with the projectGenerator (`-a"ofxGui,ofxOsc"`).

## Gotchas
- Don't commit generated project files from another platform; regenerate per machine.
- `bin/data` is the working directory for relative paths (`ofToDataPath`).
- `ofSetVerticalSync(true)` + `ofSetFrameRate(60)` for stable timing; animate from
  `ofGetFrameNum()` for deterministic capture.
- Old tutorials use `getTextureReference()`; current API is `getTexture()`.
