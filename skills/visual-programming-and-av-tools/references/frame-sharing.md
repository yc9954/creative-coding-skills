# Sharing frames between apps: Syphon, Spout, NDI

| | Syphon | Spout | NDI |
|---|---|---|---|
| Platform | macOS | Windows | any, over an IP network |
| How | GPU texture shared between apps on one machine | GPU texture shared between apps on one machine | video/audio streams over IP (with codecs) |
| Latency | near zero (same GPU) | near zero (same GPU) | network + codec latency |
| Use when | p5/oF/TouchDesigner → MadMapper/Resolume on one Mac | Unity/TouchDesigner/Processing → Resolume on one PC | sending a render from one machine to a media server or another machine |

- Spout lists Resolume, Max, Processing, MadMapper and TouchDesigner among supporting apps; Syphon is
  the macOS counterpart for frame sharing between applications.
- From code: openFrameworks (ofxSyphon / ofxSpout addons), Processing (Syphon / Spout libraries),
  TouchDesigner (Syphon Spout In/Out TOPs, NDI In/Out TOPs), Unity (Keijiro's KlakSyphon / KlakSpout /
  KlakNDI). A browser cannot publish Syphon/Spout; capture the window in OBS or render natively instead.
- Match resolution and frame rate at both ends, and send straight (not premultiplied) alpha only if the
  receiver expects it.
- Runnable model of the sender/receiver handshake (no GPU, no Spout): `examples/frame_sharing/memshare.py`
  passes frames between two Python processes through shared memory with Spout's rules for names, the active
  sender, frame counting, resize ("updated") and closing. Real Spout shares a DirectX texture by handle and only
  falls back to a CPU memory share; the layout there is ours, so it will not talk to Spout apps.
