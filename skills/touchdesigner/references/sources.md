# Sources actually opened for this skill (fetched 2026-12-12)

## Derivative documentation (docs.derivative.ca)
- https://docs.derivative.ca/OP_Class — nodeX/nodeY, inputConnectors/outputConnectors, setInputs, par/pars, cook, errors/warnings, cpuCookTime/gpuCookTime, op/ops/parent, flags, store/fetch, destroy; note that create/copy live on COMP.
- https://docs.derivative.ca/COMP_Class — create(opType, name, initialize=True), copy, copyOPs, findChildren, loadTox, save, saveExternalTox, children, extensions.
- https://docs.derivative.ca/Connector_Class — connect/disconnect semantics and examples (outputConnectors[0].connect, outputCOMPConnectors).
- https://docs.derivative.ca/Par_Class — val, eval, expr, bindExpr, mode/ParMode, pulse, menuNames, reset.
- https://docs.derivative.ca/Td_Module — me, op/ops/opex, parent, root, run, absTime, app, project, debug.
- https://docs.derivative.ca/App_Class — installFolder, paletteFolder, userPaletteFolder, build, version.
- https://docs.derivative.ca/Project_Class — folder, save, cookRate, realTime, performOnStart.
- https://docs.derivative.ca/Channel_Class — vals, eval, numpyArray, indexing.
- https://docs.derivative.ca/CHOP_Class — numChans, numSamples, numpyArray, chan/chans, [] access.
- https://docs.derivative.ca/ScriptTOP_Class — copyNumpyArray shapes/dtypes, loadByteArray, copyCUDAMemory, onCook/onSetupParameters/onPulse.
- https://docs.derivative.ca/ScriptCHOP_Class — clear, appendChan, numSamples, copyNumpyArray, default onCook.
- https://docs.derivative.ca/Script_CHOP — `callbacks` parameter, docked callbacks DAT.
- https://docs.derivative.ca/Execute_DAT — Execute DAT toggle parameter names.
- https://derivative.ca/UserGuide/ExecuteDAT_Class — onStart/onFrameStart(frame)/onPlayStateChange(state) etc.
- https://docs.derivative.ca/CHOP_Execute_DAT — CHOP Execute parameters and callback names.
- https://derivative.ca/UserGuide/Parameter_Execute_DAT — onValueChange(par, prev), onPulse(par), onValuesChanged(changes).
- https://docs.derivative.ca/Text_DAT — file, syncfile, loadonstart, write; Sync to File behaviour.
- https://docs.derivative.ca/Info_DAT — `op` parameter.
- https://docs.derivative.ca/Write_a_GLSL_TOP — fragColor, TDOutputSwizzle, vUV, sTD2DInputs, uTD2DInfos, uTDOutputInfo, TDTexInfo, no #version, Vectors uniforms, compute TDImageStoreOutput, built-in noise/HSV, multiple color buffers.
- https://docs.derivative.ca/GLSL_TOP — pixeldat/vertexdat/computedat/mode/glslversion/format/numcolorbufs/vec0name/vec0value*.
- https://docs.derivative.ca/Write_a_GLSL_Material — TDPos/TDDeform/TDWorldToProj/TDDeformNorm, TDInstanceID/TDInstanceColor/TDInstanceTexCoord, TDLighting, TDDither, no #version.
- https://docs.derivative.ca/Learning_About_POPs — POP concepts, GPU execution, rendering in Geometry COMP, conversions, starter POPs.
- https://docs.derivative.ca/Geometry_COMP — Instance/Instance 2 parameter Python names, `material`, POP render/display flags.
- https://docs.derivative.ca/Noise_TOP — type menu, period, harmon, amp, mono, t/tx/ty/tz, outputresolution menu.
- https://docs.derivative.ca/Feedback_TOP — top, reset, resetpulse, behaviour.
- https://docs.derivative.ca/Level_TOP — brightness1, gamma1, contrast, opacity, invert, blacklevel.
- https://docs.derivative.ca/Transform_TOP — tx/ty/tunit/rotate/sx/sy/extend.
- https://docs.derivative.ca/Composite_TOP — operand menu names, swaporder, transform page.
- https://docs.derivative.ca/Blur_TOP — size, type, extend.
- https://docs.derivative.ca/Select_TOP — `top`.
- https://docs.derivative.ca/Corner_Pin_TOP — extractp*/pinp* names; cornerpinTOP class.
- https://docs.derivative.ca/Render_TOP — camera, geometry, lights, resolution, antialias, bgcolor.
- https://docs.derivative.ca/Camera_COMP — tx..rz, fov, projection menu, orthowidth, lookat.
- https://docs.derivative.ca/Window_COMP — winop, size menu, winw/winh, justifyoffsetto/display, borders, cursorvisible, vsyncmode, performance, winopen/winclose.
- https://docs.derivative.ca/Base_COMP — externaltox, enableexternaltox, enableexternaltoxpulse, reloadcustom/builtin, savebackup, ext0object, clone.
- https://docs.derivative.ca/Box_SOP — sizex/sizey/sizez, t, s.
- https://docs.derivative.ca/Phong_MAT — diff/emit/amb parameter names, applypointcolor.
- https://docs.derivative.ca/Audio_Device_In_CHOP — active, driver, device, rate, bufferlength; audiodeviceinCHOP class.
- https://docs.derivative.ca/Audio_Spectrum_CHOP — mode, fftsize, frequencylog, highfreqboost, outputmenu, outlength; output length/Hz mapping.
- https://docs.derivative.ca/Analyze_CHOP — function menu names (rmspower, ...).
- https://docs.derivative.ca/Math_CHOP — chanop/chopop menus, preoff/gain/postoff, ranges.
- https://docs.derivative.ca/Lag_CHOP — lag1/lag2/overshoot.
- https://docs.derivative.ca/Select_CHOP — channames, renamefrom/renameto.
- https://docs.derivative.ca/Rename_CHOP — renamefrom/renameto, pattern example.
- https://docs.derivative.ca/Pattern_CHOP — wavetype menu, ramp is 0-1, from/to range semantics.
- https://docs.derivative.ca/Perform_CHOP — output channel names.
- https://docs.derivative.ca/Optimize — bottleneck method, cooking, Python, GPU and render tips, Probe, Perform CHOP + Trail.
- https://docs.derivative.ca/Kinect_Azure_TOP — platform, image types, parameters, companion OPs.
- https://docs.derivative.ca/Kinect_TOP — Kinect v1/v2 support, SDK, image types.
- https://docs.derivative.ca/OAK_Device_CHOP — TDOAK/depthai, createPipeline, TD 2025.33xxx+.
- https://docs.derivative.ca/OSC_In_CHOP — port/protocol/netaddress/oscaddressscope/queued, naming example.
- https://docs.derivative.ca/Video_Device_In_TOP — driver menu names, signalformat, OS notes.
- https://docs.derivative.ca/Projection_Mapping — list of mapping tools (Kantan, Kantan UV Helper, camSchnappr, projectorBlend, Stoner, quadReproject, sweetSpot, kinectCalibration, Scalable Display, VIOSO).
- https://docs.derivative.ca/Palette:kantanMapper — Kantan Mapper 2 usage, shapes, softedge, output window, folder inconsistency.
- https://docs.derivative.ca/Palette:stoner — keystone + grid warp, displacement map for Remap TOP, Project COMP storage.
- https://docs.derivative.ca/Palette:camSchnappr — >= 6 points, OpenCV calibration, data stored in camera, Mapping folder.
- https://docs.derivative.ca/Palette:projectorBlend — NxM blending parameters and workflow.
- https://docs.derivative.ca/Palette:sweetSpot — trompe-l'oeil workflow.

