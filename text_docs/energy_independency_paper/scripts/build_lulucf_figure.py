"""
Figure for Supplemental Note S3 (2026-11-25): EU-27 LULUCF net removals and the
correction of the CO2 limit used in the study.

Single source: EEA (2026), Trends and projections in Europe 2026, Figure 3.2,
interactive chart data, saved as
literature/06_LULUCF/EEA_TP2026_Fig3-2_LULUCF_EU27_MtCO2e.csv
(inventory 1990-2024, approximated inventory 2025, Member State projections with
additional measures (WAM, 2025 submissions) 2025-2050). The 2030 projection with
existing measures (WEM, -188 MtCO2e) is from the report text (p. 56).

Usage: python3 build_lulucf_figure.py path/to/csv out_dir
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

csv, out_dir = sys.argv[1], sys.argv[2]
df = pd.read_csv(csv, comment="#", index_col=0)
df.index = df.index.astype(int)
inv = df["LULUCF (total net)"].dropna()
apx = df["Approximated inventory"].dropna()
wam = df["Projection with additional measures"].dropna()
TARGET = -310.0
H = [2025, 2030, 2035, 2040, 2045, 2050]
# shortfall = projected (or 2025 approximated) net removals minus the target, MtCO2/yr
corr = {2025: round(apx.loc[2025] - TARGET, 1)}
corr.update({y: round(wam.loc[y] - TARGET, 1) for y in H[1:]})
yy = np.linspace(2025, 2050, 2501)
cum = np.trapezoid(np.interp(yy, list(corr), list(corr.values())), yy) / 1000

fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1.5, 1]})
a1.plot(inv.index, inv.values, color="black", lw=2, label="Inventory (EEA 2026)")
a1.plot(wam.index, wam.values, color="black", lw=1.8, ls="--",
        label="Member State projections, with additional measures (2025 submissions)")
a1.scatter([2025], [apx.loc[2025]], color="tab:green", zorder=5, s=40, label="Approximated inventory 2025")
a1.scatter([2030], [-188], color="tab:purple", marker="D", zorder=5, s=36,
           label="Projection with existing measures, 2030 (report text)")
a1.hlines(TARGET, 2016, 2050, color="tab:red", lw=1.6, ls=":",
          label="-310 MtCO2e: EU 2030 target, held as reference to 2050")
hx = [2025] + H[1:]
hy = [apx.loc[2025]] + [wam.loc[y] for y in H[1:]]
a1.fill_between(hx, hy, TARGET, color="tab:red", alpha=.12, label="Shortfall used as correction")
a1.set_xlim(1990, 2050); a1.set_ylim(-500, 0); a1.grid(alpha=.3)
a1.set_ylabel("Net removals, MtCO2e/yr"); a1.set_title("EU-27 LULUCF net sink")
a1.legend(fontsize=7.5, loc="upper left")
xs = np.arange(len(H))
a2.bar(xs, [corr[y] for y in H], color="tab:red", alpha=.75)
for x, y in zip(xs, H):
    a2.text(x, corr[y] + 2, f"{corr[y]:.0f}", ha="center", fontsize=9)
a2.set_xticks(xs); a2.set_xticklabels(H)
a2.set_ylabel("MtCO2/yr subtracted from the CO2 limit")
a2.set_title(f"Correction of the CO2 limit: {cum:.2f} Gt over 2025-2050")
a2.grid(alpha=.3, axis="y")
fig.tight_layout(); fig.savefig(f"{out_dir}/lulucf_correction_eea2026.png", dpi=170); plt.close(fig)
print({y: corr[y] for y in H}, f"cumulative {cum:.2f} Gt")
