"""
Compact vector figure of the 2050 energy systems (2026-12-02): 3x3 grid of the official PyPSA-Eur
balance maps (rows: electricity, hydrogen, stored CO2, and stored CO2 with the land and rock removals; columns: the three scenarios), each map with its
own colour bar, and one legend for the whole figure in a column on the right (every entry once, read from the source maps). The source PDFs are placed as vector
clips (PyMuPDF show_pdf_page), so the output PDF and SVG stay editable (e.g. in Inkscape).
For each row the legend is taken from the scenario whose legend has the most entries; the script
reports whether it contains the entries of the other two.

Usage: python3 compose_2050_maps_grid.py maps_dir out_stem run1 ... runN "title1" ... "titleN"
(maps_dir holds <run>_<carrier>.pdf, carriers AC, H2, co2_stored; writes out_stem.pdf/.svg/.png)
"""
import sys

import fitz

mdir, stem = sys.argv[1], sys.argv[2]
_n = (len(sys.argv) - 3) // 2  # any number of columns: the runs, then as many titles (2026-12-08)
runs, titles = sys.argv[3:3 + _n], sys.argv[3 + _n:3 + 2 * _n]
ROWS = [("AC", "Electricity"), ("H2", "Hydrogen"), ("co2_stored", "Stored CO2"),
        ("co2atm", "Atmospheric CO2 balance")]  # co2atm: co2_atmosphere_map.py --no-values --no-title
# (alternative fourth row: "co2cdr" from plot_balance_map_co2_cdr.py, stored CO2 with the land and rock removals)
import os  # noqa: E402
ROWS = [(c, t) for c, t in ROWS if all(os.path.exists(f"{mdir}/{r}_{c}.pdf") for r in runs)]
TOP_CUT = 24          # drop the small carrier title at the top of each source map
GAP, MARGIN_L, HEAD = 8, 34, 30
LEG_W = 330           # width of the legend column (pt)


HEADINGS = {"Supply", "Consumption", "Emissions (upper half)", "Removals (lower half)"}


def legend_entries(page, sup, ymax):
    """(label, rgb) of every legend entry: a small filled square and the label to its right."""
    rects = [(d["rect"], d["fill"]) for d in page.get_drawings()
             if d.get("fill") is not None and d["rect"].y0 >= sup - 2 and d["rect"].height < 15 and d["rect"].width < 25]
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0 or b["bbox"][1] < sup:
            continue
        for l in b["lines"]:
            for sp in l["spans"]:
                t = sp["text"].strip()
                if not t or t in HEADINGS:
                    continue
                yc = (sp["bbox"][1] + sp["bbox"][3]) / 2
                cand = [(sp["bbox"][0] - r.x1, f) for r, f in rects if abs((r.y0 + r.y1) / 2 - yc) < 4 and r.x1 <= sp["bbox"][0] + 1]
                if cand:
                    out.append((t, min(cand)[1]))
    return out


def analyse(f):
    d = fitz.open(f)
    p = d[0]
    blocks = [b for b in p.get_text("dict")["blocks"] if b.get("type") == 0]
    text = lambda b: " ".join(s["text"] for l in b["lines"] for s in l["spans"])
    sup = min(b["bbox"][1] for b in blocks if "Supply" in text(b) or "Emissions" in text(b))
    ymax = max(b["bbox"][3] for b in blocks)
    entries = {s["text"].strip() for b in blocks if b["bbox"][1] >= sup for l in b["lines"] for s in l["spans"]}
    top = TOP_CUT if any("Supply" in text(b) for b in blocks) else 0  # official maps carry a small title
    return d, p.rect, sup, ymax, entries, top, legend_entries(p, sup, ymax)


src = {(c, r): analyse(f"{mdir}/{r}_{c}.pdf") for c, _ in ROWS for r in runs}
mw = src[(ROWS[0][0], runs[0])][1].width
maph = max((v[2] - 4 - v[5]) * mw / v[1].width for v in src.values())
rowh = maph
W = MARGIN_L + len(runs) * mw + (len(runs) - 1) * GAP + GAP + LEG_W + 10
H = HEAD + len(ROWS) * rowh + (len(ROWS) - 1) * GAP + 10
out = fitz.open()
page = out.new_page(width=W, height=H)
for k, t in enumerate(titles):
    x = MARGIN_L + k * (mw + GAP)
    page.insert_textbox(fitz.Rect(x, 6, x + mw, HEAD), t, fontsize=13, fontname="hebo", align=1)

