# Sources actually opened for this skill (fetched 2026-12-12)

## Processing
- https://github.com/processing/processing/wiki/Command-Line — processing-java options (--sketch, --output, --force, --build, --run, --present, --export, --no-java, --variant) and ordering rules.
- https://discourse.processing.org/t/processing-4-4-4-cli-command-line-interpreter/46641 — 4.4.x CLI moved to `processing cli` / `Processing.exe cli`; Windows fix pending at the time.
- https://discourse.processing.org/t/processing-java-cli-arguments-for-4-4-4-on-mac/46734/4 — user report of `Processing.exe cli --sketch=... --run` working on 4.4.4.
- https://discourse.processing.org/t/processing-4-processing-java-binary/47498/9 — plain javac/java route against core-4.4.10.jar and natives.
- https://processing.org/reference/libraries/pdf/index.html — PDF renderer, beginRecord, nextPage, beginRaw, createGraphics+dispose, textMode(SHAPE).
- https://processing.org/reference/libraries/svg/index.html — SVG renderer, exit() requirement, last-frame-only, no pixel ops.
- https://raw.githubusercontent.com/processing/processing-web/master/content/static/tutorials/pshader/index.html — "Shaders in Processing" tutorial: shader types and PROCESSING_*_SHADER defines, uniform/attribute/varying names, set() (opened 2026-12-16).
- https://processing.org/reference/camera_ — default camera(width/2.0, height/2.0, (height/2.0) / tan(PI*30.0 / 180.0), width/2.0, height/2.0, 0, 0, 1, 0) (opened 2026-12-16).
- https://processing.org/reference/perspective_ — default perspective(PI/3.0, width/height, cameraZ/10.0, cameraZ*10.0) with cameraZ = (height/2.0) / tan(PI*60.0/360.0) (opened 2026-12-16).
- https://processing.org/reference/settings_ — settings() is for code outside the PDE (e.g. Eclipse) to hold size() and smooth() (opened 2026-12-16).
- https://GitHub.com/processing/processing/wiki/Changes-in-3.0 — without the preprocessor move size(), fullScreen(), smooth(), noSmooth(), pixelDensity() into settings(); PApplet no longer extends Applet (opened 2026-12-16).
- https://processing.org/reference/blendmode_ — blend mode formulas, e.g. ADD = min(A*factor + B, 255), BLEND is the default (opened 2026-12-16).
- https://processing.org/reference/colormode_ — colorMode(mode, max) / (mode, max1, max2, max3[, maxA]) ranges; default RGB 0..255 (opened 2026-12-16).
- https://processing.org/reference/createGraphics_.html — createGraphics signatures, renderer restriction (P2D/P3D only when size() uses them), beginDraw/endDraw.

## openFrameworks
- https://openframeworks.cc/download/ — current release 0.12.1, platforms/IDEs, 0.12.2-RC1.
- https://github.com/openframeworks/projectGenerator — CLI vs GUI, build instructions.
- https://raw.githubusercontent.com/openframeworks/projectGenerator/master/README.md — same, raw (CLI is "most versatile").
- https://raw.githubusercontent.com/openframeworks/projectGenerator/master/commandLine/src/main.cpp — authoritative option table for the CLI (-o, -a, -p, -t, -r, -l, -d, -v ...).
- https://raw.githubusercontent.com/openframeworks/openFrameworks/master/examples/templates/emptyExample/src/main.cpp (and ofApp.h, ofApp.cpp) — 0.12 app skeleton.
- https://raw.githubusercontent.com/openframeworks/openFrameworks/master/examples/gui/guiExample/src/ofApp.cpp (and ofApp.h) — ofxPanel/ofxFloatSlider usage.
- https://raw.githubusercontent.com/openframeworks/openFrameworks/master/examples/communication/oscReceiveExample/src/ofApp.cpp — ofxOscReceiver loop.
- https://openframeworks.cc/documentation/ofxOsc/ofxOscReceiver/ — setup/hasWaitingMessages/getNextMessage signatures.
- https://openframeworks.cc/documentation/ofxGui/ofxPanel/ — ofxPanel::setup overloads, settings.xml.
- https://openframeworks.cc/documentation/gl/ofFbo/ — allocate/begin/end/draw/getTexture/readToPixels.
- https://openframeworks.cc/documentation/gl/ofShader/ — load overloads (.vert/.frag), begin/end, setUniform*, setUniformTexture.
- https://openframeworks.cc/documentation/gl/ofTexture/ — ARB rectangle textures default; ofDisableArbTex for GL_TEXTURE_2D.
- https://openframeworks.cc/ofBook/chapters/shaders.html — GL 3.2 main.cpp, GLSL 150 minimal shaders, modelViewProjectionMatrix/position, setUniform examples.
- https://openframeworks.cc/learning/01_basics/how_of_works/ — attempted, fetch failed (not used).

