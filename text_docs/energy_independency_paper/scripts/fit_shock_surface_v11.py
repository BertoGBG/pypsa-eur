"""
Fit of the price-shock response surface for paper v11 (2026-12-12), from the dispatch runs of
dispatch_price_shock.py --cases v11 (one CSV per system and year in text_docs/dispatch_v11/).

For each system and year, with dp = price increases (EUR/MWh) of gas, oil and solid biomass (g, o, b):

    dC(dp) ~ q' dp + 1/2 dp' H dp            [bn EUR/yr; q in TWh/yr, so q' dp / 1e3]

- q: fuel volumes of the base dispatch (whole supply, domestic and imported; for biomass domestic + imports, which
  receive the same increment). Exact gradient of the LP cost (envelope theorem).
- H (symmetric, 3x3) = dq/dp: own terms from the x2 and x4 single-fuel runs (least squares on two points, the
  residual is a check of the quadratic), cross terms from the x4 pairs: H_fg = (dC_fg - dC_f - dC_g) / (dp_f dp_g).
- Validation: the triple x2 and x4 runs and the 2022 run (gas +126, oil +14 EUR/MWh) against the fit; concavity check
  (eigenvalues of H <= 0).
- Directions of a "x2" shock: (a) ternary: shares u (sum 1) of one doubling, dp_f = u_f * base_f; (b) sphere:
  dp_f / base_f = u_f with |u| = 1, u >= 0. Worst and best mix by grid search on the fitted surface.
- Historical shocks (gas and oil, real 2025 EUR/MWh increments, writing/price_shocks/data/historical_shocks_real2025.csv)
  priced on the fitted surface.

Usage: python3 fit_shock_surface_v11.py <dispatch_dir> <historical_csv> <out_csv>
"""
import glob
import itertools
import os
import sys

import numpy as np
import pandas as pd

FUELS = ["g", "o", "b"]
# 2026-12-13: singles at x2 and x4, pairs at x4 (the second element of SINGLE is the level of the pairs)
SINGLE = {"g": ("v11_g2", "v11_g4"), "o": ("v11_o2", "v11_o4"), "b": ("v11_b2", "v11_b4")}
PAIRS = {("g", "o"): "v11_go4", ("g", "b"): "v11_gb4", ("o", "b"): "v11_ob4"}


def volumes(row):
    bio = float(row.get("solid biomass domestic_TWh", 0) or 0) + float(row.get("solid biomass import_TWh", 0) or 0)
    return np.array([float(row["gas_TWh"]), float(row["oil primary_TWh"]), bio])


BIO_OFFSET = 54.01 - 17.34   # import minus domestic price of the model runs (transport cost and emissions)


def prices(row):
    """Gas, oil and biomass prices; without biomass imports (ui_nobio) the biomass price is the domestic one plus the
    constant import offset, so that increments equal those applied in the dispatch and the reference is 54 EUR/MWh."""
    imp = row.get("price_solid biomass import", np.nan)
    bio = float(imp) if pd.notna(imp) else float(row["price_solid biomass domestic"]) + BIO_OFFSET
    return np.array([float(row["price_gas"]), float(row["price_oil primary"]), bio])


