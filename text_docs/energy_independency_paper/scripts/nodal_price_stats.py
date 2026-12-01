"""
Demand-weighted shadow prices per carrier: the European mean and the spread across nodes
(2026-12-01), for the price figure of the paper.

For every bus, the consumption d(t) is the load on the bus plus the withdrawal of every link
whose bus0 is the bus and whose bus1 has another carrier (lines, DC links and pipelines, which
move a carrier between nodes, are left out; the distribution link AC -> low voltage counts as
electricity consumption). The bus price is the consumption-weighted mean over the year
(time-weighted if the bus has no consumption). Per carrier, across buses weighted by annual
consumption: mean, 10th/50th/90th percentile, min, max. Carriers on a single European bus
(oil, methanol, coal, lignite, NH3) have one bus, so no spread.

Usage (cluster, pypsa-eur root):
  pixi run python text_docs/energy_independency_paper/scripts/nodal_price_stats.py out_prefix results/main_a1 ...
Writes <out_prefix>_carriers.csv (run, year, carrier, stats) and <out_prefix>_buses.csv (per bus).
"""
import os
import sys

import numpy as np
import pandas as pd
import pypsa

YEARS = [2025, 2030, 2035, 2040, 2045, 2050]


def wquantile(x, w, q):
    o = np.argsort(x)
    x, w = np.asarray(x)[o], np.asarray(w)[o]
    c = np.cumsum(w)
    if c[-1] <= 0:
        return float(np.quantile(x, q))
    return float(np.interp(q * c[-1], c - 0.5 * w, x))


def consumption(n):
    bc = n.buses.carrier
    pset = n.get_switchable_as_dense("Load", "p_set")
    d = pset.T.groupby(n.loads.bus).sum().T.reindex(columns=n.buses.index, fill_value=0.0)
    L = n.links[n.links.bus1.map(bc) != n.links.bus0.map(bc)]
    p0 = n.links_t.p0.reindex(columns=L.index, fill_value=0.0).clip(lower=0)
    d = d.add(p0.T.groupby(L.bus0).sum().T.reindex(columns=d.columns, fill_value=0.0), fill_value=0.0)
    return d


def main():
    out, runs = sys.argv[1], sys.argv[2:]
    rows, bus_rows = [], []
    for r in runs:
        run = r.rstrip("/").split("/")[-1]
        for y in YEARS:
            f = f"{r}/networks/solved_{y}.nc"
            if not os.path.exists(f):
                continue
            n = pypsa.Network(f)
            w = n.snapshot_weightings.generators
            mp = n.buses_t.marginal_price
            d = consumption(n).reindex(columns=mp.columns, fill_value=0.0)
            dw = d.mul(w, axis=0)
            annual = dw.sum()
            price = (mp * dw).sum() / annual.replace(0, np.nan)
            price = price.fillna(mp.mul(w, axis=0).sum() / w.sum())
            b = n.buses.loc[mp.columns]
            df = pd.DataFrame({"bus": mp.columns, "carrier": b.carrier.values, "location": b.location.values,
                               "price": price.values, "consumption_TWh": (annual / 1e6).values})
            bus_rows.append(df.assign(run=run, year=y))
            for c, g in df.groupby("carrier"):
                x, wt = g.price.values, g.consumption_TWh.clip(lower=0).values
                wsum = wt.sum()
                rows.append({"run": run, "year": y, "carrier": c, "n_buses": len(g), "consumption_TWh": wsum,
                             "mean": float((x * wt).sum() / wsum) if wsum > 0 else float(x.mean()),
                             "p10": wquantile(x, wt, 0.1), "p50": wquantile(x, wt, 0.5), "p90": wquantile(x, wt, 0.9),
                             "min": float(x.min()), "max": float(x.max())})
            print(run, y, flush=True)
            pd.DataFrame(rows).to_csv(f"{out}_carriers.csv", index=False)
            pd.concat(bus_rows).to_csv(f"{out}_buses.csv", index=False)
    print("wrote", out)


if __name__ == "__main__":
    main()
