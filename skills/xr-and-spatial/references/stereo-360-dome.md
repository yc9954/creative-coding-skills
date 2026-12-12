# 360 / stereo / dome formats

Conventions in `examples/spherical.py` (same as Paul Bourke's cubemap pages): right-handed, +y up, front = +z,
x to the right. Equirect: `lon = 2 pi (u+0.5)/W - pi`, `lat = pi/2 - pi (v+0.5)/H`, centre column = front.
Engines differ (three.js cameras look down -Z) - render the coloured axis markers of `spherical.scene()` once in
your engine and compare before trusting orientation.

## Equirectangular <-> cubemap (`examples/equirect_cubemap.py`)
- Each output pixel -> unit ray -> sample the source (inverse mapping, never splat). Bilinear with horizontal
  wrap for equirect; pick the cube face by the dominant axis and divide by it.
- Sizes: face = equirect width / 4 (2048x1024 <-> 512^2 faces), Bourke's defaults. Equirect wastes pixels at the
  poles; cubemaps are more uniform; equi-angular cubemaps (EAC) are more uniform still.
- Anti-alias with 2-3x supersampling (Bourke: AA level 2 default, 3 is plenty). With bilinear GPU sampling, give
  each face a 1-pixel border copied from its neighbours or seams appear.
- Measured: equirect -> cube vs analytic cube mean 0.44/255 (p99 11/255 at the sharp ground horizon); cube ->
  equirect round trip mean 0.42/255.

## Fisheye domemaster (`examples/domemaster.py`)
- Angular (equidistant) fisheye: distance from centre is proportional to the angle from the view axis;
  180 deg = half the environment on a circle; pixels outside r > 1 are black. Image is square.
- Formula: `theta = r * fov/2`, `d = cos theta * fwd + sin theta (cos phi * right + sin phi * up)`.
- Domes: flat planetarium = optical axis at the zenith; tilted domes tip the axis toward the audience's front
  (`--tilt`). This example puts the front at the image top; many theatres want it at the bottom -
  rotate 180 deg (`np.rot90(img, 2)`), never mirror. Ask the venue for their spec (resolution, tilt, orientation).
- Production path: render a cubemap or equirect per frame, convert to fisheye (`domemaster_from_equirect.png`
  differs from direct rendering by 0.05/255 mean). Supersample - dome masters are viewed huge.

## Stereo: DIBR, anaglyph, side by side (`examples/stereo_anaglyph.py`)
- From colour + depth: disparity `B * z0 / z` minus a zero-parallax offset; shift each eye by +-disparity/2,
  far-to-near so near pixels win, fill disocclusions from the background side. Positive (crossed) disparity =
  in front of the screen. Keep background disparity small (< ~1-3 % of width) for comfortable viewing.
- Anaglyph: simple colour anaglyph = R from left, G+B from right (strong retinal rivalry on saturated reds).
  Dubois least-squares red/cyan: convert sRGB to linear, `clip(L @ DL.T) + clip(R @ DR.T)`, back to sRGB, with
  `DL = [[.437 .449 .164] [-.062 -.062 -.024] [-.048 -.050 -.017]]`,
  `DR = [[-.011 -.032 -.007] [.377 .761 .009] [-.026 -.093 1.234]]` (designed for red/cyan glasses).
- Measured: OpenCV SGBM on the generated pair recovers -12 / 0 / 12 / 24 px for the 6 / 3 / 2 / 1.5 m layers (exact).

## VR180 and 360 stereo (`examples/vr180_stereo.py`)
- VR180: per eye a 180x180 deg equirect half, packed side by side (left | right); 360 stereo is usually
  top-bottom. Vimeo accepts VR180/360 as Spherical Video V2, side-by-side or top-bottom, mono or stereo, plus
  Apple's APMP variants; Apple spatial video is MV-HEVC stereo.
- Metadata is required: YouTube asks you to inject it with your editing app or a script (it links Google's
  spatial-media tools for 360 and a VR180 resource); 360/180 playback can take a while to appear after upload.
- Two fixed eye positions are only right looking forward; for full 360 stereo render omni-directional stereo
  (eye offset per column) - your renderer's ODS/"stereo equirect" camera does this.
- Measured: sphere angular disparities 1.83 / 0.94 / 1.96 / 0.54 deg (2.0 / 3.7 / 1.6 / 6.5 m, IPD 64 mm)
  match the eye geometry within 0.0034 deg (1/50 px at 1024 px per 180 deg).

## Spatial audio (`examples/spatial_math.js`, `examples/spatial-audio.html`)
- `new PannerNode(ctx, {panningModel: 'HRTF', distanceModel, refDistance, rolloffFactor, maxDistance,
  coneInnerAngle, coneOuterAngle, coneOuterGain})`; position/orientation are AudioParams (`positionX.value` or
  `setTargetAtTime` to avoid zipper noise). Listener: `ctx.listener.positionX/forwardX/upX...`, default facing -Z.
- 'equalpower': azimuth folded to the front half, `x = (az + 90) / 180`, `gL = cos(pi/2 x)`, `gR = sin(pi/2 x)`
  for mono input (stereo input uses two 90 deg ranges) -> constant power (gL^2 + gR^2 = 1); a naive linear pan
  dips -3.01 dB at centre. HRTF adds elevation and front/back cues; use headphones and broadband sounds.
- Distance gains: linear `1 - rolloff (d - ref)/(max - ref)`, inverse `ref / (ref + rolloff (max(d, ref) - ref))`
  (default), exponential `(max(d, ref)/ref)^-rolloff`. Spatialisation sounds a bit different per browser.
- In WebXR scenes, attach a PannerNode per sound source and copy the XR camera pose into the listener each frame
  (`examples/spatial-audio.html` shows the plain Web Audio version).
