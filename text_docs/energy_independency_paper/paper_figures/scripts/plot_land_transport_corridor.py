"""
Supplemental figure: fleet renewal of the endogenous land transport (2026-12-14 final design: Zeyen et al. 2025 /
PyPSA-Eur PR #960, adjusted): vehicles leave at 20 years; younger ones may be scrapped at their residual value (zero at
20), the oldest first; at most 6.7 % of the fleet is renewed per year (about 20 million cars).

(a) Share of the fleet renewed in each five-year horizon: the vehicles reaching 20 years (must leave, when only these are
    replaced) and the further renewal the market cap allows (early scrapping at the residual value); in 2025 the vehicles
    of 20 years or more are replaced. Grey band: observed share of new vehicles in the road fleet, 3.5-5.0 %/yr
    (Eurostat, 2013-2024, road-energy weighted).
(b) Zero-emission share of the fleet: the EU CO2 standards as the zero-emission share of the new vehicles (42 % of the
    2026-30 sales, 82 % of 2031-35, 100 % after) with only the vehicles reaching 20 replaced, the lowest path in all runs
    and the path of the current-policy run (no early scrapping); all new vehicles zero-emission with that renewal, and
    at the market cap.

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
MAX_AGE, CAP_YR, BASE, ZEV0 = 20, 0.067, 2025, 5.0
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
FLEET_M = 297   # passenger cars of the 29 countries of the age data, million (ACEA, 2022)


def path(co0, sales, at_cap=False):
    """Vehicles leave at MAX_AGE; at_cap: further combustion vehicles, the oldest first, are scrapped up to the cap. The
    new vehicles are zero-emission at the share sales[t]. Returns the zero-emission share and the share reaching 20."""
    co = dict(co0)
    zev_l, due_l = [], []
    for t in H:
        due = sum(v for (b, k), v in co.items() if t - b >= MAX_AGE)
        due_l.append(due)
        new = 0.0
        for c in [c for c in co if t - c[0] >= MAX_AGE]:
            new += co.pop(c)
        if at_cap:
            left = max(CAP_YR * 5 * 100 - new, 0.0)
            for c in sorted([c for c in co if c[1] == "ice"], key=lambda c: c[0]):
                take = min(co[c], left)
                co[c] -= take
                new += take
                left -= take
        co[(t, "zev")] = co.get((t, "zev"), 0.0) + new * sales[t]
        co[(t, "ice")] = co.get((t, "ice"), 0.0) + new * (1 - sales[t])
        zev_l.append(sum(v for (b, k), v in co.items() if k == "zev"))
    return np.array(zev_l), np.array(due_l)


def main():
    data_dir, out = sys.argv[1:3]
    co, replaced = fleet_2025(data_dir)
    allz = {t: 1.0 for t in H}
    zev_law, due = path(co, LAW)
    zev_age, _ = path(co, allz)
    zev_cap, _ = path(co, allz, at_cap=True)
    cap = CAP_YR * 5 * 100
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), facecolor="white")

    ax = axes[0]
    x = np.array([BASE] + H)
    ax.axhspan(3.5 * 5, 5.0 * 5, color="#e4e3df", zorder=0, label="observed renewal of the road fleet, 3.5-5.0 %/yr")
    ax.bar(BASE, replaced, width=3.2, color="white", edgecolor=ICE, hatch="////", lw=0.8, label="vehicles 20 years or older, replaced in 2025")
    ax.bar(H, due, width=3.2, color=ICE, edgecolor="white", label="vehicles reaching 20 years: must leave")
    ax.bar(H, np.maximum(cap - due, 0), bottom=due, width=3.2, color="#dbe9fb", edgecolor=CAPC, lw=0.5,
           label="early scrapping at residual value, up to the cap")
    ax.plot([2022.5, 2052.5], [cap, cap], color=CAPC, lw=1.4, ls="--")
    ax.text(2022.8, cap + 0.8, f"market cap: {100 * CAP_YR:.1f} %/yr, about {CAP_YR * FLEET_M:.0f} million cars a year",
            color=CAPC, fontsize=6.6, ha="left", va="bottom")
    ax.set_xlim(2022.5, 2052.5)
    ax.set_ylim(0, 40)
    ax.set_xticks(x)
    ax.set_ylabel("share of the fleet renewed\nin the horizon (%)")
    ax.legend(frameon=False, fontsize=6.4, loc="upper left", bbox_to_anchor=(-0.02, -0.12))
    ax.set_title("a  Fleet renewal", fontsize=9, loc="left", weight="bold")

    ax = axes[1]
    xs = np.array([BASE] + H)
    up, mid, lo = (np.r_[ZEV0, z] for z in (zev_cap, zev_age, zev_law))
    ax.fill_between(xs, lo, up, color="#cde2fb", lw=0)
    ax.plot(xs, up, color=ZEV, lw=1.6, label="all new vehicles zero-emission, renewal at the cap")
    ax.plot(xs, mid, color=ZEV, lw=1.2, ls="--", label="all new vehicles zero-emission, vehicles leave at 20")
    ax.plot(xs, lo, color=ICE, lw=1.4, label="EU CO$_2$ standards on new vehicles, vehicles leave at 20\n(lowest path; the current-policy run)")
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
    print("wrote", out, "| due", np.round(due, 1), "| zev law", np.round(zev_law, 0), "age", np.round(zev_age, 0), "cap", np.round(zev_cap, 0))


if __name__ == "__main__":
    main()