## Cinder
- https://libcinder.org/ — latest release 0.9.3, platforms.
- https://libcinder.org/docs/guides/tour/hello_cinder_chapter1.html — setup/update/draw, prepareSettings.
- https://raw.githubusercontent.com/cinder/Cinder/master/samples/BasicApp/src/BasicApp.cpp — App subclass, RendererGl, CINDER_APP macro, prepareSettings.

## nannou
- https://guide.nannou.cc/ — what nannou is.
- https://guide.nannou.cc/getting_started/create_a_project — cargo new, `nannou = "0.20"`, template.
- https://github.com/nannou-org/nannou — "built on the Bevy game engine", early days.
- https://raw.githubusercontent.com/nannou-org/nannou/master/guide/src/getting_started/create_a_project.md — guide template code (simple_window, view with Entity).
- https://raw.githubusercontent.com/nannou-org/nannou/master/examples/templates/template_app.rs — app template used for examples/nannou.
- https://index.crates.io/na/nn/nannou — published versions (0.18.1, 0.19.0, 0.20.0) and 0.20's Bevy dependency.
- nannou 0.20.0 crate source in the local cargo registry (`src/context.rs`: `Window::save_screenshot`,
  `App::quit`, `App::elapsed_frames`; `src/prelude.rs`: colour re-exports) — read 2026-12-16 for nannou_render.
- bevy_color 0.19 crate source in the local cargo registry (`src/color.rs`: `Color::srgb`, `Color::hsl` with hue in
  degrees 0..360) — read 2026-12-16.

## Engines
- https://docs.unity.com/en-us/engine/6000.6/manual/visual-effects/vfxgraph.md — VFX Graph: GPU particles, package, property binders.
- https://dev.epicgames.com/documentation/unreal-engine/overview-of-niagara-effects-for-unreal-engine — Niagara systems/emitters/modules, CPU/GPU emitters.

## py5 (opened 2026-12-13)
- https://py5coding.org — project home; py5 needs Java 17, `pip install py5`.
- https://py5coding.org/content/install.html — Python 3.10+, Java 17+ (21 preferred), JAVA_HOME optional, install-jdk, "The Java Virtual Machine cannot be a headless JVM".
- https://py5coding.org/content/py5_modes.html — module, class, imported and static modes; no `from py5 import *`; run_sketch blocking.
- https://py5coding.org/reference/sketch_run_sketch.html — `block`, `sketch_functions`; size()/smooth()/pixel_density() only at the very start of setup().
- https://py5coding.org/reference/sketch_create_graphics.html — Py5Graphics renderers, begin_draw()/end_draw().
- https://py5coding.org/reference/sketch_create_image_from_numpy.html — bands 'L'/'RGB'/'ARGB'/'RGBA', uint8 3-D array, `dst` reuse.
- https://py5coding.org/reference/sketch_save_frame.html — `#` frame numbering from 1, drop_alpha, use_thread.
- https://pypi.org/project/py5/ — latest release 0.10.12a0 (2026-10-13); every release is tagged as a pre-release.

## OPENRNDR (2026-12-14)
- Maven Central `org.openrndr` metadata and POMs, 0.5.0 (`openrndr-application-glfw` dependencies: Kotlin stdlib 2.4.20, LWJGL 3.4.3; `openrndr-gl3-natives-*` last at 0.4.5), and `org.openrndr.extra:orx-noise` metadata (release 0.5.0).
- Sources jars, read locally: `openrndr-application` 0.5.0 (`Configuration.kt`, `Application.kt`), `openrndr-application-glfw` 0.5.0 (`ApplicationGLFWGL3.kt` window hints, GL/GLES driver), `openrndr-draw-jvm` 0.5.0; `openrndr-gl-common-jvm` 0.5.0 jar for the `x_fill` / `x_stroke` shade-style names. No web page opened.

