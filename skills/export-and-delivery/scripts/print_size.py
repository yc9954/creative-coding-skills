"""Pixels needed for print: px = inches * dpi (mm / 25.4 * dpi). Also the reverse.
usage: python3 print_size.py --size-mm 297x420 --dpi 300     (A3 at 300 dpi)
       python3 print_size.py --px 4000x5000 --dpi 300         (largest print at 300 dpi)"""
import argparse
ap = argparse.ArgumentParser(); ap.add_argument('--size-mm'); ap.add_argument('--px'); ap.add_argument('--dpi', type=float, default=300)
a = ap.parse_args()
if a.size_mm:
    w, h = map(float, a.size_mm.lower().split('x'))
    pw, ph = round(w / 25.4 * a.dpi), round(h / 25.4 * a.dpi)
    print(f'{w:g} x {h:g} mm at {a.dpi:g} dpi -> {pw} x {ph} px ({pw * ph / 1e6:.1f} MP)')
if a.px:
    pw, ph = map(int, a.px.lower().split('x'))
    print(f'{pw} x {ph} px at {a.dpi:g} dpi -> {pw / a.dpi * 25.4:.1f} x {ph / a.dpi * 25.4:.1f} mm')