for i, (carrier, rtitle) in enumerate(ROWS):
    y0 = HEAD + i * (rowh + GAP)
    page.insert_text(fitz.Point(22, y0 + rowh / 2 + 3.2 * len(rtitle)), rtitle, fontsize=13, fontname="hebo", rotate=90)
    for k, r in enumerate(runs):
        d, rect, sup, ymax, _, top, _l = src[(carrier, r)]
        clip = fitz.Rect(0, top, rect.width, sup - 4)
        x = MARGIN_L + k * (mw + GAP)
        page.show_pdf_page(fitz.Rect(x, y0, x + mw, y0 + rowh), d, 0, clip=clip)
# one legend for all rows: every entry once, in the order of first appearance (rows top to bottom)
uniq, clash = {}, []
for carrier, _ in ROWS:
    for r in runs:
        for t, col in src[(carrier, r)][6]:
            if t not in uniq:
                uniq[t] = col
            elif max(abs(a - b) for a, b in zip(uniq[t], col)) > 0.02:
                clash.append(t)
print(f"unique legend: {len(uniq)} entries; labels with differing colours: {sorted(set(clash)) or 'none'}")
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import tempfile, os as _os  # noqa: E401,E402
GROUPS = ["Electricity and heat generation", "Storage and networks", "Hydrogen and fuel production", "Industry",
          "Buildings, transport and other fuel use", "Carbon capture", "CO2 removal and storage"]
STORAGE_NET = {"battery discharger", "battery charger", "PHS", "electricity distribution grid", "H2 pipeline",
               "gas pipeline", "gas pipeline new", "CH4 liquefaction"}
FUELS = {"H2 Electrolysis", "SMR", "H2 for industry", "ammonia cracker", "Fischer-Tropsch", "Sabatier", "methanolisation",
         "electrobiofuels", "Haber-Bosch", "biomass-to-methanol", "biogas to gas", "oil refining"}
INDUSTRY = {"DRI", "EAF", "H2 DRI", "cement kiln", "cement finishing", "cement heat biomass", "steel emission"}
OTHER_USE = {"kerosene for aviation", "shipping LNG", "shipping methanol", "agriculture machinery oil", "solid biomass import"}


def group(t):
    if t.endswith(" CC"):
        return "Carbon capture"
    if t == "DAC" or t.startswith("co2 ") or t.startswith("stored in"):
        return "CO2 removal and storage"
    if t in STORAGE_NET:
        return "Storage and networks"
    if t in FUELS:
        return "Hydrogen and fuel production"
    if t in INDUSTRY or "industry" in t:
        return "Industry"
    if t in OTHER_USE or "boiler" in t:
        return "Buildings, transport and other fuel use"
    return "Electricity and heat generation"


handles = []
for g in GROUPS:
    items = [(t, c) for t, c in uniq.items() if group(t) == g]
    if not items:
        continue
    handles.append(Patch(facecolor="none", edgecolor="none", label=g))  # heading
    handles += [Patch(facecolor=c, edgecolor="none", label=t) for t, c in items]
LH = H - HEAD
fig = plt.figure(figsize=(LEG_W / 72, LH / 72))
leg = fig.legend(handles=handles, loc="upper left", frameon=False, fontsize=9.5, handlelength=1.3, handleheight=1.0,
                 labelspacing=0.42, borderaxespad=0.2)
for txt in leg.get_texts():
    if txt.get_text() in GROUPS:
        txt.set_fontweight("bold"); txt.set_x(-22)  # heading flush left, over the colour squares
tmp = _os.path.join(tempfile.mkdtemp(), "legend.pdf")
fig.savefig(tmp); plt.close(fig)
xl = MARGIN_L + len(runs) * (mw + GAP)
page.insert_textbox(fitz.Rect(xl, 6, W, HEAD), "Legend", fontsize=13, fontname="hebo", align=0)
page.show_pdf_page(fitz.Rect(xl, HEAD, xl + LEG_W, HEAD + LH), fitz.open(tmp), 0)
out.save(f"{stem}.pdf")
page.get_pixmap(dpi=220).save(f"{stem}.png")
print("wrote", f"{stem}.pdf/.png", f"({W:.0f} x {H:.0f} pt)", "| groups:",
      {g: sum(group(t) == g for t in uniq) for g in GROUPS})
