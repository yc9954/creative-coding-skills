#!/usr/bin/env python3
"""Makes a test poster for OCR with known words and boxes (ground truth for check_ocr.py).

usage: make_poster.py poster.png truth.json [--seed N]
Three kinds of text: clean dark words in four sizes on a light paper texture, a contrast ladder
(six words from ink 80 to 215 on paper of about 235) and one word rotated 90 degrees. Every word's box is measured from the drawn pixels.
"""
import json
import random
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 1200, 820
WORDS = ["signal", "noise", "pattern", "light", "shadow", "motion", "pixel", "sketch", "shader", "vertex",
         "glitch", "random", "spiral", "field", "lattice", "particle", "texture", "colour", "rhythm", "canvas"]
LADDER = ["amber", "basalt", "cobalt", "dune", "ember", "fjord"]
INKS = [80, 130, 160, 180, 200, 215]


def main():
    out, truth_path = sys.argv[1], sys.argv[2]
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
    rng = random.Random(seed)
    img = Image.new("L", (W, H), 235)
    # paper texture: low-amplitude blurred noise, seeded
    noise = Image.frombytes("L", (W, H), bytes(rng.randrange(215, 255) for _ in range(W * H)))
    img = Image.blend(img, noise.filter(ImageFilter.GaussianBlur(1.2)), 0.5)
    truth = []

    def put(word, x, y, size, ink, kind):
        f = ImageFont.truetype(FONT, size)
        layer = Image.new("L", (W, H), 0)
        ImageDraw.Draw(layer).text((x, y), word, font=f, fill=255)
        box = layer.getbbox()
        img.paste(Image.new("L", (W, H), ink), (0, 0), layer)
        truth.append({"text": word, "box": list(box), "kind": kind, "size": size})

    words = WORDS[:]
    rng.shuffle(words)
    y = 40
    for size in (64, 44, 32, 24):  # four rows of clean words, sizes in px
        x = 40
        while words and x < W - 260:
            w = words.pop()
            put(w, x, y, size, 20, "clean")
            x = truth[-1]["box"][2] + size  # one em gap
        y += int(size * 2.2)
    # contrast ladder: one 36 px word per ink level on paper of about 235
    for i, (w, ink) in enumerate(zip(LADDER, INKS)):
        put(w, 40 + (i % 2) * 420, 470 + (i // 2) * 80, 36, ink, f"ink{ink}")
    # one word rotated 90 degrees, drawn on its own layer and pasted
    f = ImageFont.truetype(FONT, 40)
    tmp = Image.new("L", (300, 60), 0)
    ImageDraw.Draw(tmp).text((5, 5), "vertical", font=f, fill=255)
    tmp = tmp.crop(tmp.getbbox()).rotate(90, expand=True)
    layer = Image.new("L", (W, H), 0)
    layer.paste(tmp, (1100, 450))
    img.paste(Image.new("L", (W, H), 20), (0, 0), layer)
    truth.append({"text": "vertical", "box": list(layer.getbbox()), "kind": "rotated", "size": 40})
    img.convert("RGB").save(out)
    json.dump(truth, open(truth_path, "w"), indent=1)
    print(f"{out}: {len(truth)} words ({sum(t['kind'] == 'clean' for t in truth)} clean)")


main()
