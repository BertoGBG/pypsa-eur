"""
Supplemental figure: fleet renewal of the endogenous land transport (2026-12-14 design: Zeyen et al. 2025 / PyPSA-Eur
PR #960, adjusted).

(a) Share of the fleet renewed in each five-year horizon: planned renewal of 5 %/yr (25 % per horizon, the oldest and
    cheapest vehicles first); early retirement at the residual value up to the cap of 6 %/yr (30 % per horizon); in
    2025 the vehicles of 20 years or more are replaced. Grey band: observed share of new vehicles in the road fleet,
    3.5-5.0 %/yr (Eurostat, 2013-2024, road-energy weighted).
(b) Zero-emission share of the fleet: the EU CO2 standards as the zero-emission share of the new vehicles (42 % of the
    2026-30 sales, 82 % of 2031-35, 100 % after) at the planned renewal, the lowest path allowed in all runs and the
    path of the current-policy run; all new vehicles zero-emission at the planned renewal and at the cap.

Input: ../data/land_transport/car_ages.csv (ACEA 2024 age shares processed as in PyPSA-Eur PR #960; 29 countries)
Usage: python3 plot_land_transport_corridor.py <data_dir> <out_png>
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 8.5})
INK, INK2 = "#0b0b0b", "#52514e"
ZEV, ICE, CAPC = "#2a78d6", "#555555", "#2a78d6"
MAX_AGE, CAP_YR, BASE, ZEV0 = 20, 0.06, 2025, 5.0
H = [2030, 2035, 2040, 2045, 2050]


def fleet_2025(data_dir):
    d = pd.read_csv(f"{data_dir}/land_transport/car_ages.csv", index_col=0)
    sh = d.iloc[:, :-2]
    sh.columns = sh.columns.astype(int)
    sh = sh.div(sh.sum(axis=1), axis=0)
    eu = sh.mul(d["Total"] / d["Total"].sum(), axis=0).sum() * 100
    grp = eu.groupby(lambda y: min(BASE - 5 * ((BASE - y) // 5), BASE - 1)).sum()
    co = {(b, "ice"): v for b, v in grp.items() if b + MAX_AGE > BASE}          # cars 20+ replaced in 2025
    rest = 100 - sum(co.values())
    co[(BASE, "zev")] = ZEV0                                                      # 2025 zero-emission share (pinned)
    co[(BASE, "ice")] = rest - ZEV0
    return co, rest


LAW = {2030: 0.42, 2035: 0.82, 2040: 1.0, 2045: 1.0, 2050: 1.0}   # zero-emission share of new vehicles (EU CO2 standards)
PLANNED = 0.05


def path(co0, rate, sales):
    """Renew rate x 5 years of the fleet in each horizon, the oldest vehicles first (combustion before zero-emission of
    the same age); the new vehicles are zero-emission at the share sales[t]. Returns the zero-emission share."""
    co = dict(co0)
    zev_l = []
    for t in H:
        new = rate * 5 * 100
        left = new
        for c in sorted(co, key=lambda c: (c[0], c[1] == "zev")):
            take = min(co[c], left)
            co[c] -= take
            left -= take
        co[(t, "zev")] = co.get((t, "zev"), 0.0) + new * sales[t]
        co[(t, "ice")] = co.get((t, "ice"), 0.0) + new * (1 - sales[t])
        zev_l.append(sum(v for (b, k), v in co.items() if k == "zev"))
    return np.array(zev_l)


def main():
    data_dir, out = sys.argv[1:3]
    co, replaced = fleet_2025(data_dir)
    allz = {t: 1.0 for t in H}
    zev_law = path(co, PLANNED, LAW)
    zev_planned = path(co, PLANNED, allz)
    zev_cap = path(co, CAP_YR, allz)
    planned, cap = PLANNED * 5 * 100, CAP_YR * 5 * 100
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), facecolor="white")

    ax = axes[0]
    x = np.array([BASE] + H)
    ax.axhspan(3.5 * 5, 5.0 * 5, color="#e4e3df", zorder=0, label="observed renewal of the road fleet, 3.5-5.0 %/yr")
    ax.bar(BASE, replaced, width=3.2, color="white", edgecolor=ICE, hatch="////", lw=0.8, label="vehicles 20 years or older, replaced in 2025")
    ax.bar(H, [planned] * len(H), width=3.2, color=ICE, edgecolor="white", label="planned renewal, 5 %/yr (oldest first)")
    ax.bar(H, [cap - planned] * len(H), bottom=planned, width=3.2, color="#cde2fb", edgecolor=CAPC, lw=0.6,
           label="early retirement at residual value, up to 6 %/yr")
    ax.set_xlim(2022.5, 2052.5)
    ax.set_ylim(0, 36)
    ax.set_xticks(x)
    ax.set_ylabel("share of the fleet renewed\nin the horizon (%)")
    ax.legend(frameon=False, fontsize=6.4, loc="upper left", bbox_to_anchor=(-0.02, -0.12))
    ax.set_title("a  Fleet renewal", fontsize=9, loc="left", weight="bold")

    ax = axes[1]
    xs = np.array([BASE] + H)
    up, mid, lo = (np.r_[ZEV0, z] for z in (zev_cap, zev_planned, zev_law))
    ax.fill_between(xs, lo, up, color="#cde2fb", lw=0)
    ax.plot(xs, up, color=ZEV, lw=1.6, label="all new vehicles zero-emission, renewal 6 %/yr")
    ax.plot(xs, mid, color=ZEV, lw=1.2, ls="--", label="all new vehicles zero-emission, renewal 5 %/yr")
    ax.plot(xs, lo, color=ICE, lw=1.4, label="EU CO$_2$ standards on new vehicles, renewal 5 %/yr\n(floor in all runs; path of the current-policy run)")
    ax.set_xticks(xs)
    ax.set_xlim(2024, 2051)
    ax.set_ylim(0, 104)
    ax.set_ylabel("zero-emission share of the fleet (%)")
    ax.legend(frameon=False, fontsize=6.4, loc="upper left", bbox_to_anchor=(-0.02, -0.12))
    ax.set_title("b  Zero-emission share of the fleet", fontsize=9, loc="left", weight="bold")
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=1.5)
    fig.savefig(out, dpi=300, bbox_inches="tight")
    print("wrote", out, "| replaced 2025", round(replaced, 1), "| zev law", np.round(zev_law, 0), "planned", np.round(zev_planned, 0),
          "cap", np.round(zev_cap, 0))


if __name__ == "__main__":
    main()