## Derivative announcements / repos
- https://derivative.ca/community-post/2025-official-update/73153 — 2025 Official: POPs headline, Python 3.11.10, TDI Library, Thread Manager, tdPyEnvManager, GPU memory and macOS requirements.
- https://derivative.ca/community-post/derivative-tdmcp-mcp-server-touchdesigner-beta/75406 — official TDMCP beta announcement (single .tox, 26 tools, build requirement, clients).
- https://github.com/TouchDesigner/TDMCP — install steps, endpoint 127.0.0.1:13316/mcp, Claude Code command, license.
- https://github.com/TouchDesigner/TDMCP/blob/main/docs/component.md — full 26-tool list, component parameters, skills directories.
- https://github.com/TouchDesigner/TDMCPSkills — skills plugin install commands.

## Community MCP servers
- https://github.com/8beeeaaat/touchdesigner-mcp — tools, prompts, compatibility, npm package, port 9981.
- https://raw.githubusercontent.com/8beeeaaat/touchdesigner-mcp/main/docs/installation.md — installation steps (tox placement, npx commands, plugin route, Docker/HTTP).
- https://github.com/Pantani/tdmcp — MindDesigner/tdmcp: bridge on port 9980, security env vars, install routes.

## Other
- https://github.com/torinmb/mediapipe-touchdesigner — MediaPipe plugin features, install, outputs, license.
- https://nvoid.gitbooks.io/introduction-to-touchdesigner/content/Outputting-Content-for-Deployment-and-Performance/10-3-Creating-an-Output-Raster.html — single Window COMP spanning raster for multiple projectors.
- https://interactiveimmersive.io/blog/touchdesigner-resources/tips-for-working-with-projectors-and-touchdesigner/ — Perform mode, Stoner/Kantan/camSchnappr/projectorBlend/sweetSpot overview.
- https://github.com/dylanroscover/Embody — externalising COMPs/DATs to files for git.
- https://brendandawes.com/blog/1279-touchdesigner-git — lightweight "write DAT code on save" git approach.
- https://rvirmoors.github.io/ccia/touchdesigner-and-python — CHOP Execute `onValueChange(channel, sampleIndex, val, prev)` and DAT Execute signatures.
- https://d3nc4x5w0tphxs.cloudfront.net/blog/2016-07-06-python-in-td-executes — Matthew Ragan on Execute DAT families (older callback names).
- https://learn.derivative.ca/courses/100-fundamentals/lessons/103-chops-working-with-signals/topic/working-with-single-sample-chops/ — single-sample CHOP usage (opened; no callback signatures there).
- https://gist.github.com/controversial/009ddbfedef2aa0f932c1c9ea03ff516 — Script CHOP onSetupParameters/onCook signatures.
