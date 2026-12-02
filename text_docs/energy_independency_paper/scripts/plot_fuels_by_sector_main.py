"""
Supplemental figure (2026-12-02): use of fossil fuels and biomass by sector in the three main scenarios
(unlimited imports, energy security, energy security per fuel), TWh/yr, 2025-2050. Grouping and colours
as in plot_energy_inputs.py (gas and oil split into fossil and non-fossil parts by the fossil share of
their bus supply; only the fossil parts and biomass are shown).
Input: data/main/energy_inputs_main.csv (energy_inputs_by_sector.py on the main runs).
Usage: python3 plot_fuels_by_sector_main.py data_dir out_dir
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
TC = yaml.safe_load(open(os.path.join(HERE, "..", "..", "..", "config", "plotting.default.yaml")))["plotting"]["tech_colors"]
df = pd.read_csv(f"{src}/main/energy_inputs_main.csv")
Y = [2025, 2030, 2035, 2040, 2045, 2050]
SC = [("main_a1", "Unlimited imports"), ("main_bt1", "Energy security"), ("main_bf1", "Energy security per fuel")]
TRANSPORT = {"Land transport", "Aviation", "Shipping", "Agriculture"}


def group(i, s):
    if i == "fossil oil":
        return "Oil: transport" if s in TRANSPORT else "Oil: industry (chemicals)" if s == "Industry" else "Oil: other"
    if i == "fossil gas":
        return {"Power and CHP": "Gas: power and CHP", "Buildings and district heat": "Gas: buildings and district heat",
                "Industry": "Gas: industry", "Shipping": "Gas: shipping (LNG)",
                "Fuel and hydrogen production": "Gas: hydrogen and fuels"}.get(s, "Gas: other")
    if i in ("coal", "lignite"):
        return "Coal and lignite: power" if s == "Power and CHP" else "Coal: industry and steel"
    if i in ("solid biomass", "biogas"):
        return {"Power and CHP": "Biomass: power and CHP", "Buildings and district heat": "Biomass: buildings and district heat",
                "Industry": "Biomass: industry", "Fuel and hydrogen production": "Biomass: fuel production",
                "Carbon dioxide removal": "Biomass: CO2 removal"}.get(s, "Biomass: other")
    return None


ORDER = [
    ("Oil: transport", "#8f8f8f"), ("Oil: industry (chemicals)", "#5f6b78"), ("Oil: other", "#d6d6d6"),
    ("Gas: power and CHP", "#e05b09"), ("Gas: buildings and district heat", "#f28b4c"), ("Gas: industry", "#a84306"),
    ("Gas: shipping (LNG)", "#f7b88f"), ("Gas: hydrogen and fuels", "#fbdcc6"), ("Gas: other", "#fdeee3"),
    ("Coal: industry and steel", "#2b2b2b"), ("Coal and lignite: power", TC["lignite"]),
    ("Biomass: power and CHP", "#6f6320"), ("Biomass: buildings and district heat", TC["solid biomass"]),
    ("Biomass: industry", "#998622"), ("Biomass: fuel production", "#d5ca8d"), ("Biomass: CO2 removal", "#e8e0b5"),
    ("Biomass: other", "#f2eed8"),
]
df["group"] = [group(i, s) for i, s in zip(df.input, df.sector)]
g = df.dropna(subset=["group"]).groupby(["run", "year", "group"]).TWh.sum()
plt.rcParams.update({"font.size": 9})
fig, axes = plt.subplots(1, 3, figsize=(13, 4.8), sharey=True)
for ax, (run, lab) in zip(axes, SC):
    bottom = np.zeros(len(Y))
    for grp, col in ORDER:
        v = np.array([g.get((run, y, grp), 0.0) for y in Y])
        if v.sum() <= 0:
            continue
        ax.bar(Y, v, 3.6, bottom=bottom, color=col, edgecolor="white", lw=.3)
        bottom += v
    for x, t in zip(Y, bottom):
        ax.text(x, t + 60, f"{t:.0f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_title(lab, fontsize=10.5, fontweight="bold")
    ax.set_xticks(Y); ax.grid(alpha=.3, axis="y")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
axes[0].set_ylabel("TWh/yr")
present = set(g.index.get_level_values("group"))
fig.legend(handles=[Patch(color=c, label=l) for l, c in ORDER if l in present], loc="lower center", ncol=6,
           fontsize=7.5, frameon=False)
fig.tight_layout(rect=(0, .14, 1, 1))
fig.savefig(f"{out}/fuels_by_sector.png", dpi=200); plt.close(fig)
print("wrote", f"{out}/fuels_by_sector.png")
