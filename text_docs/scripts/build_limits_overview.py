"""
Overview of the security limits against the CO2 limit (2026-11-24).
Replaces build_fossil_supply_9scenario_summary.py (2020 anchor, share formula).

Plots, in MtCO2/yr (CO2 content of the fossil fuels):
- the sum of the per-carrier limits for 100 % and 60 % self-sufficiency in
  2050 (import-allowance formulation, build_energy_limit_per_carrier.py);
- the aggregate limit for the same targets (sensitivity), same formulation;
- European-safe production;
- the CO2 limit without and with the LULUCF corrections.

Usage: python3 build_limits_overview.py [out_dir]
"""
import contextlib
import io
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(out_dir, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))

_pc = {"__file__": os.path.join(HERE, "..", "energy_independency_paper", "scripts", "build_energy_limit_per_carrier.py")}
_argv = sys.argv
sys.argv = [_pc["__file__"], os.path.join(out_dir, "_tmp")]
with open(_pc["__file__"]) as f, contextlib.redirect_stdout(io.StringIO()):
    exec(compile(f.read(), _pc["__file__"], "exec"), _pc)
sys.argv = _argv
_g = _pc["_g"]

YEARS = _pc["YEARS"]
years_fine = _pc["years_fine"]
limit, FOSSIL, INTENSITY, SECURE = _pc["limit"], _pc["FOSSIL"], _pc["INTENSITY"], _pc["SECURE_TWH"]
smoothstep = _pc["smoothstep"]


def per_carrier_sum(y, t):
    return sum(limit(y, c, t) * INTENSITY[c] for c in FOSSIL)


def secure_mtco2(y):
    return sum(SECURE[c](y) * INTENSITY[c] for c in FOSSIL)


ANCHOR = 2993.2  # 2024 fossil CO2 incl. Switzerland


def aggregate(y, t):
    ceiling = _g["nouk_mtco2"](y) + _g["coal_mtco2"](y)
    m0 = ANCHOR - (_g["nouk_mtco2"](2025) + _g["coal_mtco2"](2025))
    mt = (_g["nouk_mtco2"](2050) + _g["coal_mtco2"](2050)) * (1 / t - 1)
    return ceiling + m0 + (mt - m0) * smoothstep((y - 2025) / 25)


CO2LIMIT = _g["CO2LIMIT_1P9C"]
LULUCF = {
    "business as usual": {2025: 64, 2030: 127, 2035: 191, 2040: 254, 2045: 318, 2050: 381},
    "weak new policy": {2025: 64, 2030: 127, 2035: 127, 2040: 127, 2045: 127, 2050: 127},
}

fig, ax = plt.subplots(figsize=(10, 6.2))
for tl, t, col in [("100%", 1.0, "tab:blue"), ("60%", 0.6, "tab:red")]:
    ax.plot(years_fine, [per_carrier_sum(y, t) for y in years_fine], color=col, lw=2.4,
            label=f"Sum of per-carrier limits, {tl} self-sufficiency in 2050")
    ax.plot(years_fine, [aggregate(y, t) for y in years_fine], color=col, lw=1.4, ls="--",
            label=f"Aggregate limit (sensitivity), {tl}")
ax.plot(years_fine, [secure_mtco2(y) for y in years_fine], color="dimgray", lw=1.5, ls=":",
        label="European-safe production")
ax.plot(YEARS, [CO2LIMIT[y] for y in YEARS], "D-", color="black", lw=1.8, label="CO2 limit, reference path (PyPSA-Eur), no LULUCF correction")
# 1.9 C path: Victoria et al. (2022) method, net zero forced in 2050 (Note S1)
CO2_19 = {2025: 2983.3, 2030: 2605.7, 2035: 1947.0, 2040: 1344.1, 2045: 884.8, 2050: 0.0}
ax.plot(YEARS, [CO2_19[y] for y in YEARS], "s--", color="tab:orange", lw=1.8, label="CO2 limit, 1.9 °C path")
for (name, corr), col, ls in zip(LULUCF.items(), ["tab:purple", "tab:green"], ["-.", "-."]):
    ax.plot(YEARS, [CO2LIMIT[y] - corr[y] for y in YEARS], "D", color=col, ls=ls, lw=1.6,
            label=f"CO2 limit, LULUCF correction {name}")
ax.axhline(0, color="gray", lw=0.8)
ax.set_xlim(2025, 2050)
ax.set_ylabel("MtCO2/yr")
ax.set_title("Security limits on fossil fuels (CO2 content) and the CO2 limits")
ax.grid(alpha=0.3)
ax.legend(fontsize=7.5, loc="upper right")
fig.tight_layout()
fig.savefig(f"{out_dir}/limits_overview.png", dpi=150)
plt.close(fig)

print("year | per-carrier sum 100/60 | aggregate 100/60 | secure | CO2 limit (none, BAU, weak)")
for y in YEARS:
    print(y, round(per_carrier_sum(y, 1.0)), round(per_carrier_sum(y, 0.6)),
          round(aggregate(y, 1.0)), round(aggregate(y, 0.6)), round(secure_mtco2(y)),
          CO2LIMIT[y], round(CO2LIMIT[y] - LULUCF["business as usual"][y], 1), round(CO2LIMIT[y] - LULUCF["weak new policy"][y], 1))
