"""
Compact vector figure of the 2050 energy systems (2026-12-02): 3x3 grid of the official PyPSA-Eur
balance maps (rows: electricity, hydrogen, stored CO2, and stored CO2 with the land and rock removals; columns: the three scenarios), each map with its
own colour bar, and one legend per row in a column on the right. The source PDFs are placed as vector
clips (PyMuPDF show_pdf_page), so the output PDF and SVG stay editable (e.g. in Inkscape).
For each row the legend is taken from the scenario whose legend has the most entries; the script
reports whether it contains the entries of the other two.

Usage: python3 compose_2050_maps_grid.py maps_dir out_stem run1 run2 run3 "title1" "title2" "title3"
(maps_dir holds <run>_<carrier>.pdf, carriers AC, H2, co2_stored; writes out_stem.pdf/.svg/.png)
"""
import sys

import fitz

mdir, stem = sys.argv[1], sys.argv[2]
runs, titles = sys.argv[3:6], sys.argv[6:9]
ROWS = [("AC", "Electricity"), ("H2", "Hydrogen"), ("co2_stored", "Stored CO2"),
        ("co2atm", "Atmospheric CO2 balance")]  # co2atm: co2_atmosphere_map.py --no-values --no-title
# (alternative fourth row: "co2cdr" from plot_balance_map_co2_cdr.py, stored CO2 with the land and rock removals)
import os  # noqa: E402
ROWS = [(c, t) for c, t in ROWS if all(os.path.exists(f"{mdir}/{r}_{c}.pdf") for r in runs)]
TOP_CUT = 24          # drop the small carrier title at the top of each source map
GAP, MARGIN_L, HEAD = 8, 34, 30
LEG_W = 330           # width of the legend column (pt)


def analyse(f):
    d = fitz.open(f)
    p = d[0]
    blocks = [b for b in p.get_text("dict")["blocks"] if b.get("type") == 0]
    text = lambda b: " ".join(s["text"] for l in b["lines"] for s in l["spans"])
    sup = min(b["bbox"][1] for b in blocks if "Supply" in text(b) or "Emissions" in text(b))
    ymax = max(b["bbox"][3] for b in blocks)
    entries = {s["text"].strip() for b in blocks if b["bbox"][1] >= sup for l in b["lines"] for s in l["spans"]}
    top = TOP_CUT if any("Supply" in text(b) for b in blocks) else 0  # official maps carry a small title
    return d, p.rect, sup, ymax, entries, top


src = {(c, r): analyse(f"{mdir}/{r}_{c}.pdf") for c, _ in ROWS for r in runs}
mw = src[(ROWS[0][0], runs[0])][1].width
maph = max((v[2] - 4 - v[5]) * mw / v[1].width for v in src.values())
rowh = maph
W = MARGIN_L + 3 * mw + 2 * GAP + GAP + LEG_W + 10
H = HEAD + len(ROWS) * rowh + (len(ROWS) - 1) * GAP + 10
out = fitz.open()
page = out.new_page(width=W, height=H)
for k, t in enumerate(titles):
    x = MARGIN_L + k * (mw + GAP)
    page.insert_textbox(fitz.Rect(x, 6, x + mw, HEAD), t, fontsize=13, fontname="hebo", align=1)
page.insert_textbox(fitz.Rect(MARGIN_L + 3 * (mw + GAP), 6, W, HEAD), "Legend", fontsize=13, fontname="hebo", align=1)
for i, (carrier, rtitle) in enumerate(ROWS):
    y0 = HEAD + i * (rowh + GAP)
    page.insert_text(fitz.Point(22, y0 + rowh / 2 + 3.2 * len(rtitle)), rtitle, fontsize=13, fontname="hebo", rotate=90)
    for k, r in enumerate(runs):
        d, rect, sup, ymax, _, top = src[(carrier, r)]
        clip = fitz.Rect(0, top, rect.width, sup - 4)
        x = MARGIN_L + k * (mw + GAP)
        page.show_pdf_page(fitz.Rect(x, y0, x + mw, y0 + rowh), d, 0, clip=clip)
    best = max(runs, key=lambda r: len(src[(carrier, r)][4]))
    d, rect, sup, ymax, ent, _ = src[(carrier, best)]
    missing = set().union(*(src[(carrier, r)][4] for r in runs)) - ent
    print(f"{rtitle}: legend from {best} ({len(ent)} entries); missing from it: {sorted(missing) or 'none'}")
    clip = fitz.Rect(0, sup - 4, rect.width, ymax + 4)
    xl = MARGIN_L + 3 * (mw + GAP)
    page.show_pdf_page(fitz.Rect(xl, y0, xl + LEG_W, y0 + rowh), d, 0, clip=clip, keep_proportion=True)
out.save(f"{stem}.pdf")
open(f"{stem}.svg", "w").write(page.get_svg_image(text_as_path=False))
page.get_pixmap(dpi=220).save(f"{stem}.png")
print("wrote", f"{stem}.pdf/.svg/.png", f"({W:.0f} x {H:.0f} pt)")
