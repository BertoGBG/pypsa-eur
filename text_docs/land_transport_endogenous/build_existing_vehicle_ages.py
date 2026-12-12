"""
Age distribution of the existing car and truck fleets from the ACEA report "Vehicles on European roads" (February 2024),
https://www.acea.auto/files/ACEA-Report-Vehicles-on-European-roads-.pdf, tables "CARS BY AGE" (p. 11) and "TRUCKS BY
AGE" (p. 13): the same source and the same processing as PyPSA-Eur PR #960 (scripts/build_existing_car_ages.py), with
the tables read by word positions with PyMuPDF instead of tabula (Java), which is not in the environment.

Processing as in PR #960:
  - numbers per country and registration year 2022 ... 2013, ">10 years", "Total", average age;
  - countries that report five-year totals ("2022 - 2018") have the number under the last year of the span; the empty
    cells before it share it evenly (PR: distirbute_cars);
  - shares of the total; missing countries (e.g. Sweden) filled with the mean;
  - the ">10 years" share is spread over 2012 and earlier at the mean annual share (PR: distribute_older_ages, 8 years).
Output: car_ages.csv, truck_ages.csv (index ISO2, columns build years, then "Total" and "Average age"), the format read
by add_existing_baseyear.add_existing_land_transport (sector.land_transport_endogenous.car_ages_file).
Usage: python3 build_existing_vehicle_ages.py ACEA-Report-Vehicles-on-European-roads.pdf out_dir
"""
import os
import re
import sys

import country_converter as coco
import fitz
import numpy as np
import pandas as pd

YEARS = list(range(2022, 2012, -1))


def read_table(page) -> pd.DataFrame:
    words = page.get_text("words")
    header = [w for w in words if w[4] in {str(y) for y in YEARS} and abs(w[1] - 90) < 6]
    col_x1 = {int(w[4]): w[2] for w in header}
    older_x1 = next(w[2] for w in words if w[4] == "years" and abs(w[1] - 90) < 6 and w[0] < 700)
    total_x1 = next(w[2] for w in words if w[4] == "Total" and abs(w[1] - 90) < 6)
    cols = {**{y: x for y, x in col_x1.items()}, ">10 years": older_x1, "Total": total_x1}
    rows = {}
    for w in words:
        if w[1] < 100:
            continue
        rows.setdefault(round(w[1] / 4), []).append(w)
    out = {}
    for _, ws in sorted(rows.items()):
        ws = sorted(ws, key=lambda w: w[0])
        name_words = [w for w in ws if re.fullmatch(r"[A-Za-z][A-Za-z .\-]*", w[4]) and w[0] < 170]
        if not name_words:
            continue
        name = " ".join(w[4] for w in name_words)
        vals = {}
        for w in ws:
            if w[0] < 170:
                continue
            txt = w[4].replace(",", "")
            if re.fullmatch(r"\d+(\.\d+)?", txt) and w[0] > 740:
                vals["Average age"] = float(txt)
                continue
            if not re.fullmatch(r"\d+", txt):
                continue
            col = min(cols, key=lambda c: abs(cols[c] - w[2]))
            vals[col] = float(txt)
        if vals:
            out[name] = vals
    df = pd.DataFrame(out).T.reindex(columns=YEARS + [">10 years", "Total", "Average age"])
    return df


def distribute_cars(row):  # PR #960: distirbute_cars
    if row.name == "EU":
        return row
    i = 0
    for j, number in enumerate(row):
        if np.isnan(number):
            i += 1
        else:
            row.iloc[j - i: j + 1] = number / (i + 1)
            i = 0
    return row


def distribute_older_ages(ds, number_of_years=8):  # PR #960
    share_last_year = ds.fillna(0).loc[">10 years"]
    ds = ds.drop(">10 years")
    mean = ds.fillna(0).mean()
    ds.index = ds.index.astype(int)
    years_i = np.arange(2012, 2012 - number_of_years, -1)
    av = share_last_year / mean
    distributed = pd.Series(data=0.0, index=years_i, dtype="float64")
    for i, year in enumerate(years_i):
        if i + 1 < av:
            distributed[year] = mean
        elif i == int(av):
            distributed[year] = (av - i) * mean
    if share_last_year - distributed.iloc[:-1].sum() > mean:
        distributed.iloc[-1] = share_last_year - distributed.iloc[:-1].sum()
    return pd.concat([ds, distributed])


def build(page) -> pd.DataFrame:
    t = read_table(page)
    t = t[~t.index.str.contains("EUROPEAN UNION|EU|Note|Source", regex=True)]
    iso = coco.convert(list(t.index), to="ISO2", not_found=None)
    t.index = [c if isinstance(c, str) and len(c) == 2 else None for c in iso]
    t = t[t.index.notna()]
    data = t[YEARS + [">10 years"]].apply(distribute_cars, axis=1)
    shares = data.div(t["Total"], axis=0)
    shares = shares.fillna(shares.mean())
    final = shares.apply(distribute_older_ages, axis=1)
    return pd.concat([final, t[["Total", "Average age"]]], axis=1)


if __name__ == "__main__":
    fn, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    d = fitz.open(fn)
    for name, page in (("car_ages", 10), ("truck_ages", 12)):
        df = build(d[page])
        df.to_csv(f"{out}/{name}.csv")
        print(name, df.shape, "countries:", ",".join(df.index))
        print(df.iloc[:3, :12].round(3).to_string())
