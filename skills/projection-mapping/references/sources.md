# Sources actually opened for this skill
- Paul Bourke, "Edge blending using commodity projectors": https://paulbourke.net/miscellaneous/edgeblend/
- Wikipedia, "Throw (projector)": https://en.wikipedia.org/wiki/Throw_(projector)
- OpenCV, "Capture Gray code pattern tutorial" (structured_light; 1024x768 needs 40 patterns + 2 shadow masks): https://docs.opencv.org/4.x/db/d56/tutorial_capture_graycode_pattern.html
- Panasonic case study, Le Petit Chef: https://eu.connect.panasonic.com/gb/en/case-studies/bringing-visual-mapping-restaurant-table-le-petit-chef
- Derivative, TouchDesigner projectorBlend palette component: https://derivative.ca/UserGuide/Palette:projectorBlend

Everything numeric in the examples (homography error, blend sum, Gray-code recovery error) is
computed by the code here, not quoted from a source.

Lightform workflow (`examples/lightform_scan.py`, the Lightform section of tools.md):
- Lightform home page (product line, Scan / Create / Publish, closure notice): https://lightform.com/
- Lightform blog, "Top 5 things to know about Lightform projected AR" (visible structured light, scan timing, projector-camera stereo, colour + depth selection): https://lightform.com/blog/top-5-things-to-know-about-lightform-projected-ar
- SIGGRAPH 2018 Labs, Factura, "Lightform" (dense correspondence after Yamazaki et al. 2011, projector image, Canny "TRON" effect, magic wand style tools, Shadertoy GLSL): https://history.siggraph.org/wp-content/uploads/2022/06/2018-Labs-Factura_Lightform.pdf
- awesome-creative-coding, Lightform entry: https://github.com/terkelg/awesome-creative-coding
- MadMapper, "Mesh Warping" guide (PDF): Perspective checkbox, Alt+click to add a warp point, Delete and Remove Horizontal/Vertical, a grid from subdivision counts, the Bezier checkbox with tangent handles that can be unlinked (breaks continuity), Precision adds polygons, masks: https://madmapper.com/files/05-Mesh%20Warping.pdf
- Resolume, "Output Transformation": Arena only; Transform vs Edit Points; four large corner points for perspective, four smaller points for Linear warping with extra points, Bezier mode with two handles per point, poly slice limits: https://resolume.com/article/52
  Neither page gives the warp maths; `examples/mesh_warp.py` is our own model.
