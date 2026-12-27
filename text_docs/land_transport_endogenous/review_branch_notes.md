# Review branch `endogenous_land_transport_review`: notes for a pull request

> **AI-drafted (Claude, 27 December 2026), not for posting as is.** PyPSA-Eur requires pull-request descriptions
> to be written by the contributor and AI-generated content to be marked (`doc/contributing.md`, "AI-based
> Contributions"); it also asks that large contributions be discussed with the maintainers in an issue first.
> These notes collect the facts for writing the description.

## Branch

- `BertoGBG/pypsa-eur`, branch `endogenous_land_transport_review`, on upstream master `d2824381` (22 December 2026).
  Diff: https://github.com/PyPSA/pypsa-eur/compare/master...BertoGBG:pypsa-eur:endogenous_land_transport_review
- Only the endogenous land transport of the branch `endogenous_land_transport` (commits `814ea625`..`830a2246`,
  without `7f1ae099`, the current-policy mandates). Nothing from carbon removal, industry heat, shipping, the
  independence limits or the paper.
- Off by default (`sector: land_transport_endogenous: enable: false`); with it off, the model is unchanged
  (upstream's objective check passes, see Tests).
- 11 files, about +1760 lines, of which about 520 are the generated `config/schema.default.json`.

## Basis and credit

The formulation of Zeyen et al. (2025, *Environ. Res. Lett.*, "Shifting burdens"), implemented for PyPSA-Eur in
PR #960 (branch `endogenous-transport`, 2024), which extends Kalweit et al. (2025, *Energy Convers. Manag.* 344,
120203) with the turnover of the fleet. The same wording is used in the paper (Note S2.2).

## Differences from PR #960 (checked in its code, `da2acf1f`)

| | PR #960 | this branch |
|---|---|---|
| Demand | land-transport bus in units of 100 km; car links convert fuel into distance | no distance bus: each powertrain draws its share of the fleet's fuel profile; shares fixed in every snapshot, adding up to one per region |
| Vehicle cost | full technology-data cost of every vehicle (fixed cost / 150 × 100 km per car-year) | only differences to combustion cars: fuel-cell premium from technology-data (option), battery-electric difference 0 |
| Lifetimes | 15 years for vehicles, chargers and V2G | vehicles 20 years; chargers 30 years, sized for the battery-electric cars of all vintages; EV batteries and V2G leave with their vintage |
| Fleet turnover | existing fleet by age (ACEA report, built by a rule with tabula) | existing fleet by age from an optional file (no data shipped, see Open points); early scrapping at the residual value; market cap 6.7 %/yr of the fleet; cars aged 20 or more in the base year replaced in the base year |
| Policy | none | EU CO2 standards as a minimum zero-emission share of new vehicles for Europe as a whole (`min_zero_emission_sales_share`); optional maximum |
| Infrastructure | chargers without cost | charging infrastructure 74 EUR per MWh of battery-electric electricity; hydrogen refuelling stations |
| Demand data | splits light and heavy transport (`build_transport_demand`, `build_energy_totals`) | demand unchanged |

## Tests

- Upstream unit tests (local environment): 470 passed. The 4 failures in `test_solve_network.py` are the same on
  unmodified upstream master with the local linopy 0.6.4.
- Upstream pre-commit hooks (ruff, ruff-format, mypy, codespell, REUSE): pass.
- GenomeDK, upstream's myopic test (Belgium, 5 regions, one week at 24 h) with Gurobi, in the branch's own pixi
  environment (PyPSA 1.4.0, linopy 0.10.1):
  - off: passes upstream's `check_objective` for 2030, 2040 and 2050;
  - on (2030/2040/2050 and 2025/2030/2035): shares add up to one in every region and horizon; the market cap
    binds (new vehicles 33.5 % of the fleet per five years, 67 % per ten); vintages leave at 20 years; parts of
    the 2015 and 2020 vintages are scrapped early;
  - current-policy setting (sales pinned to the standards, no early scrapping): zero-emission share of the
    vehicles bought exactly 42.0 % in 2030 and 82.0 % in 2035; the new vehicles replace exactly the vintage
    reaching 20 years;
  - after the linopy fix (`a4f82061`), with the same inputs: objectives within 1e-5 of the runs before (Gurobi
    barrier without crossover, `BarConvTol` 1e-5) and fleet shares identical to three decimals; linopy
    semantics warnings 0 (362 and 272 before); the default (uniform ages) runs through all 172 steps with
    linopy's v1 semantics set (`sitecustomize` on `PYTHONPATH`, checked to resolve to v1 in the environment);
- Not tested on this branch: overnight and perfect foresight (the constraints take the newest build year as
  the horizon, i.e. one horizon per solve); full resolution. The paper's runs (90 regions, 336 h, 2025-2050)
  used the same land-transport code on `endogenous_land_transport`.

## Open points

1. **Fleet ages and the ACEA licence.** The ACEA report states "Reproduction of the content of this document is
   not permitted without the prior written consent of ACEA". The branch therefore ships no age data:
   `car_ages_file` defaults to `""` (uniform ages over the vehicle lifetime) and takes a file in the format of
   PR #960. Options: a rule that downloads the report and builds the file at run time, as PR #960 does; ACEA's
   consent; or a user-supplied file. The ACEA-derived `car_ages.csv` and `truck_ages.csv` have been in
   `text_docs/land_transport_endogenous/` of the public fork since 12 December 2026 (`endogenous_land_transport`,
   `energy_independency`), and in the history of this branch (commits before `a4f82061`).
2. `car_ages_file` is read from the config inside `add_existing_baseyear`, not declared as a rule input, so a new
   file does not trigger a rerun; upstream usually declares input files in the rules.
3. Size: upstream asks for simple code and focused pull requests; the constraints (`solve_network.py`, six
   functions) and the component setup (`prepare_sector_network.py`) are the largest parts.
4. Myopic foresight only (see Tests).
5. Modelling points from the method document, Section 7: single representative buyer (the cheapest powertrain
   takes all sales), charging peaks, number of cars sizing chargers for a demand that includes trucks and buses,
   the source of `h2_station_electricity`.
6. The method document (`endogenous_land_transport_method.md`), Section 1, still describes the design of 12-13
   December (soft maximum age, 6 %/yr cap); the branch and the paper use the final design (vehicles leave at 20
   years, cap 6.7 %/yr). Update it before sharing it with reviewers.
