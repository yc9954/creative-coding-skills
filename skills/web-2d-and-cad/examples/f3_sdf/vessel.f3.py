# F3-style scene: a twisted vessel. Edit and save while `f3.py vessel.f3.py --watch --png v.png` runs.
# Written for this repo; uses only the shapes and operators in f3.py.
PARAMS = {'morph': 0.35, 'twist': 1.2, 'wall': 0.045, 'blend': 0.12, 'lattice': 1.0}
BOUNDS = 1.3          # half size of the meshing box

def scene(P, f3):
    # body: halfway between a rounded box and a sphere, twisted around the vertical axis
    body = f3.morph(f3.box([0.62, 0.85, 0.62], r=0.18), f3.sphere(0.85), P['morph'])
    body = f3.twist(body, P['twist'])
    vessel = f3.shell(body, P['wall'])                                # hollow wall
    vessel = vessel - f3.move(f3.box([2, 0.5, 2]), 0, 1.2, 0)          # open top
    vessel = vessel - f3.move(f3.box([2, 0.5, 2]), 0, -1.32, 0)        # flat bottom cut
    floor = f3.move(f3.cylinder(0.5, P['wall']), 0, -0.78, 0)         # closes the bottom
    vessel = vessel | (floor & body)
    # gyroid band around the waist in a second material, blended into the wall
    band = f3.paint(f3.gyroid(9.0, 0.35) & f3.shell(body, 0.11) & f3.move(f3.box([2, 0.16, 2]), 0, -0.05, 0), 1)
    if P['lattice'] > 0.5:
        vessel = f3.blend(vessel, band, 0.02)
    # foot ring and rim in a third material
    foot = f3.paint(f3.move(f3.torus(0.46, 0.07), 0, -0.8, 0), 2)
    return f3.blend(vessel, foot, P['blend'])