## AsyncGraphics and PixelKit (2026-12-15)
- https://github.com/heestand-xyz/AsyncGraphics — README: MIT, iOS 17 / macOS 14 / tvOS 17 / visionOS 1, `Graphic` backed by a Metal texture, async content and effect functions, `blended(with:blendingMode:placement:)`, camera as an async sequence, SwiftUI `AGView` family, v4 Codable `Angle` in radians.
- https://github.com/heestand-xyz/PixelKit — README: MIT, archived 2025-02-16 pointing to AsyncGraphics; PIX node types (content, effect single/merger/multi, output), operators `&` `+` `*` `**` `%` `<>`, default fit placement, height-1 centre-origin y-up coordinates, `PixelKit.main.render.bits`.

## Cinder Timeline (2026-12-17)
- https://libcinder.org/docs/classcinder_1_1_timeline.html — apply ("replaces any existing tweens on the target"), appendTo (end of the last tween on the target, else current time), appendPingPong, add (cue), insert, find / findEndTimeOf, remove / removeTarget / clear, step / stepTo, setDefaultAutoRemove; TimelineItem autoRemove, infinite ("never marked complete"), loop, pingPong.
- https://libcinder.org/docs/classcinder_1_1_tween_1_1_options.html — Options method list (startFn, updateFn, finishFn, reverse callbacks, easeFn, delay, startTime, autoRemove, loop, pingPong, infinite, timelineEnd(offset), appendTo(Anim*, offset), lerpFn).
- https://libcinder.org/docs/classcinder_1_1_tween_base.html — end time = start + duration, pingPong overrides loop, updateAtLoopStart, cloneReverse.
- https://discourse.libcinder.org/t/resetting-restarting-timeline-animations/1907 — apply removes active tweens (no back-to-back applies), Anim::stop() removes all its tweens, restart by re-adding / resetting start time with autoRemove off.

## NAP Framework (2026-12-17)
- https://github.com/napframework/nap/blob/main/readme.md — what NAP is, MPL-2.0, platforms, create_app / create_module, RequiredModules, Napkin needs Qt 5, hot-loading, links to the docs.
- https://docs.nap-framework.tech — welcome page (features list only).
- https://docs.nap-framework.tech/pages.html — manual page list.
- https://docs.nap-framework.tech/d9/d3b/resources — JSON format (Objects, Type, mID), pointers as ids, embedded objects and compounds, required properties, init order (dependencies first, no cycles), real-time editing with cancel-and-restore on init failure, FileLink, devices start/stop.
- https://docs.nap-framework.tech/d0/d9b/scene — entities (Components, Children), component vs ComponentInstance, getDependentComponents, scene Entities list, ComponentPtr "./" paths, ComponentInstancePtr, EntityPtr, instance properties.
- https://docs.nap-framework.tech/d3/d2d/faq — runtime-created resources and unique_ptr, ObjectPtr swapping on hot-reload, update order of entities and components.
- https://docs.nap-framework.tech/dc/dab/classnap_1_1_resource_manager — loadFile, findObject, createObject, checkForFileChanges, watchDirectory, duplicate-id failure.

## C4 for iOS (2026-12-17)
- https://raw.githubusercontent.com/C4Labs/C4iOS/master/README.md — what C4 is, MIT licence, ViewAnimation and Movie examples.
- https://www.github.com/C4Labs/C4iOS — repository page: default branch, licence, top-level layout.
- C4iOS source, shallow clone of master (cadf156, 2018-09-24; podspec 3.0.1), read locally: `C4/Core/Math.swift`, `C4/UI/Star.swift`, `RegularPolygon.swift`, `Wedge.swift`, `Polygon.swift`, `Shape.swift` (adjustToFitPath), `Animation.swift`, `ViewAnimation.swift` (ViewAnimation, ViewAnimationSequence, ViewAnimationGroup, options).
- https://learn.microsoft.com/en-us/dotnet/api/uikit.uiviewanimationoptions — numeric values of the UIView animation options (curve field 0 / 65536 / 131072 / 196608, Repeat 8, Autoreverse 16, BeginFromCurrentState 4).
- https://developer.apple.com/documentation/uikit/uiview/animationoptions.md — option list; autoreverse "must be combined with the repeat option".
- https://developer.apple.com/forums/thread/77315 — report that the curve options make no difference with the spring animate call.
- https://www.w3.org/TR/2021/CRD-css-easing-1-20210401/ — cubic-bezier values of ease-in, ease-out, ease-in-out (used as the curve shapes in the model).
