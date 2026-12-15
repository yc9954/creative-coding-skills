# AsyncGraphics and PixelKit (Swift, Metal)

Two MIT-licensed Swift libraries by Anton Heestand for GPU image chains on Apple platforms.
**PixelKit** (node objects called PIXs) was archived on 2025-02-16 and its README points to
**AsyncGraphics**, which is "inspired by PixelKit & RenderKit". Use AsyncGraphics for new work.

**Untested here**: there is no Swift toolchain or Metal GPU in this container, so none of the
Swift below was compiled or run. It is written from the two READMEs (see `sources.md`). The
runnable part of this page is our own NumPy model, `examples/graphics_chain/graphic.py`, which
follows the same chain model and coordinates and is checked by `scripts/check_examples.sh`.

## When to use which
| Need | Pick |
|---|---|
| Live image effects in a SwiftUI / visionOS app, camera in, effects, view out | AsyncGraphics |
| An old project already built on PIX nodes | PixelKit (archived, no new fixes) |
| Same chain idea offline, on Linux, in a test or a batch render | `graphic.py` here |
| Node-based live performance on a Mac | TouchDesigner or Vuo instead (see `choosing.md`) |

## AsyncGraphics model (from its README)
- Platforms: iOS 17, macOS 14, tvOS 17, visionOS 1. Add the Swift package
  `https://github.com/heestand-xyz/AsyncGraphics`.
- The core type is `Graphic`, an image backed by a Metal texture. Content functions make one,
  effect functions return a new one, and both are `async`, so call them with `try await`.
- Function groups in the docs: shapes, visuals (noise, gradients), color effects, space effects
  (blur, displace, transform), layout (stacks, placement), and convert (to and from images,
  pixel buffers, video).
- Getting pixels out: `await graphic.image` gives a platform image.
- Camera input is an async sequence (`Graphic.camera(at: .front)`), iterated with
  `for await`.
- SwiftUI: `AGView` with `AGZStack` / `AGHStack` and shapes like `AGCircle` compose a chain
  declaratively; `GraphicView` shows a finished `Graphic`.
- v4 note from the README: a Codable `Angle` is stored in radians.

Shape of a chain (pattern from the README, not compiled here):

```swift
import AsyncGraphics

let size = CGSize(width: 1000, height: 1000)
let circle: Graphic = try await .circle(radius: 250, backgroundColor: .clear, resolution: size)
let photo: Graphic = try await .image(named: "Kiwi")
let blended: Graphic = try await circle.blended(with: photo, blendingMode: .multiply, placement: .fill)
let image = try await blended.image
```

## PixelKit model (from its README)
- PIX nodes: content PIXs (`CirclePIX`, `NoisePIX`, `CameraPIX`, ...), single-input effects
  (`input`), merger effects (`inputA`, `inputB`), multi-input effects, and outputs
  (`PixelView`, `renderedImage`).
- Blend operators between PIXs: `&` over, `+` add, `*` multiply, `**` power, `%` difference,
  `<>` minimum. When resolutions differ, the default placement is fit.
- Coordinates: the frame's height is 1, the origin is the centre, and y points up (flipped
  from UIKit).
- Bit depth is set globally with `PixelKit.main.render.bits` (8 or 16 bit).

## Our runnable model: `examples/graphics_chain/graphic.py`
Python 3, NumPy, Pillow. Same ideas, not the same API:

```python
from graphic import Graphic
res = (512, 512)
a = Graphic.circle(0.22, res, position=(0, 0.1), color=(1, 0.2, 0.2))   # height = 1, y up
b = Graphic.noise(res, seed=3, octaves=5, colored=True)
out = (a * b).kaleidoscope(8).blurred(0.02)                                # a * b = multiply
out.image(background=(0, 0, 0, 1)).save("out.png")
deep = out.rendered(16)                                                    # uint16 pixels
```

- Content: `color`, `circle`, `rectangle`, `gradient` (vertical, horizontal, radial), `noise`.
- Effects: `blended(other, mode, placement)` with modes over, add, multiply, screen,
  difference, minimum, maximum, subtract and placements fit, fill, center, stretch;
  `blurred`, `levels`, `pixelated`, `edge`, `kaleidoscope`, `offset`.
- Operators as in PixelKit: `&` over, `+` add, `*` multiply, `%` difference (left is the
  bottom layer).
- Every `Graphic` is immutable: pixel arrays are read-only and effects return new objects.
- `python3 graphic.py --selftest` checks the blend maths on constants, fit vs fill, the
  centre-origin y-up coordinates, blur symmetry, 8 vs 16-bit levels, immutability, seeded
  noise and the gallery picture (`gallery/native-frameworks/graphics_chain.png`).

## Gotchas
- PixelKit-style y is up, image rows go down: convert with `y_row = h/2 - v*h`.
- Blur premultiplied alpha or transparent pixels darken soft edges (`graphic.py` does this).
- 8-bit chains band on slow gradients and after many effects; render the chain at 16 bits and
  quantise once at the end.
- AsyncGraphics calls are async: build the chain inside a `Task` and keep the UI on the main
  actor. Not checked here.
