"""Cross-check the JS panner math (test_spatial_math.mjs output) with an independent numpy version, compare
equal-power vs linear panning (linear dips -3 dB in power at centre), and plot gains + distance curves.
Usage: python3 pan_law_plot.py <pan.json> <outdir>  -> pan_law.png, pan_report.json"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

j = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
az = np.array(j["az"], float)
fold = np.where(az < -90, -180 - az, np.where(az > 90, 180 - az, az))
x = (fold + 90) / 180
gl, gr = np.cos(np.pi / 2 * x), np.sin(np.pi / 2 * x)
diff = max(np.abs(gl - j["gl"]).max(), np.abs(gr - j["gr"]).max())
lin_l, lin_r = 1 - x, x                                     # naive linear pan for comparison
power_eq = gl ** 2 + gr ** 2
power_lin_db = 10 * np.log10(lin_l ** 2 + lin_r ** 2)
rep = {"js_vs_numpy_max_abs_diff": float(diff), "equal_power_power_range": [float(power_eq.min()), float(power_eq.max())],
       "linear_pan_centre_power_db": float(power_lin_db[az == 0][0])}
json.dump(rep, open(os.path.join(out, "pan_report.json"), "w"), indent=1); print(json.dumps(rep))

W, H, P = 900, 420, 40                                      # plot: left = gains vs azimuth, right = distance
im = Image.new("RGB", (W, H), (250, 250, 247)); d = ImageDraw.Draw(im)
def poly(xs, ys, x0, x1, y0, y1, col, xr, yr):
    pts = [(x0 + (a - xr[0]) / (xr[1] - xr[0]) * (x1 - x0), y1 - (b - yr[0]) / (yr[1] - yr[0]) * (y1 - y0)) for a, b in zip(xs, ys)]
    d.line(pts, fill=col, width=3)
for (x0, x1, title) in [(P, 520, "equal-power gains vs azimuth (deg)"), (580, W - 20, "distance models (1..20 m)")]:
    d.rectangle([x0, P, x1, H - P], outline=(120, 120, 120)); d.text((x0, 12), title, fill=(30, 30, 30))
poly(az, gl, P, 520, P, H - P, (40, 90, 200), (-180, 180), (0, 1.1))
poly(az, gr, P, 520, P, H - P, (210, 70, 50), (-180, 180), (0, 1.1))
poly(az, power_eq, P, 520, P, H - P, (30, 30, 30), (-180, 180), (0, 1.1))
poly(az, lin_l ** 2 + lin_r ** 2, P, 520, P, H - P, (150, 150, 150), (-180, 180), (0, 1.1))
dist = 1 + np.arange(50) * 0.4
for k, col in [("inverse", (40, 90, 200)), ("linear", (210, 70, 50)), ("exponential", (40, 160, 90))]:
    poly(dist, j[k], 580, W - 20, P, H - P, col, (1, 20.6), (0, 1.05))
d.text((P + 6, H - P + 8), "blue L, red R, black L^2+R^2 (=1), grey = linear pan power", fill=(60, 60, 60))
d.text((586, H - P + 8), "blue inverse, red linear (max 20), green exponential (rolloff 0.5)", fill=(60, 60, 60))
im.save(os.path.join(out, "pan_law.png"))
