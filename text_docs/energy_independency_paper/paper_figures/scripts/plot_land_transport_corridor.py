"""
Supplemental figure: fleet renewal of the endogenous land transport (2026-12-14 design: Zeyen et al. 2025 / PyPSA-Eur
PR #960, adjusted): vehicles leave at 20 years, may be scrapped from 10 years (paid, residual value zero at 15).

(a) Share of the fleet in each five-year horizon that must leave (reaching 20 years), may leave for free (15-19) and may
    leave at its residual value (10-14), if only the vehicles reaching 20 are replaced; in 2025 the vehicles of 20 years
    or more are replaced. Grey band: observed share of new vehicles in the road fleet, 3.5-5.0 %/yr (Eurostat,
    2013-2024, road-energy weighted).
(b) Zero-emission share of the fleet: the EU CO2 standards as the zero-emission share of the new vehicles (42 % of the
    2026-30 sales, 82 % of 2031-35, 100 % after) when only the vehicles reaching 20 are replaced, the lowest path in all
    runs and about the path of the current-policy run; all new vehicles zero-emission with that renewal, and with every
    combustion vehicle of 15 or 10 years and more scrapped as soon as allowed.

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
MIN_AGE = 10


def path(co0, sales, scrap_from=None):
    """Vehicles leave at MAX_AGE; with scrap_from, every combustion vehicle at least that old (youngest vehicle of the
    cohort) is scrapped too. The new vehicles are zero-emission at the share sales[t]. Returns the zero-emission share of
    the fleet and, per horizon, the shares reaching 20, aged 15-19 and aged 10-14 before any scrapping."""
    co = dict(co0)
    zev_l, band = [], []
    for t in H:
        due = sum(v for (b, k), v in co.items() if t - b >= MAX_AGE)
        free = sum(v for (b, k), v in co.items() if 15 <= t - b < MAX_AGE)
        paid = sum(v for (b, k), v in co.items() if MIN_AGE <= t - b < 15)
        band.append((due, free, paid))
        out = [c for c in co if t - c[0] >= MAX_AGE or (scrap_from is not None and c[1] == "ice" and t - c[0] >= scrap_from)]
        new = sum(co.pop(c) for c in out)
        co[(t, "zev")] = co.get((t, "zev"), 0.0) + new * sales[t]
        co[(t, "ice")] = co.get((t, "ice"), 0.0) + new * (1 - sales[t])
        zev_l.append(sum(v for (b, k), v in co.items() if k == "zev"))
    return np.array(zev_l), np.array(band)


def main():
    data_dir, out = sys.argv[1:3]
    co, replaced = fleet_2025(data_dir)
    allz = {t: 1.0 for t in H}
    zev_law, band = path(co, LAW)
    zev_age, _ = path(co, allz)
    zev_15, _ = path(co, allz, 15)
    zev_10, _ = path(co, allz, MIN_AGE)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), facecolor="white")

    ax = axes[0]
    x = np.array([BASE] + H)
    ax.axhspan(3.5 * 5, 5.0 * 5, color="#e4e3df", zorder=0, label="observed renewal of the road fleet, 3.5-5.0 %/yr")
    ax.bar(BASE, replaced, width=3.2, color="white", edgecolor=ICE, hatch="////", lw=0.8, label="vehicles 20 years or older, replaced in 2025")
    due, free, paid = band[:, 0], band[:, 1], band[:, 2]
    ax.bar(H, due, width=3.2, color=ICE, edgecolor="white", label="reaching 20 years: must leave")
    ax.bar(H, free, bottom=due, width=3.2, color="#9cc3f0", edgecolor="white", label="15-19 years: may leave, free")
    ax.bar(H, paid, bottom=due + free, width=3.2, color="#dbe9fb", edgecolor=CAPC, lw=0.5, label="10-14 years: may leave at residual value")
    ax.set_xlim(2022.5, 2052.5)
    ax.set_xticks(x)
    ax.set_ylabel("share of the fleet (%)")
    ax.legend(frameon=False, fontsize=6.4, loc="upper left", bbox_to_anchor=(-0.02, -0.12))
    ax.set_title("a  Vehicles that must or may leave", fontsize=9, loc="left", weight="bold")

    ax = axes[1]
    xs = np.array([BASE] + H)
    z = {k: np.r_[ZEV0, v] for k, v in (("law", zev_law), ("age", zev_age), ("15", zev_15), ("10", zev_10))}
    ax.fill_between(xs, z["law"], z["10"], color="#cde2fb", lw=0)
    ax.plot(xs, z["10"], color=ZEV, lw=1.6, label="all new zero-emission, combustion scrapped from 10 years")
    ax.plot(xs, z["15"], color=ZEV, lw=1.2, ls="-.", label="all new zero-emission, combustion scrapped from 15 years")
    ax.plot(xs, z["age"], color=ZEV, lw=1.2, ls="--", label="all new zero-emission, vehicles leave at 20")
    ax.plot(xs, z["law"], color=ICE, lw=1.4, label="EU CO$_2$ standards on new vehicles, vehicles leave at 20\n(lowest path in all runs)")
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
    print("wrote", out, "| band (due, free, paid)", np.round(band, 1).tolist())
    print("zev law", np.round(zev_law, 0), "age", np.round(zev_age, 0), "15", np.round(zev_15, 0), "10", np.round(zev_10, 0))


if __name__ == "__main__":
    main()
