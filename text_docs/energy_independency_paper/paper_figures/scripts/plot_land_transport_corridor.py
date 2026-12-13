"""
Supplemental figure: the fleet-renewal corridor of endogenous land transport (2026-12-13).

(a) Share of the fleet renewed in each five-year horizon: the lower bound is the vehicles reaching the maximum age of
    20 years (they must be replaced, as far as the market allows), the upper bound the market cap of 6 %/yr
    (30 % per horizon); between them the model may retire younger vehicles early at their residual value.
    Grey band: observed share of new vehicles in the road fleet, 3.5-5.0 %/yr (Eurostat, 2013-2024, road-energy
    weighted).
(b) Zero-emission share of the fleet that the corridor allows: from buying only combustion vehicles (lower edge) to
    buying only zero-emission vehicles at the cap (upper edge), with the policy paths of the previous runs.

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


def path(co0, mode):
    """mode: 'ageing' (replace only the vehicles reaching the maximum age, new = ZEV), 'cap' (renew at the cap,
    new = ZEV, overdue then oldest combustion vehicles first), 'ice' (replace the vehicles reaching the age with
    combustion vehicles)."""
    co = dict(co0)
    cap = CAP_YR * 5 * 100
    due_l, new_l, late_l, zev_l = [], [], [], []
    for t in H:
        due = sum(v for (b, k), v in co.items() if b + MAX_AGE <= t)
        new = cap if mode == "cap" else min(due, cap)
        order = sorted(co, key=lambda c: (c[0] + MAX_AGE > t, c[1] == "zev", c[0]))   # overdue, then ICE, oldest
        left = new
        for c in order:
            take = min(co[c], left)
            co[c] -= take
            left -= take
        co[(t, "ice" if mode == "ice" else "zev")] = new
        due_l.append(due)
        new_l.append(new)
        late_l.append(max(due - new, 0))
        zev_l.append(sum(v for (b, k), v in co.items() if k == "zev"))
    return np.array(due_l), np.array(new_l), np.array(late_l), np.array(zev_l)


def main():
    data_dir, out = sys.argv[1:3]
    co, replaced = fleet_2025(data_dir)
    due, new_a, late, zev_a = path(co, "ageing")
    _, _, _, zev_c = path(co, "cap")
    _, _, _, zev_i = path(co, "ice")
    cap = CAP_YR * 5 * 100
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), facecolor="white")

    ax = axes[0]
    x = np.array([BASE] + H)
    ax.axhspan(3.5 * 5, 5.0 * 5, color="#e4e3df", zorder=0, label="observed renewal of the road fleet, 3.5-5.0 %/yr")
    ax.bar(BASE, replaced, width=3.2, color="white", edgecolor=ICE, hatch="////", lw=0.8, label="vehicles 20 years or older, replaced in 2025")
    ax.bar(H, new_a, width=3.2, color=ICE, edgecolor="white", label="lower bound: vehicles reaching 20 years")
    ax.bar(H, np.maximum(cap - new_a, 0), bottom=new_a, width=3.2, color="#cde2fb", edgecolor=CAPC, lw=0.6,
           label="early retirement at residual value")
    keep = late > 0.05
    ax.bar(np.array(H)[keep], late[keep], bottom=cap, width=3.2, color="white", edgecolor="#eb6834", hatch="////", lw=0.8,
           label="due, deferred to the next horizon")
    ax.plot([2022.5, 2052.5], [cap, cap], color=CAPC, lw=1.4, ls="--")
    ax.text(2022.8, cap + 0.8, "upper bound: 6 %/yr", color=CAPC, fontsize=6.8, ha="left", va="bottom")
    ax.set_xlim(2022.5, 2052.5)
    ax.set_ylim(0, 36)
    ax.set_xticks(x)
    ax.set_ylabel("share of the fleet renewed\nin the horizon (%)")
    ax.legend(frameon=False, fontsize=6.4, loc="upper left", bbox_to_anchor=(-0.02, -0.12))
    ax.set_title("a  Renewal corridor", fontsize=9, loc="left", weight="bold")

    ax = axes[1]
    xs = np.array([BASE] + H)
    up = np.r_[ZEV0, zev_c]
    lo = np.r_[ZEV0, zev_i]
    ag = np.r_[ZEV0, zev_a]
    ax.fill_between(xs, lo, up, color="#cde2fb", lw=0)
    ax.plot(xs, up, color=ZEV, lw=1.6, label="all new vehicles zero-emission, renewal at the cap")
    ax.plot(xs, ag, color=ZEV, lw=1.2, ls="--", label="all new vehicles zero-emission, ageing only")
    ax.plot(xs, lo, color=ICE, lw=1.2, label="all new vehicles combustion")
    ax.plot(xs, [5, 28, 61, 89, 100, 100], color=INK, lw=0.9, ls=":", marker="o", ms=2.5, label="previous fast policy path")
    ax.plot(xs, [5, 20, 45, 70, 85, 100], color=INK2, lw=0.9, ls="-.", marker="o", ms=2.5, label="previous slow policy path")
    ax.set_xticks(xs)
    ax.set_xlim(2024, 2051)
    ax.set_ylim(0, 104)
    ax.set_ylabel("zero-emission share of the fleet (%)")
    ax.legend(frameon=False, fontsize=6.4, loc="upper left", bbox_to_anchor=(-0.02, -0.12))
    ax.set_title("b  Fleet composition the corridor allows", fontsize=9, loc="left", weight="bold")
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=1.5)
    fig.savefig(out, dpi=300, bbox_inches="tight")
    print("wrote", out, "| ageing", np.round(new_a, 1), "late", np.round(late, 1), "| zev cap", np.round(zev_c, 0),
          "ageing", np.round(zev_a, 0), "ice", np.round(zev_i, 0))


if __name__ == "__main__":
    main()
