"""
Compose the official PyPSA-Eur 2050 balance maps of scenarios a, b, c into
one figure (2026-11-30): rows electricity (AC), hydrogen, stored CO2;
columns a, b, c. The maps are taken unchanged from
results/<run>/maps/static/balance_map_<carrier>_2050.pdf; for each row the
legend of the first column is kept below the row, the others are cropped.

Usage: python3 compose_2050_maps.py maps_dir out.png run_a run_b run_c
(maps_dir holds <run>_<carrier>.pdf)
"""
import sys

import fitz
import numpy as np
from PIL import Image, ImageDraw, ImageFont

mdir, out = sys.argv[1], sys.argv[2]
runs = sys.argv[3:6]
ROWS = [("AC", "Electricity: average marginal price and supply/consumption"),
        ("H2", "Hydrogen: average marginal price, production and use, pipelines"),
        ("co2_stored", "Stored CO$_2$: capture, sequestration and use, pipelines")]
COLS = ["a: climate target only", "b: imports end with the climate target", "c: early independence"]
if len(sys.argv) > 6:  # optional column titles (2026-12-02: main scenarios)
    COLS = sys.argv[6:9]
DPI = 220


def render(f):
    p = fitz.open(f)[0].get_pixmap(dpi=DPI)
    return Image.frombytes("RGB", [p.width, p.height], p.samples)


def split(im):
    """Row index where the map and its own colour bar end and the legend begins
    (layout: map, white gap, colour bar with label, white gap, legend)."""
    rows = (np.asarray(im.convert("L")) < 245).any(axis=1)
    h = len(rows); gap = int(0.008 * h)
    gaps, y = [], int(0.3 * h)
    while y < h - gap:
        if not rows[y:y + gap].any():
            gaps.append(y + gap // 2)
            while y < h and not rows[y]:
                y += 1
        y += 1
    return gaps[1] if len(gaps) > 1 else (gaps[0] if gaps else h)


def trim(im):
    a = np.asarray(im.convert("L")) < 245
    ys, xs = np.where(a)
    return im.crop((max(xs.min() - 5, 0), max(ys.min() - 5, 0), xs.max() + 5, ys.max() + 5))


try:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 40)
    font_s = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 34)
except OSError:
    font = font_s = ImageFont.load_default()

blocks = []
for carrier, title in ROWS:
    maps, legend = [], None
    for k, r in enumerate(runs):
        im = render(f"{mdir}/{r}_{carrier}.pdf")
        y = split(im)
        maps.append(trim(im.crop((0, 0, im.width, y))))
        if k == 0:
            legend = trim(im.crop((0, y, im.width, im.height)))
    h = max(m.height for m in maps)
    w = sum(m.width for m in maps) + 40 * (len(maps) - 1)
    row = Image.new("RGB", (w, h + 70 + legend.height), "white")
    d = ImageDraw.Draw(row)
    d.text((10, 5), title.replace("$_2$", "2"), fill="black", font=font)
    x = 0
    for m in maps:
        row.paste(m, (x, 60 + h - m.height)); x += m.width + 40
    row.paste(legend, ((w - legend.width) // 2, 70 + h))
    blocks.append(row)

W = max(b.width for b in blocks)
head = Image.new("RGB", (W, 70), "white")
d = ImageDraw.Draw(head)
cw = W / 3
for k, c in enumerate(COLS):
    d.text((k * cw + cw / 2 - 260, 15), c, fill="black", font=font)
H = head.height + sum(b.height + 40 for b in blocks)
fig = Image.new("RGB", (W, H), "white")
fig.paste(head, (0, 0)); y = head.height
for b in blocks:
    fig.paste(b, ((W - b.width) // 2, y)); y += b.height + 40
fig.save(out)
print("written", fig.size)