def fit_one(df):
    df = df.set_index("case")
    base = df.loc["model"]
    q, p0 = volumes(base), prices(base)
    c0 = float(base["opex_bn"])
    dC = {c: float(df.loc[c, "opex_bn"]) - c0 for c in df.index}
    dp = {c: prices(df.loc[c]) - p0 for c in df.index}
    H = np.zeros((3, 3))
    resid = {}
    for i, f in enumerate(FUELS):
        xs, ys = [], []
        for c in SINGLE[f]:
            if c in dC:
                d = dp[c][i]
                xs.append(0.5 * d ** 2)
                ys.append(dC[c] - q[i] * d / 1e3)
        xs, ys = np.array(xs), np.array(ys)
        H[i, i] = float((xs @ ys) / (xs @ xs)) if len(xs) else 0.0
        resid[f] = float(np.max(np.abs(ys - H[i, i] * xs))) if len(xs) else np.nan
    for (f, g), c in PAIRS.items():
        i, j = FUELS.index(f), FUELS.index(g)
        if c in dC:
            H[i, j] = H[j, i] = (dC[c] - dC[SINGLE[f][1]] - dC[SINGLE[g][1]]) / (dp[c][i] * dp[c][j])

    def surf(d):
        d = np.asarray(d, dtype=float)
        return float(q @ d / 1e3 + 0.5 * d @ H @ d)

    out = {"opex_base_bn": c0}
    for i, f in enumerate(FUELS):
        out[f"q_{f}_TWh"] = q[i]
        out[f"p0_{f}"] = p0[i]
        for lev, c in (("x2", SINGLE[f][0]), ("x4", SINGLE[f][1])):
            dd = dp[c][i] if c in dp else np.nan
            out[f"dC_{f}_{lev}_bn"] = dC.get(c, np.nan)
            out[f"flexibility_{f}_{lev}"] = 1 - dC.get(c, np.nan) / (q[i] * dd / 1e3) if q[i] > 0 else np.nan
        out[f"fit_resid_{f}_bn"] = resid[f]
    for (i, f), (j, g) in itertools.combinations(enumerate(FUELS), 2):
        out[f"H_{f}{g}"] = H[i, j]
    for i, f in enumerate(FUELS):
        out[f"H_{f}{f}"] = H[i, i]
    out["H_max_eigenvalue"] = float(np.linalg.eigvalsh(H).max()) if np.isfinite(H).all() else np.nan
    for c in ("v11_gob2", "v11_gob4", "v11_2022"):
        if c in dC:
            out[f"{c}_actual_bn"] = dC[c]
            out[f"{c}_fit_bn"] = surf(dp[c])
    # (a) ternary: shares of one doubling
    best_t, worst_t = (np.inf, None), (-np.inf, None)
    for a in np.linspace(0, 1, 101):
        for b in np.linspace(0, 1 - a, max(int(round((1 - a) * 100)) + 1, 1)):
            u = np.array([a, b, 1 - a - b])
            v = surf(u * p0)
            if v > worst_t[0]:
                worst_t = (v, u)
            if v < best_t[0]:
                best_t = (v, u)
    # (b) sphere: relative increases of unit length
    best_s, worst_s = (np.inf, None), (-np.inf, None)
    for th in np.linspace(0, np.pi / 2, 91):
        for ph in np.linspace(0, np.pi / 2, 91):
            u = np.array([np.cos(th) * np.cos(ph), np.cos(th) * np.sin(ph), np.sin(th)])
            v = surf(u * p0)
            if v > worst_s[0]:
                worst_s = (v, u)
            if v < best_s[0]:
                best_s = (v, u)
    for lab, (v, u) in (("ternary_worst", worst_t), ("ternary_best", best_t), ("sphere_worst", worst_s), ("sphere_best", best_s)):
        out[f"{lab}_bn"] = v
        out[f"{lab}_mix_g_o_b"] = "/".join(f"{x:.2f}" for x in u)
    return out, surf


def main():
    ddir, hist_csv, out_csv = sys.argv[1:4]
    hist = pd.read_csv(hist_csv)
    rows = []
    for f in sorted(glob.glob(os.path.join(ddir, "*_20[0-9][0-9].csv"))):
        df = pd.read_csv(f)
        if "case" not in df or "model" not in set(df.case):
            continue
        df = df[df.condition == "optimal"]
        name = os.path.basename(f)[:-4]
        system, year = name.rsplit("_", 1)
        out, surf = fit_one(df)
        out.update({"system": system, "year": int(year)})
        for _, h in hist.iterrows():
            out[f"hist_{h.event}_bn"] = surf([h.gas_inc, h.oil_inc, 0.0])
        rows.append(out)
    res = pd.DataFrame(rows).sort_values(["system", "year"])
    res.to_csv(out_csv, index=False)
    pd.set_option("display.width", 250)
    show = ["system", "year", "q_g_TWh", "q_o_TWh", "q_b_TWh", "dC_g_x2_bn", "dC_o_x2_bn", "dC_b_x2_bn",
            "H_go", "H_max_eigenvalue", "v11_gob2_actual_bn", "v11_gob2_fit_bn", "v11_gob4_actual_bn", "v11_gob4_fit_bn", "v11_2022_actual_bn", "v11_2022_fit_bn",
            "ternary_worst_mix_g_o_b", "ternary_worst_bn", "ternary_best_mix_g_o_b", "ternary_best_bn"]
    print(res[[c for c in show if c in res]].round(3).to_string(index=False))
    print("wrote", out_csv)


if __name__ == "__main__":
    main()
