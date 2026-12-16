# Oscilloscope music (drawing with stereo audio)

A scope in XY mode moves its dot with two signals at once: left channel to the X deflection, right
channel to Y. Feed it a stereo file and every sample becomes a point; the beam draws straight between
samples, so a fast-moving dot reads as a line. The same file is also the music.

## Rules of thumb (each one measured in `examples/oscilloscope_music.py`)
- **Pitch = redraw rate.** A figure of N samples repeated at sample rate SR sounds at SR / N Hz, with
  harmonics at its multiples. 400 samples at 48 kHz is a 120 Hz tone; more detail per frame means a lower
  note or a flickering picture.
- **Lissajous figures.** Sine on X, sine on Y: the frequency ratio sets the lobes, the phase sets the
  shape (at 2:3 a phase of pi/4 on X gives the full figure, while pi/2 folds the curve back onto
  itself). The figure repeats after 1/gcd(fx, fy) seconds.
- **Brightness is dwell time.** The glow at a spot is the time the beam spends there. Spread samples by
  arc length (constant speed) or a short segment drawn with as many samples as a long one glows many times
  brighter (20x vs 1.1x in our square-and-diagonal test).
- **There is no blanking.** Audio has no Z channel to switch the beam off, so moves between strokes show.
  Order strokes to shorten travel (greedy nearest end, reversing strokes), and give each move only 1-2
  samples so it glows faintly. For a wireframe, route along the edges and redraw some of them instead of
  jumping (the cube needs 15 edge moves for 12 edges).
- **Keep frames centred.** Most sound-card outputs are AC-coupled, which acts like a high-pass: a figure
  drawn off centre slides back to the middle. Shift each frame to zero mean and move figures with
  low-frequency changes slower than the coupling allows, or use a DC-coupled interface.
- **3D and animation.** Project 3D points per frame (rotate, perspective divide) and change the frame a
  little each redraw; the scope's persistence blends a few frames.

## Tools
- Audacity can generate two-channel tones; Blender models can be turned into scope audio with OsciStudio
  (Jerobeam Fenderson and Hansi Raber, paid); Raber's free oscilloscope simulator plays WAV/FLAC/MP3 files
  as a scope picture (names from the EE World FAQ, not run here).
