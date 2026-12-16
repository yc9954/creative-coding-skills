# Slit-scan and time displacement

A clip is an x-y-t volume. Slit-scan cuts it along a plane (or any surface) that is not "one moment".
Example with checks: `examples/slit_scan.py` (`--selftest`, `--video clip.mp4 --strip out.png --x 320`).

## Variants
- **Strip photograph / photo finish**: one column x0 from every frame, placed side by side, so x is time.
  `strip = np.swapaxes(frames[:, :, x0], 0, 1)`. Still things become horizontal streaks; a subject crossing
  the slit at v px/frame is `width / v` columns wide (slow = wide); its front reaches the slit first, so it
  appears at the left of its patch: things moving right come out mirrored, things moving left do not.
  The column where a subject first appears is the frame it crossed the line (a photo finish).
- **Moving slit** (Achituv, *Pixel Present*): the sampled column moves one pixel per frame; same as a delay
  map that grows along x.
- **Time displacement** (Rybczynski delayed "each frame by one line"; per-pixel time maps in later mirrors):
  `out(y, x) = frames[t - D(y, x)](y, x)`. D = k*y is a rolling shutter: a bar moving v px/frame leans
  -v*k px per row (measured -1.500 for v 3, k 0.5), straight propeller blades bend. D = k*radius gives rings
  of time; any greyscale image (a face, a gradient, a noise field) works as D.
- **Rolling shutter** of CMOS cameras does the D = k*y case by accident, one row after another.

## Implementation notes
- Whole clip in memory: fancy indexing `frames[t - D, yy, xx]`, vectorised, no loops.
- Live camera: a ring buffer of `max(D) + 2` frames; read slot `(t - D) % size` (`SlitScanner`). Memory is
  the limit: 1280x720 RGB is 2.8 MB per frame, so 120 frames of delay is ~330 MB. Downscale or keep D small.
- Fractional D: blend frames floor and floor + 1. Rounding leaves visible seams where the delay steps.
- Before the buffer fills, hold the first frame (or show black); the output only means something after
  max(D) frames.
- Lock camera exposure and gain: autogain makes "glow" bands that the time axis stretches into stripes.
- In p5.js: keep an array of `createGraphics` / pixel arrays and `copy()` one column per frame into a
  canvas (the classic 15-line sketch); in a shader: put recent frames in a 2D texture array or atlas and
  sample the layer from a delay texture. (Not run here: no browser or GPU.)

## Works to look at
Trumbull's Stargate sequence in *2001* (1968), Elliott's *Video Streamer* (1992), Iwai's *Another Time,
Another Space* (1993), Reinhart and Wildrich's *tx-transform* (1998), Achituv's *Pixel Present* (1998),
Fels, Mase and Lee's *Video Cubism* (1999), Jenkins's Processing *Slit Camera* (2004). Golan Levin's
catalogue lists many more.
