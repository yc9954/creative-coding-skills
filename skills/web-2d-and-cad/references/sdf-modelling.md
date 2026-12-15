# Form from function: F3-style SDF modelling to printable meshes

F3 ("Form From Function", Reza Ali, on the Mac App Store from 2016 until December 2020) modelled 3D
forms with signed distance functions instead of polygons: combine, subtract and intersect, plus blends,
morphs between shapes and regions with different materials, in a live coding environment with
immediate feedback and a GPU renderer, exporting OBJ and STL for rendering tools and 3D printing.
Its author names Processing, OpenSCAD and Bret Victor's "Inventing on Principle" as influences, and
says plainly that code as an interface is not great for most people, so documentation and support
matter. F3 is no longer sold and needs macOS, so `examples/f3_sdf/f3.py` is our own engine on the
same model (NumPy only).

## Scene file

```python
PARAMS = {'morph': 0.35, 'twist': 1.2, 'wall': 0.045}
BOUNDS = 1.3                      # meshing box is [-BOUNDS, BOUNDS]^3
def scene(P, f3):
    body = f3.twist(f3.morph(f3.box([0.62, 0.85, 0.62], r=0.18), f3.sphere(0.85), P['morph']), P['twist'])
    return f3.shell(body, P['wall']) - f3.move(f3.box([2, 0.5, 2]), 0, 1.2, 0)
```

`--set morph=0.8` overrides a parameter from the command line; `--watch` re-runs the file every time it
is saved and keeps running through errors while you type (the live-coding loop).

## Operators

| Operator | Field | Note |
|---|---|---|
| `a \| b`, `a - b`, `a & b` | min(a,b), max(a,-b), max(a,b) | exact outside, a bound inside |
| `blend(a, b, k)` | polynomial smooth min, radius k | adds material where shapes meet |
| `morph(a, b, t)` | (1-t)a + tb | t=0 is a, t=1 is b exactly |
| `shell(s, t)` | \|s\| - t | hollow wall of thickness 2t |
| `twist(s, k)` | rotate by k*y, divided by sqrt(1+(1.5k)^2) | not distance preserving: scale by a Lipschitz bound or the tracer overshoots |
| `gyroid(scale, t)` | (\|g\| - t) / (1.733 scale) | implicit, divided by its gradient bound |
| `paint(s, m)` | same d, material m | union/blend keep the nearer shape's material |

## Meshing (what made it watertight)

- Marching tetrahedra on a regular grid, each cube split into 6 tetrahedra around one main diagonal.
  Neighbouring cubes then cut their shared face along the same diagonal, so triangles meet edge to edge.
  Mirroring the split in every other cube (the control in the self-test) leaves tens of thousands of
  open edges.
- Vertices sit on grid edges and are keyed by the two grid points, so they are shared exactly; no
  position welding is needed.
- Orientation comes from the tetrahedron (normal from the inside corner towards the outside corner),
  measured on edge midpoints. Orienting by the field gradient at the triangle centre failed at sharp
  CSG creases (box minus sphere: 3888 reversed edges), and using the interpolated vertices failed on
  near-degenerate triangles (torus).
- Grid values exactly 0 are nudged to 1e-12 so no vertex lands on two edges at once.
- Thin features (lattice struts) change topology with resolution: the vessel's Euler number is -66 at
  res 80 and -10 at res 96. Check the printable minimum feature against the grid step (2 BOUNDS / res).

## Export

- STL is ASCII and rotated to z-up for slicers; OBJ stays y-up with one `g`/`usemtl` group per material
  and a `.mtl` with diffuse colours.
- Re-check any STL with `scripts/stl_tool.py` (watertight, orientation, Euler, volume, preview).

## Untested here

F3 itself, its GPU renderer and material handling, and slicing or printing the exported meshes.
