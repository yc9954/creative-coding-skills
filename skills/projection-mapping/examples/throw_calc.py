"""Projector placement calculator for table / surface mapping.
throw ratio R = distance / image width. Prints image size, pixel density and suggested
lumens for a target brightness. Example: overhead projector for a 180x90 cm dining table.
Run: python3 examples/throw_calc.py --width-cm 180 --ratio 1.2 --res 1920x1200 --lumens 4800"""
import argparse, math
ap = argparse.ArgumentParser()
ap.add_argument('--width-cm', type=float, default=180)
ap.add_argument('--ratio', type=float, default=1.2, help='throw ratio = distance / width')
ap.add_argument('--res', default='1920x1200')
ap.add_argument('--lumens', type=float, default=4800, help='ANSI lumens (spec sheet)')
ap.add_argument('--distance-cm', type=float, help='solve ratio needed for a fixed ceiling height instead')
a = ap.parse_args()
pw, ph = map(int, a.res.lower().split('x'))
w = a.width_cm
h = w * ph / pw
if a.distance_cm:
    ratio = a.distance_cm / w; dist = a.distance_cm
else:
    ratio = a.ratio; dist = ratio * w
area_m2 = (w / 100) * (h / 100)
lux = a.lumens / area_m2             # illuminance on the surface if the whole image is white
print(f'image: {w:.1f} x {h:.1f} cm  (aspect {pw}:{ph})')
print(f'throw ratio {ratio:.2f} -> lens-to-surface distance {dist:.1f} cm')
print(f'pixel density: {pw / w:.2f} px/cm  ({pw / w * 2.54:.1f} ppi), one pixel = {w / pw * 10:.2f} mm')
print(f'surface illuminance at full white: {lux:,.0f} lux over {area_m2:.2f} m^2')
print('compare with the ambient lux you measure on the table: projected white should sit well above it')
if ratio < 0.4: print('note: short-throw territory (ratio < 0.4)')
assert abs(dist / w - ratio) < 1e-9
