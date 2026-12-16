#!/usr/bin/env python3
"""Checks Tesseract.js output against the poster's ground truth and draws the gallery image.

usage: check_ocr.py truth.json ocr.json poster.png out.png report.json
ocr.json holds passes keyed by name (see run_ocr.sh): raw, raw_again, flat, rot270.
Prints PASS/FAIL per check and exits 1 if any check fails.
"""
import json
import re
import sys

from PIL import Image, ImageDraw, ImageFont

truth_path, ocr_path, poster_path, out_png, report_path = sys.argv[1:6]
truth = json.load(open(truth_path))
ocr = json.load(open(ocr_path))
W, H = Image.open(poster_path).size


def norm(t):
    return re.sub(r"[^a-z]", "", t.lower())


def box(w):
    b = w["bbox"]
    return [b["x0"], b["y0"], b["x1"], b["y1"]]


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0.0


def unrotate(b):
    """Box from the poster rotated by PIL rotate(270, expand=True) (90 degrees clockwise) back to poster pixels."""
    u0, v0, u1, v1 = b
    return [v0, H - u1, v1, H - u0]


def match(words, t, conv=lambda b: b):
    """Best word whose text equals the truth word and whose box overlaps it; returns (word, iou) or (None, 0)."""
    best = (None, 0.0)
    for w in words:
        if norm(w["text"]) == t["text"]:
            j = iou(conv(box(w)), t["box"])
            if j > best[1]:
                best = (w, j)
    return best


passes = {k: v["words"] for k, v in ocr["passes"].items()}
results, report = [], {"ms": {k: v["ms"] for k, v in ocr["passes"].items()}}


def check(name, ok, detail):
    results.append(ok)
    report[name] = detail
    print(f"  {name}: {detail} -> {'PASS' if ok else 'FAIL'}")


clean = [t for t in truth if t["kind"] == "clean"]
ladder = [t for t in truth if t["kind"].startswith("ink")]
rotated = [t for t in truth if t["kind"] == "rotated"][0]

raw_clean = [match(passes["raw"], t) for t in clean]
read = sum(1 for w, j in raw_clean if w and j >= 0.8)
check("raw_clean_words", read == len(clean),
      f"{read}/{len(clean)} read with box IoU >= 0.8 (min IoU {min(j for _, j in raw_clean):.2f})")

raw_ladder = {t["kind"]: bool(match(passes["raw"], t)[1] >= 0.5) for t in ladder}
flat_ladder = {t["kind"]: bool(match(passes["flat"], t)[1] >= 0.5) for t in ladder}
check("raw_misses_faint_ink", not all(raw_ladder.values()),
      "raw pass read " + ", ".join(k for k, v in raw_ladder.items() if v) + " only")
check("flattened_reads_all_ink", all(flat_ladder.values()),
      f"flat-field pass read {sum(flat_ladder.values())}/{len(ladder)} ladder words")
flat_clean = sum(1 for t in clean if match(passes["flat"], t)[1] >= 0.8)
check("flattened_keeps_clean_words", flat_clean >= len(clean) - 2, f"{flat_clean}/{len(clean)} clean words still read")

sig = lambda ws: [(w["text"], round(w["confidence"], 3), tuple(box(w))) for w in ws]
check("deterministic", sig(passes["raw"]) == sig(passes["raw_again"]), f"{len(passes['raw'])} words, same text, confidence and boxes twice")

raw_rot = match(passes["raw"], rotated)[1]
w270, j270 = match(passes["rot270"], rotated, unrotate)
# Tesseract's word box spans the full line height (44 px here) while the truth box is the 30 px of drawn ink,
# so for the rotated word the test is that the mapped-back box covers the drawn word, not IoU >= 0.8.
cover = 0.0
if w270:
    b, t = unrotate(box(w270)), rotated["box"]
    cover = max(0, min(b[2], t[2]) - max(b[0], t[0])) * max(0, min(b[3], t[3]) - max(b[1], t[1])) / (
        (t[2] - t[0]) * (t[3] - t[1]))
check("rotated_word_needs_rotation", raw_rot == 0 and w270 is not None and cover >= 0.95 and j270 >= 0.6
      and w270["confidence"] >= 90,
      f"upright pass: not read; 270-degree pass: '{w270['text'] if w270 else None}' conf "
      f"{w270['confidence'] if w270 else 0:.0f}, mapped box covers {cover:.0%} of the drawn word (IoU {j270:.2f})")

truth_texts = {t["text"] for t in truth}
extra = [w["text"] for w in passes["raw"] if norm(w["text"]) not in truth_texts]
report["raw_unmatched_tokens"] = extra
print(f"  raw pass extra tokens (texture or faint ink read as symbols): {extra}")

# gallery image: poster dimmed, ground truth in grey, detections coloured by pass and confidence
img = Image.open(poster_path).convert("RGB")
img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.35)
d = ImageDraw.Draw(img)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
for t in truth:
    d.rectangle(t["box"], outline=(170, 170, 170), width=1)


def conf_colour(c):
    return (20, 150, 60) if c >= 90 else (220, 140, 0) if c >= 70 else (210, 40, 40)


for w in passes["raw"]:
    b = box(w)
    d.rectangle(b, outline=conf_colour(w["confidence"]), width=3)
    d.text((b[0], b[3] + 1), f"{w['text']} {w['confidence']:.0f}", fill=conf_colour(w["confidence"]), font=font)
for t in ladder:
    w, j = match(passes["flat"], t)
    if w and not raw_ladder[t["kind"]]:
        b = box(w)
        d.rectangle(b, outline=(40, 90, 220), width=3)
        d.text((b[0], b[3] + 1), f"{w['text']} {w['confidence']:.0f} (flat-field)", fill=(40, 90, 220), font=font)
if w270:
    b = unrotate(box(w270))
    d.rectangle(b, outline=(150, 50, 190), width=3)
    d.text((b[0] - 110, b[3] + 2), f"{w270['text']} {w270['confidence']:.0f} (rotated)", fill=(150, 50, 190), font=font)
legend = [((20, 150, 60), "raw, conf >= 90"), ((220, 140, 0), "raw, 70-90"), ((210, 40, 40), "raw, < 70"),
          ((40, 90, 220), "only after flat-field"), ((150, 50, 190), "only after 270 rotation"), ((170, 170, 170), "ground truth")]
x = 40
for col, label in legend:
    d.rectangle([x, H - 30, x + 14, H - 16], fill=col)
    d.text((x + 20, H - 32), label, fill=(30, 30, 30), font=font)
    x += 30 + int(d.textlength(label, font=font))
img.save(out_png)
json.dump(report, open(report_path, "w"), indent=1)
sys.exit(0 if all(results) else 1)
