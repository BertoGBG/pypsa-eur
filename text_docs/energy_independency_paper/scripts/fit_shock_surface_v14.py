"""
Fit of the price-shock response surface for paper v14 (2026-12-27). Same surface and output columns as
fit_shock_surface_v11.py (read by analyse_shocks_v12.py), but the curvature H is estimated by least squares from all
single-fuel and pair cases, including the gas-heavy v14 cases (gas +65 and +130 EUR/MWh, gas +130 with oil +40 or with
biomass doubled) where they exist, so that gas is covered over the same range as oil.

    dC(dp) ~ q' dp / 1e3 + 1/2 dp' H dp     [bn EUR/yr]; q = fuel volumes of the base dispatch (exact gradient)

For every case c in the fitting set: r_c = dC_c - q' dp_c / 1e3 = 1/2 dp_c' H dp_c, linear in the six entries of H;
solved by least squares. Out of sample: the triple cases (x2, x4) and the 2022 case (gas +126, oil +14 EUR/MWh).
Systems without v14 cases fall back to the singles x2/x4 and pairs x4 (the v11 set) in the same least squares.
Usage: python3 fit_shock_surface_v14.py <dispatch_dir> <extra_dir> <historical_csv> <out_csv>
  extra_dir holds the v14 cases (same file names); rows are appended to the dispatch_dir file of the same name.
"""
import glob
import itertools
import os
import sys

import numpy as np
import pandas as pd

FUELS = ["g", "o", "b"]
FIT_CASES = ["v11_g2", "v11_g4", "v11_o2", "v11_o4", "v11_b2", "v11_b4", "v11_go4", "v11_gb4", "v11_ob4",
             "v14_g65", "v14_g130", "v14_g130o40", "v14_g130b2"]
SINGLE = {"g": ("v11_g2", "v11_g4"), "o": ("v11_o2", "v11_o4"), "b": ("v11_b2", "v11_b4")}
TEST = ["v11_gob2", "v11_gob4", "v11_2022"]
BIO_OFFSET = 54.01 - 17.34


def volumes(row):
    bio = float(row.get("solid biomass domestic_TWh", 0) or 0) + float(row.get("solid biomass import_TWh", 0) or 0)
    return np.array([float(row["gas_TWh"]), float(row["oil primary_TWh"]), bio])


def prices(row):
    imp = row.get("price_solid biomass import", np.nan)
    bio = float(imp) if pd.notna(imp) else float(row["price_solid biomass domestic"]) + BIO_OFFSET
    return np.array([float(row["price_gas"]), float(row["price_oil primary"]), bio])


IDX = [(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]


def fit_one(df):
    df = df.set_index("case")
    base = df.loc["model"]
    q, p0 = volumes(base), prices(base)
    c0 = float(base["opex_bn"])
    dC = {c: float(df.loc[c, "opex_bn"]) - c0 for c in df.index}
    dp = {c: prices(df.loc[c]) - p0 for c in df.index}
    A, y, used = [], [], []
    for c in FIT_CASES:
        if c not in dC:
            continue
        d = dp[c]
        A.append([0.5 * d[i] * d[j] * (1 if i == j else 2) for i, j in IDX])
        y.append(dC[c] - q @ d / 1e3)
        used.append(c)
    A, y = np.array(A), np.array(y)
    h = np.linalg.lstsq(A, y, rcond=None)[0]
    H = np.zeros((3, 3))
    for (i, j), v in zip(IDX, h):
        H[i, j] = H[j, i] = v

    def surf(d):
        d = np.asarray(d, dtype=float)
        return float(q @ d / 1e3 + 0.5 * d @ H @ d)

    out = {"opex_base_bn": c0, "n_fit_cases": len(used), "fit_cases": " ".join(used)}
    res = {c: dC[c] - surf(dp[c]) for c in used}
    out["fit_resid_max_bn"] = max(abs(v) for v in res.values())
    out["fit_resid_max_rel"] = max(abs(v) / max(abs(dC[c]), 1e-9) for c, v in res.items())
    for c in used:
        out[f"resid_{c}_bn"] = res[c]
    for i, f in enumerate(FUELS):
        out[f"q_{f}_TWh"] = q[i]
        out[f"p0_{f}"] = p0[i]
        for lev, c in (("x2", SINGLE[f][0]), ("x4", SINGLE[f][1])):
            dd = dp[c][i] if c in dp else np.nan
            out[f"dC_{f}_{lev}_bn"] = dC.get(c, np.nan)
            out[f"flexibility_{f}_{lev}"] = 1 - dC.get(c, np.nan) / (q[i] * dd / 1e3) if q[i] > 0 else np.nan
        out[f"fit_resid_{f}_bn"] = max([abs(res[c]) for c in SINGLE[f] if c in res] or [np.nan])
    for (i, f), (j, g) in itertools.combinations(enumerate(FUELS), 2):
        out[f"H_{f}{g}"] = H[i, j]
    for i, f in enumerate(FUELS):
        out[f"H_{f}{f}"] = H[i, i]
    out["H_max_eigenvalue"] = float(np.linalg.eigvalsh(H).max())
    for c in TEST + ["v14_g65", "v14_g130", "v14_g130o40", "v14_g130b2"]:
        if c in dC:
            out[f"{c}_actual_bn"] = dC[c]
            out[f"{c}_fit_bn"] = surf(dp[c])
    best_t, worst_t = (np.inf, None), (-np.inf, None)
    for a in np.linspace(0, 1, 101):
        for b in np.linspace(0, 1 - a, max(int(round((1 - a) * 100)) + 1, 1)):
            u = np.array([a, b, 1 - a - b])
            v = surf(u * p0)
            if v > worst_t[0]:
                worst_t = (v, u)
            if v < best_t[0]:
                best_t = (v, u)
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
    ddir, xdir, hist_csv, out_csv = sys.argv[1:5]
    hist = pd.read_csv(hist_csv)
    rows = []
    for f in sorted(glob.glob(os.path.join(ddir, "*_20[0-9][0-9].csv"))):
        df = pd.read_csv(f)
        if "case" not in df or "model" not in set(df.case):
            continue
        name = os.path.basename(f)
        x = os.path.join(xdir, name)
        if os.path.exists(x):
            df = pd.concat([df, pd.read_csv(x)], ignore_index=True).drop_duplicates("case", keep="last")
        df = df[df.condition == "optimal"]
        system, year = name[:-4].rsplit("_", 1)
        out, surf = fit_one(df)
        out.update({"system": system, "year": int(year)})
        for _, h in hist.iterrows():
            out[f"hist_{h.event}_bn"] = surf([h.gas_inc, h.oil_inc, 0.0])
        rows.append(out)
    res = pd.DataFrame(rows).sort_values(["system", "year"])
    res.to_csv(out_csv, index=False)
    pd.set_option("display.width", 250)
    show = ["system", "year", "n_fit_cases", "fit_resid_max_bn", "fit_resid_max_rel", "H_max_eigenvalue",
            "v11_2022_actual_bn", "v11_2022_fit_bn", "v11_gob2_actual_bn", "v11_gob2_fit_bn", "v11_gob4_actual_bn", "v11_gob4_fit_bn",
            "v14_g130_actual_bn", "v14_g130_fit_bn"]
    print(res[[c for c in show if c in res]].round(2).to_string(index=False))
    print("wrote", out_csv)


if __name__ == "__main__":
    main()
