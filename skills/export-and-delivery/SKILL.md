---
name: export-and-delivery
description: Turn creative-coding output into deliverables. PNG frame sequences to MP4 (H.264), WebM (VP9), palette-optimised GIF and ProRes 422 HQ for media servers (Resolume, Millumin, MadMapper), seamless-loop check, repeat-to-length, print pixel sizes from mm and dpi. Use for export, render to video, 영상 내보내기, mp4, gif, loop, 루프, ProRes, deliver to client, print resolution, 인쇄 해상도, social post sizes.
---

# Export and delivery

Needs `ffmpeg` (and `ffprobe`) on PATH, plus Python with numpy + Pillow for the checks.

## Frames → files
```bash
bash scripts/frames2video.sh path/to/frames out/name 30 mp4,webm,gif,prores 1
```
- Frames must be numbered `frame_0000.png ...` (pass a printf pattern like `seq/f_%05d.png` to change).
- `mp4`: H.264, CRF 18, yuv420p, even dimensions, `+faststart`. Plays everywhere, including phones.
- `webm`: VP9 constant quality (crf 32). Good for web pages and `<video>` loops.
- `gif`: two-pass palette (palettegen + paletteuse), capped at 25 fps and 720 px wide. Keep it short.
- `prores`: ProRes 422 HQ, 10-bit 4:2:2 `.mov`. Use for media servers, projection shows and editing.
- Last argument repeats the sequence N times (a 4 s seamless loop → 60 s file with 15).

Renderers in this repo that write frame sequences: `p5js/scripts/render.mjs --frames N --every 1`,
`glsl-shaders/scripts/render.mjs`, `threejs/scripts/render.mjs`, Python examples that save PNGs.

## Seamless loops
- Drive animation from `t = frame / N` (0 ≤ t < 1) and use `sin(2πt)`, `cos(2πt)` or noise sampled
  on a circle. Render frames 0 … N−1, **not** 0 … N (frame N equals frame 0 and causes a stutter).
- Check with `python3 scripts/loopcheck.py frames/`: the seam (last → first) should be no bigger than
  a normal frame step. It compares low-pass copies so fast thin strokes do not hide a cut.

## Print
`python3 scripts/print_size.py --size-mm 297x420 --dpi 300` → 3508 x 4961 px (A3). Render vector
work (`plotter-svg`) as SVG/PDF instead; raster at 300 dpi for close viewing, lower for posters seen
from metres away.

## Delivery checklist
- Name files with piece, seed, size, fps: `flowfield_s42_1920x1080_30fps.mp4`.
- Keep the seed and parameters next to the file (a `.json` or the filename) so it can be re-rendered.
- Projection shows: deliver at the projector's native resolution (often 1920x1200 WUXGA), ProRes or
  the media server's codec, plus a still test pattern.

## Verification status
`bash scripts/verify.sh` (run here, passed): rendered the p5js orbit-loop example to 120 frames,
loopcheck reported seam/step 0.89 (seamless) and flagged cut versions (ratios 5.6 to 7.2); encoded
mp4 (h264), webm (vp9), gif and mov (prores) at 720x720 and confirmed codec and frame counts with
ffprobe (120 frames; gif 100 frames after the 25 fps cap); print_size gives 3508 x 4961 for A3 at 300 dpi.
**Not tested:** playback in Resolume/Millumin/MadMapper, HAP/NotchLC codecs (not in this ffmpeg build check).
